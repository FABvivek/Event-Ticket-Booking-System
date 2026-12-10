from sqlalchemy.orm import Session

from app.models.user import User


class UserRepository:
    """Database access layer for user records."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        """Fetch a user by email address, or return None if not found."""
        return self.db.query(User).filter(User.email == email).first()

    def get_by_id(self, user_id: int) -> User | None:
        """Fetch a user by primary key, or return None if not found."""
        return self.db.query(User).filter(User.id == user_id).first()

    def create(
        self, *, email: str, hashed_password: str, role: str = "user"
    ) -> User:
        """Persist a new user record and return the refreshed instance."""
        user = User(email=email, hashed_password=hashed_password, role=role)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_role(self, user: User, role: str) -> User:
        """Update a user's role and persist the change."""
        user.role = role
        self.db.commit()
        self.db.refresh(user)
        return user
