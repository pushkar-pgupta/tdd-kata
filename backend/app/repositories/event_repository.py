"""Database access for events. No business rules here."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import exists, select
from sqlalchemy.orm import Session

from app.models.booking import Booking
from app.models.event import Event


def _contains(column, text: str):
    """Case-insensitive 'contains' that treats % and _ in the text literally."""
    escaped = text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return column.ilike(f"%{escaped}%", escape="\\")


class EventRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, event_id: int) -> Event | None:
        return self.db.get(Event, event_id)

    def get_by_code(self, code: str) -> Event | None:
        return self.db.scalar(select(Event).where(Event.code == code))

    def has_bookings(self, event_id: int) -> bool:
        """True if any booking, even a cancelled one, exists for the event."""
        return bool(self.db.scalar(select(exists().where(Booking.event_id == event_id))))

    def search_upcoming(
        self,
        now: datetime,
        *,
        name: str | None = None,
        venue: str | None = None,
        category: str | None = None,
        starts_from: datetime | None = None,
        starts_before: datetime | None = None,
        min_price: Decimal | None = None,
        max_price: Decimal | None = None,
    ) -> list[Event]:
        """Upcoming events matching every filter that was given, soonest first."""
        query = select(Event).where(Event.starts_at > now)
        if name:
            query = query.where(_contains(Event.name, name))
        if venue:
            query = query.where(_contains(Event.venue, venue))
        if category:
            query = query.where(Event.category == category.strip().lower())
        if starts_from is not None:
            query = query.where(Event.starts_at >= starts_from)
        if starts_before is not None:
            query = query.where(Event.starts_at < starts_before)
        if min_price is not None:
            query = query.where(Event.price >= min_price)
        if max_price is not None:
            query = query.where(Event.price <= max_price)
        return list(self.db.scalars(query.order_by(Event.starts_at, Event.id)))

    def add(self, event: Event) -> Event:
        self.db.add(event)
        self.db.commit()
        self.db.refresh(event)
        return event

    def save(self, event: Event) -> Event:
        """Persist changes made to an existing event."""
        self.db.commit()
        self.db.refresh(event)
        return event

    def delete(self, event: Event) -> None:
        self.db.delete(event)
        self.db.commit()

    def rollback(self) -> None:
        self.db.rollback()