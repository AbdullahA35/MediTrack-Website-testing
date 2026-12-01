"""Route tests for adding, listing, searching, editing, and deleting medicines."""
from datetime import date, timedelta

import pytest

from models import ExpiredMedicine, Medicine, Sale, Transaction
from tests.helpers import days_from_today


class TestAddMedicine:
    def test_form_is_displayed(self, auth):
        assert auth.get("/add_medicine").status_code == 200

    def test_valid_submission_creates_medicine_and_initial_stock_transaction(
        self, auth, data, user, medicine_form, flashed
    ):
        response = auth.post("/add_medicine", data=medicine_form())
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/medicines")
        assert "Medicine added successfully!" in flashed(auth)

        [medicine] = data.all(Medicine, user_id=user.id)
        assert (medicine["name"], medicine["batch_number"], medicine["category"]) == (
            "Amoxicillin", "AMX-01", "capsule",
        )
        assert medicine["quantity"] == 20
        assert medicine["price"] == pytest.approx(4.5)
        assert medicine["low_stock_alert"] == 5

        [transaction] = data.all(Transaction, medicine_id=medicine["id"])
        assert transaction["transaction_type"] == "in"
        assert transaction["quantity"] == 20
        assert transaction["notes"] == "Initial stock added"

    def test_low_stock_alert_defaults_to_ten_when_omitted(self, auth, data, user, medicine_form):
        form = medicine_form()
        del form["low_stock_alert"]
        auth.post("/add_medicine", data=form)
        assert data.all(Medicine, user_id=user.id)[0]["low_stock_alert"] == 10

    @pytest.mark.parametrize("offset", [-30, -1, 0], ids=["long-ago", "yesterday", "today"])
    def test_expiry_date_must_be_after_today(
        self, auth, data, medicine_form, flashed, offset
    ):
        response = auth.post(
            "/add_medicine",
            data=medicine_form(expiry_date=days_from_today(offset).isoformat()),
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/add_medicine")
        assert "Expiry date must be greater than current date" in flashed(auth)
        assert data.count(Medicine) == 0
        assert data.count(Transaction) == 0

    def test_tomorrow_is_the_earliest_accepted_expiry(self, auth, data, medicine_form):
        auth.post(
            "/add_medicine",
            data=medicine_form(expiry_date=days_from_today(1).isoformat()),
        )
        assert data.count(Medicine) == 1

    def test_missing_required_field_returns_bad_request(self, auth, data, medicine_form):
        form = medicine_form()
        del form["name"]
        assert auth.post("/add_medicine", data=form).status_code == 400
        assert data.count(Medicine) == 0


class TestMedicineList:
    def test_shows_only_the_current_users_medicines(self, auth, data, user, other_user):
        data.medicine(user.id, name="Alice Tablets")
        data.medicine(other_user.id, name="Bob Tablets")
        page = auth.get("/medicines").get_data(as_text=True)
        assert "Alice Tablets" in page
        assert "Bob Tablets" not in page

    def test_search_is_case_insensitive_and_matches_partial_names(self, auth, data, user):
        data.medicine(user.id, name="Paracetamol")
        data.medicine(user.id, name="Ibuprofen")
        page = auth.get("/medicines?search=PARA").get_data(as_text=True)
        assert "Paracetamol" in page
        assert "Ibuprofen" not in page

    def test_search_without_matches_shows_empty_state(self, auth, data, user):
        data.medicine(user.id, name="Paracetamol")
        page = auth.get("/medicines?search=zzz").get_data(as_text=True)
        assert "No medicines found." in page
        assert "Paracetamol" not in page

    def test_category_filter(self, auth, data, user):
        data.medicine(user.id, name="Cough Syrup", category="syrup")
        data.medicine(user.id, name="Pain Tablet", category="tablet")
        page = auth.get("/medicines?category=syrup").get_data(as_text=True)
        assert "Cough Syrup" in page
        assert "Pain Tablet" not in page

    def test_search_and_category_filters_combine(self, auth, data, user):
        data.medicine(user.id, name="Cold Syrup", category="syrup")
        data.medicine(user.id, name="Cold Tablet", category="tablet")
        page = auth.get("/medicines?search=cold&category=tablet").get_data(as_text=True)
        assert "Cold Tablet" in page
        assert "Cold Syrup" not in page

    def test_totals_are_computed_for_the_filtered_list(self, auth, data, user, context_of):
        data.medicine(user.id, name="A", quantity=10, price=2.0)
        data.medicine(user.id, name="B", quantity=5, price=4.0)
        auth.get("/medicines")
        context = context_of("medicines.html")
        assert context["total_items"] == 15
        assert context["total_stock_value"] == pytest.approx(40.0)

    def test_empty_inventory_has_zero_totals(self, auth, context_of):
        auth.get("/medicines")
        context = context_of("medicines.html")
        assert context["total_items"] == 0
        assert context["total_stock_value"] == 0


class TestEditMedicine:
    @pytest.fixture
    def medicine_id(self, data, user):
        return data.medicine(user.id, name="Old Name", quantity=30, price=1.0)

    def test_form_is_prefilled(self, auth, medicine_id):
        page = auth.get(f"/edit_medicine/{medicine_id}").get_data(as_text=True)
        assert "Old Name" in page

    def test_valid_update_changes_fields_but_not_quantity(
        self, auth, data, medicine_id, flashed
    ):
        response = auth.post(
            f"/edit_medicine/{medicine_id}",
            data={
                "name": "New Name",
                "batch_number": "NEW-9",
                "category": "gel",
                "price": "9.75",
                "low_stock_alert": "3",
                "expiry_date": days_from_today(200).isoformat(),
            },
        )
        assert response.status_code == 302
        assert "Medicine updated successfully!" in flashed(auth)
        row = data.get(Medicine, medicine_id)
        assert (row["name"], row["batch_number"], row["category"]) == ("New Name", "NEW-9", "gel")
        assert row["price"] == pytest.approx(9.75)
        assert row["low_stock_alert"] == 3
        assert row["expiry_date"] == days_from_today(200)
        assert row["quantity"] == 30

    @pytest.mark.parametrize("offset", [-1, 0], ids=["yesterday", "today"])
    def test_past_expiry_is_rejected_and_nothing_is_saved(
        self, auth, data, medicine_id, flashed, offset
    ):
        response = auth.post(
            f"/edit_medicine/{medicine_id}",
            data={
                "name": "Should Not Save",
                "batch_number": "X",
                "category": "gel",
                "price": "5",
                "expiry_date": days_from_today(offset).isoformat(),
            },
        )
        assert response.status_code == 302
        assert response.headers["Location"].endswith(f"/edit_medicine/{medicine_id}")
        assert "Expiry date must be greater than current date" in flashed(auth)
        assert data.get(Medicine, medicine_id)["name"] == "Old Name"

    def test_unknown_medicine_returns_404(self, auth):
        assert auth.get("/edit_medicine/9999").status_code == 404


class TestDeleteMedicine:
    def test_deletes_medicine_and_all_related_records(self, auth, data, user, flashed):
        medicine_id = data.medicine(user.id)
        data.transaction(medicine_id, user.id)
        data.sale(medicine_id, user.id)
        data.expired(medicine_id, user.id)
        keep_id = data.medicine(user.id, name="Keep Me")

        response = auth.get(f"/delete_medicine/{medicine_id}")

        assert response.status_code == 302
        assert "Medicine deleted successfully!" in flashed(auth)
        assert data.get(Medicine, medicine_id) is None
        assert data.count(Transaction, medicine_id=medicine_id) == 0
        assert data.count(Sale, medicine_id=medicine_id) == 0
        assert data.count(ExpiredMedicine, medicine_id=medicine_id) == 0
        assert data.get(Medicine, keep_id) is not None

    def test_unknown_medicine_returns_404(self, auth):
        assert auth.get("/delete_medicine/9999").status_code == 404
