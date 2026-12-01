"""Page Object Model package for MediTrack Selenium UI tests."""

from tests.ui.pages.auth import LoginPage, LoginPageAssets, SignupPage
from tests.ui.pages.base import BasePage
from tests.ui.pages.dashboard import DashboardAlertsPage, DashboardPage
from tests.ui.pages.expired_medicines import ExpiredMedicinesPage
from tests.ui.pages.medicines import (
    AddMedicinePage,
    EditMedicinePage,
    MedicineListPage,
    SellMedicinePage,
    StockModalPage,
)
from tests.ui.pages.sales import SalesPage
from tests.ui.pages.transactions import TransactionsPage

__all__ = [
    "AddMedicinePage",
    "BasePage",
    "DashboardAlertsPage",
    "DashboardPage",
    "EditMedicinePage",
    "ExpiredMedicinesPage",
    "LoginPage",
    "LoginPageAssets",
    "MedicineListPage",
    "SalesPage",
    "SellMedicinePage",
    "SignupPage",
    "StockModalPage",
    "TransactionsPage",
]
