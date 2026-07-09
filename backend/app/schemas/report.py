"""Pydantic schemas for report endpoints (Report 1 §9.4).

Users submit reports against reviews or restaurants; admins review them.
"""

from datetime import datetime

from pydantic import BaseModel, Field


# ---- Request schemas ----


class ReportCreate(BaseModel):
    """Payload for reporting a review or restaurant."""

    target_type: str = Field(pattern=r"^(review|restaurant)$")
    target_id: int
    reason: str = Field(min_length=1, max_length=255)
    details: str | None = Field(default=None, max_length=2000)


class ReportUpdate(BaseModel):
    """Admin action to resolve a report (mark reviewed or dismissed)."""

    status: str = Field(pattern=r"^(reviewed|dismissed)$")


# ---- Response schemas ----


class ReportOut(BaseModel):
    """Report as returned to admins."""

    report_id: int
    reporter_id: int
    target_type: str
    target_id: int
    reason: str
    details: str | None = None
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
