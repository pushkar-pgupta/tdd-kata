"""The React dev server runs on another port, so the API must allow its origin."""

PREFLIGHT = {
    "Access-Control-Request-Method": "GET",
    "Access-Control-Request-Headers": "authorization",
}


def test_frontend_origin_is_allowed(client):
    response = client.options(
        "/api/events", headers={"Origin": "http://localhost:5173", **PREFLIGHT}
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_unknown_origin_is_not_allowed(client):
    response = client.options(
        "/api/events", headers={"Origin": "http://evil.example", **PREFLIGHT}
    )

    assert "access-control-allow-origin" not in response.headers