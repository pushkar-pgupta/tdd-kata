"""Tests for booking tickets, adding seats, listing bookings and cancelling."""
import pytest

from app.models.event import Event
from app.repositories.booking_repository import BookingRepository
from tests.helpers import create_event, days_from_now


def book(client, headers, event_id, tickets=1):
    return client.post(f"/api/events/{event_id}/book", json={"tickets": tickets}, headers=headers)


def cancel(client, headers, booking_id):
    return client.post(f"/api/bookings/{booking_id}/cancel", headers=headers)


def add_seats(client, headers, event_id, seats):
    return client.post(f"/api/events/{event_id}/add-seats", json={"seats": seats}, headers=headers)


def my_bookings(client, headers):
    return client.get("/api/bookings/me", headers=headers).json()


def seats_in_db(db_session, event_id):
    """Read the real seat count straight from the database."""
    db_session.expire_all()
    return db_session.get(Event, event_id).seats_available


def start_event_in_the_past(db_session, event_id):
    event = db_session.get(Event, event_id)
    event.starts_at = days_from_now(-1)
    db_session.commit()


@pytest.fixture
def event_id(client, admin_headers):
    """An upcoming event with 10 seats at price 499.5."""
    return create_event(client, admin_headers, seats_available=10).json()["id"]


# ---------- booking ----------

def test_user_can_book_tickets(client, user_headers, db_session, event_id):
    response = book(client, user_headers, event_id, tickets=2)

    assert response.status_code == 201
    body = response.json()
    assert body["event_id"] == event_id
    assert body["tickets"] == 2
    assert body["total_price"] == 999.0  # 499.5 x 2
    assert body["status"] == "confirmed"
    assert body["booked_at"]
    assert body["event"]["name"] == "Rock Night"
    assert seats_in_db(db_session, event_id) == 8


def test_booking_requires_login(client, event_id):
    response = client.post(f"/api/events/{event_id}/book", json={"tickets": 1})

    assert response.status_code == 401


def test_booking_unknown_event_returns_404(client, user_headers):
    response = book(client, user_headers, 999)

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


@pytest.mark.parametrize("tickets", [0, -3, 1.5, "2", None])
def test_invalid_ticket_counts_are_rejected(client, user_headers, db_session, event_id, tickets):
    response = book(client, user_headers, event_id, tickets=tickets)

    assert response.status_code == 422
    assert seats_in_db(db_session, event_id) == 10


def test_booking_without_ticket_count_is_rejected(client, user_headers, event_id):
    response = client.post(f"/api/events/{event_id}/book", json={}, headers=user_headers)

    assert response.status_code == 422


def test_cannot_book_more_than_available_seats(client, user_headers, db_session, event_id):
    response = book(client, user_headers, event_id, tickets=11)

    assert response.status_code == 400
    assert "10" in response.json()["detail"]
    assert seats_in_db(db_session, event_id) == 10


def test_booking_all_seats_then_event_is_sold_out(client, user_headers, db_session, event_id):
    assert book(client, user_headers, event_id, tickets=10).status_code == 201
    assert seats_in_db(db_session, event_id) == 0

    response = book(client, user_headers, event_id, tickets=1)

    assert response.status_code == 400
    assert "sold out" in response.json()["detail"].lower()


def test_cannot_book_an_event_that_has_started(client, admin_headers, user_headers, db_session):
    past_id = create_event(
        client, admin_headers, code="OLD", starts_at=days_from_now(-1), seats_available=10
    ).json()["id"]

    response = book(client, user_headers, past_id)

    assert response.status_code == 400
    assert "started" in response.json()["detail"].lower()
    assert seats_in_db(db_session, past_id) == 10


def test_total_price_keeps_the_price_at_booking_time(client, admin_headers, user_headers, event_id):
    book(client, user_headers, event_id, tickets=3)

    client.put(f"/api/events/{event_id}", json={"price": 1}, headers=admin_headers)

    assert my_bookings(client, user_headers)[0]["total_price"] == 1498.5  # 499.5 x 3


def test_reserving_seats_never_goes_below_zero(db_session, event_id):
    repo = BookingRepository(db_session)

    assert repo.reserve_seats(event_id, 7) is True
    assert repo.reserve_seats(event_id, 7) is False  # only 3 seats are left
    repo.commit()

    assert seats_in_db(db_session, event_id) == 3


# ---------- add seats ----------

def test_admin_can_add_seats(client, admin_headers, event_id):
    response = add_seats(client, admin_headers, event_id, 50)

    assert response.status_code == 200
    assert response.json()["seats_available"] == 60


def test_regular_user_cannot_add_seats(client, user_headers, db_session, event_id):
    response = add_seats(client, user_headers, event_id, 50)

    assert response.status_code == 403
    assert seats_in_db(db_session, event_id) == 10


