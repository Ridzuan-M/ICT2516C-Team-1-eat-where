"""Template router — replace with real routers (auth.py, reviews.py, ...).

Demonstrates the standard structure for a feature module:
  * an APIRouter with a prefix and tags
  * a DB session injected via Depends(get_db)
  * request validation + response shaping via Pydantic schemas

Where a route must be protected, add the auth/RBAC dependencies from
app/dependencies/, e.g. `current_user = Depends(get_current_user)`.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.example import ExampleOut

router = APIRouter(prefix="/api/example", tags=["example"])


@router.get("", response_model=list[ExampleOut])
def list_examples(db: Session = Depends(get_db)) -> list[ExampleOut]:
    """Template endpoint.

    A real handler would query via the ORM, e.g.:
        return db.query(Example).filter(Example.status == "active").all()

    Returns an empty list so it runs without seeded data.
    """
    _ = db  # the session is injected; unused in this placeholder
    return []
