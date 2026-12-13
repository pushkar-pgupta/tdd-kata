"""Small helpers shared by the API tests."""
from datetime import datetime, timedelta, timezone


def days_from_now(days: float) -> datetime:
    return datetime.now(timezone.utc) + timedelta(days=days)


def event_payload(**overrides) -> dict:
    """A valid event request body; override any field for a specific test."""
    payload = {
        "code": "EVT-001",
        "name": "Rock Night",
        "venue": "City Arena",
        "category": "concert",
        "starts_at": days_from_now(7),
        "price": 499.5,
        "seats_available": 100,
    }
    payload.update(overrides)
    return {k: v.isoformat() if isinstance(v, datetime) else v for k, v in payload.items()}


def create_event(client, headers, **overrides):
    return client.post("/api/events", json=event_payload(**overrides), headers=headers)