"""Fixtures shared by the route-level unit tests.

These tests call the Flask routes through the built-in test client (no browser,
no server process), so they are fast and run in the same coverage session as the
other unit tests. Database isolation comes from the root `tests/conftest.py`.
"""
from datetime import date, timedelta

import pytest
from flask import template_rendered


@pytest.fixture
def client(app):
    """A fresh, logged-out test client."""
    return app.test_client()


@pytest.fixture
def login_as(app):
    """Factory: return a new test client that is logged in as the given user."""

    def _login(account):
        browser = app.test_client()
        response = browser.post(
            "/login",
            data={"username": account.username, "password": account.password},
        )
        assert response.status_code == 302, "test login failed"
        return browser

    return _login


@pytest.fixture
def auth(login_as, user):
    """Test client logged in as the default user (alice)."""
    return login_as(user)


@pytest.fixture
def flashed():
    """Return the flash messages waiting in a client's session."""

    def _flashed(client):
        with client.session_transaction() as session:
            return [message for _category, message in session.get("_flashes", [])]

    return _flashed


@pytest.fixture
def rendered(app):
    """Capture (template name, context) for every template rendered in a test."""
    captured = []

    def record(sender, template, context, **extra):
        captured.append((template.name, dict(context)))

    template_rendered.connect(record, app)
    yield captured
    template_rendered.disconnect(record, app)


@pytest.fixture
def context_of(rendered):
    """Return the context of the last render of the named template."""

    def _context(template_name):
        matches = [ctx for name, ctx in rendered if name == template_name]
        assert matches, f"{template_name} was not rendered"
        return matches[-1]

    return _context


@pytest.fixture
def medicine_form():
    """Factory for a valid add-medicine form; override any field per test."""

    def _form(**overrides):
        form = {
            "name": "Amoxicillin",
            "batch_number": "AMX-01",
            "category": "capsule",
            "quantity": "20",
            "price": "4.5",
            "expiry_date": (date.today() + timedelta(days=365)).isoformat(),
            "low_stock_alert": "5",
        }
        form.update(overrides)
        return form

    return _form
