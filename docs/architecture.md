# Architecture

What exists now. Planned work is in [roadmap.md](roadmap.md); exact behaviour is in `openspec/specs/`.

## Packages

| Path | Contents now |
|---|---|
| `app/main.py` | The FastAPI app: loads the stories and creates the run store at startup, creates the database places, creates the client for the AI and the writer of live turns if there is a usable key and closes them at the end, sets up the log, adds the body limit, the routes of `app/api` and `app/web` and the app-wide 422 answer, serves the static files at `/static`, and has `GET /health` |
| `app/api` | The nine game routes (`routes.py`) with the story map (`story_map.py`), the background writing of live turns (`live.py`), the three account routes and the login check (`accounts.py`), the six profile routes (`profile.py`) with the medals as they are sent (`medals.py`) and the pictures, frames and upload checks (`pictures.py`), the four store routes and the steps of a purchase (`shop.py`), the limits on requests (`limits.py`), what they accept and return (`schemas.py`), the 422 answer (`errors.py`), the runs in memory (`store.py`), saving a finished run and reading its record (`saved.py`), and the rare unlocks of a run that has just finished (`rare.py`) |
| `app/auth` | Password hashing (`passwords.py`), and registration, login, logout and tokens (`accounts.py`) |
| `app/game` | The turn format (`turn.py`), the turn validator (`validator.py`), the meters, score and rank, with the cap for lost money (`scoring.py`), the rules of one run (`run.py`), the medal rules (`medals.py`), the points of a run (`points.py`), and the items of the store with the rules of the two secrets (`items.py`) |
| `app/db` | Engine and session (`engine.py`), tables (`models.py`), the queries for users and tokens (`accounts.py`) and for finished runs and the leaderboard (`runs.py`) and for the displayed medal, the picture, the frame and uploads (`profiles.py`) and for purchases (`purchases.py`), and Alembic migrations |
| `app/stories` | The offline story loader (`loader.py`), which checks every turn with the validator from `app/game`, and three stories, `cicd-token-leak.json`, `mailbox-takeover.json` and `ransomware-clinic.json` |
| `app/web` | The browser UI: `GET /` with its security headers, and the `no-cache` header of every file, so an update never runs with old files (`routes.py`), and the page, styles, scripts and fonts (`static/`) |
| `app/llm` | The OpenRouter client with its settings and errors (`client.py`), and a manual check with one real call (`__main__.py`) ([ADR 0013](adr/0013-openrouter-client.md)) |
| `app/prompts` | The prompt of a live turn (`turns.py`), built from the validator's own rules and limits, and the lists of companies, incidents and mistakes from which code picks |

## How the parts connect

An offline run, from a client such as the browser UI and back.

```mermaid
sequenceDiagram
    participant B as Client
    participant A as app/api
    participant U as app/auth, app/db
    participant G as app/game
    participant S as app/stories
    participant D as app/db
    Note over S,G: At startup, every story turn is validated
    B->>A: POST /api/login (username, password)
    A->>U: check the password, store the token's hash
    A-->>B: token, valid for 24 hours
    Note over A,U: Every request below carries the token, and app/api looks up its user first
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
            A->>D: save the record and commit
        end
        A-->>B: next turn, or the debrief
    end
```

A live run uses the same routes, but no request waits for the AI ([ADR 0014](adr/0014-live-turns-in-the-background.md)). The picture shows Turn 1 and a choice whose turn is not ready yet.

