"""Tests that replace collaborators (monkeypatch / unittest.mock) to isolate one behaviour.

* A frozen `date.today()` makes the date-boundary tests independent of the real clock.
* Mocks verify that routes delegate to helper functions without running them.
"""
from datetime import date, datetime
from unittest import mock

import pytest

import app as app_module
from models import ExpiredMedicine, Medicine, User

FROZEN_TODAY = date(2030, 6, 15)


class FrozenDate(date):
    """`date` whose `today()` always returns FROZEN_TODAY."""

    @classmethod
    def today(cls):
        return FROZEN_TODAY


@pytest.fixture
def frozen_today(monkeypatch):
    """Freeze the `date` used inside app.py (dashboard, API, expiry check, add form)."""
    monkeypatch.setattr(app_module, "date", FrozenDate)
    return FROZEN_TODAY


def on(offset_days):
    return date.fromordinal(FROZEN_TODAY.toordinal() + offset_days)


class TestFrozenClockDashboard:
    def test_expiring_window_is_exactly_today_to_thirty_days(
        self, frozen_today, auth, data, user, context_of
    ):
        data.medicine(user.id, name="Today", expiry_date=on(0))
        data.medicine(user.id, name="Day30", expiry_date=on(30))
        data.medicine(user.id, name="Day31", expiry_date=on(31))
        data.medicine(user.id, name="Yesterday", expiry_date=on(-1))
        auth.get("/dashboard")
        listed = sorted(m.name for m in context_of("dashboard.html")["expiring_medicines"])
        assert listed == ["Day30", "Today"]

    def test_stock_expiring_yesterday_is_moved_to_expired_records(
        self, frozen_today, auth, data, user
    ):
        data.medicine(user.id, name="Yesterday", quantity=3, expiry_date=on(-1))
        data.medicine(user.id, name="Today", quantity=3, expiry_date=on(0))
        auth.get("/dashboard")
        [record] = data.all(ExpiredMedicine, user_id=user.id)
        assert record["name"] == "Yesterday"

    def test_todays_sales_total_ignores_other_days(
        self, frozen_today, auth, data, user, context_of
    ):
        medicine_id = data.medicine(user.id)
        data.sale(medicine_id, user.id, quantity=2, sale_price=5.0,
                  sale_date=datetime(2030, 6, 15, 9, 30))
        data.sale(medicine_id, user.id, quantity=1, sale_price=4.0,
                  sale_date=datetime(2030, 6, 15, 23, 59))
        data.sale(medicine_id, user.id, quantity=9, sale_price=9.0,
                  sale_date=datetime(2030, 6, 14, 12, 0))
        auth.get("/dashboard")
        assert context_of("dashboard.html")["today_sales"] == pytest.approx(14.0)


class TestFrozenClockAddMedicine:
    def test_the_frozen_day_itself_is_rejected(
        self, frozen_today, auth, data, medicine_form, flashed
    ):
        auth.post("/add_medicine", data=medicine_form(expiry_date="2030-06-15"))
        assert "Expiry date must be greater than current date" in flashed(auth)
        assert data.count(Medicine) == 0

    def test_the_next_day_is_accepted(self, frozen_today, auth, data, medicine_form):
        auth.post("/add_medicine", data=medicine_form(expiry_date="2030-06-16"))
        assert data.count(Medicine) == 1


class TestFrozenClockApiFlags:
    @pytest.mark.parametrize(
        "offset, expired, soon",
        [(-1, True, True), (0, False, True), (30, False, True), (31, False, False)],
    )
    def test_flags_at_the_boundaries(self, frozen_today, auth, data, user, offset, expired, soon):
        data.medicine(user.id, expiry_date=on(offset))
        [item] = auth.get("/api/medicines").get_json()
        assert item["is_expired"] is expired
        assert item["is_expiring_soon"] is soon


class TestCollaboratorsAreMocked:
    def test_dashboard_runs_the_expiry_check_once(self, auth):
        with mock.patch.object(app_module, "check_expired_medicines") as check:
            assert auth.get("/dashboard").status_code == 200
        check.assert_called_once_with()

    def test_other_pages_do_not_run_the_expiry_check(self, auth):
        with mock.patch.object(app_module, "check_expired_medicines") as check:
            for path in ("/medicines", "/sales", "/transactions", "/api/medicines"):
                auth.get(path)
        check.assert_not_called()

    def test_signup_uses_the_password_validator_verdict(self, client, data, flashed, monkeypatch):
        validator = mock.Mock(return_value=(False, "Rejected by policy"))
        monkeypatch.setattr(app_module, "validate_password", validator)
        client.post(
            "/signup",
            data={"username": "frank", "email": "frank@example.com", "password": "Whatever123"},
        )
        validator.assert_called_once_with("Whatever123")
        assert "Rejected by policy" in flashed(client)
        assert data.count(User) == 0

    def test_signup_accepts_when_validator_approves_a_weak_password(
        self, client, data, monkeypatch
    ):
        monkeypatch.setattr(app_module, "validate_password", lambda password: (True, "ok"))
        client.post(
            "/signup",
            data={"username": "gina", "email": "gina@example.com", "password": "x"},
        )
        assert data.count(User, username="gina") == 1

    def test_password_hash_function_is_called_when_registering(self, client, monkeypatch):
        fake_hash = mock.Mock(return_value="hashed-by-mock")
        monkeypatch.setattr("models.generate_password_hash", fake_hash)
        client.post(
            "/signup",
            data={"username": "hank", "email": "hank@example.com", "password": "Secret123"},
        )
        fake_hash.assert_called_once_with("Secret123")
