from datetime import date

from database.db import create_user, get_db
from database.queries import get_recent_transactions

EXPECTED_KEYS = {"date", "description", "category", "amount"}


def test_seed_user_gets_all_expenses_newest_first(seed_user_id):
    transactions = get_recent_transactions(seed_user_id)

    assert len(transactions) == 8
    dates = [t["date"] for t in transactions]
    assert dates == sorted(dates, reverse=True)
    # Seed data's latest expense is on day 15 of the current month.
    assert transactions[0]["date"] == date.today().replace(day=15).isoformat()
    assert transactions[0]["description"] == "Lunch with friends"
    assert transactions[-1]["description"] == "Groceries"


def test_each_transaction_has_exactly_the_expected_keys(seed_user_id):
    for transaction in get_recent_transactions(seed_user_id):
        assert isinstance(transaction, dict)
        assert set(transaction) == EXPECTED_KEYS


def test_limit_is_respected(seed_user_id):
    transactions = get_recent_transactions(seed_user_id, limit=3)

    assert len(transactions) == 3
    assert [t["description"] for t in transactions] == [
        "Lunch with friends",
        None,
        "T-shirt",
    ]


def test_same_date_tie_goes_to_most_recently_entered(seed_user_id):
    latest = date.today().replace(day=15).isoformat()
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (seed_user_id, 60.0, "Food", latest, "Evening snack"),
        )
        conn.commit()
    finally:
        conn.close()

    transactions = get_recent_transactions(seed_user_id, limit=2)

    assert [t["description"] for t in transactions] == [
        "Evening snack",
        "Lunch with friends",
    ]


def test_user_with_no_expenses_gets_empty_list(empty_user_id):
    assert get_recent_transactions(empty_user_id) == []


def test_other_users_expenses_are_never_returned(seed_user_id):
    other_id = create_user("Other User", "other@spendly.com", "password123")
    conn = get_db()
    try:
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, date, description) "
            "VALUES (?, ?, ?, ?, ?)",
            (other_id, 999.0, "Shopping", date.today().isoformat(), "Other's purchase"),
        )
        conn.commit()
    finally:
        conn.close()

    seed_transactions = get_recent_transactions(seed_user_id)
    other_transactions = get_recent_transactions(other_id)

    assert len(seed_transactions) == 8
    assert all(t["description"] != "Other's purchase" for t in seed_transactions)
    assert other_transactions == [
        {
            "date": date.today().isoformat(),
            "description": "Other's purchase",
            "category": "Shopping",
            "amount": 999.0,
        }
    ]
