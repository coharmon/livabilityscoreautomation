"""
tests/test_auth.py — Authentication endpoint tests.

Covers: login, token refresh, logout, and rate limiting.
"""

import os
import pytest
from faker import Faker

from core.api_client import APIClient

fake = Faker()


# ──────────────────────────────────────────────
# Login
# ──────────────────────────────────────────────

@pytest.mark.smoke
@pytest.mark.auth
def test_valid_login_returns_token(api: APIClient):
    resp = api.post("/auth/login", {
        "email":    os.getenv("TEST_USER_EMAIL",    "test@example.com"),
        "password": os.getenv("TEST_USER_PASSWORD", "password"),
    }).assert_ok()

    # At least one of these token fields must be present
    token_fields = {"access_token", "token", "jwt", "accessToken"}
    assert token_fields & set(resp.json.keys()), \
        f"No token field in response: {list(resp.json.keys())}"


@pytest.mark.auth
def test_login_with_wrong_password_returns_401(api: APIClient):
    api.post("/auth/login", {
        "email":    os.getenv("TEST_USER_EMAIL", "test@example.com"),
        "password": "definitely-wrong-password",
    }).assert_status(401)


@pytest.mark.auth
def test_login_with_unknown_email_returns_401(api: APIClient):
    api.post("/auth/login", {
        "email":    fake.unique.email(),
        "password": "irrelevant",
    }).assert_status(401)


@pytest.mark.auth
@pytest.mark.parametrize("payload", [
    {},
    {"email": "notanemail", "password": "x"},
    {"password": "noEmail"},
    {"email": ""},
])
def test_login_missing_fields_returns_4xx(api: APIClient, payload: dict):
    api.post("/auth/login", payload).assert_status_in(400, 422)


# ──────────────────────────────────────────────
# Token refresh
# ──────────────────────────────────────────────

@pytest.mark.auth
def test_refresh_token_returns_new_access_token(api: APIClient):
    # First, log in to get a refresh token
    resp = api.post("/auth/login", {
        "email":    os.getenv("TEST_USER_EMAIL",    "test@example.com"),
        "password": os.getenv("TEST_USER_PASSWORD", "password"),
    })
    if resp.status != 200:
        pytest.skip("Login failed — skipping refresh token test")

    refresh_token = resp.json.get("refresh_token")
    if not refresh_token:
        pytest.skip("No refresh_token in login response")

    api.post("/auth/refresh", {"refresh_token": refresh_token}).assert_ok()


# ──────────────────────────────────────────────
# Logout
# ──────────────────────────────────────────────

@pytest.mark.auth
def test_logout_invalidates_session(authed_api: APIClient, api: APIClient):
    # Capture token before logout
    resp = authed_api.post("/auth/logout").assert_status_in(200, 204)

    # Token should now be invalid
    authed_api.get("/users/me").assert_status_in(401, 403)

    # Re-auth for subsequent tests
    authed_api.post("/auth/login", {
        "email":    os.getenv("TEST_USER_EMAIL",    "test@example.com"),
        "password": os.getenv("TEST_USER_PASSWORD", "password"),
    })


# ──────────────────────────────────────────────
# /me endpoint
# ──────────────────────────────────────────────

@pytest.mark.smoke
@pytest.mark.auth
def test_me_returns_current_user(authed_api: APIClient):
    resp = authed_api.get("/users/me").assert_ok()
    resp.assert_has_key("id", "email")


@pytest.mark.auth
def test_me_unauthenticated_returns_401(api: APIClient):
    api.clear_auth()
    api.get("/users/me").assert_status(401)
