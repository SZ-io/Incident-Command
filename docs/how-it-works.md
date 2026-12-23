# How it works

This page covers the two game parts that exist so far: the turn validator and the scoring.

## Turn validator

A turn is one step of the game: a short situation, some log lines and three options. The validator checks a turn and gives one of two answers:

- **Accepted:** the turn is returned unchanged.
- **Rejected:** the answer lists the broken rules and where each one was broken.

It never fixes a turn. The one thing it removes is a single Markdown code fence around the whole text.

### What it checks

First the format: valid JSON, all fields present, no extra fields, no blank text, whole-number meter changes, and options A, B and C in that order. If the format is wrong, it stops there. Otherwise it checks all the other rules:

| Rule | A turn passes if |
|---|---|
| Turn number | It is the turn that was expected: 1, 2 or 3 |
| Length | Title under 8 words, situation under 60, option text under 15, hint under 10, lesson under 30; 3-4 log lines of at most 160 characters |
| Log lines | Each looks like `[02:44:12] CRIT aws-iam: message` |
| IP addresses | All are in 203.0.113.x or 198.51.100.x, which are reserved for examples |
| Attack technique | It is one of the 8 allowed MITRE ATT&CK techniques |
| Meter changes | Each is from -25 to +25 |
| Trade-off | Every option improves at least one meter and worsens at least one (lower exposure is better) |
| Different options | No two options have the same text, and each pair differs by at least 10 points on some meter |

### Example

If option B improves every meter, the turn is rejected with:

```text
trade_off (options.B): worsens no meter; it must worsen at least one
```

## Scoring

Code computes the score, never the AI, so the same turns and choices always give the same result.

1. Every run starts with uptime 95, exposure 10, evidence 50 and speed 50.
2. After each choice, the option's changes are added. Every meter stays within 0-100, and anything beyond that is lost.
3. After the third choice, the score is the average of uptime, 100 minus exposure, evidence and speed. All four count equally, and halves are rounded up.
4. The rank comes from the rounded score: S from 90, A from 75, B from 60, and C below 60.

### Example

A player picks A, then C, then B:

| Step | Change (uptime / exposure / evidence / speed) | Uptime | Exposure | Evidence | Speed |
|---|---|---|---|---|---|
| Start | | 95 | 10 | 50 | 50 |
| Turn 1: A | -10 / -20 / 0 / +10 | 85 | 0 | 50 | 60 |
| Turn 2: C | 0 / -5 / +15 / -15 | 85 | 0 | 65 | 45 |
| Turn 3: B | -5 / -10 / +15 / +5 | 80 | 0 | 80 | 50 |

Exposure stops at 0 in turn 1. The average is (80 + 100 + 80 + 50) / 4 = 77.5, so the score is 78 and the rank is A.

## Where it is

| Part | Code | Tests | Exact rules |
|---|---|---|---|
| Turn validator | `app/game/validator.py` | `tests/test_turn_validator.py` | `openspec/specs/validation/spec.md` |
| Scoring | `app/game/scoring.py` | `tests/test_scoring.py` | `openspec/specs/game/spec.md` |

Nothing in the app calls them yet. Both are meant for AI turns and offline stories.
