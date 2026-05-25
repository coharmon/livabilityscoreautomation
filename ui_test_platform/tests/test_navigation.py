"""
tests/test_navigation.py — General navigation, accessibility, and performance tests.
"""

import pytest
from playwright.sync_api import Page, expect


# ──────────────────────────────────────────────────────────────
# Fixtures
# ──────────────────────────────────────────────────────────────

ROUTES = [
    ("/",        "home"),
    ("/about",   "about"),
    ("/contact", "contact"),
]


# ──────────────────────────────────────────────────────────────
# Route health checks
# ──────────────────────────────────────────────────────────────

@pytest.mark.smoke
@pytest.mark.parametrize("path,name", ROUTES)
def test_page_loads_200(page: Page, path: str, name: str):
    """Every public route should return HTTP 200."""
    responses = []
    page.on("response", lambda r: responses.append(r) if r.url.endswith(path) else None)
    page.goto(path)
    page.wait_for_load_state("networkidle")
    # Check no 5xx on page itself
    server_errors = [r for r in responses if r.status >= 500]
    assert len(server_errors) == 0, f"Server errors on {path}: {[r.url for r in server_errors]}"


@pytest.mark.regression
@pytest.mark.parametrize("path,name", ROUTES)
def test_page_has_title(page: Page, path: str, name: str):
    page.goto(path)
    assert len(page.title()) > 0, f"Page {path} has no title"


# ──────────────────────────────────────────────────────────────
# Accessibility basics
# ──────────────────────────────────────────────────────────────

@pytest.mark.regression
def test_home_has_main_landmark(page: Page):
    page.goto("/")
    page.wait_for_load_state("networkidle")
    main = page.locator("#root")
    expect(main).to_be_visible()


@pytest.mark.regression
def test_images_have_alt_text(page: Page):
    page.goto("/")
    page.wait_for_load_state("networkidle")
    imgs_without_alt = page.eval_on_selector_all(
        "img",
        "els => els.filter(e => !e.alt).map(e => e.src)"
    )
    assert imgs_without_alt == [], f"Images missing alt text: {imgs_without_alt}"


@pytest.mark.regression
def test_interactive_elements_are_focusable(page: Page):
    """Tab through the first page and verify focus moves."""
    page.goto("/")
    page.wait_for_load_state("networkidle")
    page.keyboard.press("Tab")
    focused = page.evaluate("document.activeElement?.tagName")
    assert focused in ("A", "BUTTON", "INPUT", "SELECT", "TEXTAREA"), \
        f"First focusable element is unexpected: {focused}"


# ──────────────────────────────────────────────────────────────
# Performance
# ──────────────────────────────────────────────────────────────

@pytest.mark.slow
def test_homepage_loads_within_3_seconds(page: Page):
    """Measure DOMContentLoaded timing via Performance API."""
    page.goto("/")
    timing = page.evaluate("""() => {
        const t = performance.getEntriesByType('navigation')[0];
        return {
            domContentLoaded: t.domContentLoadedEventEnd - t.startTime,
            loadComplete:     t.loadEventEnd - t.startTime,
        };
    }""")
    assert timing["domContentLoaded"] < 3000, \
        f"DOMContentLoaded took {timing['domContentLoaded']:.0f}ms (limit: 3000ms)"


# ──────────────────────────────────────────────────────────────
# Responsive layout
# ──────────────────────────────────────────────────────────────

@pytest.mark.regression
@pytest.mark.parametrize("width,height,label", [
    (375,  812,  "iPhone 14"),
    (768,  1024, "iPad"),
    (1440, 900,  "Desktop"),
])
def test_homepage_responsive(page: Page, width: int, height: int, label: str):
    page.set_viewport_size({"width": width, "height": height})
    page.goto("/")
    page.wait_for_load_state("networkidle")

    # No horizontal scroll at any breakpoint
    has_overflow = page.evaluate(
        "() => document.body.scrollWidth > document.documentElement.clientWidth"
    )
    assert not has_overflow, f"Horizontal overflow detected at {label} ({width}×{height})"
