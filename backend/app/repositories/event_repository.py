from datetime import datetime
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.event import Event


class EventRepository:
    """Database access layer for event records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, event_id: int) -> Event | None:
        """Fetch an active (non-deleted) event by primary key, or return None."""
        return (
            self.db.query(Event)
            .filter(Event.id == event_id, Event.deleted_at.is_(None))
            .first()
        )

    def get_by_event_code(self, event_code: str) -> Event | None:
        """Fetch an event by its unique event_code, or return None."""
        return (
            self.db.query(Event)
            .filter(Event.event_code == event_code)
            .first()
        )

    def create(
        self,
        *,
        event_code: str,
        name: str,
        venue: str,
        category: str,
        starts_at: datetime,
        ticket_price: Decimal,
        seats_available: int,
    ) -> Event:
        """Persist a new event record and return the refreshed instance."""
        event = Event(
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            starts_at=starts_at,
            ticket_price=ticket_price,
            seats_available=seats_available,
        )
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def update(
        self,
        event: Event,
        *,
        event_code: str,
        name: str,
        venue: str,
        category: str,
        starts_at: datetime,
        ticket_price: Decimal,
        seats_available: int,
    ) -> Event:
        """Update an existing event record and return the refreshed instance."""
        event.event_code = event_code
        event.name = name
        event.venue = venue
        event.category = category
        event.starts_at = starts_at
        event.ticket_price = ticket_price
        event.seats_available = seats_available
        self.db.commit()
        self.db.refresh(event)
        return event

    def delete_event_atomic(
        self, event_id: int, *, deleted_at: datetime
    ) -> str:
        """Atomically delete or soft-delete an event if it has no confirmed bookings."""
        if self.db.in_transaction():
            self.db.rollback()

        # Acquire a write lock on the event row first so concurrent booking
        # requests cannot create a confirmed booking mid-delete.
        locked = (
            self.db.query(Event)
            .filter(Event.id == event_id, Event.deleted_at.is_(None))
            .update({Event.deleted_at: deleted_at}, synchronize_session=False)
        )
        if locked == 0:
            self.db.rollback()
            return "not_found"

        has_confirmed = (
            self.db.query(Booking.id)
            .filter(
                Booking.event_id == event_id,
                Booking.status == "confirmed",
            )
            .first()
            is not None
        )
        if has_confirmed:
            self.db.rollback()
            return "has_confirmed_bookings"

        has_any_booking = (
            self.db.query(Booking.id)
            .filter(Booking.event_id == event_id)
            .first()
            is not None
        )
        if has_any_booking:
            self.db.commit()
            return "soft_deleted"

        self.db.query(Event).filter(Event.id == event_id).delete(
            synchronize_session=False
        )
        self.db.commit()
        return "hard_deleted"

    def add_seats_atomic(self, event_id: int, seats: int) -> Event | None:
        """Atomically increment seats_available for an active event."""
        updated_rows = (
            self.db.query(Event)
            .filter(Event.id == event_id, Event.deleted_at.is_(None))
            .update(
                {Event.seats_available: Event.seats_available + seats},
                synchronize_session=False,
            )
        )
        if updated_rows == 0:
            self.db.rollback()
            return None
        self.db.commit()
        return self.get_by_id(event_id)

    def list_upcoming(self, *, now: datetime) -> list[Event]:
        """Return active upcoming events ordered soonest first."""
        return list(
            self.db.query(Event)
            .filter(Event.starts_at > now, Event.deleted_at.is_(None))
            .order_by(Event.starts_at.asc())
            .all()
        )

    def search_upcoming(
        self,
        *,
        now: datetime,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        starts_from: datetime | None = None,
        starts_before: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        """Search active upcoming events using database-level filters."""
        query = self.db.query(Event).filter(
            Event.starts_at > now, Event.deleted_at.is_(None)
        )

        if name is not None:
            query = query.filter(
                func.lower(Event.name).contains(name.lower(), autoescape=True)
            )
        if venue is not None:
            query = query.filter(
                func.lower(Event.venue).contains(venue.lower(), autoescape=True)
            )
        if category is not None:
            query = query.filter(func.lower(Event.category) == category.lower())
        if starts_from is not None:
            query = query.filter(Event.starts_at >= starts_from)
        if starts_before is not None:
            query = query.filter(Event.starts_at < starts_before)
        if min_price is not None:
            query = query.filter(Event.ticket_price >= min_price)
        if max_price is not None:
            query = query.filter(Event.ticket_price <= max_price)

        return list(query.order_by(Event.starts_at.asc()).all())
