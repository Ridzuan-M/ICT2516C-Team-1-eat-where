"""Auth router — login, register, logout (FR-AM01, FR-AM05).

Passwords are bcrypt-hashed before storage (SR-01).
JWT is set as an HttpOnly, SameSite=Strict cookie (SR-02).
Rate limiting is enforced by Nginx (SR-03).
"""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.audit import log_action, request_meta
from app.core.database import get_db
from app.core.redis_client import clear_rate, get_rate, incr_rate, revoke_jti, ttl_rate
from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.dependencies.auth import JWT_COOKIE, get_current_user
from app.models.user import User, UserRole, UserStatus
from app.schemas.user import UserCreate, UserLogin, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])

# App-layer login throttle (SR-03): lock an account after this many failed
# attempts within the rolling window (seconds).
LOGIN_MAX_FAILURES = 5
LOGIN_FAILURE_WINDOW = 900  # 15 minutes


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(
    payload: UserCreate,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> JSONResponse:
    """Register a new account (FR-AM01).

    Passwords are hashed with bcrypt before storage (SR-01).
    New accounts are created in 'pending' status and require admin approval
    before they can log in. A JWT is NOT issued until approval.
    """
    # Reject duplicate emails (SR-04: validate uniqueness).
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    user = User(
        name=payload.name,
        email=payload.email,
        password=hash_password(payload.password),
        role=UserRole(payload.role),
        status=UserStatus.PENDING,
    )
    db.add(user)
    db.flush()  # get user.user_id

    log_action(
        db,
        user_id=user.user_id,
        action="user.register",
        target_type="user",
        target_id=user.user_id,
        **request_meta(request),
    )

    db.commit()

    # Return success but do NOT issue a JWT — the account must be approved first.
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={
            "detail": "Registration successful. Your account is pending approval "
                       "by an administrator.",
        },
    )


@router.post("/login", response_model=UserOut)
def login(
    payload: UserLogin,
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
) -> User:
    """Authenticate with email + password (FR-AM05).

    Generic error message prevents account enumeration (SR-03, SR-09).
    App-layer per-account throttle (SR-03) complements Nginx's per-IP limit
    to blunt distributed credential brute-force. On success, sets the JWT
    session cookie.
    """
    fail_key = f"login_fail:{payload.email.lower()}"

    # Too many recent failures for this account → lock out temporarily.
    if get_rate(fail_key) >= LOGIN_MAX_FAILURES:
        retry_after = ttl_rate(fail_key) or LOGIN_FAILURE_WINDOW
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many failed attempts. Try again later.",
            headers={"Retry-After": str(retry_after)},
        )

    user = db.query(User).filter(User.email == payload.email).first()

    if not user or not verify_password(payload.password, user.password):
        incr_rate(fail_key, LOGIN_FAILURE_WINDOW)
        # Log failed attempt (no user_id — we don't know who).
        log_action(
            db,
            user_id=None,
            action="user.login.failed",
            target_type="user",
            **request_meta(request),
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account is not active.",
        )
    log_action(
        db,
        user_id=user.user_id,
        action="user.login",
        target_type="user",
        target_id=user.user_id,
        **request_meta(request),
    )

    clear_rate(fail_key)  # reset throttle on successful auth

    token = create_access_token(subject=str(user.user_id), role=_role_str(user))
    _set_auth_cookie(response, token)

    db.commit()
    return user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)],
    token: Annotated[str | None, Cookie(alias=JWT_COOKIE)] = None,
) -> None:
    """Clear the session cookie and revoke the token (SR-02)."""
    # Denylist this token's jti for its remaining lifetime so it cannot be
    # reused after logout, even though JWTs are otherwise stateless.
    if token:
        try:
            claims = decode_access_token(token)
            jti = claims.get("jti")
            exp = int(claims.get("exp", 0))
            ttl = exp - int(datetime.now(UTC).timestamp())
            if jti:
                revoke_jti(jti, ttl)
        except ValueError:
            pass

    log_action(
        db,
        user_id=user.user_id,
        action="user.logout",
        target_type="user",
        target_id=user.user_id,
        **request_meta(request),
    )
    db.commit()

    response.delete_cookie(
        key=JWT_COOKIE,
        path="/",
        secure=True,
        httponly=True,
        samesite="strict",
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _set_auth_cookie(response: Response, token: str) -> None:
    """Set the JWT as an HttpOnly, SameSite=Strict cookie (SR-02, SR-09)."""
    response.set_cookie(
        key=JWT_COOKIE,
        value=token,
        max_age=1800,  # 30 min — matches ACCESS_TOKEN_EXPIRE_MINUTES
        path="/",
        secure=True,
        httponly=True,  # inaccessible to JavaScript (SR-09)
        samesite="strict",  # CSRF mitigation (§9.2)
    )


def _role_str(user: User) -> str:
    """Return the user's role as a plain string (portable across DB backends)."""
    role = user.role
    return role.value if hasattr(role, "value") else str(role)
