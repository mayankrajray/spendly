import pytest

import database.db as db
from database.queries import get_category_breakdown

# Totals per category in seed_db: Food is two expenses (250 + 180).
SEED_BREAKDOWN = [
    ("Bills", 1200.50, 35),
    ("Shopping", 899.0, 25),
    ("Health", 450.0, 13),
    ("Food", 430.0, 12),
    ("Entertainment", 300.0, 8),
    ("Other", 150.0, 4),
    ("Transport", 120.0, 3),
]


def add_expense(user_id, amount, category):
    conn = db.get_db()
    try:
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date) "
            "VALUES (?, ?, ?, '2026-01-01')",
            (user_id, amount, category),
        )
        conn.commit()
    finally:
        conn.close()


def test_seed_user_breakdown_order_amounts_and_pcts(seed_user_id):
    breakdown = get_category_breakdown(seed_user_id)

    assert [c["name"] for c in breakdown] == [name for name, _, _ in SEED_BREAKDOWN]
    for item, (name, amount, pct) in zip(breakdown, SEED_BREAKDOWN):
        assert item["amount"] == pytest.approx(amount), name
        assert item["pct"] == pct, name


def test_seed_user_pcts_are_ints_summing_to_100(seed_user_id):
    breakdown = get_category_breakdown(seed_user_id)

    assert all(isinstance(c["pct"], int) for c in breakdown)
    assert sum(c["pct"] for c in breakdown) == 100


def test_single_category_user_gets_100(empty_user_id):
    add_expense(empty_user_id, 75.0, "Food")
    add_expense(empty_user_id, 25.0, "Food")

    assert get_category_breakdown(empty_user_id) == [
        {"name": "Food", "amount": 100.0, "pct": 100}
    ]


def test_user_with_no_expenses_gets_empty_list(empty_user_id):
    assert get_category_breakdown(empty_user_id) == []


def test_other_users_expenses_are_excluded(seed_user_id, empty_user_id):
    add_expense(empty_user_id, 5000.0, "Travel")

    seed_names = [c["name"] for c in get_category_breakdown(seed_user_id)]
    assert "Travel" not in seed_names
    assert [c["name"] for c in get_category_breakdown(empty_user_id)] == ["Travel"]
