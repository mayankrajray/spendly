"""Read-only query helpers for the profile page.

Kept free of Flask imports so they can be unit-tested without a request
context, and each helper opens and closes its own connection so callers never
have to manage one.
"""

from datetime import datetime

from database.db import get_db


def get_user_by_id(user_id):
    conn = get_db()
    try:
        # Deliberately omits password_hash: this feeds page rendering, and the
        # hash should never be within reach of a template.
        row = conn.execute(
            "SELECT name, email, created_at FROM users WHERE id = ?",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()

    if row is None:
        return None

    # created_at is SQLite's datetime('now') text; format it here so templates
    # receive display-ready data and never parse dates themselves.
    member_since = datetime.strptime(
        row["created_at"], "%Y-%m-%d %H:%M:%S"
    ).strftime("%B %Y")
    return {"name": row["name"], "email": row["email"], "member_since": member_since}


def get_category_breakdown(user_id):
    conn = get_db()
    try:
        # The name tie-break keeps the order stable when two categories have
        # the same total, instead of depending on SQLite's row order.
        rows = conn.execute(
            "SELECT category, SUM(amount) AS amount FROM expenses "
            "WHERE user_id = ? GROUP BY category "
            "ORDER BY amount DESC, category ASC",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()

    # No expenses means no total to divide by; an empty list lets the template
    # show its empty state.
    if not rows:
        return []

    total = sum(row["amount"] for row in rows)
    breakdown = [
        {
            "name": row["category"],
            "amount": row["amount"],
            "pct": round(row["amount"] * 100 / total),
        }
        for row in rows
    ]

    # Rounding each share independently can leave the column summing to 99 or
    # 101. Giving the difference to the largest category (first, given the
    # ORDER BY) makes the bars add up to 100, and a point either way is the
    # smallest relative change there.
    breakdown[0]["pct"] += 100 - sum(item["pct"] for item in breakdown)
    return breakdown


def get_summary_stats(user_id):
    conn = get_db()
    try:
        # COALESCE so a user with no expenses gets 0 rather than None, and the
        # template never has to special-case the total.
        totals = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) AS total_spent, "
            "COUNT(*) AS transaction_count "
            "FROM expenses WHERE user_id = ?",
            (user_id,),
        ).fetchone()
        # The category tie-break keeps the answer stable when two categories
        # have the same total, instead of depending on SQLite's row order.
        top = conn.execute(
            "SELECT category FROM expenses WHERE user_id = ? "
            "GROUP BY category ORDER BY SUM(amount) DESC, category ASC LIMIT 1",
            (user_id,),
        ).fetchone()
    finally:
        conn.close()

    return {
        "total_spent": totals["total_spent"],
        "transaction_count": totals["transaction_count"],
        # An em dash rather than None, so the display value lives here and the
        # template can print it as-is.
        "top_category": top["category"] if top else "—",
    }


def get_recent_transactions(user_id, limit=10):
    conn = get_db()
    try:
        # Several expenses can share a date; id breaks the tie so the most
        # recently entered one comes first. LIMIT is bound as a parameter like
        # everything else so no value is ever formatted into the SQL string.
        rows = conn.execute(
            "SELECT date, description, category, amount FROM expenses "
            "WHERE user_id = ? ORDER BY date DESC, id DESC LIMIT ?",
            (user_id, limit),
        ).fetchall()
    finally:
        conn.close()

    # Plain dicts rather than sqlite3.Row so callers get a stable, explicit
    # shape that doesn't depend on a live cursor or on column order.
    return [
        {
            "date": row["date"],
            "description": row["description"],
            "category": row["category"],
            "amount": row["amount"],
        }
        for row in rows
    ]
