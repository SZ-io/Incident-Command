# Design

## Context

See proposal.md for motivation. `app/game` has the frozen `Turn` (with effects and lessons), `START`, `apply_effects`, `score` and `rank`. `load_stories()` returns read-only stories whose turns are keyed by the choices so far. `runs` in `app/db` holds finished runs only. `app/api` is empty, and `app/main.py` has only `GET /health`.

The `runs` and `game` specs require login to play. There are no accounts yet, so this change does not enforce it: **#16 adds login**, and the app is not deployed before then.

## Goals / Non-Goals

**Goals:**
- Login (#16), saving (#17) and live turns (#23) add to this code without a rewrite.
- A rejected choice cannot leave a run half changed.

**Non-Goals:**
- Stopping all cheating. The story files are public in the repo, and a player can replay a story.
- Running more than one server process.

## Decisions

**1. Runs in progress live in memory.** `RunStore` holds runs by ID with one lock and keeps the newest 1,000, finished ones included, so a refreshed debrief still works. Alternatives:
- A database table survives restarts, but needs a migration and cleanup, and prefetch (#24) is lost in a restart anyway.
- The browser sending its path needs no storage, but lets a player undo choices, and live turns would have to be signed and hidden from the player.

ADR 0007 records this decision.

**2. A frozen `Run` in `app/game/run.py`.** It holds `id`, `mode`, `story_id` (a label only, none for live runs), `turns` (those shown so far), `path` and `meters`.
- `choose(turn, option)` returns a new `Run` with the new path and meters, or raises `ChoiceRejected`. The current turn is `len(path) + 1`.
- `with_turn(turn)` returns a new `Run` with the next turn added. The caller finds that turn, so `Run` knows nothing about stories, and a live turn can arrive later (#23).

Because `Run` never changes, a rejected choice leaves the stored run as it was.

**3. One atomic update.** `RunStore.update(run_id, change)` reads the run, calls `change(run)` and stores the result, all under the lock. If `change` raises, nothing is stored. Two identical choices at the same moment therefore give one success and one rejection. #17 can save the finished run inside `change`, before memory is updated.

**4. Four routes, one run shape.**

| Method and path | Request | Success | Errors |
|---|---|---|---|
| `GET /api/stories` | none | 200, list of `{id, title, intro}` | none |
| `POST /api/runs` | `{story_id}` | 201, run | 404 story, 422 |
| `GET /api/runs/{run_id}` | none | 200, run | 404 run, 422 malformed ID |
| `POST /api/runs/{run_id}/choices` | `{turn, option}` | 200, run | 404 run, 409, 422 |

- 409 means the choice is not for the current turn, or the run is finished. The browser then reloads the run.
- 422 is an option other than A, B or C, a turn other than 1, 2 or 3, or an unexpected field.
- Errors use FastAPI's `{"detail": ...}`.

Every run response has the same fields:

```text
id, mode, status, story {id, title}, path, meters {uptime, exposure, evidence, speed}
turn    {number, title, mitre {id, name}, situation, logs, options [{id, text, hint}]}, null when finished
result  {score, rank, debrief {lessons [{turn, title, option, text, lesson}]}}, null while playing
```

`status` is `playing` or `finished`. The MITRE name comes from `MITRE_TECHNIQUES`.

A repeated choice gets 409 rather than the earlier answer, because the spec rejects any choice that is not for the current turn.

**5. Response models are separate from `Turn`.** `app/api/schemas.py` builds each response field by field and has no field for effects. Excluding fields from `Turn` was rejected: one forgotten exclusion would leak them.

**6. Stories and the store are created at startup.** The startup hook in `app/main.py` calls `load_stories()` and creates an empty `RunStore`, both kept on `app.state`. `StoryRejected` is not caught, so a bad story stops the app. Tests get a fresh store each time they start the app.

**7. Worked example.** Story `cicd-token-leak`, path A, A, C:

| Step | Uptime | Exposure | Evidence | Speed |
|---|---|---|---|---|
| Start | 95 | 10 | 50 | 50 |
| Turn 1: A | 90 | 20 | 70 | 60 |
| Turn 2: A | 80 | 5 | 75 | 80 |
| Turn 3: C | 95 | 0 | 95 | 70 |

Score 90, rank S.

**What later issues add**
- #16: a login check on the run routes, and `user_id` on `Run`.
- #17: 404 for another user's run, the finish time, and the insert.
- #23: `mode` in the start request (missing means offline), a retry route, and the statuses `writing` and `failed`.
- #25: "went well" and "to improve" beside `lessons` in `debrief`.
- #26: a small table for the daily count, because memory would reset it.

## Risks / Trade-offs

- [More than one server process makes runs seem to vanish] → ADR 0007 states the limit, and #31 sets one worker.
- [A restart loses runs in progress] → Accepted; the player gets 404 and starts again.
- [Anyone who can reach the API can play, and can push older runs out of memory] → No deployment before #16.
- [A later change returns a `Turn` directly and leaks effects] → A test checks every response on all 27 paths.
