"""Route tests for the dashboard, sales, transactions, expired-medicines pages and JSON API."""
from datetime import datetime, timedelta

import pytest

from models import ExpiredMedicine
from tests.helpers import days_from_today


def names(medicines):
    return sorted(medicine.name for medicine in medicines)


class TestDashboard:
    def test_empty_account_shows_zero_totals(self, auth, context_of):
        assert auth.get("/dashboard").status_code == 200
        context = context_of("dashboard.html")
        assert context["total_medicines"] == 0
        assert context["total_stock_value"] == 0
        assert context["today_sales"] == 0
        assert context["expired_stock_value"] == 0
        assert context["expiring_medicines"] == []
        assert context["low_stock_medicines"] == []

    def test_totals_count_only_the_current_users_stock(
        self, auth, data, user, other_user, context_of
    ):
        data.medicine(user.id, quantity=10, price=2.0)
        data.medicine(user.id, quantity=5, price=3.0)
        data.medicine(other_user.id, quantity=100, price=100.0)
        auth.get("/dashboard")
        context = context_of("dashboard.html")
        assert context["total_medicines"] == 2
        assert context["total_stock_value"] == pytest.approx(35.0)

    @pytest.mark.parametrize(
        "quantity, threshold, listed",
        [
            pytest.param(11, 10, False, id="above-threshold"),
            pytest.param(10, 10, True, id="at-threshold"),
            pytest.param(0, 10, True, id="out-of-stock"),
        ],
    )
    def test_low_stock_boundary(self, auth, data, user, context_of, quantity, threshold, listed):
        data.medicine(user.id, name="Watched", quantity=quantity, low_stock_alert=threshold)
        auth.get("/dashboard")
        assert ("Watched" in names(context_of("dashboard.html")["low_stock_medicines"])) is listed

    @pytest.mark.parametrize(
        "days, listed",
        [
            pytest.param(0, True, id="expires-today"),
            pytest.param(30, True, id="exactly-30-days"),
            pytest.param(31, False, id="31-days"),
            pytest.param(-1, False, id="already-expired"),
        ],
    )
    def test_expiring_soon_window(self, auth, data, user, context_of, days, listed):
        data.medicine(user.id, name="Dated", expiry_date=days_from_today(days))
        auth.get("/dashboard")
        assert ("Dated" in names(context_of("dashboard.html")["expiring_medicines"])) is listed

    def test_visiting_dashboard_records_expired_stock(
        self, auth, data, user, context_of
    ):
        data.medicine(user.id, quantity=4, price=2.5, expiry_date=days_from_today(-3))
        auth.get("/dashboard")
        context = context_of("dashboard.html")
        assert context["expired_medicines"] == 1
        assert context["expired_stock_value"] == pytest.approx(10.0)
        assert data.count(ExpiredMedicine, user_id=user.id) == 1


class TestSalesPage:
    def test_empty_page(self, auth, context_of):
        assert auth.get("/sales").status_code == 200
        context = context_of("sales.html")
        assert context["sales"] == []
        assert context["total_sales"] == 0

    def test_lists_own_sales_and_totals_them(self, auth, data, user, other_user, context_of):
        mine = data.medicine(user.id)
        theirs = data.medicine(other_user.id)
        data.sale(mine, user.id, quantity=2, sale_price=5.0)
        data.sale(mine, user.id, quantity=1, sale_price=3.0)
        data.sale(theirs, other_user.id, quantity=9, sale_price=9.0)
        auth.get("/sales")
        context = context_of("sales.html")
        assert len(context["sales"]) == 2
        assert context["total_sales"] == pytest.approx(13.0)

    def test_newest_sale_is_listed_first(self, auth, data, user, context_of):
        medicine_id = data.medicine(user.id)
        now = datetime.utcnow()
        old = data.sale(medicine_id, user.id, sale_date=now - timedelta(days=2))
        new = data.sale(medicine_id, user.id, sale_date=now)
        auth.get("/sales")
        assert [sale.id for sale in context_of("sales.html")["sales"]] == [new, old]


class TestTransactionsPage:
    def test_empty_page(self, auth, context_of):
        assert auth.get("/transactions").status_code == 200
        assert context_of("transactions.html")["transactions"] == []

    def test_lists_only_own_transactions_newest_first(
        self, auth, data, user, other_user, context_of
    ):
        mine = data.medicine(user.id)
        theirs = data.medicine(other_user.id)
        now = datetime.utcnow()
        old = data.transaction(mine, user.id, transaction_date=now - timedelta(hours=5))
        new = data.transaction(mine, user.id, transaction_date=now)
        data.transaction(theirs, other_user.id)
        auth.get("/transactions")
        assert [t.id for t in context_of("transactions.html")["transactions"]] == [new, old]


class TestExpiredMedicinesPage:
    def test_empty_page(self, auth, context_of):
        assert auth.get("/expired_medicines").status_code == 200
        context = context_of("expired_medicines.html")
        assert context["total_expired_items"] == 0
        assert context["total_expired_value"] == 0

    def test_totals_cover_only_the_current_users_records(
        self, auth, data, user, other_user, context_of
    ):
        first = data.medicine(user.id)
        second = data.medicine(user.id)
        foreign = data.medicine(other_user.id)
        data.expired(first, user.id, quantity=4, price=2.5)
        data.expired(second, user.id, quantity=2, price=10.0)
        data.expired(foreign, other_user.id, quantity=50, price=50.0)
        auth.get("/expired_medicines")
        context = context_of("expired_medicines.html")
        assert len(context["expired_medicines"]) == 2
        assert context["total_expired_items"] == 6
        assert context["total_expired_value"] == pytest.approx(30.0)


class TestMedicinesApi:
    def test_empty_inventory_returns_empty_list(self, auth):
        response = auth.get("/api/medicines")
        assert response.status_code == 200
        assert response.get_json() == []

    def test_returns_only_own_medicines_with_expected_fields(
        self, auth, data, user, other_user
    ):
        data.medicine(user.id, name="Mine", batch_number="M-1", category="gel",
                      quantity=7, price=1.25, low_stock_alert=3,
                      expiry_date=days_from_today(100))
        data.medicine(other_user.id, name="Theirs")
        [item] = auth.get("/api/medicines").get_json()
        assert item["name"] == "Mine"
        assert item["batch_number"] == "M-1"
        assert item["category"] == "gel"
        assert item["quantity"] == 7
        assert item["price"] == pytest.approx(1.25)
        assert item["low_stock_alert"] == 3
        assert item["expiry_date"] == days_from_today(100).isoformat()
        assert set(item) >= {"id", "is_expired", "is_low_stock", "is_expiring_soon"}

    @pytest.mark.parametrize(
        "quantity, days, expired, low, soon",
        [
            pytest.param(50, 365, False, False, False, id="healthy"),
            pytest.param(50, 10, False, False, True, id="expiring-soon"),
            pytest.param(50, 30, False, False, True, id="exactly-30-days"),
            pytest.param(50, 31, False, False, False, id="31-days"),
            pytest.param(10, 365, False, True, False, id="low-stock-at-threshold"),
            pytest.param(50, -1, True, False, True, id="expired-yesterday"),
            pytest.param(50, 0, False, False, True, id="expires-today"),
        ],
    )
    def test_status_flags(self, auth, data, user, quantity, days, expired, low, soon):
        data.medicine(user.id, quantity=quantity, low_stock_alert=10,
                      expiry_date=days_from_today(days))
        [item] = auth.get("/api/medicines").get_json()
        assert (item["is_expired"], item["is_low_stock"], item["is_expiring_soon"]) == (
            expired, low, soon,
        )
