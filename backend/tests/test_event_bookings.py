from datetime import datetime, timedelta, timezone
from decimal import Decimal
import json

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User


def _register_and_login(
    client: TestClient,
    db_session: Session,
    *,
    email: str,
    password: str = "StrongPassword123",
    role: str = "user",
) -> tuple[User, str]:
    reg_res = client.post(
        "/api/auth/register",
        json={"email": email, "password": password},
    )
    assert reg_res.status_code == 201

    user = db_session.query(User).filter(User.email == email).one()
    if role != "user":
        user.role = role
        db_session.commit()
        db_session.refresh(user)

    login_res = client.post(
        "/api/auth/login",
        json={"email": email, "password": password},
    )
    assert login_res.status_code == 200
    return user, login_res.json()["access_token"]


def _create_event(db_session: Session, *, event_code: str) -> Event:
    event = Event(
        event_code=event_code,
        name="Admin Roster Event",
        venue="Main Arena",
        category="Conference",
        starts_at=datetime.now(timezone.utc) + timedelta(days=7),
        ticket_price=Decimal("40.00"),
        seats_available=50,
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    return event


def test_event_bookings_requires_admin(
    client: TestClient, db_session: Session
) -> None:
    _, user_token = _register_and_login(
        client, db_session, email="roster_user@example.com", role="user"
    )
    event = _create_event(db_session, event_code="ROSTER-AUTH-1")

    unauth_res = client.get(f"/api/events/{event.id}/bookings")
    user_res = client.get(
        f"/api/events/{event.id}/bookings",
        headers={"Authorization": f"Bearer {user_token}"},
    )

    assert unauth_res.status_code == 401
    assert user_res.status_code == 403


def test_event_bookings_missing_event_returns_404(
    client: TestClient, db_session: Session
) -> None:
    _, admin_token = _register_and_login(
        client, db_session, email="roster_admin_404@example.com", role="admin"
    )

    res = client.get(
        "/api/events/99999/bookings",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert res.status_code == 404


def test_event_bookings_empty_event_returns_zero_total_and_empty_list(
    client: TestClient, db_session: Session
) -> None:
    _, admin_token = _register_and_login(
        client, db_session, email="roster_admin_empty@example.com", role="admin"
    )
    event = _create_event(db_session, event_code="ROSTER-EMPTY-1")

    res = client.get(
        f"/api/events/{event.id}/bookings",
        headers={"Authorization": f"Bearer {admin_token}"},
    )

    assert res.status_code == 200
    assert res.json() == {
        "total_confirmed_tickets": 0,
        "bookings": [],
    }


def test_event_bookings_lists_newest_first_excludes_cancelled_from_total_and_hides_hashes(
    client: TestClient, db_session: Session
) -> None:
    _, admin_token = _register_and_login(
        client, db_session, email="roster_admin@example.com", role="admin"
    )
    alice, alice_token = _register_and_login(
        client, db_session, email="roster_alice@example.com"
    )
    bob, bob_token = _register_and_login(
        client, db_session, email="roster_bob@example.com"
    )
    charlie, charlie_token = _register_and_login(
        client, db_session, email="roster_charlie@example.com"
    )

    target_event = _create_event(db_session, event_code="ROSTER-LIST-1")
    other_event = _create_event(db_session, event_code="ROSTER-OTHER-1")

    # Confirmed older booking (Alice: 2 tickets)
    b_alice = client.post(
        f"/api/events/{target_event.id}/book",
        json={"tickets": 2},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert b_alice.status_code == 201
    b_alice_id = b_alice.json()["id"]

    # Cancelled middle booking (Bob: 4 tickets - must appear in list, NOT in total)
    b_bob = client.post(
        f"/api/events/{target_event.id}/book",
        json={"tickets": 4},
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert b_bob.status_code == 201
    b_bob_id = b_bob.json()["id"]
    cancel_bob = client.post(
        f"/api/bookings/{b_bob_id}/cancel",
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert cancel_bob.status_code == 200

    # Confirmed newest booking (Charlie: 3 tickets)
    b_charlie = client.post(
        f"/api/events/{target_event.id}/book",
        json={"tickets": 3},
        headers={"Authorization": f"Bearer {charlie_token}"},
    )
    assert b_charlie.status_code == 201
    b_charlie_id = b_charlie.json()["id"]

    # Booking on another event (Alice: 5 tickets - must not be included)
    b_other = client.post(
        f"/api/events/{other_event.id}/book",
        json={"tickets": 5},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert b_other.status_code == 201

    # Set deterministic booked_at timestamps so newest-first ordering is exact
    base_time = datetime.now(timezone.utc) - timedelta(hours=1)
    for booking_id, offset_minutes in [
        (b_alice_id, 0),
        (b_bob_id, 10),
        (b_charlie_id, 20),
    ]:
        row = db_session.query(Booking).filter(Booking.id == booking_id).one()
        row.booked_at = base_time + timedelta(minutes=offset_minutes)
    db_session.commit()

    res = client.get(
        f"/api/events/{target_event.id}/bookings",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200
    payload = res.json()

    assert payload["total_confirmed_tickets"] == 5
    items = payload["bookings"]
    assert [item["id"] for item in items] == [b_charlie_id, b_bob_id, b_alice_id]

    assert items[0]["user_email"] == "roster_charlie@example.com"
    assert items[0]["tickets"] == 3
    assert Decimal(str(items[0]["total_price"])) == Decimal("120.00")
    assert items[0]["status"] == "confirmed"
    parsed_booked_at = datetime.fromisoformat(items[0]["booked_at"])
    assert parsed_booked_at.tzinfo is not None
    assert parsed_booked_at.utcoffset() == timedelta(0)

    assert items[1]["user_email"] == "roster_bob@example.com"
    assert items[1]["tickets"] == 4
    assert Decimal(str(items[1]["total_price"])) == Decimal("160.00")
    assert items[1]["status"] == "cancelled"

    assert items[2]["user_email"] == "roster_alice@example.com"
    assert items[2]["tickets"] == 2
    assert Decimal(str(items[2]["total_price"])) == Decimal("80.00")
    assert items[2]["status"] == "confirmed"

    raw_text = json.dumps(payload)
    assert alice.hashed_password not in raw_text
    assert bob.hashed_password not in raw_text
    assert charlie.hashed_password not in raw_text
    for item in items:
        assert "hashed_password" not in item
        assert "password" not in item
