# Design

## Context

See proposal.md for motivation. `app/game` is empty and may not import other app packages, FastAPI, SQLAlchemy or httpx (`tests/test_architecture.py`). Later callers are the story loader (#9), which has loaded data, and live turns (#23), which have raw AI text and put the errors into the retry prompt.

## Goals / Non-Goals

**Goals:**
- Callers cannot use a rejected turn by accident.
- The rule named is always the rule that was broken.
- The prompt (#22) can reuse the technique list.

**Non-Goals:**
- Judging realism, story continuity, or whether one option beats another on every meter. The manual review covers these.

## Decisions

**1. Two entry points, one set of rules.** `parse_turn(text, expected_turn)` removes a fence, parses the JSON and calls `validate_turn(data, expected_turn)`. The loader calls `validate_turn` directly. `expected_turn` is required, because every caller knows it and an optional check is easy to forget.

**2. Raise, don't return a status.** Both functions return a `Turn` or raise `TurnRejected`, which holds a list of errors. Each error has a `rule`, a `path` such as `options.B`, and a `message` that can go into a retry prompt. A returned result object could be ignored.

**3. Pydantic for structure only.** Strict, frozen models (`Turn`, `Option`, `Effects`) that forbid extra fields check types, required fields and blank text. Limits, technique, levels and bounds are not in the models: Pydantic would report them as format errors and hide the real rule. Alternative: dataclasses with hand-written type checks, which is more code. `logs` and `options` are tuples, so an accepted turn cannot change; strict mode must be relaxed for those two containers only, because JSON gives lists.

**4. One small function per rule.** Format runs first and stops on failure, since the other rules need a complete turn. After that every rule runs and all errors are collected, so one retry can fix them together. Rule names: `turn_format`, `turn_number`, `length_limits`, `log_line`, `safe_ip`, `mitre_technique`, `trade_off`, `distinct_options`, `bounded_changes`. The number and order of options are `turn_format`; the number of log lines is `length_limits`.

**5. The fence is matched as a whole.** One anchored pattern covers the entire trimmed text. If it does not match, the text goes to the JSON parser as it is and fails there. Searching for JSON inside the text would be repair. `json.loads` can raise `RecursionError` as well as `ValueError` on hostile text; both become `turn_format`.

**6. IP detection in two steps.**
- Dotted: find every run of exactly four dot-separated numbers, also with a bracketed dot (`[.]`, `(.)`, `[dot]`, `(dot)`). It must be in plain form, start with an allowed prefix and end in 0-255. A full stop or port after it does not hide it.
- IPv6: split the text into runs of letters, digits, colons and dots, and test each run that has a colon and a digit with the standard `ipaddress` module. Testing whole runs keeps times and ARNs from matching.

**7. Files.** `app/game/turn.py` holds the models, `app/game/validator.py` the rules, errors and the technique list (ID to name). `app/game/__init__.py` exports the public names. #22 adds the descriptions.

## Risks / Trade-offs

- [Strict rules lower the first-attempt pass rate, which must reach 27 of 30] → #22 states every limit in the prompt. Likely failures are the level `ERROR`, sub-techniques, private IPs and sources with spaces.
- [Four-part version numbers are rejected as IP addresses] → Accepted; the message says to use an allowed address or remove the number.
- [An IPv6 address joined to a word by a colon, such as `src:2001:db8::1`, is missed] → Accepted; matching parts of a run would reject ARNs.
- [Messages can quote AI text] → They are for the retry prompt and logs. Player-facing errors are #23's job and must not show them.
