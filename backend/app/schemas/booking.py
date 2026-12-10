from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictInt


class BookingCreate(BaseModel):
    """Payload for booking tickets for an event."""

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
