# Tasks

Read design.md first, with `docs/mockup/profile-medals.html` open in a browser. design.md wins where they differ. Work on `feat/profile`, which already has this change and the design file, not committed.

This is a big build. It is planned as two sessions, with the break at the stopping point after group 4.

For the Chrome checks, use a new SQLite file outside the repo through `DATABASE_URL`, run the migration, and stop only the server you started. Runs can be written by hand in `sqlite3`: a run ID is 32 hex characters without dashes, and a time looks like `2026-12-29 12:05:00.000000`.

## 1. Medal rules

- [x] 1.1 Add `app/game/medals.py` and its exports; verify in a new `tests/test_medals.py` each border on both sides: ranks S, A, B and C, uptime 94 and 95, evidence 94 and 95, exposure 1 and 0, speed 89 and 90, and no run at all
- [x] 1.2 Test Explorer with 9 and 10 paths, a repeated path, the same letters in two stories and a live run, and test that the first of several runs earns a medal; verify that `tests/test_architecture.py` passes, and that path A, A, C of the real story earns exactly the six medals of the spec

## 2. Database

- [x] 2.1 Add the columns, `Upload` and migration `0004`; verify with tests in `tests/test_db.py` that upgrade, downgrade and `alembic check` work, that a user and a token survive a downgrade to `0003`, that the unique username index is still there after it, and that deleting a user deletes the upload
- [x] 2.2 Add `app/db/profiles.py` and its exports; verify with tests: medal and picture set and cleared for one user only, an upload that replaces the last one, two uploads at the same moment, and removal while in use and while not in use
- [x] 2.3 Add the medal, picture and key to `leaderboard()`; verify with a test that listens to the SQL that `uploads.data` is not selected, and that the order tests still pass unchanged
- [ ] 2.4 If Docker is running, run the migration, two uploads at once and the leaderboard on a Postgres container; if not, write in the PR that Postgres was not tried. **Not run on 2026-12-29: Docker was off**
- [x] 2.5 Update the database part of `docs/architecture.md`; verify the columns against `sqlite3 <file> .schema`

## 3. Routes

- [x] 3.1 Make the SVG files with the script in design.md; verify with a test in `tests/test_web.py` that every medal, `hidden` and every picture has a file served as `image/svg+xml`, and that no file holds a script, a link or an event attribute
- [x] 3.2 Add `app/api/medals.py`, `app/api/pictures.py`, the schemas and `GET /api/profile`; verify in a new `tests/test_profile.py`: a new user, Dana after path A, A, C, a score of 0, progress 9 of 10, the order of medals, and the secret medal before and after rank C, with its name, rule and ID nowhere in the answer before
- [x] 3.3 Add the medal and picture routes; verify every status of design.md, that a rejected choice changes nothing, that the answers for the secret and an unknown medal are equal, and that Omer's profile stays the same when Dana changes everything
- [x] 3.4 Add the upload, removal and serving routes; verify 307,200 and 307,201 bytes, an empty body, GIF, SVG and HTML declared as PNG, a PNG declared as JPEG, 401 before 413, the exact bytes and the three headers, 404 for an old, removed and unknown address, and a restart
- [x] 3.5 Add `medals` to the result of a finished run; verify with tests: after the third choice, after reading again, after a restart, for a second run that earns nothing new, and for the first run opened later
- [x] 3.6 Add `picture` to the login answer, and `picture` and `medal` to the leaderboard; verify the exact fields of a row, both with none, an upload as its address only, and the secret medal for a user who has it and one who does not

## 4. Whole server

- [x] 4.1 Document the new routes, statuses and medals in `docs/how-it-works.md`, with an example for each medal border, and add ADR 0010 and its line in `docs/adr/README.md`; verify each example against a real answer from `curl`
- [x] 4.2 Update `SECURITY.md`: public random addresses, no check of what a picture shows, and how to take one down; verify the command on a test database
- [x] 4.3 Run `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-profile --strict`; verify that all pass, and write down the number of tests next to the old one (437)

