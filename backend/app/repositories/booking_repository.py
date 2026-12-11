from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.event import Event
from app.models.user import User


class BookingRepository:
    """Database access layer for ticket booking records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_booking_atomic(
        self,
        *,
        event_id: int,
        user_id: int,
        tickets: int,
        total_price: Decimal,
        booked_at: datetime,
        now: datetime,
    ) -> Booking | None:
        """Atomically reserve seats on an active upcoming event and persist booking."""
        if self.db.in_transaction():
            self.db.rollback()

        updated_rows = (
            self.db.query(Event)
            .filter(
                Event.id == event_id,
                Event.seats_available >= tickets,
                Event.starts_at > now,
                Event.deleted_at.is_(None),
            )
            .update(
                {Event.seats_available: Event.seats_available - tickets},
                synchronize_session=False,
            )
        )
        if updated_rows == 0:
            self.db.rollback()
            return None

        booking = Booking(
            user_id=user_id,
            event_id=event_id,
            tickets=tickets,
            total_price=total_price,
            booked_at=booked_at,
            status="confirmed",
        )
        self.db.add(booking)
        self.db.commit()
        self.db.refresh(booking)
        return booking

    def list_by_user_with_event(
        self, user_id: int
    ) -> list[tuple[Booking, str, datetime]]:
        """Return a user's bookings with event name/start time, newest first."""
        rows = (
            self.db.query(Booking, Event.name, Event.starts_at)
            .join(Event, Booking.event_id == Event.id)
            .filter(Booking.user_id == user_id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc())
            .all()
        )
        return [
            (booking, event_name, event_starts_at)
            for booking, event_name, event_starts_at in rows
        ]

    def list_by_event_with_user_email(
        self, event_id: int
    ) -> list[tuple[Booking, str]]:
        """Return an event's bookings with user emails in one query, newest first."""
        rows = (
            self.db.query(Booking, User.email)
            .join(User, Booking.user_id == User.id)
            .filter(Booking.event_id == event_id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc())
            .all()
        )
        return [(booking, user_email) for booking, user_email in rows]

    def get_booking_with_event(
        self, booking_id: int
    ) -> tuple[Booking, Event] | None:
        """Fetch a booking together with its associated event."""
        row = (
            self.db.query(Booking, Event)
            .join(Event, Booking.event_id == Event.id)
            .filter(Booking.id == booking_id)
            .first()
        )
        if row is None:
            return None
        return row[0], row[1]

    def cancel_booking_atomic(
        self,
        *,
        booking_id: int,
        event_id: int,
        expected_tickets: int,
        cancel_tickets: int,
        new_total_price: Decimal | None,
    ) -> Booking | None:
        """Conditionally cancel tickets on a confirmed booking and return seats atomically."""
        if self.db.in_transaction():
            # Release any prior read transaction so concurrent threads do not
            # deadlock upgrading SHARED locks to RESERVED write locks in SQLite.
            self.db.rollback()

        if cancel_tickets == expected_tickets:
            booking_updates = {Booking.status: "cancelled"}
        else:
            booking_updates = {
                Booking.tickets: expected_tickets - cancel_tickets,
                Booking.total_price: new_total_price,
            }

        updated_bookings = (
            self.db.query(Booking)
            .filter(
                Booking.id == booking_id,
                Booking.status == "confirmed",
                Booking.tickets == expected_tickets,
            )
            .update(
                booking_updates,
                synchronize_session=False,
            )
        )
        if updated_bookings == 0:
            self.db.rollback()
            return None

        self.db.query(Event).filter(Event.id == event_id).update(
            {Event.seats_available: Event.seats_available + cancel_tickets},
            synchronize_session=False,
        )
        self.db.commit()

        cancelled_booking = (
            self.db.query(Booking).filter(Booking.id == booking_id).one()
        )
        self.db.refresh(cancelled_booking)
        return cancelled_booking
