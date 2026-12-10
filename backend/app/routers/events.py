from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.user import User
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreate, EventResponse
from app.services.event_service import DuplicateEventCodeError, EventService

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
