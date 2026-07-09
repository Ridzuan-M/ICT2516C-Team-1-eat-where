"""Unit tests for password hashing primitives (SR-01) and JWT config (SR-02)."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings
from app.core.security import hash_password, verify_password


@pytest.mark.parametrize("bad_key", ["", "short", "a" * 31])
def test_empty_or_short_jwt_secret_is_rejected(bad_key: str) -> None:
    # SR-02: refuse to start with a missing/weak signing key (forgery risk).
    with pytest.raises(ValidationError):
        Settings(JWT_SECRET_KEY=bad_key)


def test_strong_jwt_secret_is_accepted() -> None:
    Settings(JWT_SECRET_KEY="a" * 32)


@pytest.mark.parametrize("field", ["MYSQL_PASSWORD", "REDIS_PASSWORD"])
def test_empty_db_or_redis_password_is_rejected(field: str) -> None:
    # SR-10: refuse to start with a blank DB/Redis password.
    with pytest.raises(ValidationError):
        Settings(JWT_SECRET_KEY="a" * 32, **{field: ""})


def test_hash_is_salted_and_not_plaintext() -> None:
    pw = "Securepass123"
    h1 = hash_password(pw)
    h2 = hash_password(pw)
    assert h1 != pw  # never stores plaintext
    assert h1 != h2  # unique salt per hash
    assert verify_password(pw, h1)
    assert verify_password(pw, h2)


def test_wrong_password_does_not_verify() -> None:
    h = hash_password("Securepass123")
    assert verify_password("wrong-password", h) is False


def test_long_password_over_72_bytes_is_supported() -> None:
    # bcrypt rejects >72 bytes; the SHA-256 pre-hash must remove that ceiling.
    pw = "A" * 200
    h = hash_password(pw)
    assert verify_password(pw, h)
    assert verify_password("A" * 199, h) is False


def test_malformed_stored_hash_returns_false_not_error() -> None:
    # A non-bcrypt stored value must yield a clean auth failure, never a 500.
    assert verify_password("anything", "not-a-real-bcrypt-hash") is False
