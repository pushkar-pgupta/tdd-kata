"""Event endpoints. Everything needs a login; changes need an admin."""
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_admin
from app.database import get_db
from app.models.user import User
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventCreate, EventOut, EventUpdate
from app.services.event_service import EventService

router = APIRouter(
    prefix="/api/events", tags=["events"], dependencies=[Depends(get_current_user)]
)


def get_event_service(db: Session = Depends(get_db)) -> EventService:
    return EventService(EventRepository(db))


@router.post("", response_model=EventOut, status_code=201)
def create_event(
    data: EventCreate,
    _: User = Depends(require_admin),
    service: EventService = Depends(get_event_service),
):
    return service.create(data)


@router.get("", response_model=list[EventOut])
def list_events(service: EventService = Depends(get_event_service)):
    """All upcoming events, soonest first."""
    return service.list_upcoming()


@router.put("/{event_id}", response_model=EventOut)
def update_event(
    event_id: int,
    data: EventUpdate,
    _: User = Depends(require_admin),
    service: EventService = Depends(get_event_service),
):
    return service.update(event_id, data)


@router.delete("/{event_id}", status_code=204)
def delete_event(
    event_id: int,
    _: User = Depends(require_admin),
    service: EventService = Depends(get_event_service),
):
    service.delete(event_id)