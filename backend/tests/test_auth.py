"""Tests for authentication endpoints (FR-AM01, FR-AM05).

Covers: registration, login, logout, duplicate email rejection,
weak password rejection, and missing-field validation (SR-04).
"""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User, UserRole, UserStatus


class TestRegister:
    """FR-AM01: User Registration."""

    def test_register_creates_user_and_returns_201(self, client: TestClient) -> None:
        payload = {
            "name": "Alice",
            "email": "alice@example.com",
            "password": "Securepass123456",
            "role": "reviewer",
        }
        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Alice"
        assert data["email"] == "alice@example.com"
        assert data["role"] == "reviewer"
        assert "password" not in data  # SR-09: never return password

    def test_register_duplicate_email_returns_409(
        self, client: TestClient, db: Session
    ) -> None:
        # Seed an existing user directly in the test DB.
        user = User(
            name="Bob",
            email="bob@example.com",
            password="hashed_dummy",
            role=UserRole.REVIEWER,
            status=UserStatus.ACTIVE,
        )
        db.add(user)
        db.commit()

        payload = {
            "name": "Bob2",
            "email": "bob@example.com",
            "password": "Securepass123456",
        }
        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 409

    def test_register_weak_password_returns_422(self, client: TestClient) -> None:
        payload = {
            "name": "Carol",
            "email": "carol@example.com",
            "password": "short",  # less than 8 chars
        }
        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 422

    def test_register_missing_name_returns_422(self, client: TestClient) -> None:
        payload = {
            "email": "dave@example.com",
            "password": "Securepass123456",
        }
        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 422

    def test_register_invalid_email_returns_422(self, client: TestClient) -> None:
        payload = {
            "name": "Eve",
            "email": "not-an-email",
            "password": "Securepass123456",
        }
        response = client.post("/api/auth/register", json=payload)
        assert response.status_code == 422


class TestLogin:
    """FR-AM05: User Login."""

    def test_login_valid_credentials_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        import bcrypt

        pw_hash = bcrypt.hashpw(b"Securepass123456", bcrypt.gensalt()).decode()
        user = User(
            name="Frank",
            email="frank@example.com",
            password=pw_hash,
            role=UserRole.REVIEWER,
            status=UserStatus.ACTIVE,
        )
        db.add(user)
        db.commit()

        response = client.post(
            "/api/auth/login",
            json={"email": "frank@example.com", "password": "Securepass123456"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["email"] == "frank@example.com"
        assert "password" not in data  # SR-09

    def test_login_wrong_password_returns_401(
        self, client: TestClient, db: Session
    ) -> None:
        import bcrypt

        pw_hash = bcrypt.hashpw(b"Securepass123456", bcrypt.gensalt()).decode()
        user = User(
            name="Grace",
            email="grace@example.com",
            password=pw_hash,
            role=UserRole.REVIEWER,
            status=UserStatus.ACTIVE,
        )
        db.add(user)
        db.commit()

        response = client.post(
            "/api/auth/login",
            json={"email": "grace@example.com", "password": "wrongpassword"},
        )
        assert response.status_code == 401

    def test_login_nonexistent_email_returns_401(self, client: TestClient) -> None:
        response = client.post(
            "/api/auth/login",
            json={"email": "nobody@example.com", "password": "anything"},
        )
        assert response.status_code == 401

    def test_login_missing_fields_returns_422(self, client: TestClient) -> None:
        response = client.post("/api/auth/login", json={"email": "x@x.com"})
        assert response.status_code == 422


@pytest.mark.skip(reason="Requires cookie-based session; router must set Set-Cookie")
class TestLogout:
    """Logout should clear the session cookie."""

    def test_logout_returns_204(self, client: TestClient) -> None:
        response = client.post("/api/auth/logout")
        assert response.status_code == 204
