"""Pydantic schemas for audit_log endpoints.

Audit logs are written server-side only (SR-11) — there is no create schema.
The output schema is read-only for admin dashboards.
"""

from datetime import datetime

from pydantic import BaseModel


class AuditLogOut(BaseModel):
    """Read-only audit log entry for admin review."""

    audit_id: int
    performed_by: str | None = None  # resolved user name (or "System" if null)
    action: str
    target_type: str | None = None
    affected: str | None = None  # resolved target label
    timestamp: datetime

    model_config = {"from_attributes": False}
