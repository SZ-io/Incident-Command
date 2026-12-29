# Tasks

Read design.md first: it has the exact words, the order of each step, the tables and the function list. Work on `feat/saved-runs`. The order was chosen by the project owner, so most tests come after the server code. From task 2.3 until task 4.1, tests in `tests/test_api.py` that finish a run fail, because they have no database.

This is a big build. It can be split into two sessions at the stopping point after group 4.

## 1. Database and migration

- [x] 1.1 Add `story_id` and its rule to `Run` in `app/db/models.py`, and write migration `0003` with the check for old offline rows; verify on a new SQLite file outside the repo that `upgrade head`, `downgrade 0002` and `upgrade head` work, that `alembic check` finds nothing, and that `upgrade head --sql` with a Postgres URL prints the new column and rule
- [x] 1.2 In `tests/test_db.py`, give `make_run` a story ID, and test the rule in both directions, that the older rules still work after the migration, and that an old offline row stops the upgrade with nothing changed and a second upgrade works once the row is deleted; verify that `uv run pytest tests/test_db.py` passes
- [x] 1.3 Add `app/db/runs.py` with `save_run`, `list_runs`, `find_run` and `SaveFailed`, and export them; verify with tests in `tests/test_db.py`: a new record, the same ID twice returns the first path and keeps the first finish time, an unknown user raises `SaveFailed` and the session still works, newest first with a fixed order for equal times, and no answer for another user
- [x] 1.4 Add the 10-second connection timeout for Postgres in `make_engine`; verify with a test that reads the connection arguments without connecting, and that SQLite does not get the setting

## 2. Run locks and saving

- [x] 2.1 Give each run its own lock in `app/api/store.py`; verify that the store tests in `tests/test_api.py` pass unchanged
- [x] 2.2 Add `save_finished` in `app/api/saved.py`; verify in a Python shell with a scratch database that path A, A, C writes the record of the worked example
- [x] 2.3 Save in `make_choice` in the order of design.md, with 503 for `SaveFailed` and 409 when the record has another option; verify with `curl` on a real server that a full run writes exactly one row

## 3. Routes

- [x] 3.1 Let `story.id`, `story.title` and `result.debrief` be null in `schemas.py`, move the lessons into their own function, and add `saved_view` and `saved_summary`; verify that the answer of a run in memory has not changed
- [x] 3.2 Let `read_run` use the record in the order of design.md, and let `make_choice` answer 409 for a run that only has a record; verify with `curl` that a finished run can be read after a restart
- [x] 3.3 Add `GET /api/runs`; verify with `curl` that it gives newest first, `[]` for a new user and 401 without a token, and that `/docs` lists every status of the three routes

## 4. Server tests

