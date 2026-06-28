"""Pydantic schemas for restaurant endpoints (Report 1 §9.4).

All input is validated server-side before touching the database (SR-04).
The `avg_rating` field is read-only and computed from published reviews.
"""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


# ---- Request schemas ----

class RestaurantCreate(BaseModel):
    """Payload for creating a new restaurant (merchant/admin)."""

    restaurant_name: str = Field(min_length=1, max_length=255)
    cuisine_type: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=255)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    description: str | None = Field(default=None, max_length=2000)


class RestaurantUpdate(BaseModel):
    """Payload for updating an existing restaurant (owner/admin)."""

    restaurant_name: str | None = Field(default=None, min_length=1, max_length=255)
    cuisine_type: str | None = Field(default=None, max_length=100)
    location: str | None = Field(default=None, max_length=255)
    latitude: Decimal | None = Field(default=None, ge=-90, le=90)
    longitude: Decimal | None = Field(default=None, ge=-180, le=180)
    description: str | None = Field(default=None, max_length=2000)
    status: str | None = Field(
        default=None, pattern=r"^(active|hidden|closed)$"
    )


# ---- Response schemas ----

class RestaurantOut(BaseModel):
    """Restaurant as returned to clients — includes computed avg_rating."""

    restaurant_id: int
    restaurant_name: str
    cuisine_type: str | None = None
    location: str | None = None
    latitude: Decimal | None = None
    longitude: Decimal | None = None
    description: str | None = None
    status: str
    avg_rating: float | None = None  # computed from reviews
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
