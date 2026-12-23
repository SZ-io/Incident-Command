# 0001: Python and FastAPI

**Context:** the course requires an API, a database and login (`docs/intent.md`).

**Decision:** write the app in Python 3.12 or newer with FastAPI. uv manages the dependencies.

**Why:** FastAPI is a small, fast Python API framework that works with Pydantic, which validates the turns.

**Considered:** TypeScript, rejected because the approved plan and the existing code are Python.

**Consequences:**
- Pydantic checks the structure of a turn, in `app/game`.
- `app/game` does not import FastAPI, so the game rules can be tested without a server.
