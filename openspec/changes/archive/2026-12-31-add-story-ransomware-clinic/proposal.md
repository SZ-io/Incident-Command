# Proposal

## Why

Issue #28 asks for three offline stories, and there are two. A third story about ransomware at a clinic completes the issue: servers, backups, patients and a ransom demand, not build keys or a mailbox. With three stories, a medal for finishing each of them gives players a reason to try them all.

## What Changes

- Add the third offline story, "Ransomware at the clinic" (`ransomware-clinic`): 13 turns, 27 paths and a lesson note for every option. The seven paths that pay the ransom use the existing rank cap for lost money.
- Add the medal Casebook, "Finish all three offline stories". It is worked out from saved runs, like the others, and old runs count.
- Change the text of Legend frame from "Earn all nine medals" to "Earn the nine original medals", because the profile now shows ten. Its rule does not change, and Casebook does not count for it.
- Test the story: the 27 results, the seven paid paths, and nine paths with other serious harm that must never get more than B.
- Update the docs, and close #28 in the roadmap.

Out of scope: live AI, a database migration, and changes to the turn validator, the technique list, the scoring, the rank cap or the UI design.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `profile`: a tenth medal in "Medal rules", and the new requirement "Casebook counts offline stories".
- `store`: the text of Legend frame in "Secret frame", and that Casebook does not count for it.

`validation` and `game` do not change: the story follows their rules as they are.

## Impact

- Story: `app/stories/ransomware-clinic.json`. It comes third in the story list.
- App code: `app/game/medals.py` (one medal and the list of its three stories) and `app/game/items.py` (one text). One new drawing, `app/web/static/medals/stories.svg`.
- API, database and dependencies: no changes. The profile answer holds ten medals instead of nine.
- Tests: `tests/test_stories.py`, `tests/test_saved_runs.py`, `tests/test_medals.py`, `tests/test_items.py`, `tests/test_profile.py`, `tests/test_store.py` and `tests/test_web.py`.
- Docs: `CLAUDE.md`, `README.md`, `docs/how-it-works.md`, `docs/architecture.md`, `docs/adr/0004-live-and-offline-modes.md`, `docs/roadmap.md` and `docs/images/profile.png`.
