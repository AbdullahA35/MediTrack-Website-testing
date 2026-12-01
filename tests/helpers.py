"""Shared helpers for the MediTrack test suite.

Design rule: tests never keep an application context open while they call the
Flask test client. Seeding and verification each use a short-lived context and
exchange plain values (ids, dict snapshots) with the test, so the request under
test always runs with its own fresh database session.
"""
from datetime import date, timedelta
from functools import lru_cache
from types import SimpleNamespace

from sqlalchemy import inspect as sa_inspect
from werkzeug.security import generate_password_hash

from database import db
from models import ExpiredMedicine, Medicine, Sale, Transaction, User

DEFAULT_PASSWORD = "Passw0rd1"


def days_from_today(offset):
    """Date `offset` days from today (negative = in the past)."""
    return date.today() + timedelta(days=offset)


@lru_cache(maxsize=None)
def _hash(password):
    # scrypt is deliberately slow; hash each distinct password once per run.
    return generate_password_hash(password)


class DataHelper:
    """Create and inspect database rows from inside tests."""

    def __init__(self, app):
        self._app = app

    # ---- creation -------------------------------------------------------
    def _add(self, obj):
        with self._app.app_context():
            db.session.add(obj)
            db.session.commit()
            return obj.id

    def user(self, username="alice", email=None, password=DEFAULT_PASSWORD):
        user_id = self._add(
            User(
                username=username,
                email=email or f"{username}@example.com",
                password_hash=_hash(password),
            )
        )
        return SimpleNamespace(
            id=user_id,
            username=username,
            email=email or f"{username}@example.com",
            password=password,
        )

    def medicine(self, user_id, **overrides):
        fields = {
            "name": "Paracetamol",
            "batch_number": "B-001",
            "category": "tablet",
            "quantity": 50,
            "price": 2.5,
            "expiry_date": days_from_today(365),
            "low_stock_alert": 10,
        }
        fields.update(overrides)
        return self._add(Medicine(user_id=user_id, **fields))

    def transaction(self, medicine_id, user_id, **overrides):
        fields = {"transaction_type": "in", "quantity": 1, "notes": ""}
        fields.update(overrides)
        return self._add(Transaction(medicine_id=medicine_id, user_id=user_id, **fields))

    def sale(self, medicine_id, user_id, **overrides):
        fields = {"quantity": 1, "sale_price": 2.5, "customer_name": "", "notes": ""}
        fields.update(overrides)
        fields.setdefault("total_amount", fields["quantity"] * fields["sale_price"])
        return self._add(Sale(medicine_id=medicine_id, user_id=user_id, **fields))

    def expired(self, medicine_id, user_id, **overrides):
        fields = {
            "name": "Old Stock",
            "batch_number": "OLD-1",
            "category": "tablet",
            "quantity": 4,
            "price": 2.5,
            "expiry_date": days_from_today(-10),
        }
        fields.update(overrides)
        fields.setdefault("original_value", fields["quantity"] * fields["price"])
        return self._add(ExpiredMedicine(medicine_id=medicine_id, user_id=user_id, **fields))

    # ---- inspection (plain dict snapshots, safe to use after the context closes)
    @staticmethod
    def _snapshot(obj):
        return {attr.key: getattr(obj, attr.key) for attr in sa_inspect(obj).mapper.column_attrs}

    def get(self, model, pk):
        with self._app.app_context():
            obj = db.session.get(model, pk)
            return None if obj is None else self._snapshot(obj)

    def all(self, model, **filters):
        with self._app.app_context():
            rows = model.query.filter_by(**filters).order_by(model.id).all()
            return [self._snapshot(row) for row in rows]

    def count(self, model, **filters):
        with self._app.app_context():
            return model.query.filter_by(**filters).count()
