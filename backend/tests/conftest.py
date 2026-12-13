"""Shared pytest fixtures: isolated test database, API client and logged-in users."""
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models  # noqa: F401  (registers models on Base.metadata)
from app.config import settings
from app.database import Base, get_db
from app.main import app
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService

test_engine = create_engine(settings.test_database_url)
TestSession = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)


@pytest.fixture(autouse=True)
def _clean_database():
    """Recreate all tables before every test so tests never affect each other."""
    Base.metadata.drop_all(test_engine)
    Base.metadata.create_all(test_engine)
    yield


@pytest.fixture
def db_session():
    """A direct session on the test database, for assertions on stored data."""
    session = TestSession()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client():
    """API client whose database dependency points at the test database."""

    def override_get_db():
        session = TestSession()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_headers(client, db_session):
    """Factory: create a user (or admin) and return their Authorization header."""

    def _make(email="alice@example.com", role="user"):
        password = "Passw0rd!"
        if role == "admin":
            AuthService(UserRepository(db_session)).create_admin("Admin", email, password)
        else:
            client.post(
                "/api/auth/register",
                json={"name": "Test User", "email": email, "password": password},
            )
        response = client.post("/api/auth/login", json={"email": email, "password": password})
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _make


@pytest.fixture
def user_headers(make_headers):
    return make_headers("alice@example.com", "user")


@pytest.fixture
def admin_headers(make_headers):
    return make_headers("admin@example.com", "admin")