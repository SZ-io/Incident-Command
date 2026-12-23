# Tasks

## 1. Test helpers

- [x] 1.1 Move `option` and `make_turn` from `tests/test_turn_validator.py` to `tests/helpers.py`; verify the validator tests pass with no other change

## 2. One story

- [x] 2.1 Add the frozen `Story`, `StoryRejected` and `parse_story` in `app/stories/loader.py`, and export them from `app/stories/__init__.py`; verify in `tests/test_stories.py` that a valid story loads unchanged and `tests/test_architecture.py` still passes
- [x] 2.2 Add the `story_format` rule; verify tests pass for a missing title, a blank intro, a `start` block and broken JSON, each naming the story and the field where there is one
- [x] 2.3 Add the `story_tree` rule; verify tests pass for a missing `CB` and an unexpected `ABC`, each named
- [x] 2.4 Pass every turn to `validate_turn` with its expected number; verify tests pass for a wrong number at `B`, for an invalid turn naming branch `AC` and option B, and for the Several problems scenario

## 3. All stories

- [x] 3.1 Add and export `load_stories`; verify with a temporary folder that IDs come from file names and that the problems of two bad stories are reported together
- [x] 3.2 Add the Check 12 test: every story in `app/stories` loads; verify it passes (the folder is empty until #10)

## 4. Docs

- [x] 4.1 Add a story format section with a small sample to `docs/how-it-works.md`, and update its intro and its "Where it is" table; verify the keys and error text match the tests
- [x] 4.2 Update `app/stories` in `docs/architecture.md` and the status line in `CLAUDE.md`; verify neither still says the package is empty
- [x] 4.3 Update item 8 of the conflicts list in `docs/intent.md`: turns are keyed by path and there is no `next`; verify it matches the spec delta
- [x] 4.4 Update `docs/roadmap.md`: #9 Done, M1 at 4 of 10 issues closed; verify the count matches the M1 table

## 5. Full check

- [x] 5.1 Verify that every scenario in the spec delta has a passing test, and that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-story-format --strict` all pass

## Workflow follow-up

- Archive the change after review, so the delta reaches `openspec/specs/validation`, then run `openspec validate --specs --strict`.
