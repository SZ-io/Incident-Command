# Tasks

Read design.md first, with `docs/mockup/store.html` open in a browser. design.md wins where they differ. Work on `feat/store`, which already has this change and the design file, not committed.

This is a big build. It is planned as two sessions, with the break at the stopping point after group 4.

For the Chrome checks, use a new SQLite file outside the repo through `DATABASE_URL`, run the migration, and stop only the server you started. Runs can be written by hand in `sqlite3`: a run ID is 32 hex characters without dashes, and a time looks like `2026-12-30 12:05:00.000000`.

## 1. Points and secrets

- [x] 1.1 Add `score` to `FinishedRun`, and `app/game/points.py`; verify in a new `tests/test_points.py`: scores 58, 83, 70, 90 give 58, 25, 0, 7, the same path twice, an equal score on another path, two stories, live runs, score 0, no runs, and the same total for every order of the runs
- [x] 1.2 Add `app/game/items.py` with the 16 items; verify in a new `tests/test_items.py` the names and prices against the list of the spec, prices above 0, IDs of at most 32 characters, and that no ID is used twice across items, secrets, ready-made pictures, `upload` and `hidden`
- [x] 1.3 Add `unlocks()`; verify two and three rank C paths, a repeated path, rank B as the third, live runs with equal letters, the same letters in two stories, eight and nine medals, a tenth medal added in the test, and the exact run that unlocks each; verify that `tests/test_architecture.py` passes

## 2. Database and purchase

- [x] 2.1 Add `User.frame`, `Purchase` and migration `0005`; verify in `tests/test_db.py` that upgrade, downgrade and `alembic check` work, that a user, a token and a run survive a downgrade to `0004`, that the unique username index is still there after it, that a price of 0 and a second row for the same item are rejected, and that deleting a user deletes the purchases
- [x] 2.2 Add `app/db/purchases.py`, `set_frame` and `User.frame` in `leaderboard()`; verify with tests: reads only of the user's own purchases, a time stored as UTC, a failed insert that leaves no row and a session that still works, and no values of the row in the log
- [x] 2.3 Add `buy()` in `app/api/shop.py`; verify a balance equal to the price and one point below, already owned, and a changed price that leaves an old balance as it was
- [x] 2.4 Let `at_the_same_moment` take several actions, and test simultaneous purchases with a pause between the reads and the insert: the same item twice, two items with points for one, two items with points for both, and two users; verify that the test of two items with points for one **fails** when `lock_user` does nothing, and write that down (done: both were bought and the balance was −30, on SQLite and on Postgres 17)
- [x] 2.5 Start a temporary Postgres (`docker run -d --rm --name ic-store -e POSTGRES_PASSWORD=try -p 127.0.0.1:55432:5432 postgres:17-alpine`), run the migration up, down and up, the four cases of 2.4 with 25 rounds each, and the leaderboard; verify that the results equal those on SQLite, then stop the container. If Docker is not running, ask the user to start it
- [x] 2.6 Update the database part of `docs/architecture.md` and write ADR 0011 with its line in `docs/adr/README.md`; verify the columns against `sqlite3 <file> .schema`

## 3. Routes

- [x] 3.1 Make the 13 drawings with the script in design.md; verify with the extended test in `tests/test_web.py` that every picture has a safe file, and that no file for the browser holds the name or the rule of a secret
- [x] 3.2 Extend `app/api/pictures.py`, and add the schemas and `GET /api/store`; verify in a new `tests/test_store.py`: a new user, Dana with 170 points and Bug, `missing` at a balance equal to the price and one below, and the order of the items
- [x] 3.3 Add the purchase route; verify every status of design.md, that a `price` in the request gives 422, that a secret and an unknown item get equal answers, that a rejected purchase changes nothing, 503 when the database fails, and two requests at the same moment through the API
- [x] 3.4 Add the picture and frame routes of the store, and bought pictures to the profile; verify owned, not owned, unknown and locked, with equal answers for the last three, null for none, a frame around an upload and around the letter, and that Omer's store and profile stay the same when Dana changes everything
- [x] 3.5 Add `outcome()` with points and secrets to the result of a finished run; verify after the third choice, after reading again, after a restart, for the same path again (0 points), for the first run opened later, and for the run that unlocks each secret and the one after it
- [x] 3.6 Add the frame to the login answer and the leaderboard; verify the exact fields of a row, that a secret is "???" for a user without it and named for one who has it, and that 2 and 20 players take the same number of queries
- [x] 3.7 Verify with one test that no answer of the store, profile, login, a run and `/openapi.json` holds a name, rule or address of a locked secret

