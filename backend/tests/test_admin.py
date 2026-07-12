"""Tests for admin endpoints (FR-AM04, SR-06, SR-11).

Covers: user listing, role/status patching (with self-modify + not-found guards),
review moderation queue, and the audit log — plus RBAC enforcement (admin-only)
and authentication on every route.
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.audit import log_action
from app.models.audit_log import AuditLog
from app.models.restaurant import Restaurant, RestaurantStatus
from app.models.review import Review, ReviewStatus
from app.models.user import User, UserRole, UserStatus
from tests.conftest import auth_cookies


# ---------- List users ----------


class TestListUsers:
    """FR-AM04: Admins can list all users."""

    def test_admin_lists_users_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        _create_user(db, "Reviewer", "rev@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.get("/api/admin/users", cookies=auth_cookies(admin))
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        emails = {u["email"] for u in data}
        assert emails == {"admin@example.com", "rev@example.com"}
        # Passwords must never be exposed (SR-09).
        assert all("password" not in u for u in data)

    def test_list_users_non_admin_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer = _create_user(db, "Reviewer", "rev@example.com", UserRole.REVIEWER)
        db.commit()
        response = client.get("/api/admin/users", cookies=auth_cookies(reviewer))
        assert response.status_code == 403

    def test_list_users_unauthenticated_returns_401(self, client: TestClient) -> None:
        response = client.get("/api/admin/users")
        assert response.status_code == 401


# ---------- Patch user ----------


class TestPatchUser:
    """SR-06: Admins can change a user's role or status."""

    def test_admin_changes_user_role_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        target = _create_user(db, "Rev", "rev@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.put(
            f"/api/admin/users/{target.user_id}",
            json={"role": "merchant"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 200
        assert response.json()["role"] == "merchant"

    def test_admin_changes_user_status_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        target = _create_user(db, "Rev", "rev@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.put(
            f"/api/admin/users/{target.user_id}",
            json={"status": "hidden"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "hidden"

    def test_role_change_writes_audit_log(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        target = _create_user(db, "Rev", "rev@example.com", UserRole.REVIEWER)
        db.commit()

        client.put(
            f"/api/admin/users/{target.user_id}",
            json={"role": "merchant"},
            cookies=auth_cookies(admin),
        )
        actions = {e.action for e in db.query(AuditLog).all()}
        assert "user.role_change" in actions
        assert "user.role_change.reviewer_to_merchant" in actions

    def test_admin_cannot_modify_own_account_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        db.commit()

        response = client.put(
            f"/api/admin/users/{admin.user_id}",
            json={"status": "hidden"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 403

    def test_patch_nonexistent_user_returns_404(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        db.commit()
        response = client.put(
            "/api/admin/users/99999",
            json={"role": "merchant"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 404

    def test_patch_user_invalid_role_returns_422(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        target = _create_user(db, "Rev", "rev@example.com", UserRole.REVIEWER)
        db.commit()
        response = client.put(
            f"/api/admin/users/{target.user_id}",
            json={"role": "superuser"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 422

    def test_patch_user_non_admin_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer = _create_user(db, "Rev", "rev@example.com", UserRole.REVIEWER)
        target = _create_user(db, "Other", "other@example.com", UserRole.REVIEWER)
        db.commit()
        response = client.put(
            f"/api/admin/users/{target.user_id}",
            json={"role": "merchant"},
            cookies=auth_cookies(reviewer),
        )
        assert response.status_code == 403


# ---------- Review moderation queue ----------


class TestListAllReviews:
    """Admin moderation queue lists every review with resolved names."""

    def test_admin_lists_all_reviews_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        reviewer = _create_user(db, "Rev", "rev@example.com", UserRole.REVIEWER)
        merchant = _create_user(db, "Merch", "merch@example.com", UserRole.MERCHANT)
        restaurant = _create_restaurant(db, "Test Eatery", "Fusion", merchant.user_id)
        _create_review(db, reviewer.user_id, restaurant.restaurant_id, 4, "Nice")
        db.commit()

        response = client.get("/api/admin/reviews", cookies=auth_cookies(admin))
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["reviewer_name"] == "Rev"
        assert data[0]["restaurant_name"] == "Test Eatery"

    def test_list_all_reviews_empty_returns_empty_list(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        db.commit()
        response = client.get("/api/admin/reviews", cookies=auth_cookies(admin))
        assert response.status_code == 200
        assert response.json() == []

    def test_list_all_reviews_non_admin_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer = _create_user(db, "Rev", "rev@example.com", UserRole.REVIEWER)
        db.commit()
        response = client.get("/api/admin/reviews", cookies=auth_cookies(reviewer))
        assert response.status_code == 403


# ---------- Audit log ----------


class TestAuditLog:
    """SR-11: Admins can read the audit log."""

    def test_admin_reads_audit_log_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        log_action(db, user_id=admin.user_id, action="user.register")
        db.commit()

        response = client.get("/api/admin/audit-log", cookies=auth_cookies(admin))
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["action"] == "user.register"
        assert data[0]["performed_by"] == "Admin"

    def test_audit_log_respects_limit(self, client: TestClient, db: Session) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        for i in range(5):
            log_action(db, user_id=admin.user_id, action=f"test.action.{i}")
        db.commit()

        response = client.get(
            "/api/admin/audit-log?limit=2", cookies=auth_cookies(admin)
        )
        assert response.status_code == 200
        assert len(response.json()) == 2

    def test_audit_log_null_user_resolves_to_system(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        log_action(db, user_id=None, action="system.event")
        db.commit()

        response = client.get("/api/admin/audit-log", cookies=auth_cookies(admin))
        assert response.status_code == 200
        entry = next(e for e in response.json() if e["action"] == "system.event")
        assert entry["performed_by"] == "System"

    def test_audit_log_non_admin_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer = _create_user(db, "Rev", "rev@example.com", UserRole.REVIEWER)
        db.commit()
        response = client.get("/api/admin/audit-log", cookies=auth_cookies(reviewer))
        assert response.status_code == 403

    def test_audit_log_unauthenticated_returns_401(self, client: TestClient) -> None:
        response = client.get("/api/admin/audit-log")
        assert response.status_code == 401


# ---------- Helpers ----------


class TestListRestaurants:
    """FR-AM04 / SR-07: admins see every restaurant, including hidden ones."""

    def test_admin_lists_all_restaurants_including_hidden(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        merchant = _create_user(db, "M", "m@example.com", UserRole.MERCHANT)
        db.add(
            Restaurant(
                restaurant_name="Visible",
                cuisine_type="Thai",
                merchant_id=merchant.user_id,
                status=RestaurantStatus.ACTIVE,
            )
        )
        db.add(
            Restaurant(
                restaurant_name="HiddenOne",
                cuisine_type="Thai",
                merchant_id=merchant.user_id,
                status=RestaurantStatus.HIDDEN,
            )
        )
        db.commit()

        resp = client.get("/api/admin/restaurants", cookies=auth_cookies(admin))
        assert resp.status_code == 200
        names = {r["restaurant_name"] for r in resp.json()}
        assert names == {"Visible", "HiddenOne"}  # hidden included for moderation

    def test_non_admin_cannot_list_restaurants_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer = _create_user(db, "R", "r@example.com", UserRole.REVIEWER)
        db.commit()
        resp = client.get("/api/admin/restaurants", cookies=auth_cookies(reviewer))
        assert resp.status_code == 403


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


def _create_restaurant(
    db: Session, name: str, cuisine: str, merchant_id: int
) -> Restaurant:
    restaurant = Restaurant(
        restaurant_name=name,
        cuisine_type=cuisine,
        merchant_id=merchant_id,
        status=RestaurantStatus.ACTIVE,
    )
    db.add(restaurant)
    db.flush()  # ensure restaurant.restaurant_id is available
    return restaurant


def _create_review(
    db: Session,
    user_id: int,
    restaurant_id: int,
    rating: int,
    text: str,
) -> Review:
    review = Review(
        user_id=user_id,
        restaurant_id=restaurant_id,
        rating=rating,
        review_text=text,
        status=ReviewStatus.PUBLISHED,
    )
    db.add(review)
    db.flush()
    return review
