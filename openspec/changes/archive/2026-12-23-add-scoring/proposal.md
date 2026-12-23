# Proposal

## Why

Validated turns exist, but nothing turns a player's choices into meters, a score and a rank. Offline runs (#11) and live runs (#23) both need this, computed by code and not by the AI (issue #8).

## What Changes

- Add the starting meters, fixed in code for every run.
- Apply the chosen option's meter changes, keeping every meter within 0-100 after each choice.
- Compute the final score: equal weights, exposure in reverse, halves rounded up.
- Set the rank from the rounded score.

Decided:
- **Weights are equal.** The design PDF says "weighted average" without weights; the spec says equal.
- **Starting meters are not part of a story.** The PDF puts a `start` block in each story file; the spec gives every run the same start.
- **Exposure stays raw** in results and storage. Only the debrief screen shows it in reverse.

Out of scope: run state and invalid choices (#11), the story format (#9), story balance (#10), debrief text and UI (#13), saving runs (#17) and prompts (#22).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None. This implements the existing Meters, Score and Rank requirements of the `game` spec without changing them, so `.openspec.yaml` sets `skip_specs: true`.

## Impact

- Code: one new module in `app/game`, and tests. Nothing calls it yet.
- Dependencies and database: no changes. The results fit the existing `runs` columns.
- Docs: `CLAUDE.md`, `docs/roadmap.md`, `docs/architecture.md`, `docs/how-it-works.md`, `docs/adr/0003-code-validates-the-ai.md` and `docs/intent.md`.
