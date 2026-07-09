"""Tests for restaurant endpoints (FR-RV02, FR-RV03).

Covers: list all, get by id, create, update, delete, search/filter,
authorization (only merchant/admin can create/update), and validation.
"""

from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.restaurant import Restaurant, RestaurantStatus
from app.models.user import User, UserRole, UserStatus
from tests.conftest import auth_cookies


# ---------- Read operations (public) ----------


class TestListRestaurants:
    """FR-RV02: Anyone can list restaurants."""

    def test_list_restaurants_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        merchant = _create_user(db, "Merchant1", "m1@example.com", UserRole.MERCHANT)
        _create_restaurant(db, "Tampines Tom Yum", "Thai", merchant.user_id)
        _create_restaurant(db, "Clementi Chicken Rice", "Singaporean", merchant.user_id)
        db.commit()

        response = client.get("/api/restaurants")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 2
        assert data[0]["restaurant_name"] in (
            "Tampines Tom Yum",
            "Clementi Chicken Rice",
        )

    def test_list_restaurants_empty_returns_empty_list(
        self, client: TestClient
    ) -> None:
        response = client.get("/api/restaurants")
        assert response.status_code == 200
        assert response.json() == []

    def test_list_restaurants_unauthenticated_ok(
        self, client: TestClient, db: Session
    ) -> None:
        """Guests can browse restaurants (SR-07: read-only allowed)."""
        merchant = _create_user(db, "M2", "m2@example.com", UserRole.MERCHANT)
        _create_restaurant(db, "Public Eatery", "Western", merchant.user_id)
        db.commit()

        response = client.get("/api/restaurants")
        assert response.status_code == 200


class TestGetRestaurant:
    """FR-RV02: Get a single restaurant by id."""

    def test_get_restaurant_by_id_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        merchant = _create_user(db, "M3", "m3@example.com", UserRole.MERCHANT)
        restaurant = _create_restaurant(db, "Thai Place", "Thai", merchant.user_id)
        db.commit()

        response = client.get(f"/api/restaurants/{restaurant.restaurant_id}")
        assert response.status_code == 200
        data = response.json()
        assert data["restaurant_name"] == "Thai Place"
        assert data["cuisine_type"] == "Thai"

    def test_get_restaurant_nonexistent_returns_404(self, client: TestClient) -> None:
        response = client.get("/api/restaurants/99999")
        assert response.status_code == 404


# ---------- Write operations (authenticated) ----------


class TestCreateRestaurant:
    """Only merchants and admins can create restaurants (SR-05)."""

    def test_merchant_creates_restaurant_returns_201(
        self, client: TestClient, db: Session
    ) -> None:
        merchant = _create_user(db, "M4", "m4@example.com", UserRole.MERCHANT)
        db.commit()

        payload = {
            "restaurant_name": "New Bistro",
            "cuisine_type": "French",
            "location": "Orchard",
            "latitude": 1.3048,
            "longitude": 103.8318,
        }
        response = client.post(
            "/api/restaurants", json=payload, cookies=auth_cookies(merchant)
        )
        assert response.status_code == 201
        data = response.json()
        assert data["restaurant_name"] == "New Bistro"
        assert float(data["latitude"]) == pytest.approx(1.3048)

    def test_reviewer_cannot_create_restaurant_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer = _create_user(db, "R1", "r1@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.post(
            "/api/restaurants",
            json={"restaurant_name": "Hack Bistro"},
            cookies=auth_cookies(reviewer),
        )
        assert response.status_code == 403

    def test_create_restaurant_unauthenticated_returns_401(
        self, client: TestClient
    ) -> None:
        response = client.post("/api/restaurants", json={"restaurant_name": "No Auth"})
        assert response.status_code == 401

    def test_create_restaurant_missing_name_returns_422(
        self, client: TestClient, db: Session
    ) -> None:
        merchant = _create_user(db, "M5", "m5@example.com", UserRole.MERCHANT)
        db.commit()
        response = client.post(
            "/api/restaurants", json={}, cookies=auth_cookies(merchant)
        )
        assert response.status_code == 422


