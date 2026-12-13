"""Booking endpoints: book, add seats, my bookings, cancel. All need a login."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.database import get_db
from app.models.user import User
from app.repositories.booking_repository import BookingRepository
from app.repositories.event_repository import EventRepository
from app.schemas.booking import AddSeatsRequest, BookingOut, BookingRequest
from app.schemas.event import EventOut
from app.services.booking_service import BookingService

router = APIRouter(tags=["bookings"], dependencies=[Depends(get_current_user)])


def get_booking_service(db: Session = Depends(get_db)) -> BookingService:
    return BookingService(BookingRepository(db), EventRepository(db))


@router.post("/api/events/{event_id}/book", response_model=BookingOut, status_code=201)
def book_tickets(
    event_id: int,
    data: BookingRequest,
    user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
):
    return service.book(user, event_id, data.tickets)


@router.post("/api/events/{event_id}/add-seats", response_model=EventOut)
def add_seats(
    event_id: int,
    data: AddSeatsRequest,
    _: User = Depends(require_admin),
    service: BookingService = Depends(get_booking_service),
):
    return service.add_seats(event_id, data.seats)


@router.get("/api/bookings/me", response_model=list[BookingOut])
def my_bookings(
    user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
):
    return service.list_for_user(user)


@router.post("/api/bookings/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(
    booking_id: int,
    user: User = Depends(get_current_user),
    service: BookingService = Depends(get_booking_service),
):
    return service.cancel(user, booking_id)