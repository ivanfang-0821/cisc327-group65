"""Assignment 4 end-to-end tests (Ivan Fang): rental checkout and return.

These tests drive the real web UI in Chromium through Playwright, so the
Flask app must already be running (locally with ``python run.py`` or in the
Docker container) before they start:

    pip install -r requirements-dev.txt
    python -m playwright install chromium
    python -m pytest tests/e2e -v --headed

Set E2E_BASE_URL to point them at a different host or port.

The app keeps its data in memory and never resets it while it runs, so each
test creates its own equipment and renters with unique names and reads their
IDs back from the tables instead of assuming any particular ID.
"""

import os
import uuid
from datetime import date, timedelta

import pytest

pytest.importorskip("playwright", reason="E2E tests need requirements-dev.txt")

from playwright.sync_api import Locator, Page, expect  # noqa: E402

BASE_URL = os.environ.get("E2E_BASE_URL", "http://127.0.0.1:5000").rstrip("/")
RENTAL_PERIOD_DAYS = 7  # the app's rental period (app/models/rental.py)

# Column positions (1-based, as in XPath) in the HTML tables.
EQUIPMENT_AVAILABLE_COL = 5
RENTAL_RENTER_COL = 3
RENTAL_DATE_COL = 4
RENTAL_DUE_COL = 5
RENTAL_RETURN_COL = 6


def unique(label: str) -> str:
    return f"{label} {uuid.uuid4().hex[:8]}"


def row_with_name(page: Page, name: str) -> Locator:
    """The table row whose Name column is exactly ``name``."""
    return page.locator(f"xpath=//tr[td[2][normalize-space()='{name}']]")


def add_equipment(page: Page, name: str, units: int) -> str:
    page.goto(f"{BASE_URL}/ui/equipment")
    page.get_by_label("Name").fill(name)
    page.get_by_label("Category").fill("E2E")
    page.get_by_label("Total Units").fill(str(units))
    page.get_by_role("button", name="Add Equipment").click()

    row = row_with_name(page, name)
    expect(row).to_have_count(1)
    return row.locator("td").first.inner_text().strip()


def add_renter(page: Page, name: str) -> str:
    page.goto(f"{BASE_URL}/ui/renters")
    page.get_by_label("Name").fill(name)
    page.get_by_label("Email").fill(f"{uuid.uuid4().hex[:8]}@example.com")
    page.get_by_role("button", name="Add Renter").click()

    row = row_with_name(page, name)
    expect(row).to_have_count(1)
    return row.locator("td").first.inner_text().strip()


def available_units(page: Page, equipment_id: str) -> Locator:
    """The Available cell of an equipment row, read from the Equipment page."""
    page.goto(f"{BASE_URL}/ui/equipment")
    return page.locator(
        f"xpath=//tr[td[1][normalize-space()='{equipment_id}']]"
        f"/td[{EQUIPMENT_AVAILABLE_COL}]"
    )


def check_out(page: Page, equipment_id: str, renter_id: str) -> None:
    page.goto(f"{BASE_URL}/ui/rentals")
    page.get_by_label("Equipment ID").fill(equipment_id)
    page.get_by_label("Renter ID").fill(renter_id)
    # The browser is already on /ui/rentals, so wait for the POST's
    # redirect to load before reading the table; otherwise a refused
    # checkout could be "checked" against the page from before the submit.
    with page.expect_navigation():
        page.get_by_role("button", name="Check Out").click()
    expect(page).to_have_url(f"{BASE_URL}/ui/rentals")


def rental_rows(page: Page, equipment_id: str) -> Locator:
    """Rows on the Rentals page for one equipment ID (exact match, so 1 != 11)."""
    return page.locator(f"xpath=//tr[td[2][normalize-space()='{equipment_id}']]")


def cell(row: Locator, column: int) -> Locator:
    return row.locator(f"xpath=td[{column}]")


def test_checkout_then_return_updates_availability(page: Page):
    """Success: checking an item out takes a unit; returning it gives it back."""
    equipment_id = add_equipment(page, unique("E2E Drill"), units=2)
    renter_id = add_renter(page, unique("E2E Renter"))
    expect(available_units(page, equipment_id)).to_have_text("2")

    check_out(page, equipment_id, renter_id)

    rows = rental_rows(page, equipment_id)
    expect(rows).to_have_count(1)
    rental = rows.first
    expect(cell(rental, RENTAL_RENTER_COL)).to_have_text(renter_id)
    expect(cell(rental, RENTAL_RETURN_COL)).to_have_text("-")
    expect(rental.get_by_role("button", name="Return")).to_be_visible()

    # Dates come from the server's clock (UTC in Docker), so compare them with
    # each other rather than with this machine's date.
    rental_date = date.fromisoformat(cell(rental, RENTAL_DATE_COL).inner_text().strip())
    due_date = rental_date + timedelta(days=RENTAL_PERIOD_DAYS)
    expect(cell(rental, RENTAL_DUE_COL)).to_have_text(due_date.isoformat())

    expect(available_units(page, equipment_id)).to_have_text("1")

    page.goto(f"{BASE_URL}/ui/rentals")
    rental = rental_rows(page, equipment_id).first
    rental.get_by_role("button", name="Return").click()

    rental = rental_rows(page, equipment_id).first
    expect(rental.get_by_role("button", name="Return")).to_have_count(0)
    return_cell = cell(rental, RENTAL_RETURN_COL)
    expect(return_cell).not_to_have_text("-")
    # Returned the same day, or the next one if the server's midnight passed
    # during the test.
    return_date = date.fromisoformat(return_cell.inner_text().strip())
    assert rental_date <= return_date <= rental_date + timedelta(days=1)

    expect(available_units(page, equipment_id)).to_have_text("2")


def test_second_checkout_refused_when_no_units_left(page: Page):
    """Boundary: a 1-unit item cannot be checked out again once its unit is out."""
    equipment_id = add_equipment(page, unique("E2E Kayak"), units=1)
    first_renter = add_renter(page, unique("E2E First"))
    second_renter = add_renter(page, unique("E2E Second"))

    check_out(page, equipment_id, first_renter)
    expect(rental_rows(page, equipment_id)).to_have_count(1)
    expect(available_units(page, equipment_id)).to_have_text("0")

    check_out(page, equipment_id, second_renter)

    rows = rental_rows(page, equipment_id)
    expect(rows).to_have_count(1)
    expect(cell(rows.first, RENTAL_RENTER_COL)).to_have_text(first_renter)
    expect(available_units(page, equipment_id)).to_have_text("0")
