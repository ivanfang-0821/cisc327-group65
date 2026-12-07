import random
import pytest
import os
pytest.importorskip("playwright")
from playwright.sync_api import Page, expect

BASE_URL = os.environ.get("E2E_BASE_URL", "http://127.0.0.1:5000")

def _unique_tag() -> str:
    return f"{random.randint(10000000, 99999999)}"


def test_renter_add_and_delete_success(page: Page) -> None:
    tag = _unique_tag()
    renter_name = f"Test Renter {tag}"
    renter_email = f"renter_{tag}@email.com"

    page.goto(f"{BASE_URL}/ui/renters")
    page.get_by_label("Name").fill(renter_name)
    page.get_by_label("Email").fill(renter_email)
    page.get_by_role("button", name = "Add Renter").click()

    renter_row = page.locator("tr").filter(has_text = renter_email)
    expect(renter_row).to_be_visible()

    renter_row.get_by_role("button", name = "Delete").click()
    expect(page.locator("tr").filter(has_text = renter_email)).to_have_count(0)


def test_equipment_zero_total_units_blocked(page: Page) -> None:
    tag = _unique_tag()
    eq_name = f"Zero Unit Saw {tag}"

    page.goto(f"{BASE_URL}/ui/equipment")
    page.get_by_label("Name").fill(eq_name)
    page.get_by_label("Category").fill("Tools")
    page.get_by_label("Total Units").fill("0")
    page.get_by_role("button", name = "Add Equipment").click()

    expect(page.locator("tr").filter(has_text = eq_name)).to_have_count(0)
