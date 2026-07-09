"""Unit tests for password hashing primitives (SR-01)."""

from app.core.security import hash_password, verify_password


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