```mermaid
sequenceDiagram
    participant B as Browser
    participant R as Route (thread)
    participant W as Writer (event loop)
    participant O as OpenRouter
    B->>R: POST /api/runs (mode live)
    R->>W: start the draft of Turn 1
    R-->>B: run, status writing
    W->>O: prompt for Turn 1
    loop every second
        B->>R: GET /api/runs/{id}
        R-->>B: status writing
    end
    O-->>W: turn
    Note over W: The validator accepts it, or one automatic retry
    B->>R: GET /api/runs/{id}
    Note over R: Takes Turn 1 over, under the run's lock
    R->>W: start the drafts for A, B and C
    R-->>B: status playing, Turn 1
    par at most 12 calls at once on the server
        W->>O: Turn 2 after A
    and
        W->>O: Turn 2 after B
    and
        W->>O: Turn 2 after C
    end
    B->>R: POST /api/runs/{id}/choices (B)
    R->>W: stop A and C
    R-->>B: status playing with Turn 2 if B is ready, otherwise writing
```

- A **route** owns the run. It starts and stops drafts, and takes a finished turn over when it reads the run or handles a choice. It never waits for a task.
- A **task** of the `Writer` makes the calls for one `Draft` and sets its turn or its failure. It never touches a run, a lock or the database.
- `Places` allows 12 calls at once and serves a draft that a player waits for first.
- `LiveRun` holds the drafts of one run, at most three, and what code picked for the run: the incident, the letters of the sound options and the ideas of the mistakes. It hangs on the run in `RunStore`. When the run is dropped, its calls are cancelled.
- If both attempts fail, the status is `failed`, and `POST /api/runs/{id}/retry` starts a new draft. The second attempt of a draft gets the rejected turn to correct it, and a new draft gets only the list of faults.

At startup, `app/main.py` loads every story, and the loader checks each turn with the validator. A bad story stops the app.

Every request passes the limits in `app/api/limits.py` first ([ADR 0012](adr/0012-limits-on-requests.md)):

1. `BodyLimit` reads the body before any route. More than 16 KB, or 300 KB for a picture upload, gets 413.
2. A route that uses the database takes `DbSession`. It waits for one of 15 places, without holding a thread or a connection, and gets 503 after 5 seconds. The page files, `GET /health`, `GET /api/live` and the list of stories need no place.
3. When the route is done, the connection and the place are given back, and only then is the answer sent.

For each choice:

1. `current_user` in `app/api` finds the user of the token, or answers 401. It uses the same session, and so the same place, as the route.
2. The route passes the choice and the user ID to the run store.
3. The store finds the run of this user and takes the lock of that run. `app/game` checks the choice and computes the new meters. The route's code adds the next turn from the story. Only then is the new run stored.
4. `schemas.py` builds the response. It leaves out the meter changes, and the lessons until the debrief.

The third choice has one more step. Still under the run's lock, `saved.py` computes the score and rank and saves the record, and `app/db` commits it. Only then does the run in memory become finished, and then the answer is sent. If the save fails, the answer is 503 and the run stays at turn 3. If the run already has a record, that record decides and never changes.

The run's lock is not the store's shared lock, which covers only finding, adding and dropping runs. So a slow save holds up only its own run, and reading a run never waits for a save.

Reading a run tries, in this order: a finished run in memory, the record in the database, the run in progress in memory. The score, rank, meters and path of a record are sent as they were saved. For the lessons, the saved path is played again in the story as it is now. If that gives other meters, or the story is gone, no lessons are sent.

The browser UI is plain JavaScript without a build step ([ADR 0008](adr/0008-browser-ui-without-a-build-step.md)). It uses the same API routes as any other client:

