# Tasks

Read design.md first, with `docs/mockup/story-map.html` open in a browser. design.md and the specs win where they differ. Work on `feat/story-map`. Another branch works on `app/llm`, `app/prompts` and the turn validator: do not touch them.

This is a big build. There is a good stopping point after group 2.

For browser checks, use a new SQLite file outside the repo through `DATABASE_URL`, run the migration, and stop only the server you started.

## 1. Server

- [x] 1.1 Add the schemas and `app/api/story_map.py`; verify in a new `tests/test_story_map.py`, without a server: no runs, one path, two endings of one situation, the same path twice, the same path with other results in both orders, a run without a story ID, a live run, a removed story, and changed words
- [x] 1.2 Add `GET /api/story-map`; verify the exact answer for Dana's two runs (90 and S; 74 and C through the cap), an empty map for a new user, a run in progress that is not on it, Omer's empty map after Dana's runs, and 401 without a login
- [x] 1.3 Add the full search: for each of the 81 paths, compare every title, option, hint, situation, log line and lesson of the story files with the whole answer; verify that the test **fails** when one extra title is added to the answer, and write that down
- [x] 1.4 Add `app/api/rare.py` and `unlocks` in the result; verify each of the five in the answer to the third choice, two in one run in the right order, `[]` for a common medal and for something earned before, `[]` when the run is read again, also after a restart, and the list once after a failed save that is repeated
- [x] 1.5 Verify with tests that no answer to a user without a secret, nor `/openapi.json`, holds its name, rule or stamp, and that no effect name contains a word of a secret
- [x] 1.6 Extend the search of the page files in `tests/test_web.py` with the rule texts of the design file, and add a test that nothing in `docs/mockup` is served; verify that the search fails for a file with "You're fired" in a comment

## 2. Story map page

- [x] 2.1 Export the helpers of `screens.js`, add `api.storyMap`, the address `#story-map` and the "Story map" buttons on the story list and My runs, also on an empty My runs; verify refresh, Back, Forward, "Try again" and the marked "My runs" in Chrome, and that `tests/test_web.py` passes
- [x] 2.2 Add `map.js` with the story buttons, counts, tree and lines, and its styles; verify against the design file with 0, 1, 11 and 27 endings, after a change of the window size, and that choosing a story sends no request
- [x] 2.3 Add the window with details; verify a found ending, a reached situation, equal words for all other points, every way to close it, the lit lines, and text with `<img src=x onerror=alert(1)>` shown as text
- [x] 2.4 Add names, focus and phone styles; verify the names in the accessibility tree, a round with the keyboard only, and at 360 pixels the areas of the points, the window of C, C, C and no sideways scrolling

> **Stopping point.** The map is complete. A new session can start here.

## 3. Sounds and mute button

- [x] 3.1 Add the sounds and the mute setting to `effects.js`, and narrow the ban on `localStorage` to one key in that file; verify with tests that every other script still fails with `localStorage`, and `effects.js` with another key
- [x] 3.2 Add the mute button and the new widths of the menu; verify one line with a 20-character name and the widest frame at 360, 390, 700, 701, 1000, 1001 and 1280 pixels, and the button during the loading screen
- [x] 3.3 Play the start, choice and medal sounds; verify each moment, that nothing is created before the first press, that nothing plays after a refresh or in a saved run, muting during a sound, and a new tab
- [x] 3.4 Verify a whole run without `AudioContext`, with one that throws, with a `resume()` that is refused, and with blocked storage: no message and no error in the console
- [x] 3.5 Keep the values of the three new sounds in one table in `effects.js`, short and soft. The user listens to all sounds at the end of the build, so do not stop here; verify that a change of one value changes the sound, and list the sounds in the report

## 4. Rare unlocks

- [x] 4.1 Add the layer with its order, times, skipping and end to `effects.js`, and call it from `choose()`; verify one and two unlocks, click, Escape, Tab, a held Escape, the first 500 ms, a click over "Play again", and Back before and during an animation
- [x] 4.2 Add the five animations and their sounds; verify each against the design file, with the changes of design.md, and the player's own picture and first letter in the ring
- [x] 4.3 Add the still card for reduced motion; verify all five with `prefers-reduced-motion` on, and that nothing on the map moves
- [x] 4.4 Verify that the status line is unchanged, that the debrief stays in the accessibility tree during an animation, and that the focus is on the score heading afterwards

## 5. Docs

Keep edits to shared files to a few lines.

- [x] 5.1 `docs/how-it-works.md`: the map, its route, rare unlocks, sounds and the address; verify the example answer against `curl`, and every quoted text against the page
- [x] 5.2 `docs/architecture.md`: the route, the two new scripts, where `unlocks` comes from, and the fifth design file; verify each file name with `ls`
- [x] 5.3 `README.md`: the map in "How to play" and a picture of it, and new pictures where the old menu is visible, with made-up names and no secret; verify that no picture shows the old menu
- [x] 5.4 `CLAUDE.md`: status and the two scripts; verify that it does not call the map planned
- [x] 5.5 `docs/roadmap.md`: add #62 (Done) and #63 (Open), M3 with 11 issues, and the order: #62 and #21 + #22 in parallel, #23 + #24, #25 + #26, #27 + #63, #29; verify the count and the titles against `gh issue list`

## 6. Browser check

Write down the real results for the PR.

- [x] 6.1 The map at 1280 and 360 pixels, with the mouse and with the keyboard only
- [x] 6.2 All five animations, and two unlocks in one run; record each and count its flashes in every window of one second
- [x] 6.3 The same with reduced motion, and a whole run muted
- [x] 6.4 Refresh, saved run, Back, and a lost reply after a rare unlock: nothing plays again
- [x] 6.5 The console has no error and no blocked request on any page, with the security header unchanged
- [x] 6.6 Safari: the map, one animation, the sounds and mute. If it cannot be checked, say so in the PR

## 7. Final checks

- [x] 7.1 Merge `main` into the branch, and solve conflicts in the shared docs
- [x] 7.2 Run `uv run pytest`, `sh scripts/test_postgres.sh`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-story-map --strict`; verify that all pass, and write down the number of tests next to the old one (704)
- [x] 7.3 Verify that `git diff main` changes no dependency, migration, security header, or file in `app/game`, `app/llm` and `app/prompts`
- [x] 7.4 Verify that every scenario in `specs/` was checked by a test or in the browser

## Workflow follow-up

- Archive the change after review, so the spec changes reach `openspec/specs`, then run `openspec validate --specs --strict`.
- After #63 comes #29 with review 2: warn the user before it.
