# Incident-Command

[![CI](https://github.com/SZ-io/Incident-Command/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/SZ-io/Incident-Command/actions/workflows/ci.yml)

A 3-turn incident-response game. AI writes each turn live or you play an offline story, code validates it and scores uptime, exposure, evidence and speed. FastAPI, Postgres, login and leaderboard. HIT course project.

## Development

Requires [uv](https://docs.astral.sh/uv/).

```sh
uv sync                                # create .venv and install dependencies
uv run pre-commit install              # enable secret scanning and ruff on commit
uv run alembic upgrade head            # create or update the database tables
uv run uvicorn app.main:app --reload   # run: http://127.0.0.1:8000/health
uv run pytest                          # test
uv run ruff check .                    # lint
```

The database is set by `DATABASE_URL` in `.env` (Postgres, for example Neon). If it is empty, a local SQLite file is used.

## Docs

- [Agent log](docs/agent-log.md): how this project is built with Claude Code
