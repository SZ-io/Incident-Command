# Proposal

## Why

An offline run can be played through the API, but only with a tool like curl (issue #12). Players need a browser screen to pick a story and make the three choices.

## What Changes

- Add a story picker and a war room screen at `/`, in the look of the approved mockup, `docs/mockup/screens.html`.
- After each choice, show how much each meter moved and which option was chosen.
- Restore the run after a page refresh.
- Show clear messages when a choice was already counted, a run is lost or the server cannot be reached.
- Show all story text as plain text, with a security header as a second layer.
- Ignore a choice made within 500 ms after a new turn appears, so a double click cannot make two choices.
- Show a small end screen with meters, score and rank until #13 builds the debrief.
- Store the fonts in the repo.
- Commit the mockup, unchanged, as a design reference.

Out of scope: the real loading and debrief screens (#13), login (#16, #19), leaderboard (#18), live AI (#23) and any API change.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `game`: new requirements for meter movement, meter colors, final choices, accidental second choices, page refresh, the three error cases and safe display of story text. "Raw exposure" now allows the meter color to use 100 minus exposure. "Hidden effects and lessons" now says that the UI may show the movement between two meter states.

## Impact

- Code: new files in `app/web`; `app/main.py` adds the page and the static files.
- API, database and dependencies: no changes.
- Tests: new `tests/test_web.py`. The JavaScript behavior is checked by hand in Chrome.
- Docs: new ADR 0008, the ADR index, ADR 0004, `docs/architecture.md`, `docs/how-it-works.md`, `docs/roadmap.md`, `README.md`, `CLAUDE.md` and `docs/mockup/screens.html`.
