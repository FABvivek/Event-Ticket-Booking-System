import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session


def test_register_success_returns_201_without_password(
    client: TestClient,
) -> None:
    raw_password = "StrongPassword123"
    response = client.post(
        "/api/auth/register",
        json={"email": "alice@example.com", "password": raw_password},
    )

    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert "id" in data
    assert "password" not in data
    assert "hashed_password" not in data
    assert raw_password not in response.text


def test_register_duplicate_email_returns_409(client: TestClient) -> None:
    payload = {"email": "duplicate@example.com", "password": "StrongPassword123"}

    first_response = client.post("/api/auth/register", json=payload)
    assert first_response.status_code == 201

    second_response = client.post("/api/auth/register", json=payload)
    assert second_response.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "not-an-email", "password": "StrongPassword123"},
        {"email": "missing-domain@", "password": "StrongPassword123"},
        {"email": "valid@example.com", "password": "short"},
        {"email": "valid@example.com", "password": "1234567"},
    ],
)
def test_register_invalid_email_or_short_password_returns_422(
    client: TestClient, payload: dict[str, str]
) -> None:
    response = client.post("/api/auth/register", json=payload)

    assert response.status_code == 422


def test_register_stores_password_hashed(
    client: TestClient, db_session: Session
) -> None:
    raw_password = "StrongPassword123"
    response = client.post(
        "/api/auth/register",
        json={"email": "bob@example.com", "password": raw_password},
    )
    assert response.status_code == 201

    from app.models.user import User

    user = db_session.query(User).filter(User.email == "bob@example.com").one()
    assert user.hashed_password != raw_password
    assert raw_password not in user.hashed_password
    assert len(user.hashed_password) > 20


def test_register_sending_role_admin_does_not_make_admin(
    client: TestClient, db_session: Session
) -> None:
    response = client.post(
        "/api/auth/register",
        json={
            "email": "eve@example.com",
            "password": "StrongPassword123",
            "role": "admin",
        },
    )
    assert response.status_code == 201

    data = response.json()
    assert data.get("role") != "admin"

    from app.models.user import User

    user = db_session.query(User).filter(User.email == "eve@example.com").one()
    assert user.role != "admin"
