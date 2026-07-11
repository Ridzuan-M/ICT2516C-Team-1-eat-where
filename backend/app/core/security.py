"""Security helpers for password hashing and JWT handling (SR-01, SR-02)."""

import base64
import hashlib
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import bcrypt
import jwt
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError
from app.core.config import settings

_BLOCKLIST_PATH = Path(__file__).parent / "blocklist.txt"
BLOCKLIST: set[str] = set()
if _BLOCKLIST_PATH.exists():
    with _BLOCKLIST_PATH.open(encoding="utf-8", errors="ignore") as _f:
        BLOCKLIST = {line.strip().lower() for line in _f if line.strip()}


def _prehash(plain_password: str) -> bytes:
    """Reduce any password to a fixed 44-byte token before bcrypt (SR-01)."""
    digest = hashlib.sha256(plain_password.encode()).digest()
    return base64.b64encode(digest)


def hash_password(plain_password: str) -> str:
    """Return a bcrypt hash of a plaintext password (SR-01)."""
    return bcrypt.hashpw(_prehash(plain_password), bcrypt.gensalt()).decode()


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash (SR-01)."""
    try:
        return bcrypt.checkpw(_prehash(plain_password), hashed_password.encode())
    except ValueError:
        return False


def create_access_token(
    subject: str, role: str, expires_delta: timedelta | None = None
) -> str:
    """Create a signed, expiring JWT for an authenticated user (SR-02)."""
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {"sub": subject, "role": role, "exp": expire, "jti": uuid.uuid4().hex}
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
