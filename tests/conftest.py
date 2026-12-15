import os
import tempfile

import pytest

import database.db as db

# app.py creates and seeds the database at import time. Point it at a
# throwaway file *before* that import so the test run never touches the real
# expense_tracker.db.
db.DB_PATH = os.path.join(tempfile.mkdtemp(), "import_time.db")

from app import app as flask_app  # noqa: E402  (must follow the DB_PATH override)


@pytest.fixture
def app(tmp_path, monkeypatch):
    # A fresh, seeded database per test, so tests can't leak state into each other.
    monkeypatch.setattr(db, "DB_PATH", str(tmp_path / "test.db"))
    db.init_db()
    db.seed_db()
    flask_app.config.update(TESTING=True)
    return flask_app


@pytest.fixture
def seed_user_id(app):
    return db.get_user_by_email("demo@spendly.com")["id"]


@pytest.fixture
def empty_user_id(app):
    # A user with no expenses, for the "new account" edge cases.
    return db.create_user("Empty User", "empty@spendly.com", "password123")


@pytest.fixture
def login(client):
    """Return a function that signs the test client in as the given user id."""

    def _login(user_id):
        with client.session_transaction() as sess:
            sess["user_id"] = user_id

    return _login
