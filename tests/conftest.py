"""Shared pytest fixtures for isolated unit tests."""

from datetime import date, timedelta

import pytest

from app import app as flask_app
from database import db
from models import ExpiredMedicine, Medicine, Sale, Transaction, User


@pytest.fixture
def app():
    """Provide the Flask app with a fresh in-memory database for each test."""
    flask_app.config.update(
        TESTING=True,
        SECRET_KEY="unit-test-secret",
        SQLALCHEMY_DATABASE_URI="sqlite://",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    with flask_app.app_context():
        db.drop_all()
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def user(app):
    user = User(username="test_user", email="test@example.invalid")
    user.set_password("TestPass123")
    db.session.add(user)
    db.session.commit()
    return user


@pytest.fixture
def other_user(app):
    user = User(username="other_user", email="other@example.invalid")
    user.set_password("OtherPass123")
    db.session.add(user)
    db.session.commit()
    return user


class TestDataFactory:
    """Small database factory used by model and business-logic tests."""

    def medicine(self, user_id, **overrides):
        fields = {
            "name": "Test Medicine",
            "batch_number": "TEST-BATCH-001",
            "category": "tablet",
            "quantity": 10,
            "price": 2.5,
            "expiry_date": date.today() + timedelta(days=30),
            "low_stock_alert": 10,
            "user_id": user_id,
        }
        fields.update(overrides)
        item = Medicine(**fields)
        db.session.add(item)
        db.session.commit()
        return item.id

    def transaction(self, medicine_id, user_id, **overrides):
        fields = {
            "medicine_id": medicine_id,
            "user_id": user_id,
            "transaction_type": "in",
            "quantity": 5,
        }
        fields.update(overrides)
        item = Transaction(**fields)
        db.session.add(item)
        db.session.commit()
        return item.id

    def sale(self, medicine_id, user_id, **overrides):
        fields = {
            "medicine_id": medicine_id,
            "user_id": user_id,
            "quantity": 2,
            "sale_price": 2.5,
            "total_amount": 5.0,
        }
        fields.update(overrides)
        item = Sale(**fields)
        db.session.add(item)
        db.session.commit()
        return item.id

    def expired(self, medicine_id, user_id, **overrides):
        medicine = db.session.get(Medicine, medicine_id)
        fields = {
            "medicine_id": medicine_id,
            "user_id": user_id,
            "name": medicine.name,
            "batch_number": medicine.batch_number,
            "category": medicine.category,
            "quantity": medicine.quantity,
            "price": medicine.price,
            "expiry_date": medicine.expiry_date,
            "original_value": medicine.quantity * medicine.price,
        }
        fields.update(overrides)
        item = ExpiredMedicine(**fields)
        db.session.add(item)
        db.session.commit()
        return item.id

    def all(self, model, **filters):
        query = model.query.filter_by(**filters)
        return [
            {column.name: getattr(row, column.name) for column in model.__table__.columns}
            for row in query.all()
        ]

    def count(self, model, **filters):
        return model.query.filter_by(**filters).count()


@pytest.fixture
def data(app):
    return TestDataFactory()
