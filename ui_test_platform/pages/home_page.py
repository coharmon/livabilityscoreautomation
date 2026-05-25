"""
pages/home_page.py — Livabilityscore.com home page (address search).
"""

from __future__ import annotations
from playwright.sync_api import Page
from .base_page import BasePage


class HomePage(BasePage):
    PATH = "/"

    # ── Selectors ──────────────────────────────────────────────
    # Adjust these if your actual element differs —
    # run: page.pause() in a test to inspect live selectors
    ADDRESS_INPUT  = 'input[placeholder*="Peachtree"]'
    SUBMIT_BUTTON  = 'button:has-text("Analyze Neighborhood")'
    ERROR_MESSAGE  = '[class*="error"], [class*="Error"], [role="alert"]'
    HERO_HEADING   = 'text="AI-Powered Neighborhood Intelligence"'

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    # def enter_address(self, address: str) -> "HomePage":
    #     self.fill(self.ADDRESS_INPUT, address)
    #     return self
    
    def enter_address(self, address: str) -> "HomePage":
        self.page.locator(self.ADDRESS_INPUT).click()
        self.page.locator(self.ADDRESS_INPUT).type(address, delay=50)
        self.page.wait_for_timeout(300)
        return self

    def submit(self) -> "HomePage":
        self.click(self.SUBMIT_BUTTON)
        return self

    def search(self, address: str) -> "HomePage":
        """One-shot: fill address and submit."""
        return self.navigate().enter_address(address).submit()

    def submit_with_enter(self) -> "HomePage":
        self.press(self.ADDRESS_INPUT, "Enter")
        return self

    def assert_input_visible(self) -> "HomePage":
        return self.assert_visible(self.ADDRESS_INPUT)

    def assert_error(self, text: str | None = None) -> "HomePage":
        self.assert_visible(self.ERROR_MESSAGE)
        if text:
            self.assert_contains_text(self.ERROR_MESSAGE, text)
        return self
    
    def assert_submit_enabled(self) -> "HomePage":
        return self.assert_enabled(self.SUBMIT_BUTTON)
