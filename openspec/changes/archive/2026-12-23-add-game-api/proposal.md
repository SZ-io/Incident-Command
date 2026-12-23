# Proposal

## Why

The validator, the scoring and the first offline story work, but nothing connects them, so the game cannot be played (issue #11). The war room and debrief screens (#12, #13) both wait for this API.

## What Changes

- Add four routes: list the stories, start an offline run, read a run, and make a choice.
- Load every story when the app starts. A bad story stops the app.
- Return the score, rank and debrief after the third choice.
- Reject a choice for any turn but the current one, a choice after the end, and an unknown run or story, without changing any run.
- Keep runs in progress in server memory, newest 1,000 only.

Decided:
- **A restart loses runs in progress.** A run takes about 90 seconds; the player starts a new one.
- **Effects are never sent, and lessons only in the debrief.** The screens need only the meters.
- **Exposure is returned raw.** Only the debrief screen reverses it (#13).
- **The offline debrief is one list of three lessons**, not "went well" and "to improve", because one lesson often mixes both.
- **No login yet.** The specs keep requiring it; #16 adds it.

Out of scope: UI (#12, #13), login (#16), saving runs (#17), leaderboard (#18), live AI (#21-#25), rate limits (#26) and deployment (#31).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `game`: "Three-turn run" also covers a repeated choice and a choice after the end; "Offline debrief" defines the list. New requirements cover unknown runs and stories, runs lost in a restart, hidden effects and lessons, and raw exposure.

## Impact

- Code: new `app/game/run.py`, `app/api/schemas.py`, `app/api/store.py` and `app/api/routes.py`; changes to `app/main.py` and the `__init__.py` of both packages.
- API: four new routes under `/api`. `GET /health` is unchanged.
- Dependencies and database: no changes.
- Docs: `CLAUDE.md`, `docs/architecture.md`, `docs/how-it-works.md`, `docs/roadmap.md`, `docs/intent.md`, a new ADR 0007, the ADR index and ADR 0004.
