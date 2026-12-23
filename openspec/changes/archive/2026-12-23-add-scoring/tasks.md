# Tasks

## 1. Meters

- [x] 1.1 Add the frozen `Meters`, `START` (95, 10, 50, 50) and `apply_effects` in `app/game/scoring.py`, and export them from `app/game/__init__.py`; verify in `tests/test_scoring.py` that both Meters scenarios pass, meters stop at 0 and at 100, and the original meters are unchanged
- [x] 1.2 Verify with a test that the limit applies after each choice: the same three changes in a different order give the expected, different scores (69 and 73)

## 2. Score and rank

- [x] 2.1 Add and export `score`; verify tests pass for the Score calculation and Rounding scenarios (73.25, 74.5 and 76.5 give 73, 75 and 77), for exposure in reverse, and for the extremes 0 and 100
- [x] 2.2 Add and export `rank`; verify tests pass for 90, 89, 75, 74, 60 and 59, and for an average of 89.5 giving score 90 and rank S
- [x] 2.3 Add the Check 8 test: play three validated turns twice with path A, C, B; verify both runs give the same meters, score and rank, and that they are exactly 80, 0, 80, 50, score 78, rank A

## 3. Docs

- [x] 3.1 Add a scoring section with the A, C, B worked example to `docs/how-it-works.md` and correct its intro, which says the validator is the only game part; verify the numbers match the Check 8 test
- [x] 3.2 Update `app/game` in `docs/architecture.md`, the status line in `CLAUDE.md` and the last line of `docs/adr/0003-code-validates-the-ai.md`; verify none of them still says scoring is missing
- [x] 3.3 Add to the conflicts list in `docs/intent.md` that starting meters are fixed in code, unlike the `start` block in the PDF; verify it matches the Meters requirement
- [x] 3.4 Update `docs/roadmap.md`: #8 Done, M1 at 3 of 10 issues closed; verify the count matches the M1 table

## 4. Full check

- [x] 4.1 Verify that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `openspec validate add-scoring --strict` and `openspec validate --specs --strict` all pass

## Workflow follow-up

- Archive the change after review. No spec is updated, because the change has no delta.
