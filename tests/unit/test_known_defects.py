"""Documented application defects (docs/KNOWN_ISSUES.md) expressed as expected failures.

Each test states the CORRECT behaviour. It currently fails, so it is marked `xfail`
with `strict=True`: the suite stays green today, and the moment a defect is fixed the
test XPASSes and pytest reports it as a failure until the marker is removed.
Run `pytest -m unit -rx` to list the defects.
"""
import pytest

from models import Medicine, Sale, Transaction, User
from tests.helpers import days_from_today

defect = pytest.mark.xfail(strict=True)


class TestStockUpdateDefects:
    @pytest.fixture
    def medicine_id(self, data, user):
        return data.medicine(user.id, quantity=10)

    @defect
    def test_zero_quantity_update_should_be_rejected(self, auth, data, medicine_id):
        response = auth.post(
            f"/update_stock/{medicine_id}", data={"action": "add", "quantity": "0"}
        )
        assert response.status_code == 400
        assert data.count(Transaction) == 0

    @defect
    def test_negative_quantity_should_not_reduce_stock_when_adding(
        self, auth, data, medicine_id
    ):
        auth.post(f"/update_stock/{medicine_id}", data={"action": "add", "quantity": "-4"})
        assert data.get(Medicine, medicine_id)["quantity"] >= 10

    @defect
    def test_negative_sell_quantity_should_not_increase_stock(self, auth, data, medicine_id):
        auth.post(f"/update_stock/{medicine_id}", data={"action": "sell", "quantity": "-4"})
        assert data.get(Medicine, medicine_id)["quantity"] <= 10


class TestAddMedicineDefects:
    @defect
    def test_negative_quantity_should_be_rejected(self, auth, data, medicine_form):
        auth.post("/add_medicine", data=medicine_form(quantity="-5"))
        assert data.count(Medicine) == 0

    @defect
    def test_negative_price_should_be_rejected(self, auth, data, medicine_form):
        auth.post("/add_medicine", data=medicine_form(price="-1.5"))
        assert data.count(Medicine) == 0

    @pytest.mark.xfail(raises=ValueError, strict=True,
                       reason="int() on non-numeric input is unhandled")
    def test_non_numeric_quantity_should_not_crash(self, auth, medicine_form):
        assert auth.post("/add_medicine", data=medicine_form(quantity="many")).status_code < 500

    @pytest.mark.xfail(raises=ValueError, strict=True,
                       reason="strptime() on a malformed date is unhandled")
    def test_malformed_expiry_date_should_not_crash(self, auth, medicine_form):
        assert auth.post(
            "/add_medicine", data=medicine_form(expiry_date="31/12/2030")
        ).status_code < 500


class TestSellMedicineDefects:
    @pytest.fixture
    def medicine_id(self, data, user):
        return data.medicine(user.id, quantity=10, price=2.5)

    @pytest.mark.xfail(raises=ValueError, strict=True,
                       reason="int() on non-numeric quantity is unhandled")
    def test_non_numeric_quantity_should_not_crash(self, auth, medicine_id):
        assert auth.post(
            f"/sell_medicine/{medicine_id}", data={"quantity": "two"}
        ).status_code < 500

    @defect
    def test_negative_sale_price_should_be_rejected(self, auth, data, medicine_id):
        auth.post(f"/sell_medicine/{medicine_id}", data={"quantity": "1", "sale_price": "-5"})
        assert data.count(Sale) == 0

    @defect
    def test_expired_stock_should_not_be_sellable(self, auth, data, user):
        expired_id = data.medicine(user.id, quantity=10, expiry_date=days_from_today(-5))
        auth.post(f"/sell_medicine/{expired_id}", data={"quantity": "1"})
        assert data.count(Sale) == 0


class TestSignupDefects:
    @defect
    def test_blank_username_should_be_rejected(self, client, data):
        client.post(
            "/signup",
            data={"username": "", "email": "blank@example.com", "password": "Secret123"},
        )
        assert data.count(User) == 0

    @defect
    def test_malformed_email_should_be_rejected(self, client, data):
        client.post(
            "/signup",
            data={"username": "heidi", "email": "not-an-email", "password": "Secret123"},
        )
        assert data.count(User) == 0
