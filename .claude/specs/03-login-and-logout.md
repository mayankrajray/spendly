# Spec: Login and Logout

## Overview
Make the existing "Sign in" form work and give the `/logout` placeholder a real
implementation. Today `login.html` posts to `/login`, but the route only accepts GET, so
submitting returns 405. This step adds POST handling. It looks up the user by email,
checks the password against the stored werkzeug hash, and on success stores the user's
id and name in Flask's signed session cookie. `/logout` clears that session. The navbar
in `base.html` changes based on whether someone is signed in. This step comes straight
after Registration (Step 2) because accounts now exist but nobody can use them yet. The
profile page and protecting routes behind a login check belong to Step 4 and later, so
they are not part of this step.

## Depends on
- Step 1: Database setup (`users` table, `get_db()`).
- Step 2: Registration (`create_user()`, lowercased emails, werkzeug-hashed passwords).

## Routes
- `GET /login`: render the sign-in form (already exists; unchanged behaviour). Public.
- `POST /login`: check the credentials. On success, start a session and redirect to
  `/profile`. On failure, re-render the form with an error. Public.
- `GET /logout`: clear the session and redirect to `/` (replaces the placeholder string).
  Public; it is safe to call when nobody is signed in.

`/login` is served by one view function using `methods=["GET", "POST"]`, matching
`/register`.

## Database changes
No database changes. The `users` table already has `id`, `name`, `email` and
`password_hash`.

One new read helper is added to `database/db.py` so that SQL stays in the data layer:

- `get_user_by_email(email)` runs `SELECT id, name, email, password_hash FROM users
  WHERE email = ?` with a parameterised query and returns the `sqlite3.Row`, or `None`
  if there is no match. The connection is closed in a `finally` block, matching the
  existing helpers. Password checking stays in `app.py`; the helper only fetches.

## Templates
- **Create:** none
- **Modify:** `templates/login.html`
  - Change `action="/login"` to `action="{{ url_for('login') }}"`.
  - Refill the email input after a failed submit (`value="{{ email or '' }}"`). Never
    refill the password.
  - The existing `{% if error %}` / `.auth-error` block shows errors. No CSS changes are
    needed.
- **Modify:** `templates/base.html`
  - In `.nav-links`, use `{% if session.get('user_id') %}` to choose the links.
    - Signed in: show the user's name (from `session['user_name']`) linking to
      `url_for('profile')`, and a "Sign out" link to `url_for('logout')` with class
      `nav-cta`.
    - Signed out: keep the current "Sign in" and "Get started" links unchanged.
  - Reuse the existing `.nav-links` / `.nav-cta` styles. Don't add new CSS.

## Files to change
- `app.py`
  - Set `app.secret_key` right after `app = Flask(__name__)`. Read it from the
    `SECRET_KEY` environment variable, and fall back to a clearly labelled dev-only
    string so `python app.py` still works locally. Sessions can't be signed without a
    secret key.
  - Let `/login` accept GET and POST, and add the credential check and the redirect.
  - Replace the `/logout` placeholder body.
  - Import `session` from Flask, `check_password_hash` from `werkzeug.security`,
    `get_user_by_email` from `database.db`, and `os` for the environment variable.
- `database/db.py`: add `get_user_by_email()`.
- `templates/login.html`: the changes listed above.
- `templates/base.html`: the navbar change listed above.

## Files to create
- `.claude/specs/03-login-and-logout.md` (this file)

## New dependencies
No new dependencies. Flask sessions and `werkzeug.security.check_password_hash` come with
the packages already pinned in `requirements.txt`. Don't add `flask_login`.

## Rules for implementation
- No SQLAlchemy or ORMs
- Parameterised queries only, with no string formatting in SQL
- Passwords hashed with werkzeug: check them with `check_password_hash`, and never
  compare plain text, store the password, or log it
- Use CSS variables and never hardcode hex values
- All templates extend `base.html`
- Normalise the email exactly as registration does (`strip()` then `lower()`) before the
  lookup. Leave the password untouched.
- Server-side checks, in this order. The first failure is shown as `error`:
  1. Email and password are both present: "Please enter your email and password."
  2. A user with that email exists **and** `check_password_hash` succeeds. Otherwise show
     one generic message, "Invalid email or password." Never say which part was wrong,
     so the form can't be used to find out which emails have accounts.
- When a check fails, re-render `login.html` with status **401** for wrong credentials and
  **400** for missing fields, and pass `error` and `email` back to the template.
- On success, call `session.clear()` before setting `session["user_id"]` and
  `session["user_name"]`, so no data from an earlier session carries over. Then
  `redirect(url_for("profile"))` (Post/Redirect/Get). Store only the id and name in the
  session, never the hash or the email.
- `/logout` calls `session.clear()` and then `redirect(url_for("landing"))`.
- Don't hardcode a real secret. The fallback must be obviously dev-only, with a comment
  explaining that production must set `SECRET_KEY`.
- Don't add a `login_required` decorator, a `next` redirect parameter, "remember me",
  or flash messages. Don't implement `/profile`. Those belong to later steps.
- Don't touch `/register` or the placeholder routes for Steps 4–9.

## Definition of done
- [ ] `python app.py` starts with no errors
- [ ] `GET /login` shows the form as before
- [ ] Signing in as `demo@spendly.com` / `demo123` redirects to `/profile` (still the
      Step 4 placeholder text) and no longer returns 405
- [ ] After signing in, the navbar shows "Demo User" and "Sign out" instead of
      "Sign in" / "Get started", on every page (e.g. `/`, `/terms`)
- [ ] A browser cookie named `session` is set after signing in
- [ ] Signing in with ` DEMO@Spendly.com ` (different case, surrounding spaces) also works
- [ ] A user created through `/register` in Step 2 can sign in with their password
- [ ] A wrong password shows "Invalid email or password." with HTTP 401
- [ ] An email with no account shows the same "Invalid email or password." message with
      HTTP 401
- [ ] Submitting with an empty field (remove `required` in devtools, or use `curl`) shows
      "Please enter your email and password." with HTTP 400
- [ ] After a failed submit, the email field stays filled and the password field is empty
- [ ] Clicking "Sign out" redirects to `/` and the navbar shows "Sign in" / "Get started"
      again
- [ ] Visiting `/logout` while already signed out redirects to `/` without an error
- [ ] Restarting the server with `SECRET_KEY` set to a different value signs the user out
      (the old cookie no longer validates)
