from collections.abc import Generator
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
import threading

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session

from app import database
from app.database import Base, get_db
from app.main import create_app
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


def test_concurrent_bookings_never_oversell_or_go_negative(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "concurrent_booking.db"
    engine = database.create_db_engine(f"sqlite:///{db_file.as_posix()}")
    session_factory = database.create_session_factory(engine)
    Base.metadata.create_all(bind=engine)

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    initial_seats = 5
    num_requests = 15

    try:
        setup_db = session_factory()
        try:
            event = Event(
                event_code="CONC-EVT-1",
                name="Concurrent Concert",
                venue="Main Hall",
                category="Music",
                starts_at=datetime.now(timezone.utc) + timedelta(days=5),
                ticket_price=Decimal("30.00"),
                seats_available=initial_seats,
            )
            setup_db.add(event)
            setup_db.commit()
            setup_db.refresh(event)
            event_id = event.id
        finally:
            setup_db.close()

        with TestClient(app) as setup_client:
            tokens: list[str] = []
            for idx in range(num_requests):
                email = f"conc_user_{idx}@example.com"
                reg_res = setup_client.post(
                    "/api/auth/register",
                    json={"email": email, "password": "StrongPassword123"},
                )
                assert reg_res.status_code == 201
                login_res = setup_client.post(
                    "/api/auth/login",
                    json={"email": email, "password": "StrongPassword123"},
                )
                assert login_res.status_code == 200
                tokens.append(login_res.json()["access_token"])

        barrier = threading.Barrier(num_requests)

        def send_booking(token: str) -> tuple[int, int]:
            with TestClient(app, raise_server_exceptions=False) as req_client:
                barrier.wait(timeout=10)
                res = req_client.post(
                    f"/api/events/{event_id}/book",
                    json={"tickets": 1},
                    headers={"Authorization": f"Bearer {token}"},
                )
                booked = res.json()["tickets"] if res.status_code == 201 else 0
                return res.status_code, booked

        with ThreadPoolExecutor(max_workers=num_requests) as pool:
            results = list(pool.map(send_booking, tokens))

        statuses = [status_code for status_code, _ in results]
        assert all(status_code in (201, 409) for status_code in statuses), (
            f"Unexpected status codes: {statuses}"
        )

        succeeded_tickets = sum(booked for _, booked in results)
        assert succeeded_tickets <= initial_seats
        assert succeeded_tickets == initial_seats

        verify_db = session_factory()
        try:
            refreshed_event = (
                verify_db.query(Event).filter(Event.id == event_id).one()
            )
            bookings = (
                verify_db.query(Booking)
                .filter(Booking.event_id == event_id)
                .all()
            )
            db_booked_tickets = sum(b.tickets for b in bookings)

            assert refreshed_event.seats_available >= 0
            assert db_booked_tickets <= initial_seats
            assert db_booked_tickets == succeeded_tickets
            assert refreshed_event.seats_available == (
                initial_seats - db_booked_tickets
            )
        finally:
            verify_db.close()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_my_bookings_requires_login(client: TestClient) -> None:
    response = client.get("/api/bookings/me")
    assert response.status_code == 401


def test_my_bookings_returns_only_own_bookings_newest_first_with_event_details(
    client: TestClient, db_session: Session
) -> None:
    _, alice_token = _register_and_login(
        client, db_session, email="alice_bookings@example.com"
    )
    _, bob_token = _register_and_login(
        client, db_session, email="bob_bookings@example.com"
    )

    event_one = _create_upcoming_event(
        db_session,
        event_code="MY-BOOK-1",
        ticket_price=Decimal("25.00"),
        seats_available=20,
        starts_at=datetime.now(timezone.utc) + timedelta(days=3),
    )
    event_one.name = "First Concert"
    db_session.commit()

    event_two = _create_upcoming_event(
        db_session,
        event_code="MY-BOOK-2",
        ticket_price=Decimal("40.00"),
        seats_available=20,
        starts_at=datetime.now(timezone.utc) + timedelta(days=10),
    )
    event_two.name = "Second Conference"
    db_session.commit()

    b1_res = client.post(
        f"/api/events/{event_one.id}/book",
        json={"tickets": 2},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert b1_res.status_code == 201
    b1_id = b1_res.json()["id"]

    # Backdate Alice's first booking so newest-first ordering is deterministic.
    older_booking = db_session.query(Booking).filter(Booking.id == b1_id).one()
    older_booking.booked_at = datetime.now(timezone.utc) - timedelta(minutes=15)
    db_session.commit()

    b_bob_res = client.post(
        f"/api/events/{event_one.id}/book",
        json={"tickets": 1},
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert b_bob_res.status_code == 201

    b2_res = client.post(
        f"/api/events/{event_two.id}/book",
        json={"tickets": 3},
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert b2_res.status_code == 201
    b2_id = b2_res.json()["id"]

    me_res = client.get(
        "/api/bookings/me",
        headers={"Authorization": f"Bearer {alice_token}"},
    )
    assert me_res.status_code == 200
    items = me_res.json()
    assert [item["id"] for item in items] == [b2_id, b1_id]

    newest, older = items
    assert newest["event_id"] == event_two.id
    assert newest["event_name"] == "Second Conference"
    assert newest["tickets"] == 3
    assert Decimal(str(newest["total_price"])) == Decimal("120.00")
    assert newest["status"] == "confirmed"
    newest_start = datetime.fromisoformat(newest["event_starts_at"])
    assert newest_start.tzinfo is not None
    assert newest_start.utcoffset() == timedelta(0)
    assert newest_start == event_two.starts_at

    assert older["event_id"] == event_one.id
    assert older["event_name"] == "First Concert"
    assert older["tickets"] == 2
    assert Decimal(str(older["total_price"])) == Decimal("50.00")
    older_start = datetime.fromisoformat(older["event_starts_at"])
    assert older_start.tzinfo is not None
    assert older_start.utcoffset() == timedelta(0)
    assert older_start == event_one.starts_at

    bob_res = client.get(
        "/api/bookings/me",
        headers={"Authorization": f"Bearer {bob_token}"},
    )
    assert bob_res.status_code == 200
    assert len(bob_res.json()) == 1
    assert bob_res.json()[0]["id"] == b_bob_res.json()["id"]


def test_many_concurrent_multi_ticket_bookings_never_oversell(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "concurrent_multi_ticket.db"
    engine = database.create_db_engine(f"sqlite:///{db_file.as_posix()}")
    session_factory = database.create_session_factory(engine)
    Base.metadata.create_all(bind=engine)

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    initial_seats = 5
    num_requests = 24
    tickets_per_request = 2

    try:
        setup_db = session_factory()
        try:
            event = Event(
                event_code="CONC-MULTI-1",
                name="Last Few Seats Show",
                venue="Main Hall",
                category="Music",
                starts_at=datetime.now(timezone.utc) + timedelta(days=5),
                ticket_price=Decimal("40.00"),
                seats_available=initial_seats,
            )
            setup_db.add(event)
            setup_db.commit()
            setup_db.refresh(event)
            event_id = event.id
        finally:
            setup_db.close()

        with TestClient(app) as setup_client:
            tokens: list[str] = []
            for idx in range(num_requests):
                email = f"multi_conc_{idx}@example.com"
                reg_res = setup_client.post(
                    "/api/auth/register",
                    json={"email": email, "password": "StrongPassword123"},
                )
                assert reg_res.status_code == 201
                login_res = setup_client.post(
                    "/api/auth/login",
                    json={"email": email, "password": "StrongPassword123"},
                )
                assert login_res.status_code == 200
                tokens.append(login_res.json()["access_token"])

        barrier = threading.Barrier(num_requests)

        def send_booking(token: str) -> tuple[int, int]:
            with TestClient(app, raise_server_exceptions=False) as req_client:
                barrier.wait(timeout=15)
                res = req_client.post(
                    f"/api/events/{event_id}/book",
                    json={"tickets": tickets_per_request},
                    headers={"Authorization": f"Bearer {token}"},
                )
                booked = res.json()["tickets"] if res.status_code == 201 else 0
                return res.status_code, booked

        with ThreadPoolExecutor(max_workers=num_requests) as pool:
            results = list(pool.map(send_booking, tokens))

        statuses = [status_code for status_code, _ in results]
        assert all(status_code in (201, 409) for status_code in statuses), (
            f"Unexpected status codes: {statuses}"
        )

        succeeded_tickets = sum(booked for _, booked in results)
        assert succeeded_tickets <= initial_seats

        verify_db = session_factory()
        try:
            refreshed_event = (
                verify_db.query(Event).filter(Event.id == event_id).one()
            )
            bookings = (
                verify_db.query(Booking)
                .filter(Booking.event_id == event_id)
                .all()
            )
            db_booked_tickets = sum(b.tickets for b in bookings)

            assert refreshed_event.seats_available >= 0
            assert db_booked_tickets <= initial_seats
            assert db_booked_tickets == succeeded_tickets
            assert refreshed_event.seats_available == (
                initial_seats - db_booked_tickets
            )
        finally:
            verify_db.close()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_cancel_booking_requires_login(
    client: TestClient, db_session: Session
) -> None:
    user, token = _register_and_login(
        client, db_session, email="cancel_auth@example.com"
    )
    event = _create_upcoming_event(
        db_session, event_code="CANCEL-AUTH-1", seats_available=10
    )
    book_res = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert book_res.status_code == 201
    booking_id = book_res.json()["id"]

    res = client.post(f"/api/bookings/{booking_id}/cancel")
    assert res.status_code == 401


def test_cancel_booking_owner_succeeds_and_returns_seats(
    client: TestClient, db_session: Session
) -> None:
    user, token = _register_and_login(
        client, db_session, email="cancel_owner@example.com"
    )
    event = _create_upcoming_event(
        db_session,
        event_code="CANCEL-OK-1",
        ticket_price=Decimal("35.00"),
        seats_available=10,
    )
    book_res = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 3},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert book_res.status_code == 201
    booking_id = book_res.json()["id"]

    cancel_res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert cancel_res.status_code == 200
    data = cancel_res.json()
    assert data["id"] == booking_id
    assert data["user_id"] == user.id
    assert data["event_id"] == event.id
    assert data["tickets"] == 3
    assert data["status"] == "cancelled"

    db_session.expire_all()
    refreshed_booking = (
        db_session.query(Booking).filter(Booking.id == booking_id).one()
    )
    refreshed_event = (
        db_session.query(Event).filter(Event.id == event.id).one()
    )
    assert refreshed_booking.status == "cancelled"
    assert refreshed_event.seats_available == 10


def test_cancel_booking_forbidden_for_other_user_and_admin(
    client: TestClient, db_session: Session
) -> None:
    _, owner_token = _register_and_login(
        client, db_session, email="cancel_true_owner@example.com"
    )
    _, other_token = _register_and_login(
        client, db_session, email="cancel_other_user@example.com"
    )
    _, admin_token = _register_and_login(
        client, db_session, email="cancel_admin_user@example.com", role="admin"
    )
    event = _create_upcoming_event(
        db_session, event_code="CANCEL-403-1", seats_available=10
    )
    book_res = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 2},
        headers={"Authorization": f"Bearer {owner_token}"},
    )
    assert book_res.status_code == 201
    booking_id = book_res.json()["id"]

    other_res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {other_token}"},
    )
    assert other_res.status_code == 403

    admin_res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert admin_res.status_code == 403

    db_session.expire_all()
    refreshed_booking = (
        db_session.query(Booking).filter(Booking.id == booking_id).one()
    )
    refreshed_event = (
        db_session.query(Event).filter(Event.id == event.id).one()
    )
    assert refreshed_booking.status == "confirmed"
    assert refreshed_event.seats_available == 8


def test_cancel_missing_booking_returns_404(
    client: TestClient, db_session: Session
) -> None:
    _, token = _register_and_login(
        client, db_session, email="cancel_missing@example.com"
    )

    res = client.post(
        "/api/bookings/99999/cancel",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 404


def test_cancel_booking_twice_returns_409_and_does_not_double_return_seats(
    client: TestClient, db_session: Session
) -> None:
    _, token = _register_and_login(
        client, db_session, email="cancel_twice@example.com"
    )
    event = _create_upcoming_event(
        db_session, event_code="CANCEL-TWICE-1", seats_available=10
    )
    book_res = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 4},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert book_res.status_code == 201
    booking_id = book_res.json()["id"]

    first_cancel = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert first_cancel.status_code == 200

    second_cancel = client.post(
        f"/api/bookings/{booking_id}/cancel",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert second_cancel.status_code == 409

    db_session.expire_all()
    refreshed_event = (
        db_session.query(Event).filter(Event.id == event.id).one()
    )
    assert refreshed_event.seats_available == 10


def test_cancel_booking_after_event_start_returns_409(
    client: TestClient, db_session: Session
) -> None:
    user, token = _register_and_login(
        client, db_session, email="cancel_started@example.com"
    )
    past_event = _create_upcoming_event(
        db_session,
        event_code="CANCEL-PAST-1",
        seats_available=6,
        starts_at=datetime.now(timezone.utc) - timedelta(minutes=30),
    )
    booking = Booking(
        user_id=user.id,
        event_id=past_event.id,
        tickets=2,
        total_price=Decimal("99.98"),
        booked_at=datetime.now(timezone.utc) - timedelta(days=1),
        status="confirmed",
    )
    db_session.add(booking)
    db_session.commit()
    db_session.refresh(booking)

    res = client.post(
        f"/api/bookings/{booking.id}/cancel",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 409

    db_session.expire_all()
    refreshed_booking = (
        db_session.query(Booking).filter(Booking.id == booking.id).one()
    )
    refreshed_event = (
        db_session.query(Event).filter(Event.id == past_event.id).one()
    )
    assert refreshed_booking.status == "confirmed"
    assert refreshed_event.seats_available == 6


def test_concurrent_cancels_return_seats_only_once(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "concurrent_cancel.db"
    engine = database.create_db_engine(f"sqlite:///{db_file.as_posix()}")
    session_factory = database.create_session_factory(engine)
    Base.metadata.create_all(bind=engine)

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    initial_seats = 10
    booked_tickets = 4
    num_requests = 10

    try:
        with TestClient(app) as setup_client:
            reg_res = setup_client.post(
                "/api/auth/register",
                json={
                    "email": "conc_cancel@example.com",
                    "password": "StrongPassword123",
                },
            )
            assert reg_res.status_code == 201
            user_id = reg_res.json()["id"]

            login_res = setup_client.post(
                "/api/auth/login",
                json={
                    "email": "conc_cancel@example.com",
                    "password": "StrongPassword123",
                },
            )
            assert login_res.status_code == 200
            token = login_res.json()["access_token"]

        setup_db = session_factory()
        try:
            event = Event(
                event_code="CONC-CANCEL-1",
                name="Concurrent Cancel Concert",
                venue="Main Hall",
                category="Music",
                starts_at=datetime.now(timezone.utc) + timedelta(days=5),
                ticket_price=Decimal("25.00"),
                seats_available=initial_seats - booked_tickets,
            )
            setup_db.add(event)
            setup_db.flush()
            booking = Booking(
                user_id=user_id,
                event_id=event.id,
                tickets=booked_tickets,
                total_price=Decimal("100.00"),
                booked_at=datetime.now(timezone.utc) - timedelta(hours=1),
                status="confirmed",
            )
            setup_db.add(booking)
            setup_db.commit()
            event_id = event.id
            booking_id = booking.id
        finally:
            setup_db.close()

        barrier = threading.Barrier(num_requests)

        def send_cancel(_: int) -> int:
            with TestClient(app, raise_server_exceptions=False) as req_client:
                barrier.wait(timeout=10)
                res = req_client.post(
                    f"/api/bookings/{booking_id}/cancel",
                    headers={"Authorization": f"Bearer {token}"},
                )
                return res.status_code

        with ThreadPoolExecutor(max_workers=num_requests) as pool:
            statuses = list(pool.map(send_cancel, range(num_requests)))

        assert all(code in (200, 409) for code in statuses), (
            f"Unexpected status codes: {statuses}"
        )
        assert statuses.count(200) == 1
        assert statuses.count(409) == num_requests - 1

        verify_db = session_factory()
        try:
            refreshed_event = (
                verify_db.query(Event).filter(Event.id == event_id).one()
            )
            refreshed_booking = (
                verify_db.query(Booking).filter(Booking.id == booking_id).one()
            )
            assert refreshed_booking.status == "cancelled"
            assert refreshed_event.seats_available == initial_seats
        finally:
            verify_db.close()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_partial_cancel_reduces_tickets_keeps_confirmed_and_returns_seats(
    client: TestClient, db_session: Session
) -> None:
    _, token = _register_and_login(
        client, db_session, email="partial_cancel@example.com"
    )
    event = _create_upcoming_event(
        db_session,
        event_code="PARTIAL-CANCEL-1",
        ticket_price=Decimal("25.50"),
        seats_available=20,
    )
    book_res = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 10},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert book_res.status_code == 201
    booking_id = book_res.json()["id"]

    partial_res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        json={"tickets": 3},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert partial_res.status_code == 200
    partial_data = partial_res.json()
    assert partial_data["id"] == booking_id
    assert partial_data["tickets"] == 7
    assert Decimal(str(partial_data["total_price"])) == Decimal("178.50")
    assert partial_data["status"] == "confirmed"

    db_session.expire_all()
    mid_event = db_session.query(Event).filter(Event.id == event.id).one()
    assert mid_event.seats_available == 13

    final_res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        json={"tickets": 7},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert final_res.status_code == 200
    final_data = final_res.json()
    assert final_data["status"] == "cancelled"

    db_session.expire_all()
    end_event = db_session.query(Event).filter(Event.id == event.id).one()
    assert end_event.seats_available == 20

    after_res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        json={"tickets": 1},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert after_res.status_code == 409


@pytest.mark.parametrize("invalid_tickets", [0, -1, 1.5, "2"])
def test_partial_cancel_rejects_invalid_ticket_counts_with_422(
    client: TestClient,
    db_session: Session,
    invalid_tickets: object,
) -> None:
    _, token = _register_and_login(
        client, db_session, email="partial_invalid@example.com"
    )
    event = _create_upcoming_event(
        db_session, event_code="PARTIAL-422-1", seats_available=10
    )
    book_res = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 5},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert book_res.status_code == 201
    booking_id = book_res.json()["id"]

    res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        json={"tickets": invalid_tickets},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 422

    db_session.expire_all()
    refreshed_booking = (
        db_session.query(Booking).filter(Booking.id == booking_id).one()
    )
    refreshed_event = (
        db_session.query(Event).filter(Event.id == event.id).one()
    )
    assert refreshed_booking.tickets == 5
    assert refreshed_booking.status == "confirmed"
    assert refreshed_event.seats_available == 5


def test_partial_cancel_rejects_more_tickets_than_booked_with_409(
    client: TestClient, db_session: Session
) -> None:
    _, token = _register_and_login(
        client, db_session, email="partial_too_many@example.com"
    )
    event = _create_upcoming_event(
        db_session, event_code="PARTIAL-409-1", seats_available=10
    )
    book_res = client.post(
        f"/api/events/{event.id}/book",
        json={"tickets": 4},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert book_res.status_code == 201
    booking_id = book_res.json()["id"]

    res = client.post(
        f"/api/bookings/{booking_id}/cancel",
        json={"tickets": 5},
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 409

    db_session.expire_all()
    refreshed_booking = (
        db_session.query(Booking).filter(Booking.id == booking_id).one()
    )
    refreshed_event = (
        db_session.query(Event).filter(Event.id == event.id).one()
    )
    assert refreshed_booking.tickets == 4
    assert refreshed_booking.status == "confirmed"
    assert refreshed_event.seats_available == 6


def test_concurrent_partial_cancels_conserve_seats_and_never_over_return(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "concurrent_partial_cancel.db"
    engine = database.create_db_engine(f"sqlite:///{db_file.as_posix()}")
    session_factory = database.create_session_factory(engine)
    Base.metadata.create_all(bind=engine)

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    capacity = 20
    booked_tickets = 10
    cancel_per_request = 4
    num_requests = 5

    try:
        with TestClient(app) as setup_client:
            reg_res = setup_client.post(
                "/api/auth/register",
                json={
                    "email": "conc_partial_cancel@example.com",
                    "password": "StrongPassword123",
                },
            )
            assert reg_res.status_code == 201
            user_id = reg_res.json()["id"]

            login_res = setup_client.post(
                "/api/auth/login",
                json={
                    "email": "conc_partial_cancel@example.com",
                    "password": "StrongPassword123",
                },
            )
            assert login_res.status_code == 200
            token = login_res.json()["access_token"]

        setup_db = session_factory()
        try:
            event = Event(
                event_code="CONC-PARTIAL-1",
                name="Concurrent Partial Cancel",
                venue="Main Hall",
                category="Music",
                starts_at=datetime.now(timezone.utc) + timedelta(days=5),
                ticket_price=Decimal("20.00"),
                seats_available=capacity - booked_tickets,
            )
            setup_db.add(event)
            setup_db.flush()
            booking = Booking(
                user_id=user_id,
                event_id=event.id,
                tickets=booked_tickets,
                total_price=Decimal("200.00"),
                booked_at=datetime.now(timezone.utc) - timedelta(hours=1),
                status="confirmed",
            )
            setup_db.add(booking)
            setup_db.commit()
            event_id = event.id
            booking_id = booking.id
        finally:
            setup_db.close()

        barrier = threading.Barrier(num_requests)

        def send_partial_cancel(_: int) -> int:
            with TestClient(app, raise_server_exceptions=False) as req_client:
                barrier.wait(timeout=10)
                res = req_client.post(
                    f"/api/bookings/{booking_id}/cancel",
                    json={"tickets": cancel_per_request},
                    headers={"Authorization": f"Bearer {token}"},
                )
                return res.status_code

        with ThreadPoolExecutor(max_workers=num_requests) as pool:
            statuses = list(pool.map(send_partial_cancel, range(num_requests)))

        assert all(code in (200, 409) for code in statuses), (
            f"Unexpected status codes: {statuses}"
        )
        succeeded = statuses.count(200)
        assert 1 <= succeeded <= 2

        verify_db = session_factory()
        try:
            refreshed_event = (
                verify_db.query(Event).filter(Event.id == event_id).one()
            )
            refreshed_booking = (
                verify_db.query(Booking).filter(Booking.id == booking_id).one()
            )
            returned_seats = succeeded * cancel_per_request
            assert refreshed_booking.status == "confirmed"
            assert refreshed_booking.tickets == booked_tickets - returned_seats
            assert (
                refreshed_event.seats_available
                == (capacity - booked_tickets) + returned_seats
            )
            assert refreshed_event.seats_available <= capacity
        finally:
            verify_db.close()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
