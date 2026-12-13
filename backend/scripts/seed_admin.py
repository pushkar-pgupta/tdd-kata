"""Create (or promote) an admin user.

Usage, from the backend folder:
    python -m scripts.seed_admin --email admin@example.com --password 'AdminPass1' --name Admin
"""
import argparse

from app import models  # noqa: F401  (registers models on Base.metadata)
from app.database import Base, SessionLocal, engine
from app.repositories.user_repository import UserRepository
from app.services.auth_service import AuthService


def main() -> None:
    parser = argparse.ArgumentParser(description="Create or promote an admin user")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--name", default="Admin")
    args = parser.parse_args()

    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        user = AuthService(UserRepository(db)).create_admin(args.name, args.email, args.password)
        print(f"Admin ready: {user.email} (role={user.role})")


if __name__ == "__main__":
    main()