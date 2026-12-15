import os
import sqlite3
from datetime import datetime

from flask import Flask, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from database.db import (
    create_user,
    get_db,
    get_expense_summary,
    get_recent_expenses,
    get_user_by_email,
    get_user_by_id,
    init_db,
    seed_db,
)

app = Flask(__name__)

# Flask signs the session cookie with this key; without it, sessions can't be
# used at all, and anyone who knows it can forge a login. The fallback exists
# only so `python app.py` works locally — production must set SECRET_KEY.
app.secret_key = os.environ.get("SECRET_KEY", "dev-only-insecure-key-change-me")

# Create the schema and demo data before the first request; both calls are
# idempotent, so restarts (and the debug reloader's double import) are safe.
with app.app_context():
    init_db()
    seed_db()


@app.template_filter("inr")
def format_inr(value):
    # One place for money formatting, so every page shows rupees the same way.
    return f"₹{value:,.2f}"


# ------------------------------------------------------------------ #
# Routes                                                              #
# ------------------------------------------------------------------ #

@app.route("/")
def landing():
    # The marketing page is for visitors; a signed-in user's home is their profile.
    if session.get("user_id"):
        return redirect(url_for("profile"))
    return render_template("landing.html")


def _validate_registration(name, email, password):
    """Return an error message for the first invalid field, or None if all valid."""
    if not name or not email or not password:
        return "All fields are required."
    local, _, domain = email.partition("@")
    if email.count("@") != 1 or not local or not domain:
        return "Please enter a valid email address."
    if len(password) < 8:
        return "Password must be at least 8 characters."
    return None


@app.route("/register", methods=["GET", "POST"])
def register():
    # Already signed in, so there's no account to create; send them home instead.
    if session.get("user_id"):
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("register.html")

    # Normalise before validating so " A@x.com" and "a@x.com" are one account.
    # The password is left untouched: spaces in it are the user's choice.
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    error = _validate_registration(name, email, password)
    if error is None:
        try:
            create_user(name, email, password)
        except sqlite3.IntegrityError:
            error = "An account with that email already exists."

    if error:
        return render_template(
            "register.html", error=error, name=name, email=email
        ), 400

    # Post/Redirect/Get: a refresh on the next page won't resubmit the form.
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    # A stale session for a deleted user is safe here: /profile clears it and
    # sends them back to /login, which then shows the form, so there's no loop.
    if session.get("user_id"):
        return redirect(url_for("profile"))

    if request.method == "GET":
        return render_template("login.html")

    # Same normalisation as registration, so emails match how they were stored.
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    if not email or not password:
        return render_template(
            "login.html", error="Please enter your email and password.", email=email
        ), 400

    user = get_user_by_email(email)
    # One message for both "no such email" and "wrong password", so the form
    # can't be used to discover which emails have accounts.
    if user is None or not check_password_hash(user["password_hash"], password):
        return render_template(
            "login.html", error="Invalid email or password.", email=email
        ), 401

    # Clear first so nothing from an earlier session carries into this login.
    session.clear()
    session["user_id"] = user["id"]
    session["user_name"] = user["name"]
    return redirect(url_for("profile"))


@app.route("/terms")
def terms():
    return render_template("terms.html")


@app.route("/privacy")
def privacy():
    return render_template("privacy.html")


# ------------------------------------------------------------------ #
# Placeholder routes — students will implement these                  #
# ------------------------------------------------------------------ #

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("landing"))


@app.route("/profile")
def profile():
    user_id = session.get("user_id")
    if user_id is None:
        return redirect(url_for("login"))

    # The session can outlive the account (e.g. the row was deleted), so a
    # missing user is treated as signed out rather than allowed to 500.
    user = get_user_by_id(user_id)
    if user is None:
        session.clear()
        return redirect(url_for("login"))

    member_since = datetime.strptime(
        user["created_at"], "%Y-%m-%d %H:%M:%S"
    ).strftime("%B %Y")

    return render_template(
        "profile.html",
        user=user,
        member_since=member_since,
        summary=get_expense_summary(user_id),
        expenses=get_recent_expenses(user_id),
    )


@app.route("/expenses/add")
def add_expense():
    return "Add expense — coming in Step 7"


@app.route("/expenses/<int:id>/edit")
def edit_expense(id):
    return "Edit expense — coming in Step 8"


@app.route("/expenses/<int:id>/delete")
def delete_expense(id):
    return "Delete expense — coming in Step 9"


if __name__ == "__main__":
    app.run(debug=True, port=5001)
