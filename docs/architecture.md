# Architecture

What exists now. Planned work is in [roadmap.md](roadmap.md); exact behaviour is in `openspec/specs/`.

## Packages

| Path | Contents now |
|---|---|
| `app/main.py` | The FastAPI app: loads the stories and creates the run store at startup, adds the routes of `app/api`, and has `GET /health` |
| `app/api` | The four game routes (`routes.py`), what they accept and return (`schemas.py`) and the runs in memory (`store.py`) |
| `app/game` | The turn format (`turn.py`), the turn validator (`validator.py`), the meters, score and rank (`scoring.py`) and the rules of one run (`run.py`) |
| `app/db` | Engine and session (`engine.py`), tables (`models.py`) and Alembic migrations |
| `app/stories` | The offline story loader (`loader.py`), which checks every turn with the validator from `app/game`, and one story, `cicd-token-leak.json` |
| `app/auth`, `app/llm`, `app/prompts`, `app/web` | Empty |

## How the parts connect

At startup, `app/main.py` loads every story, and the loader checks each turn with the validator. A bad story stops the app.

For each choice:

1. The route in `app/api` passes the choice to the run store.
2. The store locks, finds the run and lets `app/game` check the choice and compute the new meters. The route's code adds the next turn from the story. Only then is the new run stored.
3. `schemas.py` builds the response. It leaves out the meter changes, and the lessons until the debrief.

Runs live in the memory of one server process, not in the database ([ADR 0007](adr/0007-runs-in-memory.md)). No route uses the database yet, and there is no login.

## Import rules

Enforced by `tests/test_architecture.py`:

- `app/game` imports no other app package, nor fastapi, sqlalchemy or httpx.
- Only `app/llm` imports httpx.
- Only `app/db` imports sqlalchemy.
- There are no import cycles between app packages.

By convention, not tested: import from a package, not its files.

## Database

`DATABASE_URL` selects the database. If it is empty, the app uses a local SQLite file, `incident_command.db`. Migration `0001` creates both tables.

**`users`**

| Column | Notes |
|---|---|
| `id` | Integer, primary key |
| `username` | Up to 20 characters, unique in any letter case |
| `password_hash` | Up to 255 characters |

**`runs`** (finished runs only)

| Column | Notes |
|---|---|
| `id` | UUID, primary key |
| `user_id` | The owner, foreign key to `users.id`, indexed |
| `path` | The three choices, such as `ACB` |
| `uptime`, `exposure`, `evidence`, `speed` | Final meters, 0-100 |
| `score` | 0-100 |
| `rank` | `S`, `A`, `B` or `C` |
| `mode` | `live` or `offline` |
| `finished_at` | Time with zone, stored as UTC |
