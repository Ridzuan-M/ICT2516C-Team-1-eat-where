"""Restaurants router — list, search, create, update (FR-RV02, FR-RV03).

Read endpoints are public (SR-07). Write endpoints require merchant or admin
roles (SR-05, SR-06). Ownership is enforced on updates.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.audit import log_action
from app.core.database import get_db
from app.dependencies.auth import get_current_user, require_role
from app.models.restaurant import Restaurant, RestaurantStatus
from app.models.user import User
from app.schemas.restaurant import RestaurantCreate, RestaurantOut, RestaurantUpdate

router = APIRouter(prefix="/api/restaurants", tags=["restaurants"])


# ---------------------------------------------------------------------------
# Public read endpoints (SR-07: unauthenticated access allowed).
# ---------------------------------------------------------------------------


@router.get("", response_model=list[RestaurantOut])
def list_restaurants(
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[str | None, Query(description="Search by name")] = None,
    cuisine_type: Annotated[str | None, Query(description="Filter by cuisine")] = None,
    location: Annotated[str | None, Query(description="Filter by location")] = None,
) -> list[Restaurant]:
    """List restaurants with optional search/filter (FR-RV02)."""
    stmt = db.query(Restaurant).filter(Restaurant.status != "hidden")

    if q:
        stmt = stmt.filter(Restaurant.restaurant_name.ilike(f"%{q}%"))
    if cuisine_type:
        stmt = stmt.filter(Restaurant.cuisine_type == cuisine_type)
    if location:
        stmt = stmt.filter(Restaurant.location.ilike(f"%{location}%"))

    return stmt.order_by(Restaurant.restaurant_name).all()


@router.get("/{restaurant_id}", response_model=RestaurantOut)
def get_restaurant(
    restaurant_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> Restaurant:
    """Get a single restaurant by id."""
    restaurant = db.get(Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found."
        )
    return restaurant


# ---------------------------------------------------------------------------
# Write endpoints (SR-05: merchant or admin required).
# ---------------------------------------------------------------------------


@router.post("", response_model=RestaurantOut, status_code=status.HTTP_201_CREATED)
def create_restaurant(
    payload: RestaurantCreate,
    user: Annotated[User, Depends(require_role("merchant", "administrator"))],
    db: Annotated[Session, Depends(get_db)],
) -> Restaurant:
    """Create a new restaurant (merchant or admin only)."""
    restaurant = Restaurant(
        restaurant_name=payload.restaurant_name,
        cuisine_type=payload.cuisine_type,
        location=payload.location,
        latitude=payload.latitude,
        longitude=payload.longitude,
        description=payload.description,
        merchant_id=user.user_id,
    )
    db.add(restaurant)
    db.flush()

    log_action(
        db,
        user_id=user.user_id,
        action="restaurant.create",
        target_type="restaurant",
        target_id=restaurant.restaurant_id,
    )
    db.commit()
    db.refresh(restaurant)
    return restaurant


@router.put("/{restaurant_id}", response_model=RestaurantOut)
def update_restaurant(
    restaurant_id: int,
    payload: RestaurantUpdate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Restaurant:
    """Update a restaurant (owner or admin only — SR-05, SR-06)."""
    restaurant = db.get(Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found."
        )

    # Ownership check: only the merchant who owns it or an admin can update.
    if (
        restaurant.merchant_id != user.user_id
        and getattr(user.role, "value", user.role) != "administrator"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only edit your own restaurant.",
        )

    if payload.restaurant_name is not None:
        restaurant.restaurant_name = payload.restaurant_name
    if payload.cuisine_type is not None:
        restaurant.cuisine_type = payload.cuisine_type
    if payload.location is not None:
        restaurant.location = payload.location
    if payload.latitude is not None:
        restaurant.latitude = payload.latitude
    if payload.longitude is not None:
        restaurant.longitude = payload.longitude
    if payload.description is not None:
        restaurant.description = payload.description
    if payload.status is not None:
        restaurant.status = RestaurantStatus(payload.status)

    log_action(
        db,
        user_id=user.user_id,
        action="restaurant.update",
        target_type="restaurant",
        target_id=restaurant.restaurant_id,
    )
    db.commit()
    db.refresh(restaurant)
    return restaurant
