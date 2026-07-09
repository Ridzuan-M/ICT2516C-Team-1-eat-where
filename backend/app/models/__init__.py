"""ORM models package.

Each table from the database schema (Report 1 §9.4) has its own module:
    user.py, restaurant.py, review.py, report.py, audit_log.py

Models are imported here so SQLAlchemy Base.metadata discovers them for
table creation and Alembic auto-generation.
"""

from app.models.audit_log import AuditLog  # noqa: F401
from app.models.report import Report  # noqa: F401
from app.models.restaurant import Restaurant  # noqa: F401
from app.models.review import Review  # noqa: F401
from app.models.user import User  # noqa: F401
