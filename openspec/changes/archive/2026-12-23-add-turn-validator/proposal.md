# Proposal

## Why

Every turn, live or offline, must be checked by code before a player sees it, and no such check exists yet. Scoring, offline stories and live turns all need the turn format and validator first (issue #7).

## What Changes

- Define the turn format: turn number, title, MITRE ID, situation, log lines and three options with text, hint, meter changes and lesson note.
- Add one validator for live turns and offline stories. It rejects a bad turn and names every broken rule.
- Allow one Markdown code fence around the whole JSON of a turn and remove it before parsing. This is the only repair; the spec sentence that forbids all repair changes to say so.
- Settle the points the spec left open:
  - the turn number must be the expected one
  - meter changes are whole numbers, blank text and extra fields are rejected, and options come in the order A, B, C
  - lesson notes and log lines get length limits
  - timestamps must be real times, and a log source has no spaces
  - IPv6 and disguised IP addresses are rejected
  - MITRE IDs must match exactly, so sub-techniques are rejected

Out of scope: applying meters, score and rank (#8), the story tree and loader (#9), story content (#10), the prompt (#22), AI calls and retry (#21, #23), the 30-turn test (#27) and escaping text in the UI.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `validation`: the turn rules get exact limits for the points above, a code fence around the JSON is allowed, and the turn number is checked. The offline story, prompt and 30-turn requirements do not change.

## Impact

- Code: new modules in `app/game`, and tests. Nothing calls the validator yet.
- Dependencies: Pydantic becomes a direct dependency. It is already installed through FastAPI.
- Docs: the status line in `CLAUDE.md`, and two new entries in the design conflicts list in `docs/intent.md`.
- Later issues: #9 must keep the `next` branches outside the turn object, and #22 must state these rules in the prompt.
