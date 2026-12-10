from datetime import datetime, timedelta, timezone
from decimal import Decimal

from fastapi.testclient import TestClient
import pytest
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


def _create_upcoming_event(
    db_session: Session,
    *,
    event_code: str = "BOOK-EVT-1",
    ticket_price: Decimal = Decimal("49.99"),
    seats_available: int = 10,
    starts_at: datetime | None = None,
) -> Event:
    event = Event(
        event_code=event_code,
        name="Booking Concert",
        venue="Grand Hall",
        category="Music",
        starts_at=starts_at or (datetime.now(timezone.utc) + timedelta(days=5)),
        ticket_price=ticket_price,
        seats_available=seats_available,
    )
    db_session.add(event)
    db_session.commit()
    db_session.refresh(event)
    return event


def test_book_event_requires_login(
    client: TestClient, db_session: Session
) -> None:
    event = _create_upcoming_event(db_session, event_code="BOOK-AUTH-1")

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 1},
    )

    assert response.status_code == 401


def test_book_event_success_stores_booking_and_reduces_seats(
    client: TestClient, db_session: Session
) -> None:
    user, token = _register_and_login(
        client, db_session, email="booker1@example.com"
    )
    event = _create_upcoming_event(
        db_session,
        event_code="BOOK-OK-1",
        ticket_price=Decimal("49.99"),
        seats_available=10,
    )

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 3},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["user_id"] == user.id
    assert data["event_id"] == event.id
    assert data["tickets"] == 3
    assert Decimal(str(data["total_price"])) == Decimal("149.97")
    assert data["status"] == "confirmed"
    parsed_booked_at = datetime.fromisoformat(data["booked_at"])
    assert parsed_booked_at.tzinfo is not None
    assert parsed_booked_at.utcoffset() == timedelta(0)

    db_session.expire_all()
    refreshed_event = db_session.query(Event).filter(Event.id == event.id).one()
    assert refreshed_event.seats_available == 7

    booking = db_session.query(Booking).filter(Booking.id == data["id"]).one()
    assert booking.user_id == user.id
    assert booking.event_id == event.id
    assert booking.tickets == 3
    assert booking.total_price == Decimal("149.97")
    assert booking.status == "confirmed"
    assert booking.booked_at.tzinfo is not None
    assert booking.booked_at.utcoffset() == timedelta(0)


@pytest.mark.parametrize("invalid_tickets", [0, -1, -5, 1.5, "2"])
def test_book_event_rejects_invalid_ticket_counts_and_keeps_seats(
    client: TestClient,
    db_session: Session,
    invalid_tickets: object,
) -> None:
    _, token = _register_and_login(
        client, db_session, email="booker_invalid@example.com"
    )
    event = _create_upcoming_event(
        db_session,
        event_code="BOOK-INVALID-1",
        seats_available=10,
    )

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": invalid_tickets},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 422
    assert "detail" in response.json()

    db_session.expire_all()
    refreshed_event = db_session.query(Event).filter(Event.id == event.id).one()
    assert refreshed_event.seats_available == 10
    assert (
        db_session.query(Booking).filter(Booking.event_id == event.id).count()
        == 0
    )


def test_book_event_rejects_more_tickets_than_available(
    client: TestClient, db_session: Session
) -> None:
    _, token = _register_and_login(
        client, db_session, email="booker_over@example.com"
    )
    event = _create_upcoming_event(
        db_session,
        event_code="BOOK-OVER-1",
        seats_available=4,
    )

    response = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 5},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 409
    detail = response.json().get("detail", "")
    assert isinstance(detail, str) and len(detail) > 0
    assert "seat" in detail.lower() or "available" in detail.lower()

    db_session.expire_all()
    refreshed_event = db_session.query(Event).filter(Event.id == event.id).one()
    assert refreshed_event.seats_available == 4
    assert (
        db_session.query(Booking).filter(Booking.event_id == event.id).count()
        == 0
    )


def test_book_event_rejects_past_event(
    client: TestClient, db_session: Session
) -> None:
    _, token = _register_and_login(
        client, db_session, email="booker_past@example.com"
    )
    past_event = _create_upcoming_event(
        db_session,
        event_code="BOOK-PAST-1",
        seats_available=10,
        starts_at=datetime.now(timezone.utc) - timedelta(hours=2),
    )

    response = client.post(
        f"/api/events/{past_event.id}/book",
        json={"tickets": 2},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code in (400, 409)
    detail = response.json().get("detail", "")
    assert isinstance(detail, str) and "past" in detail.lower()

    db_session.expire_all()
    refreshed = db_session.query(Event).filter(Event.id == past_event.id).one()
    assert refreshed.seats_available == 10
    assert (
        db_session.query(Booking)
        .filter(Booking.event_id == past_event.id)
        .count()
        == 0
    )


def test_book_missing_event_returns_404(
    client: TestClient, db_session: Session
) -> None:
    _, token = _register_and_login(
        client, db_session, email="booker_missing@example.com"
    )

    response = client.post(
        "/api/events/99999/book",
        json={"tickets": 1},
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 404


def test_changing_event_price_later_does_not_change_booking_total_price(
    client: TestClient, db_session: Session
) -> None:
    _, admin_token = _register_and_login(
        client, db_session, email="admin_price_lock@example.com", role="admin"
    )
    _, user_token = _register_and_login(
        client, db_session, email="user_price_lock@example.com", role="user"
    )
    event = _create_upcoming_event(
        db_session,
        event_code="PRICE-LOCK-1",
        ticket_price=Decimal("40.00"),
        seats_available=20,
    )

    book_res = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers={"Authorization": f"Bearer {user_token}"},
    )
    assert book_res.status_code == 201
    booking_id = book_res.json()["id"]
    assert Decimal(str(book_res.json()["total_price"])) == Decimal("80.00")

    update_res = client.put(
        f"/api/events/{event.id}",
        json={
            "event_code": event.event_code,
            "name": event.name,
            "venue": event.venue,
            "category": event.category,
            "starts_at": event.starts_at.isoformat(),
            "ticket_price": "120.00",
            "seats_available": 18,
        },
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert update_res.status_code == 200

    db_session.expire_all()
    booking = db_session.query(Booking).filter(Booking.id == booking_id).one()
    assert booking.total_price == Decimal("80.00")
