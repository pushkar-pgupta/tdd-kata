"""Business rules for events."""
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from app.core.errors import BadRequestError, ConflictError, NotFoundError
from app.models.event import Event
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreate, EventUpdate


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _start_of_day(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=timezone.utc)


class EventService:
    def __init__(self, events: EventRepository):
        self.events = events

    def get(self, event_id: int) -> Event:
        event = self.events.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found")
        return event

    def create(self, data: EventCreate) -> Event:
        self._ensure_code_is_free(data.code)
        try:
            return self.events.add(Event(**data.model_dump()))
        except IntegrityError:  # two admins created the same code at the same moment
            self.events.rollback()
            raise ConflictError(f"Event code '{data.code}' already exists")

    def list_upcoming(self) -> list[Event]:
        return self.events.search_upcoming(_now())

    def search(
        self,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        """Search upcoming events. Dates are inclusive UTC calendar days."""
        if min_price is not None and max_price is not None and min_price > max_price:
            raise BadRequestError("min_price cannot be greater than max_price")
        if date_from is not None and date_to is not None and date_from > date_to:
            raise BadRequestError("date_from cannot be after date_to")

        return self.events.search_upcoming(
            _now(),
            name=name,
            venue=venue,
            category=category,
            starts_from=_start_of_day(date_from) if date_from else None,
            starts_before=_start_of_day(date_to + timedelta(days=1)) if date_to else None,
            min_price=min_price,
            max_price=max_price,
        )

    def update(self, event_id: int, data: EventUpdate) -> Event:
        event = self.get(event_id)
        changes = data.model_dump(exclude_none=True)

        new_code = changes.get("code")
        if new_code and new_code != event.code:
            self._ensure_code_is_free(new_code)

        for field, value in changes.items():
            setattr(event, field, value)
        try:
            return self.events.save(event)
        except IntegrityError:
            self.events.rollback()
            raise ConflictError(f"Event code '{new_code}' already exists")

    def delete(self, event_id: int) -> None:
        """Delete an event, unless it has bookings (booking history is never lost)."""
        event = self.get(event_id)
        if self.events.has_bookings(event.id):
            raise ConflictError("Cannot delete an event that has bookings")
        try:
            self.events.delete(event)
        except IntegrityError:  # a booking was created at the very same moment
            self.events.rollback()
            raise ConflictError("Cannot delete an event that has bookings")

    def _ensure_code_is_free(self, code: str) -> None:
        if self.events.get_by_code(code) is not None:
            raise ConflictError(f"Event code '{code}' already exists")