"""Request and response shapes for bookings and seat changes."""
from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, StrictInt

Money = Annotated[Decimal, PlainSerializer(float, return_type=float, when_used="json")]


class BookingRequest(BaseModel):
    # StrictInt: 1.5, "2" and true are rejected; only whole numbers of 1 or more pass.
    tickets: StrictInt = Field(ge=1)


class AddSeatsRequest(BaseModel):
    seats: StrictInt = Field(ge=1)


class EventSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    event_id: int
    tickets: int
    total_price: Money
    status: str
    booked_at: datetime
    event: EventSummary