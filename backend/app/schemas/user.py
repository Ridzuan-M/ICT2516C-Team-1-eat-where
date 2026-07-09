"""Pydantic schemas for user endpoints (Report 1 §9.4).

Request schemas validate all untrusted input (SR-04).
Response schemas control exactly what leaves the app — passwords and internal
fields are never exposed (SR-09).
"""

from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


# ---- Request schemas ----


class UserCreate(BaseModel):
    """Registration payload (FR-AM01)."""

    name: str = Field(min_length=1, max_length=255)
    email: EmailStr = Field(max_length=255)
    password: str = Field(min_length=8, max_length=128)
    role: str = Field(default="reviewer", pattern=r"^(reviewer|merchant)$")

    @field_validator("password")
    @classmethod
    def password_not_weak(cls, v: str) -> str:
        # Common password blocklist (SR-01).
        _BLOCKLIST = {
            "password",
            "password1",
            "password123",
            "12345678",
            "123456789",
            "1234567890",
            "qwerty123",
            "qwerty123!",
            "letmein1",
            "welcome1",
            "admin1234",
            "iloveyou1",
        }
        if v.lower() in _BLOCKLIST:
            raise ValueError("Password is too common.")
        # Complexity requirements: uppercase + lowercase + digit (SR-01).
        if not any(c.isupper() for c in v):
            raise ValueError("Password must contain at least one uppercase letter.")
        if not any(c.islower() for c in v):
            raise ValueError("Password must contain at least one lowercase letter.")
        if not any(c.isdigit() for c in v):
            raise ValueError("Password must contain at least one digit.")
        return v


class UserLogin(BaseModel):
    """Login payload (FR-AM05)."""

    email: EmailStr
    password: str = Field(min_length=1)  # non-empty; verify against hash


class UserUpdate(BaseModel):
    """Fields a user can update on their own profile (FR-AM03)."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)
    bio: str | None = Field(default=None, max_length=500)
    password: str | None = Field(default=None, min_length=8, max_length=128)


class AdminUserPatch(BaseModel):
    """Fields an admin can change on any user (FR-AM04, SR-06)."""

    role: str | None = Field(
        default=None, pattern=r"^(reviewer|merchant|administrator)$"
    )
    status: str | None = Field(default=None, pattern=r"^(active|hidden|deactivated)$")


# ---- Response schemas ----


class UserOut(BaseModel):
    """Public-safe user representation — never includes password (SR-09)."""

    user_id: int
    name: str
    email: str
    role: str
    bio: str | None = None
    status: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
