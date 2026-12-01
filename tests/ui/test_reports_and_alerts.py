"""Browser workflows covering dashboard alerts, transactions, and expired medicines."""

from datetime import date, timedelta

import pytest

from tests.ui.pages import (
    AddMedicinePage,
    DashboardAlertsPage,
    ExpiredMedicinesPage,
    LoginPage,
    MedicineListPage,
    TransactionsPage,
)


@pytest.mark.ui
def test_dashboard_alerts_display_empty_then_expiring_and_low_stock(browser, app_server, logged_in):
    alerts = DashboardAlertsPage(browser, app_server)
    assert alerts.expiring_soon_empty_message() == "No medicines expiring soon."
    assert alerts.low_stock_empty_message() == "No low stock alerts."

    soon_expiry = (date.today() + timedelta(days=10)).isoformat()
    AddMedicinePage(browser, app_server).open().add(
        "Expiring Low Stock Med",
        "UI-EXP-SOON",
        quantity=3,
        expiry=soon_expiry,
        low_stock_alert=5,
    )

    alerts = DashboardAlertsPage(browser, app_server).open()
    assert alerts.has_expiring_soon("Expiring Low Stock Med")
    assert alerts.has_low_stock("Expiring Low Stock Med")
    assert alerts.summary_card_value("Expiring Soon") == "1"
    assert alerts.summary_card_value("Low Stock") == "1"


@pytest.mark.ui
def test_transactions_page_shows_empty_then_stock_movements(browser, app_server, logged_in):
    transactions = TransactionsPage(browser, app_server).open()
    assert transactions.is_loaded()
    assert transactions.empty_message() == "No transactions found."

    AddMedicinePage(browser, app_server).open().add(
        "Tracked Stock Med", "UI-TXN-001", quantity=10
    )
    MedicineListPage(browser, app_server).open().sell("Seed Medicine").submit_sale(
        2, "Transaction Customer"
    )

    transactions = TransactionsPage(browser, app_server).open()
    assert transactions.has_transaction("Tracked Stock Med", transaction_type="Stock In", quantity=10)
    assert transactions.has_transaction("Seed Medicine", transaction_type="Stock Out", quantity=2)


@pytest.mark.ui
def test_expired_medicines_page_shows_empty_and_expired_items(browser, app_server, logged_in):
    expired_page = ExpiredMedicinesPage(browser, app_server).open()
    assert expired_page.is_loaded()
    assert expired_page.empty_message() == "No expired medicines found. Great job!"
    assert expired_page.total_expired_items() == 0

    logged_in.logout()
    LoginPage(browser, app_server).open().login("ui_expired_user", "UiExpiredPass123")

    expired_page = ExpiredMedicinesPage(browser, app_server).open()
    assert expired_page.has_medicine("Expired Seed Medicine")
    assert expired_page.total_expired_items() == 4
    assert expired_page.total_expired_value() == "₹20.00"
