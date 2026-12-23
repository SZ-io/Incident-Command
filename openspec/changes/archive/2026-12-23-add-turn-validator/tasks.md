# Tasks

## 1. Turn format

- [x] 1.1 Add Pydantic as a direct dependency in `pyproject.toml` and `uv.lock`; verify `uv sync --locked` succeeds
- [x] 1.2 Add the strict, frozen `Turn`, `Option` and `Effects` models in `app/game/turn.py`; verify a valid turn loads with its content unchanged and `tests/test_architecture.py` still passes
- [x] 1.3 Add `TurnRejected`, its error type and `validate_turn` with the `turn_format` rule in `app/game/validator.py`, and export the public names from `app/game/__init__.py`; verify tests pass for every Turn format scenario
- [x] 1.4 Add `parse_turn` with fence removal; verify tests pass for every Code fence scenario, and that invalid and very deeply nested JSON are rejected as `turn_format`

## 2. Text rules

- [x] 2.1 Add the `turn_number` and `length_limits` rules; verify tests pass for their scenarios, with each limit tested at the last allowed and first rejected value
- [x] 2.2 Add the `log_line` rule; verify tests pass for every Log line pattern scenario, with a separate case for each missing part
- [x] 2.3 Add the `safe_ip` rule; verify tests pass for every Safe IP scenario in each text field, plus an address before a full stop, 203.0.113.999, and 10.0.0.5
- [x] 2.4 Add the technique list and the `mitre_technique` rule; verify all 8 IDs are accepted, and T1059 and T1552.001 are rejected

## 3. Game rules

- [x] 3.1 Add the `bounded_changes` rule; verify -25 and +25 pass, and -26 and +26 are rejected and not clamped
- [x] 3.2 Add the `trade_off` rule; verify tests pass for both scenarios, an option that ruins every meter and an option with only zeros
- [x] 3.3 Add the `distinct_options` rule; verify tests pass for every scenario, and that a difference of exactly 10 on one meter is accepted

## 4. Docs and full check

- [x] 4.1 Update the status line in `CLAUDE.md`, and add to the conflicts list in `docs/intent.md` that a log source has no spaces (the mockup shows `backup job`) and that `next` stays outside the turn object; verify both files match the spec delta
- [x] 4.2 Add the Check 9 test, one case per fault, each asserting that only the expected rule is named, and the Several broken rules test; verify both pass
- [x] 4.3 Verify that every scenario in the spec delta, and the unchanged Bounded changes scenario, has a passing test, and that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-turn-validator --strict` all pass

## Workflow follow-up

- Archive the change after review, so the delta reaches `openspec/specs/validation`.
