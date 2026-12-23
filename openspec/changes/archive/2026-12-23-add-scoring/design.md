# Design

## Context

See proposal.md for motivation, and the Meters, Score and Rank requirements in `openspec/specs/game/spec.md`. `app/game` is pure Python and already has `Turn`, `Option` and `Effects`. The validator guarantees whole-number changes from -25 to +25.

## Goals / Non-Goals

**Goals:**
- The same functions serve offline and live runs.
- The result depends only on the turns and choices.

**Non-Goals:**
- Holding a run, its path or its current turn. #11 does this.
- Checking the changes again. The validator has already done it.

## Decisions

**1. Three small functions in `app/game/scoring.py`.**
- `apply_effects(meters: Meters, effects: Effects) -> Meters`
- `score(meters: Meters) -> int`
- `rank(score: int) -> str`

The caller finds the chosen option in the turn, applies its effects after each choice, and calls `score` and `rank` after the third. Alternative: one function that takes three turns and a path. The API handles one choice per request, so it would still need the single step.

**2. `Meters` is a frozen dataclass; `START` is a constant.** `Meters` has `uptime`, `exposure`, `evidence` and `speed`, the same names as the `runs` columns. `apply_effects` returns new meters, so a change cannot leak into another run or a prefetched branch. Alternative: reuse `Effects`, but changes and levels mean different things.

**3. Limit after each choice, not at the end.** The spec requires it. As a result, the order of choices can change the score.

**4. Whole-number rounding.** The score is `(total + 2) // 4`, where the total is uptime + (100 - exposure) + evidence + speed. Python's `round()` rounds halves to the nearest even number, so 74.5 would become 74 instead of 75.

**5. Exposure is raw everywhere except inside `score`.** Reversing it in more than one place could cancel out.

## Risks / Trade-offs

- [Exposure is reversed twice, by the API and the UI] → #11 returns it raw and only the debrief screen (#13) reverses it.
- [Rank S is out of reach in many stories: it needs +73 net points, at least 58 of them from evidence and speed] → The formula stays. #10 tests that each story has an S and a C path, #22 asks for one strong option per turn, and #27 measures it.
- [Large exposure cuts are mostly wasted, because exposure starts at 10] → Accepted; story writers should know it (#10).
