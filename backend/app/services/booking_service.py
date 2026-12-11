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


class BookingNotFoundError(Exception):
    """Raised when a booking cannot be found."""


class BookingForbiddenError(Exception):
    """Raised when a user tries to modify another user's booking."""


class BookingAlreadyCancelledError(Exception):
    """Raised when cancelling a booking that is no longer confirmed."""


class EventAlreadyStartedError(Exception):
    """Raised when attempting to cancel a booking after the event starts."""


class InvalidCancelTicketCountError(Exception):
    """Raised when attempting to cancel more tickets than booked."""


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
            if self.event_repo.get_by_id(event_id) is None:
                raise EventNotFoundError(f"Event {event_id} not found")
            raise InsufficientSeatsError("Not enough seats available")
        return booking

    def list_my_bookings(
        self, *, user_id: int
    ) -> list[tuple[Booking, str, datetime]]:
        """Return bookings owned by the given user, newest first."""
        return self.booking_repo.list_by_user_with_event(user_id)

    def list_event_bookings(
        self, *, event_id: int
    ) -> tuple[int, list[tuple[Booking, str]]]:
        """Return confirmed ticket total and newest-first event bookings."""
        event = self.event_repo.get_by_id(event_id)
        if event is None:
            raise EventNotFoundError(f"Event {event_id} not found")

        rows = self.booking_repo.list_by_event_with_user_email(event_id)
        total_confirmed_tickets = sum(
            booking.tickets
            for booking, _ in rows
            if booking.status == "confirmed"
        )
        return total_confirmed_tickets, rows

    def cancel_booking(
        self, *, booking_id: int, user_id: int, tickets: int | None = None
    ) -> Booking:
        """Cancel all or part of an owner's confirmed upcoming booking."""
        row = self.booking_repo.get_booking_with_event(booking_id)
        if row is None:
            raise BookingNotFoundError(f"Booking {booking_id} not found")

        booking, event = row
        if booking.user_id != user_id:
            raise BookingForbiddenError("You can only cancel your own booking")

        if booking.status != "confirmed":
            raise BookingAlreadyCancelledError("Booking is already cancelled")

        now = datetime.now(timezone.utc)
        if event.starts_at <= now:
            raise EventAlreadyStartedError(
                "Cannot cancel booking after the event has started"
            )

        cancel_tickets = booking.tickets if tickets is None else tickets
        if cancel_tickets > booking.tickets:
            raise InvalidCancelTicketCountError(
                f"Cannot cancel {cancel_tickets} tickets; only {booking.tickets} booked"
            )

        new_total_price: Decimal | None = None
        if cancel_tickets < booking.tickets:
            remaining = booking.tickets - cancel_tickets
            new_total_price = (
                booking.total_price * remaining / booking.tickets
            ).quantize(Decimal("0.01"))

        cancelled = self.booking_repo.cancel_booking_atomic(
            booking_id=booking_id,
            event_id=event.id,
            expected_tickets=booking.tickets,
            cancel_tickets=cancel_tickets,
            new_total_price=new_total_price,
        )
        if cancelled is None:
            raise BookingAlreadyCancelledError("Booking is already cancelled")
        return cancelled
