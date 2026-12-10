from datetime import datetime, timezone
from decimal import Decimal

from app.models.event import Event
from app.repositories.event_repository import EventRepository


class DuplicateEventCodeError(Exception):
    """Raised when attempting to create an event with an existing event_code."""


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

    def list_upcoming_events(self) -> list[Event]:
        """Return upcoming events ordered soonest first."""
        return self.event_repo.list_upcoming(now=datetime.now(timezone.utc))
