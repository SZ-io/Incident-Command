# Proposal

## Why

The game must be playable without the AI, but there is no offline story yet (issue #10). The game API (#11) and UI (#12) need one, the demo shows it, and stories 2 and 3 (#28) follow its example.

## What Changes

- Add the first offline story, "CI/CD token leak": 13 turns, 27 paths, and a lesson note for every option.
- Add a rule: every stored story has at least one path that ends in rank S and one that ends in rank C.
- Test that rule over all 27 paths of each stored story, with the real scoring code.
- Test that at least one story exists, so Check 12 cannot pass on an empty folder.

Out of scope: API, UI, debrief code, stories 2 and 3, and changes to the validator, scoring or loader.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `validation`: a new requirement, "Offline story ranks", for the S and C path rule.

## Impact

- Story: `app/stories/cicd-token-leak.json`. Nothing plays it until #11.
- Tests: `tests/test_stories.py`.
- App code, dependencies and database: no changes.
- Docs: `CLAUDE.md`, `docs/how-it-works.md`, `docs/architecture.md` and `docs/roadmap.md`.
