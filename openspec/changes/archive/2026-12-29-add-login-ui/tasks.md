# Tasks

Read design.md first: it has the exact words, the tables and the function list. Work on `feat/login-ui`. The browser game cannot be played until task 2.3 is done. The order was chosen by the project owner, so tests and docs come after the code.

## 1. Requests (`api.js`)

- [x] 1.1 Give `request()` a method, the `Authorization` header and the 204 case, and keep the login in `sessionStorage` with the check for damaged data; verify in the Chrome console that `listStories()` still returns the stories and that a saved token of `ש` is deleted on load
- [x] 1.2 Add `register`, `logIn`, `logOut` and `username`, and delete the login on a 401 for the same token; verify in the console against a real server: register, log in, start a run, log out, and a start after that gives status 401

## 2. Login screen

- [x] 2.1 Add `access()` to `screens.js` with both modes, and let `topBar()` leave out the badge; add the styles; verify every word and both layouts against design.md, at 1280px and 360px
- [x] 2.2 Add the rules, `showAccess()` and `submit()` to `app.js`, with the `submit` listener and the click listener for `button[data-act]` only; verify that broken rules send no request and that Enter works in both fields
- [x] 2.3 Log in right after registering, add `enter()` and the page load order; verify that a new user reaches the picker without typing twice, can play a full run, and is still logged in after a refresh
- [x] 2.4 Show every message of the login and registration rows in design.md; verify the form keeps its text and its buttons work again after each one

## 3. Account row and logout

- [x] 3.1 Add `accountRow()` and show it above every screen of a logged-in player, disabled on the loading screen; verify all six screens of the "Every screen" scenario, and a 20-character name at 360px without sideways scrolling
- [x] 3.2 Add `logOut()` to `app.js` in the logout order; verify that both `sessionStorage` keys are gone at once, that the old token gives 401, and that with a stopped server the second message appears

## 4. Ended login and saved run

- [x] 4.1 Save the owner with the run, and check it in `enter()`; verify that Omer never sees Dana's run, and that a saved run without an owner is deleted
- [x] 4.2 Add the 401 branch to `start`, `choose` and `loadRun` with `loginEnded()`; verify each row of the 401 table, for the same user and for another user
- [x] 4.3 Ignore keys that come from an `input`; verify that `a`, `b`, `c` and `ש` are typed in both fields, and that A, B and C still work in the war room with the English and the Hebrew layout

## 5. Tests

- [x] 5.1 In `tests/test_web.py`, compare the username pattern and the two password limits in `app.js` with `app/auth`; verify that the test fails when one limit in `app.js` is changed, then undo that change
- [x] 5.2 Test that only `api.js` contains `Authorization` and the login's storage key, and that no script uses `localStorage`, `minLength`, `maxLength` or `console.`; verify that each check catches a bad example, as the tests for HTML writing do
- [x] 5.3 Verify that `uv run pytest`, `uv run ruff check .` and `uv run ruff format --check .` pass, that the security header test is unchanged, and write down the number of tests next to the old 367

## 6. Chrome checks on a real server

Use a new SQLite file outside the repo through `DATABASE_URL`, run the migration, and commit nothing from it. Write down the real results for the PR. To end a login, run `UPDATE tokens SET expires_at = '2020-01-01 00:00:00.000000'` on that file. To get a slow server, pause only the server you started with `kill -STOP <pid>`, and continue it with `kill -CONT <pid>`.

- [x] 6.1 Play the worked example of design.md; verify all six steps at 1280px, and again at 360px with new usernames
- [x] 6.2 Verify every row of the message table. For the 500, use a database without the migration. For the 422, send a broken rule past the browser's check by changing `app.js` for a moment, then undo it. For a lost reply, pause the server during a registration
- [x] 6.3 Verify passwords of 64 and 65 Hebrew letters, 4 and 8 emoji, and with spaces at both ends; log out and log in with each accepted one
- [ ] 6.4 In Chrome with a normal profile, verify that the password manager offers to save and then fills both fields, and that Show password, Enter and the Tab order work. If only headless Chrome is available, write this down as not checked and ask the project owner to check it
  - Note: Show password, Enter and the Tab order passed in headless Chrome. Saving and filling the password was not checked.
- [x] 6.5 Verify each row of the 401 table with the `UPDATE` above
- [x] 6.6 Verify logout in a turn, on the debrief, with a stopped server and with an expired token, and that "Log out" is disabled during a slow choice and on the loading screen
- [x] 6.7 Verify a double click on "Log in" (one request, no run started), a duplicated tab, a new empty tab and a damaged saved token
- [x] 6.8 Verify the old behavior: path A, A, C gives 90 and S, refresh in Turn 2, a server restart, "Try again", and the same run in two tabs (duplicate the tab)
- [x] 6.9 Verify that the password is not in the address, `sessionStorage` or the console, and that the console has no errors except the expected failed requests

## 7. Docs

- [x] 7.1 Update `README.md`: the status, "How to play" with registering, new versions of its three screenshots and one of the login screen; verify the images show the account row and the text no longer says that the game cannot be played
- [x] 7.2 Update `docs/how-it-works.md`: remove the two notes about #19, and add the login screen, the account row, the ended login and the new messages; verify the words match design.md
- [x] 7.3 Update `docs/architecture.md`: the browser sends the token, `api.js` keeps the login, the saved run has an owner, and the mockup has no login screen; verify that no line says the browser has no token
- [x] 7.4 Update `SECURITY.md`: the token in `sessionStorage`, copied tabs, and logout without a server; verify it matches the risks in design.md
- [x] 7.5 Change "will keep" to "keeps" in ADR 0009 and update its row in `docs/adr/README.md`; verify no new ADR is needed
- [x] 7.6 Update the status in `CLAUDE.md`, `docs/intent.md` and `docs/roadmap.md` (#19 Done, M2 at 2 of 7 issues closed, the date); verify that `grep -rn "until #19" README.md CLAUDE.md docs` finds nothing

## 8. Full check

- [x] 8.1 Verify that every scenario in the spec changes was checked by a test or a Chrome check, and that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-login-ui --strict` all pass

## Workflow follow-up

- Archive the change after review, so the spec changes reach `openspec/specs`, then run `openspec validate --specs --strict`.
- Base the PR on `feat/auth`. Merge #52 first, point this PR at `main`, and merge it right after.
