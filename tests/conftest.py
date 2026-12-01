"""Pytest configuration and shared fixtures.

Isolation strategy
------------------
* The app reads its database URI from MEDITRACK_DATABASE_URI. Before the app is
  imported we point that variable at a throw-away SQLite file in the OS temp
  directory, so tests can never touch the developer's real
  `instance/medicine_tracker.db`.
* Every test gets a clean schema (`create_all` before, `drop_all` after).
* The temp directory is deleted when the pytest session ends.
"""
import os
import shutil
import tempfile
from pathlib import Path

import pytest

# --- must run BEFORE `import app` -------------------------------------------
_TEST_DB_DIR = Path(tempfile.mkdtemp(prefix="meditrack_tests_"))
_TEST_DB_PATH = _TEST_DB_DIR / "test_medicine_tracker.db"
os.environ["MEDITRACK_DATABASE_URI"] = f"sqlite:///{_TEST_DB_PATH.as_posix()}"
os.environ["MEDITRACK_SECRET_KEY"] = "test-secret-key"


def pytest_addoption(parser):
    """Register browser options from the root tests conftest."""
    parser.addoption(
        "--headed",
        action="store_true",
        default=False,
        help="Run UI tests with a visible Chrome window instead of headless Chrome.",
    )

from app import app as flask_app  # noqa: E402
from database import db  # noqa: E402
from tests.helpers import DataHelper  # noqa: E402

flask_app.config["TESTING"] = True


# --- automatic markers by folder ---------------------------------------------
def pytest_collection_modifyitems(items):
    for item in items:
        parts = item.path.parts
        if "unit" in parts:
            item.add_marker(pytest.mark.unit)
        elif "ui" in parts:
            item.add_marker(pytest.mark.ui)


# --- database / app fixtures --------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def _remove_test_database_at_end():
    yield
    with flask_app.app_context():
        db.session.remove()
        db.engine.dispose()
    shutil.rmtree(_TEST_DB_DIR, ignore_errors=True)


@pytest.fixture
def app():
    """The Flask app bound to a clean, isolated database for one test."""
    with flask_app.app_context():
        # Refuse to run against anything except this exact temporary database.
        actual_path = Path(db.engine.url.database).resolve()
        assert actual_path == _TEST_DB_PATH.resolve(), (
            "Tests must run against the isolated temporary database, got "
            f"{actual_path}"
        )
        production_path = (Path(flask_app.instance_path) / "medicine_tracker.db").resolve()
        assert actual_path != production_path, "Tests must never use the application database."
        db.drop_all()
        db.create_all()
    yield flask_app
    with flask_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def data(app):
    """Row factory + inspector (see tests/helpers.py)."""
    return DataHelper(app)


@pytest.fixture
def user(data):
    return data.user("alice")


@pytest.fixture
def other_user(data):
    return data.user("bob")
