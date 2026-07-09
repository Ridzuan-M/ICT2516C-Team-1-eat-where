"""Tests for user/profile endpoints (FR-AM02, FR-AM03, FR-AM04).

Covers: get own profile, update profile, delete account, admin user listing,
admin user patching. Authorization is enforced — a reviewer cannot access admin
endpoints and cannot modify another user's profile.
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.user import User, UserRole, UserStatus
from tests.conftest import auth_cookies


# ---------- Profile (self-service) ----------


class TestGetProfile:
    """FR-AM02: View own profile."""

    def test_get_own_profile_authenticated_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        user = _create_user(db, "Hannah", "hannah@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.get("/api/profile", cookies=auth_cookies(user))
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Hannah"
        assert data["email"] == "hannah@example.com"
        assert "password" not in data  # SR-09

    def test_get_profile_unauthenticated_returns_401(self, client: TestClient) -> None:
        response = client.get("/api/profile")
        assert response.status_code == 401


class TestUpdateProfile:
    """FR-AM03: Update own profile."""

    def test_update_name_and_bio_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        user = _create_user(db, "Ivan", "ivan@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.put(
            "/api/profile",
            json={"name": "Ivan Updated", "bio": "New bio"},
            cookies=auth_cookies(user),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Ivan Updated"
        assert data["bio"] == "New bio"

    def test_update_email_to_duplicate_returns_409(
        self, client: TestClient, db: Session
    ) -> None:
        user1 = _create_user(db, "Jack", "jack@example.com", UserRole.REVIEWER)
        _user2 = _create_user(
            db, "Jill", "jill@example.com", UserRole.REVIEWER
        )  # occupies jill@
        db.commit()

        response = client.put(
            "/api/profile",
            json={"email": "jill@example.com"},
            cookies=auth_cookies(user1),
        )
        assert response.status_code == 409

    def test_update_profile_unauthenticated_returns_401(
        self, client: TestClient
    ) -> None:
        response = client.put("/api/profile", json={"name": "X"})
        assert response.status_code == 401


class TestDeleteAccount:
    """FR-AM04: Delete own account."""

    def test_delete_own_account_returns_204(
        self, client: TestClient, db: Session
    ) -> None:
        user = _create_user(db, "Karen", "karen@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.delete("/api/profile", cookies=auth_cookies(user))
        assert response.status_code == 204

        # Verify user is gone (or deactivated, depending on implementation).
        db.expire_all()
        deleted = db.get(User, user.user_id)
        assert deleted is None or deleted.status == UserStatus.DEACTIVATED

    def test_delete_account_unauthenticated_returns_401(
        self, client: TestClient
    ) -> None:
        response = client.delete("/api/profile")
        assert response.status_code == 401


# ---------- Admin user management ----------


class TestAdminListUsers:
    """FR-AM04: Admin lists all users."""

    def test_admin_lists_users_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        _create_user(db, "Leo", "leo@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.get("/api/admin/users", cookies=auth_cookies(admin))
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) >= 2
        for u in data:
            assert "password" not in u  # SR-09

    def test_non_admin_lists_users_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer = _create_user(db, "Mia", "mia@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.get("/api/admin/users", cookies=auth_cookies(reviewer))
        assert response.status_code == 403


class TestAdminPatchUser:
    """FR-AM04: Admin changes user role/status (SR-06)."""

    def test_admin_deactivates_user_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin2", "admin2@example.com", UserRole.ADMINISTRATOR)
        target = _create_user(db, "Nina", "nina@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.put(
            f"/api/admin/users/{target.user_id}",
            json={"status": "deactivated"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 200

        db.expire_all()
        updated = db.get(User, target.user_id)
        assert updated.status == UserStatus.DEACTIVATED

    def test_admin_promotes_to_merchant_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin3", "admin3@example.com", UserRole.ADMINISTRATOR)
        target = _create_user(db, "Oscar", "oscar@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.put(
            f"/api/admin/users/{target.user_id}",
            json={"role": "merchant"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 200

    def test_non_admin_patches_user_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer = _create_user(db, "Paul", "paul@example.com", UserRole.REVIEWER)
        target = _create_user(db, "Quinn", "quinn@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.put(
            f"/api/admin/users/{target.user_id}",
            json={"status": "deactivated"},
            cookies=auth_cookies(reviewer),
        )
        assert response.status_code == 403


# ---------- Helpers ----------


def _create_user(db: Session, name: str, email: str, role: UserRole) -> User:
    user = User(
        name=name,
        email=email,
        password="hashed_dummy",
        role=role,
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    db.flush()  # ensure user.user_id is available for FK references
    return user
