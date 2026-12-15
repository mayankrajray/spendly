# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

**Spendly** — a Flask + SQLite personal expense tracker (amounts in rupees), built as a step-by-step
teaching project. Much of the app is intentionally unimplemented: stub routes and files are marked
with the step that fills them in (e.g. `"coming in Step 7"`, "Students will write this file in Step 1").
Implement only the step being asked for; don't fill in later steps' stubs unprompted.

Note: `D:\Downloads\CLAUDE.md` (a parent directory) describes an unrelated project ("Break the Bot")
and is loaded only because of the folder layout. Its architecture rules (hexagonal layers, Docker,
ADRs, etc.) do not describe this repo.

## Commands

A virtualenv is gitignored but present locally at `venv/` (Python 3.12, `bin/` layout even on Windows).

```bash
venv/bin/python -m pip install -r requirements.txt   # install deps
venv/bin/python app.py                              # run dev server at http://localhost:5001 (debug on)
venv/bin/python -m pytest                           # run tests (pytest + pytest-flask)
venv/bin/python -m pytest tests/test_x.py::test_name  # run a single test
```

There are no tests yet, no linter config, and no build step. pytest-flask expects an `app`
fixture in a `conftest.py` when tests are added.

## Architecture

- `app.py` — the whole web layer: a single module-level `app = Flask(__name__)` with all routes.
  No blueprints or app factory. Routes are split into implemented pages (`/`, `/register`, `/login`,
  `/terms`, `/privacy`) and placeholder routes returning strings (`/logout`, `/profile`,
  `/expenses/add`, `/expenses/<id>/edit`, `/expenses/<id>/delete`).
- `database/db.py` — currently only a comment specifying its intended contract: `get_db()` (SQLite
  connection with `row_factory` and foreign keys enabled), `init_db()` (`CREATE TABLE IF NOT EXISTS`),
  `seed_db()` (sample data). The DB file `expense_tracker.db` is gitignored.
- `templates/` — Jinja; every page extends `base.html` (navbar, footer, `main.js`) and may fill
  `title`, `head`, `content`, `scripts` blocks. Use `url_for(...)` for links.
- `login.html` / `register.html` forms already `POST` to `/login` and `/register`, but those routes
  are GET-only for now — submitting returns 405 until the auth steps add POST handling.
- `static/css/style.css` holds the shared design tokens (CSS variables in `:root`: `--ink*`, `--paper*`,
  `--accent*`, radii, fonts DM Serif Display / DM Sans) and global components. Page-specific styles
  and scripts live in their own files (`landing.css`, `landing.js`) included via the `head`/`scripts`
  blocks. Reuse the existing variables rather than hard-coding colors.
- Frontend JS is plain vanilla (no framework, no bundler); `landing.js` uses a native `<dialog>` for
  the YouTube modal and unloads the iframe `src` on close to stop playback.

## Conventions

- Commit messages are prefixed with the area, e.g. `landing: add privacy policy page and route`.
- Keep comments explaining *why* (see `landing.js` for the house style).
