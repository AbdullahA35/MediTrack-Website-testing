"""Browser workflows for the category filter, stock modal, delete confirmation, and sell limit."""

import pytest

from tests.ui.pages import (
    AddMedicinePage,
    MedicineListPage,
    SalesPage,
    TransactionsPage,
)

DELETE_PROMPT = "Are you sure you want to delete this medicine?"


def _add(browser, app_server, name, batch, category):
    return AddMedicinePage(browser, app_server).open().add(
        name, batch, quantity=10, category=category
    )


# --- category filter -----------------------------------------------------------


@pytest.mark.ui
def test_category_filter_narrows_inventory_and_can_be_cleared(browser, logged_in, app_server):
    _add(browser, app_server, "Filter Syrup Med", "UI-CAT-SYR", "syrup")
    _add(browser, app_server, "Filter Cream Med", "UI-CAT-CRM", "cream")

    inventory = MedicineListPage(browser, app_server).open()
    assert set(inventory.row_names()) == {"Seed Medicine", "Filter Syrup Med", "Filter Cream Med"}
    assert {"", "tablet", "syrup", "cream"} <= set(inventory.category_options())

    inventory.filter_by_category("syrup")
    assert inventory.row_names() == ["Filter Syrup Med"]
    assert inventory.row_categories() == ["Syrup"]
    assert inventory.selected_category() == "syrup"
    assert inventory.has_clear_filters()

    inventory.filter_by_category("tablet")
    assert inventory.row_names() == ["Seed Medicine"]
    assert inventory.row_categories() == ["Tablet"]

    inventory.clear_filters()
    assert set(inventory.row_names()) == {"Seed Medicine", "Filter Syrup Med", "Filter Cream Med"}
    assert inventory.selected_category() == ""
    assert not inventory.has_clear_filters()


@pytest.mark.ui
def test_category_filter_with_no_matches_shows_empty_state(browser, logged_in, app_server):
    inventory = MedicineListPage(browser, app_server).open().filter_by_category("gel")
    assert inventory.empty_message() == "No medicines found."
    assert inventory.row_names() == []
    assert inventory.has_clear_filters()


@pytest.mark.ui
def test_category_filter_combines_with_name_search(browser, logged_in, app_server):
    _add(browser, app_server, "Combo Syrup Med", "UI-COMBO-1", "syrup")
    _add(browser, app_server, "Combo Cream Med", "UI-COMBO-2", "cream")

    inventory = MedicineListPage(browser, app_server).open().search("Combo")
    assert set(inventory.row_names()) == {"Combo Syrup Med", "Combo Cream Med"}

    inventory.filter_by_category("cream")
    assert inventory.row_names() == ["Combo Cream Med"]


# --- stock modal: stock in / stock out ----------------------------------------


@pytest.mark.ui
def test_stock_in_through_modal_updates_quantity_and_transactions(browser, logged_in, app_server):
    inventory = MedicineListPage(browser, app_server).open()
    assert inventory.quantity("Seed Medicine") == 25

    modal = inventory.open_stock_modal("Seed Medicine")
    inventory = modal.update_stock("add", 5, notes="UI restock")
    assert modal.last_alert_text == "Stock updated successfully!"
    assert inventory.quantity("Seed Medicine") == 30

    transactions = TransactionsPage(browser, app_server).open()
    assert transactions.is_loaded()
    assert transactions.has_transaction("Seed Medicine", transaction_type="Stock In", quantity=5)
    assert not transactions.has_transaction("Seed Medicine", transaction_type="Stock Out")
    assert any(entry["notes"] == "UI restock" for entry in transactions.entries())


@pytest.mark.ui
def test_stock_out_through_modal_updates_quantity_and_transactions(browser, logged_in, app_server):
    inventory = MedicineListPage(browser, app_server).open()
    assert inventory.quantity("Seed Medicine") == 25

    modal = inventory.open_stock_modal("Seed Medicine")
    inventory = modal.update_stock("sell", 4, notes="UI usage")
    assert modal.last_alert_text == "Stock updated successfully!"
    assert inventory.quantity("Seed Medicine") == 21

    transactions = TransactionsPage(browser, app_server).open()
    assert transactions.is_loaded()
    assert transactions.has_transaction("Seed Medicine", transaction_type="Stock Out", quantity=4)
    assert not transactions.has_transaction("Seed Medicine", transaction_type="Stock In")
    assert any(entry["notes"] == "UI usage" for entry in transactions.entries())


# --- delete confirmation -------------------------------------------------------


@pytest.mark.ui
def test_delete_confirmation_asks_first_and_cancel_keeps_the_medicine(browser, logged_in, app_server):
    inventory = MedicineListPage(browser, app_server).open()

    assert inventory.cancel_delete("Seed Medicine") == DELETE_PROMPT
    assert inventory.has_row("Seed Medicine")

    # A fresh load proves nothing was deleted server-side either.
    inventory = MedicineListPage(browser, app_server).open()
    assert inventory.has_row("Seed Medicine")
    assert inventory.quantity("Seed Medicine") == 25


@pytest.mark.ui
def test_delete_confirmation_accept_removes_the_medicine_permanently(browser, logged_in, app_server):
    inventory = MedicineListPage(browser, app_server).open()
    inventory.delete("Seed Medicine")
    assert "Medicine deleted successfully!" in inventory.flash_text()

    inventory = MedicineListPage(browser, app_server).open()
    assert not inventory.has_row("Seed Medicine")
    assert inventory.empty_message() == "No medicines found."


# --- sell form: client-side limit (negative cases) ----------------------------


@pytest.mark.ui
@pytest.mark.parametrize(
    ("quantity", "violation"),
    [(26, "rangeOverflow"), (0, "rangeUnderflow")],
    ids=["above-available-stock", "below-minimum"],
)
def test_sell_form_blocks_out_of_range_quantity_in_browser(
    browser, logged_in, app_server, quantity, violation
):
    sell_page = MedicineListPage(browser, app_server).open().sell("Seed Medicine")
    assert sell_page.quantity_limit() == 25

    result = sell_page.submit_blocked_by_browser(quantity, "Limit Customer")

    assert result[violation] is True
    assert result["valid"] is False
    assert result["message"]
    assert result["submitted"] is False  # no navigation, no server flash

    # Nothing was sold.
    assert MedicineListPage(browser, app_server).open().quantity("Seed Medicine") == 25
    assert SalesPage(browser, app_server).open().rows() == []
