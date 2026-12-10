import os
from pathlib import Path
import sys

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import database  # noqa: E402
from app.models.user import User  # noqa: E402, F401
from app.repositories.user_repository import UserRepository  # noqa: E402
from app.services.auth_service import AuthService  # noqa: E402


def main() -> int:
    """Create or promote an admin user from ADMIN_EMAIL and ADMIN_PASSWORD."""
    load_dotenv()
    email = os.getenv("ADMIN_EMAIL", "").strip()
    password = os.getenv("ADMIN_PASSWORD", "")
    if not email or not password:
        raise ValueError("ADMIN_EMAIL and ADMIN_PASSWORD must be set")

    database.Base.metadata.create_all(bind=database.engine)
    db = database.SessionLocal()
    try:
        service = AuthService(UserRepository(db))
        service.ensure_admin(email=email, password=password)
    finally:
        db.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
