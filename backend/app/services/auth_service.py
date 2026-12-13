"""Business rules for registration and login."""
from app.core.errors import ConflictError
from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.user import UserCreate


class AuthService:
    def __init__(self, users: UserRepository):
        self.users = users

    def register(self, data: UserCreate) -> User:
        """Create a normal user. Admins are only created by the seed script."""
        email = data.email.lower()
        if self.users.get_by_email(email) is not None:
            raise ConflictError("Email already registered")

        user = User(
            name=data.name,
            email=email,
            password_hash=hash_password(data.password),
            role="user",
        )
        return self.users.add(user)