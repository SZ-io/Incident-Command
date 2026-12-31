# Proposal

## Why

The game spec asks for 2-3 offline stories, and there is one (issue #28). A second story gives players without an AI key something new to play, about people and money instead of build servers.

## What Changes

- Add the second offline story, "Mailbox takeover" (`mailbox-takeover`): 13 turns, 27 paths, and a lesson note for every option. An intruder in an accounting mailbox tries to redirect a supplier payment.
- Add a rule for stored stories: always choosing the same letter never gives more than rank B.
- Add a rule for stored stories: no option is at least as good as another one of the same turn on all four meters.
- Cap the rank of a path on which the money is lost at C, and of one on which it may be lost at B. The score does not change. When the cap lowers a rank, the debrief says why in one line.
- Test both rules on every stored story, and fix the score and rank of all 27 paths of both stories in a test.
- Update the docs that say there is one story, the order of work in the roadmap, and the status in `CLAUDE.md`.

Out of scope: story 3, the medal for finishing every offline story, live AI, and other changes to scoring, the turn validator, the technique list or the UI. Issue #28 stays open for story 3.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `validation`: two new requirements for stored offline stories, "Same letter in an offline story" and "No clearly better option in an offline story", and a new optional field in "Offline story rules".
- `game`: the rank cap in "Rank", and the new requirement "Reason for a lowered rank".

## Impact

- Story: `app/stories/mailbox-takeover.json`. It appears in the story list after story 1.
- Tests: `tests/test_stories.py`, `tests/test_scoring.py`, `tests/test_medals.py` and `tests/test_saved_runs.py`.
- App code: `app/game/scoring.py`, `app/stories/loader.py`, `app/api` and one line in `app/web/static/screens.js`, only for the rank cap.
- Dependencies and database: no changes.
- Docs: `CLAUDE.md`, `README.md`, `docs/how-it-works.md`, `docs/architecture.md`, `docs/adr/0004-live-and-offline-modes.md` and `docs/roadmap.md`.
