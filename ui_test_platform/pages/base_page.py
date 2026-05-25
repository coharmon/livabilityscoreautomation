"""
pages/base_page.py — Base Page Object Model (POM).

All page objects extend BasePage, which wraps Playwright's Page
with project-level helpers: smart waits, element actions,
screenshot capture, and assertion utilities.
"""

from __future__ import annotations

import os
from typing import Optional

from playwright.sync_api import Page, Locator, expect


class BasePage:
    """Root page object. All page classes inherit from this."""

    # Override in subclasses
    PATH: str = "/"

    def __init__(self, page: Page) -> None:
        self.page = page

    # ──────────────────────────────────────────
    # Navigation
    # ──────────────────────────────────────────

    def navigate(self, path: Optional[str] = None) -> "BasePage":
        """Go to this page's PATH (or a custom path)."""
        self.page.goto(path or self.PATH)
        self.wait_for_load()
        return self

    def wait_for_load(self) -> "BasePage":
        self.page.wait_for_load_state("networkidle")
        return self

    def reload(self) -> "BasePage":
        self.page.reload()
        self.wait_for_load()
        return self

    @property
    def url(self) -> str:
        return self.page.url

    @property
    def title(self) -> str:
        return self.page.title()

    # ──────────────────────────────────────────
    # Element helpers
    # ──────────────────────────────────────────

    def find(self, selector: str) -> Locator:
        return self.page.locator(selector)

    def find_by_text(self, text: str) -> Locator:
        return self.page.get_by_text(text)

    def find_by_role(self, role: str, **kwargs) -> Locator:
        return self.page.get_by_role(role, **kwargs)

    def find_by_label(self, label: str) -> Locator:
        return self.page.get_by_label(label)

    def find_by_placeholder(self, placeholder: str) -> Locator:
        return self.page.get_by_placeholder(placeholder)

    def find_by_test_id(self, test_id: str) -> Locator:
        return self.page.get_by_test_id(test_id)

    # ──────────────────────────────────────────
    # Actions
    # ──────────────────────────────────────────

    def click(self, selector: str, **kwargs) -> "BasePage":
        self.page.locator(selector).click(**kwargs)
        return self

    def fill(self, selector: str, value: str) -> "BasePage":
        self.page.locator(selector).fill(value)
        return self

    def select(self, selector: str, value: str) -> "BasePage":
        self.page.locator(selector).select_option(value)
        return self

    def check(self, selector: str) -> "BasePage":
        self.page.locator(selector).check()
        return self

    def hover(self, selector: str) -> "BasePage":
        self.page.locator(selector).hover()
        return self

    def press(self, selector: str, key: str) -> "BasePage":
        self.page.locator(selector).press(key)
        return self

    def clear(self, selector: str) -> "BasePage":
        self.page.locator(selector).clear()
        return self

    def type_slowly(self, selector: str, text: str, delay: int = 50) -> "BasePage":
        """Simulate real typing with per-character delay (ms)."""
        self.page.locator(selector).type(text, delay=delay)
        return self

    def scroll_to(self, selector: str) -> "BasePage":
        self.page.locator(selector).scroll_into_view_if_needed()
        return self

    def drag_to(self, source: str, target: str) -> "BasePage":
        self.page.locator(source).drag_to(self.page.locator(target))
        return self

    # ──────────────────────────────────────────
    # Waits
    # ──────────────────────────────────────────

    def wait_for_selector(self, selector: str, state: str = "visible", timeout: int = 10_000):
        return self.page.wait_for_selector(selector, state=state, timeout=timeout)

    def wait_for_url(self, url_pattern: str, timeout: int = 15_000) -> "BasePage":
        self.page.wait_for_url(url_pattern, timeout=timeout)
        return self

    def wait_for_text(self, text: str, timeout: int = 10_000) -> "BasePage":
        self.page.get_by_text(text).wait_for(timeout=timeout)
        return self

    def wait_for_network_idle(self) -> "BasePage":
        self.page.wait_for_load_state("networkidle")
        return self

    # ──────────────────────────────────────────
    # Assertions (wraps Playwright expect)
    # ──────────────────────────────────────────

    def assert_visible(self, selector: str, timeout: int = 5_000) -> "BasePage":
        expect(self.page.locator(selector)).to_be_visible(timeout=timeout)
        return self

    def assert_hidden(self, selector: str) -> "BasePage":
        expect(self.page.locator(selector)).to_be_hidden()
        return self

    def assert_text(self, selector: str, text: str) -> "BasePage":
        expect(self.page.locator(selector)).to_have_text(text)
        return self

    def assert_contains_text(self, selector: str, text: str) -> "BasePage":
        expect(self.page.locator(selector)).to_contain_text(text)
        return self

    def assert_value(self, selector: str, value: str) -> "BasePage":
        expect(self.page.locator(selector)).to_have_value(value)
        return self

    def assert_url_contains(self, fragment: str) -> "BasePage":
        expect(self.page).to_have_url(f"**{fragment}**")
        return self

    def assert_title(self, title: str) -> "BasePage":
        expect(self.page).to_have_title(title)
        return self

    def assert_count(self, selector: str, count: int) -> "BasePage":
        expect(self.page.locator(selector)).to_have_count(count)
        return self

    def assert_checked(self, selector: str) -> "BasePage":
        expect(self.page.locator(selector)).to_be_checked()
        return self

    def assert_enabled(self, selector: str) -> "BasePage":
        expect(self.page.locator(selector)).to_be_enabled()
        return self

    def assert_disabled(self, selector: str) -> "BasePage":
        expect(self.page.locator(selector)).to_be_disabled()
        return self

    # ──────────────────────────────────────────
    # Utilities
    # ──────────────────────────────────────────

    def screenshot(self, name: str = "screenshot", full_page: bool = True) -> str:
        os.makedirs("reports/screenshots", exist_ok=True)
        path = f"reports/screenshots/{name}.png"
        self.page.screenshot(path=path, full_page=full_page)
        return path

    def get_text(self, selector: str) -> str:
        return self.page.locator(selector).inner_text()

    def get_attribute(self, selector: str, attr: str) -> Optional[str]:
        return self.page.locator(selector).get_attribute(attr)

    def get_all_texts(self, selector: str) -> list[str]:
        return self.page.locator(selector).all_inner_texts()

    def is_visible(self, selector: str) -> bool:
        return self.page.locator(selector).is_visible()

    def count(self, selector: str) -> int:
        return self.page.locator(selector).count()

    def execute_script(self, script: str, *args):
        return self.page.evaluate(script, *args)

    def accept_dialog(self) -> "BasePage":
        self.page.on("dialog", lambda d: d.accept())
        return self

    def dismiss_dialog(self) -> "BasePage":
        self.page.on("dialog", lambda d: d.dismiss())
        return self

    def intercept_request(self, url_pattern: str, handler) -> "BasePage":
        self.page.route(url_pattern, handler)
        return self
