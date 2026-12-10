from datetime import date, datetime, timezone
from decimal import Decimal

from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    StrictInt,
    field_validator,
    model_validator,
)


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


class EventSearchParams(BaseModel):
    """Query parameters for searching upcoming events."""

    name: str | None = None
    venue: str | None = None
    category: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    min_price: Decimal | None = Field(default=None, ge=Decimal("0"))
    max_price: Decimal | None = Field(default=None, ge=Decimal("0"))

    @model_validator(mode="after")
    def validate_ranges(self) -> "EventSearchParams":
        if (
            self.date_from is not None
            and self.date_to is not None
            and self.date_from > self.date_to
        ):
            raise ValueError("date_from must not be after date_to")
        if (
            self.min_price is not None
            and self.max_price is not None
            and self.min_price > self.max_price
        ):
            raise ValueError("min_price must not exceed max_price")
        return self


class AddSeatsRequest(BaseModel):
    """Payload for adding seats to an event."""

    seats: StrictInt = Field(gt=0)
