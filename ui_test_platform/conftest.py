"""
conftest.py — Global fixtures for the UI Playwright test platform.

Lifecycle:
  session  → browser launch (once per run)
  function → page + context (fresh per test, with tracing)
"""

import os
import re
import pytest
from dotenv import load_dotenv
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, sync_playwright

load_dotenv()

# ──────────────────────────────────────────────
# Config helpers
# ──────────────────────────────────────────────

def pytest_addoption(parser):
    parser.addoption("--env", default="staging", choices=["local", "staging", "prod"],
                     help="Target environment")
    parser.addoption("--browser-type", default=os.getenv("BROWSER", "chromium"),
                     choices=["chromium", "firefox", "webkit"])


@pytest.fixture(scope="session")
def env(request) -> str:
    return request.config.getoption("--env")


@pytest.fixture(scope="session")
def base_url(env) -> str:
    urls = {
        "local":   "http://localhost:3000",
        "staging": os.getenv("STAGING_URL", "https://www.livabilityscore.com"),
        "prod":    os.getenv("PROD_URL",    "https://www.livabilityscore.com"),
    }
    return urls[env]


# ──────────────────────────────────────────────
# Browser fixtures
# ──────────────────────────────────────────────

@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as pw:
        yield pw


@pytest.fixture(scope="session")
def browser(playwright_instance: Playwright, request) -> Browser:
    browser_type = request.config.getoption("--browser-type")
    headed       = request.config.getoption("--headed")
    slow_mo      = int(os.getenv("SLOW_MO", 0))

    launcher = getattr(playwright_instance, browser_type)
    b = launcher.launch(headless=not headed, slow_mo=slow_mo)
    yield b
    b.close()


@pytest.fixture
def context(browser: Browser, base_url: str) -> BrowserContext:
    """Fresh browser context per test — isolated storage, cookies, auth state."""
    ctx = browser.new_context(
        base_url=base_url,
        viewport={
            "width":  int(os.getenv("VIEWPORT_WIDTH",  1280)),
            "height": int(os.getenv("VIEWPORT_HEIGHT", 720)),
        },
        ignore_https_errors=True,
        record_video_dir="reports/videos/" if os.getenv("RECORD_VIDEO") else None,
    )
    ctx.set_default_timeout(int(os.getenv("DEFAULT_TIMEOUT", 30_000)))
    ctx.set_default_navigation_timeout(int(os.getenv("NAVIGATION_TIMEOUT", 60_000)))
    ctx.tracing.start(screenshots=True, snapshots=True, sources=True)

    yield ctx

    # Retain trace on failure
    trace_path = f"reports/traces/{_current_test_name()}.zip"
    ctx.tracing.stop(path=trace_path)
    ctx.close()


@pytest.fixture
def page(context: BrowserContext) -> Page:
    """One page per test, automatically closed after."""
    p = context.new_page()
    yield p
    p.close()


# ──────────────────────────────────────────────
# Auth fixture — persists login state to storage
# ──────────────────────────────────────────────

@pytest.fixture(scope="session")
def authenticated_context(browser: Browser, base_url: str) -> BrowserContext:
    """
    Logs in once per session and reuses the auth state.
    Replace the login logic below with your app's actual flow.
    """
    ctx = browser.new_context(base_url=base_url)
    page = ctx.new_page()

    page.goto("/login")
    page.fill('[name="email"]',    os.getenv("TEST_USERNAME", ""))
    page.fill('[name="password"]', os.getenv("TEST_PASSWORD", ""))
    page.click('[type="submit"]')
    page.wait_for_url("**/dashboard")

    # Save auth state so other tests can reuse it
    ctx.storage_state(path="reports/auth_state.json")
    page.close()

    yield ctx
    ctx.close()


@pytest.fixture
def auth_page(authenticated_context: BrowserContext) -> Page:
    p = authenticated_context.new_page()
    yield p
    p.close()


# ──────────────────────────────────────────────
# Hooks & helpers
# ──────────────────────────────────────────────

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report  = outcome.get_result()

    if report.when == "call" and report.failed:
        page: Page = item.funcargs.get("page") or item.funcargs.get("auth_page")
        if page:
            # Sanitize: replace all characters illegal on Windows
            safe_name = re.sub(r'[\\/:*?"<>|]', '_', item.nodeid)
            os.makedirs("reports/screenshots", exist_ok=True)
            screenshot_path = f"reports/screenshots/{safe_name}.png"
            try:
                page.screenshot(path=screenshot_path, full_page=True)
                print(f"\n📸 Screenshot saved: {screenshot_path}")
            except Exception as e:
                print(f"\n⚠️  Screenshot failed: {e}")


def _current_test_name() -> str:
    worker = os.getenv("PYTEST_CURRENT_TEST", "unknown")
    return re.sub(r'[\\/:*?"<>|]', '_', worker)[:100]
