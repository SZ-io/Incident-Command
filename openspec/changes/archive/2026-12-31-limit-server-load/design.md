# Design

## Context

See proposal.md for the reason and `specs/` for the behavior. This file holds everything the build needs.

What exists and shapes the approach:

- Routes are ordinary `def` functions, so each one runs in a thread. The server has 40 threads for them, and page files and `/health` use the same ones ([Starlette](https://starlette.dev/threadpool/)).
- The database pool has 5 + 10 = 15 connections. A request that finds none free waits in its thread, for up to 30 seconds, and then fails ([SQLAlchemy](https://docs.sqlalchemy.org/en/21/core/pooling.html)).
- `DbSession` in `app/api/accounts.py` is the only way a route reaches the database. The login check uses the same session as the route.
- A dependency with `yield` ends only after the answer was sent, unless it has `scope="function"` ([FastAPI](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/)).
- The browser gives up after 15 seconds, and a new connection to Postgres after 10.
- Render's free plan has 512 MB and 0.1 CPU ([Render](https://render.com/docs/web-services)). Its pages state no body limit of their own, so we do not rely on one.

**Tried in a copy outside the repo** (31 Dec 2026): all Python and shell code in this file, on a real local server, on SQLite and on Postgres 17 and 18 in Docker, with the full test suite. **Not tried:** the JavaScript changes and the messages in a real browser, the CI job on GitHub, Neon and Render.

## Goals / Non-Goals

**Goals:**
- No thread ever waits for a database connection.
- One place that checks the size of a body, so no route can forget it.
- The Postgres tests run the same way in CI and locally, and can never touch a real database.

**Non-Goals:**
- A limit on login attempts (#31), live AI (#23 to #25), deployment (#31), and findings of review 2.
- More than one server process (ADR 0007).

## What goes wrong today

**Who waits for whom.** The login check takes a connection in one thread and gives the thread back. The request keeps the connection, and needs a thread again for the route. With enough requests, 15 hold a connection and wait for a thread, while 40 hold a thread and wait for a connection. Nothing moves until the pool gives up after 30 seconds. `/health` and the page need a thread too, so they hang as well.

**Silent readers.** The session ends only after the answer was sent. A client that asks for a picture and never reads it keeps its connection. With 15 of them, no request reaches the database, even a fast one. The address of a picture needs no login.

**Huge bodies.** FastAPI reads the whole JSON body into memory before it checks the login.

| Measured before the fix | Result |
|---|---|
| 40 requests for the store at once, 0.1 s per query, Postgres 17 | All 200, the last after 1.4 s |
| 55 requests | 34 got 500, 21 got 200, almost all after 30 s |
| 70 requests | 36 got 500; `/health`, the page and `style.css` hung for about 30 s |
| 70 requests on SQLite, with the script below | 32 got 500, slowest 31.2 s, `/health` 29.6 s |
| The store beside 20 silent readers | 500 after 30 s |
| Login body of 300 MB, no login | Memory from 87 MB to 884 MB; with the script below, 91 to 1,007 MB |

| Measured with the fix | Result |
|---|---|
| 70 requests, 0.1 s per query | All 200, the last after 2.1 s; `/health` at most 0.01 s |
| 70 requests, 0.5 s per query | 45 got 200 and 25 got 503, slowest 6.2 s |
| 200 requests, 0.5 s per query | 45 got 200 and 155 got 503, slowest 6.3 s |
| The store beside 20 silent readers | 200 after 0.01 s |
| 300 MB, with and without a declared length | 413, memory from 92 to 94 MB |

## Decision 1: a limit on database use, with a short wait

New file `app/api/limits.py`. It also holds the body limit of decision 2:

```python
"""Limits on what one server accepts at once (server-limits spec, ADR 0012)."""

import asyncio
from collections.abc import AsyncIterator, Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.db import MAX_CONNECTIONS, Session, get_session

DATABASE_WAIT = 5  # seconds
BODY_MAX = 16 * 1024
UPLOAD_MAX = 300 * 1024
UPLOAD_PATH = "/api/profile/upload"


def database_places() -> asyncio.Semaphore:
    """One place for each connection of the pool. Made once, when the app starts."""
    return asyncio.Semaphore(MAX_CONNECTIONS)


async def database_place(request: Request) -> AsyncIterator[None]:
    """Wait for a place without using a thread or a connection. 503 if none gets free."""
    places = request.app.state.database_places
    try:
        async with asyncio.timeout(DATABASE_WAIT):
            await places.acquire()
    except TimeoutError:
        raise HTTPException(
            503, "the server is busy", headers={"Retry-After": "5"}
        ) from None
    try:
        yield
    finally:
        places.release()


# scope="function": both end before the answer is sent. Otherwise a client that never
# reads its answer would keep its place.
def limited_session(
    _place: Annotated[None, Depends(database_place, scope="function")],
) -> Iterator[Session]:
    yield from get_session()


DbSession = Annotated[Session, Depends(limited_session, scope="function")]


class BodyLimit:
    """Reads each body before the app does, and answers 413 if it is too large."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        limit, detail = BODY_MAX, "the request is larger than 16 KB"
        if scope["path"] == UPLOAD_PATH:
            limit, detail = UPLOAD_MAX, "the picture is larger than 300 KB"
        # No "Connection: close": the client could then lose the answer.
        too_large = JSONResponse({"detail": detail}, 413)

        length = Headers(scope=scope).get("content-length", "")
        if length.isdecimal() and int(length) > limit:
            return await too_large(scope, receive, send)
        body = bytearray()
        more = True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body += message.get("body", b"")
            if len(body) > limit:
                return await too_large(scope, receive, send)
            more = message.get("more_body", False)

        unread: list[Message] = [{"type": "http.request", "body": bytes(body)}]

        async def replay() -> Message:
            return unread.pop() if unread else await receive()

        await self.app(scope, replay, send)
```

Changes around it:

- `app/api/accounts.py` imports `DbSession` from `.limits` and no longer defines it. The other files keep importing it from `.accounts`.
- `app/api/__init__.py` exports `BodyLimit` and `database_places`.
- `app/main.py`: in `lifespan`, `app.state.database_places = api.database_places()`. After `app = FastAPI(...)`, `app.add_middleware(api.BodyLimit)`.
- `app/db/engine.py`: `POOL_SIZE = 5` and `MAX_CONNECTIONS = 15`, given to `create_engine` as `pool_size=POOL_SIZE` and `max_overflow=MAX_CONNECTIONS - POOL_SIZE`. So the pool and the places cannot drift apart. Leave both out for a SQLite database in memory (`sqlite://`): it has another kind of pool that does not accept them. `app/db/__init__.py` exports `MAX_CONNECTIONS`.

**Why it works.** A request waits for its place before it has a thread or a connection. Each request uses one session, and a session uses one connection. So 15 requests never wait for a connection, and use at most 15 of the 40 threads.

**Why 15.** It is what the pool allows today. It leaves 25 threads for `/health` and page files, and fits Neon's smallest size, about 105 direct connections ([Neon](https://neon.com/docs/connect/connection-pooling)).

**Why 5 seconds.** 5 seconds of waiting plus at most 10 to connect stays within the browser's 15.

**The answer:** `503`, `{"detail": "the server is busy"}`, `Retry-After: 5`. The request did nothing before it, so nothing was counted, bought or saved. No new browser text: the game shows "Can't reach the server." with "Try again", and the login screen "The server had a problem. Try again."

**Rejected** (70 requests at once, 0.5 s per query):

- **A pool of 40, like the threads:** all succeeded, but `/health` took up to 4.9 s, because the threads were full.
- **At most 40 API requests at once:** all succeeded, `/health` took up to 1.3 s. Slow AI calls would use up the 40.
- **Opening the connection later:** the login check needs it first on almost every route, so this only moves the problem. Not tried.
- **FastAPI's own `Depends(..., max_concurrency=15)`:** one line, and it also removes the 30-second stop. But the wait has no end. With 200 requests the last answer came after 28.6 s, long after the browser had given up, and new players wait behind requests that nobody reads any more.
- **uvicorn's `--limit-concurrency`:** it counts idle connections too, and would also refuse `/health` and the page ([uvicorn](https://uvicorn.dev/server-behavior/)).

## Decision 2: one check of the body, before all routes

`BodyLimit` above reads the body itself, up to the limit, and then passes it on. So a body that is too large is refused in one place, before the login check and before any route.

| Request | Largest valid body | With every character escaped | Limit |
|---|---|---|---|
| Register, login | 308 bytes from the browser: 20 letters and 64 emoji | 1,000 | 16 KB |
| Start a run | 80 | 440 | 16 KB |
| Choice | 26 | 81 | 16 KB |
| Medal, picture, frame, purchase | 47 | 242 | 16 KB |
| Picture upload | 307,200 | - | 300 KB |
| All others | No body | - | 16 KB |

**Why two limits.** Only the upload needs more than 1 KB. 16 KB leaves room for spaces and other clients.

**How each case ends**

| Case | Answer |
|---|---|
| Declared length over the limit | 413 at once, nothing is read |
| No declared length | 413 as soon as the limit is passed |
| Declares 300 MB, sends 1 KB | 413 at once |
| Declares 10 bytes, sends 1 MB | uvicorn cuts the body at 10 bytes: a normal 422 |

**The two texts:** `{"detail": "the request is larger than 16 KB"}` and `{"detail": "the picture is larger than 300 KB"}`.

**Do not add `Connection: close`** to the 413. With it, up to half of the uploads of 2 MB from Node's `fetch` got a network error in place of the answer. Without it, 240 of 240 got the 413.

**What goes away:** `upload_body()` and `UPLOAD_MAX` in `app/api/pictures.py`, and the 413 in `upload_picture()`. The upload route gets its bytes from a small async dependency that returns `await request.body()`. The 413 stays in its `responses`. The comment about the order of `data` and `user` goes away too, because the body is now always read first.

**Browser,** in `app/web/static/app.js`:

- `changeProfile()`: 413 shows "This picture is too large. Choose a smaller one.", and 415 keeps the old text. The page shrinks pictures to 256 by 256 first, so a player should hardly ever see it.
- `refusal()`: in "login" mode, 413 gives the same as 401, "Wrong username or password." Without this, a pasted text of more than 16 KB would show "The server had a problem", which the accounts spec does not allow for a wrong password.

**Rejected:**

- **FastAPI's own `max_body_size`** ([docs](https://fastapi.tiangolo.com/advanced/request-body-limits/)): it keeps memory low too. But it answers in plain text when the length is declared, and a large body without a length on `/` wrote an error trace to the log.
- **Counting while the route reads:** the first version of this file did that. It had the same error trace, because a page file listens for the end of the connection while it is being sent.
- **One limit of 300 KB:** safe as well, but far more than the other routes need.
- **Checking the login first for large uploads:** strangers could then use database places with huge requests.

## Decision 3: one script for Postgres, in CI and locally

`scripts/test_postgres.sh`:

```sh
#!/bin/sh
# The tests that use the database, on a throwaway Postgres in Docker. CI runs this too.
# Arguments go to pytest: sh scripts/test_postgres.sh tests/test_store.py
set -eu
cd "$(dirname "$0")/.."

# The same major version as Neon. Change the tag and the digest together.
IMAGE=postgres:18.7-alpine@sha256:8b91ad9fee480dd9c050dd82285299bd6922db2a7cf19afb00fdb936ec561ce5

container=$(docker run --detach --rm --env POSTGRES_PASSWORD=test --env POSTGRES_DB=ic_test \
  --tmpfs /var/lib/postgresql --publish 127.0.0.1::5432 "$IMAGE")
trap 'docker stop "$container" >/dev/null' EXIT
trap 'exit 1' INT TERM

# Over TCP: while the image sets itself up, Postgres answers on its socket only.
tries=0
until docker exec "$container" pg_isready --quiet --host 127.0.0.1; do
  tries=$((tries + 1))
  [ "$tries" -lt 60 ] || { echo "Postgres did not start" >&2; exit 1; }
  sleep 0.5
done
port=$(docker port "$container" 5432/tcp | head -n 1 | sed 's/.*://')
TEST_POSTGRES_URL="postgresql://postgres:test@127.0.0.1:$port/ic_test" uv run pytest "$@"
```

The tag and the digest are those of 31 December 2026. The digest is that of the list for all processors, so it works on the CI runner and on a Mac. Neon runs Postgres 18. To check it again: `SELECT version();` in Neon's SQL editor.

A fourth job in `.github/workflows/ci.yml`, named `postgres`, with the same pinned `checkout` and `setup-uv` steps and the same `timeout-minutes: 10` as `test`, then `uv sync --locked` and `sh scripts/test_postgres.sh`. The runner already has Docker. The password `test` is not a secret: the database lives for a minute and listens only locally.

**The test switch.** `uv run pytest` stays on SQLite. With `TEST_POSTGRES_URL`, only tests that use the `engine` fixture run, so new database tests join by themselves. Start of `tests/conftest.py`:

```python
import os

# These could send a connection to another server than the URL says.
for name in [name for name in os.environ if name.startswith("PG")]:
    del os.environ[name]
# Set before any app code runs, so tests never use DATABASE_URL from .env.
os.environ["DATABASE_URL"] = "sqlite://"
```

Then, after the imports (new ones: `postgres_server` from `helpers`, and `URL`, `create_engine` and `text` from `sqlalchemy`):

```python
TEST_DATABASE = "ic_test_run"  # the only database that a test drops


def pytest_configure(config):
    config.addinivalue_line("markers", "sqlite_only: not run on Postgres")
    config.postgres = None
    if url := os.environ.get("TEST_POSTGRES_URL"):
        try:
            config.postgres = postgres_server(url)
        except ValueError as error:
            pytest.exit(f"TEST_POSTGRES_URL: {error}", returncode=4)


def pytest_collection_modifyitems(config, items):
    """On Postgres, run only the tests that use the database."""
    if config.postgres is None:
        return
    chosen = [
        item
        for item in items
        if "engine" in item.fixturenames and not item.get_closest_marker("sqlite_only")
    ]
    config.hook.pytest_deselected(items=[i for i in items if i not in chosen])
    items[:] = chosen


def empty_postgres(server: URL) -> URL:
    """A new, empty database on the test server."""
    admin = create_engine(server, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        # FORCE: a test can leave a transaction open, and the drop would wait for it.
        connection.execute(
            text(f"DROP DATABASE IF EXISTS {TEST_DATABASE} WITH (FORCE)")
        )
        connection.execute(text(f"CREATE DATABASE {TEST_DATABASE}"))
    admin.dispose()
    return server.set(database=TEST_DATABASE)
```

And the changed fixture:

```python
@pytest.fixture
def engine(request, tmp_path, monkeypatch):
    """An empty database that both the app and Alembic use."""
    if server := request.config.postgres:
        url = empty_postgres(server).render_as_string(hide_password=False)
    else:
        url = f"sqlite:///{tmp_path / 'test.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    get_engine.cache_clear()
    engine = get_engine()
    yield engine
    engine.dispose()
    get_engine.cache_clear()
```

**A new database for each test.** Emptying one shared database hung forever: `test_run_is_saved_with_its_user` leaves a transaction open, and `DROP SCHEMA` waits for it. `DROP DATABASE ... WITH (FORCE)` ends such connections. The real migrations run in each test, as on SQLite.

**The safety rule,** in `tests/helpers.py`:

```python
def postgres_server(url: str) -> URL:
    """The test server of TEST_POSTGRES_URL. ValueError if it may be a real one."""
    try:
        server = make_url(url)
    except ArgumentError:
        raise ValueError("not a database address") from None
    if (
        server.get_backend_name() != "postgresql"
        or server.host not in {"localhost", "127.0.0.1"}
        or server.port is None
        or server.database != "ic_test"
        or server.query  # "?host=" would win over the host
    ):
        raise ValueError("not a local test database")
    return server.set(drivername="postgresql+psycopg")
```

- The tests never read `DATABASE_URL`: `conftest.py` overwrites it before any app code runs, as today.
- The URL must name `localhost` or `127.0.0.1`, a port, the database `ic_test`, and no extra parameters. Neon's address fails each of these. Otherwise pytest stops before the first test, with "not a local test database" and exit code 4, and connects to nothing. The message never contains the URL, because it can hold a password.
- `PG*` variables are removed: `PGHOSTADDR` would send a connection elsewhere.
- The tests drop only `ic_test_run`, a database they made themselves.

Its tests cover: a Neon host, another database name, `?host=` with another host, no port, no host, a SQLite address, nonsense, and one good address.

**Tests that must change to run on Postgres.** The first run on Postgres 17 and 18 failed in the same five tests, all problems of the tests:

| Test | Change |
|---|---|
| `test_username_index_is_the_same_in_sqlite` (`test_db.py`) | Marked `sqlite_only`: it compares SQLite's own schema text. `test_username_index_is_the_same_in_postgres` covers the other side, and needs no server |
| `test_going_back_to_0003_...`, `test_going_back_to_0004_...` | Read the index from `pg_indexes` (`indexdef`) on Postgres |
| `test_an_old_offline_run_stops_the_upgrade` | `schema_and_runs()` reads `information_schema.columns` on Postgres |
| `test_a_failing_registration_logs_no_name_and_no_hash` (`test_auth.py`) | Drops all tables in the order `reversed(Base.metadata.sorted_tables)`, and expects `DBAPIError`: a missing table is another error type on Postgres |

**Two purchases at the same moment.** The tests in `tests/test_store.py` pass on Postgres as they are. Without `lock_user()`, they fail there too, so they do test it.

**Two last choices at the same moment.** Through the API, the lock of the run in memory lets only one save through, so the database never sees a race. The new test calls `db.save_run()` twice at the same moment, in two sessions, with the same run ID and the paths `AAC` and `AAB`. An `after_cursor_execute` listener sleeps 0.2 s after `INSERT INTO runs`, so the second insert really waits for the first. Expected: one record, and both calls return its path. It fails if `save_run()` does not handle the duplicate.

**Rejected:** a [service container](https://docs.github.com/en/actions/tutorials/use-containerized-services/create-postgresql-service-containers) of GitHub. It works, but then the image and its settings live in two places.

**Time.** The database tests took 35 s here. CI runs the suite about 3 times slower than this computer, so expect 1.5 to 2 minutes, beside the other jobs. A CI run takes about 1 minute now.

## Tests of the limits

New `tests/test_limits.py`. All but the last were tried, on SQLite and on Postgres 18:

- **70 requests:** `at_the_same_moment()` with 70 store requests and one for `/health`, with a `before_cursor_execute` listener that sleeps 0.02 s. All get 200, and `/health` takes less than 1 s. Without the limit it fails after 30 s.
- **No place gets free:** set `limits.DATABASE_WAIT` to 0.05 and `app.state.database_places` to `asyncio.Semaphore(0)`. Expect the exact 503, no new run, and 200 for `/health`, `/`, `/static/style.css` and `/api/stories`.
- **The place is free before the answer:** one place, and an ASGI wrapper around `app` that notes `places.locked()` at `http.response.start`. Never locked, for a 200, 422, 401 and 404. Without `scope="function"` it fails. This stands in for the silent readers, which need a real server.
- **Body borders:** the limit and one byte more, with and without a declared length (an iterator as `content`), for `/api/login`, the upload, `/` and an unknown address. The body starts with `secret7`, which must not come back.
- **False lengths:** call the app directly with a `content-length` header that does not match. A declared 300 MB must get 413 without one call of `receive`. So far, false lengths were only tried by hand, over a socket to a real server.

Existing tests that change:

- `test_unknown_username_looks_like_a_wrong_password`: its password of 100,000 characters becomes 10,000, so it still reaches the login.
- `test_every_route_needs_a_login` in `test_profile.py`: the 400,000 bytes without a login move to a test that expects 413, and 307,200 bytes take their place.
- `test_a_large_body_is_not_read_to_its_end`: replaced by the tests of `BodyLimit`.
- `test_upload_size_border`: takes `UPLOAD_MAX` from `app.api.limits`.

## The rule for live AI

**No AI call while holding a database place, a thread or a run's lock.** An AI call can take 20 seconds.

- **Place:** `CurrentUser` and `DbSession` keep their place until the route returns. So a route that waits for the AI cannot use them as they are. It checks the login in a short session that ends before the call, and saves in another one after it.
- **Thread:** the call is async, so it does not take one of the 40 threads.
- **Run's lock:** a request that waits for the lock holds a place and a thread, so a lock held during a call would block more than its own run.

Measured with 20 pretend AI calls of 8 s beside 40 offline requests: with routes that kept their place, all 40 got a 503. With routes that did not, all 40 succeeded within 0.3 s.

This change only writes the rule down, in ADR 0012 and `CLAUDE.md`. #23 builds the short login check and tests the rule.

## How to reproduce the problems

Save this outside the repo as `repro.py`, and run it from the root of the repo with `uv run python <folder>/repro.py many`, then `silent`, then `huge`. It makes its own SQLite file in a temporary folder and sets `DATABASE_URL` itself, so `.env` is not used. It starts and stops its own server.

```python
"""Usage: python repro.py many|silent|huge, from the repo root. Temporary SQLite only."""

import asyncio, os, socket, subprocess, sys, tempfile, time
from collections import Counter

import httpx

SERVER = """
import os, time, uvicorn
from sqlalchemy import event
from app.db import get_engine
from app.main import app
delay = float(os.environ["DELAY"])
@event.listens_for(get_engine(), "before_cursor_execute")
def slow(*_): time.sleep(delay)
uvicorn.run(app, port=int(os.environ["PORT"]), log_level="critical")
"""
mode = sys.argv[1]
folder = tempfile.mkdtemp()
with socket.socket() as free:
    free.bind(("127.0.0.1", 0))
    port = free.getsockname()[1]
env = os.environ | {
    "DATABASE_URL": f"sqlite:///{folder}/repro.db",
    "PYTHONPATH": os.getcwd(),
    "PORT": str(port),
    "DELAY": "0.1" if mode == "many" else "0",
}
subprocess.run(
    [sys.executable, "-m", "alembic", "upgrade", "head"],
    env=env,
    check=True,
    capture_output=True,
)
server = subprocess.Popen([sys.executable, "-c", SERVER], env=env)
url = f"http://127.0.0.1:{port}"


def memory() -> int:
    return (
        int(subprocess.check_output(["ps", "-o", "rss=", "-p", str(server.pid)]))
        // 1024
    )


async def timed(client, path, **options):
    start = time.monotonic()
    response = await client.get(path, **options)
    return response.status_code, round(time.monotonic() - start, 1)


async def main():
    async with httpx.AsyncClient(
        base_url=url, timeout=60, limits=httpx.Limits(max_connections=300)
    ) as client:
        while True:
            try:
                await client.get("/health")
                break
            except httpx.TransportError:
                await asyncio.sleep(0.1)
        body = {"username": "Dana", "password": "correct-horse"}
        await client.post("/api/register", json=body)
        token = (await client.post("/api/login", json=body)).json()["token"]
        dana = {"Authorization": f"Bearer {token}"}
        if mode == "many":
            players = [
                asyncio.create_task(timed(client, "/api/store", headers=dana))
                for _ in range(70)
            ]
            await asyncio.sleep(0.5)
            pages = await asyncio.gather(
                *(timed(client, path) for path in ("/health", "/", "/static/style.css"))
            )
            done = await asyncio.gather(*players)
            print(
                "70 requests:",
                Counter(status for status, _ in done),
                "slowest",
                max(t for _, t in done),
                "s",
            )
            print("/health, page, style.css:", pages)
        elif mode == "silent":
            picture = b"\xff\xd8\xff" + b"x" * 300_000
            profile = (
                await client.put("/api/profile/upload", content=picture, headers=dana)
            ).json()
            request = (
                f"GET {profile['picture']['url']} HTTP/1.1\r\nHost: x\r\n\r\n".encode()
            )
            silent = []
            for _ in range(20):
                reader = socket.socket()
                reader.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, 2048)
                reader.connect(("127.0.0.1", port))
                reader.sendall(request * 8)  # more than the buffers of the system hold
                silent.append(reader)
            await asyncio.sleep(1.5)
            print(
                "the store, beside 20 silent readers:",
                await timed(client, "/api/store", headers=dana),
            )
        else:

            async def chunks():
                for _ in range(300):
                    yield b"x" * 1024 * 1024

            for name, content in (
                ("declared", b"x" * 300 * 1024 * 1024),
                ("no length", chunks()),
            ):
                before, peak, sending = (
                    memory(),
                    0,
                    asyncio.create_task(
                        client.post(
                            "/api/login",
                            content=content,
                            headers={"Content-Type": "application/json"},
                        )
                    ),
                )
                while not sending.done():
                    peak = max(peak, await asyncio.to_thread(memory))
                    await asyncio.sleep(0.02)
                print(
                    f"300 MB, {name}:",
                    sending.exception()
                    or (sending.result().status_code, sending.result().text),
                    f"memory {before} -> {peak} MB",
                )


try:
    asyncio.run(main())
finally:
    server.kill()
```

| Mode | Before | After |
|---|---|---|
| `many` | 38 times 200, 32 times 500, slowest 31.2 s; `/health` 29.6 s | 70 times 200, slowest 2.1 s; `/health` 0.0 s |
| `silent` | 500 after 30.0 s | 200 after 0.0 s |
| `huge` | 422, memory 91 to 1,007 MB, and 1,629 MB after the second | 413, memory 92 to 94 MB |

`silent` works because each reader has a tiny receive buffer and asks 8 times for a picture of 300 KB, which is more than the system keeps for it.

**The messages in a browser.** Start the app with `DATABASE_URL` set to a temporary file. A variable that is set wins over `.env`, so never start it without one.

- **503:** start it from a small file outside the repo that imports `app` and adds one route which sets `app.state.database_places` to `asyncio.Semaphore(0)`, and one that sets it back. Then log in, make a choice, open the store and buy an item.
- **413 for a picture:** the page shrinks every picture, so make the server refuse it: in the same file, set `limits.UPLOAD_MAX = 1000`.
- **413 for a login:** paste a password of 20,000 characters.

## Risks / Trade-offs

- **15 places and 5 seconds were measured on a Mac, not on Render** → both are single constants, checked again in #31.
- **A new route opens its own session and skips the limit** → ADR 0012 names `DbSession` as the only way.
- **A 503 can take the place of a normal answer,** such as 401 or "already owned" → it says that nothing happened, and the page then loads what is true.
- **The digest gets old** → it is changed by hand, together with the tag, when Neon changes.
- **On SQLite in development, writers still take turns** → as before.

**What stays open,** to be listed in `SECURITY.md`:

- **Very many connections at once:** each can hold up to 300 KB of an upload. About 1,000 of them could fill the 512 MB of Render.
- **Clients that send very slowly:** they hold a connection and up to 300 KB, but no thread and no database place.
- **Password hashing on Render's slow processor:** a login keeps its database place while its password is hashed, at most 4 at a time. Many logins at once can cause 503s for others. This is measured in #31, together with a limit on login attempts.
