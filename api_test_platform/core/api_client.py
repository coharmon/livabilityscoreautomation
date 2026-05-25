"""
core/api_client.py — Base HTTP client for the API test platform.

Features:
  • httpx-backed sync client with connection pooling
  • Automatic base URL resolution per environment
  • Built-in auth header injection
  • Request/response logging with Rich
  • Retry logic via tenacity
  • Full response wrapper with assertion helpers
"""

from __future__ import annotations

import json
import os
import time
from typing import Any, Optional

import httpx
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from tenacity import retry, stop_after_attempt, wait_exponential

load_dotenv()

console = Console()


# ──────────────────────────────────────────────
# Response wrapper
# ──────────────────────────────────────────────

class APIResponse:
    """Wraps httpx.Response with fluent assertion helpers."""

    def __init__(self, response: httpx.Response, elapsed_ms: float) -> None:
        self._r        = response
        self.elapsed   = elapsed_ms
        self.status    = response.status_code
        self.headers   = dict(response.headers)
        self.url       = str(response.url)

        try:
            self._json = response.json()
        except Exception:
            self._json = None

    @property
    def json(self) -> Any:
        return self._json

    @property
    def text(self) -> str:
        return self._r.text

    def __repr__(self) -> str:
        return f"<APIResponse {self.status} {self.url} ({self.elapsed:.0f}ms)>"

    # ── Assertions ──────────────────────────────

    def assert_status(self, expected: int) -> "APIResponse":
        assert self.status == expected, (
            f"Expected HTTP {expected}, got {self.status}\n"
            f"Body: {self.text[:500]}"
        )
        return self

    def assert_ok(self) -> "APIResponse":
        """Assert 2xx."""
        assert 200 <= self.status < 300, (
            f"Expected 2xx, got {self.status}\nBody: {self.text[:500]}"
        )
        return self

    def assert_status_in(self, *statuses: int) -> "APIResponse":
        assert self.status in statuses, \
            f"Expected one of {statuses}, got {self.status}"
        return self

    def assert_header(self, key: str, value: Optional[str] = None) -> "APIResponse":
        key_lower = key.lower()
        assert key_lower in {k.lower() for k in self.headers}, \
            f"Header '{key}' not found in response headers"
        if value is not None:
            actual = self.headers.get(key_lower) or self.headers.get(key)
            assert actual == value, f"Header '{key}': expected '{value}', got '{actual}'"
        return self

    def assert_has_key(self, *keys: str) -> "APIResponse":
        data = self.json
        for key in keys:
            assert key in data, f"Key '{key}' missing from response: {list(data.keys())}"
        return self

    def assert_field(self, key: str, expected: Any) -> "APIResponse":
        actual = self.json.get(key)
        assert actual == expected, f"Field '{key}': expected {expected!r}, got {actual!r}"
        return self

    def assert_field_type(self, key: str, typ: type) -> "APIResponse":
        actual = self.json.get(key)
        assert isinstance(actual, typ), \
            f"Field '{key}': expected type {typ.__name__}, got {type(actual).__name__}"
        return self

    def assert_list_length(self, key: str, length: int) -> "APIResponse":
        lst = self.json.get(key, [])
        assert len(lst) == length, f"'{key}' length: expected {length}, got {len(lst)}"
        return self

    def assert_list_not_empty(self, key: Optional[str] = None) -> "APIResponse":
        data = self.json.get(key) if key else self.json
        assert isinstance(data, list) and len(data) > 0, \
            f"Expected non-empty list for '{key}', got: {data}"
        return self

    def assert_faster_than(self, limit_ms: float) -> "APIResponse":
        assert self.elapsed < limit_ms, \
            f"Response took {self.elapsed:.0f}ms, limit is {limit_ms}ms"
        return self

    def assert_content_type(self, expected: str = "application/json") -> "APIResponse":
        ct = self.headers.get("content-type", "")
        assert expected in ct, f"Content-Type: expected '{expected}', got '{ct}'"
        return self


# ──────────────────────────────────────────────
# API client
# ──────────────────────────────────────────────

class APIClient:
    """
    Base HTTP client. Instantiate once per test session and share via fixture.

    Usage:
        client = APIClient()
        resp = client.get("/users/1").assert_ok().assert_has_key("id", "email")
    """

    ENV_URLS = {
        "local":   os.getenv("LOCAL_API_URL",   "http://localhost:8000/api/v1"),
        "staging": os.getenv("STAGING_API_URL", "https://api-staging.example.com/v1"),
        "prod":    os.getenv("PROD_API_URL",    "https://api.example.com/v1"),
    }

    def __init__(
        self,
        env: str = "staging",
        base_url: Optional[str] = None,
        headers: Optional[dict] = None,
        timeout: float = float(os.getenv("REQUEST_TIMEOUT", 30)),
        verbose: bool = True,
    ) -> None:
        self.base_url = base_url or self.ENV_URLS.get(env, self.ENV_URLS["staging"])
        self.verbose  = verbose
        self._session = httpx.Client(
            base_url=self.base_url,
            timeout=httpx.Timeout(timeout, connect=float(os.getenv("CONNECT_TIMEOUT", 10))),
            headers={
                "Accept":       "application/json",
                "Content-Type": "application/json",
                **(headers or {}),
            },
            follow_redirects=True,
        )

    # ── Auth ────────────────────────────────────

    def set_bearer_token(self, token: str) -> "APIClient":
        self._session.headers["Authorization"] = f"Bearer {token}"
        return self

    def set_api_key(self, key: str, header: str = "X-API-Key") -> "APIClient":
        self._session.headers[header] = key
        return self

    def clear_auth(self) -> "APIClient":
        self._session.headers.pop("Authorization", None)
        self._session.headers.pop("X-API-Key",     None)
        return self

    # ── HTTP methods ────────────────────────────

    def get(self, path: str, params: Optional[dict] = None, **kwargs) -> APIResponse:
        return self._request("GET", path, params=params, **kwargs)

    def post(self, path: str, body: Optional[dict] = None, **kwargs) -> APIResponse:
        return self._request("POST", path, json=body, **kwargs)

    def put(self, path: str, body: Optional[dict] = None, **kwargs) -> APIResponse:
        return self._request("PUT", path, json=body, **kwargs)

    def patch(self, path: str, body: Optional[dict] = None, **kwargs) -> APIResponse:
        return self._request("PATCH", path, json=body, **kwargs)

    def delete(self, path: str, **kwargs) -> APIResponse:
        return self._request("DELETE", path, **kwargs)

    # ── Core request ────────────────────────────

    @retry(
        stop=stop_after_attempt(int(os.getenv("MAX_RETRIES", 3))),
        wait=wait_exponential(multiplier=float(os.getenv("RETRY_BACKOFF", 0.5)), min=0.5, max=5),
        reraise=True,
    )
    def _request(self, method: str, path: str, **kwargs) -> APIResponse:
        start = time.perf_counter()
        response = self._session.request(method, path, **kwargs)
        elapsed  = (time.perf_counter() - start) * 1000

        wrapped = APIResponse(response, elapsed)

        if self.verbose:
            self._log(method, path, wrapped)

        return wrapped

    def _log(self, method: str, path: str, resp: APIResponse) -> None:
        color = "green" if resp.status < 400 else "red"
        line  = Text()
        line.append(f"{method:6}", style="bold cyan")
        line.append(f" {path:<40} ", style="white")
        line.append(f"HTTP {resp.status}", style=f"bold {color}")
        line.append(f"  {resp.elapsed:.0f}ms", style="dim")
        console.print(line)

    # ── Cleanup ─────────────────────────────────

    def close(self) -> None:
        self._session.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
