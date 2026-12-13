"""Business rules for events."""
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from app.core.errors import ConflictError, NotFoundError
from app.models.event import Event
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreate, EventUpdate


def _now() -> datetime:
    return datetime.now(timezone.utc)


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
        return self.events.list_upcoming(_now())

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
        self.events.delete(self.get(event_id))

    def _ensure_code_is_free(self, code: str) -> None:
        if self.events.get_by_code(code) is not None:
            raise ConflictError(f"Event code '{code}' already exists")