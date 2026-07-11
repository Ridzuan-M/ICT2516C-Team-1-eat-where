"""Reports router — content moderation (Report 1 §9.4 reports table).

Authenticated users can report reviews or restaurants. Admins can list and
manage reports. Actions are recorded in the audit log (SR-11).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.audit import log_action
from app.core.database import get_db
from app.dependencies.auth import admin_required, get_current_user
from app.models.report import Report, ReportStatus
from app.models.user import User
from app.schemas.report import ReportCreate, ReportOut, ReportUpdate

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.post("", response_model=ReportOut, status_code=status.HTTP_201_CREATED)
def create_report(
    payload: ReportCreate,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
) -> Report:
    """Report a review or restaurant for moderation."""
    report = Report(
        reporter_id=user.user_id,
        target_type=payload.target_type,  # type: ignore[arg-type]
        target_id=payload.target_id,
        reason=payload.reason,
        details=payload.details,
        status=ReportStatus.OPEN,
    )
    db.add(report)
    db.flush()

    log_action(
        db,
        user_id=user.user_id,
        action="report.create",
        target_type=payload.target_type,
        target_id=payload.target_id,
    )
    db.commit()
    db.refresh(report)
    return report


@router.get("", response_model=list[ReportOut])
def list_reports(
    db: Annotated[Session, Depends(get_db)],
    admin_user: Annotated[User, Depends(admin_required)],
) -> list[Report]:
    """List all reports (admin only)."""
    return db.query(Report).order_by(Report.created_at.desc()).all()


@router.put("/{report_id}", response_model=ReportOut)
def resolve_report(
    report_id: int,
    payload: ReportUpdate,
    admin_user: Annotated[User, Depends(admin_required)],
    db: Annotated[Session, Depends(get_db)],
) -> Report:
    """Resolve a report — mark it reviewed or dismissed (admin only, SR-11)."""
    report = db.get(Report, report_id)
    if not report:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Report not found."
        )

    report.status = ReportStatus(payload.status)
    log_action(
        db,
        user_id=admin_user.user_id,
        action=f"report.{payload.status}",
        target_type="report",
        target_id=report.report_id,
    )
    db.commit()
    db.refresh(report)
    return report
