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


def test_update_event_requires_admin(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_put_auth@example.com", role="admin"
    )
    user_token = _register_and_login(
        client, db_session, email="user_put_auth@example.com", role="user"
    )
    create_res = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="PUT-AUTH-1"),
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert create_res.status_code == 201
    event_id = create_res.json()["id"]

    unauth_res = client.put(
        f"/api/events/{event_id}",
        json=_valid_event_payload(event_code="PUT-AUTH-1"),
    )
    user_res = client.put(
        f"/api/events/{event_id}",
        json=_valid_event_payload(event_code="PUT-AUTH-1"),
        headers={"Authorization": f"Bearer {user_token}"},
    )

    assert unauth_res.status_code == 401
    assert user_res.status_code == 403


def test_delete_event_requires_admin(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_del_auth@example.com", role="admin"
    )
    user_token = _register_and_login(
        client, db_session, email="user_del_auth@example.com", role="user"
    )
    create_res = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="DEL-AUTH-1"),
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert create_res.status_code == 201
    event_id = create_res.json()["id"]

    unauth_res = client.delete(f"/api/events/{event_id}")
    user_res = client.delete(
        f"/api/events/{event_id}",
        headers={"Authorization": f"Bearer {user_token}"},
    )

    assert unauth_res.status_code == 401
    assert user_res.status_code == 403


def test_update_and_delete_missing_event_return_404(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_missing@example.com", role="admin"
    )
    headers = {"Authorization": f"Bearer {admin_token}"}

    put_res = client.put(
        "/api/events/99999",
        json=_valid_event_payload(event_code="MISSING-1"),
        headers=headers,
    )
    del_res = client.delete("/api/events/99999", headers=headers)

    assert put_res.status_code == 404
    assert del_res.status_code == 404


def test_update_event_keeping_own_code_succeeds(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_keep_code@example.com", role="admin"
    )
    headers = {"Authorization": f"Bearer {admin_token}"}
    create_res = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="KEEP-CODE-1"),
        headers=headers,
    )
    assert create_res.status_code == 201
    event_id = create_res.json()["id"]

    new_time = (datetime.now(timezone.utc) + timedelta(days=14)).isoformat()
    update_res = client.put(
        f"/api/events/{event_id}",
        json=_valid_event_payload(
            event_code="KEEP-CODE-1",
            name="Updated Summit",
            venue="Auditorium B",
            category="Workshop",
            starts_at=new_time,
            ticket_price="79.50",
            seats_available=80,
        ),
        headers=headers,
    )

    assert update_res.status_code == 200
    data = update_res.json()
    assert data["id"] == event_id
    assert data["event_code"] == "KEEP-CODE-1"
    assert data["name"] == "Updated Summit"
    assert data["venue"] == "Auditorium B"
    assert data["category"] == "Workshop"
    assert Decimal(str(data["ticket_price"])) == Decimal("79.50")
    assert data["seats_available"] == 80
    parsed = datetime.fromisoformat(data["starts_at"])
    assert parsed.tzinfo is not None
    assert parsed.utcoffset() == timedelta(0)


def test_update_event_changing_to_another_events_code_returns_409(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_conflict@example.com", role="admin"
    )
    headers = {"Authorization": f"Bearer {admin_token}"}

    res_a = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="CODE-A"),
        headers=headers,
    )
    res_b = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="CODE-B"),
        headers=headers,
    )
    assert res_a.status_code == 201
    assert res_b.status_code == 201
    event_b_id = res_b.json()["id"]

    conflict_res = client.put(
        f"/api/events/{event_b_id}",
        json=_valid_event_payload(event_code="CODE-A", name="Changed"),
        headers=headers,
    )

    assert conflict_res.status_code == 409


def test_delete_event_without_bookings_succeeds(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_del_ok@example.com", role="admin"
    )
    headers = {"Authorization": f"Bearer {admin_token}"}
    create_res = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="DEL-OK-1"),
        headers=headers,
    )
    assert create_res.status_code == 201
    event_id = create_res.json()["id"]

    del_res = client.delete(f"/api/events/{event_id}", headers=headers)
    assert del_res.status_code == 204

    from app.models.event import Event

    db_session.expire_all()
    assert db_session.query(Event).filter(Event.id == event_id).first() is None

    again_res = client.delete(f"/api/events/{event_id}", headers=headers)
    assert again_res.status_code == 404

    list_res = client.get("/api/events", headers=headers)
    assert list_res.status_code == 200
    assert all(evt["id"] != event_id for evt in list_res.json())


