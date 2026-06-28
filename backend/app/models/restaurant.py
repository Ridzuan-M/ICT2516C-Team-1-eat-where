"""Restaurant ORM model — maps the `restaurants` table (Report 1 §9.4).

Includes a hybrid_property `avg_rating` computed from the average of all
published reviews, matching the `rating` field the frontend expects.
"""

from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, String, Text, func, select
from sqlalchemy.ext.hybrid import hybrid_property
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.review import Review
    from app.models.user import User


class RestaurantStatus(str, Enum):
    ACTIVE = "active"
    HIDDEN = "hidden"
    CLOSED = "closed"


class Restaurant(Base):
    __tablename__ = "restaurants"

    restaurant_id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    merchant_id: Mapped[int] = mapped_column(
        ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False
    )
    restaurant_name: Mapped[str] = mapped_column(String(255), nullable=False)
    cuisine_type: Mapped[str | None] = mapped_column(String(100))
    location: Mapped[str | None] = mapped_column(String(255))
    latitude: Mapped[Decimal | None] = mapped_column()  # DECIMAL(10,7) from schema
    longitude: Mapped[Decimal | None] = mapped_column()
    description: Mapped[str | None] = mapped_column(Text)
    status: Mapped[RestaurantStatus] = mapped_column(
        SAEnum("active", "hidden", "closed"),
        default=RestaurantStatus.ACTIVE,
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    merchant: Mapped["User"] = relationship(back_populates="restaurants")
    reviews: Mapped[list["Review"]] = relationship(
        back_populates="restaurant", lazy="dynamic"
    )

    @hybrid_property
    def avg_rating(self) -> float | None:
        """Average of all published reviews for this restaurant.

        Computed eagerly by the router via a joined/aggregated query; the
        hybrid_property lets us also use it in filters if needed.
        """
        from app.models.review import Review

        published = [r for r in self.reviews if r.status == "published"]
        if not published:
            return None
        return round(sum(r.rating for r in published) / len(published), 1)

    @avg_rating.expression  # type: ignore[no-redef]
    def avg_rating(cls):
        from app.models.review import Review
        from sqlalchemy.sql import func as safunc

        return (
            select(safunc.round(safunc.avg(Review.rating), 1))
            .where(Review.restaurant_id == cls.restaurant_id)
            .where(Review.status == "published")
            .correlate(cls)
            .scalar_subquery()
        )

    def __repr__(self) -> str:
        return f"<Restaurant {self.restaurant_id} {self.restaurant_name}>"
