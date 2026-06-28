"""Pydantic schemas for audit_log endpoints.

Audit logs are written server-side only (SR-11) — there is no create schema.
The output schema is read-only for admin dashboards.
"""

from datetime import datetime

from pydantic import BaseModel


class AuditLogOut(BaseModel):
    """Read-only audit log entry for admin review."""

    audit_id: int
    user_id: int | None = None  # nullable if user was deleted
    action: str
    target_type: str | None = None
    target_id: int | None = None
    timestamp: datetime

    model_config = {"from_attributes": True}
