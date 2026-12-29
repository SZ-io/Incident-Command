# Tasks

Read design.md first, with `docs/mockup/leaderboard-menu-login.html` open in a browser. design.md wins where they differ. Work on `feat/leaderboard`, which already has this change and the design file, not committed.

This is a big build. It can be split into two sessions after group 1 or after group 3.

For the Chrome checks, use a new SQLite file outside the repo through `DATABASE_URL`, run the migration, and stop only the server you started. Rows for other players can be written by hand in `sqlite3`. SQLite keeps a run ID as 32 hex characters without dashes, and a time as `2026-12-29 12:05:00.000000`.

## 1. Query and route

- [x] 1.1 Add `leaderboard` to `app/db/runs.py` and export it; verify with tests in `tests/test_db.py`: the best run of each player, equal best scores of one player, equal scores of two players in both insert orders, equal score and time with fixed run IDs, exactly 20 of 21 players, 25 runs of one player that do not push out another, and an empty table
- [x] 1.2 Add `LeaderboardEntry`, `leaderboard_entry` and `GET /api/leaderboard`; verify in a new `tests/test_leaderboard.py`: **Check 7** with three players and scores 60, 90 and 75; the best of a live and an offline run; `you` for two different users; a live run and a removed story; `[]`; 401 without a token; and that each row has exactly the six fields, with no path, run ID, user ID or lesson anywhere in the answer
- [x] 1.3 Verify that the tests of 1.1 fail when `finished_at` or the window function is taken out, then undo that. If Docker is running, run the query once on a Postgres container and compare the rows with SQLite; if not, write in the PR that Postgres was not tried (Docker was off: the query was not run on Postgres)
- [x] 1.4 Add the route to `docs/how-it-works.md` with an example, and correct "Every query that reads runs needs the user ID" in `docs/architecture.md` and "every run query is filtered by user" in `CLAUDE.md`, with the leaderboard as the one exception; verify the example against a real answer from `curl`

> **Stopping point.** The server part is complete, and the browser is unchanged.

## 2. Menu

- [x] 2.1 Add `icon` and `brand`, and let `test_no_outside_url` accept only the exact SVG namespace; verify with a new case that another `http://www.w3.org/` address is still caught, and that the security header test is unchanged
- [x] 2.2 Replace `accountRow` with `menu`, with "Play" and "My runs", and add the `page` fields; verify in Chrome that it is on every screen of the scenario "Every screen", that the right item has `aria-current`, also on "Can't reach the server.", and that every button is disabled on the loading screen and during a choice
- [x] 2.3 Make the action `game` drop a finished run; verify in Chrome that "Play" on the debrief and "Back to the game" after a finished run show the story list, that the run is in "My runs", that a refresh on the debrief and the browser's Back button still show the debrief, that Turn 2 comes back with its movement, and that a third choice with a lost reply shows its debrief once
- [x] 2.4 Add the styles of the menu; verify at 1280, 921, 920, 701, 700 and 360 pixels with a 20-character username that it is one line without sideways scrolling, and that every button at 360 measures at least 44 by 44
- [x] 2.5 Add two lines for Profile and Store to `MENU` for a moment and verify 360 and 1280 pixels again, then remove them; verify with `git diff` that nothing is left

## 3. Leaderboard page

- [x] 3.1 Add `api.leaderboard`, `openList`, the address, the action and the menu item; verify that My runs works as before, and that refresh, Back, Forward and "Try again" work on the leaderboard
- [x] 3.2 Add `screens.leaderboard` and its styles; verify every word against design.md with 0, 1, 2, 3, 4 and 20 players, at 1280 and 360 pixels
- [x] 3.3 Verify a score of 0, a live run, a removed story, a 20-character name in place 2 and in a row, and "You" in the first three places and in a row
- [x] 3.4 Update "Browser screens" (also what "Play" and "Back to the game" do after a finished run), "Addresses" and the account row part of `docs/how-it-works.md`, and the browser part of `docs/architecture.md`; verify with `grep -rniE "account row" README.md docs app` that nothing is left

> **Stopping point.** The leaderboard is complete, and the login screen still has its old look.

## 4. Login look

- [x] 4.1 Change `access` and `field` as in design.md, and remove the unused styles; verify that `uv run pytest tests/test_web.py` passes and that `git diff` shows no change to field names, IDs, `autocomplete` or any message
- [x] 4.2 Add the styles; verify 1280, 701 and 360 by 640 pixels, and that the whole "Log in" form is visible at 360 by 640 without scrolling
- [x] 4.3 Verify the tabs: the username stays when the mode changes, the open tab does nothing and keeps the password, both are reached with the Tab key, and a screen reader gets which one is open (accessibility tree in DevTools)
- [x] 4.4 Verify that nothing else of #19 changed: each message of the table in `docs/how-it-works.md`, broken rules, a taken name, Enter in both fields, "Show password", a double click, the offer to save the password, the focus after a mode change and after an error, and the message after logging out, also on a phone (The offer to save the password was checked by hand in normal Chrome)
- [x] 4.5 Update the login screen part of `docs/how-it-works.md`: two tabs, not "Create an account"; verify the words against the page

## 5. Chrome checks of the whole change

At 1280 pixels, and again at 360. Write down the real results for the PR.

- [x] 5.1 Dana and Omer each play a run and open the leaderboard; verify the order, "You" on the right row for each, and that a worse second run of Dana changes nothing and a better one does
- [x] 5.2 From Turn 2, open the leaderboard and return once with "Play" and once with Back; verify the same turn, movement and "You chose" line. Finish the run, open the leaderboard, and verify that Back shows the debrief and "Play" the story list. Press Back during a slow choice (`kill -STOP` and `kill -CONT` on the server) and verify that it counts once
- [x] 5.3 On the leaderboard, stop the server and expire the login (`UPDATE tokens SET expires_at = '2020-01-01 00:00:00.000000'`); verify both messages, then a login as the same user and as another
- [x] 5.4 Log out on the leaderboard and press Back; verify that the login screen stays, and that the next user starts at the story list
- [x] 5.5 Verify the Tab order, the focus on each page, the reading order 1, 2, 3 in the accessibility tree, and no console errors except the expected failed requests
- [x] 5.6 Verify that the game screens below the menu look and work as before: path A, A, C gives 90 and S, and the keys A, B and C work in a turn and do nothing on the leaderboard

## 6. Status, screenshots and the full check

- [x] 6.1 Update `README.md`: the status, the leaderboard in "How to play", a new screenshot of it, and new versions of all five that exist, because each shows the menu or the login screen; use made-up names, and verify that no picture still has the account row
- [x] 6.2 Update `docs/architecture.md` with the second design file, `docs/intent.md` (one row per player, and the line that says the leaderboard does not exist), `CLAUDE.md`, and `docs/roadmap.md` (#18 Done, M2 at 4 of 7); verify that `grep -rniE "leaderboard" README.md CLAUDE.md docs` finds no line that calls it planned
- [x] 6.3 Verify that every scenario in `specs/` was checked by a test or in Chrome, and that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-leaderboard --strict` all pass; write down the number of tests next to the old number (414; now 437)

## Workflow follow-up

- Archive the change after review, so the spec changes reach `openspec/specs`, then run `openspec validate --specs --strict`.
