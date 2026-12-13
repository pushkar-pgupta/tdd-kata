"""Request and response shapes for events."""
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PlainSerializer,
    StringConstraints,
    field_validator,
)

# Money is validated as an exact Decimal but sent to clients as a plain JSON number.
Price = Annotated[
    Decimal,
    Field(ge=0, max_digits=10, decimal_places=2),
    PlainSerializer(float, return_type=float, when_used="json"),
]

Code = Annotated[
    str, StringConstraints(strip_whitespace=True, to_upper=True, min_length=1, max_length=50)
]
Category = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, min_length=1, max_length=50)
]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]


def _require_timezone(value: datetime | None) -> datetime | None:
    """Reject naive datetimes: an event time without a timezone is ambiguous."""
    if value is not None and value.utcoffset() is None:
        raise ValueError("starts_at must include a timezone, e.g. 2030-12-31T19:00:00+05:30")
    return value


class EventCreate(BaseModel):
    code: Code
    name: Text
    venue: Text
    category: Category
    starts_at: datetime
    price: Price
    seats_available: int = Field(ge=0)

    @field_validator("starts_at")
    @classmethod
    def starts_at_needs_timezone(cls, value):
        return _require_timezone(value)


class EventUpdate(BaseModel):
    """Partial update. Seats are deliberately absent: they change via bookings/add-seats."""

    code: Code | None = None
    name: Text | None = None
    venue: Text | None = None
    category: Category | None = None
    starts_at: datetime | None = None
    price: Price | None = None

    @field_validator("starts_at")
    @classmethod
    def starts_at_needs_timezone(cls, value):
        return _require_timezone(value)


class EventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    price: Price
    seats_available: int