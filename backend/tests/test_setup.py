from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import Settings, get_settings
from app.database import get_db
from app.main import create_app


def test_settings_load_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("APP_NAME", "Custom Booking App")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///./custom.db")
    monkeypatch.setenv("DEBUG", "true")
    get_settings.cache_clear()

    settings = get_settings()

    assert isinstance(settings, Settings)
    assert settings.app_name == "Custom Booking App"
    assert settings.database_url == "sqlite:///./custom.db"
    assert settings.debug is True

    get_settings.cache_clear()


def test_db_session_uses_temporary_sqlite_file(
    db_session: Session, tmp_path: Path
) -> None:
    db_url = db_session.get_bind().url
    expected_file = tmp_path / "test.db"

    assert db_url.drivername == "sqlite"
    assert db_url.database is not None
    assert Path(db_url.database) == expected_file
    assert db_session.execute(text("SELECT 1")).scalar_one() == 1
    assert expected_file.exists()


def test_get_db_yields_session(monkeypatch, tmp_path: Path) -> None:
    from app import database

    engine = database.create_db_engine(
        f"sqlite:///{(tmp_path / 'get_db.db').as_posix()}"
    )
    testing_session_factory = database.create_session_factory(engine)
    monkeypatch.setattr(database, "SessionLocal", testing_session_factory)

    generator = get_db()
    session = next(generator)
    try:
        assert isinstance(session, Session)
        assert session.execute(text("SELECT 1")).scalar_one() == 1
    finally:
        generator.close()
        engine.dispose()


def test_create_app_returns_configured_fastapi(client: TestClient) -> None:
    app = create_app()
    assert isinstance(app, FastAPI)
    assert client.app.title == get_settings().app_name


def test_cors_origins_loaded_from_environment(monkeypatch) -> None:
    monkeypatch.setenv(
        "CORS_ORIGINS", "https://app.example.com, https://admin.example.com"
    )
    get_settings.cache_clear()
    try:
        with TestClient(create_app()) as cors_client:
            allowed_res = cors_client.options(
                "/api/auth/login",
                headers={
                    "Origin": "https://app.example.com",
                    "Access-Control-Request-Method": "POST",
                },
            )
            blocked_res = cors_client.options(
                "/api/auth/login",
                headers={
                    "Origin": "https://evil.example.com",
                    "Access-Control-Request-Method": "POST",
                },
            )

        assert (
            allowed_res.headers.get("access-control-allow-origin")
            == "https://app.example.com"
        )
        assert "access-control-allow-origin" not in blocked_res.headers
    finally:
        get_settings.cache_clear()