def test_delete_event_with_confirmed_booking_returns_409_and_keeps_history(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_del_booked@example.com", role="admin"
    )
    user_token = _register_and_login(
        client, db_session, email="booker@example.com", role="user"
    )
    user = db_session.query(User).filter(User.email == "booker@example.com").one()

    headers = {"Authorization": f"Bearer {admin_token}"}
    create_res = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="BOOKED-EVT-1"),
        headers=headers,
    )
    assert create_res.status_code == 201
    event_id = create_res.json()["id"]

    from app.models.booking import Booking
    from app.models.event import Event

    cancelled_booking = Booking(
        user_id=user.id,
        event_id=event_id,
        tickets=1,
        total_price=Decimal("49.99"),
        booked_at=datetime.now(timezone.utc) - timedelta(hours=2),
        status="cancelled",
    )
    confirmed_booking = Booking(
        user_id=user.id,
        event_id=event_id,
        tickets=2,
        total_price=Decimal("99.98"),
        booked_at=datetime.now(timezone.utc) - timedelta(hours=1),
        status="confirmed",
    )
    db_session.add_all([cancelled_booking, confirmed_booking])
    db_session.commit()

    del_res = client.delete(f"/api/events/{event_id}", headers=headers)
    assert del_res.status_code == 409

    db_session.expire_all()
    refreshed = db_session.query(Event).filter(Event.id == event_id).first()
    assert refreshed is not None
    assert refreshed.deleted_at is None
    assert (
        db_session.query(Booking)
        .filter(Booking.event_id == event_id)
        .count()
        == 2
    )

    # Confirm the event stays bookable and listed by normal users
    list_res = client.get(
        "/api/events", headers={"Authorization": f"Bearer {user_token}"}
    )
    assert any(evt["id"] == event_id for evt in list_res.json())


def test_delete_event_with_only_cancelled_bookings_soft_deletes_and_enforces_rules(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_soft_del@example.com", role="admin"
    )
    user_token = _register_and_login(
        client, db_session, email="user_soft_del@example.com", role="user"
    )
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    user_headers = {"Authorization": f"Bearer {user_token}"}

    target_res = client.post(
        "/api/events",
        json=_valid_event_payload(
            event_code="SOFT-DEL-1", name="Soft Deleted Show"
        ),
        headers=admin_headers,
    )
    other_res = client.post(
        "/api/events",
        json=_valid_event_payload(
            event_code="ACTIVE-EVT-1", name="Active Other Show"
        ),
        headers=admin_headers,
    )
    assert target_res.status_code == 201
    assert other_res.status_code == 201
    target_id = target_res.json()["id"]
    other_id = other_res.json()["id"]

    book_res = client.post(
        f"/api/events/{target_id}/book",
        json={"tickets": 2},
        headers=user_headers,
    )
    assert book_res.status_code == 201
    booking_id = book_res.json()["id"]

    cancel_res = client.post(
        f"/api/bookings/{booking_id}/cancel", headers=user_headers
    )
    assert cancel_res.status_code == 200

    del_res = client.delete(
        f"/api/events/{target_id}", headers=admin_headers
    )
    assert del_res.status_code == 204
    assert del_res.content == b""

    from app.models.event import Event

    db_session.expire_all()
    soft_deleted = db_session.query(Event).filter(Event.id == target_id).first()
    assert soft_deleted is not None
    assert soft_deleted.deleted_at is not None
    assert soft_deleted.deleted_at.tzinfo is not None
    assert soft_deleted.deleted_at.utcoffset() == timedelta(0)

    # Not in list or search
    list_res = client.get("/api/events", headers=user_headers)
    assert list_res.status_code == 200
    assert [evt["id"] for evt in list_res.json()] == [other_id]

    search_res = client.get(
        "/api/events/search",
        params={"name": "Soft Deleted"},
        headers=user_headers,
    )
    assert search_res.status_code == 200
    assert search_res.json() == []

    # Booking, updating, adding seats, and deleting again return 404
    assert (
        client.post(
            f"/api/events/{target_id}/book",
            json={"tickets": 1},
            headers=user_headers,
        ).status_code
        == 404
    )
    assert (
        client.put(
            f"/api/events/{target_id}",
            json=_valid_event_payload(event_code="SOFT-DEL-1", name="Edited"),
            headers=admin_headers,
        ).status_code
        == 404
    )
    assert (
        client.post(
            f"/api/events/{target_id}/add-seats",
            json={"seats": 5},
            headers=admin_headers,
        ).status_code
        == 404
    )
    assert (
        client.delete(
            f"/api/events/{target_id}", headers=admin_headers
        ).status_code
        == 404
    )

    # Still shows in user's My Bookings
    my_bookings_res = client.get("/api/bookings/me", headers=user_headers)
    assert my_bookings_res.status_code == 200
    my_items = my_bookings_res.json()
    assert len(my_items) == 1
    assert my_items[0]["id"] == booking_id
    assert my_items[0]["event_id"] == target_id
    assert my_items[0]["event_name"] == "Soft Deleted Show"
    assert my_items[0]["status"] == "cancelled"

    # event_code remains reserved
    reuse_create = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="SOFT-DEL-1"),
        headers=admin_headers,
    )
    assert reuse_create.status_code == 409

    reuse_update = client.put(
        f"/api/events/{other_id}",
        json=_valid_event_payload(event_code="SOFT-DEL-1"),
        headers=admin_headers,
    )
    assert reuse_update.status_code == 409


