import random
import re
import pytest
pytest.importorskip("playwright")
from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:5000"


def _add_equipment_and_get_id(page: Page, name: str, category: str, total_units: int) -> str:
    page.goto(f"{BASE_URL}/ui/equipment", wait_until="domcontentloaded")
    page.get_by_label("Name").fill(name)
    page.get_by_label("Category").fill(category)
    page.get_by_label("Total Units").fill(str(total_units))
    page.get_by_role("button", name="Add Equipment").click()

    row = page.locator("tr").filter(has_text=name).first
    expect(row).to_be_visible()
    eq_id = row.locator("td").first.inner_text().strip()

    assert eq_id.isdigit(), f"Expected numeric equipment ID, got: {eq_id!r}"
    return eq_id


def _check_out_equipment(page: Page, eq_id: str, renter_id: str) -> None:
    page.goto(f"{BASE_URL}/ui/rentals", wait_until="domcontentloaded")
    page.get_by_label("Equipment ID").fill(eq_id)
    page.get_by_label("Renter ID").fill(renter_id)
    page.get_by_role("button", name="Check Out").click()


def test_equipment_rental_and_return_success(page: Page) -> None:
    """Workflow 1 (Success): add equipment, check out a rental, and return it via the UI."""
    tag = random.randint(10000000, 99999999)
    eq_name = f"E2E Kayak {tag}"
    renter_id = "1"

    eq_id = _add_equipment_and_get_id(page, eq_name, category = "Vehicule", total_units = 2)
    _check_out_equipment(page, eq_id = eq_id, renter_id = renter_id)

    rental_row = page.locator("tr").filter(has_text = eq_id).filter(has_text = renter_id).first
    expect(rental_row).to_be_visible()
    rental_row.get_by_role("button", name = "Return").click()
    expect(rental_row.get_by_role("button", name="Return")).to_have_count(0)

    page.goto(f"{BASE_URL}/ui/equipment", wait_until = "domcontentloaded")
    eq_row = page.locator("tr").filter(has_text = eq_name).first
    expect(eq_row).to_be_visible()
    cells = eq_row.locator("td")
    expect(cells.nth(3)).to_have_text("2")
    expect(cells.nth(4)).to_have_text("2")


def test_equipment_zero_available_units_boundary(page: Page) -> None:
    """Workflow 2 (Boundary): renting 1-unit equipment twice does not create a second rental."""
    tag = random.randint(10000000, 99999999)
    eq_name = f"E2E Portable Stove {tag}"

    eq_id = _add_equipment_and_get_id(page, eq_name, category = "Cooking", total_units = 1)

    _check_out_equipment(page, eq_id = eq_id, renter_id = "1")
    rental_rows = page.locator("tr").filter(
    has = page.locator("td:nth-child(2)", 
    has_text = re.compile(rf"^{re.escape(eq_id)}$"))
    )
    expect(rental_rows).to_have_count(1)

    _check_out_equipment(page, eq_id = eq_id, renter_id = "2")
    expect(rental_rows).to_have_count(1)

    page.goto(f"{BASE_URL}/ui/equipment", wait_until = "domcontentloaded")
    eq_row = page.locator("tr").filter(has_text = eq_name).first
    expect(eq_row).to_be_visible()
    cells = eq_row.locator("td")
    expect(cells.nth(3)).to_have_text("1")
    expect(cells.nth(4)).to_have_text("0")
