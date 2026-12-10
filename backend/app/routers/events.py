from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.user import User
from app.repositories.event_repository import EventRepository
from app.schemas.event import (
    AddSeatsRequest,
    EventCreate,
    EventResponse,
    EventSearchParams,
)
from app.services.event_service import (
    DuplicateEventCodeError,
    EventHasBookingsError,
    EventNotFoundError,
    EventService,
)

router = APIRouter(prefix="/api/events", tags=["events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event(
    payload: EventCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> EventResponse:
    """Create a new event (admin only)."""
    service = EventService(EventRepository(db))
    try:
        event = service.create_event(
            event_code=payload.event_code,
            name=payload.name,
            venue=payload.venue,
            category=payload.category,
            starts_at=payload.starts_at,
            ticket_price=payload.ticket_price,
            seats_available=payload.seats_available,
        )
    except DuplicateEventCodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return EventResponse.model_validate(event)


@router.get("", response_model=list[EventResponse])
def list_events(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EventResponse]:
    """List upcoming events ordered soonest first."""
    events = EventService(EventRepository(db)).list_upcoming_events()
    return [EventResponse.model_validate(event) for event in events]


@router.get("/search", response_model=list[EventResponse])
def search_events(
    filters: Annotated[EventSearchParams, Query()],
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EventResponse]:
    """Search upcoming events with optional filters."""
    events = EventService(EventRepository(db)).search_upcoming_events(
        name=filters.name,
        venue=filters.venue,
        category=filters.category,
        date_from=filters.date_from,
        date_to=filters.date_to,
        min_price=filters.min_price,
        max_price=filters.max_price,
    )
    return [EventResponse.model_validate(event) for event in events]


@router.put("/{event_id}", response_model=EventResponse)
def update_event(
    event_id: int,
    payload: EventCreate,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> EventResponse:
    """Update an existing event (admin only)."""
    service = EventService(EventRepository(db))
    try:
        event = service.update_event(
            event_id,
            event_code=payload.event_code,
            name=payload.name,
            venue=payload.venue,
            category=payload.category,
            starts_at=payload.starts_at,
            ticket_price=payload.ticket_price,
            seats_available=payload.seats_available,
        )
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except DuplicateEventCodeError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    return EventResponse.model_validate(event)


@router.delete("/{event_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_event(
    event_id: int,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> None:
    """Delete an event if it has no bookings (admin only)."""
    service = EventService(EventRepository(db))
    try:
        service.delete_event(event_id)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except EventHasBookingsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post("/{event_id}/add-seats", response_model=EventResponse)
def add_seats(
    event_id: int,
    payload: AddSeatsRequest,
    _: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> EventResponse:
    """Atomically add seats to an existing event (admin only)."""
    service = EventService(EventRepository(db))
    try:
        event = service.add_seats(event_id, seats=payload.seats)
    except EventNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    return EventResponse.model_validate(event)
