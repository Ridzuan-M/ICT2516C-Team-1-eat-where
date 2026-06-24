"""Template Pydantic schemas — replace with real ones.

Schemas validate and shape data crossing the API boundary:
  * Request schemas (e.g. *Create) validate untrusted input (SR-04).
  * Response schemas control exactly what leaves the app, preventing accidental
    leakage of sensitive fields like password hashes (SR-09).

Use this pattern for real modules (UserCreate/UserOut, ReviewCreate/ReviewOut, ...).
"""

from datetime import datetime

from pydantic import BaseModel, Field


class ExampleCreate(BaseModel):
    """Incoming payload — every field is validated before it reaches the DB."""

    name: str = Field(min_length=1, max_length=255)


class ExampleOut(BaseModel):
    """Outgoing representation — only the fields we choose to expose."""

    example_id: int
    name: str
    status: str
    created_at: datetime

    # Allow building this schema directly from an ORM object.
    model_config = {"from_attributes": True}
