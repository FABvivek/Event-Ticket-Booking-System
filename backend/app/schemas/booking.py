from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictInt


class BookingCreate(BaseModel):
    """Payload for booking tickets for an event."""

    tickets: StrictInt = Field(gt=0)


class BookingCancelRequest(BaseModel):
    """Optional payload specifying how many tickets to cancel."""

    tickets: StrictInt = Field(gt=0)


class BookingResponse(BaseModel):
    """Public booking representation returned by API endpoints."""

    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: Decimal
    booked_at: AwareDatetime
    status: str

    model_config = ConfigDict(from_attributes=True)


class MyBookingResponse(BaseModel):
    """Booking entry enriched with event name and start time."""

    id: int
    user_id: int
    event_id: int
    event_name: str
    event_starts_at: AwareDatetime
    tickets: int
    total_price: Decimal
    booked_at: AwareDatetime
    status: str


class EventBookingItem(BaseModel):
    """Booking entry for an event with the booking user's email."""

    id: int
    user_email: str
    tickets: int
    total_price: Decimal
    booked_at: AwareDatetime
    status: str


class EventBookingsResponse(BaseModel):
    """Admin booking summary and roster for an event."""

    total_confirmed_tickets: int
    bookings: list[EventBookingItem]
