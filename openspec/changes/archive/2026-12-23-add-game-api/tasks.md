# Tasks

## 1. The run

- [x] 1.1 Add the frozen `Run` with `choose` and `with_turn`, and `ChoiceRejected`, in `app/game/run.py`, and export them from `app/game`; verify in `tests/test_run.py` that A, A, C gives the meters in design.md, and that `tests/test_architecture.py` still passes
- [x] 1.2 Reject an option other than A, B or C, a wrong turn, a repeated choice and a choice after the end; verify tests show `ChoiceRejected` and an unchanged run for each

## 2. The store

- [x] 2.1 Add `RunStore` in `app/api/store.py` with add, get and an atomic `update`; verify in `tests/test_api.py` that two identical choices from two threads give one success and one rejection, and that a failed update stores nothing
- [x] 2.2 Keep only the newest 1,000 runs; verify a test shows the oldest run dropped and the newer ones kept
- [x] 2.3 Write `docs/adr/0007-runs-in-memory.md`, "Runs in progress live in memory", with the alternatives and the one-process limit, and add it to `docs/adr/README.md`, including the "All six" line; verify the index link works

## 3. The routes

- [x] 3.1 Load the stories and create the store at startup in `app/main.py`; verify a test shows a bad story stops startup and `GET /health` still works
- [x] 3.2 Add the response models in `app/api/schemas.py` and `GET /api/stories` in `app/api/routes.py`, and add the router to the app; verify a test shows each story has only its ID, title and intro
- [x] 3.3 Add `POST /api/runs` and `GET /api/runs/{run_id}`; verify tests for the first turn, the starting meters, an unknown story, an unknown run and a malformed run ID
- [x] 3.4 Add `POST /api/runs/{run_id}/choices` with the score, rank and debrief; verify a test plays A, A, C to score 90 and rank S with no API key set, and another shows the lessons of A, C, B in turn order
- [x] 3.5 Return 422 and 409 as in design.md; verify tests for option `D`, a wrong turn, a repeated choice and a choice after the end, each followed by a `GET` that shows the run unchanged
- [x] 3.6 Add a section to `docs/how-it-works.md` with the four routes and a short example, and update its intro and "Where it is" table; verify the example matches the A, A, C test

## 4. Rules across whole runs

- [x] 4.1 Test all 27 paths through the API: no response has an `effects` key, no lesson text appears before the end, and the last response has only the three chosen lessons; verify it passes
- [x] 4.2 Test Check 8 through the API (same path twice, same meters, score and rank), raw exposure on a path that does not end at 0 or 50, two runs that do not affect each other, and a restart that loses a run; verify all pass

## 5. Status docs

- [x] 5.1 Update `docs/architecture.md` (packages, how the parts connect, runs in memory) and the status in `CLAUDE.md`; verify neither says `app/api` is empty or the parts are not connected
- [x] 5.2 Update the outdated lines in ADR 0004, its row in the ADR index, and `docs/intent.md` ("Nothing here is built yet"), and add the offline debrief list to the conflicts in `docs/intent.md`; verify each matches the code
- [x] 5.3 Update `docs/roadmap.md`: #11 Done, M1 at 6 of 10 issues closed; verify the count matches the M1 table

## 6. Full check

- [x] 6.1 Verify that every new or changed scenario in the spec delta has a passing test, and that `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .` and `openspec validate add-game-api --strict` all pass

## Workflow follow-up

- Archive the change after review, so the delta reaches `openspec/specs/game`, then run `openspec validate --specs --strict`.
