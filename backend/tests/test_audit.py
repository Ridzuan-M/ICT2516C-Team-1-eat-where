"""Tests that security-sensitive actions are recorded in the audit log (SR-11)."""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.audit_log import AuditLog
from app.models.restaurant import Restaurant, RestaurantStatus
from app.models.review import Review, ReviewStatus
from app.models.user import User, UserRole, UserStatus
from tests.conftest import auth_cookies, csrf_header


def _make_user(db: Session, email: str = "kate@example.com") -> User:
    user = User(
        name="Kate",
        email=email,
        password=hash_password("Securepass123"),
        role=UserRole.REVIEWER,
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    db.commit()
    return user


def _last_action(db: Session, action: str) -> AuditLog | None:
    return (
        db.query(AuditLog)
        .filter(AuditLog.action == action)
        .order_by(AuditLog.audit_id.desc())
        .first()
    )


def test_profile_update_is_audited(client: TestClient, db: Session) -> None:
    user = _make_user(db)
    resp = client.put(
        "/api/profile",
        json={"name": "Kate Renamed"},
        cookies=auth_cookies(user),
        headers=csrf_header(),
    )
    assert resp.status_code == 200
    entry = _last_action(db, "user.update")
    assert entry is not None
    assert entry.user_id == user.user_id
    assert entry.ip_address is not None  # source captured (SR-11 Gap 4)


def test_password_change_is_audited_distinctly(client: TestClient, db: Session) -> None:
    user = _make_user(db, "leo@example.com")
    resp = client.put(
        "/api/profile",
        json={"password": "NewSecurepass123"},
        cookies=auth_cookies(user),
        headers=csrf_header(),
    )
    assert resp.status_code == 200
    assert _last_action(db, "user.password_change") is not None


def test_review_update_is_audited(client: TestClient, db: Session) -> None:
    user = _make_user(db, "mia@example.com")
    restaurant = Restaurant(
        restaurant_name="Spot",
        cuisine_type="Thai",
        merchant_id=user.user_id,
        status=RestaurantStatus.ACTIVE,
    )
    db.add(restaurant)
    db.flush()
    review = Review(
        user_id=user.user_id,
        restaurant_id=restaurant.restaurant_id,
        rating=3,
        review_text="ok",
        status=ReviewStatus.PUBLISHED,
    )
    db.add(review)
    db.commit()

    resp = client.put(
        f"/api/reviews/{review.review_id}",
        json={"rating": 5},
        cookies=auth_cookies(user),
        headers=csrf_header(),
    )
    assert resp.status_code == 200
    assert _last_action(db, "review.update") is not None
