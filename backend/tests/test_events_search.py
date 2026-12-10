from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.event import Event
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


def _seed_events(db_session: Session) -> dict[str, datetime]:
    now = datetime.now(timezone.utc)
    base_day = (now + timedelta(days=30)).date()

    def utc_at(day_offset: int, hour: int = 12, minute: int = 0) -> datetime:
        day = base_day + timedelta(days=day_offset)
        return datetime(
            day.year, day.month, day.day, hour, minute, tzinfo=timezone.utc
        )

    events = [
        Event(
            event_code="PAST-SUMMIT",
            name="Past Python Summit",
            venue="Grand Hall",
            category="Conference",
            starts_at=now - timedelta(days=2),
            ticket_price=Decimal("30.00"),
            seats_available=50,
        ),
        Event(
            event_code="BEFORE-WINDOW",
            name="Early Tech Meetup",
            venue="City Hall",
            category="Conference",
            starts_at=utc_at(-1, 23, 59),
            ticket_price=Decimal("25.00"),
            seats_available=40,
        ),
        Event(
            event_code="START-WINDOW",
            name="Python Summit 2027",
            venue="Grand Hall",
            category="Conference",
            starts_at=utc_at(0, 0, 0),
            ticket_price=Decimal("25.00"),
            seats_available=100,
        ),
        Event(
            event_code="MID-JAZZ",
            name="Midnight Jazz Night",
            venue="Blue Note Arena",
            category="Music",
            starts_at=utc_at(3, 20, 0),
            ticket_price=Decimal("50.00"),
            seats_available=80,
        ),
        Event(
            event_code="END-WINDOW",
            name="Python Workshop",
            venue="Grand Annex Hall",
            category="Conference",
            starts_at=utc_at(5, 23, 30),
            ticket_price=Decimal("50.01"),
            seats_available=60,
        ),
        Event(
            event_code="AFTER-WINDOW",
            name="Cheap Comedy Show",
            venue="Downtown Club",
            category="Comedy",
            starts_at=utc_at(6, 0, 1),
            ticket_price=Decimal("24.99"),
            seats_available=120,
        ),
    ]
    db_session.add_all(events)
    db_session.commit()

    return {
        "now": now,
        "window_start": utc_at(0, 0, 0),
        "window_end": utc_at(5, 23, 30),
    }


def test_search_events_requires_login(client: TestClient) -> None:
    response = client.get("/api/events/search")
    assert response.status_code == 401


def test_search_events_partial_case_insensitive_name_and_venue(
    client: TestClient, db_session: Session
) -> None:
    _seed_events(db_session)
    token = _register_and_login(
        client, db_session, email="search_name@example.com"
    )
    headers = {"Authorization": f"Bearer {token}"}

    by_name = client.get(
        "/api/events/search", params={"name": "python"}, headers=headers
    )
    assert by_name.status_code == 200
    assert [evt["event_code"] for evt in by_name.json()] == [
        "START-WINDOW",
        "END-WINDOW",
    ]

    by_venue = client.get(
        "/api/events/search", params={"venue": "HALL"}, headers=headers
    )
    assert by_venue.status_code == 200
    assert [evt["event_code"] for evt in by_venue.json()] == [
        "BEFORE-WINDOW",
        "START-WINDOW",
        "END-WINDOW",
    ]


def test_search_events_by_category(
    client: TestClient, db_session: Session
) -> None:
    _seed_events(db_session)
    token = _register_and_login(
        client, db_session, email="search_cat@example.com"
    )

    response = client.get(
        "/api/events/search",
        params={"category": "Music"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert [evt["event_code"] for evt in response.json()] == ["MID-JAZZ"]


def test_search_events_date_from_and_date_to_inclusive(
    client: TestClient, db_session: Session
) -> None:
    dates = _seed_events(db_session)
    token = _register_and_login(
        client, db_session, email="search_dates@example.com"
    )
    headers = {"Authorization": f"Bearer {token}"}

    start_date = dates["window_start"].date().isoformat()
    end_date = dates["window_end"].date().isoformat()

    range_res = client.get(
        "/api/events/search",
        params={"date_from": start_date, "date_to": end_date},
        headers=headers,
    )
    assert range_res.status_code == 200
    assert [evt["event_code"] for evt in range_res.json()] == [
        "START-WINDOW",
        "MID-JAZZ",
        "END-WINDOW",
    ]

    same_day_res = client.get(
        "/api/events/search",
        params={"date_from": start_date, "date_to": start_date},
        headers=headers,
    )
    assert same_day_res.status_code == 200
    assert [evt["event_code"] for evt in same_day_res.json()] == [
        "START-WINDOW"
    ]


def test_search_events_min_price_and_max_price(
    client: TestClient, db_session: Session
) -> None:
    _seed_events(db_session)
    token = _register_and_login(
        client, db_session, email="search_price@example.com"
    )

    response = client.get(
        "/api/events/search",
        params={"min_price": "25.00", "max_price": "50.00"},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert [evt["event_code"] for evt in response.json()] == [
        "BEFORE-WINDOW",
        "START-WINDOW",
        "MID-JAZZ",
    ]


def test_search_events_combined_filters(
    client: TestClient, db_session: Session
) -> None:
    dates = _seed_events(db_session)
    token = _register_and_login(
        client, db_session, email="search_combined@example.com"
    )

    response = client.get(
        "/api/events/search",
        params={
            "name": "python",
            "venue": "grand",
            "category": "Conference",
            "date_from": dates["window_start"].date().isoformat(),
            "date_to": dates["window_end"].date().isoformat(),
            "min_price": "20.00",
            "max_price": "30.00",
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert [evt["event_code"] for evt in response.json()] == ["START-WINDOW"]


def test_search_events_reversed_ranges_return_422(
    client: TestClient, db_session: Session
) -> None:
    dates = _seed_events(db_session)
    token = _register_and_login(
        client, db_session, email="search_422@example.com"
    )
    headers = {"Authorization": f"Bearer {token}"}

    reversed_dates = client.get(
        "/api/events/search",
        params={
            "date_from": dates["window_end"].date().isoformat(),
            "date_to": dates["window_start"].date().isoformat(),
        },
        headers=headers,
    )
    reversed_prices = client.get(
        "/api/events/search",
        params={"min_price": "100.00", "max_price": "20.00"},
        headers=headers,
    )

    assert reversed_dates.status_code == 422
    assert reversed_prices.status_code == 422


def test_search_events_excludes_past_events_even_within_date_from(
    client: TestClient, db_session: Session
) -> None:
    dates = _seed_events(db_session)
    token = _register_and_login(
        client, db_session, email="search_past@example.com"
    )
    past_start = (dates["now"] - timedelta(days=5)).date().isoformat()

    response = client.get(
        "/api/events/search",
        params={
            "name": "summit",
            "venue": "grand",
            "date_from": past_start,
        },
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert [evt["event_code"] for evt in response.json()] == ["START-WINDOW"]