## 4. Whole server

- [x] 4.1 Document points, items, secrets, the new routes and statuses in `docs/how-it-works.md`, with an example for each border; verify each example against a real answer from `curl`
- [x] 4.2 Update `SECURITY.md`: who can buy, where the price comes from, and what is public about the secrets; verify each line against a test
- [x] 4.3 Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-store --strict`; verify that all pass, and write down the number of tests next to the old one (527; now 589)

> **Stopping point.** The server is complete and everything passes. The browser still works as before, because it ignores the new fields. A new session can start here.

## 5. Frames, menu and leaderboard

- [x] 5.1 Add the frame to the login of the tab, `avatar()` with a frame, and the styles; verify in Chrome that a login saved before this change still works, that a damaged frame counts as none, that the frame is there right after a login and after a refresh, and that a picture that cannot be loaded shows the letter inside the frame
- [x] 5.2 Add Store to the menu and move the limit for words to 1000 pixels; verify one line with a 20-character name at 1280, 1001, 1000, 921, 701, 700 and 360 pixels, on every page
- [x] 5.3 Show frames on the profile and the leaderboard; verify all five frames with a 20-character name in the first three places and in a row, at 1280 and 360 pixels, that no glow is cut off or touches text, and Dana's secrets as seen by Omer

## 6. Store page and debrief

- [x] 6.1 Add the address, `screens.store` and loading it; verify against the design file, except the text beside the balance (see the spec), with 0, 90 and 130 points, both secrets locked and unlocked, and check refresh, Back, Forward and "Try again"
- [x] 6.2 Add the two presses and buying; verify in the Network panel: one press sends nothing, a double click sends nothing, two presses send one request, another button and Escape bring the price back, and the focus, scroll position and status line after a purchase
- [x] 6.3 Add using a picture and a frame; verify that a second press removes a frame and does nothing on a picture, the badge, the frames around the new picture, and a choice that is no longer possible
- [x] 6.4 Add the messages of design.md; verify each one: another tab for already owned and not enough points, a server that saves and then does not answer, a request that never arrives, and a stopped server, each time with the number of rows in `purchases`
- [x] 6.5 Show the points and unlocked secrets in the debrief and in an opened saved run; verify +90, +0, "+1 point", a refresh, a server restart, a run that earns a medal and a secret together, and the status line
- [x] 6.6 Update "Browser screens" and "Addresses" in `docs/how-it-works.md` and the browser part of `docs/architecture.md`; verify every quoted text against the page, and that `tests/test_web.py` passes with the security header test unchanged

## 7. Chrome checks of the whole change

At 1280 pixels, and again at 360. Write down the real results for the PR.

- [x] 7.1 Dana and Omer each play, buy, use a picture and a frame, and open the leaderboard; verify what each of them sees
- [x] 7.2 From Turn 2, open the store, buy an item and return with "Play" and with Back; verify the same turn, movement and "You chose" line
- [x] 7.3 Expire the login (`UPDATE tokens SET expires_at = '2020-01-01 00:00:00.000000'`) and press "Buy for N?" and "Use"; verify the message, that nothing was bought or repeated, and a login as the same user and as another
- [x] 7.4 Log out on the store and press Back; verify that the login screen stays, that `sessionStorage` is empty, and that the next user sees no frame, item or balance of Dana
- [x] 7.5 Verify the Tab order, a visible focus, the name of every button and frame in the accessibility tree, sizes of at least 44 by 44, no sideways scrolling, and a console without a blocked request
- [x] 7.6 Verify that the game screens, My runs, the profile and the login screen look and work as before

## 8. Status, screenshots and the full check

- [x] 8.1 Update `README.md`: the status, the store in "How to play", a screenshot of the store **with both secrets as "???"**, and new versions of those that show the menu, the debrief or the leaderboard, all with made-up names; verify that no picture shows the old menu or an unlocked secret
- [x] 8.2 Update `docs/intent.md`, `docs/roadmap.md` (#49 Done, M2 at 6 of 7) and `CLAUDE.md` (status, layout, and that points and secrets are worked out and purchases stored); verify that `grep -rniE "store|shop" README.md CLAUDE.md docs/*.md` finds no line that calls the store planned
- [x] 8.3 Verify that every scenario in `specs/` was checked by a test or in Chrome, and that the four commands of 4.3 all pass

## Workflow follow-up

- Archive the change after review, so the spec changes reach `openspec/specs`, then run `openspec validate --specs --strict`.
- M2 then has one open issue. Review 1 comes after M2: warn the user before it.
