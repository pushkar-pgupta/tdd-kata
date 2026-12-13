"""Business rules for booking, cancelling and adding seats."""
from datetime import datetime, timezone

from app.core.errors import BadRequestError, ConflictError, NotFoundError
from app.models.booking import CANCELLED, Booking
from app.models.event import Event
from app.models.user import User
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository


def _now() -> datetime:
    return datetime.now(timezone.utc)


class BookingService:
    def __init__(self, bookings: BookingRepository, events: EventRepository):
        self.bookings = bookings
        self.events = events

    def book(self, user: User, event_id: int, tickets: int) -> Booking:
        """Book tickets. Seats and the booking record are saved together or not at all."""
        event = self._get_event(event_id)
        if event.starts_at <= _now():
            raise BadRequestError("This event has already started")

        if not self.bookings.reserve_seats(event.id, tickets):
            self.bookings.rollback()
            self.bookings.refresh(event)
            if event.seats_available == 0:
                raise BadRequestError("This event is sold out")
            raise BadRequestError(f"Only {event.seats_available} seats available")

        booking = Booking(
            user_id=user.id,
            event_id=event.id,
            tickets=tickets,
            total_price=event.price * tickets,  # price at the moment of booking
        )
        self.bookings.add(booking)
        self.bookings.commit()
        self.bookings.refresh(booking)
        return booking

    def list_for_user(self, user: User) -> list[Booking]:
        return self.bookings.list_for_user(user.id)

    def cancel(self, user: User, booking_id: int) -> Booking:
        """Cancel the user's own booking before the event starts; seats go back."""
        booking = self.bookings.get_by_id(booking_id)
        # Someone else's booking looks exactly like a missing one: no information leak.
        if booking is None or booking.user_id != user.id:
            raise NotFoundError("Booking not found")
        if booking.status == CANCELLED:
            raise ConflictError("Booking is already cancelled")
        if booking.event.starts_at <= _now():
            raise BadRequestError("Bookings cannot be cancelled after the event has started")

        if not self.bookings.mark_cancelled(booking.id):  # cancelled a moment ago elsewhere
            self.bookings.rollback()
            raise ConflictError("Booking is already cancelled")
        self.bookings.restock_seats(booking.event_id, booking.tickets)
        self.bookings.commit()
        self.bookings.refresh(booking)
        return booking

    def add_seats(self, event_id: int, seats: int) -> Event:
        event = self._get_event(event_id)
        self.bookings.restock_seats(event.id, seats)
        self.bookings.commit()
        self.bookings.refresh(event)
        return event

    def _get_event(self, event_id: int) -> Event:
        event = self.events.get_by_id(event_id)
        if event is None:
            raise NotFoundError("Event not found")
        return event