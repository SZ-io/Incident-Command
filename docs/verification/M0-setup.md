# M0 Setup: verification

Checked on 2026-12-23, on `main` at `4b427c7` plus the changes for issue #6.

## Delivered

| PR | Issue | What | Merged |
|---|---|---|---|
| [#1](https://github.com/SZ-io/Incident-Command/pull/1) | #3 | FastAPI app with `GET /health`, empty app packages, import-rule tests, pre-commit (gitleaks, ruff) | 2026-12-23 |
| [#2](https://github.com/SZ-io/Incident-Command/pull/2) | #4 | Five OpenSpec specs, `docs/intent.md`, design PDF | 2026-12-23 |
| [#35](https://github.com/SZ-io/Incident-Command/pull/35) | #5 | `users` and `runs` tables, Alembic migration `0001`, database tests | 2026-12-23 |
| [#36](https://github.com/SZ-io/Incident-Command/pull/36) | #6 | CI workflow (tests and lint, secret scan, strict spec validation), this file, README badge | merge date: see PR |

## Checks run locally

| Check | Result |
|---|---|
| `uv run pytest` | 30 passed |
| `uv run ruff check .` and `uv run ruff format --check .` | Clean |
| gitleaks 8.30.1 over the full git history | No leaks found |
| `openspec validate --specs --strict` (OpenSpec 2.2.0) | 5 passed |
| Setup commands from `CLAUDE.md` on a fresh clone of `main` (macOS, Python 3.12) | All work; the migration ran on SQLite and `/health` returned 200 |

## CI on GitHub

- Passed on [PR #36](https://github.com/SZ-io/Incident-Command/pull/36): `test`, `secrets` and `specs`.
- Failed as expected on [PR #37](https://github.com/SZ-io/Incident-Command/pull/37), a throwaway PR with one deliberately failing test: `test` failed, `secrets` and `specs` passed. It was closed without merging.

## Open

- The tests run on SQLite only, not on Postgres.
- The OpenRouter model is not chosen yet; it waits for the 30-turn quality test (#27).
