"""Pydantic schemas for review endpoints (Report 1 §9.4).

Rating is validated 1–5; review_text is capped at 1000 characters.
These checks mirror the frontend validation.js as a server-side backstop (SR-04).
"""

from datetime import datetime

from pydantic import BaseModel, Field


# ---- Request schemas ----


class ReviewCreate(BaseModel):
    """Payload for submitting a new review (FR-RV01)."""

    restaurant_id: int
    rating: int = Field(ge=1, le=5)
    review_text: str = Field(min_length=1, max_length=1000)


class ReviewUpdate(BaseModel):
    """Payload for editing an existing review (author only)."""

    rating: int | None = Field(default=None, ge=1, le=5)
    review_text: str | None = Field(default=None, min_length=1, max_length=1000)


# ---- Response schemas ----


class ReviewOut(BaseModel):
    """Review as returned to clients."""

    review_id: int
    user_id: int
    restaurant_id: int
    rating: int
    review_text: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime
    reviewer_name: str | None = None
    restaurant_name: str | None = None

    model_config = {"from_attributes": True}
