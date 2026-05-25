"""
conftest.py — Global fixtures for the API test platform.
"""

import os
import pytest
from dotenv import load_dotenv

from core.api_client import APIClient

load_dotenv()


# ──────────────────────────────────────────────
# CLI options
# ──────────────────────────────────────────────

def pytest_addoption(parser):
    parser.addoption(
        "--env", default=os.getenv("ENV", "staging"),
        choices=["local", "staging", "prod"],
        help="Target environment",
    )
    parser.addoption(
        "--verbose-http", action="store_true", default=False,
        help="Print every HTTP request/response",
    )


@pytest.fixture(scope="session")
def env(request) -> str:
    return request.config.getoption("--env")


@pytest.fixture(scope="session")
def verbose_http(request) -> bool:
    return request.config.getoption("--verbose-http")


# ──────────────────────────────────────────────
# Client fixtures
# ──────────────────────────────────────────────

@pytest.fixture(scope="session")
def api(env, verbose_http) -> APIClient:
    """Unauthenticated API client shared across the whole session."""
    client = APIClient(env=env, verbose=verbose_http)
    yield client
    client.close()


@pytest.fixture(scope="session")
def authed_api(api: APIClient) -> APIClient:
    """
    Authenticated client — logs in once per session.
    Replace with your actual auth flow.
    """
    api_key = os.getenv("API_KEY")
    if api_key:
        api.set_api_key(api_key)
    else:
        # Example: POST /auth/login → Bearer token
        resp = api.post("/auth/login", {
            "email":    os.getenv("TEST_USER_EMAIL",    "test@example.com"),
            "password": os.getenv("TEST_USER_PASSWORD", "password"),
        })
        if resp.status == 200 and resp.json:
            token = (resp.json.get("access_token")
                     or resp.json.get("token")
                     or resp.json.get("jwt"))
            if token:
                api.set_bearer_token(token)
    return api


@pytest.fixture(scope="session")
def admin_api(env, verbose_http) -> APIClient:
    """Admin-scoped client for privileged operations."""
    client = APIClient(env=env, verbose=verbose_http)
    resp = client.post("/auth/login", {
        "email":    os.getenv("ADMIN_EMAIL",    "admin@example.com"),
        "password": os.getenv("ADMIN_PASSWORD", "adminpass"),
    })
    if resp.status == 200 and resp.json:
        token = resp.json.get("access_token") or resp.json.get("token")
        if token:
            client.set_bearer_token(token)
    yield client
    client.close()


# ──────────────────────────────────────────────
# Teardown helpers
# ──────────────────────────────────────────────

@pytest.fixture
def cleanup_ids():
    """
    Accumulate resource IDs created during a test and delete them after.

    Usage:
        def test_create_user(authed_api, cleanup_ids):
            resp = authed_api.post("/users", {...}).assert_status(201)
            cleanup_ids["users"].append(resp.json["id"])
    """
    created: dict[str, list] = {}
    yield created
    # Tests add teardown logic via the `cleanup_ids` dict
    # Real teardown: iterate and call DELETE per resource type