- `api.js` is the only script that sends requests, and the only one that knows the token. It keeps the token, the username, the picture and the frame in `sessionStorage`, sends the token as `Authorization: Bearer`, and deletes all four on logout or when the server refuses the token (401). It asks the browser not to cache any answer, so nothing of the last user is left after logout.
- `screens.js` builds each screen from the API's answer, as plain text, and the menu above it. Each screen names its menu item, and a new page is one line in `MENU`. Icons are drawn with DOM methods. Medals and pictures are `<img>` elements: the ready-made, bought and secret ones are SVG files in `medals/` and `pictures/`. A frame is a style in `style.css`, and its class is the ID of the item.
- `map.js` builds the story map from the answer of `GET /api/story-map`. Its points send nothing: choosing a story or opening a point uses what is already there.
- `effects.js` has the sounds, the mute setting and the animations of rare unlocks. The setting is the only thing in `localStorage`, and a test allows no other key and no other script. An effect is named after how it moves, and the name, rule and drawing of an unlock come from the server.
- `picture.js` prepares an upload: it cuts out the centered square, scales it to 256 by 256 and makes a JPEG. The page's Content-Security-Policy blocks `blob:` pictures, so the page shows an upload only from the server.
- `app.js` decides from the address which page is shown: the game (`/`), My runs (`/#my-runs`), one saved run (`/#my-runs/<run ID>`), the leaderboard (`/#leaderboard`), the profile (`/#profile`), the store (`/#store`) or the story map (`/#story-map`). Buttons only change the address, so a refresh, Back and Forward work. These other pages never touch the run in progress. "Play" and "Back to the game" drop a finished run from the tab and open the story list.
- `watch()` in `app.js` asks for a live run every second while its turn is being written. It does not block the menu. Every action and every new address ends it, and a late answer is ignored.
- `app.js` also handles the login form, clicks, keys and moves between screens. It has a copy of the username and password rules, and a test compares it with `app/auth`. It keeps four things in `sessionStorage`, so they survive a refresh: the current run, the run before the last choice (for the meter movement), the starting meters (for the total changes in the debrief) and the run's owner. A change on the profile page or in the store shows the page that the server sends back, and `app.js` keeps no copy of it. It never sends a purchase again: after a lost reply it loads the store, which shows what is true. After a login, a run of another user is deleted before anything is shown.

[mockup/screens.html](mockup/screens.html) is the approved design: open it in a browser to see the look and texts. It has no My runs, because it was added later. [mockup/leaderboard-menu-login.html](mockup/leaderboard-menu-login.html) is the approved design of the leaderboard, the menu and the login screen. [mockup/profile-medals.html](mockup/profile-medals.html) is the approved design of the medals, the pictures and the profile. [mockup/store.html](mockup/store.html) is the approved design of the store, with other words beside the balance. [mockup/story-map.html](mockup/story-map.html) is the approved design of the story map and the rare unlocks, with other words for three of the rules. All five files are references, not part of the app.

Runs in progress live in the memory of one server process ([ADR 0007](adr/0007-runs-in-memory.md)). The database holds users, login tokens ([ADR 0009](adr/0009-random-tokens-in-the-database.md)), uploads, purchases and finished runs.

The packages for accounts import in one direction: `app/api` → `app/auth` → `app/db`. A new route that needs login takes the parameter `user: CurrentUser`, and one that needs the database takes `session: DbSession`. A route never opens its own session, because that would skip the limit. Every query that reads runs needs the user ID. The one exception is `leaderboard()` in `app/db/runs.py`, which reads the best run of each player and selects no path and no run ID.

Medals are not stored. `app/api/medals.py` turns the user's saved runs into plain values, and `standings()` in `app/game/medals.py` works out from them how far each medal is and which run earned it first. The profile, the result of a finished run and the leaderboard use it, each with one query of the runs of the user who asks. `app/api/medals.py` is also the only place that names a medal for a player, so the secret one stays "???" for a user who has not earned it.

Points and the two secrets are not stored either. `run_points()` in `app/game/points.py` works out what each run earned, and `unlocks()` in `app/game/items.py` which run unlocked each secret. `outcome()` in `app/api/saved.py` puts the points, medals and secrets of one finished run together, so they are the same right after the run, after a refresh and in My runs. Only `make_choice` also asks it for `unlocks`, the list for the animations, so that list is sent once. `app/api/pictures.py` is the only place that names a picture or a frame, and puts "???" on a secret that the user who asks has not unlocked.

A purchase is one transaction in `buy()` in `app/api/shop.py` ([ADR 0011](adr/0011-points-and-purchases.md)):

