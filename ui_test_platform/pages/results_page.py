"""
pages/results_page.py — Livabilityscore.com results/score page.
"""

from __future__ import annotations
from playwright.sync_api import Page
from .base_page import BasePage


class ResultsPage(BasePage):
    PATH = "/"   # results render on same page after search

    # ── Score card selectors ────────────────────────────────────
    # Cards have no class names — target by unique structural content
    SCORE_CARD         = 'svg circle[stroke-dasharray]'   # each card has an SVG gauge
    OVERALL_SCORE      = 'div:text-is("Overall Score")'
    RESULTS_CONTAINER  = 'div:has-text("Livability Rating")'
    ADDRESS_DISPLAY    = 'div:has-text("Livability Rating")'
    INVESTOR_TOGGLE    = 'div[style*="border-radius: 12px"][style*="cursor: pointer"]'
    INVESTOR_PANEL     = 'div:text-is("📈 Investor Analysis")'
    COMMUTE_SECTION    = 'div:has-text("Commute")'
    COMMUTE_EXPAND_BTN = 'button:has-text("Commute")'

    # Actual category names used in your app
    CATEGORIES = [
        "Crime Safety",
        "Air & Water",
        "Disaster Risk",
        "Walkability",
        "Grocery Access",
        "Healthcare",
        "Freeway Access",
        "Schools",
    ]

    def __init__(self, page: Page) -> None:
        super().__init__(page)

    # ── Waits ───────────────────────────────────────────────────

    def wait_for_results(self, timeout: int = 50_000) -> "ResultsPage":
        """Wait until at least one score card is visible."""
        self.wait_for_selector('text="Livability Rating"', timeout=timeout)
        return self

    def wait_for_overall_score(self, timeout: int = 50_000) -> "ResultsPage":
        self.wait_for_selector(self.OVERALL_SCORE, timeout=timeout)
        return self

    # ── Score card helpers ──────────────────────────────────────

    def score_card_count(self) -> int:
        # Each card has an animated SVG gauge — count those
        return self.count('svg circle[stroke-dasharray]')

    def get_overall_score_text(self) -> str:
        # The number is inside the Overall Score container
        return self.page.locator('div[style*="font-size: 60px"]').first.inner_text()

    def assert_results_visible(self) -> "ResultsPage":
        return self.assert_visible(self.RESULTS_CONTAINER)

    def assert_score_cards_rendered(self, expected: int = 8) -> "ResultsPage":
        self.wait_for_results()
        actual = self.score_card_count()
        assert actual >= expected, \
            f"Expected at least {expected} score cards, found {actual}"
        return self

    def assert_overall_score_visible(self) -> "ResultsPage":
        return self.assert_visible(self.OVERALL_SCORE)

    def assert_address_shown(self, fragment: str) -> "ResultsPage":
        text = self.page.locator('div:has-text("📍")').first.inner_text()
        assert fragment.lower() in text.lower(), \
        f"Expected '{fragment}' in address display, got: '{text}'"
        return self

    # ── Investor mode ───────────────────────────────────────────

    def toggle_investor_mode(self) -> "ResultsPage":
        self.page.locator(self.INVESTOR_TOGGLE).first.click()
        self.page.wait_for_timeout(300)
        return self

    def assert_investor_panel_visible(self) -> "ResultsPage":
        return self.assert_visible(self.INVESTOR_PANEL)

    def assert_investor_panel_hidden(self) -> "ResultsPage":
        return self.assert_hidden(self.INVESTOR_PANEL)

    # ── Commute overlay ─────────────────────────────────────────

    def expand_commute(self) -> "ResultsPage":
        self.click(self.COMMUTE_EXPAND_BTN)
        return self

    def assert_commute_visible(self) -> "ResultsPage":
        return self.assert_visible(self.COMMUTE_SECTION)
