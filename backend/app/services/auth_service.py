from app.core.security import (
    create_access_token,
    hash_password,
    verify_password,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository


class DuplicateEmailError(Exception):
    """Raised when attempting to register an already-used email address."""


class InvalidCredentialsError(Exception):
    """Raised when login credentials are invalid."""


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

    def login(self, *, email: str, password: str) -> str:
        """Authenticate a user and return a signed JWT access token."""
        normalized_email = email.strip().lower()
        user = self.user_repo.get_by_email(normalized_email)
        if user is None or not verify_password(password, user.hashed_password):
            raise InvalidCredentialsError("Invalid email or password")

        return create_access_token(subject=str(user.id), role=user.role)
