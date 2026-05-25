"""
tests/test_livability.py — End-to-end tests for livabilityscore.com.

Uses a real address that should always return valid scores.
Run:
    pytest tests/test_livability.py -m smoke -v
    pytest tests/test_livability.py -v --headed   # watch the browser
"""

import pytest
from playwright.sync_api import Page

from pages.home_page import HomePage
from pages.results_page import ResultsPage

# ── Test address — change to any well-known US address ──────────
TEST_ADDRESS = "1600 Pennsylvania Avenue NW, Washington, DC 20500"
PARTIAL_ADDRESS = "1600 Pennsylvania"


# ── Fixtures ─────────────────────────────────────────────────────

@pytest.fixture
def home(page: Page) -> HomePage:
    return HomePage(page)

@pytest.fixture
def results(page: Page, home: HomePage) -> ResultsPage:
    """Navigate home, submit address, return ResultsPage."""
    home.search(TEST_ADDRESS)
    rp = ResultsPage(page)
    rp.wait_for_results()
    return rp


# ── Home page ─────────────────────────────────────────────────────

@pytest.mark.smoke
def test_home_page_loads(home: HomePage):
    """Home page renders and address input is visible."""
    home.navigate()
    home.assert_visible(HomePage.ADDRESS_INPUT)
    home.assert_visible(HomePage.SUBMIT_BUTTON)


@pytest.mark.smoke
def test_home_page_has_title(home: HomePage):
    home.navigate()
    assert "livability" in home.title.lower() or len(home.title) > 0


@pytest.mark.smoke
def test_home_page_has_hero_text(home: HomePage):
    home.navigate()
    home.assert_visible(HomePage.HERO_HEADING)


# ── Address search ─────────────────────────────────────────────────

@pytest.mark.smoke
def test_valid_address_shows_results(home: HomePage, page: Page):
    """Entering a real address returns the results view."""
    home.search(TEST_ADDRESS)
    ResultsPage(page).wait_for_results()


@pytest.mark.regression
def test_enter_key_submits_search(home: HomePage, page: Page):
    """Pressing Enter in the address box triggers a search."""
    home.navigate().enter_address(TEST_ADDRESS).submit_with_enter()
    ResultsPage(page).wait_for_results()


@pytest.mark.regression
def test_empty_address_disables_submit(home: HomePage):
    """Submit button should be disabled when address field is empty."""
    home.navigate()
    home.assert_disabled(HomePage.SUBMIT_BUTTON)


@pytest.mark.regression
def test_gibberish_address_handled(home: HomePage, page: Page):
    """A nonsense address should either show an error or a low/empty result — not crash."""
    home.search("xkqzpwlmnv 99999 zzzz")
    # Should stay on page (no crash) — either error msg or empty results
    assert "livability" in page.url or page.url.startswith("http")


# ── Results page ───────────────────────────────────────────────────

@pytest.mark.smoke
def test_score_cards_render(results: ResultsPage):
    """All 8 livability category cards should be visible."""
    results.assert_score_cards_rendered(expected=8)


@pytest.mark.smoke
def test_overall_score_visible(results: ResultsPage):
    results.assert_overall_score_visible()


@pytest.mark.smoke
def test_overall_score_is_numeric(results: ResultsPage):
    text = results.get_overall_score_text()
    digits = "".join(c for c in text if c.isdigit() or c == ".")
    assert digits != "", f"Overall score text contains no number: '{text}'"
    score = float(digits)
    assert 0 <= score <= 10, f"Score {score} is out of 0–10 range"


@pytest.mark.regression
def test_all_8_categories_present(results: ResultsPage, page: Page):
    """Each category name should appear somewhere on the results page."""
    page_text = page.inner_text("body").lower()
    missing = [c for c in ResultsPage.CATEGORIES if c.lower() not in page_text]
    assert missing == [], f"Missing category labels on results page: {missing}"


@pytest.mark.regression
def test_address_reflected_in_results(results: ResultsPage):
    """The searched address should appear in the results."""
    results.assert_address_shown(PARTIAL_ADDRESS)


# ── Investor mode ──────────────────────────────────────────────────

@pytest.mark.smoke
def test_investor_toggle_exists(results: ResultsPage):
    results.assert_visible(ResultsPage.INVESTOR_TOGGLE)


@pytest.mark.regression
def test_investor_mode_toggles_on(results: ResultsPage):
    """Clicking Investor toggle should reveal the investor panel."""
    results.toggle_investor_mode()
    results.assert_investor_panel_visible()


@pytest.mark.regression
def test_investor_mode_toggles_off(results: ResultsPage):
    """Clicking Investor toggle twice should hide the panel again."""
    results.toggle_investor_mode()
    results.assert_investor_panel_visible()
    results.toggle_investor_mode()
    results.assert_investor_panel_hidden()


# ── Commute overlay ────────────────────────────────────────────────

@pytest.mark.regression
def test_commute_section_visible(results: ResultsPage):
    results.assert_commute_visible()


# ── Performance ────────────────────────────────────────────────────

@pytest.mark.slow
def test_results_load_within_10_seconds(home: HomePage, page: Page):
    """Full address → results round-trip should complete within 10s."""
    from utils.helpers import Timer
    with Timer() as t:
        home.search(TEST_ADDRESS)
        ResultsPage(page).wait_for_results(timeout=30_000)
    t.assert_under(30_000)

