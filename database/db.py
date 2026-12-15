import os
import sqlite3
from datetime import date

from werkzeug.security import generate_password_hash

# Resolve the DB path from this file's location (not the working directory) so
# the app, tests and one-off scripts all open the same database file.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(PROJECT_ROOT, "expense_tracker.db")

CATEGORIES = [
    "Food",
    "Transport",
    "Bills",
    "Health",
    "Entertainment",
    "Shopping",
    "Other",
]


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # SQLite ships with foreign keys off, and the setting is per-connection,
    # so it has to be switched on every time we connect.
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_db()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                name          TEXT NOT NULL,
                email         TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                created_at    TEXT DEFAULT (datetime('now'))
            );

            CREATE TABLE IF NOT EXISTS expenses (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL REFERENCES users(id),
                amount      REAL NOT NULL,
                category    TEXT NOT NULL,
                date        TEXT NOT NULL,
                description TEXT,
                created_at  TEXT DEFAULT (datetime('now'))
            );
            """
        )
        conn.commit()
    finally:
        conn.close()


def seed_db():
    conn = get_db()
    try:
        # Any existing user means the DB was already seeded (or is in real use),
        # so seeding again would only create duplicates.
        if conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0:
            return

        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            ("Demo User", "demo@spendly.com", generate_password_hash("demo123")),
        )
        user_id = cursor.lastrowid

        # Days stay at or below 28 so every date is valid in any month.
        today = date.today()

        def day(d):
            return today.replace(day=d).isoformat()

        expenses = [
            (user_id, 250.0, "Food", day(1), "Groceries"),
            (user_id, 120.0, "Transport", day(3), "Auto fare"),
            (user_id, 1200.50, "Bills", day(5), "Electricity bill"),
            (user_id, 450.0, "Health", day(7), "Pharmacy"),
            (user_id, 300.0, "Entertainment", day(9), "Movie tickets"),
            (user_id, 899.0, "Shopping", day(11), "T-shirt"),
            (user_id, 150.0, "Other", day(13), None),
            (user_id, 180.0, "Food", day(15), "Lunch with friends"),
        ]
        conn.executemany(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            expenses,
        )
        conn.commit()
    finally:
        conn.close()


def create_user(name, email, password):
    conn = get_db()
    try:
        # A duplicate email raises sqlite3.IntegrityError from the UNIQUE
        # constraint; we let it propagate so the caller decides how to report it.
        cursor = conn.execute(
            "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
            (name, email, generate_password_hash(password)),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_user_by_email(email):
    conn = get_db()
    try:
        # Only fetches the row; verifying the password is the caller's job, so
        # this helper stays reusable for anything that needs a user by email.
        return conn.execute(
            "SELECT id, name, email, password_hash FROM users WHERE email = ?",
            (email,),
        ).fetchone()
    finally:
        conn.close()

