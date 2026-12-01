"""Access control: anonymous visitors and users touching someone else's data."""
import pytest

from models import Medicine, Sale, Transaction

PROTECTED_ROUTES = [
    ("GET", "/logout"),
    ("GET", "/dashboard"),
    ("GET", "/add_medicine"),
    ("POST", "/add_medicine"),
    ("GET", "/medicines"),
    ("GET", "/edit_medicine/1"),
    ("POST", "/edit_medicine/1"),
    ("GET", "/delete_medicine/1"),
    ("POST", "/update_stock/1"),
    ("GET", "/sell_medicine/1"),
    ("POST", "/sell_medicine/1"),
    ("GET", "/sales"),
    ("GET", "/transactions"),
    ("GET", "/expired_medicines"),
    ("GET", "/api/medicines"),
]


@pytest.mark.parametrize("method, path", PROTECTED_ROUTES, ids=lambda v: str(v))
def test_anonymous_visitor_is_redirected_to_login(client, method, path):
    response = client.open(path, method=method)
    assert response.status_code == 302
    location = response.headers["Location"]
    assert "/login" in location
    assert "next=" in location


@pytest.mark.parametrize("path", ["/", "/login", "/signup"])
def test_public_pages_are_reachable_without_login(client, path):
    assert client.get(path).status_code in (200, 302)


class TestCrossUserAccess:
    """Bob must not be able to read or change Alice's medicine by guessing its id."""

    @pytest.fixture
    def alice_medicine(self, data, user):
        return data.medicine(user.id, name="Alice Only", quantity=10, price=2.5)

    @pytest.fixture
    def bob(self, login_as, other_user):
        return login_as(other_user)

    def test_edit_form_is_denied(self, bob, alice_medicine, flashed):
        response = bob.get(f"/edit_medicine/{alice_medicine}")
        assert response.status_code == 302
        assert response.headers["Location"].endswith("/medicines")
        assert "Access denied" in flashed(bob)

    def test_edit_submission_changes_nothing(self, bob, data, alice_medicine, flashed):
        bob.post(
            f"/edit_medicine/{alice_medicine}",
            data={"name": "Hijacked", "batch_number": "X", "category": "gel",
                  "price": "0.01", "expiry_date": "2099-01-01"},
        )
        assert "Access denied" in flashed(bob)
        row = data.get(Medicine, alice_medicine)
        assert row["name"] == "Alice Only"
        assert row["price"] == pytest.approx(2.5)

    def test_delete_is_denied(self, bob, data, alice_medicine, flashed):
        bob.get(f"/delete_medicine/{alice_medicine}")
        assert "Access denied" in flashed(bob)
        assert data.get(Medicine, alice_medicine) is not None

    def test_sell_form_is_denied(self, bob, alice_medicine, flashed):
        response = bob.get(f"/sell_medicine/{alice_medicine}")
        assert response.status_code == 302
        assert "Access denied" in flashed(bob)

    def test_sale_submission_changes_nothing(self, bob, data, alice_medicine, flashed):
        bob.post(f"/sell_medicine/{alice_medicine}", data={"quantity": "5"})
        assert "Access denied" in flashed(bob)
        assert data.get(Medicine, alice_medicine)["quantity"] == 10
        assert data.count(Sale) == 0
        assert data.count(Transaction) == 0

    @pytest.mark.parametrize("action", ["add", "sell"])
    def test_stock_update_returns_403_and_changes_nothing(
        self, bob, data, alice_medicine, action
    ):
        response = bob.post(
            f"/update_stock/{alice_medicine}", data={"action": action, "quantity": "5"}
        )
        assert response.status_code == 403
        assert response.get_json() == {"error": "Access denied"}
        assert data.get(Medicine, alice_medicine)["quantity"] == 10
        assert data.count(Transaction) == 0

    def test_listing_and_api_do_not_leak_the_medicine(self, bob, alice_medicine):
        assert "Alice Only" not in bob.get("/medicines").get_data(as_text=True)
        assert bob.get("/api/medicines").get_json() == []
