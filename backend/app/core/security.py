"""Security helpers for password hashing and JWT handling (SR-01, SR-02)."""

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from app.core.config import settings

# Blocklist of common / weak passwords rejected at registration (SR-01, SR-04).
# Compared case-insensitively. Not exhaustive — meant to catch the most obvious
# bad choices.
BLOCKLIST: frozenset[str] = frozenset({
    "password", "password123", "password1234", "password12345", "password123456",
    "12345678", "123456789", "1234567890", "12345678901",
    "qwerty123", "qwerty1234", "qwerty12345", "qwerty123456",
    "admin123", "admin1234", "admin12345", "admin123456",
    "letmein123", "letmein1234",
    "welcome123", "welcome1234",
    "monkey123", "monkey1234",
    "abc123456", "abc1234567",
    "iloveyou12", "iloveyou123",
    "trustno1123", "trustno11234",
    "dragon1234", "dragon12345",
    "master1234", "master12345",
    "football12", "football123",
    "baseball12", "baseball123",
    "sunshine12", "sunshine123",
    "princess12", "princess123",
    "changeme123", "changeme1234",
    "secret1234", "secret12345",
    "summer2024", "summer2025", "summer2026",
    "winter2024", "winter2025", "winter2026",
})


def hash_password(plain_password: str) -> str:
    """Return a bcrypt hash of a plaintext password (SR-01)."""
    return bcrypt.hashpw(plain_password.encode(), bcrypt.gensalt()).decode()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash (SR-01)."""
    return bcrypt.checkpw(plain_password.encode(), hashed_password.encode())


def create_access_token(
    subject: str, role: str, expires_delta: timedelta | None = None
) -> str:
    """Create a signed, expiring JWT for an authenticated user (SR-02).

    Encodes subject (user id), the role claim used by RBAC, and an expiry (exp).
    Signed with settings.JWT_SECRET_KEY / settings.JWT_ALGORITHM.
    """
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {"sub": subject, "role": role, "exp": expire}
    return jwt.encode(
        payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM
    )


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT, returning its claims (SR-02).
    Verifies the signature and expiry.  Any ``jwt.PyJWTError`` (expired,
    malformed, wrong signature, …) is re-raised as ``ValueError`` so that
    callers can uniformly catch ``(KeyError, ValueError)`` to mean
    "unusable token" and return 401.
    """
    try:
        return jwt.decode(
            token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM]
        )
    except ExpiredSignatureError as exc:
        # Specifically catch expired tokens for clearer frontend messaging
        raise ValueError("The access token has expired.") from exc
    except InvalidTokenError as exc:
        # Catch all other JWT-related errors (tampered, malformed, etc.)
        raise ValueError(f"Invalid access token: {str(exc)}") from exc
    except Exception as exc:
        # A final fallback for any unexpected system errors
        raise ValueError(
            f"An unexpected error occurred during token decoding: {str(exc)}"
        ) from exc
