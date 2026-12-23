# Design

## Context

See proposal.md for motivation. `app/game` has `validate_turn(data, expected_turn)`, which returns a frozen `Turn` or raises `TurnRejected` with a list of `RuleError(rule, path, message)`. `app/stories` is empty and may import `app.game`. The first caller is the game API (#11), at app startup.

## Goals / Non-Goals

**Goals:**
- A caller finds the current turn from the choices so far, with no tree walking.
- A story writer can fix a whole file from one error report.

**Non-Goals:**
- Judging continuity, realism or balance. #10 covers these with a human review and a test of all 27 paths.
- Reloading stories while the app runs.

## Decisions

**1. Path keys instead of links.** `turns` maps the choices so far to a turn: `""` for Turn 1, `"A"` for Turn 2, `"AB"` for Turn 3. The keys must be exactly the 13 paths of length 0 to 2. This one check covers the count, missing branches, loops and unreachable turns, and the expected turn number is `len(path) + 1`. Alternatives: nested `next` beside each turn, which is deeply indented and hard to review; named turns with links, which need loop and link checks.

**2. JSON.** It is the format of live turns and is in the standard library. YAML is easier to write by hand but needs a new runtime dependency.

**3. Two functions in `app/stories/loader.py`.**
- `parse_story(id: str, text: str) -> Story` checks the text of one file. Like `parse_turn`, it takes text, so broken JSON is reported the same way as any other problem.
- `load_stories(folder: Path = STORIES) -> dict[str, Story]` reads every `*.json` file in name order and returns the stories by ID. An empty folder gives an empty dict.

`Story` is a frozen dataclass with `id`, `title`, `intro` and `turns`. `turns` is a read-only mapping, because all runs share one story.

**4. One error type.** `StoryRejected` holds a list of the existing `RuleError`, so turn errors are passed on, not translated. Only the path gets a prefix, so every problem names its story and branch:

```text
turn_number (cicd-token-leak.turns["B"].turn): must be 2
```

Two rules are new: `story_format` (JSON, title, intro, extra fields) and `story_tree` (missing or unexpected branches). `load_stories` collects the errors of all files before it raises.

**5. Keep checking after a fault.** A missing title does not hide a bad turn. Two cases stop early because nothing is left to check: broken JSON, and `turns` that is not an object. A turn under an unexpected key is only reported as unexpected.

**6. Plain checks for title and intro.** They must be text and not blank, with no word limit. Two short checks in the loader are simpler than exporting the Pydantic base types from `app/game`.

## Risks / Trade-offs

- [One bad story stops the app once #11 calls the loader] → Accepted; a test loads every stored story in CI.
- [JSON silently keeps the last of two equal keys, so a duplicated branch is lost] → Accepted. A mistyped key usually leaves another branch missing, which is reported.
- [Title and intro are not checked for IP addresses] → The human review in #10 covers two short texts per story.
- [The stored-stories test passes while the folder is empty] → #10 asserts that at least one story exists; until then Check 12 is not complete.