1. `lock_user()` updates the user's row without changing it, so another purchase of this user waits.
2. The purchases of the user are read. If the item is among them, it stops: "already owned".
3. The runs of the user are read. If the balance is below the price, it stops: "not enough points".
4. One row with the item, the price and the time is inserted and committed.

The first step must stay before the reads. Otherwise two purchases at the same moment both see the old balance.

An uploaded picture is the raw body of its request. `BodyLimit` has already checked its size when the route starts, and `image_type()` in `app/api/pictures.py` finds its type from the first bytes. `find_upload()` in `app/db/profiles.py`, for the public address of the picture, is the only query that loads the content.

## Import rules

Enforced by `tests/test_architecture.py`:

- `app/game` imports no other app package, nor fastapi, sqlalchemy or httpx.
- Only `app/llm` imports httpx.
- Only `app/db` imports sqlalchemy.
- There are no import cycles between app packages.

By convention, not tested: import from a package, not its files.

## Database

`DATABASE_URL` selects the database. If it is empty, the app uses a local SQLite file, `incident_command.db`. Migration `0001` creates `users` and `runs`, `0002` creates `tokens`, `0003` adds `story_id` to `runs`, `0004` adds `medal` and `picture` to `users` and creates `uploads`, and `0005` adds `frame` to `users` and creates `purchases`. `0003` stops, with nothing changed, if there are offline runs without a story: the app never wrote any, so they must be deleted by hand.

The pool in `app/db/engine.py` has at most 15 connections (`MAX_CONNECTIONS`): 5 stay open, and 10 more are opened when needed. The number of database places is the same constant, so a request with a place never waits for a connection.

A connection to Postgres is given up after 10 seconds, before the browser gives up at 15.

**`users`**

| Column | Notes |
|---|---|
| `id` | Integer, primary key |
| `username` | Up to 20 characters, unique in any letter case |
| `password_hash` | Argon2id hash, up to 255 characters |
| `medal` | ID of the displayed medal, up to 32 characters, or empty. The lists of medals, pictures and frames are in code, so the database does not check these three |
| `picture` | ID of a ready-made, bought or secret picture, or `upload`. Empty: the first letter of the username |
| `frame` | ID of the frame in use, up to 32 characters. Empty: none |

**`purchases`** (one row per bought item, never changed)

| Column | Notes |
|---|---|
| `user_id` | Foreign key to `users.id`; deleting the user deletes the purchases |
| `item` | ID of the item, up to 32 characters. Together with `user_id` the primary key, so an item is bought once |
| `price` | What was paid, above 0; the database checks this |
| `bought_at` | Time with zone, stored as UTC |

**`uploads`** (at most one row per user, the uploaded picture)

| Column | Notes |
|---|---|
| `user_id` | Primary key, and foreign key to `users.id`; deleting the user deletes the upload |
| `key` | The random part of the picture's address, 22 characters, unique |
| `content_type` | `image/png`, `image/jpeg` or `image/webp`; the database checks this |
| `data` | The picture. The API accepts at most 300 KB |

**`tokens`** (one row per login)

| Column | Notes |
|---|---|
| `token_hash` | SHA-256 of the token, in hex; primary key |
| `user_id` | Foreign key to `users.id`, indexed; deleting the user deletes the tokens |
| `expires_at` | Login time plus 24 hours, stored as UTC. A login deletes the user's expired tokens |

**`runs`** (finished runs only, one row per run, never changed)

| Column | Notes |
|---|---|
| `id` | UUID, primary key |
| `user_id` | The owner, foreign key to `users.id`, indexed |
| `path` | The three choices, such as `ACB` |
| `uptime`, `exposure`, `evidence`, `speed` | Final meters, 0-100 |
| `score` | 0-100 |
| `rank` | `S`, `A`, `B` or `C` |
| `mode` | `live` or `offline` |
| `story_id` | The story, up to 64 characters. Always set for an offline run and empty for a live run; the database checks this. No foreign key, because stories are files |
| `finished_at` | Time with zone, stored as UTC |
