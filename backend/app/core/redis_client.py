"""Redis client and cache helpers for response caching (SR-08).

All public functions degrade gracefully: if Redis is unreachable the
app continues to serve responses directly from the database.
"""

import json
import logging
from typing import Any

import redis as redis_lib

from app.core.config import settings

logger = logging.getLogger(__name__)

# Sentinel so we don't retry a failed connection on every request.
_UNAVAILABLE = object()
_client: redis_lib.Redis | object | None = None


def _get_client() -> redis_lib.Redis | None:
    global _client
    if _client is _UNAVAILABLE:
        return None
    if _client is None:
        try:
            c = redis_lib.Redis(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                password=settings.REDIS_PASSWORD or None,
                decode_responses=True,
                socket_connect_timeout=2,
                socket_timeout=2,
            )
            c.ping()
            _client = c
            logger.info(
                "Redis connected (%s:%s)", settings.REDIS_HOST, settings.REDIS_PORT
            )
        except Exception as exc:
            logger.warning("Redis unavailable — response caching disabled: %s", exc)
            _client = _UNAVAILABLE
            return None
    return _client  # type: ignore[return-value]


def cache_get(key: str) -> Any | None:
    """Return a deserialized cached value, or None on miss or error."""
    client = _get_client()
    if client is None:
        return None
    try:
        raw = client.get(key)
        return json.loads(raw) if raw is not None else None
    except Exception:
        return None


def cache_set(key: str, value: Any, ttl: int = 60) -> None:
    """Serialize and store value under key with a TTL in seconds."""
    client = _get_client()
    if client is None:
        return
    try:
        client.setex(key, ttl, json.dumps(value, default=str))
    except Exception:  # nosec B110 — graceful degradation if Redis is unavailable
        pass


def incr_rate(key: str, window: int) -> int:
    """Increment a rolling counter and return its new value (SR-03).

    Sets the TTL to `window` seconds on the first hit. Returns 0 if Redis is
    unavailable so callers fail open (never lock users out on an outage).
    """
    client = _get_client()
    if client is None:
        return 0
    try:
        n = int(client.incr(key))
        if n == 1:
            client.expire(key, window)
        return n
    except Exception:
        return 0


def get_rate(key: str) -> int:
    """Return the current counter value for `key`, or 0 on miss/error."""
    client = _get_client()
    if client is None:
        return 0
    try:
        raw = client.get(key)
        return int(raw) if raw is not None else 0
    except Exception:
        return 0


def ttl_rate(key: str) -> int:
    """Return seconds remaining on a rate-limit counter (0 if none/unknown)."""
    client = _get_client()
    if client is None:
        return 0
    try:
        ttl = int(client.ttl(key))
        return ttl if ttl > 0 else 0
    except Exception:
        return 0


def clear_rate(key: str) -> None:
    """Reset a rate-limit counter (e.g. after a successful login)."""
    client = _get_client()
    if client is None:
        return
    try:
        client.delete(key)
    except Exception:  # nosec B110 — graceful degradation if Redis is unavailable
        pass


def revoke_jti(jti: str, ttl: int) -> None:
    """Add a token id to the logout denylist (SR-02).

    TTL should be the token's remaining lifetime so the entry expires with
    the token. Fails open if Redis is unavailable (token still self-expires).
    """
    client = _get_client()
    if client is None or ttl <= 0:
        return
    try:
        client.setex(f"denylist:{jti}", ttl, "1")
    except Exception:  # nosec B110 — graceful degradation if Redis is unavailable
        pass


def is_jti_revoked(jti: str) -> bool:
    """Return True only if the token id is on the logout denylist (SR-02)."""
    client = _get_client()
    if client is None:
        return False
    try:
        return client.exists(f"denylist:{jti}") == 1
    except Exception:
        return False


def cache_delete_pattern(pattern: str) -> None:
    """Delete all keys matching a glob pattern using SCAN (safe for production)."""
    client = _get_client()
    if client is None:
        return
    try:
        cursor = 0
        while True:
            cursor, keys = client.scan(cursor, match=pattern, count=100)
            if keys:
                client.delete(*keys)
            if cursor == 0:
                break
    except Exception:  # nosec B110 — graceful degradation if Redis is unavailable
        pass


# ---------------------------------------------------------------------------
# Rate limiting helpers (SR-03) — graceful degradation if Redis is down.
# ---------------------------------------------------------------------------

RATE_PREFIX = "rate:"
DENYLIST_PREFIX = "jti_denylist:"


def get_rate(key: str) -> int:
    """Return the current counter for a rate-limit key, or 0 on error."""
    client = _get_client()
    if client is None:
        return 0
    try:
        val = client.get(f"{RATE_PREFIX}{key}")
        return int(val) if val is not None else 0
    except Exception:
        return 0


def incr_rate(key: str, window_seconds: int) -> int:
    """Increment a rate-limit counter with a sliding TTL window.

    Returns the new count, or 0 on error.
    """
    client = _get_client()
    if client is None:
        return 0
    try:
        full_key = f"{RATE_PREFIX}{key}"
        count = client.incr(full_key)
        if count == 1:
            client.expire(full_key, window_seconds)
        return count
    except Exception:
        return 0


def ttl_rate(key: str) -> int | None:
    """Return remaining TTL in seconds for a rate-limit key, or None."""
    client = _get_client()
    if client is None:
        return None
    try:
        ttl = client.ttl(f"{RATE_PREFIX}{key}")
        return ttl if ttl > 0 else None
    except Exception:
        return None


def clear_rate(key: str) -> None:
    """Delete a rate-limit counter (e.g. after successful login)."""
    client = _get_client()
    if client is None:
        return
    try:
        client.delete(f"{RATE_PREFIX}{key}")
    except Exception:
        pass


def revoke_jti(jti: str, ttl: int) -> None:
    """Add a JWT ID to the denylist for its remaining lifetime (SR-02)."""
    client = _get_client()
    if client is None:
        return
    try:
        client.setex(f"{DENYLIST_PREFIX}{jti}", ttl, "1")
    except Exception:
        pass
