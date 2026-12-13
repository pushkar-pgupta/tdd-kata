"""Tests for creating, listing, updating and deleting events."""
from tests.helpers import create_event, days_from_now


# ---------- create ----------

def test_admin_can_create_event(client, admin_headers):
    response = create_event(client, admin_headers)

    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["code"] == "EVT-001"
    assert body["name"] == "Rock Night"
    assert body["venue"] == "City Arena"
    assert body["category"] == "concert"
    assert body["price"] == 499.5
    assert body["seats_available"] == 100


def test_event_code_is_trimmed_and_uppercased(client, admin_headers):
    response = create_event(client, admin_headers, code="  evt-777 ")

    assert response.json()["code"] == "EVT-777"


def test_regular_user_cannot_create_event(client, user_headers):
    assert create_event(client, user_headers).status_code == 403


def test_create_event_requires_login(client):
    assert client.post("/api/events", json={}).status_code == 401


def test_duplicate_event_code_is_rejected(client, admin_headers):
    create_event(client, admin_headers)

    response = create_event(client, admin_headers, name="Another show")

    assert response.status_code == 409
    assert "code" in response.json()["detail"].lower()


def test_duplicate_event_code_ignores_case_and_spaces(client, admin_headers):
    create_event(client, admin_headers, code="EVT-001")

    assert create_event(client, admin_headers, code=" evt-001 ").status_code == 409


def test_create_rejects_negative_price(client, admin_headers):
    assert create_event(client, admin_headers, price=-1).status_code == 422


def test_create_rejects_negative_seats(client, admin_headers):
    assert create_event(client, admin_headers, seats_available=-5).status_code == 422


def test_create_rejects_datetime_without_timezone(client, admin_headers):
    response = create_event(client, admin_headers, starts_at="2030-01-01T10:00:00")

    assert response.status_code == 422


def test_create_rejects_missing_fields(client, admin_headers):
    response = client.post("/api/events", json={"code": "X1"}, headers=admin_headers)

    assert response.status_code == 422


# ---------- list ----------

def test_list_returns_only_upcoming_events_in_date_order(client, admin_headers):
    create_event(client, admin_headers, code="PAST", starts_at=days_from_now(-2))
    create_event(client, admin_headers, code="LATE", starts_at=days_from_now(20))
    create_event(client, admin_headers, code="SOON", starts_at=days_from_now(2))

    response = client.get("/api/events", headers=admin_headers)

    assert response.status_code == 200
    assert [e["code"] for e in response.json()] == ["SOON", "LATE"]


def test_list_requires_login(client):
    assert client.get("/api/events").status_code == 401


def test_regular_user_can_list_events(client, admin_headers, user_headers):
    create_event(client, admin_headers)

    response = client.get("/api/events", headers=user_headers)

    assert response.status_code == 200
    assert len(response.json()) == 1


# ---------- update ----------

def test_admin_can_update_event(client, admin_headers):
    event_id = create_event(client, admin_headers).json()["id"]

    response = client.put(
        f"/api/events/{event_id}",
        json={"name": "Rock Night Reloaded", "price": 999},
        headers=admin_headers,
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Rock Night Reloaded"
    assert response.json()["price"] == 999
    assert response.json()["venue"] == "City Arena"  # untouched fields stay the same


def test_regular_user_cannot_update_event(client, admin_headers, user_headers):
    event_id = create_event(client, admin_headers).json()["id"]

    response = client.put(f"/api/events/{event_id}", json={"name": "Hacked"}, headers=user_headers)

    assert response.status_code == 403


def test_update_unknown_event_returns_404(client, admin_headers):
    response = client.put("/api/events/999", json={"name": "Ghost"}, headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_update_to_existing_code_is_rejected(client, admin_headers):
    create_event(client, admin_headers, code="EVT-001")
    second_id = create_event(client, admin_headers, code="EVT-002").json()["id"]

    response = client.put(f"/api/events/{second_id}", json={"code": "evt-001"}, headers=admin_headers)

    assert response.status_code == 409
    assert "code" in response.json()["detail"].lower()


def test_update_keeping_the_same_code_is_allowed(client, admin_headers):
    event_id = create_event(client, admin_headers, code="EVT-001").json()["id"]

    response = client.put(
        f"/api/events/{event_id}", json={"code": "EVT-001", "name": "Renamed"}, headers=admin_headers
    )

    assert response.status_code == 200


def test_update_cannot_change_seats(client, admin_headers):
    event_id = create_event(client, admin_headers, seats_available=100).json()["id"]

    response = client.put(
        f"/api/events/{event_id}", json={"name": "Same", "seats_available": 5}, headers=admin_headers
    )

    assert response.json()["seats_available"] == 100


# ---------- delete ----------

def test_admin_can_delete_event(client, admin_headers):
    event_id = create_event(client, admin_headers).json()["id"]

    response = client.delete(f"/api/events/{event_id}", headers=admin_headers)

    assert response.status_code == 204
    assert client.get("/api/events", headers=admin_headers).json() == []


def test_regular_user_cannot_delete_event(client, admin_headers, user_headers):
    event_id = create_event(client, admin_headers).json()["id"]

    assert client.delete(f"/api/events/{event_id}", headers=user_headers).status_code == 403


def test_delete_unknown_event_returns_404(client, admin_headers):
    response = client.delete("/api/events/999", headers=admin_headers)

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"