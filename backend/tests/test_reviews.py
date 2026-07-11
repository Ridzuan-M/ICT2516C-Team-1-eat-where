"""Tests for review endpoints (FR-RV01).

Covers: create, update own, delete own, cross-user ownership rejection,
rating bounds validation, admin moderation (remove any), and query by
restaurant/user.
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.restaurant import Restaurant, RestaurantStatus
from app.models.review import Review, ReviewStatus
from app.models.user import User, UserRole, UserStatus
from tests.conftest import auth_cookies


# ---------- Create ----------


class TestCreateReview:
    """FR-RV01: Authenticated users can submit reviews."""

    def test_reviewer_creates_review_returns_201(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer, restaurant = _setup_reviewer_and_restaurant(db)

        response = client.post(
            "/api/reviews",
            json={
                "restaurant_id": restaurant.restaurant_id,
                "rating": 4,
                "review_text": "Great food!",
            },
            cookies=auth_cookies(reviewer),
        )
        assert response.status_code == 201
        data = response.json()
        assert data["rating"] == 4
        assert data["review_text"] == "Great food!"
        assert data["status"] == "published"

    def test_create_review_unauthenticated_returns_401(
        self, client: TestClient, db: Session
    ) -> None:
        _, restaurant = _setup_reviewer_and_restaurant(db)
        response = client.post(
            "/api/reviews",
            json={
                "restaurant_id": restaurant.restaurant_id,
                "rating": 3,
                "review_text": "Ok",
            },
        )
        assert response.status_code == 401

    def test_create_review_rating_0_returns_422(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer, restaurant = _setup_reviewer_and_restaurant(db)
        response = client.post(
            "/api/reviews",
            json={
                "restaurant_id": restaurant.restaurant_id,
                "rating": 0,
                "review_text": "Bad",
            },
            cookies=auth_cookies(reviewer),
        )
        assert response.status_code == 422

    def test_create_review_rating_6_returns_422(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer, restaurant = _setup_reviewer_and_restaurant(db)
        response = client.post(
            "/api/reviews",
            json={
                "restaurant_id": restaurant.restaurant_id,
                "rating": 6,
                "review_text": "Too good",
            },
            cookies=auth_cookies(reviewer),
        )
        assert response.status_code == 422

    def test_create_review_empty_text_returns_422(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer, restaurant = _setup_reviewer_and_restaurant(db)
        response = client.post(
            "/api/reviews",
            json={
                "restaurant_id": restaurant.restaurant_id,
                "rating": 3,
                "review_text": "",
            },
            cookies=auth_cookies(reviewer),
        )
        assert response.status_code == 422


# ---------- Read ----------


class TestListReviews:
    """FR-RV02: Query reviews by restaurant or user."""

    def test_list_reviews_by_restaurant_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer, restaurant = _setup_reviewer_and_restaurant(db)
        _create_review(db, reviewer.user_id, restaurant.restaurant_id, 5, "Amazing!")
        db.commit()

        response = client.get(f"/api/reviews?restaurant_id={restaurant.restaurant_id}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["rating"] == 5

    def test_list_reviews_by_user_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer, restaurant = _setup_reviewer_and_restaurant(db)
        _create_review(db, reviewer.user_id, restaurant.restaurant_id, 3, "Decent")
        db.commit()

        response = client.get(f"/api/reviews?user_id={reviewer.user_id}")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1

    def test_list_reviews_empty_returns_empty_list(self, client: TestClient) -> None:
        response = client.get("/api/reviews")
        assert response.status_code == 200
        assert response.json() == []

    def test_reviews_for_hidden_restaurant_excluded(
        self, client: TestClient, db: Session
    ) -> None:
        # SR-07: reviews for a hidden restaurant must not appear publicly.
        reviewer, restaurant = _setup_reviewer_and_restaurant(db)
        _create_review(db, reviewer.user_id, restaurant.restaurant_id, 5, "Amazing!")
        restaurant.status = RestaurantStatus.HIDDEN
        db.commit()

        response = client.get(f"/api/reviews?restaurant_id={restaurant.restaurant_id}")
        assert response.status_code == 200
        assert response.json() == []


# ---------- Update ----------


class TestUpdateReview:
    """Authors can edit their own reviews (SR-05)."""

    def test_author_updates_own_review_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer, restaurant = _setup_reviewer_and_restaurant(db)
        review = _create_review(
            db, reviewer.user_id, restaurant.restaurant_id, 3, "Okay"
        )
        db.commit()

        response = client.put(
            f"/api/reviews/{review.review_id}",
            json={"rating": 5, "review_text": "Changed my mind, fantastic!"},
            cookies=auth_cookies(reviewer),
        )
        assert response.status_code == 200
        data = response.json()
        assert data["rating"] == 5

    def test_non_author_cannot_update_review_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        author, restaurant = _setup_reviewer_and_restaurant(db)
        other = _create_user(db, "Other", "other@example.com", UserRole.REVIEWER)
        review = _create_review(db, author.user_id, restaurant.restaurant_id, 4, "Good")
        db.commit()

        response = client.put(
            f"/api/reviews/{review.review_id}",
            json={"rating": 1},
            cookies=auth_cookies(other),
        )
        assert response.status_code == 403


# ---------- Delete ----------


class TestDeleteReview:
    """Authors can delete their own reviews; admins can delete any (SR-05, SR-06)."""

    def test_author_deletes_own_review_returns_204(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer, restaurant = _setup_reviewer_and_restaurant(db)
        review = _create_review(
            db, reviewer.user_id, restaurant.restaurant_id, 2, "Meh"
        )
        db.commit()

        response = client.delete(
            f"/api/reviews/{review.review_id}", cookies=auth_cookies(reviewer)
        )
        assert response.status_code == 204

    def test_non_author_cannot_delete_review_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        author, restaurant = _setup_reviewer_and_restaurant(db)
        other = _create_user(db, "Other2", "other2@example.com", UserRole.REVIEWER)
        review = _create_review(db, author.user_id, restaurant.restaurant_id, 3, "Fine")
        db.commit()

        response = client.delete(
            f"/api/reviews/{review.review_id}", cookies=auth_cookies(other)
        )
        assert response.status_code == 403

    def test_admin_deletes_any_review_returns_204(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "AdminZ", "adminz@example.com", UserRole.ADMINISTRATOR)
        author, restaurant = _setup_reviewer_and_restaurant(db)
        review = _create_review(db, author.user_id, restaurant.restaurant_id, 1, "Bad")
        db.commit()

        response = client.delete(
            f"/api/reviews/{review.review_id}", cookies=auth_cookies(admin)
        )
        assert response.status_code == 204

    def test_delete_nonexistent_review_returns_404(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer, _ = _setup_reviewer_and_restaurant(db)
        db.commit()
        response = client.delete("/api/reviews/99999", cookies=auth_cookies(reviewer))
        assert response.status_code == 404


# ---------- Helpers ----------


def _setup_reviewer_and_restaurant(db: Session) -> tuple[User, Restaurant]:
    """Create and flush a reviewer + restaurant, return both. Caller commits."""
    reviewer = _create_user(db, "Reviewer1", "rev1@example.com", UserRole.REVIEWER)
    merchant = _create_user(db, "Merchant1", "merch1@example.com", UserRole.MERCHANT)
    restaurant = _create_restaurant(db, "Test Eatery", "Fusion", merchant.user_id)
    return reviewer, restaurant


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
    return review
