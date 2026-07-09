"""Audit logging helper (SR-11).

Records privileged and security-sensitive actions in the audit_log table.
Used by routers for events like account creation, login, role changes,
review moderation, and account deactivation.
"""

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def log_action(
    db: Session,
    *,
    user_id: int | None,
    action: str,
    target_type: str | None = None,
    target_id: int | None = None,
) -> None:
    """Write an immutable audit record (SR-11).

    Args:
        db: Active database session (flushed immediately).
        user_id: The user who performed the action (None if system/anonymous).
        action: Short description (e.g. 'user.register', 'review.delete').
        target_type: The kind of object affected (e.g. 'user', 'review').
        target_id: The id of the affected object.
    """
    entry = AuditLog(
        user_id=user_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
    )
    db.add(entry)
    db.flush()  # ensure it lands even if the caller later rolls back
