"""Restaurants router — list, search, create, update (FR-RV02, FR-RV03).

Read endpoints are public (SR-07). Write endpoints require merchant or admin
roles (SR-05, SR-06). Ownership is enforced on updates.
GET list and detail responses are cached in Redis (SR-08); the cache is
invalidated on any write so clients never see stale data.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.audit import log_action
from app.core.database import get_db
from app.core.redis_client import cache_delete_pattern, cache_get, cache_set
from app.dependencies.auth import get_current_user, require_role
from app.models.restaurant import Restaurant, RestaurantStatus
from app.models.user import User
from app.schemas.restaurant import RestaurantCreate, RestaurantOut, RestaurantUpdate

router = APIRouter(prefix="/api/restaurants", tags=["restaurants"])

_LIST_TTL = 60  # seconds — list queries refresh quickly
_DETAIL_TTL = 300  # seconds — individual records change less often


def _list_cache_key(
    q: str | None, cuisine_type: str | None, location: str | None
) -> str:
    return f"restaurants:list:q={q}:cuisine={cuisine_type}:loc={location}"


def _detail_cache_key(restaurant_id: int) -> str:
    return f"restaurants:{restaurant_id}"


def _escape_like(term: str) -> str:
    """Escape LIKE metacharacters so user input can't inject wildcards (SR-04)."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# ---------------------------------------------------------------------------
# Public read endpoints (SR-07: unauthenticated access allowed).
# ---------------------------------------------------------------------------


@router.get("", response_model=list[RestaurantOut])
def list_restaurants(
    db: Annotated[Session, Depends(get_db)],
    q: Annotated[
        str | None, Query(max_length=100, description="Search by name")
    ] = None,
    cuisine_type: Annotated[
        str | None, Query(max_length=100, description="Filter by cuisine")
    ] = None,
    location: Annotated[
        str | None, Query(max_length=100, description="Filter by location")
    ] = None,
) -> list[Restaurant] | JSONResponse:
    """List restaurants with optional search/filter (FR-RV02). Cached (SR-08)."""
    cache_key = _list_cache_key(q, cuisine_type, location)
    cached = cache_get(cache_key)
    if cached is not None:
        return JSONResponse(content=cached)

    stmt = db.query(Restaurant).filter(Restaurant.status != "hidden")
    if q:
        stmt = stmt.filter(
            Restaurant.restaurant_name.ilike(f"%{_escape_like(q)}%", escape="\\")
        )
    if cuisine_type:
        stmt = stmt.filter(Restaurant.cuisine_type == cuisine_type)
    if location:
        stmt = stmt.filter(
            Restaurant.location.ilike(f"%{_escape_like(location)}%", escape="\\")
        )

    results = stmt.order_by(Restaurant.restaurant_name).all()
    cache_set(
        cache_key,
        [RestaurantOut.model_validate(r).model_dump(mode="json") for r in results],
        ttl=_LIST_TTL,
    )
    return results


@router.get("/{restaurant_id}", response_model=RestaurantOut)
def get_restaurant(
    restaurant_id: int,
    db: Annotated[Session, Depends(get_db)],
) -> Restaurant | JSONResponse:
    """Get a single restaurant by id. Cached (SR-08)."""
    cache_key = _detail_cache_key(restaurant_id)
    cached = cache_get(cache_key)
    if cached is not None:
        return JSONResponse(content=cached)

    restaurant = db.get(Restaurant, restaurant_id)
    # Hidden = moderated out of public view; 404 so its existence isn't
    # confirmed to guests (SR-07). The list endpoint already excludes these.
    if not restaurant or restaurant.status == RestaurantStatus.HIDDEN:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found."
        )
    cache_set(
        cache_key,
        RestaurantOut.model_validate(restaurant).model_dump(mode="json"),
        ttl=_DETAIL_TTL,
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
    """Create a new restaurant (merchant or admin only). Invalidates list cache."""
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

    cache_delete_pattern("restaurants:list:*")
    return restaurant


@router.put("/{restaurant_id}", response_model=RestaurantOut)
def update_restaurant(
    restaurant_id: int,
    payload: RestaurantUpdate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Restaurant:
    """Update a restaurant (owner or admin only — SR-05, SR-06). Invalidates cache."""
    restaurant = db.get(Restaurant, restaurant_id)
    if not restaurant:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Restaurant not found."
        )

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

    cache_delete_pattern("restaurants:list:*")
    cache_delete_pattern(_detail_cache_key(restaurant_id))
    return restaurant
