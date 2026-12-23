# Proposal

## Why

The game must be playable without the AI, but there is no format for an offline story and nothing loads one (issue #9). The first story (#10) and the game API (#11) both wait for this.

## What Changes

- Define the story file: one JSON file per story in `app/stories`, with a title, an intro and 13 turns.
- Key each turn by the choices that lead to it (`""`, `"A"`, `"AB"`), so the key is the link between turns.
- Load every story in the folder. Every turn goes through the existing turn validator.
- Reject a bad story with a list of all its problems, each naming the story, branch and option.

Decided:
- **No `next` field.** The design PDF nests turns with `next`. With path keys, broken links, loops and unreachable turns cannot be written.
- **No `start` block.** The PDF has one; every run starts from the same meters, fixed in code (#8).
- **The ID is the file name**, so it is not repeated inside the file.
- **One bad story fails the whole load.** Stories ship with the code, so a bad one is a bug to fix, not to skip.

Out of scope: real stories and the S and C path rule (#10), calling the loader at startup, run state and debrief (#11), and UI (#12, #13).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `validation`: "Offline story rules" also covers the story file, its title and intro, and what a rejection reports.

## Impact

- Code: one new module in `app/stories`, and tests. Nothing calls it until #11.
- Tests: the turn helpers move from `tests/test_turn_validator.py` to `tests/helpers.py`, to be shared.
- Dependencies and database: no changes.
- Docs: `CLAUDE.md`, `docs/architecture.md`, `docs/how-it-works.md`, `docs/roadmap.md` and `docs/intent.md`.
