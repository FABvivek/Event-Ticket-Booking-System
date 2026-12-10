from datetime import datetime, timezone
from decimal import Decimal

from app.models.booking import Booking
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository
from app.services.event_service import EventNotFoundError


class PastEventBookingError(Exception):
    """Raised when attempting to book tickets for a past event."""


class InsufficientSeatsError(Exception):
    """Raised when requested tickets exceed available seats."""


class BookingService:
    """Business logic for booking event tickets."""

    def __init__(
        self,
        booking_repo: BookingRepository,
        event_repo: EventRepository,
    ) -> None:
        self.booking_repo = booking_repo
        self.event_repo = event_repo

    def book_tickets(
        self,
        *,
        event_id: int,
        user_id: int,
        tickets: int,
    ) -> Booking:
        """Validate rules and book tickets for an upcoming event."""
        event = self.event_repo.get_by_id(event_id)
        if event is None:
            raise EventNotFoundError(f"Event {event_id} not found")

        now = datetime.now(timezone.utc)
        if event.starts_at <= now:
            raise PastEventBookingError(
                "Cannot book tickets for a past event"
            )

        if event.seats_available < tickets:
            raise InsufficientSeatsError(
                f"Only {event.seats_available} seats available"
            )

        total_price = (event.ticket_price * tickets).quantize(Decimal("0.01"))
        booking = self.booking_repo.create_booking_atomic(
            event_id=event_id,
            user_id=user_id,
            tickets=tickets,
            total_price=total_price,
            booked_at=now,
            now=now,
        )
        if booking is None:
            raise InsufficientSeatsError("Not enough seats available")
        return booking

    def list_my_bookings(
        self, *, user_id: int
    ) -> list[tuple[Booking, str, datetime]]:
        """Return bookings owned by the given user, newest first."""
        return self.booking_repo.list_by_user_with_event(user_id)
