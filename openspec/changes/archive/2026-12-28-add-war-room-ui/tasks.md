# Tasks

## 1. Page, static files, security header and fonts

- [x] 1.1 Add the font files listed in design.md and their OFL license to `app/web/static/fonts/`, from the official IBM Plex release; verify each file is a `woff2` and note the version and source in `style.css`
- [x] 1.2 Add `index.html` and `style.css` from the mockup, without its review controls, inline styles or Google Fonts link; verify the CSS keeps the mockup's phone and reduced-motion rules, and that "A choice is final." is not hidden on touch screens
- [x] 1.3 Add `GET /` in `app/web/routes.py` with the headers from design.md, export `router` and `STATIC`, and add both to `app/main.py`; verify in `tests/test_web.py` that `/` returns the page with the exact Content-Security-Policy and `nosniff`
- [x] 1.4 Test the static files in `tests/test_web.py`: every file linked from the page, the CSS and the script imports loads with the right content type; Python files are not served; the page, CSS and scripts have no outside URL; verify the tests pass
- [x] 1.5 Test in `tests/test_web.py` that no script uses `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `document.write`, `DOMParser`, `createContextualFragment`, `setHTMLUnsafe`, `eval` or `new Function`; verify it fails on a bad example and passes on the real files
- [x] 1.6 Verify that `/health`, `/api/stories` and `/docs` still answer, and that `tests/test_architecture.py` passes

## 2. API client, screens and game flow

- [x] 2.1 Add `api.js` with the four calls, the 15-second timeout and one error type; verify in the browser console that listing, starting, reading and choosing work, and that an unknown run gives an error with status 404
- [x] 2.2 Add the picker and war room to `screens.js`, using `textContent` only; verify next to the mockup that look and texts match at desktop and phone width
- [x] 2.3 Add the end screen (one function), the lost run screen and the two messages to `screens.js`; verify each against its text in the spec
- [x] 2.4 Add the game flow and the movement rule to `app.js`; verify that Turn 1, choice A gives the numbers and colors in design.md
- [x] 2.5 Add saving to and loading from `sessionStorage`; verify that a refresh in Turn 2 shows the same movement and "You chose" line
- [x] 2.6 Add the 409, 404, 422 and network error handling; verify that "Try again" sends a `GET` and never a second choice
- [x] 2.7 Add the keys, the `busy` flag, the 280 ms highlight and the 500 ms pause; verify that a double click makes one choice
- [x] 2.8 Add focus moves, the status line, the hidden "better" and "worse" texts and the page title; verify in Chrome's accessibility tree that they are present

## 3. Hand checks in Chrome

Run the real server. For 3.8, 3.11 and 3.12, use a script outside the repo and commit nothing from it. Write down the real result of each check for the PR.

- [x] 3.1 Play A, A, C; verify every meter, movement and color against the API replies, ending at 95 / 0 / 95 / 70, score 90, rank S
- [x] 3.2 Play A, B, B; verify the same way, ending at 100 / 60 / 65 / 25, score 58, rank C, with exposure amber and speed red
- [x] 3.3 Double-click an option in Turn 1 and in Turn 3; verify path A after the first, and that no new run starts after the second
- [x] 3.4 Hold A for three seconds in Turn 1; verify the path is A. Press Cmd+C; verify nothing is chosen
- [x] 3.5 Switch to the Hebrew layout and press the physical A, B and C keys, one per turn; verify the path is ABC
- [x] 3.6 Refresh on the picker, Turn 1, Turn 2, Turn 3, the end screen and the lost run screen; verify each comes back as in the spec
- [x] 3.7 Open the same run in two tabs by duplicating the tab, and play them against each other; verify the three "Choice already counted" scenarios
- [x] 3.8 Delay the server's reply and refresh before it arrives, then drop a reply and press "Try again"; verify Turn 2 shows the movement of choice A and the meters changed once
- [x] 3.9 Restart the server during a run; verify the lost run screen after a choice and after a refresh, and that both its buttons work
- [x] 3.10 Stop the server, then load the picker and make a choice; verify both messages, and that "Try again" works after the server is back
- [x] 3.11 Play a temporary story that contains `<script>alert(1)</script>` and `<img src=x onerror=alert(1)>` in every text field; verify they are shown as text and nothing runs
- [x] 3.12 Load three temporary stories; verify the picker shows and starts each one
- [x] 3.13 Play at phone width with touch emulation; verify the layout matches the mockup, nothing scrolls sideways and "A choice is final." is visible
- [x] 3.14 Play a full run with the keyboard only (Tab and Enter, then A/B/C); verify the focus is always visible and moves to each new heading
- [ ] 3.15 Play a full run with VoiceOver (done by the user); verify it reads the chosen option, the meters with their movement, and each message **Not run: the user decided to skip it (2026-12-28).**
- [x] 3.16 Turn on reduced motion; verify the bars change without animation
- [x] 3.17 Check the console and network panel during a full run; verify there are no security header errors and no requests to other sites

## 4. Docs

- [x] 4.1 Write `docs/adr/0008-browser-ui-without-a-build-step.md`, and add it to `docs/adr/README.md`, including the "All seven were recorded on 2026-12-23" line; verify the link works
- [x] 4.2 Update the outdated "there is no UI yet" line in ADR 0004 and its row in the ADR index; verify both match the app
- [x] 4.3 Update `docs/architecture.md`: `app/web`, `app/main.py`, how the page and API connect, and `docs/mockup/screens.html` as a design reference; verify it no longer calls `app/web` empty
- [x] 4.4 Add the screens to `docs/how-it-works.md`: playing in the browser, the Turn 1 example, refresh and the error messages, plus the intro and the "Where it is" table; verify the example matches check 3.1
- [x] 4.5 Change the run address in `README.md` to `http://127.0.0.1:8000/`, and update the status in `CLAUDE.md`; verify neither says there is no UI
- [x] 4.6 Update `docs/roadmap.md`: #12 Done, M1 at 7 of 10 issues closed; verify the count matches the M1 table
- [x] 4.7 Check that `docs/mockup/screens.html` is unchanged since the survey; verify its SHA-256 is `173a03833d59407b94d4710591cd7a26dd9b60a08188dc9f9a51863e4e544bff`

## 5. Full check

- [x] 5.1 Verify that every new or changed scenario in the spec delta has a passing test or a recorded hand check, and that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-war-room-ui --strict` all pass

## Workflow follow-up

- Archive the change after review, so the delta reaches `openspec/specs/game`, then run `openspec validate --specs --strict`.
