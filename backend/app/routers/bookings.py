from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.user import User
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository
from app.schemas.booking import (
    BookingCancelRequest,
    BookingCreate,
    BookingResponse,
    EventBookingItem,
    EventBookingsResponse,
    MyBookingResponse,
)
from app.services.booking_service import (
    BookingAlreadyCancelledError,
    BookingForbiddenError,
    BookingNotFoundError,
    BookingService,
    EventAlreadyStartedError,
    InsufficientSeatsError,
    InvalidCancelTicketCountError,
    PastEventBookingError,
)
from app.services.event_service import EventNotFoundError

router = APIRouter(tags=["bookings"])


@router.post(
    "/api/events/{event_id}/book",
    response_model=BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def book_event(
    event_id: int,
    payload: BookingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BookingResponse:
    """Book tickets for an upcoming event."""
    service = BookingService(BookingRepository(db), EventRepository(db))
    try:
        booking = service.book_tickets(
            event_id=event_id,
            user_id=current_user.id,
            tickets=payload.tickets,
        )
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PastEventBookingError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except InsufficientSeatsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return BookingResponse.model_validate(booking)


@router.get("/api/bookings/me", response_model=list[MyBookingResponse])
def get_my_bookings(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[MyBookingResponse]:
    """List the authenticated user's bookings, newest first."""
    rows = BookingService(
        BookingRepository(db), EventRepository(db)
    ).list_my_bookings(user_id=current_user.id)
    return [
        MyBookingResponse(
            id=booking.id,
            user_id=booking.user_id,
            event_id=booking.event_id,
            event_name=event_name,
            event_starts_at=event_starts_at,
            tickets=booking.tickets,
            total_price=booking.total_price,
            booked_at=booking.booked_at,
            status=booking.status,
        )
        for booking, event_name, event_starts_at in rows
    ]


@router.post(
    "/api/bookings/{booking_id}/cancel",
    response_model=BookingResponse,
)
def cancel_booking(
    booking_id: int,
    payload: BookingCancelRequest | None = Body(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BookingResponse:
    """Cancel all or part of an authenticated user's confirmed upcoming booking."""
    service = BookingService(BookingRepository(db), EventRepository(db))
    try:
        booking = service.cancel_booking(
            booking_id=booking_id,
            user_id=current_user.id,
            tickets=payload.tickets if payload is not None else None,
        )
    except BookingNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except BookingForbiddenError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(exc),
        ) from exc
    except (
        BookingAlreadyCancelledError,
        EventAlreadyStartedError,
        InvalidCancelTicketCountError,
    ) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return BookingResponse.model_validate(booking)


@router.get(
    "/api/events/{event_id}/bookings",
    response_model=EventBookingsResponse,
)
def get_event_bookings(
    event_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> EventBookingsResponse:
    """List an event's bookings and total confirmed tickets (admin only)."""
    service = BookingService(BookingRepository(db), EventRepository(db))
    try:
        total_confirmed_tickets, rows = service.list_event_bookings(
            event_id=event_id
        )
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc

    return EventBookingsResponse(
        total_confirmed_tickets=total_confirmed_tickets,
        bookings=[
            EventBookingItem(
                id=booking.id,
                user_email=user_email,
                tickets=booking.tickets,
                total_price=booking.total_price,
                booked_at=booking.booked_at,
                status=booking.status,
            )
            for booking, user_email in rows
        ],
    )
