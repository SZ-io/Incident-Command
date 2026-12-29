# Design

## Context

See proposal.md for motivation and `specs/` for the exact behavior. This file repeats what the survey found, because the build runs in a session that has not seen it.

What exists now, on `feat/saved-runs` (made from `main` at 115fdc7):
- **Database** (`app/db`): `Run` in `models.py` has every column except the story ID, and nothing writes to it. `accounts.py` shows the style to follow: functions that write also commit, and `add_user` inserts without looking first. `get_session` gives one session per request, and the login check uses that same session.
- **Two classes named `Run`:** `app.game.Run` is a run being played (frozen: every choice returns a new one), and `app.db.Run` is a saved record. Import the second one as `SavedRun` in `app/api`.
- **Memory** (`app/api/store.py`): `RunStore` keeps the newest 1,000 runs, finished ones too. One lock covers the whole of `update()`, including the function that makes the choice.
- **Routes** (`app/api/routes.py`): `make_choice` checks the choice and adds the next turn inside `runs.update(...)`. A run that this user does not have raises `RunNotFound` and gives 404.
- **Lessons** are built in `schemas.result_view` from `run.turns` and `run.path`.
- **Browser** (`app/web/static`): `app.js` keeps the current run in memory and in `sessionStorage`. `act()` disables every button in `#game`, and only a new screen brings them back. The page has one address, so Back leaves the game.
- **The browser needs no change for a failed third choice.** Any status except 401, 404 and 409 already shows "Can't reach the server. Your choice may not have been counted.", and "Try again" reads the run and never sends the choice again. A 409 reads the run and adds "That choice was already counted."

Tried in a scratch copy, not in the repo:
- Path A, A, C of `cicd-token-leak` gives uptime 95, exposure 0, evidence 95, speed 70, score 90 and rank S.
- Migration `0003` below works in SQLite, up and down, and keeps every old rule. For Postgres only the generated SQL was read; it was not run.
- If the new rule fails on an old row in SQLite, a table `_alembic_tmp_runs` stays behind, and the next `upgrade` fails even after the row is fixed. So the migration looks for such rows first.
- While another connection holds `BEGIN IMMEDIATE` on the SQLite file, reads work and a write fails after about 5 seconds. This is an easy way to make only the save fail.

## Goals / Non-Goals

**Goals:**
- A player never sees a result that is missing from My runs.
- #18, #48 and #49 can work from the saved records and reuse the page addresses.

