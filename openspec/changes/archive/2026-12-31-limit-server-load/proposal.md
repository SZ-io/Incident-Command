# Proposal

## Why

Review 1 left three findings open (issue #30). About 55 requests at once with a slow database stop the whole server for 30 seconds, one huge request can fill its memory without a login, and no automated test runs on Postgres, the database of the real game. They must be fixed before live AI (#23 to #25) adds slow calls and before the deployment (#31).

## What Changes

- **Requests at once:** at most 15 requests use the database at the same time. Others wait up to 5 seconds and then get a 503 that says when to try again. The page files and `/health` always answer.
- **Clients that never read their answer** can no longer block the others. This second way to stop the server was found while planning.
- **Huge requests:** at most 16 KB, or 300 KB for a picture upload. Anything larger gets a 413 before any route runs, also without a declared length.
- **Two answers change:** a picture over 300 KB sent without a login gets 413 instead of 401, and so does a login of more than 16 KB.
- **Browser messages:** a picture that the server finds too large gets its own message, and a login that is too large is shown as a wrong username or password.
- **Postgres 18 in CI:** one script runs the database tests on a throwaway Postgres, the same way in CI and locally. SQLite stays the default of `uv run pytest`. A safety rule stops the tests if they are pointed at anything but a local test database.
- **Tests on Postgres:** two purchases at the same moment, and two saves of the same run at the same moment.

Out of scope: a limit on login attempts, live AI, deployment, and findings of review 2. #30 stays open for the rest, so the PR says "Part of #30".

## Capabilities

### New Capabilities

- `server-limits`: what the server does with more requests than it can handle at once, and with requests that are too large.

### Modified Capabilities

- `profile`: in "Checking an upload on the server", size is checked before the login, and the page has a message for a picture that is too large.
- `runs`: in "The saved record decides", two saves of one run at the same moment leave one record, on Postgres and on SQLite.
- `accounts`: in "Login and registration messages", a login that is too large still shows "Wrong username or password."

## Impact

- App code: new `app/api/limits.py`; small changes in `app/api` (`__init__.py`, `accounts.py`, `pictures.py`, `profile.py`), `app/db` (`__init__.py`, `engine.py`), `app/main.py` and `app/web/static/app.js`.
- API: the new answers 503 and 413 above. No route, field or database table changes, and there is no migration.
- Tests and CI: new `scripts/test_postgres.sh`, a fourth CI job, changes in `tests/conftest.py`, `tests/helpers.py` and a few tests, and new test files.
- Dependencies: none added. Docker is needed only for the Postgres tests.
- Docs: a new ADR 0012, ADR 0002, `SECURITY.md`, `docs/architecture.md`, `docs/how-it-works.md`, `docs/bug-report.md`, `docs/roadmap.md` and `CLAUDE.md`.
