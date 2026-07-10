"""Profile router — view, update, delete own account (FR-AM02, FR-AM03, FR-AM04).

Ownership is enforced by the session — users can only access their own profile.
The session cookie identifies the user; no URL parameter is needed (SR-09).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.audit import log_action, request_meta
from app.core.database import get_db
from app.core.security import hash_password
from app.dependencies.auth import get_current_user
from app.models.user import User, UserStatus
from app.schemas.user import UserOut, UserUpdate

router = APIRouter(tags=["profile"])


@router.get("/api/profile", response_model=UserOut)
def get_profile(
    user: Annotated[User, Depends(get_current_user)],
) -> User:
    """Return the authenticated user's profile (FR-AM02)."""
    return user


@router.put("/api/profile", response_model=UserOut)
def update_profile(
    payload: UserUpdate,
    request: Request,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Update the authenticated user's profile (FR-AM03).

    Only provided fields are changed. Email uniqueness is enforced.
    Password is re-hashed if provided. Credential-changing edits are audited
    (SR-11).
    """
    if payload.email is not None and payload.email != user.email:
        existing = db.query(User).filter(User.email == payload.email).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )
        user.email = payload.email

    if payload.name is not None:
        user.name = payload.name
    if payload.bio is not None:
        user.bio = payload.bio
    if payload.password is not None:
        user.password = hash_password(payload.password)  # SR-01

    meta = request_meta(request)
    # Password changes are the most takeover-relevant event — log them
    # distinctly (SR-11).
    action = "user.password_change" if payload.password is not None else "user.update"
    log_action(
        db,
        user_id=user.user_id,
        action=action,
        target_type="user",
        target_id=user.user_id,
        **meta,
    )

    db.commit()
    db.refresh(user)
    return user


@router.delete("/api/profile", status_code=status.HTTP_204_NO_CONTENT)
def delete_account(
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> None:
    """Deactivate the authenticated user's account (FR-AM04).

    The account is soft-deleted (status=deactivated) rather than hard-deleted,
    preserving reviews and audit trail (SR-11).
    """
    user.status = UserStatus.DEACTIVATED
    log_action(
        db,
        user_id=user.user_id,
        action="user.deactivate",
        target_type="user",
        target_id=user.user_id,
    )
    db.commit()
