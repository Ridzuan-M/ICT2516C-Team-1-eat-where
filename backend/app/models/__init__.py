"""ORM models package.

Each table from the database schema (Report 1 §9.4) gets its own module here:
    user.py, restaurant.py, review.py, report.py, audit.py

See `example.py` for the pattern to follow. Import your models in this file so
SQLAlchemy and Alembic (if used) can discover them, e.g.:

    from app.models.user import User           # noqa: F401
    from app.models.restaurant import Restaurant  # noqa: F401
"""
