"""Tests for authentication endpoints (FR-AM01, FR-AM05).

Covers: registration, login, logout, duplicate email rejection,
weak password rejection, and missing-field validation (SR-04).
"""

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
            "password": "short",  # less than 16 chars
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
        from app.core.security import hash_password

        pw_hash = hash_password("Securepass123456")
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
        from app.core.security import hash_password

        pw_hash = hash_password("Securepass123456")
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

    def test_login_throttles_after_repeated_failures(
        self, client: TestClient, db: Session, monkeypatch
    ) -> None:
        # SR-03: lock an account after LOGIN_MAX_FAILURES bad attempts.
        from app.core.security import hash_password

        counters: dict[str, int] = {}
        monkeypatch.setattr("app.api.auth.get_rate", lambda k: counters.get(k, 0))
        monkeypatch.setattr(
            "app.api.auth.incr_rate",
            lambda k, w: counters.__setitem__(k, counters.get(k, 0) + 1),
        )
        monkeypatch.setattr("app.api.auth.clear_rate", lambda k: counters.pop(k, None))

        user = User(
            name="Judy",
            email="judy@example.com",
            password=hash_password("Securepass123"),
            role=UserRole.REVIEWER,
            status=UserStatus.ACTIVE,
        )
        db.add(user)
        db.commit()

        bad = {"email": "judy@example.com", "password": "wrongpassword"}
        for _ in range(5):
            assert client.post("/api/auth/login", json=bad).status_code == 401
        # 6th attempt is throttled — even the correct password is refused,
        # and a Retry-After header tells the client how long to wait.
        good = {"email": "judy@example.com", "password": "Securepass123"}
        locked = client.post("/api/auth/login", json=good)
        assert locked.status_code == 429
        assert "Retry-After" in locked.headers

    def test_login_hidden_user_returns_401(
        self, client: TestClient, db: Session
    ) -> None:
        # SR-02: only ACTIVE accounts may authenticate; HIDDEN is blocked too.
        from app.core.security import hash_password

        user = User(
            name="Heidi",
            email="heidi@example.com",
            password=hash_password("Securepass123"),
            role=UserRole.REVIEWER,
            status=UserStatus.HIDDEN,
        )
        db.add(user)
        db.commit()

        response = client.post(
            "/api/auth/login",
            json={"email": "heidi@example.com", "password": "Securepass123"},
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


class TestLogout:
    """Logout clears the session cookie and revokes the token (SR-02)."""

    def _make_user(self, db: Session) -> User:
        from app.core.security import hash_password

        user = User(
            name="Ivan",
            email="ivan@example.com",
            password=hash_password("Securepass123"),
            role=UserRole.REVIEWER,
            status=UserStatus.ACTIVE,
        )
        db.add(user)
        db.commit()
        return user

    def test_logout_returns_204(self, client: TestClient, db: Session) -> None:
        from tests.conftest import auth_cookies, csrf_header

        user = self._make_user(db)
        response = client.post(
            "/api/auth/logout", cookies=auth_cookies(user), headers=csrf_header()
        )
        assert response.status_code == 204

    def test_logout_revokes_token(
        self, client: TestClient, db: Session, monkeypatch
    ) -> None:
        # Replace the Redis denylist with an in-memory set (Redis is not
        # available in tests) so we can prove the revocation path works.
        from app.dependencies.auth import JWT_COOKIE
        from tests.conftest import auth_cookies, csrf_header

        store: set[str] = set()
        monkeypatch.setattr("app.api.auth.revoke_jti", lambda jti, ttl: store.add(jti))
        monkeypatch.setattr(
            "app.dependencies.auth.is_jti_revoked", lambda jti: jti in store
        )

        user = self._make_user(db)
        cookies = auth_cookies(user)

        # Token works before logout.
        assert client.get("/api/profile", cookies=cookies).status_code == 200

        # Log out with that token.
        assert (
            client.post(
                "/api/auth/logout", cookies=cookies, headers=csrf_header()
            ).status_code
            == 204
        )

        # Re-sending the SAME token must now be rejected (revoked, not just
        # cookie-cleared).
        assert client.get("/api/profile", cookies=cookies).status_code == 401
        assert JWT_COOKIE in cookies
