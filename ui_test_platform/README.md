# UI Playwright Test Platform

Production-grade Python/Playwright test framework with Page Object Model, parallel execution, tracing, and HTML reports.

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt
playwright install chromium      # or: playwright install (all browsers)

# 2. Configure environment
cp .env.example .env
# Edit .env with your BASE_URL, credentials, etc.

# 3. Run tests
pytest                                  # All tests (headless, Chromium)
pytest -m smoke                         # Smoke suite only
pytest --headed                         # Watch the browser
pytest --browser-type=firefox           # Firefox
pytest -n 4                             # Parallel (4 workers)
pytest --env=prod                       # Target production
pytest tests/test_login.py -k "valid"   # Single test by keyword
```

## Project Structure

```
ui_test_platform/
├── conftest.py               # Session/function fixtures (browser, page, auth)
├── pytest.ini                # pytest + Playwright config
├── requirements.txt
├── .env.example              → copy to .env
│
├── pages/                    # Page Object Model
│   ├── base_page.py          # Root POM — all helpers live here
│   └── login_page.py         # One file per page/feature area
│
├── tests/
│   ├── test_login.py         # Login flow tests (smoke + regression)
│   └── test_navigation.py    # Routing, a11y, perf, responsive
│
├── utils/
│   └── helpers.py            # Data generators, Timer, network helpers
│
└── reports/                  # Auto-created at runtime
    ├── report.html
    ├── screenshots/
    ├── videos/
    └── traces/
```

## Adding a New Page

```python
# pages/checkout_page.py
from pages.base_page import BasePage

class CheckoutPage(BasePage):
    PATH = "/checkout"

    PROCEED_BTN = '[data-testid="proceed-to-payment"]'
    ORDER_TOTAL  = '.order-total-amount'

    def proceed_to_payment(self) -> "CheckoutPage":
        return self.click(self.PROCEED_BTN)

    def assert_total(self, amount: str) -> "CheckoutPage":
        return self.assert_contains_text(self.ORDER_TOTAL, amount)
```

## Adding a New Test

```python
# tests/test_checkout.py
import pytest
from pages.checkout_page import CheckoutPage

@pytest.mark.smoke
def test_checkout_loads(page):
    CheckoutPage(page).navigate().assert_visible(CheckoutPage.PROCEED_BTN)
```

## Test Markers

| Marker       | Usage                            |
|--------------|----------------------------------|
| `smoke`      | `-m smoke` — fast sanity checks  |
| `regression` | `-m regression` — full suite     |
| `visual`     | `-m visual` — screenshot tests   |
| `slow`       | `-m "not slow"` — skip slow ones |

## Viewing Reports

After a run, open `reports/report.html` in your browser.

For traces (on failure): `playwright show-trace reports/traces/<test_name>.zip`

## Parallel Execution

```bash
pip install pytest-xdist
pytest -n auto   # auto-detect CPU count
pytest -n 4      # fixed 4 workers
```