def test_add_seats_requires_login(client, event_id):
    response = client.post(f"/api/events/{event_id}/add-seats", json={"seats": 5})

    assert response.status_code == 401


@pytest.mark.parametrize("seats", [0, -5, 2.5, "10", None])
def test_add_seats_rejects_invalid_counts(client, admin_headers, db_session, event_id, seats):
    response = add_seats(client, admin_headers, event_id, seats)

    assert response.status_code == 422
    assert seats_in_db(db_session, event_id) == 10


def test_add_seats_to_unknown_event_returns_404(client, admin_headers):
    response = add_seats(client, admin_headers, 999, 5)

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_added_seats_can_be_booked_after_sold_out(client, admin_headers, user_headers, event_id):
    book(client, user_headers, event_id, tickets=10)
    add_seats(client, admin_headers, event_id, 2)

    assert book(client, user_headers, event_id, tickets=2).status_code == 201


# ---------- my bookings ----------

def test_my_bookings_requires_login(client):
    assert client.get("/api/bookings/me").status_code == 401


def test_my_bookings_is_empty_for_a_new_user(client, user_headers):
    assert my_bookings(client, user_headers) == []


def test_my_bookings_lists_only_own_bookings_newest_first(client, make_headers, event_id):
    alice = make_headers("alice@example.com", "user")
    bob = make_headers("bob@example.com", "user")
    first = book(client, alice, event_id, tickets=1).json()["id"]
    second = book(client, alice, event_id, tickets=2).json()["id"]
    book(client, bob, event_id, tickets=1)

    bookings = my_bookings(client, alice)

    assert [b["id"] for b in bookings] == [second, first]


# ---------- cancel ----------

def test_owner_can_cancel_and_seats_are_returned(client, user_headers, db_session, event_id):
    booking_id = book(client, user_headers, event_id, tickets=4).json()["id"]
    assert seats_in_db(db_session, event_id) == 6

    response = cancel(client, user_headers, booking_id)

    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert seats_in_db(db_session, event_id) == 10


def test_booking_cannot_be_cancelled_twice(client, user_headers, db_session, event_id):
    booking_id = book(client, user_headers, event_id, tickets=4).json()["id"]
    cancel(client, user_headers, booking_id)

    response = cancel(client, user_headers, booking_id)

    assert response.status_code == 409
    assert "already cancelled" in response.json()["detail"].lower()
    assert seats_in_db(db_session, event_id) == 10  # seats returned only once


def test_another_user_cannot_cancel_my_booking(client, make_headers, db_session, event_id):
    alice = make_headers("alice@example.com", "user")
    bob = make_headers("bob@example.com", "user")
    booking_id = book(client, alice, event_id, tickets=1).json()["id"]

    response = cancel(client, bob, booking_id)

    assert response.status_code == 404
    assert seats_in_db(db_session, event_id) == 9
    assert my_bookings(client, alice)[0]["status"] == "confirmed"


def test_cancel_unknown_booking_returns_404(client, user_headers):
    response = cancel(client, user_headers, 999)

    assert response.status_code == 404
    assert response.json()["detail"] == "Booking not found"


def test_cancel_requires_login(client):
    assert client.post("/api/bookings/1/cancel").status_code == 401


def test_cannot_cancel_after_the_event_has_started(client, user_headers, db_session, event_id):
    booking_id = book(client, user_headers, event_id, tickets=1).json()["id"]
    start_event_in_the_past(db_session, event_id)

    response = cancel(client, user_headers, booking_id)

    assert response.status_code == 400
    assert "started" in response.json()["detail"].lower()
    assert seats_in_db(db_session, event_id) == 9
    assert my_bookings(client, user_headers)[0]["status"] == "confirmed"


def test_cancelled_booking_stays_in_history(client, user_headers, event_id):
    booking_id = book(client, user_headers, event_id).json()["id"]
    cancel(client, user_headers, booking_id)

    bookings = my_bookings(client, user_headers)

    assert len(bookings) == 1
    assert bookings[0]["status"] == "cancelled"


# ---------- deleting events that have bookings (Option A) ----------

def test_cannot_delete_an_event_that_has_bookings(client, admin_headers, user_headers, event_id):
    book(client, user_headers, event_id)

    response = client.delete(f"/api/events/{event_id}", headers=admin_headers)

    assert response.status_code == 409
    assert "bookings" in response.json()["detail"].lower()
    assert len(client.get("/api/events", headers=admin_headers).json()) == 1


def test_cannot_delete_an_event_whose_bookings_were_cancelled(
    client, admin_headers, user_headers, event_id
):
    booking_id = book(client, user_headers, event_id).json()["id"]
    cancel(client, user_headers, booking_id)

    assert client.delete(f"/api/events/{event_id}", headers=admin_headers).status_code == 409