> **Stopping point.** The server is complete and everything passes. The browser still works as before, because it ignores the new fields. A new session can start here.

## 5. Profile page

- [x] 5.1 Add the picture to the login of the tab, the new functions of `api.js`, and `avatar()`; verify in Chrome that a login saved before this change still works, that the picture is there right after a login and after a refresh, and that a picture that is not found shows the letter
- [x] 5.2 Add the address, the menu item, `screens.profile` and the styles; verify against design.md with 0 runs, one run and all medals, and check refresh, Back, Forward and "Try again"
- [x] 5.3 Add choosing a medal and a picture; verify the check mark, the second press, the focus and scroll position after a choice at the bottom of the page, the status line, a double click, and a choice that is no longer possible because of another tab
- [x] 5.4 Add `picture.js`, uploading and removing; verify a wide and a tall picture, a photo from a phone that is stored on its side, a transparent PNG, a WebP, a GIF, a renamed text file, files of 10 MB and one byte more, the same file twice in a row, and closing the file window without a choice
- [x] 5.5 Verify that `tests/test_web.py` passes with the security header test unchanged, and that the console shows no blocked request

## 6. Menu, leaderboard and debrief

- [x] 6.1 Show the picture in the menu badge on every screen; verify in the Network panel that an uploaded picture is not loaded again at each turn
- [x] 6.2 Show the picture and the medal in the podium and the rows; verify players with both, one and none, a 20-character name in place 2 and in a row, and Dana's secret medal as seen by Omer
- [x] 6.3 Show "Medal earned" in the debrief and in an opened saved run; verify path A, B, B as a first run, a refresh, a server restart, the same path again, and the status line
- [x] 6.4 Update "Browser screens" and "Addresses" in `docs/how-it-works.md` and the browser part of `docs/architecture.md`; verify every quoted text against the page

## 7. Chrome checks of the whole change

At 1280 pixels, and again at 360. Write down the real results for the PR.

- [x] 7.1 Dana and Omer each play, earn medals, choose a picture and a medal, and open the leaderboard; verify what each of them sees
- [x] 7.2 From Turn 2, open the profile, change the picture and return with "Play" and with Back; verify the same turn, movement and "You chose" line
- [x] 7.3 On the profile, stop the server, and then expire the login (`UPDATE tokens SET expires_at = '2020-01-01 00:00:00.000000'`), and press a picture each time; verify the messages, that the choice is not repeated, and a login as the same user and as another
- [x] 7.4 Log out on the profile with an uploaded picture and press Back; verify that the login screen stays, that `sessionStorage` is empty, that the picture is not in the browser's cache, and that the next user sees nothing of it
- [x] 7.5 Verify the Tab order, a visible focus on "Upload your own", the name of every medal and picture in the accessibility tree, sizes of at least 44 by 44, no sideways scrolling, and the menu at 921, 920, 701 and 700 pixels
- [x] 7.6 Verify that the game screens below the menu, My runs and the login screen look and work as before

## 8. Status, screenshots and the full check

- [x] 8.1 Update `README.md`: the status, the profile in "How to play", a new screenshot of the profile, and new versions of those that show the menu, the leaderboard or the debrief, all with made-up names; verify that no picture shows the old menu
- [x] 8.2 Update `docs/intent.md`, `docs/roadmap.md` (#48 Done, M2 at 5 of 7) and `CLAUDE.md` (status, layout, and that uploaded pictures are public at a random address); verify that `grep -rniE "achievement|medal|profile" README.md CLAUDE.md docs` finds no line that calls them planned
- [x] 8.3 Verify that every scenario in `specs/` was checked by a test or in Chrome, and that the four commands of 4.3 all pass

## Workflow follow-up

- Archive the change after review, so the spec changes reach `openspec/specs`, then run `openspec validate --specs --strict`.
