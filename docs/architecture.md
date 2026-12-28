# Architecture

What exists now. Planned work is in [roadmap.md](roadmap.md); exact behaviour is in `openspec/specs/`.

## Packages

| Path | Contents now |
|---|---|
| `app/main.py` | The FastAPI app: loads the stories and creates the run store at startup, adds the routes of `app/api` and `app/web`, serves the static files at `/static`, and has `GET /health` |
| `app/api` | The four game routes (`routes.py`), what they accept and return (`schemas.py`) and the runs in memory (`store.py`) |
| `app/game` | The turn format (`turn.py`), the turn validator (`validator.py`), the meters, score and rank (`scoring.py`) and the rules of one run (`run.py`) |
| `app/db` | Engine and session (`engine.py`), tables (`models.py`) and Alembic migrations |
| `app/stories` | The offline story loader (`loader.py`), which checks every turn with the validator from `app/game`, and one story, `cicd-token-leak.json` |
| `app/web` | The browser UI: `GET /` with its security headers (`routes.py`), and the page, styles, scripts and fonts (`static/`) |
| `app/auth`, `app/llm`, `app/prompts` | Empty |

## How the parts connect

An offline run, from the browser and back:

```mermaid
sequenceDiagram
    participant B as Browser (app/web)
    participant A as app/api
    participant G as app/game
    participant S as app/stories
    Note over S,G: At startup, every story turn is validated
    B->>A: POST /api/runs (story)
    A->>S: first turn
    A-->>B: run at turn 1
    loop three choices
        B->>A: POST /api/runs/{id}/choices
        A->>G: check the choice, compute the meters
        opt after choices 1 and 2
            A->>S: next turn for this path
        end
        opt after choice 3
            A->>G: score and rank
        end
        A-->>B: next turn, or the debrief
    end
```

At startup, `app/main.py` loads every story, and the loader checks each turn with the validator. A bad story stops the app.

For each choice:

1. The route in `app/api` passes the choice to the run store.
2. The store locks, finds the run and lets `app/game` check the choice and compute the new meters. The route's code adds the next turn from the story. Only then is the new run stored.
3. `schemas.py` builds the response. It leaves out the meter changes, and the lessons until the debrief.

The browser UI is plain JavaScript without a build step ([ADR 0008](adr/0008-browser-ui-without-a-build-step.md)). It uses the same four API routes as any other client:

- `api.js` is the only script that sends requests.
- `screens.js` builds each screen from the API's answer, as plain text.
- `app.js` handles clicks, keys and moves between screens. It keeps three things in `sessionStorage`, so they survive a refresh: the current run, the run before the last choice (for the meter movement) and the starting meters (for the total changes in the debrief).

[mockup/screens.html](mockup/screens.html) is the approved design: open it in a browser to see the look and texts. It is a reference, not part of the app.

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
