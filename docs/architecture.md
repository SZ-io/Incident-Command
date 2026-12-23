# Architecture

What exists now. Planned work is in [roadmap.md](roadmap.md); exact behaviour is in `openspec/specs/`.

## Packages

| Path | Contents now |
|---|---|
| `app/main.py` | The FastAPI app, with one route: `GET /health` |
| `app/game` | The turn format (`turn.py`), the turn validator (`validator.py`) and the meters, score and rank (`scoring.py`) |
| `app/db` | Engine and session (`engine.py`), tables (`models.py`) and Alembic migrations |
| `app/stories` | The offline story loader (`loader.py`), which checks every turn with the validator from `app/game`, and one story, `cicd-token-leak.json` |
| `app/api`, `app/auth`, `app/llm`, `app/prompts`, `app/web` | Empty |

The parts are not connected yet: no route uses the validator, the scoring, the story loader or the database.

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
