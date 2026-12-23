# Tasks

## 1. Story

- [x] 1.1 In `tests/test_stories.py`, make the Check 12 test also require at least one stored story, and update its comment; verify it fails while the folder is empty
- [x] 1.2 Write `app/stories/cicd-token-leak.json` from design.md: title, intro and 13 turns, with the sample turn, option texts and effects unchanged; verify the Check 12 test passes
- [x] 1.3 Add a test that plays all 27 paths of each stored story with the real scoring code and requires an S and a C path; verify it passes, and that it fails when the S paths are temporarily broken
- [x] 1.4 Compare the story with design.md using a temporary script outside the repo; verify that all 39 option texts and effects and all 27 scores match

## 2. Continuity and safety

- [x] 2.1 List every name, address and time per branch with a temporary script; verify they match design section 6
- [x] 2.2 Read the nine routes to Turn 3 in order; verify each one against the role and package rules in design section 3, and fix what does not fit
- [x] 2.3 Run gitleaks on the story file; verify it finds nothing

## 3. Docs

- [x] 3.1 Update `docs/how-it-works.md`: the story exists, the S and C rule and where it is tested; reword the error example so it does not describe the real story as broken; verify no "no stories yet" is left
- [x] 3.2 Update `app/stories` in `docs/architecture.md` and the status line in `CLAUDE.md`; verify neither says there are no stories
- [x] 3.3 Update `docs/roadmap.md`: #10 Done, M1 at 5 of 10 issues closed; verify the count matches the M1 table

## 4. Full check

- [x] 4.1 Verify that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-story-cicd-token-leak --strict` all pass
- [x] 4.2 The user reads all 13 turns for realism and continuity; verify they approve, and rerun 1.4 and 4.1 after any fix

## Workflow follow-up

- Archive the change after the user's approval, so the delta reaches `openspec/specs/validation`, then run `openspec validate --specs --strict`.
