"""Security helpers for password hashing and JWT handling (SR-01, SR-02).

These define the *contract* for each function; the bodies are to be implemented.
The recommended approach is shown in each docstring — do not implement custom
crypto; use the pinned libraries (bcrypt, pyjwt).
"""

from datetime import timedelta

# from datetime import UTC, datetime
# import bcrypt
# import jwt
# from app.core.config import settings


def hash_password(plain_password: str) -> str:
    """Return a bcrypt hash of a plaintext password (SR-01).

    Reference implementation:
        return bcrypt.hashpw(plain_password.encode(), bcrypt.gensalt()).decode()
    """
    raise NotImplementedError("Implement password hashing (SR-01).")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash (SR-01).

    Reference implementation:
        return bcrypt.checkpw(plain_password.encode(), hashed_password.encode())
    """
    raise NotImplementedError("Implement password verification (SR-01).")


def create_access_token(
    subject: str, role: str, expires_delta: timedelta | None = None
) -> str:
    """Create a signed, expiring JWT for an authenticated user (SR-02).

    Encode at least: subject (user id), the role claim used by RBAC, and an
    expiry (exp). Sign with settings.JWT_SECRET_KEY / settings.JWT_ALGORITHM.

    Reference implementation:
        expire = datetime.now(UTC) + (
            expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        payload = {"sub": subject, "role": role, "exp": expire}
        return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    """
    raise NotImplementedError("Implement JWT creation (SR-02).")


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT, returning its claims (SR-02).

    Must verify the signature and expiry, raising on invalid/expired tokens.

    Reference implementation:
        return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    """
    raise NotImplementedError("Implement JWT decoding (SR-02).")
