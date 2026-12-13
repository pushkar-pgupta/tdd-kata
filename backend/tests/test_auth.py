"""Tests for user registration and login."""
from app.models.user import User


def register(client, email="alice@example.com", password="Passw0rd!", name="Alice", **extra):
    payload = {"name": name, "email": email, "password": password, **extra}
    return client.post("/api/auth/register", json=payload)


def test_register_creates_user(client):
    response = register(client)

    assert response.status_code == 201
    body = response.json()
    assert body["email"] == "alice@example.com"
    assert body["role"] == "user"
    assert "password" not in body
    assert "password_hash" not in body


def test_register_duplicate_email_is_rejected(client):
    register(client)

    response = register(client)

    assert response.status_code == 409
    assert "already" in response.json()["detail"].lower()


def test_register_duplicate_email_ignores_case(client):
    register(client, email="alice@example.com")

    response = register(client, email="ALICE@example.com")

    assert response.status_code == 409


def test_register_cannot_choose_admin_role(client):
    response = register(client, role="admin")

    assert response.status_code == 201
    assert response.json()["role"] == "user"


def test_register_rejects_invalid_email(client):
    assert register(client, email="not-an-email").status_code == 422


def test_register_rejects_short_password(client):
    assert register(client, password="123").status_code == 422


def test_password_is_stored_hashed(client, db_session):
    register(client)

    user = db_session.query(User).filter_by(email="alice@example.com").one()

    assert user.password_hash != "Passw0rd!"
    assert user.password_hash.startswith("$2")  # bcrypt prefix