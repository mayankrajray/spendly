from datetime import UTC, datetime

from database.queries import get_user_by_id


def test_get_user_by_id_returns_display_fields(seed_user_id):
    user = get_user_by_id(seed_user_id)

    assert user["name"] == "Demo User"
    assert user["email"] == "demo@spendly.com"
    # The seed user was created moments ago, so "member since" is this month
    # (SQLite stores created_at in UTC, so compare against UTC now).
    assert user["member_since"] == datetime.now(UTC).strftime("%B %Y")


def test_get_user_by_id_unknown_id_returns_none(app):
    assert get_user_by_id(999_999) is None