@pytest.mark.parametrize("with_cancelled_booking", [False, True])
def test_booking_cannot_be_created_while_event_is_being_deleted(
    tmp_path: Path, with_cancelled_booking: bool
) -> None:
    db_file = tmp_path / f"race_delete_book_{with_cancelled_booking}.db"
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

    try:
        from app.models.booking import Booking
        from app.models.event import Event

        with TestClient(app) as setup_client:
            for email in (
                "race_admin@example.com",
                "race_user@example.com",
            ):
                reg_res = setup_client.post(
                    "/api/auth/register",
                    json={"email": email, "password": "StrongPassword123"},
                )
                assert reg_res.status_code == 201

            setup_db = session_factory()
            try:
                admin = (
                    setup_db.query(User)
                    .filter(User.email == "race_admin@example.com")
                    .one()
                )
                admin.role = "admin"
                user = (
                    setup_db.query(User)
                    .filter(User.email == "race_user@example.com")
                    .one()
                )
                user_id = user.id
                setup_db.commit()
            finally:
                setup_db.close()

            admin_token = setup_client.post(
                "/api/auth/login",
                json={
                    "email": "race_admin@example.com",
                    "password": "StrongPassword123",
                },
            ).json()["access_token"]
            user_token = setup_client.post(
                "/api/auth/login",
                json={
                    "email": "race_user@example.com",
                    "password": "StrongPassword123",
                },
            ).json()["access_token"]

        for trial in range(5):
            trial_db = session_factory()
            try:
                event = Event(
                    event_code=f"RACE-{with_cancelled_booking}-{trial}",
                    name="Race Event",
                    venue="Main Hall",
                    category="Music",
                    starts_at=datetime.now(timezone.utc) + timedelta(days=5),
                    ticket_price=Decimal("30.00"),
                    seats_available=10,
                )
                trial_db.add(event)
                trial_db.flush()
                if with_cancelled_booking:
                    trial_db.add(
                        Booking(
                            user_id=user_id,
                            event_id=event.id,
                            tickets=1,
                            total_price=Decimal("30.00"),
                            booked_at=datetime.now(timezone.utc)
                            - timedelta(hours=1),
                            status="cancelled",
                        )
                    )
                trial_db.commit()
                event_id = event.id
            finally:
                trial_db.close()

            barrier = threading.Barrier(2)

            def run_delete() -> int:
                with TestClient(app, raise_server_exceptions=False) as c:
                    barrier.wait(timeout=10)
                    return c.delete(
                        f"/api/events/{event_id}",
                        headers={"Authorization": f"Bearer {admin_token}"},
                    ).status_code

            def run_book() -> int:
                with TestClient(app, raise_server_exceptions=False) as c:
                    barrier.wait(timeout=10)
                    return c.post(
                        f"/api/events/{event_id}/book",
                        json={"tickets": 1},
                        headers={"Authorization": f"Bearer {user_token}"},
                    ).status_code

            with ThreadPoolExecutor(max_workers=2) as pool:
                fut_del = pool.submit(run_delete)
                fut_book = pool.submit(run_book)
                del_status = fut_del.result()
                book_status = fut_book.result()

            assert del_status in (204, 409), f"Unexpected delete status: {del_status}"
            assert book_status in (201, 404, 409), (
                f"Unexpected book status: {book_status}"
            )
            # Never allow both a successful delete and a newly confirmed booking
            assert not (del_status == 204 and book_status == 201)

            verify_db = session_factory()
            try:
                refreshed = (
                    verify_db.query(Event).filter(Event.id == event_id).first()
                )
                confirmed_count = (
                    verify_db.query(Booking)
                    .filter(
                        Booking.event_id == event_id,
                        Booking.status == "confirmed",
                    )
                    .count()
                )
                if del_status == 204:
                    assert confirmed_count == 0
                    if with_cancelled_booking:
                        assert refreshed is not None
                        assert refreshed.deleted_at is not None
                    else:
                        assert refreshed is None
                else:
                    assert book_status == 201
                    assert confirmed_count == 1
                    assert refreshed is not None
                    assert refreshed.deleted_at is None
                    assert refreshed.seats_available == 9
            finally:
                verify_db.close()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_add_seats_requires_admin(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_add_seats_auth@example.com", role="admin"
    )
    user_token = _register_and_login(
        client, db_session, email="user_add_seats_auth@example.com", role="user"
    )
    create_res = client.post(
        "/api/events",
        json=_valid_event_payload(event_code="SEATS-AUTH-1"),
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert create_res.status_code == 201
    event_id = create_res.json()["id"]

    unauth_res = client.post(
        f"/api/events/{event_id}/add-seats",
        json={"seats": 10},
    )
    user_res = client.post(
        f"/api/events/{event_id}/add-seats",
        json={"seats": 10},
        headers={"Authorization": f"Bearer {user_token}"},
    )

    assert unauth_res.status_code == 401
    assert user_res.status_code == 403


def test_add_seats_success_and_missing_event_404(
    client: TestClient, db_session: Session
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_add_seats_ok@example.com", role="admin"
    )
    headers = {"Authorization": f"Bearer {admin_token}"}
    create_res = client.post(
        "/api/events",
        json=_valid_event_payload(
            event_code="SEATS-OK-1", seats_available=10
        ),
        headers=headers,
    )
    assert create_res.status_code == 201
    event_id = create_res.json()["id"]

    add_res = client.post(
        f"/api/events/{event_id}/add-seats",
        json={"seats": 25},
        headers=headers,
    )
    assert add_res.status_code == 200
    assert add_res.json()["seats_available"] == 35

    missing_res = client.post(
        "/api/events/99999/add-seats",
        json={"seats": 5},
        headers=headers,
    )
    assert missing_res.status_code == 404


@pytest.mark.parametrize("invalid_seats", [0, -1, -10, 1.5, "5"])
def test_add_seats_rejects_non_strict_positive_integer_with_422(
    client: TestClient,
    db_session: Session,
    invalid_seats: object,
) -> None:
    admin_token = _register_and_login(
        client, db_session, email="admin_add_seats_422@example.com", role="admin"
    )
    headers = {"Authorization": f"Bearer {admin_token}"}
    create_res = client.post(
        "/api/events",
        json=_valid_event_payload(
            event_code="SEATS-422-1", seats_available=15
        ),
        headers=headers,
    )
    assert create_res.status_code == 201
    event_id = create_res.json()["id"]

    res = client.post(
        f"/api/events/{event_id}/add-seats",
        json={"seats": invalid_seats},
        headers=headers,
    )
    assert res.status_code == 422

    from app.models.event import Event

    db_session.expire_all()
    refreshed = db_session.query(Event).filter(Event.id == event_id).one()
    assert refreshed.seats_available == 15


def test_add_seats_is_atomic_under_concurrent_requests(
    tmp_path: Path,
) -> None:
    db_file = tmp_path / "concurrent_add_seats.db"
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
    num_requests = 10
    seats_per_request = 3

    try:
        from app.models.event import Event

        with TestClient(app) as setup_client:
            reg_res = setup_client.post(
                "/api/auth/register",
                json={
                    "email": "admin_conc_seats@example.com",
                    "password": "AdminPassword123",
                },
            )
            assert reg_res.status_code == 201

            setup_db = session_factory()
            try:
                admin = (
                    setup_db.query(User)
                    .filter(User.email == "admin_conc_seats@example.com")
                    .one()
                )
                admin.role = "admin"
                event = Event(
                    event_code="CONC-SEATS-1",
                    name="Seat Scaling Event",
                    venue="Main Hall",
                    category="Tech",
                    starts_at=datetime.now(timezone.utc) + timedelta(days=5),
                    ticket_price=Decimal("20.00"),
                    seats_available=initial_seats,
                )
                setup_db.add(event)
                setup_db.commit()
                setup_db.refresh(event)
                event_id = event.id
            finally:
                setup_db.close()

            login_res = setup_client.post(
                "/api/auth/login",
                json={
                    "email": "admin_conc_seats@example.com",
                    "password": "AdminPassword123",
                },
            )
            assert login_res.status_code == 200
            admin_token = login_res.json()["access_token"]

        barrier = threading.Barrier(num_requests)

        def send_add_seats(_: int) -> int:
            with TestClient(app, raise_server_exceptions=False) as req_client:
                barrier.wait(timeout=10)
                res = req_client.post(
                    f"/api/events/{event_id}/add-seats",
                    json={"seats": seats_per_request},
                    headers={"Authorization": f"Bearer {admin_token}"},
                )
                return res.status_code

        with ThreadPoolExecutor(max_workers=num_requests) as pool:
            statuses = list(pool.map(send_add_seats, range(num_requests)))

        assert all(code == 200 for code in statuses), f"Got statuses: {statuses}"

        verify_db = session_factory()
        try:
            refreshed = (
                verify_db.query(Event).filter(Event.id == event_id).one()
            )
            assert refreshed.seats_available == (
                initial_seats + num_requests * seats_per_request
            )
        finally:
            verify_db.close()
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_startup_adds_deleted_at_column_to_legacy_events_table(
    monkeypatch, tmp_path: Path
) -> None:
    import sqlite3

    db_file = tmp_path / "legacy_events.db"
    conn = sqlite3.connect(db_file)
    try:
        conn.execute(
            """
            CREATE TABLE events (
                id INTEGER PRIMARY KEY,
                event_code VARCHAR(100) NOT NULL UNIQUE,
                name VARCHAR(255) NOT NULL,
                venue VARCHAR(255) NOT NULL,
                category VARCHAR(100) NOT NULL,
                starts_at DATETIME NOT NULL,
                ticket_price NUMERIC(10, 2) NOT NULL,
                seats_available INTEGER NOT NULL
            )
            """
        )
        conn.commit()
    finally:
        conn.close()

    startup_engine = database.create_db_engine(
        f"sqlite:///{db_file.as_posix()}"
    )
    startup_session_factory = database.create_session_factory(startup_engine)
    monkeypatch.setattr(database, "engine", startup_engine)
    monkeypatch.setattr(database, "SessionLocal", startup_session_factory)

    try:
        with TestClient(create_app()) as startup_client:
            reg_res = startup_client.post(
                "/api/auth/register",
                json={
                    "email": "legacy_user@example.com",
                    "password": "StrongPassword123",
                },
            )
            assert reg_res.status_code == 201
            token = startup_client.post(
                "/api/auth/login",
                json={
                    "email": "legacy_user@example.com",
                    "password": "StrongPassword123",
                },
            ).json()["access_token"]

            events_res = startup_client.get(
                "/api/events",
                headers={"Authorization": f"Bearer {token}"},
            )
            assert events_res.status_code == 200
            assert events_res.json() == []
    finally:
        startup_engine.dispose()
