"""Shared pytest fixtures with test-database dependency overrides.

Uses a SQLite in-memory database by default (fast, works in CI without external
services). Set TEST_DATABASE_URL to a MySQL URI to run against a real MySQL
instance (e.g. `mysql+pymysql://user:pass@localhost:3306/eatwhere_test`).

Every test gets a fresh set of tables created/dropped per function, ensuring
isolation without manual cleanup.
"""

import os

# Must be set BEFORE app is imported so config picks up the value.
os.environ.setdefault(
    "JWT_SECRET_KEY", "test-secret-key-for-pytest-only-0123456789abcdef"
)
os.environ.setdefault("MYSQL_PASSWORD", "test")
os.environ.setdefault("REDIS_PASSWORD", "test")

from collections.abc import Generator  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine, event  # noqa: E402
from sqlalchemy.orm import Session, sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from app.core.database import Base, get_db  # noqa: E402
from app.core.security import create_access_token  # noqa: E402
from app.core.csrf import CSRF_COOKIE, CSRF_HEADER  # noqa: E402
from app.dependencies.auth import JWT_COOKIE  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import User  # noqa: E402

# ---- Test database engine ----

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL",
    "sqlite:///:memory:",  # default: fast in-memory SQLite for CI
)

# StaticPool ensures all connections share the same in-memory database,
# which is critical for :memory: SQLite — otherwise each new connection
# sees a different, empty database.
_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in TEST_DATABASE_URL else {},
    poolclass=StaticPool if "sqlite" in TEST_DATABASE_URL else None,
    echo=False,
)

# Enable foreign key enforcement for SQLite (off by default).
if "sqlite" in TEST_DATABASE_URL:

    @event.listens_for(_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


_TestSessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)


# ---- Dependency override ----


def _override_get_db() -> Generator[Session, None, None]:
    """Test replacement for app.core.database.get_db."""
    db = _TestSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = _override_get_db


# ---- Fixtures ----


@pytest.fixture(autouse=True)
def _setup_db() -> Generator[None, None, None]:
    """Create all tables before each test, drop them after.

    Autouse so every test starts with a clean, empty database.
    """
    Base.metadata.create_all(bind=_engine)
    yield
    Base.metadata.drop_all(bind=_engine)


@pytest.fixture
def db() -> Generator[Session, None, None]:
    """A fresh DB session for tests that need direct DB access."""
    session = _TestSessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def client() -> TestClient:
    """FastAPI TestClient pre-configured with CSRF cookie + header.

    The CSRF cookie and header match, so the double-submit check in
    CSRFTokenMiddleware always passes during tests.
    """
    c = TestClient(app)
    c.cookies.set(CSRF_COOKIE, "test-csrf-token", path="/")
    c.headers[CSRF_HEADER] = "test-csrf-token"
    return c


# ---- Auth helpers for tests ----


def auth_cookies(user: User) -> dict[str, str]:
    """Return a cookie dict that authenticates as `user`.

    Creates a real JWT signed with the app's secret key, so the router's
    `get_current_user` dependency resolves it normally via the cookie.
    Also includes a CSRF token cookie for write requests.
    """
    # role may be a UserRole enum (MySQL) or a plain str (SQLite).
    role = user.role.value if hasattr(user.role, "value") else str(user.role)
    token = create_access_token(subject=str(user.user_id), role=role)
    return {JWT_COOKIE: token, CSRF_COOKIE: "test-csrf-token"}


def csrf_header() -> dict[str, str]:
    """Return the X-CSRF-Token header matching the test CSRF cookie."""
    return {CSRF_HEADER: "test-csrf-token"}
