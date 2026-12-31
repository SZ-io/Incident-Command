# Incident-Command

[![CI](https://github.com/SZ-io/Incident-Command/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/SZ-io/Incident-Command/actions/workflows/ci.yml)

A 3-turn incident-response game, built with FastAPI and Postgres as a HIT course project. Code validates every turn and computes the score.

**Now:** a browser game with accounts, login, saved runs, a leaderboard, medals, a profile page, a store, a story map and three offline stories, with no API key needed. With a key, it also offers live runs, where an AI writes each turn. **Planned:** a debrief written by the AI, and a daily limit for live runs (M3). See the [roadmap](docs/roadmap.md).

## How to play

You are the Incident Commander. Start the server ([Development](#development)), open `http://127.0.0.1:8000/`, create an account and pick a story. There is no password reset, so keep the password safe.

1. **Three turns.** Read the situation and the logs, then choose A, B or C with a click or a key. A choice is final.
2. **Four meters.** Every option improves at least one meter and worsens at least one. High uptime, evidence and speed are good; low exposure is good.
3. **Score and rank.** The score is the average of the four results, with exposure counted as 100 minus the meter. S from 90, A from 75, B from 60, C below 60. If your choices lose money, the rank is at most C, and if the money may be lost, at most B. The debrief gives the lesson of each choice.
4. **My runs.** Every finished run is saved. "My runs", in the menu above every screen, lists yours, and "Open" shows the result and lessons again. Nobody else can open them. "Story map" shows which of the 27 endings of each story you have found.
5. **Leaderboard.** It shows the best run of each player, at most 20 players. If two scores are equal, the earlier run comes first. Every logged-in player sees the usernames, pictures, frames and displayed medals on it, but never the choices.
6. **Medals and profile.** Finished runs earn medals, also runs from before the medals existed. One medal is a secret. On "Profile" you choose the medal and the picture that stand beside your name: one of eight ready-made pictures, one from the store, or your own. Anyone who has the random address of an uploaded picture can open it.
7. **Store.** Finished runs earn points, also runs from before the store existed. An offline story pays only what you add to your best score in it. On "Store" you buy pictures and frames with them, in two presses. There are no refunds and no real money. Two more things are not for sale. Find out how to unlock them.

8. **Live incident.** Only if the server has a [key](#live-mode). An AI writes each turn from your choices, so no two runs are the same. If it fails, "Try again" writes the same turn again, at most 3 times for each turn.

The game has quiet sounds, and a few rare unlocks have an animation. "Mute sounds" in the menu turns the sounds off.

**Creating an account**

![The name of the game beside the Create account tab, with a username, a password and their rules](docs/images/login.png)

**The war room, turn 1**

![War room with the menu above it: Play, My runs, Leaderboard, Profile, Store, the username, mute and log out. Below it four meters, the situation, log lines and options A, B and C](docs/images/war-room.png)

**After choosing A: how much each meter moved**

![Turn 2, with uptime -5, exposure +10, evidence +20 and speed +10](docs/images/meter-changes.png)

**The debrief of path A, A, C**

![Debrief with rank S, score 90, +90 points, six earned medals, the four results, three lessons and the path](docs/images/debrief.png)

**My runs**

![My runs with two finished runs, each with its rank, score, story, time, path and an Open button](docs/images/my-runs.png)

**The story map**

![The story map of Mailbox takeover with 11 of 27 endings found: a tree with the rank on each found ending and a question mark on the others, and a window with the three choices that led to rank S](docs/images/story-map.png)

**The profile**

![Dana's profile: a picture in a green frame, Displaying: Good call, 4 runs, best score 90 and 8 of 10 medals. Below it all medals, with Casebook earned and the locked ones grey, eight pictures and Upload your own](docs/images/profile.png)

**The store**

![The store with 40 points: 12 pictures with their prices, four frames around Dana's picture with Neon frame in use, and two secrets shown as three question marks](docs/images/store.png)

**The leaderboard**

![Leaderboard with places 1 to 3 large, each with a picture and a medal and two of them in a frame, the word You on Dana's place, and places 4 to 6 as rows](docs/images/leaderboard.png)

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

The database is set by `DATABASE_URL` in `.env` (Postgres, for example Neon). If it is empty, a local SQLite file is used. The migration (`alembic upgrade head`) is required before the first run and after every update that adds a migration: without it, registering, logging in and saving runs fail.

### Live mode

**Live mode is not ready for a public server until [#26](https://github.com/SZ-io/Incident-Command/issues/26):** there is no limit for each player yet, so anybody with an account could use up the key.

1. Create a key at [openrouter.ai](https://openrouter.ai/settings/keys) and set a credit limit of $5 on it. The game can't set this limit.
2. Copy `.env.example` to `.env`, if you have none, and set `OPENROUTER_API_KEY`. Never commit `.env`.
3. `OPENROUTER_MODEL` can stay empty. The default is `deepseek/deepseek-v4.1-flash`. Calls go only to providers that ask for at most $0.30 for a million input tokens and $1.20 for a million output tokens, so a more expensive model fails.
4. Check the key and the model with one tiny real call. It costs a small part of a cent:

   ```sh
   uv run python -m app.llm
   ```

5. Start the server again. The list now has "Live incident" at the top. If not, the log says why.

The AI does not always keep the rules. A rejected turn is written once more by itself, and after that the page offers "Try again". See the [real runs](docs/verification/M3-live-ai.md).

A normal run costs at most about 1 cent. Without a key, everything else works as before.

## Docs

- [Intent](docs/intent.md): what the game is for
- [Architecture](docs/architecture.md): the parts and how they connect
- [How it works](docs/how-it-works.md): the rules, the screens and the API, with examples
- [Roadmap](docs/roadmap.md): milestones and status
- [Verification](docs/verification/README.md): what was checked at the end of each milestone
- [Decision records](docs/adr/README.md): the main decisions and why
