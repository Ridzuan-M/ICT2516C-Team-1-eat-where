"""Audit logging helper (SR-11).

Records privileged and security-sensitive actions in the audit_log table.
Used by routers for events like account creation, login, role changes,
review moderation, and account deactivation.
"""

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def request_meta(request: Request | None) -> dict[str, str | None]:
    """Extract source IP and user-agent from a request for audit records.

    Behind Nginx the real client IP is in X-Real-IP (set by our proxy);
    fall back to the socket peer. Splat into log_action(..., **request_meta(r)).
    """
    if request is None:
        return {"ip_address": None, "user_agent": None}
    ip = request.headers.get("x-real-ip") or (
        request.client.host if request.client else None
    )
    return {"ip_address": ip, "user_agent": request.headers.get("user-agent")}


def log_action(
    db: Session,
    *,
    user_id: int | None,
    action: str,
    target_type: str | None = None,
    target_id: int | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> None:
    """Write an audit record (SR-11).

    Args:
        db: Active database session (the row is flushed; the caller commits).
        user_id: The user who performed the action (None if system/anonymous).
        action: Short description (e.g. 'user.register', 'review.delete').
        target_type: The kind of object affected (e.g. 'user', 'review').
        target_id: The id of the affected object.
        ip_address: Source IP of the actor (see request_meta).
        user_agent: Client user-agent of the actor (see request_meta).
    """
    entry = AuditLog(
        user_id=user_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(entry)
    db.flush()
