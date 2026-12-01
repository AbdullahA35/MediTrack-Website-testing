"""Unit tests for the SQLAlchemy models (User, Medicine, Transaction, Sale, ExpiredMedicine)."""
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from database import db
from models import ExpiredMedicine, Medicine, Sale, Transaction, User
from tests.helpers import days_from_today


def _utc_now_naive():
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _commit_expecting_integrity_error(obj):
    db.session.add(obj)
    with pytest.raises(IntegrityError):
        db.session.commit()
    db.session.rollback()


# --------------------------------------------------------------------------- User
class TestUserPassword:
    def test_set_password_stores_a_hash_not_the_plaintext(self):
        user = User(username="u", email="u@example.com")
        user.set_password("Secret123")
        assert user.password_hash
        assert user.password_hash != "Secret123"
        assert "Secret123" not in user.password_hash

    def test_check_password_accepts_the_correct_password(self):
        user = User(username="u", email="u@example.com")
        user.set_password("Secret123")
        assert user.check_password("Secret123") is True

    @pytest.mark.parametrize(
        "wrong",
        ["secret123", "Secret124", "", " Secret123", "Secret123 ", "Secret12"],
        ids=["case", "last-digit", "empty", "leading-space", "trailing-space", "truncated"],
    )
    def test_check_password_rejects_wrong_passwords(self, wrong):
        user = User(username="u", email="u@example.com")
        user.set_password("Secret123")
        assert user.check_password(wrong) is False

    def test_same_password_gets_a_different_salted_hash_each_time(self):
        first, second = User(username="a", email="a@x.com"), User(username="b", email="b@x.com")
        first.set_password("Secret123")
        second.set_password("Secret123")
        assert first.password_hash != second.password_hash
        assert first.check_password("Secret123") and second.check_password("Secret123")

    def test_long_unicode_password_round_trips(self):
        password = "päss€1" * 60
        user = User(username="u", email="u@example.com")
        user.set_password(password)
        assert user.check_password(password)

    def test_changing_password_invalidates_the_old_one(self):
        user = User(username="u", email="u@example.com")
        user.set_password("OldPass123")
        user.set_password("NewPass456")
        assert not user.check_password("OldPass123")
        assert user.check_password("NewPass456")


class TestUserPersistence:
    def test_saved_user_gets_id_and_created_at(self, app):
        with app.app_context():
            user = User(username="u1", email="u1@example.com")
            user.set_password("Passw0rd1")
            db.session.add(user)
            db.session.commit()
            assert user.id is not None
            assert abs(_utc_now_naive() - user.created_at) < timedelta(minutes=1)

    def test_duplicate_username_is_rejected(self, app):
        with app.app_context():
            db.session.add(User(username="dup", email="one@example.com"))
            db.session.commit()
            _commit_expecting_integrity_error(User(username="dup", email="two@example.com"))

    def test_duplicate_email_is_rejected(self, app):
        with app.app_context():
            db.session.add(User(username="one", email="same@example.com"))
            db.session.commit()
            _commit_expecting_integrity_error(User(username="two", email="same@example.com"))

    def test_username_is_required(self, app):
        with app.app_context():
            _commit_expecting_integrity_error(User(email="x@example.com"))

    def test_email_is_required(self, app):
        with app.app_context():
            _commit_expecting_integrity_error(User(username="x"))

    def test_flask_login_identity(self, app, user):
        with app.app_context():
            loaded = db.session.get(User, user.id)
            assert loaded.get_id() == str(user.id)
            assert loaded.is_authenticated and loaded.is_active and not loaded.is_anonymous


# ----------------------------------------------------------------------- Medicine
def _medicine_fields(user_id, **overrides):
    fields = {
        "name": "Amoxicillin",
        "batch_number": "AM-7",
        "quantity": 30,
        "price": 4.75,
        "expiry_date": days_from_today(90),
        "user_id": user_id,
    }
    fields.update(overrides)
    return fields


