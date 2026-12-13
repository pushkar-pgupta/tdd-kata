"""Database access for bookings and for the seat counter they change. No business rules."""
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.booking import CANCELLED, CONFIRMED, Booking
from app.models.event import Event


class BookingRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, booking_id: int) -> Booking | None:
        return self.db.get(Booking, booking_id)

    def list_for_user(self, user_id: int) -> list[Booking]:
        query = (
            select(Booking)
            .where(Booking.user_id == user_id)
            .order_by(Booking.booked_at.desc(), Booking.id.desc())
        )
        return list(self.db.scalars(query))

    def add(self, booking: Booking) -> Booking:
        """Stage a booking. Nothing is saved until commit()."""
        self.db.add(booking)
        self.db.flush()
        return booking

    def reserve_seats(self, event_id: int, tickets: int) -> bool:
        """Atomically take seats; False if there are not enough.

        The check and the decrement are ONE statement, so two requests racing for the
        last seats can never both succeed.
        """
        statement = (
            update(Event)
            .where(Event.id == event_id, Event.seats_available >= tickets)
            .values(seats_available=Event.seats_available - tickets)
            .execution_options(synchronize_session=False)
        )
        return self.db.execute(statement).rowcount == 1

    def restock_seats(self, event_id: int, seats: int) -> None:
        """Atomically give seats back to an event (cancellations and admin top-ups)."""
        statement = (
            update(Event)
            .where(Event.id == event_id)
            .values(seats_available=Event.seats_available + seats)
            .execution_options(synchronize_session=False)
        )
        self.db.execute(statement)

    def mark_cancelled(self, booking_id: int) -> bool:
        """Atomically flip confirmed -> cancelled; False if it was not confirmed."""
        statement = (
            update(Booking)
            .where(Booking.id == booking_id, Booking.status == CONFIRMED)
            .values(status=CANCELLED)
            .execution_options(synchronize_session=False)
        )
        return self.db.execute(statement).rowcount == 1

    def commit(self) -> None:
        self.db.commit()

    def rollback(self) -> None:
        self.db.rollback()

    def refresh(self, instance) -> None:
        self.db.refresh(instance)