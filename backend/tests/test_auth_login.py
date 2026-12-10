from collections.abc import Generator
from datetime import timedelta

from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.database import get_db
from app.main import create_app


def _register_user(
    client: TestClient,
    *,
    email: str = "alice@example.com",
    password: str = "StrongPassword123",
) -> dict:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": password},
    )
    assert response.status_code == 201
    return response.json()


def _build_admin_test_client(db_session: Session) -> TestClient:
    from app.dependencies import require_admin
    from app.models.user import User

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    @app.get("/_test/admin-only")
    def admin_only_route(
        current_user: User = Depends(require_admin),
    ) -> dict[str, str]:
        return {"status": "ok", "email": current_user.email}

    return TestClient(app)


def test_login_success_returns_jwt(client: TestClient) -> None:
    _register_user(client, email="alice@example.com", password="StrongPassword123")

    response = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "StrongPassword123"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["token_type"].lower() == "bearer"
    token = data["access_token"]
    assert isinstance(token, str)
    assert len(token.split(".")) == 3


def test_login_wrong_password_and_unknown_email_return_same_401(
    client: TestClient,
) -> None:
    _register_user(client, email="alice@example.com", password="StrongPassword123")

    wrong_password_res = client.post(
        "/api/auth/login",
        json={"email": "alice@example.com", "password": "WrongPassword123"},
    )
    unknown_email_res = client.post(
        "/api/auth/login",
        json={"email": "unknown@example.com", "password": "StrongPassword123"},
    )

    assert wrong_password_res.status_code == 401
    assert unknown_email_res.status_code == 401
    assert wrong_password_res.json() == unknown_email_res.json()


def test_admin_route_returns_401_without_token(db_session: Session) -> None:
    with _build_admin_test_client(db_session) as admin_client:
        response = admin_client.get("/_test/admin-only")

    assert response.status_code == 401


def test_admin_route_returns_403_for_normal_user(
    client: TestClient, db_session: Session
) -> None:
    _register_user(client, email="normal@example.com", password="StrongPassword123")
    login_res = client.post(
        "/api/auth/login",
        json={"email": "normal@example.com", "password": "StrongPassword123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    with _build_admin_test_client(db_session) as admin_client:
        response = admin_client.get(
            "/_test/admin-only",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 403


def test_admin_route_allows_admin_user(
    client: TestClient, db_session: Session
) -> None:
    from app.models.user import User

    _register_user(client, email="admin@example.com", password="StrongPassword123")
    user = db_session.query(User).filter(User.email == "admin@example.com").one()
    user.role = "admin"
    db_session.commit()

    login_res = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "StrongPassword123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    with _build_admin_test_client(db_session) as admin_client:
        response = admin_client.get(
            "/_test/admin-only",
            headers={"Authorization": f"Bearer {token}"},
        )

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "email": "admin@example.com"}


def test_expired_token_is_rejected(
    client: TestClient, db_session: Session
) -> None:
    from app.core.security import create_access_token
    from app.models.user import User

    _register_user(client, email="expired@example.com", password="StrongPassword123")
    user = db_session.query(User).filter(User.email == "expired@example.com").one()
    user.role = "admin"
    db_session.commit()

    expired_token = create_access_token(
        subject=str(user.id),
        role=user.role,
        expires_delta=timedelta(seconds=-10),
    )

    with _build_admin_test_client(db_session) as admin_client:
        response = admin_client.get(
            "/_test/admin-only",
            headers={"Authorization": f"Bearer {expired_token}"},
        )

    assert response.status_code == 401


def test_tampered_and_malformed_tokens_are_rejected(
    client: TestClient, db_session: Session
) -> None:
    from app.models.user import User

    _register_user(client, email="tamper@example.com", password="StrongPassword123")
    user = db_session.query(User).filter(User.email == "tamper@example.com").one()
    user.role = "admin"
    db_session.commit()

    login_res = client.post(
        "/api/auth/login",
        json={"email": "tamper@example.com", "password": "StrongPassword123"},
    )
    assert login_res.status_code == 200
    token = login_res.json()["access_token"]

    header, payload, signature = token.split(".")
    flipped_char = "a" if signature[-1] != "a" else "b"
    tampered_token = f"{header}.{payload}.{signature[:-1]}{flipped_char}"

    with _build_admin_test_client(db_session) as admin_client:
        tampered_res = admin_client.get(
            "/_test/admin-only",
            headers={"Authorization": f"Bearer {tampered_token}"},
        )
        malformed_res = admin_client.get(
            "/_test/admin-only",
            headers={"Authorization": "Bearer not-a-valid-jwt"},
        )

    assert tampered_res.status_code == 401
    assert malformed_res.status_code == 401
