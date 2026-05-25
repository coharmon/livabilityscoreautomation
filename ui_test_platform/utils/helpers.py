"""
utils/helpers.py — Shared test utilities for the UI platform.
"""

from __future__ import annotations

import time
import random
import string
from faker import Faker

fake = Faker()


# ──────────────────────────────────────────────
# Data generators
# ──────────────────────────────────────────────

def random_email(domain: str = "testmail.com") -> str:
    slug = "".join(random.choices(string.ascii_lowercase, k=8))
    return f"test_{slug}@{domain}"


def random_password(length: int = 16) -> str:
    chars = string.ascii_letters + string.digits + "!@#$%"
    return "".join(random.choices(chars, k=length))


def random_name() -> str:
    return fake.name()


def random_phone() -> str:
    return fake.phone_number()


def random_address() -> dict:
    return {
        "street": fake.street_address(),
        "city":   fake.city(),
        "state":  fake.state_abbr(),
        "zip":    fake.zipcode(),
    }


# ──────────────────────────────────────────────
# Timing utilities
# ──────────────────────────────────────────────

class Timer:
    """Context manager to measure elapsed time."""

    def __enter__(self):
        self._start = time.perf_counter()
        return self

    def __exit__(self, *args):
        self.elapsed = time.perf_counter() - self._start

    @property
    def ms(self) -> float:
        return self.elapsed * 1000

    def assert_under(self, limit_ms: float):
        assert self.ms < limit_ms, f"Took {self.ms:.0f}ms, limit is {limit_ms}ms"


# ──────────────────────────────────────────────
# Network helpers
# ──────────────────────────────────────────────

def capture_requests(page, url_pattern: str) -> list[dict]:
    """
    Collect all requests matching `url_pattern` during a test step.

    Usage:
        captured = capture_requests(page, "**/api/**")
        page.click("#submit")
        assert any("login" in r["url"] for r in captured)
    """
    captured = []

    def on_request(request):
        if url_pattern.replace("*", "") in request.url or url_pattern == "*":
            captured.append({
                "url":     request.url,
                "method":  request.method,
                "headers": request.headers,
                "body":    request.post_data,
            })

    page.on("request", on_request)
    return captured


def mock_api_response(page, url_pattern: str, body: dict, status: int = 200):
    """
    Intercept and mock an API call.

    Usage:
        mock_api_response(page, "**/api/user", {"name": "Test User"})
    """
    import json
    page.route(url_pattern, lambda route, _: route.fulfill(
        status=status,
        content_type="application/json",
        body=json.dumps(body),
    ))
