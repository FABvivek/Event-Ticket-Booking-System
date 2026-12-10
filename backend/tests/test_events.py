from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session

from app.models.user import User


def _register_and_login(
    client: TestClient,
    db_session: Session,
    *,
    email: str,
    password: str = "StrongPassword123",
    role: str = "user",
) -> str:
    reg_res = client.post(
        "/api/auth/register",
        json={"email": email, "password": password},
    )
    assert reg_res.status_code == 201

    if role != "user":
        user = db_session.query(User).filter(User.email == email).one()
        user.role = role
        db_session.commit()

    login_res = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200
    return login_res.json()["access_token"]


def _valid_event_payload(**overrides: object) -> dict[str, object]:
    future_time = (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()
    payload: dict[str, object] = {
        "event_code": "EVT-2027-01",
        "name": "Python Summit",
        "venue": "Grand Hall",
        "category": "Conference",
        "starts_at": future_time,
        "ticket_price": "49.99",
        "seats_available": 150,
    }
    payload.update(overrides)
    return payload


def test_create_event_requires_admin(
    client: TestClient, db_session: Session
) -> None:
    user_token = _register_and_login(
        client, db_session, email="normal_events@example.com", role="user"
    )

    unauth_res = client.post("/api/events", json=_valid_event_payload())
    user_res = client.post(
        "/api/events",
        json=_valid_event_payload(),
        headers={"Authorization": f"Bearer {user_token}"},
    )

    assert unauth_res.status_code == 401
    assert user_res.status_code == 403


def test_create_event_success_as_admin(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_events@example.com", role="admin"
    )
    payload = _valid_event_payload()

    response = client.post(
        "/api/events",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 201
    data = response.json()
    assert isinstance(data["id"], int)
    assert data["event_code"] == "EVT-2027-01"
    assert data["name"] == "Python Summit"
    assert data["venue"] == "Grand Hall"
    assert data["category"] == "Conference"
    assert Decimal(str(data["ticket_price"])) == Decimal("49.99")
    assert data["seats_available"] == 150

    parsed_starts_at = datetime.fromisoformat(data["starts_at"])
    assert parsed_starts_at.tzinfo is not None
    assert parsed_starts_at.utcoffset() == timedelta(0)


def test_create_event_converts_aware_datetime_to_utc(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_tz@example.com", role="admin"
    )
    future_day = (datetime.now(timezone.utc) + timedelta(days=10)).date()
    payload = _valid_event_payload(
        event_code="EVT-TZ-01",
        starts_at=f"{future_day.isoformat()}T20:00:00+02:00",
    )

    response = client.post(
        "/api/events",
        json=payload,
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 201
    parsed = datetime.fromisoformat(response.json()["starts_at"])
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() == timedelta(0)
    assert parsed.hour == 18
    assert parsed.minute == 0


def test_create_event_duplicate_event_code_returns_409_with_clear_message(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_dup@example.com", role="admin"
    )
    headers = {"Authorization": f"Bearer {admin_token}"}

    first_res = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="DUP-CODE-1"),
        headers=headers,
    )
    assert first_res.status_code == 201

    duplicate_res = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="DUP-CODE-1", name="Other Event"),
        headers=headers,
    )

    assert duplicate_res.status_code == 409
    detail = duplicate_res.json().get("detail", "")
    assert isinstance(detail, str) and len(detail) > 0
    assert "event_code" in detail.lower() or "already exists" in detail.lower()


@pytest.mark.parametrize(
    "overrides",
    [
        {"ticket_price": "-0.01"},
        {"ticket_price": -10},
        {"seats_available": -1},
        {"event_code": ""},
        {"event_code": "   "},
        {"name": ""},
        {"name": "   "},
        {"venue": ""},
        {"venue": "   "},
        {"category": ""},
        {"category": "   "},
    ],
)
def test_create_event_invalid_values_return_422(
    client: TestClient,
    db_session: Session,
    overrides: dict[str, object],
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_val@example.com", role="admin"
    )

    response = client.post(
        "/api/events",
        json=_valid_event_payload(**overrides),
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 422


def test_create_event_rejects_naive_datetime_without_timezone(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_naive@example.com", role="admin"
    )
    naive_time = (
        datetime.now(timezone.utc) + timedelta(days=5)
    ).replace(tzinfo=None).isoformat()

    response = client.post(
        "/api/events",
        json=_valid_event_payload(starts_at=naive_time),
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert response.status_code == 422


def test_list_events_requires_login(
    client: TestClient, db_session: Session
) -> None:
    unauth_res = client.get("/api/events")
    assert unauth_res.status_code == 401

    user_token = _register_and_login(
        client, db_session, email="viewer@example.com", role="user"
    )
    auth_res = client.get(
        "/api/events",
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert auth_res.status_code == 200
    assert auth_res.json() == []


def test_list_events_returns_only_upcoming_soonest_first(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_list@example.com", role="admin"
    )
    user_token = _register_and_login(
        client, db_session, email="user_list@example.com", role="user"
    )
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    now = datetime.now(timezone.utc)

    from app.models.event import Event

    past_event = Event(
        event_code="PAST-01",
        name="Past Concert",
        venue="Old Hall",
        category="Music",
        starts_at=now - timedelta(hours=2),
        ticket_price=Decimal("25.00"),
        seats_available=50,
    )
    db_session.add(past_event)
    db_session.commit()

    later_res = client.post(
        "/api/events",
        json=_valid_event_payload(
            event_code="LATER-01",
            name="Later Event",
            starts_at=(now + timedelta(days=5)).isoformat(),
        ),
        headers=admin_headers,
    )
    assert later_res.status_code == 201

    sooner_res = client.post(
        "/api/events",
        json=_valid_event_payload(
            event_code="SOONER-01",
            name="Sooner Event",
            starts_at=(now + timedelta(days=1)).isoformat(),
        ),
        headers=admin_headers,
    )
    assert sooner_res.status_code == 201

    list_res = client.get(
        "/api/events",
        headers={"Authorization": f"Bearer {user_token}"},
    )

    assert list_res.status_code == 200
    events = list_res.json()
    assert [event["event_code"] for event in events] == [
        "SOONER-01",
        "LATER-01",
    ]
    for event in events:
        assert set(event.keys()) == {
            "id",
            "event_code",
            "name",
            "venue",
            "category",
            "starts_at",
            "ticket_price",
            "seats_available",
        }
        parsed = datetime.fromisoformat(event["starts_at"])
        assert parsed.tzinfo is not None
        assert parsed.utcoffset() == timedelta(0)
