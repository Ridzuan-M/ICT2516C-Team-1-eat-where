"""User ORM model — maps the `users` table (Report 1 §9.4).

Passwords are bcrypt hashes stored in the `password` column. This field must
never be returned in API responses or logged (SR-01, SR-09).
"""

from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum as SAEnum, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.restaurant import Restaurant
    from app.models.review import Review


class UserRole(str, Enum):
    REVIEWER = "reviewer"
    MERCHANT = "merchant"
    ADMINISTRATOR = "administrator"


class UserStatus(str, Enum):
    ACTIVE = "active"
    PENDING = "pending"
    HIDDEN = "hidden"
    DEACTIVATED = "deactivated"


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String(255), nullable=False)  # bcrypt hash
    role: Mapped[UserRole] = mapped_column(
        SAEnum("reviewer", "merchant", "administrator"),
        default=UserRole.REVIEWER,
        nullable=False,
    )
    bio: Mapped[str | None] = mapped_column(Text)
    status: Mapped[UserStatus] = mapped_column(
        SAEnum("active", "pending", "hidden", "deactivated"),
        default=UserStatus.PENDING,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    restaurants: Mapped[list["Restaurant"]] = relationship(
        back_populates="merchant", lazy="dynamic"
    )
    reviews: Mapped[list["Review"]] = relationship(
        back_populates="author", lazy="dynamic"
    )

    def __repr__(self) -> str:
        return f"<User {self.user_id} {self.email}>"
