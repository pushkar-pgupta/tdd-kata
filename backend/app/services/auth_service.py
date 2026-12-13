"""Business rules for registration, login and admin creation."""
from app.core.errors import BadRequestError, ConflictError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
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

    def login(self, email: str, password: str) -> str:
        """Return a JWT. Wrong email and wrong password give the same error on purpose."""
        user = self.users.get_by_email(email.lower())
        if user is None or not verify_password(password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")
        return create_access_token(user.id, user.role)

    def create_admin(self, name: str, email: str, password: str) -> User:
        """Create an admin, or promote the user if the email already exists."""
        if len(password) < 8:
            raise BadRequestError("Password must be at least 8 characters")

        email = email.lower()
        user = self.users.get_by_email(email)
        if user is None:
            user = User(name=name, email=email, password_hash=hash_password(password), role="admin")
            return self.users.add(user)

        user.role = "admin"
        user.password_hash = hash_password(password)
        return self.users.save(user)