- [x] 4.1 Give the tests in `tests/test_api.py` a database with the user of ID 7, and move the login helpers from `tests/test_auth.py` to `tests/helpers.py`; verify that both files pass and that no old assertion was weakened
- [x] 4.2 In a new `tests/test_saved_runs.py`, test **Check 5**: one record with every field and the time in UTC; the last choice twice, one after the other and at the same moment; verify that each test fails when the save is taken out, then undo that
- [x] 4.3 Test **Check 6**: Dana and Omer each have finished runs and see only their own; Omer with no runs gets `[]`; Dana's run gives Omer the same 404 as an unknown ID for reading and choosing, before and after a restart; the list without login gives 401
- [x] 4.4 Test **Check 10**: without an API key, the run is saved with mode offline and its story ID
- [x] 4.5 Test the failures: a save that fails gives 503, no record and Turn 3, and a second try works; a record that the server did not notice, with a read, the same option and another option; verify that one record is left in each case
- [x] 4.6 Test the locks with a save that waits on an event: Omer's choice finishes first, a read of Dana's run shows Turn 3, and a second third choice for it gets 409; verify that the first of these fails with one shared lock, then undo that
- [x] 4.7 Test a finished run after a restart: the same answer, and 409 for a choice. Then test a story with other effects, a removed story, a story with only new words, and a live record made by hand
- [x] 4.8 Test that every story ID has at most 64 characters
- [x] 4.9 Verify that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-saved-runs --strict` all pass, and write down the number of tests next to the old number (414, before: 379)

> **Stopping point.** Everything passes, the server part is complete, and the browser game works as before, now with saving. If the build is split, stop here: report the results, ask the project owner whether to commit, and continue with group 5 in a new session. Do not merge yet, because the old debrief cannot show a run without lessons.

## 5. Browser pages

- [x] 5.1 Add `listRuns` to `api.js`, and `go`, `loadPage` and the `hashchange` listener to `app.js`, with the rules under "Addresses" in design.md; verify that the game, a refresh and "Try again" work as before at `/`
- [x] 5.2 Add "My runs" to the account row; verify that it is on every screen of a logged-in player, disabled on the loading screen and during a choice, and that a 20-character name fits at 360px without sideways scrolling
- [x] 5.3 Add `myRuns` and `openRuns` with the styles; verify every word and both layouts against design.md, at 1280px and 360px, with the empty list and an error
- [x] 5.4 Add `savedRun`, `unavailable` and `openSaved`, and the line for missing lessons in both debriefs; verify every word against design.md, and that opening a run leaves the run in progress in `sessionStorage` unchanged
- [x] 5.5 Return to the page of the address after a login, and remove the hash on logout; verify with Dana and Omer on one tab
- [x] 5.6 Verify that `uv run pytest tests/test_web.py` passes with no change to the security header test

## 6. Chrome checks on a real server

Use a new SQLite file outside the repo through `DATABASE_URL`, run the migration, and commit nothing from it. Write down the real results for the PR. Stop only the server you started.

- **Failed save:** run `BEGIN IMMEDIATE;` in `sqlite3` on that file and keep it open. Reads work, and the third choice fails after about 5 seconds. `ROLLBACK;` ends it. If it ends within 5 seconds, the save is only slow.
- **Lost reply or slow server:** `kill -STOP <pid>` and `kill -CONT <pid>`.
- **Ended login:** `UPDATE tokens SET expires_at = '2020-01-01 00:00:00.000000'`.
- **Unnoticed save, or a live run:** insert a row by hand. SQLite keeps the ID as 32 hex characters without dashes.
- **Changed or removed story:** change the story file for a moment, restart, and undo it. Verify with `git status` that nothing is left.

- [x] 6.1 Play the worked example of design.md with a real restart; verify all six steps at 1280px, and again at 360px with new usernames
- [x] 6.2 Verify a refresh on the debrief, on My runs and on an opened run, each also after a restart; the debrief keeps +10, +45 and +20
- [x] 6.3 From Turn 2, open My runs and an old run, and return once with the buttons and once with Back; verify the same turn, movement and "You chose" line. Then verify Forward, "My runs" pressed on My runs, and an unknown hash
- [x] 6.4 Press Back during a slow choice and during the loading screen; verify that the choice or the start counts once, and that the page of the address is shown after the reply
- [x] 6.5 Verify a failed save, a slow save, a lost reply and an unnoticed save at the third choice; each ends with one row and the words of design.md
- [x] 6.6 Play the same run in two tabs up to Turn 3 and choose a different option in each; verify one row and "That choice was already counted."
- [x] 6.7 Verify a stopped server and an ended login on My runs and on an opened run, then a login as the same user and as another
- [x] 6.8 Log out on My runs and press Back; verify that the login screen stays, and that the next user starts at the story list
- [x] 6.9 Verify a changed story, a removed story and a live run, in the list and opened
- [x] 6.10 Verify another time zone (Chrome DevTools, Sensors), the Tab order, the focus on each new page, the hidden text of "Open", and no console errors except the expected failed requests
- [x] 6.11 Verify the old behavior: path A, A, C gives 90 and S, a restart in Turn 2 shows the lost run screen, and A, B and C work with the Hebrew layout but do nothing on My runs

## 7. Docs

- [x] 7.1 Update `README.md`: the status, My runs in "How to play", a new screenshot of My runs, and new versions of those that show the account row; verify that saved runs are no longer listed as planned
- [x] 7.2 Update `docs/how-it-works.md`: the routes and the 503, where runs are kept, My runs and the opened run, the addresses, logging out, another user's login and the messages; verify the words match design.md
- [x] 7.3 Update `docs/architecture.md`: the way of a third choice, the lock per run, migration `0003`, the `story_id` row and the pages; verify that no line says that nothing writes to `runs`
- [x] 7.4 Update ADR 0007: one lock per run, and finished runs survive a restart through their record; update its row in `docs/adr/README.md` if needed; verify that no new ADR is needed
- [x] 7.5 Update the status in `CLAUDE.md`, `docs/intent.md` and `docs/roadmap.md` (#17 Done, M2 at 3 of 7 issues closed, the date); verify that `grep -rnE "#17|not saved yet" README.md CLAUDE.md docs app` finds only history and the roadmap row

## 8. Full check

- [x] 8.1 Verify that every scenario in the spec changes was checked by a test or a Chrome check, and that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-saved-runs --strict` all pass

## Workflow follow-up

- Archive the change after review, so the spec changes reach `openspec/specs`, then run `openspec validate --specs --strict`.
- #17 needs no change to its text.
