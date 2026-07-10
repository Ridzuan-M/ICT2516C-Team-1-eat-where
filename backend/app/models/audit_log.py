"""AuditLog ORM model — maps the `audit_log` table (Report 1 §9.4).

Records privileged and security-sensitive actions for non-repudiation (SR-11).
The user_id FK is nullable (ON DELETE SET NULL) so logs survive user deletion.

Note: this table uses `timestamp` as the column name, unlike other tables that
use `created_at`. The model matches the schema exactly.
"""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class AuditLog(Base):
    __tablename__ = "audit_log"

    audit_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.user_id", ondelete="SET NULL"), nullable=True
    )
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    target_type: Mapped[str | None] = mapped_column(String(50))
    target_id: Mapped[int | None] = mapped_column(Integer)
    # Source of the action, for forensics / non-repudiation (SR-11).
    ip_address: Mapped[str | None] = mapped_column(String(45))  # IPv4/IPv6
    user_agent: Mapped[str | None] = mapped_column(String(255))
    timestamp: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    def __repr__(self) -> str:
        return f"<AuditLog {self.audit_id} {self.action}>"
