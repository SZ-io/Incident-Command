# Incident-Command

[![CI](https://github.com/SZ-io/Incident-Command/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/SZ-io/Incident-Command/actions/workflows/ci.yml)

A 3-turn incident-response game, built with FastAPI and Postgres as a HIT course project. Code validates every turn and computes the score.

**Now:** the API has accounts, login and one offline story, with no API key needed. **The browser game cannot be played until its login screen is added in [#19](https://github.com/SZ-io/Incident-Command/issues/19).** **Planned:** the login screen, saved runs and a leaderboard (M2), then turns written live by an AI (M3). See the [roadmap](docs/roadmap.md).

## How to play

This describes the browser game, which needs the login screen of #19.

You are the Incident Commander. Start the server ([Development](#development)), open `http://127.0.0.1:8000/` and pick a story.

1. **Three turns.** Read the situation and the logs, then choose A, B or C with a click or a key. A choice is final.
2. **Four meters.** Every option improves at least one meter and worsens at least one. High uptime, evidence and speed are good; low exposure is good.
3. **Score and rank.** The score is the average of the four results, with exposure counted as 100 minus the meter. S from 90, A from 75, B from 60, C below 60. The debrief gives the lesson of each choice.

**The war room, turn 1**

![War room with four meters, the situation, log lines and options A, B and C](docs/images/war-room.png)

**After choosing A: how much each meter moved**

![Turn 2, with uptime -5, exposure +10, evidence +20 and speed +10](docs/images/meter-changes.png)

**The debrief of path A, A, C**

![Debrief with rank S, score 90, the four results, three lessons and the path](docs/images/debrief.png)

## Development

Requires [uv](https://docs.astral.sh/uv/).

```sh
git clone https://github.com/SZ-io/Incident-Command.git
cd Incident-Command
uv sync                                # create .venv and install dependencies
uv run pre-commit install              # enable secret scanning and ruff on commit
uv run alembic upgrade head            # required before running: create or update the tables
uv run uvicorn app.main:app --reload   # run: http://127.0.0.1:8000/
uv run pytest                          # test
uv run ruff check .                    # lint
```

The database is set by `DATABASE_URL` in `.env` (Postgres, for example Neon). If it is empty, a local SQLite file is used. The migration (`alembic upgrade head`) is required before the first run and after every update that adds a migration: without it, registering and logging in fail.

## Docs

- [Intent](docs/intent.md): what the game is for
- [Architecture](docs/architecture.md): the parts and how they connect
- [How it works](docs/how-it-works.md): the rules, the screens and the API, with examples
- [Roadmap](docs/roadmap.md): milestones and status
- [Verification](docs/verification/README.md): what was checked at the end of each milestone
- [Decision records](docs/adr/README.md): the main decisions and why