**Non-Goals:**
- Any change in `app/game`, `app/stories`, `app/auth` or `index.html`.
- An index for the leaderboard (#18), or a points column (#49).
- A faster game when the whole database is slow. Every request with a login already needs a query.
- A JavaScript test runner. ADR 0008 decides this again at #23.

## The third choice, in order

1. The login check finds the user, with the request's session.
2. `RunStore.update()` finds the run of this user under the shared lock, then lets that lock go.
3. It takes the lock of this run.
4. `run.choose()` checks the choice and computes the new run. A bad choice raises `ChoiceRejected`: 409, nothing saved.
5. `save_finished()` takes the time (`datetime.now(UTC)`), computes the score and rank, and builds the record.
6. `save_run()` inserts it and **commits**.
7. Only now does memory get the finished run, and the run's lock is free again.
8. The answer is built and sent.

Choices 1 and 2 skip steps 5 and 6. They write nothing to the database.

The heart of `make_choice`:

```python
def change(run: Run) -> Run:
    after = run.choose(body.turn, body.option)
    if not after.finished:
        return after.with_turn(stories[after.story_id].turns[after.path])
    path = save_finished(session, after)  # the path of the record that counts
    return run.choose(body.turn, path[-1])


...
if run.path[-1] != body.option:  # an earlier save had another option
    raise HTTPException(409, "the run is finished")
```

`save_run(session, record)` returns the path of the record that counts:
- The insert works: the path of this record. Read it **before** the commit, because a commit makes SQLAlchemy load the row again, and that second query could fail.
- `IntegrityError`: roll back, then look for a record with this ID and this user. If there is one, return its path. If not, raise `SaveFailed`.
- Any other `SQLAlchemyError`: roll back and raise `SaveFailed`. The route answers 503. Log one warning with the run ID and the type of the error.

A commit or a rollback also makes the session's `User` load again, so take `user.id` into a variable before the update.

## Reading one run, in order

1. The user's run is in memory and finished: return it.
2. Otherwise look for the user's record with this ID. If there is one, return the saved result.
3. Otherwise return the run in progress from memory, or 404.

Step 2 comes before step 3 because a record can exist while memory is still at Turn 3 (a save the server did not notice). Without it, My runs would list a run that cannot be opened. It costs one short query on a refresh or "Try again" during a run.

## Failures

| What happens | Server answers | Player sees | After that |
|---|---|---|---|
| Database down before the third choice | 500 from the login check | "Can't reach the server. Your choice may not have been counted." and "Try again" | Once it is back, "Try again" shows Turn 3, and the player chooses again |
| Database refuses the save | 503, no record, run at Turn 3 | The same | The same |
| Postgres does not answer the connection | 500 or 503 after about 10 seconds | The same | The same |
| Save takes more than 15 seconds | Nothing in time; the save goes on | The same | "Try again" shows Turn 3 while the save runs, and the debrief after it. A new choice waits for the save and gets 409, which shows the debrief |
| Saved, reply lost | 200 that never arrives | The same | "Try again" shows the debrief |
| Saved, but the server saw an error | 503, the record exists, memory at Turn 3 | The same | "Try again" shows the debrief. The same option sent again gets 200, another option 409. The record does not change |
| Third choice sent twice, or from two tabs | 200 and 409 | The second tab: the debrief with "That choice was already counted." | One record |
| Restart before the save | 404 | "This run is no longer available" | The player starts again, as today |
| Restart after the save, then a refresh | 200 from the record | The same debrief | The + and − stay, because the tab knows the starting meters |
| Restart after the save, then a choice | 409, not 404 | The debrief with "That choice was already counted." | One record |
| Login ended at the third choice | 401, nothing saved | The login screen with "That choice was not counted." | Turn 3 after the login |
| Another user's run | 404 | "This run is not available." on its address | Nothing |
| My runs cannot be loaded | 500 or nothing | "Can't reach the server." and "Try again" | Loads the list again |
| Login ended on My runs or an opened run | 401 | The login screen with "Your login has ended. Log in again to continue." | The same page after the login |
| Story changed or removed | 200 with `debrief: null` | The saved result, and a line in place of the lessons | Nothing |

## Locks

```python
@dataclass
class _Entry:
    run: Run
    lock: Lock = field(default_factory=Lock)
```

- The **shared lock** covers only finding, adding and dropping entries. It is never held during a save.
- The **run's lock** is held for the whole of `change()`, with the save. Two choices for one run never start from the same state.
- `update()`: find the entry under the shared lock, let it go, then under the run's lock do `entry.run = change(entry.run)`. If `change` raises, nothing is stored.
- `get()` takes only the shared lock and returns `entry.run`, so a read never waits for a save.
- Always the shared lock first, and never the shared lock while holding a run's lock. So there is no deadlock.
- If newer runs push the entry out during its save, the save still completes and the answer is right. Later reads use the record.
- `add()`, `get()` and `update()` keep their parameters, so the tests of the store stay as they are.

## Migration 0003

`story_id` is text of at most 64 characters, NULL only for a live run. There is no foreign key, because stories are files.

```python
RULE = "(mode = 'offline') = (story_id IS NOT NULL)"


def upgrade() -> None:
    if not context.is_offline_mode():  # `--sql` has no database to ask
        old = sa.text("SELECT count(*) FROM runs WHERE mode = 'offline'")
        if count := op.get_bind().scalar(old):
            raise RuntimeError(
                f"{count} offline runs have no story ID. Nothing was changed. "
                "Delete them and run this again."
            )
    with op.batch_alter_table("runs") as batch:
        batch.add_column(sa.Column("story_id", sa.String(64), nullable=True))
        batch.create_check_constraint(op.f("ck_runs_story_id"), RULE)


def downgrade() -> None:
    with op.batch_alter_table("runs") as batch:
        batch.drop_constraint(op.f("ck_runs_story_id"), type_="check")
        batch.drop_column("story_id")
```

- File `0003_run_story.py`, `down_revision = "0002"`, `context` and `op` from `alembic`. The model gets the same column, and the same rule as `CheckConstraint(..., name="story_id")`.
- `alembic check` does not compare check rules, so tests write bad rows to a migrated database.
- SQLite does not enforce the 64 characters, but Postgres does, and there a longer ID would fail at the third choice. A test checks the ID of every story file.
- SQLAlchemy prints a warning about the index `uq_users_username_lower` ("Skipped unsupported reflection"). It is harmless: `users` is not changed.

In `engine.py`, a Postgres URL gets `connect_args={"connect_timeout": 10}`. SQLite does not know this setting.

## Routes

Every route needs the login token. The login is checked first.

| Route | Request | Success | Errors |
|---|---|---|---|
| `GET /api/runs` (new) | nothing | 200, a list; `[]` if there are none | 401 |
| `GET /api/runs/{id}` | nothing | 200, a run | 401; 404 unknown or another user's; 422 malformed ID |
| `POST /api/runs/{id}/choices` | `{turn, option}` | 200, a run | 401; 404 unknown or another user's; 409 not the current turn, or the run is finished, also when only its record is left; 422 bad field; **503 the run could not be saved** |
| `POST /api/runs` | `{story_id}` | 201, a run | 401, 404, 422, as before |

If the database is down, any of them can answer 500, as today. The 503 has the text `could not save the run`.

`GET /api/runs`, newest first (`finished_at`, then `id`, both descending), without a limit:

```json
[{"id": "…", "finished_at": "2026-12-29T12:05:00Z",
  "story": {"id": "cicd-token-leak", "title": "CI/CD token leak"},
  "mode": "offline", "score": 90, "rank": "S", "path": "AAC"}]
```

`GET /api/runs/{id}` keeps its shape. For a saved run, `status` is `finished` and `turn` is null, and three fields can be null:

| Saved run | `story.id` | `story.title` | `result.debrief` |
|---|---|---|---|
| Offline, story as it was | ID | title | lessons |
| Offline, story changed | ID | title | null |
| Offline, story removed | ID | null | null |
| Live | null | null | null |

**Lessons of a saved run:** play the saved path again on the story as it is now. If the meters are the same as in the record, send the lessons of that path. Otherwise send `debrief: null`. The score, rank and meters always come from the record, never from this replay.

## Pages

Exact words. The account row is above every page. "My runs" is a link-style button like "Log out", and both are disabled while a request is on its way.

### My runs

Page title `My runs - Incident Command`. On a computer:

```
                                          My runs   Dana   Log out
● INCIDENT COMMAND // MY RUNS                              STANDBY
------------------------------------------------------------------
My runs
Your finished runs, newest first.

[S]  90 / 100   CI/CD token leak                 [OFFLINE]  [Open]
     29 Dec 2026, 14:05   [T1: A] [T2: A] [T3: C]

[C]  58 / 100   CI/CD token leak                 [OFFLINE]  [Open]
     29 Dec 2026, 13:40   [T1: A] [T2: B] [T3: B]

[Back to the game]
```

On a phone (360 px), the same parts, one card for each run:

```
          My runs   Dana   Log out
[S]  90 / 100            [OFFLINE]
CI/CD token leak
29 Dec 2026, 14:05
[T1: A] [T2: A] [T3: C]
[Open]
```

| When | Exact text |
|---|---|
| No finished runs, in place of the line and the list | "You have no finished runs yet. Finish a run and it appears here." |
| No title | The story ID |
| Live run | "Live incident" and the badge "LIVE AI" |
| The list failed | The existing screen: "Can't reach the server." and "Try again" |

- The list is a `<ul>`. The rank has the label "Rank S", as in the debrief.
- "Open" also has hidden text (class `sr`), so a screen reader reads "Open CI/CD token leak, 29 Dec 2026, 14:05".
- The time is a `<time>` with the UTC value in `datetime`. Its text comes from `new Intl.DateTimeFormat("en-GB", {dateStyle: "medium", timeStyle: "short"})`, which uses the computer's time zone.
- The focus moves to the heading, as on every screen.

### One saved run

Page title `Saved run - Incident Command`. The debrief's parts, without the changes:

```
                                          My runs   Dana   Log out
● POST-INCIDENT DEBRIEF                  [OFFLINE] INCIDENT CLOSED
------------------------------------------------------------------
CI/CD token leak
[S]  FINAL SCORE 90 / 100
     The average of the four results below. S from 90, A from 75,
     B from 60.
UPTIME         ███████████████████  95
LOW EXPOSURE   ████████████████████ 100
EVIDENCE       ███████████████████  95
SPEED          ██████████████       70
LESSONS FROM YOUR CHOICES
[T1: A] …   [T2: A] …   [T3: C] …
YOUR PATH [T1: A] [T2: A] [T3: C]
[Back to My runs]
```

| When | Exact text |
|---|---|
| Offline, `debrief` is null | "The lessons are not shown because this story was changed or removed after the run." |
| Live, `debrief` is null | "The debrief of a live run is not saved." |
| 404, 422, or a run that is not finished | Screen "Run not available": "This run is not available." and "Back to My runs" |

The line about missing lessons stands under the label "LESSONS FROM YOUR CHOICES". The normal debrief uses it too, after a refresh.

## Addresses

| Address | Page |
|---|---|
| `/` or any other hash | The game: the current run, or the story list |
| `/#my-runs` | My runs |
| `/#my-runs/<run ID>` | One saved run. The ID must look like a UUID, otherwise the address counts as the game |

- **The address decides.** `loadPage()` reads it and loads that page. Buttons only change the address, and one `hashchange` listener calls `loadPage()`. This also covers Back, Forward and a typed address.
- **Same address:** setting the hash to its current value fires no event, but `act()` has already disabled every button. So `go(hash)` calls `loadPage()` itself in that case.
- **During a request:** the listener only notes that the address changed. When `whileBusy()` ends, it calls `loadPage()` once. A run that was being started stays in the tab.
- **While a page loads after Back or Forward,** the buttons of the old page are disabled too, because their clicks would be ignored.
- **Not logged in:** the listener does nothing. The login screen and its typed text stay.
- **An opened saved run is never the current run.** It does not touch `run`, `previous`, `startMeters` or `sessionStorage`.
- **Back to the game** clears the hash. The game then reads its run again, so the last movement and the "You chose" line stay (existing rule in `accept()`).
- **Logging out** removes the hash with `history.replaceState`, which fires no event.
- **After a login,** `enter()` checks the owner of the saved run as today, and then calls `loadPage()`.

## Files and functions

**`app/db`**

| What | Notes |
|---|---|
| `models.py`: `Run.story_id` | With the rule |
| `migrations/versions/0003_run_story.py` | Above |
| `engine.py`: `make_engine` | 10-second connection timeout for Postgres |
| `runs.py` (new): `save_run(session, record)`, `list_runs(session, user_id)`, `find_run(session, run_id, user_id)`, `SaveFailed` | Both reads filter by user. Export all four from `__init__.py` |

**`app/api`**

| What | Notes |
|---|---|
| `store.py` | One lock per run |
| `saved.py` (new): `save_finished(session, run)` | Time, score, rank and record. Returns the path that counts |
| `saved.py`: `saved_view(record, story)`, `saved_summary(record, story)` | `story` is None if it was removed or the run was live. `saved_view` plays the path again for the lessons |
| `schemas.py`: `SavedRunSummary` | One entry of the list |
| `schemas.py`: `StoryName`, `Result` | `id`, `title` and `debrief` can be null. Move the lessons of `result_view` into their own function, so `saved.py` can use it |
| `routes.py`: `list_runs`, `read_run`, `make_choice` | `make_choice` and `read_run` get the session. Add `NOT_SAVED` for the 503 to the documented answers |

**`app/web/static`**

| What | Notes |
|---|---|
| `api.js`: `listRuns()` | `GET /runs` |
| `app.js`: `go(hash)`, `loadPage()`, `openRuns()`, `openSaved(id)` | Above. A 401 calls `loginEnded()` |
| `app.js`: actions `runs`, `open`, `game` | "My runs" and "Back to My runs", "Open", "Back to the game" |
| `app.js`: `retry` | Calls `loadPage`, not `loadCurrent`, so it repeats the page of the address |
| `app.js`: `whileBusy`, `enter`, `logOut` | Above |
| `screens.js`: `myRuns(runs)`, `savedRun(run)`, `unavailable()` | New. `savedRun` uses `results(meters, null)`, `lessons()` and the chips |
| `screens.js`: `accountRow`, `debrief` | The link; the line when `debrief` is null |
| `style.css` | The list, in the colors that exist |

**`tests`**: `helpers.py` gets `register`, `login`, `bearer` and `new_login` from `test_auth.py`. `test_saved_runs.py` is new and uses a migrated file and real tokens. `test_api.py` runs without a database today, so its `client` needs one with a user of ID 7.

## Decisions

All 14 were approved after the survey.

1. **Save first, then memory.** A finished run can then never be missing from My runs. The other order needs a repair job after a failed save.
2. **An existing record decides.** The result never changes, even if the server missed the first save.
3. **One lock per run.** A slow save holds up only its own run. Saving outside any lock would let two last choices race.
4. **503 for a failed save, with the words that exist.** "Your choice may not have been counted" is exactly true, and "Try again" is already safe.
5. **10 seconds to connect to Postgres.** The server gives up before the browser does at 15. The driver's own limit is much longer.
6. **Story ID of 64 characters, NULL only for live runs, enforced by the database.** #48 and #49 can rely on it. A made-up ID for live runs would need special cases.
7. **The migration stops on old offline rows.** The app never wrote any, so such a row was made by hand. Stopping is safer than guessing its story.
8. **All runs, without a limit or pages.** The spec says all, and an entry is about 200 bytes: 500 runs are about 100 KB.
9. **The same address for running and saved runs in the API.** A refresh after a restart works with no new browser logic.
10. **A saved run can be opened.** Nearly all of the debrief exists already.
11. **No lessons if the replay gives other meters.** Wrong lessons are worse than none, and no story version is needed. If only words changed, the new words are shown.
12. **Only "Back to My runs" on an opened run.** "Play again" could replace a run in progress.
13. **Addresses with a hash.** They give refresh and Back with little code and no change on the server, and #18 can add its own.
14. **ADR 0007 is updated, with no new ADR.** Its decision stays: runs in progress live in memory.

## Worked example

| # | Who | Does | Result |
|---|---|---|---|
| 1 | Dana | Plays A, A, C in `cicd-token-leak`, last choice at 12:05 UTC on 29 Dec 2026 | One record: `AAC`, 95, 0, 95, 70, score 90, S, offline, `cicd-token-leak`. Then the debrief |
| 2 | Dana | Opens My runs | One entry: S, 90 / 100, "CI/CD token leak", 29 Dec 2026, 14:05 in Israel |
| 3 | nobody | The server restarts | Memory is empty, the record is still there |
| 4 | Dana | Refreshes, then presses "Open" | The same entry, then the same score, path and three lessons, without + and − |
| 5 | Dana | Logs out; Omer logs in on the same tab | Omer sees the story list |
| 6 | Omer | Opens My runs, then the address of Dana's run | "You have no finished runs yet. Finish a run and it appears here.", then "This run is not available." |

## What later issues use

- **#18:** needs one new query. Username, score, mode and finish time are there. Its page can use an address of its own.
- **#48:** the rank and the story ID are enough for "first rank S" and "every story".
- **#49:** points can be computed from the records: every live score, plus the best score of each offline story.
- **#23:** `run_view` and the browser's `restore()` expect a story ID, which a live run does not have. That issue changes them.
- **#25:** the AI call for the debrief must come after the save and outside the run's lock. Its retries never call `save_run`. A finished run in memory is read first, so a fresh AI debrief is still shown.

## Risks / Trade-offs

- [The new locks are the easiest place for a hidden bug] → One test pauses a save while another player chooses, and the old tests of the store stay unchanged.
- [A request that waits for a run's lock holds a database connection, and there are 15] → Only repeated third choices of one run can wait, and the browser sends one at a time.
- [A query that hangs after connecting has no time limit] → It holds up only its own run. Decide with a real Postgres at #31.
- [If a Postgres host has several IP addresses, the 10 seconds count for each] → Accepted; the browser's 15 seconds still end the wait for the player.
- [Postgres is not tested, only its SQL was read] → Tested when the app is deployed (#31).
- [A new story text can appear on an old run] → Accepted: the effects, and so the result, are the same.
- [Run IDs are in the browser's history] → An ID alone opens nothing. Another user gets 404.
- [The pages have no automatic tests] → Chrome checks in tasks.md, as in #19.

## Migration Plan

Stop the server, run `uv run alembic upgrade head`, and start the new version. The new code does not work without the migration.

To go back: stop the server, run `uv run alembic downgrade 0002`, and start the old version. This deletes the story IDs but keeps the runs. A later upgrade then stops on those runs, by decision 7.
