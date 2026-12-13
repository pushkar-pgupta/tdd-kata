"""Tests for login, JWT handling, the current-user endpoint and admin creation."""
from datetime import timedelta

from app.core.security import create_access_token
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService


def register(client, email="alice@example.com", password="Passw0rd!"):
    return client.post(
        "/api/auth/register",
        json={"name": "Alice", "email": email, "password": password},
    )


def login(client, email="alice@example.com", password="Passw0rd!"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


def test_login_returns_access_token(client):
    register(client)

    response = login(client)

    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]


def test_login_with_wrong_password_is_rejected(client):
    register(client)

    response = login(client, password="WrongPassword1")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_with_unknown_email_gives_same_error(client):
    response = login(client, email="nobody@example.com")

    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid email or password"


def test_login_email_is_case_insensitive(client):
    register(client, email="alice@example.com")

    assert login(client, email="ALICE@example.com").status_code == 200


def test_me_requires_a_token(client):
    assert client.get("/api/auth/me").status_code == 401


def test_me_rejects_an_invalid_token(client):
    response = client.get("/api/auth/me", headers=auth_header("not-a-real-token"))

    assert response.status_code == 401


def test_me_rejects_an_expired_token(client):
    user_id = register(client).json()["id"]
    expired = create_access_token(user_id, "user", expires_delta=timedelta(minutes=-1))

    response = client.get("/api/auth/me", headers=auth_header(expired))

    assert response.status_code == 401


def test_me_returns_the_logged_in_user(client):
    register(client)
    token = login(client).json()["access_token"]

    response = client.get("/api/auth/me", headers=auth_header(token))

    assert response.status_code == 200
    assert response.json()["email"] == "alice@example.com"
    assert response.json()["role"] == "user"


def test_create_admin_makes_a_user_with_admin_role(client, db_session):
    service = AuthService(UserRepository(db_session))

    service.create_admin("Boss", "boss@example.com", "AdminPass1")

    token = login(client, "boss@example.com", "AdminPass1").json()["access_token"]
    me = client.get("/api/auth/me", headers=auth_header(token)).json()
    assert me["role"] == "admin"


def test_create_admin_twice_promotes_instead_of_duplicating(client, db_session):
    register(client, email="boss@example.com")
    service = AuthService(UserRepository(db_session))

    service.create_admin("Boss", "boss@example.com", "AdminPass1")
    service.create_admin("Boss", "boss@example.com", "AdminPass1")

    token = login(client, "boss@example.com", "AdminPass1").json()["access_token"]
    assert client.get("/api/auth/me", headers=auth_header(token)).json()["role"] == "admin"