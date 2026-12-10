from app.core.security import hash_password
from app.models.user import User
from app.repositories.user_repository import UserRepository


class DuplicateEmailError(Exception):
    """Raised when attempting to register an already-used email address."""


class AuthService:
    """Business logic for user authentication and registration."""

    def __init__(self, user_repo: UserRepository) -> None:
        self.user_repo = user_repo

    def register(self, *, email: str, password: str) -> User:
        """Register a new standard user with a hashed password."""
        normalized_email = email.strip().lower()
        if self.user_repo.get_by_email(normalized_email) is not None:
            raise DuplicateEmailError("Email already registered")

        hashed_password = hash_password(password)
        return self.user_repo.create(
            email=normalized_email,
            hashed_password=hashed_password,
            role="user",
        )
