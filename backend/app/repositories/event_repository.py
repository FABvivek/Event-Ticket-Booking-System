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
        """Fetch an event by primary key, or return None."""
        return self.db.query(Event).filter(Event.id == event_id).first()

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

    def has_bookings(self, event_id: int) -> bool:
        """Return True if the event has any associated bookings."""
        return (
            self.db.query(Booking.id)
            .filter(Booking.event_id == event_id)
            .first()
            is not None
        )

    def delete(self, event: Event) -> None:
        """Delete an event record from the database."""
        self.db.delete(event)
        self.db.commit()

    def add_seats_atomic(self, event_id: int, seats: int) -> Event | None:
        """Atomically increment seats_available for an event."""
        updated_rows = (
            self.db.query(Event)
            .filter(Event.id == event_id)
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
        """Return upcoming events ordered soonest first."""
        return list(
            self.db.query(Event)
            .filter(Event.starts_at > now)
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
        """Search upcoming events using database-level filters."""
        query = self.db.query(Event).filter(Event.starts_at > now)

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
