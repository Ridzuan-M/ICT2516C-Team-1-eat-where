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
    password: str = Field(min_length=16, max_length=128)
    role: str = Field(default="reviewer", pattern=r"^(reviewer|merchant)$")

    @field_validator("password")
    @classmethod
    def password_not_weak(cls, v: str) -> str:
        from app.core.security import BLOCKLIST

        if v.lower() in BLOCKLIST:
            raise ValueError("Password is too common.")
        return v

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, v: str) -> str:
        return v.strip() if isinstance(v, str) else v

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower() if isinstance(v, str) else v


class UserLogin(BaseModel):
    """Login payload (FR-AM05)."""

    email: EmailStr
    password: str = Field(min_length=1)  # non-empty; verify against hash

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: str) -> str:
        return v.strip().lower() if isinstance(v, str) else v


class UserUpdate(BaseModel):
    """Fields a user can update on their own profile (FR-AM03)."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    email: EmailStr | None = Field(default=None, max_length=255)
    bio: str | None = Field(default=None, max_length=500)
    password: str | None = Field(default=None, min_length=16, max_length=128)

    @field_validator("name", mode="before")
    @classmethod
    def normalize_name(cls, v: str | None) -> str | None:
        return v.strip() if isinstance(v, str) else v

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, v: str | None) -> str | None:
        return v.strip().lower() if isinstance(v, str) else v


class AdminUserPatch(BaseModel):
    """Fields an admin can change on any user (FR-AM04, SR-06)."""

    role: str | None = Field(
        default=None, pattern=r"^(reviewer|merchant|administrator)$"
    )
    status: str | None = Field(
        default=None, pattern=r"^(active|pending|hidden|deactivated)$"
    )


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


class AdminUserOut(UserOut):
    """Extended user view for the admin dashboard — includes registration
    metadata from the audit log to help spot spam / suspicious sign-ups."""

    registered_at: datetime | None = None
    registration_ip: str | None = None
    registration_ua: str | None = None
