from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from app.models.event import Event
from app.repositories.event_repository import EventRepository


class DuplicateEventCodeError(Exception):
    """Raised when attempting to use an event_code owned by another event."""


class EventNotFoundError(Exception):
    """Raised when a requested event does not exist."""


class EventHasBookingsError(Exception):
    """Raised when attempting to delete an event that has bookings."""


class EventService:
    """Business logic for managing and listing events."""

    def __init__(self, event_repo: EventRepository) -> None:
        self.event_repo = event_repo

    def create_event(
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
        """Create a new event with unique event_code and UTC start time."""
        if self.event_repo.get_by_event_code(event_code) is not None:
            raise DuplicateEventCodeError(
                f"Event with event_code '{event_code}' already exists"
            )

        return self.event_repo.create(
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            starts_at=starts_at.astimezone(timezone.utc),
            ticket_price=ticket_price,
            seats_available=seats_available,
        )

    def update_event(
        self,
        event_id: int,
        *,
        event_code: str,
        name: str,
        venue: str,
        category: str,
        starts_at: datetime,
        ticket_price: Decimal,
        seats_available: int,
    ) -> Event:
        """Update an existing event while preserving event_code uniqueness."""
        event = self.event_repo.get_by_id(event_id)
        if event is None:
            raise EventNotFoundError(f"Event {event_id} not found")

        existing = self.event_repo.get_by_event_code(event_code)
        if existing is not None and existing.id != event.id:
            raise DuplicateEventCodeError(
                f"Event with event_code '{event_code}' already exists"
            )

        return self.event_repo.update(
            event,
            event_code=event_code,
            name=name,
            venue=venue,
            category=category,
            starts_at=starts_at.astimezone(timezone.utc),
            ticket_price=ticket_price,
            seats_available=seats_available,
        )

    def delete_event(self, event_id: int) -> None:
        """Hard-delete empty events or soft-delete events with cancelled bookings."""
        outcome = self.event_repo.delete_event_atomic(
            event_id, deleted_at=datetime.now(timezone.utc)
        )
        if outcome == "not_found":
            raise EventNotFoundError(f"Event {event_id} not found")
        if outcome == "has_confirmed_bookings":
            raise EventHasBookingsError(
                "Cannot delete event with existing bookings"
            )

    def add_seats(self, event_id: int, *, seats: int) -> Event:
        """Atomically add seats to an existing event."""
        event = self.event_repo.add_seats_atomic(event_id, seats)
        if event is None:
            raise EventNotFoundError(f"Event {event_id} not found")
        return event

    def list_upcoming_events(self) -> list[Event]:
        """Return upcoming events ordered soonest first."""
        return self.event_repo.list_upcoming(now=datetime.now(timezone.utc))

    def search_upcoming_events(
        self,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        """Search upcoming events with validated filter ranges."""
        starts_from = (
            datetime(
                date_from.year,
                date_from.month,
                date_from.day,
                tzinfo=timezone.utc,
            )
            if date_from is not None
            else None
        )
        starts_before = (
            datetime(
                (date_to + timedelta(days=1)).year,
                (date_to + timedelta(days=1)).month,
                (date_to + timedelta(days=1)).day,
                tzinfo=timezone.utc,
            )
            if date_to is not None
            else None
        )

        return self.event_repo.search_upcoming(
            now=datetime.now(timezone.utc),
            name=name.strip() if name and name.strip() else None,
            venue=venue.strip() if venue and venue.strip() else None,
            category=(
                category.strip() if category and category.strip() else None
            ),
            starts_from=starts_from,
            starts_before=starts_before,
            min_price=min_price,
            max_price=max_price,
        )
