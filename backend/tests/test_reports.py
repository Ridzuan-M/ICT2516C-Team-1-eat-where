"""Tests for report endpoints (Report 1 §9.4, SR-11).

Covers: authenticated users reporting a review/restaurant, input validation,
audit logging on create, and admin-only listing — plus authentication and RBAC
enforcement.
"""

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog
from app.models.report import Report, ReportStatus
from app.models.user import User, UserRole, UserStatus
from tests.conftest import auth_cookies


# ---------- Create ----------


class TestCreateReport:
    """Authenticated users can report reviews or restaurants."""

    def test_user_reports_review_returns_201(
        self, client: TestClient, db: Session
    ) -> None:
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.post(
            "/api/reports",
            json={
                "target_type": "review",
                "target_id": 42,
                "reason": "Spam",
                "details": "Looks like an ad.",
            },
            cookies=auth_cookies(reporter),
        )
        assert response.status_code == 201
        data = response.json()
        assert data["target_type"] == "review"
        assert data["target_id"] == 42
        assert data["reason"] == "Spam"
        assert data["status"] == "open"
        assert data["reporter_id"] == reporter.user_id

    def test_user_reports_restaurant_returns_201(
        self, client: TestClient, db: Session
    ) -> None:
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        db.commit()

        response = client.post(
            "/api/reports",
            json={
                "target_type": "restaurant",
                "target_id": 7,
                "reason": "Closed down",
            },
            cookies=auth_cookies(reporter),
        )
        assert response.status_code == 201
        assert response.json()["target_type"] == "restaurant"

    def test_create_report_writes_audit_log(
        self, client: TestClient, db: Session
    ) -> None:
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        db.commit()

        client.post(
            "/api/reports",
            json={"target_type": "review", "target_id": 42, "reason": "Spam"},
            cookies=auth_cookies(reporter),
        )
        actions = {e.action for e in db.query(AuditLog).all()}
        assert "report.create" in actions

    def test_create_report_unauthenticated_returns_401(
        self, client: TestClient
    ) -> None:
        response = client.post(
            "/api/reports",
            json={"target_type": "review", "target_id": 1, "reason": "Spam"},
        )
        assert response.status_code == 401

    def test_create_report_invalid_target_type_returns_422(
        self, client: TestClient, db: Session
    ) -> None:
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        db.commit()
        response = client.post(
            "/api/reports",
            json={"target_type": "user", "target_id": 1, "reason": "Spam"},
            cookies=auth_cookies(reporter),
        )
        assert response.status_code == 422

    def test_create_report_empty_reason_returns_422(
        self, client: TestClient, db: Session
    ) -> None:
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        db.commit()
        response = client.post(
            "/api/reports",
            json={"target_type": "review", "target_id": 1, "reason": ""},
            cookies=auth_cookies(reporter),
        )
        assert response.status_code == 422


# ---------- List ----------


class TestListReports:
    """Admins can list all reports; regular users cannot."""

    def test_admin_lists_reports_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        _create_report(db, reporter.user_id, "review", 42, "Spam")
        db.commit()

        response = client.get("/api/reports", cookies=auth_cookies(admin))
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 1
        assert data[0]["reason"] == "Spam"

    def test_list_reports_empty_returns_empty_list(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        db.commit()
        response = client.get("/api/reports", cookies=auth_cookies(admin))
        assert response.status_code == 200
        assert response.json() == []

    def test_list_reports_non_admin_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer = _create_user(db, "Rev", "rev@example.com", UserRole.REVIEWER)
        db.commit()
        response = client.get("/api/reports", cookies=auth_cookies(reviewer))
        assert response.status_code == 403

    def test_list_reports_unauthenticated_returns_401(self, client: TestClient) -> None:
        response = client.get("/api/reports")
        assert response.status_code == 401


# ---------- Resolve ----------


class TestResolveReport:
    """Admins can resolve a report — mark it reviewed or dismissed."""

    def test_admin_resolves_report_reviewed_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        report = _create_report(db, reporter.user_id, "review", 42, "Spam")
        db.commit()

        response = client.put(
            f"/api/reports/{report.report_id}",
            json={"status": "reviewed"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "reviewed"

    def test_admin_resolves_report_dismissed_returns_200(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        report = _create_report(db, reporter.user_id, "review", 42, "Spam")
        db.commit()

        response = client.put(
            f"/api/reports/{report.report_id}",
            json={"status": "dismissed"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 200
        assert response.json()["status"] == "dismissed"

    def test_resolve_report_writes_audit_log(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        report = _create_report(db, reporter.user_id, "review", 42, "Spam")
        db.commit()

        client.put(
            f"/api/reports/{report.report_id}",
            json={"status": "dismissed"},
            cookies=auth_cookies(admin),
        )
        actions = {e.action for e in db.query(AuditLog).all()}
        assert "report.dismissed" in actions

    def test_resolve_report_non_admin_returns_403(
        self, client: TestClient, db: Session
    ) -> None:
        reviewer = _create_user(db, "Rev", "rev@example.com", UserRole.REVIEWER)
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        report = _create_report(db, reporter.user_id, "review", 42, "Spam")
        db.commit()

        response = client.put(
            f"/api/reports/{report.report_id}",
            json={"status": "reviewed"},
            cookies=auth_cookies(reviewer),
        )
        assert response.status_code == 403

    def test_resolve_report_unauthenticated_returns_401(
        self, client: TestClient, db: Session
    ) -> None:
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        report = _create_report(db, reporter.user_id, "review", 42, "Spam")
        db.commit()

        response = client.put(
            f"/api/reports/{report.report_id}", json={"status": "reviewed"}
        )
        assert response.status_code == 401

    def test_resolve_nonexistent_report_returns_404(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        db.commit()
        response = client.put(
            "/api/reports/99999",
            json={"status": "reviewed"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 404

    def test_resolve_report_invalid_status_returns_422(
        self, client: TestClient, db: Session
    ) -> None:
        admin = _create_user(db, "Admin", "admin@example.com", UserRole.ADMINISTRATOR)
        reporter = _create_user(db, "Reporter", "rep@example.com", UserRole.REVIEWER)
        report = _create_report(db, reporter.user_id, "review", 42, "Spam")
        db.commit()

        response = client.put(
            f"/api/reports/{report.report_id}",
            json={"status": "open"},
            cookies=auth_cookies(admin),
        )
        assert response.status_code == 422


# ---------- Helpers ----------


def _create_user(db: Session, name: str, email: str, role: UserRole) -> User:
    user = User(
        name=name,
        email=email,
        password="hashed_dummy",
        role=role,
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    db.flush()  # ensure user.user_id is available for FK references
    return user


def _create_report(
    db: Session,
    reporter_id: int,
    target_type: str,
    target_id: int,
    reason: str,
) -> Report:
    report = Report(
        reporter_id=reporter_id,
        target_type=target_type,
        target_id=target_id,
        reason=reason,
        status=ReportStatus.OPEN,
    )
    db.add(report)
    db.flush()
    return report
