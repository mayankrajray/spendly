import pytest

from database.db import create_user, get_db
from database.queries import get_summary_stats


def _add_expense(user_id, amount, category):
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, category, "2026-01-01", None),
        )
        conn.commit()
    finally:
        conn.close()


def test_seed_user_summary(seed_user_id):
    stats = get_summary_stats(seed_user_id)

    assert stats["total_spent"] == pytest.approx(3549.50)
    assert stats["transaction_count"] == 8
    assert stats["top_category"] == "Bills"


def test_empty_user_gets_zero_summary(empty_user_id):
    assert get_summary_stats(empty_user_id) == {
        "total_spent": 0,
        "transaction_count": 0,
        "top_category": "—",
    }


def test_other_users_expenses_are_excluded(seed_user_id):
    # A large expense in a category the seed user never uses: if it leaked in,
    # it would change the total, the count and the top category at once.
    other_id = create_user("Other User", "other@spendly.com", "password123")
    _add_expense(other_id, 99999.0, "Travel")

    stats = get_summary_stats(seed_user_id)

    assert stats["total_spent"] == pytest.approx(3549.50)
    assert stats["transaction_count"] == 8
    assert stats["top_category"] == "Bills"


def test_top_category_tie_resolves_alphabetically(empty_user_id):
    # Inserted in reverse order so the result can't just be insertion order.
    _add_expense(empty_user_id, 500.0, "Shopping")
    _add_expense(empty_user_id, 500.0, "Food")

    assert get_summary_stats(empty_user_id)["top_category"] == "Food"
