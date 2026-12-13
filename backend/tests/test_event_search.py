"""Tests for GET /api/events/search."""
import pytest

from tests.helpers import create_event, days_from_now


@pytest.fixture
def seeded(client, admin_headers):
    """Three upcoming events and one past event, all different."""
    create_event(client, admin_headers, code="A", name="Rock Night", venue="City Arena",
                 category="concert", starts_at=days_from_now(3), price=500)
    create_event(client, admin_headers, code="B", name="Python Conference", venue="Tech Hub",
                 category="conference", starts_at=days_from_now(10), price=1500)
    create_event(client, admin_headers, code="C", name="Football Final", venue="National Stadium",
                 category="sports", starts_at=days_from_now(20), price=800)
    create_event(client, admin_headers, code="D", name="Old Show", venue="City Arena",
                 category="concert", starts_at=days_from_now(-5), price=100)


def search(client, headers, **params):
    response = client.get("/api/events/search", params=params, headers=headers)
    assert response.status_code == 200, response.text
    return {event["code"] for event in response.json()}


def test_search_requires_login(client):
    assert client.get("/api/events/search").status_code == 401


def test_search_without_filters_returns_upcoming_events(client, user_headers, seeded):
    assert search(client, user_headers) == {"A", "B", "C"}


def test_search_by_name_is_partial_and_case_insensitive(client, user_headers, seeded):
    assert search(client, user_headers, name="rOCK") == {"A"}


def test_search_by_venue(client, user_headers, seeded):
    assert search(client, user_headers, venue="stadium") == {"C"}


def test_search_by_category(client, user_headers, seeded):
    assert search(client, user_headers, category="SPORTS") == {"C"}


def test_search_excludes_past_events(client, user_headers, seeded):
    assert search(client, user_headers, venue="arena") == {"A"}  # "D" is also at City Arena


def test_search_by_date_range(client, user_headers, seeded):
    start = days_from_now(9).date().isoformat()
    end = days_from_now(11).date().isoformat()

    assert search(client, user_headers, date_from=start, date_to=end) == {"B"}


def test_search_by_price_range(client, user_headers, seeded):
    assert search(client, user_headers, min_price=600, max_price=1000) == {"C"}
    assert search(client, user_headers, min_price=700) == {"B", "C"}
    assert search(client, user_headers, max_price=600) == {"A"}


def test_search_combines_filters(client, user_headers, seeded):
    assert search(client, user_headers, category="concert", max_price=1000) == {"A"}
    assert search(client, user_headers, category="concert", min_price=1000) == set()


def test_search_treats_percent_sign_literally(client, user_headers, seeded):
    assert search(client, user_headers, name="%") == set()


def test_search_rejects_reversed_price_range(client, user_headers):
    response = client.get(
        "/api/events/search", params={"min_price": 900, "max_price": 100}, headers=user_headers
    )

    assert response.status_code == 400


def test_search_rejects_reversed_date_range(client, user_headers):
    response = client.get(
        "/api/events/search",
        params={"date_from": "2030-02-01", "date_to": "2030-01-01"},
        headers=user_headers,
    )

    assert response.status_code == 400