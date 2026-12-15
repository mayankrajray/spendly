# Spec: Registration

## Overview
Make the existing "Create account" form work. Today `register.html` posts to `/register`,
but the route only accepts GET, so submitting returns 405. This step adds POST handling.
It validates the name, email and password, stores a new row in `users` with a
werkzeug-hashed password, and sends the user to the sign-in page. Registration comes
before login (Step 3) because a user has to exist before anyone can sign in. This step
does **not** log the user in or create a session. That is Step 3's job.

## Depends on
- Step 1 — Database setup (`users` table, `get_db()`, `init_db()`).

## Routes
- `GET /register` — render the registration form (already exists; unchanged behaviour) — public
- `POST /register` — validate input, create the user, redirect to `/login` on success;
  re-render the form with an error on failure — public

Both are served by the same view function using `methods=["GET", "POST"]`.

## Database changes
No database changes. The `users` table in `database/db.py` already has everything this
step needs: `name`, `email` (UNIQUE NOT NULL), `password_hash` and `created_at`.

One new helper is added to `database/db.py` so that SQL stays in the data layer rather
than in `app.py`:

- `create_user(name, email, password)` hashes the password with
  `generate_password_hash`, inserts the row with a parameterised query, commits and
  returns the new user id. A duplicate email is left to raise `sqlite3.IntegrityError`
  from the UNIQUE constraint, and the route turns that into a friendly error. The
  connection is closed in a `finally` block, matching `init_db()` and `seed_db()`.

## Templates
- **Create:** none
- **Modify:** `templates/register.html`
  - Refill the `name` and `email` inputs after a failed submit
    (`value="{{ name or '' }}"`, `value="{{ email or '' }}"`) so the user doesn't have to
    retype them. Never refill the password.
  - Add `minlength="8"` to the password input to match the "Min. 8 characters"
    placeholder. This is a browser-side hint only; the server still checks it.
  - Change `action="/register"` to `action="{{ url_for('register') }}"`, as CLAUDE.md
    asks.
  - The existing `{% if error %}` / `.auth-error` block shows errors. No CSS changes are
    needed.

## Files to change
- `app.py`: let `/register` accept GET and POST, and add validation and the redirect.
  Import `request`, `redirect` and `url_for` from Flask, `sqlite3` for `IntegrityError`,
  and `create_user` from `database.db`.
- `database/db.py`: add `create_user()`.
- `templates/register.html`: the changes listed above.

## Files to create
- `.claude/specs/02-registration.md` (this file)

## New dependencies
No new dependencies. Flask and werkzeug are already pinned in `requirements.txt`.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only, with no string formatting in SQL
- Hash passwords with werkzeug (`generate_password_hash`) and never store or log the
  plain-text password
- Use CSS variables and never hardcode hex values
- All templates extend `base.html`
- Normalise input before validating and storing it: `strip()` the name and email, and
  `lower()` the email, so `A@x.com` and `a@x.com ` count as the same account.
- Server-side validation, checked in this order. The first failure is shown as `error`:
  1. Name, email and password are all present after stripping: "All fields are required."
  2. The email contains exactly one `@` with something on both sides:
     "Please enter a valid email address."
  3. The password is at least 8 characters: "Password must be at least 8 characters."
- Catch only `sqlite3.IntegrityError` on a duplicate email and show "An account with that
  email already exists." Don't use a bare `except`.
- When validation fails, re-render `register.html` with status **400** and pass
  `error`, `name` and `email` back to the template.
- On success, `redirect(url_for("login"))` using Post/Redirect/Get, so refreshing the
  next page doesn't resubmit the form.
- Don't add sessions, `flask_login`, `secret_key` or flash messages. Those belong to
  Step 3.
- Don't touch the placeholder routes for Steps 3–9.

## Definition of done
- [ ] `python app.py` starts with no errors
- [ ] `GET /register` shows the form as before
- [ ] Submitting valid details (e.g. `Test User` / `test@example.com` / `password123`)
      redirects to `/login` and no longer returns 405
- [ ] The new row is in `users` with a werkzeug hash (starting `scrypt:` or `pbkdf2:`) in
      `password_hash`, not the plain-text password
- [ ] Registering `test@example.com` again shows "An account with that email already
      exists." and adds no second row
- [ ] Registering ` TEST@Example.com ` (different case, surrounding spaces) also counts as
      a duplicate
- [ ] A password of 7 characters shows "Password must be at least 8 characters." (test by
      removing `minlength` in devtools, or with `curl`)
- [ ] An email with no `@`, or a whitespace-only name, shows the right error
- [ ] After any failed submit, the name and email fields stay filled and the password
      field is empty
- [ ] Failed submits return HTTP 400 (check in devtools Network tab or with `curl -i`)
- [ ] The demo user `demo@spendly.com` still exists and wasn't changed
