from datetime import datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.event import Event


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
        """Atomically reserve seats on an upcoming event and persist booking."""
        updated_rows = (
            self.db.query(Event)
            .filter(
                Event.id == event_id,
                Event.seats_available >= tickets,
                Event.starts_at > now,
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
