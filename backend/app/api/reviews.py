"""Reviews router — create, read, update, delete (FR-RV01).

Authenticated users can submit reviews. Authors can edit/delete their own;
admins can moderate any review (SR-05, SR-06). Read endpoints are public.
GET list responses are cached in Redis (SR-08); the cache is invalidated on
any write so clients always see fresh data.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.audit import log_action, request_meta
from app.core.database import get_db
from app.core.redis_client import cache_delete_pattern, cache_get, cache_set
from app.dependencies.auth import get_current_user
from app.models.restaurant import Restaurant, RestaurantStatus
from app.models.review import Review, ReviewStatus
from app.models.user import User
from app.schemas.review import ReviewCreate, ReviewOut, ReviewUpdate

router = APIRouter(prefix="/api/reviews", tags=["reviews"])

_LIST_TTL = 60  # seconds


def _list_cache_key(restaurant_id: int | None, user_id: int | None) -> str:
    return f"reviews:list:rid={restaurant_id}:uid={user_id}"


# ---------------------------------------------------------------------------
# Public read endpoints (SR-07: unauthenticated access allowed).
# ---------------------------------------------------------------------------


@router.get("", response_model=list[ReviewOut])
def list_reviews(
    db: Annotated[Session, Depends(get_db)],
    restaurant_id: Annotated[int | None, Query()] = None,
    user_id: Annotated[int | None, Query()] = None,
) -> list[Review] | JSONResponse:
    """List reviews, optionally filtered by restaurant or user (FR-RV02). Cached (SR-08)."""
    cache_key = _list_cache_key(restaurant_id, user_id)
    cached = cache_get(cache_key)
    if cached is not None:
        return JSONResponse(content=cached)

    # Exclude reviews for restaurants hidden from public view (SR-07).
    stmt = (
        db.query(Review)
        .join(Restaurant, Review.restaurant_id == Restaurant.restaurant_id)
        .filter(Review.status == ReviewStatus.PUBLISHED)
        .filter(Restaurant.status != RestaurantStatus.HIDDEN)
    )
    if restaurant_id is not None:
        stmt = stmt.filter(Review.restaurant_id == restaurant_id)
    if user_id is not None:
        stmt = stmt.filter(Review.user_id == user_id)

    results = stmt.order_by(Review.created_at.desc()).all()
    cache_set(
        cache_key,
        [ReviewOut.model_validate(r).model_dump(mode="json") for r in results],
        ttl=_LIST_TTL,
    )
    return results


# ---------------------------------------------------------------------------
# Write endpoints (authenticated). Each invalidates the review list cache.
# ---------------------------------------------------------------------------


@router.post("", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(
    payload: ReviewCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Review:
    """Submit a new review (FR-RV01). Invalidates review list cache."""
    review = Review(
        user_id=user.user_id,
        restaurant_id=payload.restaurant_id,
        rating=payload.rating,
        review_text=payload.review_text,
        status=ReviewStatus.PUBLISHED,
    )
    db.add(review)
    db.flush()

    log_action(
        db,
        user_id=user.user_id,
        action="review.create",
        target_type="review",
        target_id=review.review_id,
    )
    db.commit()
    db.refresh(review)

    cache_delete_pattern("reviews:list:*")
    return review


@router.put("/{review_id}", response_model=ReviewOut)
def update_review(
    review_id: int,
    payload: ReviewUpdate,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Review:
    """Edit your own review (SR-05: ownership enforced). Invalidates review list cache."""
    review = db.get(Review, review_id)
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found."
        )

    if review.user_id != user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own reviews.",
        )

    if payload.rating is not None:
        review.rating = payload.rating
    if payload.review_text is not None:
        review.review_text = payload.review_text

    log_action(
        db,
        user_id=user.user_id,
        action="review.update",
        target_type="review",
        target_id=review.review_id,
        **request_meta(request),
    )

    db.commit()
    db.refresh(review)

    cache_delete_pattern("reviews:list:*")
    return review


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    review_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    """Delete your own review — admin can delete any (SR-05, SR-06). Invalidates cache."""
    review = db.get(Review, review_id)
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found."
        )

    if (
        review.user_id != user.user_id
        and getattr(user.role, "value", user.role) != "administrator"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only delete your own reviews.",
        )

    log_action(
        db,
        user_id=user.user_id,
        action="review.delete",
        target_type="review",
        target_id=review.review_id,
    )
    db.delete(review)
    db.commit()

    cache_delete_pattern("reviews:list:*")
