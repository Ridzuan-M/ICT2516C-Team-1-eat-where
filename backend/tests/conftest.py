"""Shared pytest fixtures.

The `client` fixture gives every test a FastAPI TestClient. These tests run
without a live database, so CI stays fast and green; add DB-backed fixtures
(e.g. a transactional session against a test database) as your modules need them.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
