"""Reviews router — create, read, update, delete (FR-RV01).

Authenticated users can submit reviews. Authors can edit/delete their own;
admins can moderate any review (SR-05, SR-06). Read endpoints are public.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.audit import log_action
from app.core.database import get_db
from app.dependencies.auth import get_current_user
from app.models.review import Review, ReviewStatus
from app.models.user import User
from app.schemas.review import ReviewCreate, ReviewOut, ReviewUpdate

router = APIRouter(prefix="/api/reviews", tags=["reviews"])


# ---------------------------------------------------------------------------
# Public read endpoints (SR-07: unauthenticated access allowed).
# ---------------------------------------------------------------------------


@router.get("", response_model=list[ReviewOut])
def list_reviews(
    db: Annotated[Session, Depends(get_db)],
    restaurant_id: Annotated[int | None, Query()] = None,
    user_id: Annotated[int | None, Query()] = None,
) -> list[Review]:
    """List reviews, optionally filtered by restaurant or user (FR-RV02)."""
    stmt = db.query(Review).filter(Review.status == ReviewStatus.PUBLISHED)

    if restaurant_id is not None:
        stmt = stmt.filter(Review.restaurant_id == restaurant_id)
    if user_id is not None:
        stmt = stmt.filter(Review.user_id == user_id)

    return stmt.order_by(Review.created_at.desc()).all()


# ---------------------------------------------------------------------------
# Write endpoints (authenticated).
# ---------------------------------------------------------------------------


@router.post("", response_model=ReviewOut, status_code=status.HTTP_201_CREATED)
def create_review(
    payload: ReviewCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Review:
    """Submit a new review (FR-RV01)."""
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
    return review


@router.put("/{review_id}", response_model=ReviewOut)
def update_review(
    review_id: int,
    payload: ReviewUpdate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Review:
    """Edit your own review (SR-05: ownership enforced)."""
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

    db.commit()
    db.refresh(review)
    return review


@router.delete("/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_review(
    review_id: int,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    """Delete your own review — admin can delete any (SR-05, SR-06)."""
    review = db.get(Review, review_id)
    if not review:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Review not found."
        )

    # Author can delete own; admin can delete any.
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
