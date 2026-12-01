"""Unit tests for app.check_expired_medicines().

The function reads `current_user`, so each call runs inside a request context with
the test user logged in, but without going through HTTP.
"""
import pytest
from flask_login import login_user

from app import check_expired_medicines
from database import db
from models import ExpiredMedicine, User
from tests.helpers import days_from_today


@pytest.fixture
def run_check(app, user):
    def _run(as_user=None):
        with app.test_request_context():
            login_user(db.session.get(User, (as_user or user).id))
            check_expired_medicines()

    return _run


class TestCheckExpiredMedicines:
    def test_expired_medicine_with_stock_is_recorded(self, run_check, user, data):
        medicine_id = data.medicine(
            user.id, name="Old Syrup", batch_number="S-9", category="syrup",
            quantity=4, price=2.5, expiry_date=days_from_today(-5),
        )
        run_check()
        records = data.all(ExpiredMedicine, user_id=user.id)
        assert len(records) == 1
        record = records[0]
        assert record["medicine_id"] == medicine_id
        assert (record["name"], record["batch_number"], record["category"]) == ("Old Syrup", "S-9", "syrup")
        assert record["quantity"] == 4
        assert record["price"] == pytest.approx(2.5)
        assert record["expiry_date"] == days_from_today(-5)
        assert record["original_value"] == pytest.approx(10.0)

    def test_expired_yesterday_is_recorded(self, run_check, user, data):
        data.medicine(user.id, expiry_date=days_from_today(-1))
        run_check()
        assert data.count(ExpiredMedicine) == 1

    def test_expiring_today_is_not_yet_expired(self, run_check, user, data):
        data.medicine(user.id, expiry_date=days_from_today(0))
        run_check()
        assert data.count(ExpiredMedicine) == 0

    def test_future_expiry_is_not_recorded(self, run_check, user, data):
        data.medicine(user.id, expiry_date=days_from_today(1))
        run_check()
        assert data.count(ExpiredMedicine) == 0

    def test_expired_medicine_with_zero_quantity_is_ignored(self, run_check, user, data):
        data.medicine(user.id, quantity=0, expiry_date=days_from_today(-30))
        run_check()
        assert data.count(ExpiredMedicine) == 0

    def test_running_twice_does_not_create_duplicates(self, run_check, user, data):
        data.medicine(user.id, expiry_date=days_from_today(-3))
        run_check()
        run_check()
        assert data.count(ExpiredMedicine) == 1

    def test_other_users_medicines_are_not_touched(self, run_check, user, other_user, data):
        data.medicine(other_user.id, expiry_date=days_from_today(-3))
        run_check()
        assert data.count(ExpiredMedicine) == 0

    def test_only_expired_items_in_a_mixed_inventory_are_recorded(self, run_check, user, data):
        expired_id = data.medicine(user.id, name="Expired", expiry_date=days_from_today(-2))
        data.medicine(user.id, name="Fresh", expiry_date=days_from_today(60))
        data.medicine(user.id, name="Empty", quantity=0, expiry_date=days_from_today(-2))
        run_check()
        records = data.all(ExpiredMedicine)
        assert [r["medicine_id"] for r in records] == [expired_id]

    def test_no_medicines_is_a_no_op(self, run_check, data):
        run_check()
        assert data.count(ExpiredMedicine) == 0

    def test_original_value_handles_float_arithmetic(self, run_check, user, data):
        data.medicine(user.id, quantity=3, price=0.1, expiry_date=days_from_today(-1))
        run_check()
        assert data.all(ExpiredMedicine)[0]["original_value"] == pytest.approx(0.3)
