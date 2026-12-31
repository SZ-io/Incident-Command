# CLAUDE.md

Incident-Command is a 3-turn incident-response game (HIT course project): FastAPI and Postgres, with login and a leaderboard.
Status: M0, M1 (offline game) and M2 (accounts and data) are done and verified (`docs/verification`); M3 (live AI) has started: of it, #21 to #24 (OpenRouter client, prompt, live turns with retry, prefetch), #28 (offline stories 2 and 3) and #62 (story map, rare unlocks and sounds) are done. Of #30 (M4), the first part, the fixes of review 1, is done; it stays open for review 2. Live runs can be played if `OPENROUTER_API_KEY` is set. After the first real runs the word limits, the prompt and the retry were changed. In the last three real runs (2026-12-31), all finished, 17 of 21 turns passed on the first attempt, 2 on the automatic retry and 2 not at all. They have no AI debrief (#25) and are not for a public server until the daily limit (#26). Next are #25 + #26 + #63, then #27, then #29. In M2, #16 (register and login), #17 (saved runs and My runs), #18 (leaderboard and menu), #19 (login UI), #48 (medals and profile) and #49 (store) are done. `GET /health`, the database (`app/db`), the turn validator, run rules, scoring, medal, points and store item rules (`app/game`), the offline stories (`app/stories`: the loader and three stories), accounts and login tokens (`app/auth`), the game API with saved runs, the leaderboard, the profile, the store and the story map (`app/api`) and the browser UI (`app/web`: login, story picker, loading screen, war room, debrief, My runs, an opened saved run, the leaderboard, the profile, the store, the story map in `map.js`, sounds and rare unlocks in `effects.js`, and the menu) work. CI runs tests on SQLite, the database tests on Postgres 18, lint, a secret scan and spec validation. At most 15 requests use the database at once and bodies are limited (`app/api/limits.py`, `docs/adr/0012-limits-on-requests.md`). Every run route needs a login token, so the database must be migrated before running. A finished run is saved in the database before the player sees the result. A path that loses money caps the rank (field `money` of a story), never the score. Medals, points and the two secrets of the store are worked out from saved runs, never stored; purchases are stored (`docs/adr/0011-points-and-purchases.md`). Uploaded pictures are public at a random address (`docs/adr/0010-public-addresses-for-uploaded-pictures.md`). Runs in progress live in memory, so run one server process (`docs/adr/0007-runs-in-memory.md`). Live turns are written by tasks in the event loop (`app/api/live.py`), which never touch a run, a lock or the database; routes never wait for them, and the page asks every second (`docs/adr/0014-live-turns-in-the-background.md`).

## Design constraints

- **Two story sources:** each turn is written live by an AI or comes from an offline story. The game must be playable without the AI.
- **Code is the authority, not the AI:** the AI writes the turn; code validates it and computes the score.
- **Four score dimensions:** uptime, exposure, evidence and speed.
- **No AI call while holding a database place, a thread or a run's lock** (ADR 0012). `CurrentUser` and `DbSession` hold a place until the route returns.
- A route reaches the database only through `DbSession`.
- API keys and database URLs come from environment variables (`.env.example`, `SECURITY.md`).

## Commands

```sh
uv sync                                          # create .venv and install dependencies
uv run pre-commit install                        # once per clone: gitleaks and ruff on commit
uv run alembic upgrade head                      # required before running; DATABASE_URL (default: local SQLite file)
uv run uvicorn app.main:app --reload             # run
uv run pytest                                    # all tests
uv run pytest tests/test_health.py::test_health  # single test
sh scripts/test_postgres.sh                      # database tests on Postgres 18; needs Docker, takes pytest arguments
uv run ruff check .                              # lint
uv run python -m app.llm                         # one real AI call, costs money: only by hand, ask the user first
uv run pre-commit run --all-files                # all hooks (tracked files only)
```

## Layout

- `app/api`: HTTP routes, the limits on requests and the background writing of live turns; api routes stay thin
- `app/game`: turn validation, rules, scoring, medals, points and store items; pure Python
- `app/stories`: offline stories
- `app/llm`: OpenRouter client (`docs/adr/0013-openrouter-client.md`)
- `app/prompts`: AI prompt text, built from the constants of `app/game`
- `app/db`: database models, queries and migrations
- `app/auth`: login, password hashing and tokens
- `app/web`: browser UI
- `scripts`: the Postgres test run

Import rules (the first four are enforced by `tests/test_architecture.py`):
- `app/game` imports no other app package, nor fastapi, sqlalchemy or httpx
- Only `app/llm` imports httpx
- Only `app/db` imports sqlalchemy
- No import cycles between app packages
- Import from a package, not its files

## Review focus

- Password hashing and token expiry
- Users see only their own runs: every run query is filtered by user, except the leaderboard, which never returns a path, run ID or user ID
- The secret medal's name and rule reach only a user who earned it, and those of the two store secrets only a user who unlocked them
- A purchase locks the user's row before it reads: never charged twice, never a negative balance
- The letter of the sound option and the ideas of the mistakes (`Theme.sound`, `mistakes`) never reach an answer, a log line or the page
- The API key never reaches the browser; AI text is escaped in the UI
- Per-user live-run limit
- Validator and scoring match the OpenSpec scenarios
- AI errors, exhausted retries and prefetch races

## Workflow

- Never commit or push unless the user runs `/ship` or asks. Normal merge, 2-4 logical commits per PR.
- One issue = one OpenSpec change = one branch = one fresh session.
- Every PR updates the docs it affects, including the status in `docs/roadmap.md`.
- Same error twice: stop and rewrite the spec.
- Only 2 big reviews (after M2 and M3), one fix pass each. Warn the user before big builds and reviews.
- Mock OpenRouter in tests. Use `@path` instead of searching. Reply in one language per message.
