"""CSRF protection middleware — double-submit cookie pattern (§9.2).

On the first response, a `csrftoken` cookie is set (readable by JavaScript).
On state-changing requests (POST, PUT, DELETE, PATCH), the `X-CSRF-Token`
header must match the cookie value exactly.

The frontend at `frontend/src/api/client.js` already reads the cookie and
sends the header — this middleware makes the backend validate it.
"""

import secrets
from typing import Callable

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

CSRF_COOKIE = "csrftoken"
CSRF_HEADER = "X-CSRF-Token"
CSRF_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}


class CSRFTokenMiddleware(BaseHTTPMiddleware):
    """Double-submit cookie CSRF protection.

    - Issues a random csrftoken cookie on the first response.
    - On unsafe methods (POST/PUT/DELETE/PATCH), validates that the
      X-CSRF-Token request header matches the cookie value.
    """

    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        # --- Inbound: validate on unsafe methods ---
        if request.method.upper() not in CSRF_SAFE_METHODS:
            cookie_token = request.cookies.get(CSRF_COOKIE, "")
            header_token = request.headers.get(CSRF_HEADER, "")

            if not cookie_token or not header_token or cookie_token != header_token:
                return Response(
                    content='{"detail":"CSRF token missing or invalid."}',
                    status_code=403,
                    media_type="application/json",
                )

        response = await call_next(request)

        # --- Outbound: ensure a csrftoken cookie is set ---
        if CSRF_COOKIE not in request.cookies:
            token = secrets.token_urlsafe(32)
            response.set_cookie(
                key=CSRF_COOKIE,
                value=token,
                path="/",
                secure=True,
                httponly=False,  # JS must read this (double-submit pattern)
                samesite="strict",
                max_age=86400,  # 24 hours
            )

        return response