class TestMedicineModel:
    def test_defaults_are_applied(self, app, user):
        with app.app_context():
            medicine = Medicine(**_medicine_fields(user.id))
            db.session.add(medicine)
            db.session.commit()
            assert medicine.category == "tablet"
            assert medicine.low_stock_alert == 10
            assert abs(_utc_now_naive() - medicine.created_at) < timedelta(minutes=1)

    def test_values_round_trip(self, app, user):
        with app.app_context():
            expiry = days_from_today(45)
            medicine = Medicine(**_medicine_fields(user.id, category="syrup", price=19.99, expiry_date=expiry))
            db.session.add(medicine)
            db.session.commit()
            db.session.expire_all()
            loaded = db.session.get(Medicine, medicine.id)
            assert loaded.category == "syrup"
            assert loaded.price == pytest.approx(19.99)
            assert loaded.expiry_date == expiry
            assert type(loaded.expiry_date) is date

    @pytest.mark.parametrize("missing", ["name", "batch_number", "quantity", "price", "expiry_date", "user_id"])
    def test_required_columns(self, app, user, missing):
        with app.app_context():
            fields = _medicine_fields(user.id)
            del fields[missing]
            _commit_expecting_integrity_error(Medicine(**fields))

    def test_zero_quantity_and_zero_price_are_storable(self, app, user):
        # Boundary: the model itself places no lower bound on these columns.
        with app.app_context():
            medicine = Medicine(**_medicine_fields(user.id, quantity=0, price=0.0))
            db.session.add(medicine)
            db.session.commit()
            assert medicine.quantity == 0 and medicine.price == 0.0


# --------------------------------------------------- Transaction / Sale / Expired
class TestTransactionAndSaleModels:
    def test_transaction_defaults(self, app, user, data):
        medicine_id = data.medicine(user.id)
        with app.app_context():
            txn = Transaction(medicine_id=medicine_id, user_id=user.id, transaction_type="in", quantity=5)
            db.session.add(txn)
            db.session.commit()
            assert txn.notes is None
            assert abs(_utc_now_naive() - txn.transaction_date) < timedelta(minutes=1)

    @pytest.mark.parametrize("missing", ["transaction_type", "quantity"])
    def test_transaction_required_columns(self, app, user, data, missing):
        medicine_id = data.medicine(user.id)
        with app.app_context():
            fields = {"medicine_id": medicine_id, "user_id": user.id, "transaction_type": "out", "quantity": 1}
            del fields[missing]
            _commit_expecting_integrity_error(Transaction(**fields))

    def test_sale_defaults_and_optional_fields(self, app, user, data):
        medicine_id = data.medicine(user.id)
        with app.app_context():
            sale = Sale(medicine_id=medicine_id, user_id=user.id, quantity=2, sale_price=2.5, total_amount=5.0)
            db.session.add(sale)
            db.session.commit()
            assert sale.customer_name is None and sale.notes is None
            assert abs(_utc_now_naive() - sale.sale_date) < timedelta(minutes=1)

    @pytest.mark.parametrize("missing", ["quantity", "sale_price", "total_amount"])
    def test_sale_required_columns(self, app, user, data, missing):
        medicine_id = data.medicine(user.id)
        with app.app_context():
            fields = {
                "medicine_id": medicine_id, "user_id": user.id,
                "quantity": 1, "sale_price": 2.5, "total_amount": 2.5,
            }
            del fields[missing]
            _commit_expecting_integrity_error(Sale(**fields))

    def test_expired_medicine_requires_snapshot_columns(self, app, user, data):
        medicine_id = data.medicine(user.id)
        with app.app_context():
            _commit_expecting_integrity_error(
                ExpiredMedicine(medicine_id=medicine_id, user_id=user.id, name="X")
            )


class TestRelationships:
    def test_records_are_linked_through_foreign_keys(self, app, user, data):
        medicine_id = data.medicine(user.id)
        txn_id = data.transaction(medicine_id, user.id, quantity=5)
        sale_id = data.sale(medicine_id, user.id)
        expired_id = data.expired(medicine_id, user.id)

        with app.app_context():
            owner = db.session.get(User, user.id)
            medicine = db.session.get(Medicine, medicine_id)

            assert [m.id for m in owner.medicines] == [medicine_id]
            assert [t.id for t in owner.transactions] == [txn_id]
            assert [s.id for s in owner.sales] == [sale_id]

            assert medicine.user.username == user.username
            assert [t.id for t in medicine.transactions] == [txn_id]
            assert [s.id for s in medicine.sales] == [sale_id]
            assert [e.id for e in medicine.expired_record] == [expired_id]

            assert db.session.get(Transaction, txn_id).medicine.id == medicine_id
            assert db.session.get(Sale, sale_id).medicine.id == medicine_id
            assert db.session.get(ExpiredMedicine, expired_id).medicine.id == medicine_id

    def test_a_users_collections_do_not_include_other_users_rows(self, app, user, other_user, data):
        data.medicine(other_user.id, name="Bob's")
        with app.app_context():
            assert db.session.get(User, user.id).medicines == []
