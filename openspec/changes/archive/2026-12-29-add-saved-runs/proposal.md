# Proposal

## Why

Login works on the server and in the browser, but a finished run is lost when the server restarts or the player logs out (issue #17). The leaderboard, achievements and the store (#18, #48, #49) all need saved runs, so this comes first.

## What Changes

- Save one record for each finished run, before the player sees the result. A run never looks finished while it is missing from My runs.
- Save the story ID too. #48, #49 and the lessons of an opened run need it.
- Answer a failed save so that the player can choose again. If a record already exists, it always wins, so a result never changes.
- Give each run its own lock, so a slow save holds up only its own run.
- Add `GET /api/runs`: the user's finished runs, newest first.
- Let `GET /api/runs/{id}` read a saved run, so a finished run survives a restart.
- Add the My runs page, a page for one saved run, and a "My runs" link in the account row.
- Give these pages their own address, so a refresh and the browser's Back button work.

Out of scope: the leaderboard (#18), medals and the profile (#48), points and the store (#49), live AI (#23, #25), deleting runs, and saving runs in progress.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `runs`: the record holds the story ID (Check 5) and is saved before the result is shown. My runs and saved runs are private (Check 6). New requirements cover a failed save, a repeated last choice, a slow save, the My runs list and page, and opening a saved run.
- `game`: a finished run survives a restart, and the offline run is saved with its story ID (Check 10). The debrief can be shown without lessons. A refresh, the Back button and a login as another user work with the new pages.
- `accounts`: the account row has "My runs", an ended login returns to the same page, and logging out leaves that page.

## Impact

- Code: `app/db`, `app/api` and `app/web/static`. No change in `app/game`, `app/stories`, `app/auth` or `index.html`.
- API: one new route. In a run's answer, `story.id`, `story.title` and `result.debrief` can now be null, but only for a saved run. The third choice can answer 503.
- Database: migration `0003` adds `runs.story_id`.
- Tests: `tests/test_db.py`, `tests/test_api.py` (it needs a database from now on) and a new `tests/test_saved_runs.py`. The pages are checked by hand in Chrome (ADR 0008).
- Dependencies and environment variables: no change.
- Docs: `README.md`, `CLAUDE.md`, `docs/architecture.md`, `docs/how-it-works.md`, `docs/intent.md`, `docs/roadmap.md`, ADR 0007 and the ADR index.
