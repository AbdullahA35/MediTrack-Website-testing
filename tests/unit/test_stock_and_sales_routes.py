"""Route tests for stock adjustments (JSON endpoint) and the sell-medicine form."""
import pytest

from models import Medicine, Sale, Transaction


@pytest.fixture
def medicine_id(data, user):
    return data.medicine(user.id, name="Stocked Item", quantity=10, price=2.5)


class TestUpdateStock:
    def test_adding_stock_increases_quantity_and_records_transaction(
        self, auth, data, medicine_id
    ):
        response = auth.post(
            f"/update_stock/{medicine_id}",
            data={"action": "add", "quantity": "5", "notes": "restock"},
        )
        assert response.status_code == 200
        assert response.get_json() == {"success": True, "new_quantity": 15}
        assert data.get(Medicine, medicine_id)["quantity"] == 15
        [transaction] = data.all(Transaction, medicine_id=medicine_id)
        assert (transaction["transaction_type"], transaction["quantity"]) == ("in", 5)
        assert transaction["notes"] == "restock"

    def test_selling_stock_decreases_quantity_and_records_transaction(
        self, auth, data, medicine_id
    ):
        response = auth.post(
            f"/update_stock/{medicine_id}", data={"action": "sell", "quantity": "4"}
        )
        assert response.get_json() == {"success": True, "new_quantity": 6}
        [transaction] = data.all(Transaction, medicine_id=medicine_id)
        assert transaction["transaction_type"] == "out"

    def test_selling_exactly_the_available_stock_is_allowed(self, auth, data, medicine_id):
        response = auth.post(
            f"/update_stock/{medicine_id}", data={"action": "sell", "quantity": "10"}
        )
        assert response.status_code == 200
        assert data.get(Medicine, medicine_id)["quantity"] == 0

    def test_selling_more_than_available_is_rejected(self, auth, data, medicine_id):
        response = auth.post(
            f"/update_stock/{medicine_id}", data={"action": "sell", "quantity": "11"}
        )
        assert response.status_code == 400
        assert response.get_json() == {"error": "Insufficient stock"}
        assert data.get(Medicine, medicine_id)["quantity"] == 10
        assert data.count(Transaction, medicine_id=medicine_id) == 0

    def test_unknown_action_is_rejected(self, auth, data, medicine_id):
        response = auth.post(
            f"/update_stock/{medicine_id}", data={"action": "steal", "quantity": "1"}
        )
        assert response.status_code == 400
        assert response.get_json() == {"error": "Invalid action"}
        assert data.get(Medicine, medicine_id)["quantity"] == 10

    def test_missing_fields_return_bad_request(self, auth, medicine_id):
        assert auth.post(f"/update_stock/{medicine_id}", data={"action": "add"}).status_code == 400

    def test_get_is_not_allowed(self, auth, medicine_id):
        assert auth.get(f"/update_stock/{medicine_id}").status_code == 405

    def test_unknown_medicine_returns_404(self, auth):
        response = auth.post("/update_stock/9999", data={"action": "add", "quantity": "1"})
        assert response.status_code == 404


class TestSellMedicine:
    def test_form_is_displayed(self, auth, medicine_id):
        page = auth.get(f"/sell_medicine/{medicine_id}")
        assert page.status_code == 200
        assert b"Stocked Item" in page.data

    def test_sale_updates_stock_and_creates_sale_and_transaction(
        self, auth, data, user, medicine_id, flashed
    ):
        response = auth.post(
            f"/sell_medicine/{medicine_id}",
            data={"quantity": "3", "customer_name": "Dana", "notes": "cash"},
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/medicines")
        assert "Medicine sold successfully! Total amount: ₹7.50" in flashed(auth)

        assert data.get(Medicine, medicine_id)["quantity"] == 7
        [sale] = data.all(Sale, medicine_id=medicine_id)
        assert sale["user_id"] == user.id
        assert sale["quantity"] == 3
        assert sale["sale_price"] == pytest.approx(2.5)
        assert sale["total_amount"] == pytest.approx(7.5)
        assert sale["customer_name"] == "Dana"
        [transaction] = data.all(Transaction, medicine_id=medicine_id)
        assert (transaction["transaction_type"], transaction["quantity"]) == ("out", 3)
        assert transaction["notes"] == "Sold to Dana. cash"

    def test_custom_sale_price_overrides_the_list_price(self, auth, data, medicine_id):
        auth.post(
            f"/sell_medicine/{medicine_id}",
            data={"quantity": "2", "sale_price": "10"},
        )
        [sale] = data.all(Sale, medicine_id=medicine_id)
        assert sale["sale_price"] == pytest.approx(10.0)
        assert sale["total_amount"] == pytest.approx(20.0)

    def test_customer_name_and_notes_are_optional(self, auth, data, medicine_id):
        auth.post(f"/sell_medicine/{medicine_id}", data={"quantity": "1"})
        [sale] = data.all(Sale, medicine_id=medicine_id)
        assert sale["customer_name"] == ""

    def test_selling_exactly_the_available_stock_is_allowed(self, auth, data, medicine_id):
        auth.post(f"/sell_medicine/{medicine_id}", data={"quantity": "10"})
        assert data.get(Medicine, medicine_id)["quantity"] == 0
        assert data.count(Sale) == 1

    def test_one_more_than_available_is_rejected(self, auth, data, medicine_id, flashed):
        response = auth.post(f"/sell_medicine/{medicine_id}", data={"quantity": "11"})
        assert response.status_code == 302
        assert response.headers["Location"].endswith(f"/sell_medicine/{medicine_id}")
        assert "Insufficient stock. Available: 10" in flashed(auth)
        assert data.get(Medicine, medicine_id)["quantity"] == 10
        assert data.count(Sale) == 0
        assert data.count(Transaction) == 0

    @pytest.mark.parametrize("quantity", ["0", "-1", "-100"])
    def test_zero_or_negative_quantity_is_rejected(
        self, auth, data, medicine_id, flashed, quantity
    ):
        auth.post(f"/sell_medicine/{medicine_id}", data={"quantity": quantity})
        assert "Quantity must be greater than 0" in flashed(auth)
        assert data.get(Medicine, medicine_id)["quantity"] == 10
        assert data.count(Sale) == 0

    def test_unknown_medicine_returns_404(self, auth):
        assert auth.get("/sell_medicine/9999").status_code == 404
