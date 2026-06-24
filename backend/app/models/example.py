"""Template ORM model — replace with real models.

Shows how to map a database table (Report 1 §9.4) to a SQLAlchemy 2.0 model.
Use this structure for the real tables: users, restaurants, reviews, reports,
audit_log.

Using the ORM (rather than raw SQL strings) gives parameterized queries by
default, which is the primary defence against SQL injection (SR-04).
"""

from datetime import datetime

from sqlalchemy import DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Example(Base):
    __tablename__ = "example"  # ← your real table name, e.g. "users"

    # Primary key
    example_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    # A required string column with a length limit (mirror the schema exactly)
    name: Mapped[str] = mapped_column(String(255), nullable=False)

    # An ENUM column — keep values identical to the SQL schema
    status: Mapped[str] = mapped_column(
        Enum("active", "hidden"), default="active", nullable=False
    )

    # Timestamps managed by the database
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # Foreign keys & relationships go here when you have them, e.g.:
    #   merchant_id: Mapped[int] = mapped_column(ForeignKey("users.user_id"))
    #   merchant: Mapped["User"] = relationship(back_populates="restaurants")
