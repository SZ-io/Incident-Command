# Tasks

Read design.md first: it holds the tested code, the numbers and the reasons. Work on `fix/server-limits`, which already has this change, not committed. Temporary scripts and databases stay outside the repo. Never start the app or a migration without `DATABASE_URL` set to a temporary database, because `.env` points to the real one. Commit or push only when the user asks.

## 1. Tests on Postgres

- [x] 1.1 Add `postgres_server()` to `tests/helpers.py` and its tests in a new `tests/test_postgres_guard.py`; verify that every bad address in design decision 3 is refused, that the good one is accepted, and that no message contains the address
- [x] 1.2 Change `tests/conftest.py` as in the design: the `PG*` variables, the choice of tests, the marker `sqlite_only` and a new database for each test; verify that `uv run pytest` still passes on SQLite without Docker, and that a Neon-like `TEST_POSTGRES_URL` stops pytest with exit code 4 before any test
- [x] 1.3 Add `scripts/test_postgres.sh`; verify that it runs on Postgres 18, that only the five tests of the design fail, and that no container is left, also after a failed test and after Ctrl+C
- [x] 1.4 Change those five tests as in the design; verify that they pass on SQLite, and that the script passes with only `test_username_index_is_the_same_in_sqlite` left out as SQLite only
- [x] 1.5 Add the race of two last choices to `tests/test_saved_runs.py`; verify that it passes on both databases, and that it fails on both when `save_run()` does not handle the duplicate for a moment
- [x] 1.6 Verify that the purchase tests of the same moment fail on Postgres when `lock_user()` is taken out of `buy()` for a moment, and pass again after
- [x] 1.7 Add the job `postgres` to `.github/workflows/ci.yml`; verify that its actions have the same commit hashes as the other jobs, that it uses no secret, and that its commands work locally

## 2. Limit on database use

- [x] 2.1 Save the "before" output of `repro.py` from the design, all three modes; verify that it shows the 500s after 30 seconds, the blocked store and the memory growth
- [x] 2.2 Add `tests/test_limits.py` with the test of 70 requests; verify that it fails without the fix
- [x] 2.3 Add the database part of `app/api/limits.py`, the pool settings in `app/db/engine.py`, and the changes in `app/api` and `app/main.py`; verify that the test of 2.2 passes on both databases, and that all other tests still pass
- [x] 2.4 Add the tests for the 503, for the page files and `/health` with all places taken, and for the place that is free before the answer; verify that the last one fails without `scope="function"`, and that each scenario of the first three requirements in `server-limits` has a test or a check in group 5

## 3. Body limits

- [x] 3.1 Add `BodyLimit` to `app/api/limits.py` and to `app/main.py`, and remove `upload_body()` and the old size check; verify that a normal upload still works
- [x] 3.2 Add the tests of the body borders, the false lengths and the input that is never repeated; verify that each scenario of "Largest request" and "Answer to a request that is too large" has a test or a check in group 5
- [x] 3.3 Change the existing tests that the design lists; verify that `uv run pytest` passes
- [x] 3.4 In `app/web/static/app.js`, add the message for a picture that is too large, and treat a 413 at login as a wrong login; verify with `tests/test_web.py`, and in the browser in 5.3

## 4. Docs

- [x] 4.1 Write `docs/adr/0012-limits-on-requests.md` with the two limits, the rejected options, and the rule "no AI call while holding a database place, a thread or a run's lock", and add it to `docs/adr/README.md`; verify that its numbers match design.md
- [x] 4.2 Update ADR 0002 and its line in `docs/adr/README.md`: the database tests also run on Postgres 18, and how to check Neon's version; verify that no current doc still says that tests run on SQLite only
- [x] 4.3 Update "Server load" and "Uploaded pictures" in `SECURITY.md`; verify that both old limits are gone and the three open points of the design are listed
- [x] 4.4 Update `docs/architecture.md` (packages, the way of a request, the pool) and `docs/how-it-works.md` (503 and 413 in the tables, the order of the checks, one example of each); verify every text and number against the code
- [x] 4.5 Add the fixed findings to `docs/bug-report.md`, the silent readers too, each with its test; verify that the named tests exist
- [x] 4.6 Update `docs/roadmap.md` and the status, commands, layout and AI rule in `CLAUDE.md`; verify that #30 is still open with only its first part done, and that `docs/verification/M2-accounts-and-data.md` is unchanged

## 5. Before and after

Use a temporary database for each step, and stop only the servers you started.

- [x] 5.1 Run `repro.py many` and `repro.py silent`; verify against the "after" column of the design and the output of 2.1
- [x] 5.2 Run `repro.py huge`; verify two answers 413 and a memory growth of less than 20 MB
- [x] 5.3 In a real browser, at about 1280 and 375 pixels wide, bring up the 503 on the story list, a choice, the store, a purchase and the login, and the 413 on an upload and a login, as the design describes; verify the texts against the specs, that "Try again" works afterwards, and that no choice or purchase was counted
- [x] 5.4 Play one full run and one upload in the browser without any limit reached; verify score, My runs and the picture
- [x] 5.5 Delete the temporary files; verify that `git status` shows no other new file from the checks

## 6. Full check

- [x] 6.1 Once at the end, run `uv run pytest`, `sh scripts/test_postgres.sh`, `uv run ruff check .`, `uv run ruff format --check .`, `openspec validate limit-server-load --strict` and `openspec validate --specs --strict`; verify that all pass
- [x] 6.2 Stage the changed files and run `uv run pre-commit run gitleaks`, which scans only staged changes; verify that it finds nothing

## Workflow follow-up

- Archive the change after the user's approval, so the deltas reach `openspec/specs`, then run `openspec validate --specs --strict`.
- The PR says "Part of #30", never "Closes #30".
- After the push, check that the new CI job passes, and note how long it takes.
