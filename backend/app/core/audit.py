"""Audit logging helper (SR-11).

Records privileged and security-sensitive actions in the audit_log table.
Used by routers for events like account creation, login, role changes,
review moderation, and account deactivation.
"""

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def request_meta(request: Request) -> dict[str, str | None]:
    """Extract IP address and User-Agent from a FastAPI Request.

    Respects X-Forwarded-For when behind a reverse proxy (Nginx).
    """
    client_ip = (
        request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        or request.client.host if request.client
        else None
    )
    return {
        "ip_address": client_ip,
        "user_agent": request.headers.get("User-Agent"),
    }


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
    """Write an immutable audit record (SR-11).

    Args:
        db: Active database session (flushed immediately).
        user_id: The user who performed the action (None if system/anonymous).
        action: Short description (e.g. 'user.register', 'review.delete').
        target_type: The kind of object affected (e.g. 'user', 'review').
        target_id: The id of the affected object.
        ip_address: Client IP address (from request_meta).
        user_agent: Client User-Agent header (from request_meta).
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
    db.flush()  # ensure it lands even if the caller later rolls back
