"""Admin router — user management & moderation (FR-AM04, SR-06).

All endpoints require administrator role. Actions are recorded in the audit log
(SR-11). User endpoints return full user data for the admin dashboard.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.audit import log_action
from app.core.database import get_db
from app.dependencies.auth import admin_required
from app.models.audit_log import AuditLog
from app.models.restaurant import Restaurant
from app.models.review import Review
from app.models.user import User, UserRole, UserStatus
from app.schemas.audit_log import AuditLogOut
from app.schemas.restaurant import RestaurantOut
from app.schemas.review import ReviewOut
from app.schemas.user import AdminUserOut, AdminUserPatch, UserOut

router = APIRouter(
    prefix="/api/admin", tags=["admin"], dependencies=[Depends(admin_required)]
)


# ---------------------------------------------------------------------------
# User management
# ---------------------------------------------------------------------------


@router.get("/users", response_model=list[AdminUserOut])
def list_users(
    db: Annotated[Session, Depends(get_db)],
) -> list[dict]:
    """List all users with registration metadata (admin only — FR-AM04).

    Joins audit_log to surface the IP address, user-agent, and exact
    registration time so admins can spot spam / bot sign-ups without
    needing email infrastructure.
    """
    users = db.query(User).order_by(User.user_id).all()

    # Batch-load the "user.register" audit log entries so we can attach
    # registration_ip / registration_ua to each user row.
    user_ids = [u.user_id for u in users]
    register_logs = (
        db.query(AuditLog)
        .filter(
            AuditLog.user_id.in_(user_ids),
            AuditLog.action == "user.register",
        )
        .all()
    )
    log_by_user: dict[int, AuditLog] = {log.user_id: log for log in register_logs}

    result: list[dict] = []
    for u in users:
        row = {
            "user_id": u.user_id,
            "name": u.name,
            "email": u.email,
            "role": getattr(u.role, "value", str(u.role)),
            "bio": u.bio,
            "status": getattr(u.status, "value", str(u.status)),
            "created_at": u.created_at,
            "updated_at": u.updated_at,
        }
        log = log_by_user.get(u.user_id)
        if log:
            row["registered_at"] = log.timestamp
            row["registration_ip"] = log.ip_address
            row["registration_ua"] = log.user_agent
        result.append(row)
    return result


@router.put("/users/{user_id}", response_model=UserOut)
def patch_user(
    user_id: int,
    payload: AdminUserPatch,
    db: Annotated[Session, Depends(get_db)],
    admin_user: Annotated[User, Depends(admin_required)],
) -> User:
    """Change a user's role or status (admin only — SR-06)."""
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )

    if target.user_id == admin_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrators cannot modify their own account.",
        )

    if payload.role is not None:
        old_role = getattr(target.role, "value", target.role)
        target.role = UserRole(payload.role)
        log_action(
            db,
            user_id=admin_user.user_id,
            action="user.role_change",
            target_type="user",
            target_id=target.user_id,
        )
        log_action(
            db,
            user_id=admin_user.user_id,
            action=f"user.role_change.{old_role}_to_{payload.role}",
            target_type="user",
            target_id=target.user_id,
        )

    if payload.status is not None:
        target.status = UserStatus(payload.status)
        log_action(
            db,
            user_id=admin_user.user_id,
            action=f"user.{payload.status}",
            target_type="user",
            target_id=target.user_id,
        )

    db.commit()
    db.refresh(target)
    return target


@router.post("/users/{user_id}/approve", response_model=UserOut)
def approve_user(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    admin_user: Annotated[User, Depends(admin_required)],
) -> User:
    """Approve a pending user account (SR-06).

    Only a user with status 'pending' can be approved.  Self-approval is
    blocked — an admin cannot approve their own account.
    """
    target = db.get(User, user_id)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found."
        )

    if target.user_id == admin_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrators cannot approve their own account.",
        )

    if target.status != UserStatus.PENDING:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"User is already {target.status.value}, not pending.",
        )

    target.status = UserStatus.ACTIVE
    log_action(
        db,
        user_id=admin_user.user_id,
        action="user.approve",
        target_type="user",
        target_id=target.user_id,
    )
    db.commit()
    db.refresh(target)
    return target


# ---------------------------------------------------------------------------
# Review moderation
# ---------------------------------------------------------------------------


@router.get("/reviews", response_model=list[ReviewOut])
def list_all_reviews(
    db: Annotated[Session, Depends(get_db)],
) -> list[dict]:
    """List all reviews including hidden/flagged (admin moderation queue)."""
    reviews = db.query(Review).order_by(Review.created_at.desc()).all()
    result = []
    for r in reviews:
        reviewer = db.get(User, r.user_id)
        data = {c.name: getattr(r, c.name) for c in Review.__table__.columns}
        data["reviewer_name"] = reviewer.name if reviewer else f"User #{r.user_id}"
        restaurant = db.get(Restaurant, r.restaurant_id)
        data["restaurant_name"] = (
            restaurant.restaurant_name
            if restaurant
            else f"Restaurant #{r.restaurant_id}"
        )
        result.append(data)
    return result


# ---------------------------------------------------------------------------
# Restaurant moderation
# ---------------------------------------------------------------------------


@router.get("/restaurants", response_model=list[RestaurantOut])
def list_all_restaurants(
    db: Annotated[Session, Depends(get_db)],
) -> list[Restaurant]:
    """List all restaurants including hidden/closed (admin moderation queue).

    The public endpoint excludes hidden restaurants (SR-07); this admin-only
    view returns every status so a moderator can hide or restore them.
    """
    return db.query(Restaurant).order_by(Restaurant.restaurant_name).all()


# ---------------------------------------------------------------------------
# Audit log
# ---------------------------------------------------------------------------


def _resolve_target(
    db: Session, target_type: str | None, target_id: int | None
) -> str | None:
    """Return a human-readable label for the audit log target."""
    if target_type is None or target_id is None:
        return None
    if target_type == "user":
        u = db.get(User, target_id)
        return u.name if u else f"User #{target_id}"
    if target_type == "restaurant":
        r = db.get(Restaurant, target_id)
        return r.restaurant_name if r else f"Restaurant #{target_id}"
    if target_type == "review":
        return f"Review #{target_id}"
    if target_type == "report":
        return f"Report #{target_id}"
    return f"{target_type} #{target_id}"


@router.get("/audit-log", response_model=list[AuditLogOut])
def list_audit_log(
    db: Annotated[Session, Depends(get_db)],
    limit: int | None = 10,
) -> list[dict]:
    """Return audit log entries (admin only — SR-11). limit=None returns all."""
    q = db.query(AuditLog).order_by(AuditLog.timestamp.desc())
    if limit is not None:
        q = q.limit(limit)
    entries = q.all()

    result = []
    for e in entries:
        performer = db.get(User, e.user_id) if e.user_id else None
        result.append(
            {
                "audit_id": e.audit_id,
                "performed_by": performer.name if performer else "System",
                "action": e.action,
                "target_type": e.target_type,
                "affected": _resolve_target(db, e.target_type, e.target_id),
                "timestamp": e.timestamp,
            }
        )
    return result
