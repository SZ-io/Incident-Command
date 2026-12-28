# Agent log

How this project is built with Claude Code, one entry per finished issue, in the order they were merged.

The flow for each issue: Claude Code surveys the repo without changing it, the change goes through OpenSpec (propose, apply, archive), and it ends in a PR. Claude proposed the decisions in the survey, and I approved or changed them before the build. I approve every plan and every merge.

The first archived OpenSpec change is #7. Issues #3-#6 (setup) and #39 (docs) have none. "Decision" without a name means the sources record the decision but not who made it.

## #3 Repo scaffold and secret scanning (2026-12-23)

- **Asked:** a working FastAPI scaffold with secret scanning.
- **Done:** `GET /health`, the empty `app/` packages, import-rule tests, and gitleaks and ruff on commit. [PR #1](https://github.com/SZ-io/Incident-Command/pull/1)
- **Decision:** Python and FastAPI; TypeScript was rejected ([ADR 0001](adr/0001-python-fastapi.md)).
- **Checked:** 12 tests passed and ruff was clean. Gitleaks blocked a staged fake secret.

## #4 OpenSpec specs and project intent (2026-12-23)

- **Asked:** specs and project intent only, no app code.
- **Done:** five specs with the 12 checks as labelled scenarios, `docs/intent.md` and the design PDF. [PR #2](https://github.com/SZ-io/Incident-Command/pull/2)
- **Decision:** the choice of OpenRouter model waits for the 30-turn quality test.
- **Checked:** strict spec validation (5 passed), 12 tests passed, ruff clean.

## #5 Database and migrations (2026-12-23)

- **Asked:** a database connection, and tables for users and finished runs.
- **Done:** `app/db` with the `users` and `runs` tables, and the first Alembic migration. [PR #35](https://github.com/SZ-io/Incident-Command/pull/35)
- **Decision:** Neon for Postgres, SQLite for local work and tests ([ADR 0002](adr/0002-neon-and-sqlite.md)).
- **Correction:** the merge policy changed from squash to normal merge, with 2-4 logical commits per PR ([ADR 0006](adr/0006-normal-merge.md)).
- **Checked:** 30 tests passed on SQLite, not on Postgres; ruff clean.

## #6 CI and M0 verification (2026-12-23)

- **Asked:** CI for tests, lint, secrets and specs, and a check of the M0 milestone.
- **Done:** a CI workflow with three jobs, and the [M0 verification](verification/M0-setup.md). [PR #36](https://github.com/SZ-io/Incident-Command/pull/36)
- **Decision:** CI runs with no keys or database URL.
- **Checked:** CI passed on the PR and failed as expected on a throwaway PR with a failing test ([#37](https://github.com/SZ-io/Incident-Command/pull/37)). The setup commands worked on a fresh clone.

## #7 Turn schema and validator (2026-12-23)

- **Asked:** one turn format and one validator for live turns and offline stories.
- **Done:** strict turn models, and a validator that names every broken rule. [PR #38](https://github.com/SZ-io/Incident-Command/pull/38), [design](../openspec/changes/archive/2026-12-23-add-turn-validator/design.md)
- **Decision:** bad turns are rejected, not repaired ([ADR 0003](adr/0003-code-validates-the-ai.md)).
- **Correction:** the spec forbade all repair; it now allows removing one code fence around the whole JSON.
- **Checked:** 153 tests passed, including Check 9; ruff clean, 5 specs valid. The PR lists two known gaps.

## #39 Roadmap and docs skeleton (2026-12-23)

- **Asked:** a first short version of the project docs, describing only what exists.
- **Done:** the roadmap, architecture, how-it-works, six ADRs, a bug list and a verification index. [PR #40](https://github.com/SZ-io/Incident-Command/pull/40)
- **Decision:** every PR updates the docs it affects, including the roadmap status.
- **Checked:** tests and lint passed locally.

## #8 Scoring (2026-12-23)

- **Asked:** turn a player's choices into meters, a score and a rank, in code and not by the AI.
- **Done:** `app/game/scoring.py`, the same for offline and live runs. [PR #41](https://github.com/SZ-io/Incident-Command/pull/41), [design](../openspec/changes/archive/2026-12-23-add-scoring/design.md)
- **Decision:** equal weights, and starting meters fixed in code. The design PDF gives no weights and puts the starting meters in each story.
- **Checked:** 179 tests passed (26 new, including Check 8); ruff and strict spec validation passed.

## #9 Story format and loader (2026-12-23)

- **Asked:** a file format for offline stories, and a loader that checks every story.
- **Done:** one JSON file per story with 13 turns, and a loader that lists every problem it finds. [PR #42](https://github.com/SZ-io/Incident-Command/pull/42), [design](../openspec/changes/archive/2026-12-23-add-story-format/design.md)
- **Decision:** turns are stored under the choices that lead to them, not nested with `next` as in the design PDF. One bad story fails the whole load.
- **Checked:** 208 tests passed (29 new); lint and strict spec validation passed. Check 12 had no stories to check yet.

## #10 Offline story 1 (2026-12-23)

- **Asked:** a first offline story, so the game can be played without the AI.
- **Done:** "CI/CD token leak", with 13 situations, 27 paths and a lesson for every option. [PR #43](https://github.com/SZ-io/Incident-Command/pull/43), [design](../openspec/changes/archive/2026-12-23-add-story-cicd-token-leak/design.md)
- **Decision:** every stored story needs at least one path to rank S and one to rank C. A test enforces this, not the loader.
- **Checked:** I read and approved all 13 situations. 209 tests passed; ruff, strict spec validation and gitleaks were clean.

## #11 Game API (2026-12-23)

- **Asked:** play an offline story from start to end through the API.
- **Done:** four routes to list stories, start a run, read it and make a choice. [PR #44](https://github.com/SZ-io/Incident-Command/pull/44), [design](../openspec/changes/archive/2026-12-23-add-game-api/design.md)
- **Decision:** runs in progress live in memory, so the app runs as one process and a restart loses them ([ADR 0007](adr/0007-runs-in-memory.md)). No deployment before login (#16).
- **Checked:** 284 tests passed (75 new); lint and strict spec validation passed. One run was also played with curl on a real server.

## #45 Agent log (2026-12-28)

- **Asked:** a short record of how this project is built with Claude Code, docs only.
- **Done:** this log, with one entry per finished issue, linked from the README. [Issue #45](https://github.com/SZ-io/Incident-Command/issues/45)
- **Decision:** every PR adds its entry here. Entries use only the git log, PR descriptions, archived OpenSpec changes, ADRs and verification files.
- **Correction:** the intro now says who proposed the decisions and who approved them.
- **Checked:** all links work, 284 tests passed, ruff clean.
