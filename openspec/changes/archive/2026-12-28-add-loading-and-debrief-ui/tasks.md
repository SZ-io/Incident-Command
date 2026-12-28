# Tasks

## 1. Screens and flow

- [x] 1.1 Add `loading()` to `screens.js` with the mockup's texts and four steps; verify next to the mockup that it matches at desktop and phone width
- [x] 1.2 Show it from `start()` in `app.js` with the timing in design.md; verify that Turn 1 appears about 2.1 seconds after "Start incident", and that a failed start shows its error at once
- [x] 1.3 Keep `start` in `accept()`, `save()`, `restore()` and `forget()`; verify in the browser storage that it is 95 / 10 / 50 / 50 from Turn 1 to the end, and that an old saved state without it still opens
- [x] 1.4 Add `debrief()`, `results()` and `lessons()` to `screens.js`, and the bar name to `topBar()`; verify next to the mockup that look, texts and order match, and that a result of 0 is shown
- [x] 1.5 Show the debrief from `showRun()`, delete `end()` and update the first comment in `style.css`; verify that nothing uses `end()` and the war room looks the same as before
- [x] 1.6 Add `spokenResult()`, the status line texts, the focus targets and the hidden texts; verify them in Chrome's accessibility tree
- [x] 1.7 Verify that `uv run pytest` and `uv run ruff check .` pass

## 2. Hand checks in Chrome

Run the real server. For slow, failed and 404 replies and for HTML in the story, use a script outside the repo and commit nothing from it. Write down the real result of each check for the PR.

- [x] 2.1 Play A, A, C; verify score 90, rank S, 95 / 100 / 95 / 70 with no change, +10, +45 and +20, the three lessons and the path
- [x] 2.2 Play A, B, B; verify score 58, rank C, 100 / 40 / 65 / 25 with +5, −50, +15 and −25, and the bar colors
- [x] 2.3 Start a run from the picker, "Play again" and "Start a new run"; verify that each shows the loading screen, and that "Choose a story" shows the picker
- [x] 2.4 Delay the start reply by 5 seconds; verify it waits at 75% and then opens Turn 1. Make it fail, then answer 404; verify the message appears at once, "Try again" works, and the 404 shows the story list
- [x] 2.5 Refresh during loading, once each from the picker, the debrief and the lost run screen; verify the previous screen returns. Refresh in Turn 1; verify there is no loading screen
- [x] 2.6 Refresh in Turn 3 and finish, then refresh the debrief; verify the total changes stay the same
- [x] 2.7 Duplicate the tab at Turn 1, finish the run in the first tab and choose in the second; verify the debrief, "That choice was already counted." and the total changes
- [x] 2.8 Remove `start` from the browser storage and refresh the debrief; verify there are no changes, no sentence about + and −, and no error
- [x] 2.9 Restart the server on the debrief and refresh; verify the lost run screen
- [x] 2.10 Double-click "Start incident" and an option in Turn 3, and press A, B and C during loading; verify that one run starts, the debrief stays open and no choice is made
- [x] 2.11 Play a temporary story with `<script>alert(1)</script>` and `<img src=x onerror=alert(1)>` in its story title, turn titles, options and lessons; verify they are shown as text and nothing runs
- [x] 2.12 Play at phone width with touch emulation; verify both screens match the mockup and nothing scrolls sideways
- [x] 2.13 Play a full run with the keyboard only; verify the focus is visible and moves to each new heading
- [x] 2.14 Turn on reduced motion; verify the loading bar changes without animation and takes the same time
- [x] 2.15 Check the console and network panel during a full run; verify there are no errors and no requests to other sites

## 3. Docs

- [x] 3.1 Update `docs/how-it-works.md`: the loading screen, the debrief with the A, A, C example, and refresh; verify the example matches check 2.1 and "not built yet (#13)" is gone
- [x] 3.2 Update `docs/architecture.md`: the starting meters in `sessionStorage`; verify it matches `app.js`
- [x] 3.3 Update `docs/roadmap.md`: #13 Done, M1 at 8 of 10, #48 and #49 in M2 before #20, M2 at 0 of 7 and its goal; verify the counts match the tables and GitHub
- [x] 3.4 Add achievements (#48) and the store (#49) to Scope in `docs/intent.md`; verify both match their issues and nothing says they are built
- [x] 3.5 Update the status in `CLAUDE.md`; verify it no longer mentions a small end screen or a missing debrief

## 4. Full check

- [x] 4.1 Verify that every new or changed scenario in the spec delta has a passing test or a recorded hand check, and that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-loading-and-debrief-ui --strict` all pass

## Workflow follow-up

- Archive the change after review, so the delta reaches `openspec/specs/game`, then run `openspec validate --specs --strict`.
