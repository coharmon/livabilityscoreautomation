"""
core/auth.py — Authentication helpers for API tests.

Supports:
  • Bearer JWT
  • API Key
  • Basic Auth
  • OAuth2 client credentials
"""

from __future__ import annotations

import base64
import os
from typing import Optional

import httpx
from dotenv import load_dotenv

load_dotenv()


def get_bearer_token(
    client: httpx.Client,
    email: Optional[str]    = None,
    password: Optional[str] = None,
    login_path: str         = "/auth/login",
) -> str:
    """
    POST credentials to `login_path` and return the JWT bearer token.
    Falls back to TEST_USER_EMAIL / TEST_USER_PASSWORD env vars.
    """
    resp = client.post(login_path, json={
        "email":    email    or os.getenv("TEST_USER_EMAIL",    ""),
        "password": password or os.getenv("TEST_USER_PASSWORD", ""),
    })
    resp.raise_for_status()
    data = resp.json()

    # Common token field names
    for field in ("access_token", "token", "jwt", "accessToken"):
        if field in data:
            return data[field]

    raise KeyError(f"No token field found in login response: {list(data.keys())}")


def get_admin_token(client: httpx.Client, login_path: str = "/auth/login") -> str:
    return get_bearer_token(
        client,
        email    = os.getenv("ADMIN_EMAIL",    ""),
        password = os.getenv("ADMIN_PASSWORD", ""),
        login_path=login_path,
    )


def basic_auth_header(username: str, password: str) -> dict:
    """Return an Authorization header dict for HTTP Basic Auth."""
    creds = base64.b64encode(f"{username}:{password}".encode()).decode()
    return {"Authorization": f"Basic {creds}"}


def oauth2_client_credentials(
    token_url: str,
    client_id: str,
    client_secret: str,
    scope: str = "",
) -> str:
    """Fetch an OAuth2 token via client_credentials grant."""
    resp = httpx.post(token_url, data={
        "grant_type":    "client_credentials",
        "client_id":     client_id,
        "client_secret": client_secret,
        "scope":         scope,
    })
    resp.raise_for_status()
    return resp.json()["access_token"]
