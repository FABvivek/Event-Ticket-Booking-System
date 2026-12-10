from datetime import datetime, timezone
from decimal import Decimal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, field_validator


class EventCreate(BaseModel):
    """Payload for creating a new event."""

    event_code: str
    name: str
    venue: str
    category: str
    starts_at: AwareDatetime
    ticket_price: Decimal = Field(ge=Decimal("0"))
    seats_available: int = Field(ge=0)

    @field_validator("event_code", "name", "venue", "category")
    @classmethod
    def validate_non_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field must not be blank")
        return stripped

    @field_validator("starts_at")
    @classmethod
    def normalize_utc(cls, value: datetime) -> datetime:
        return value.astimezone(timezone.utc)


class EventResponse(BaseModel):
    """Public event representation returned by API endpoints."""

    id: int
    event_code: str
    name: str
    venue: str
    category: str
    starts_at: AwareDatetime
    ticket_price: Decimal
    seats_available: int

    model_config = ConfigDict(from_attributes=True)
