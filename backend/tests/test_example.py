"""Template test — replace with real module tests.

Shows how to test a router with the TestClient. Use this style for real
module tests: assert status codes, response shape, validation errors, and
(once authentication is implemented) authorization rules.
"""

from fastapi.testclient import TestClient


def test_list_examples_returns_empty(client: TestClient) -> None:
    response = client.get("/api/example")
    assert response.status_code == 200
    assert response.json() == []