class TestUpdateRestaurant:
    """Only the owning merchant or an admin can update (SR-05, SR-06)."""

    def test_owner_updates_own_restaurant_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        merchant = _create_user(db, "M6", "m6@example.com", UserRole.MERCHANT)
        restaurant = _create_restaurant(db, "Old Name", "Italian", merchant.user_id)
        db.commit()

        response = client.put(
            f"/api/restaurants/{restaurant.restaurant_id}",
            json={"restaurant_name": "New Name"},
            cookies=auth_cookies(merchant),
        )
        assert response.status_code == 200

    def test_non_owner_cannot_update_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        owner = _create_user(db, "M7", "m7@example.com", UserRole.MERCHANT)
        other = _create_user(db, "M8", "m8@example.com", UserRole.MERCHANT)
        restaurant = _create_restaurant(db, "Target", "Indian", owner.user_id)
        db.commit()

        response = client.put(
            f"/api/restaurants/{restaurant.restaurant_id}",
            json={"restaurant_name": "Stolen"},
            cookies=auth_cookies(other),
        )
        assert response.status_code == 403


class TestSearchFilter:
    """FR-RV02: Search and filter restaurants."""

    def test_filter_by_cuisine_returns_matching(
        self, client: TestClient, db: Session
    ) -> None:
        merchant = _create_user(db, "M9", "m9@example.com", UserRole.MERCHANT)
        _create_restaurant(db, "Thai One", "Thai", merchant.user_id)
        _create_restaurant(db, "Pasta Place", "Italian", merchant.user_id)
        db.commit()

        response = client.get("/api/restaurants?cuisine_type=Thai")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["cuisine_type"] == "Thai"

    def test_search_by_name_returns_matching(
        self, client: TestClient, db: Session
    ) -> None:
        merchant = _create_user(db, "M10", "m10@example.com", UserRole.MERCHANT)
        _create_restaurant(db, "Golden Wok", "Chinese", merchant.user_id)
        _create_restaurant(db, "Silver Spoon", "Western", merchant.user_id)
        db.commit()

        response = client.get("/api/restaurants?q=golden")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["restaurant_name"] == "Golden Wok"

    def test_overlong_search_term_returns_422(self, client: TestClient) -> None:
        # SR-04: bound query length to prevent expensive unbounded scans.
        response = client.get("/api/restaurants?q=" + "a" * 101)
        assert response.status_code == 422

    def test_like_wildcard_is_treated_literally(
        self, client: TestClient, db: Session
    ) -> None:
        # SR-04: "%" must match a literal percent, not act as a wildcard.
        merchant = _create_user(db, "M11", "m11@example.com", UserRole.MERCHANT)
        _create_restaurant(db, "Golden Wok", "Chinese", merchant.user_id)
        db.commit()

        response = client.get("/api/restaurants?q=%25")  # URL-encoded '%'
        assert response.status_code == 200
        assert response.json() == []  # no name literally contains '%'


class TestHiddenVisibility:
    """SR-07: hidden restaurants are not publicly visible via any read path."""

    def test_hidden_restaurant_detail_returns_404(
        self, client: TestClient, db: Session
    ) -> None:
        merchant = _create_user(db, "M12", "m12@example.com", UserRole.MERCHANT)
        r = _create_restaurant(db, "Secret Spot", "Fusion", merchant.user_id)
        r.status = RestaurantStatus.HIDDEN
        db.commit()

        assert client.get(f"/api/restaurants/{r.restaurant_id}").status_code == 404

    def test_hidden_restaurant_excluded_from_list(
        self, client: TestClient, db: Session
    ) -> None:
        merchant = _create_user(db, "M13", "m13@example.com", UserRole.MERCHANT)
        _create_restaurant(db, "Visible One", "Thai", merchant.user_id)
        hidden = _create_restaurant(db, "Hidden One", "Thai", merchant.user_id)
        hidden.status = RestaurantStatus.HIDDEN
        db.commit()

        names = [r["restaurant_name"] for r in client.get("/api/restaurants").json()]
        assert "Visible One" in names
        assert "Hidden One" not in names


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


def _create_restaurant(
    db: Session,
    name: str,
    cuisine: str,
    merchant_id: int,
    lat: Decimal | None = None,
    lng: Decimal | None = None,
) -> Restaurant:
    restaurant = Restaurant(
        restaurant_name=name,
        cuisine_type=cuisine,
        merchant_id=merchant_id,
        latitude=lat,
        longitude=lng,
        status=RestaurantStatus.ACTIVE,
    )
    db.add(restaurant)
    db.flush()  # ensure restaurant.restaurant_id is available
    return restaurant
