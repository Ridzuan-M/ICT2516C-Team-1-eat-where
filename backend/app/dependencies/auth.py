"""Auth & RBAC dependencies (SR-05, SR-06, SR-07).

Routers attach these with Depends(...) to enforce authentication and
authorization server-side (never trust the client).

Usage:
    from app.dependencies.auth import get_current_user, admin_required, require_role

    @router.post("/api/reviews")
    def create_review(user=Depends(get_current_user)): ...

    @router.delete("/api/reviews/{id}", dependencies=[Depends(admin_required)])
    def remove_review(id: int): ...

    @router.post("/api/restaurants", dependencies=[Depends(require_role("merchant", "administrator"))])
    def create_restaurant(...): ...
"""

from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.redis_client import is_jti_revoked
from app.core.security import decode_access_token
from app.models.user import User, UserStatus

# ---------------------------------------------------------------------------
# JWT cookie name — used by auth router to set and by this module to read.
# ---------------------------------------------------------------------------
JWT_COOKIE = "eatwhere_session"


def _role_str(user: User) -> str:
    """Return the role as a plain string regardless of DB backend.

    MySQL returns a Python enum; SQLite stores enums as plain strings.
    """
    role = user.role
    return role.value if hasattr(role, "value") else str(role)


# ---------------------------------------------------------------------------
# Core dependency: resolve the current user from the JWT cookie.
# ---------------------------------------------------------------------------


def get_current_user(
    db: Annotated[Session, Depends(get_db)],
    token: Annotated[str | None, Cookie(alias=JWT_COOKIE)] = None,
) -> User:
    """Resolve the authenticated user from the request's JWT cookie (SR-02, SR-07).

    * Reads the JWT from the HttpOnly cookie.
    * Validates it via decode_access_token (signature + expiry).
    * Loads the user from `db`; rejects if missing or not active.
    * Raises HTTP 401 if the token is absent or invalid.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )

    try:
        claims = decode_access_token(token)
        user_id = int(claims["sub"])
    except (KeyError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session.",
        )

    # Reject tokens revoked at logout (SR-02).
    jti = claims.get("jti")
    if jti and is_jti_revoked(jti):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been logged out.",
        )

    user = db.get(User, user_id)
    if user is None or user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account not found or not active.",
        )

    return user


# ---------------------------------------------------------------------------
# RBAC dependency factory: require one of the listed roles.
# ---------------------------------------------------------------------------


def require_role(*allowed_roles: str):
    """Dependency factory enforcing RBAC by role (SR-05, SR-06).

    Returns a dependency that resolves the current user and raises HTTP 403
    if their role is not in *allowed_roles*.
    """

    def checker(
        user: Annotated[User, Depends(get_current_user)],
    ) -> User:
        if _role_str(user) not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions.",
            )
        return user

    return checker


# ---------------------------------------------------------------------------
# Convenience: admin-only gate.
# ---------------------------------------------------------------------------


def admin_required(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Allow only administrators — convenience gate for privileged routes (SR-06)."""
    if _role_str(user) != "administrator":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrator access required.",
        )
    return user
