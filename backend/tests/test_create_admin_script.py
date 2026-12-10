from collections.abc import Generator
from pathlib import Path

from fastapi import Depends
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session

from app import database
from app.database import get_db
from app.dependencies import require_admin
from app.main import create_app
from app.models.user import User


@pytest.fixture()
def isolated_db(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> Generator[tuple[Session, TestClient], None, None]:
    db_file = tmp_path / "admin_script.db"
    engine = database.create_db_engine(f"sqlite:///{db_file.as_posix()}")
    session_factory = database.create_session_factory(engine)
    monkeypatch.setattr(database, "engine", engine)
    monkeypatch.setattr(database, "SessionLocal", session_factory)

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    @app.get("/_test/admin-only")
    def admin_only(current_user: User = Depends(require_admin)) -> dict[str, str]:
        return {"email": current_user.email}

    session = session_factory()
    try:
        with TestClient(app) as test_client:
            yield session, test_client
    finally:
        session.close()
        engine.dispose()


def test_create_admin_creates_admin_user_from_env(
    monkeypatch: pytest.MonkeyPatch,
    isolated_db: tuple[Session, TestClient],
) -> None:
    session, client = isolated_db
    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminPassword123")

    from scripts.create_admin import main

    main()

    session.expire_all()
    users = session.query(User).filter(User.email == "admin@example.com").all()
    assert len(users) == 1
    assert users[0].role == "admin"
    assert users[0].hashed_password != "AdminPassword123"

    login_res = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "AdminPassword123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    admin_res = client.get(
        "/_test/admin-only",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert admin_res.status_code == 200
    assert admin_res.json() == {"email": "admin@example.com"}


def test_create_admin_is_safe_to_run_twice(
    monkeypatch: pytest.MonkeyPatch,
    isolated_db: tuple[Session, TestClient],
) -> None:
    session, client = isolated_db
    monkeypatch.setenv("ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminPassword123")

    from scripts.create_admin import main

    main()
    main()

    session.expire_all()
    users = session.query(User).filter(User.email == "admin@example.com").all()
    assert len(users) == 1
    assert users[0].role == "admin"

    login_res = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "AdminPassword123"},
    )
    assert login_res.status_code == 200


def test_create_admin_promotes_existing_non_admin_user(
    monkeypatch: pytest.MonkeyPatch,
    isolated_db: tuple[Session, TestClient],
) -> None:
    session, client = isolated_db
    register_res = client.post(
        "/api/auth/register",
        json={"email": "existing@example.com", "password": "UserPassword123"},
    )
    assert register_res.status_code == 201

    monkeypatch.setenv("ADMIN_EMAIL", "existing@example.com")
    monkeypatch.setenv("ADMIN_PASSWORD", "UserPassword123")

    from scripts.create_admin import main

    main()

    session.expire_all()
    users = session.query(User).filter(User.email == "existing@example.com").all()
    assert len(users) == 1
    assert users[0].role == "admin"


@pytest.mark.parametrize(
    ("email", "password"),
    [
        (None, None),
        ("admin@example.com", None),
        (None, "AdminPassword123"),
        ("", "AdminPassword123"),
        ("admin@example.com", ""),
    ],
)
def test_create_admin_requires_env_vars(
    monkeypatch: pytest.MonkeyPatch,
    isolated_db: tuple[Session, TestClient],
    email: str | None,
    password: str | None,
) -> None:
    if email is None:
        monkeypatch.delenv("ADMIN_EMAIL", raising=False)
    else:
        monkeypatch.setenv("ADMIN_EMAIL", email)

    if password is None:
        monkeypatch.delenv("ADMIN_PASSWORD", raising=False)
    else:
        monkeypatch.setenv("ADMIN_PASSWORD", password)

    from scripts.create_admin import main

    with pytest.raises(ValueError):
        main()
