# Proposal

## Why

An offline run can be played in the browser, but it ends on a small temporary screen without lessons or path, and Turn 1 appears without any introduction (issue #13). The "Three-turn run" requirement already promises the path and the debrief at the end of a run, so the app does not meet its own spec yet.

## What Changes

- Add a loading screen, "Loading incident", for about two seconds before Turn 1 of every new run.
- Replace the temporary end screen with the debrief: rank, score, four results with their total change since the start, one list of lessons, the path, "Play again" and "Choose a story".
- Show exposure in the debrief as "Low exposure", 100 minus the raw value.
- After the third choice, show the total changes instead of the movement of that one choice.
- Keep the starting meters in the browser tab, so the total changes survive a refresh.

Out of scope: login, saved runs, achievements, the store, live AI, changes to the war room, and any API change or new dependency.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `game`: new requirements "Loading screen" and "Debrief screen". Six requirements that describe the old end screen now describe the debrief: "Meter movement after a choice", "Meter colors", "Raw exposure", "No accidental second choice", "Page refresh" and "Choice already counted". "Three-turn run" does not change; this change makes the app meet it.

## Impact

- Code: `app/web/static/screens.js` and `app/web/static/app.js`, and one comment in `style.css`.
- API, database, Python code and dependencies: no changes.
- Tests: the existing `tests/test_web.py` and `tests/test_api.py` cover the files and the data. The screen behavior is checked by hand in Chrome.
- Docs: `docs/how-it-works.md`, `docs/architecture.md`, `docs/roadmap.md`, `docs/intent.md` and `CLAUDE.md`.
