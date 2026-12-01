"""End-to-end workflows exercised through a real Chrome browser."""

from datetime import date, timedelta

import pytest

from tests.ui.pages import (
    AddMedicinePage,
    LoginPage,
    LoginPageAssets,
    MedicineListPage,
    SalesPage,
    SellMedicinePage,
    SignupPage,
)


@pytest.mark.ui
def test_signup_login_and_logout_work_in_browser(browser, app_server):
    signup = SignupPage(browser, app_server).open().register(
        "new_ui_user", "new-ui@example.invalid", "NewUserPass123"
    )
    assert "Registration successful" in signup.flash_text()

    dashboard = LoginPage(browser, app_server).open().login("new_ui_user", "NewUserPass123")
    assert dashboard.is_loaded()

    login_page = dashboard.logout()
    assert login_page.is_loaded()


@pytest.mark.ui
def test_dashboard_requires_authentication(browser, app_server):
    login_page = LoginPage(browser, app_server).request_protected_dashboard()
    assert login_page.is_loaded()


@pytest.mark.ui
def test_invalid_login_shows_visible_error(browser, app_server):
    login_page = LoginPage(browser, app_server).open().submit_credentials(
        "ui_test_user", "incorrect-password"
    )
    assert "Invalid username or password" in login_page.flash_text()


@pytest.mark.ui
def test_signup_rejects_weak_password_in_browser(browser, app_server):
    signup = SignupPage(browser, app_server).open().register(
        "weak_ui_user", "weak-ui@example.invalid", "short"
    )
    assert "at least 8 characters" in signup.password_error_text()


@pytest.mark.ui
def test_signup_rejects_duplicate_username(browser, app_server):
    signup = SignupPage(browser, app_server).open().register(
        "ui_test_user", "another-ui@example.invalid", "ValidPass123"
    )
    assert "Username already exists" in signup.flash_text()


@pytest.mark.ui
def test_add_medicine_rejects_past_expiry_on_server(browser, app_server, logged_in):
    expired = (date.today() - timedelta(days=1)).isoformat()
    page = AddMedicinePage(browser, app_server).open().submit_expired_date(
        "Past Expiry UI Medicine", "UI-PAST-001", expired
    )
    assert "Expiry date must be greater than current date" in page.flash_text()


@pytest.mark.ui
def test_user_can_add_medicine_and_filter_inventory(browser, logged_in, app_server):
    inventory = AddMedicinePage(browser, app_server).open().add(
        "UI Created Medicine", "UI-NEW-001", quantity=14
    )
    assert inventory.has_row("UI Created Medicine")

    inventory.search("UI Created Medicine")
    assert inventory.row_names() == ["UI Created Medicine"]


@pytest.mark.ui
def test_inventory_search_shows_empty_state(browser, logged_in, app_server):
    inventory = MedicineListPage(browser, app_server).open().search(
        "No such medicine exists"
    )
    assert inventory.empty_message() == "No medicines found."
    assert inventory.row_names() == []


@pytest.mark.ui
def test_user_can_edit_and_delete_inventory_item(browser, logged_in, app_server):
    inventory = MedicineListPage(browser, app_server).open()
    inventory = inventory.edit("Seed Medicine").update_name("Edited Seed Medicine")
    assert inventory.has_row("Edited Seed Medicine")

    inventory.delete("Edited Seed Medicine")
    assert not inventory.has_row("Edited Seed Medicine")


@pytest.mark.ui
def test_sale_reduces_stock_and_appears_in_sales_history(browser, logged_in, app_server):
    inventory = MedicineListPage(browser, app_server).open()
    assert inventory.quantity("Seed Medicine") == 25
    inventory.sell("Seed Medicine").submit_sale(3, "UI Customer")

    inventory = MedicineListPage(browser, app_server).open()
    assert inventory.quantity("Seed Medicine") == 22
    sales = SalesPage(browser, app_server).open()
    assert sales.contains_text("Seed Medicine")
    assert sales.contains_text("UI Customer")


@pytest.mark.ui
def test_insufficient_stock_shows_visible_error(browser, logged_in, app_server):
    sell_page = MedicineListPage(browser, app_server).open().sell("Seed Medicine")
    result = sell_page.submit_sale(99, "UI Customer", bypass_client_limit=True)
    assert isinstance(result, SellMedicinePage)
    assert "Insufficient stock. Available: 25" in result.flash_text()


@pytest.mark.ui
def test_stock_update_modal_opens_for_selected_medicine(browser, logged_in, app_server):
    modal = MedicineListPage(browser, app_server).open().open_stock_modal("Seed Medicine")
    assert modal.heading() == "Update Stock - Seed Medicine"
    assert modal.current_quantity() == 25


@pytest.mark.ui
def test_local_static_assets_are_applied_in_the_browser(browser, app_server):
    assets_page = LoginPageAssets(browser, app_server).open()
    assert assets_page.local_assets_are_applied()
