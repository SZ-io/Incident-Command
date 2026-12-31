"""Many requests at once, and requests that are too large (server-limits spec).

Clients that never read their answer, and the memory of the server, need a real server.
They were checked by hand.
"""

import asyncio
import json
import logging
import time
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from threading import Event

import pytest
from fastapi.testclient import TestClient
from helpers import STORY_ID, at_the_same_moment, bearer, login, new_login
from sqlalchemy import event

from app.api import limits
from app.db import MAX_CONNECTIONS
from app.main import app

BUSY = (503, {"detail": "the server is busy"})
LARGE_REQUEST = (413, {"detail": "the request is larger than 16 KB"})
LARGE_PICTURE = (413, {"detail": "the picture is larger than 300 KB"})
UPLOAD = "/api/profile/upload"
JPEG = b"\xff\xd8\xff"


@pytest.fixture
def client(database) -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


@pytest.fixture
def dana(client) -> dict[str, str]:
    return new_login(client, "Dana")


def answer(response) -> tuple[int, object]:
    return response.status_code, response.json()


@contextmanager
def only(count: int) -> Iterator[asyncio.Semaphore]:
    """This many places. monkeypatch cannot put back a value of `app.state`."""
    before = app.state.database_places
    app.state.database_places = asyncio.Semaphore(count)
    try:
        yield app.state.database_places
    finally:
        app.state.database_places = before


# Requests that use the database


def test_limits():
    assert (MAX_CONNECTIONS, limits.DATABASE_WAIT) == (15, 5)
    assert (limits.BODY_MAX, limits.UPLOAD_MAX) == (16_384, 307_200)


def test_the_pool_has_one_connection_for_each_place(client, database):
    assert database.pool.size() + database.pool._max_overflow == 15
    assert app.state.database_places._value == 15


def test_70_requests_at_the_same_moment(client, dana, database):
    @event.listens_for(database, "before_cursor_execute")
    def slow(*_) -> None:
        time.sleep(0.02)

    def store() -> int:
        return client.get("/api/store", headers=dana).status_code

    def health() -> float:
        start = time.monotonic()
        assert client.get("/health").status_code == 200
        return time.monotonic() - start

    *stores, waited = at_the_same_moment(*[store] * 70, health)
    assert Counter(stores) == {200: 70}
    assert waited < 1


def test_no_place_gets_free(client, dana, monkeypatch):
    monkeypatch.setattr(limits, "DATABASE_WAIT", 0.05)
    with only(0):
        response = client.post("/api/runs", json={"story_id": STORY_ID}, headers=dana)
        assert answer(response) == BUSY
        assert response.headers["retry-after"] == "5"
        assert app.state.runs._entries == {}
        # The login check uses the database too, so it is behind the limit.
        assert answer(client.get("/api/profile", headers=bearer("wrong"))) == BUSY
        assert answer(login(client)) == BUSY
        for path in ("/health", "/", "/static/style.css", "/api/stories"):
            assert client.get(path).status_code == 200


def test_a_busy_choice_and_purchase_change_nothing(client, dana, monkeypatch):
    run = client.post("/api/runs", json={"story_id": STORY_ID}, headers=dana).json()
    url = f"/api/runs/{run['id']}"
    choice = {"turn": 1, "option": "A"}
    before = client.get(url, headers=dana).json()
    store = client.get("/api/store", headers=dana).json()
    monkeypatch.setattr(limits, "DATABASE_WAIT", 0.05)
    with only(0):
        busy_choice = client.post(f"{url}/choices", json=choice, headers=dana)
        busy_purchase = client.post(
            "/api/store/purchases", json={"item": "bug"}, headers=dana
        )
    assert answer(busy_choice) == answer(busy_purchase) == BUSY
    assert client.get(url, headers=dana).json() == before
    assert client.get("/api/store", headers=dana).json() == store
    again = client.post(f"{url}/choices", json=choice, headers=dana)
    assert again.json()["path"] == "A"


def test_the_place_is_free_before_the_answer(client, dana, database):
    """So a client that never reads its answer keeps nobody waiting."""
    seen = []

    async def watched(scope, receive, send):
        async def watch(message):
            if message["type"] == "http.response.start":
                connections = database.pool.checkedout()
                locked = app.state.database_places.locked()
                seen.append((message["status"], locked, connections))
            await send(message)

        await app(scope, receive, watch)

    def fail(*_) -> None:
        raise RuntimeError

    # Not entered with `with`: the app has already started.
    watcher = TestClient(watched, raise_server_exceptions=False)
    with only(1):
        watcher.get("/api/store", headers=dana)
        watcher.post("/api/runs", json={}, headers=dana)
        watcher.get("/api/store")
        watcher.get("/api/pictures/unknown")
        event.listen(database, "before_cursor_execute", fail)
        watcher.get("/api/store", headers=dana)
        event.remove(database, "before_cursor_execute", fail)
    assert seen == [(status, False, 0) for status in (200, 422, 401, 404, 500)]


def scope_of(path: str, headers: dict[str, str], method: str = "GET") -> dict:
    return {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
        "client": ("127.0.0.1", 1),
        "server": ("127.0.0.1", 80),
    }


def test_cancelled_requests_give_their_place_back(client, dana, database):
    started, ended, go_on = [], [], Event()

    @event.listens_for(database, "before_cursor_execute")
    def wait(*_) -> None:
        started.append(1)
        go_on.wait(timeout=5)

    @event.listens_for(database, "after_cursor_execute")
    def end(*_) -> None:
        ended.append(1)

    async def receive():
        return {"type": "http.request", "body": b""}

    async def send(_message):
        pass

    async def cancel_all() -> int:
        with only(2) as places:
            # Two have a place and are in a query, and three wait for one.
            scopes = [scope_of("/api/store", dana) for _ in range(5)]
            requests = [asyncio.create_task(app(s, receive, send)) for s in scopes]
            async with asyncio.timeout(5):
                while len(started) < 2:
                    await asyncio.sleep(0.01)
            assert places.locked()
            for request in requests:
                request.cancel()
            done = await asyncio.gather(*requests, return_exceptions=True)
            assert {type(error) for error in done} == {asyncio.CancelledError}
            free = places._value
            # The two queries still run in their threads. They end before the database.
            go_on.set()
            async with asyncio.timeout(5):
                while len(ended) < 2:
                    await asyncio.sleep(0.01)
            await asyncio.sleep(0.1)
            return free

    assert asyncio.run(cancel_all()) == 2
    assert database.pool.checkedout() == 0


# Requests that are too large


def pieces(body: bytes) -> Iterator[bytes]:
    """With this as the content, a request declares no length."""
    for start in range(0, len(body), 5000):
        yield body[start : start + 5000]


@pytest.mark.parametrize("declared", [True, False], ids=["declared", "no length"])
@pytest.mark.parametrize(
    ("method", "path", "limit", "accepted", "too_large"),
    [
        ("POST", "/api/login", 16_384, 422, LARGE_REQUEST),
        ("POST", "/api/register", 16_384, 422, LARGE_REQUEST),
        ("PUT", UPLOAD, 307_200, 401, LARGE_PICTURE),
        ("GET", "/", 16_384, 200, LARGE_REQUEST),
        ("POST", "/unknown", 16_384, 404, LARGE_REQUEST),
    ],
)
def test_body_border(
    client, caplog, method, path, limit, accepted, too_large, declared
):
    caplog.set_level(logging.DEBUG)
    start = b'{"username": "Dana", "password": "secret7", "x": "'
    headers = {"Content-Type": "application/json"}
    for size in (limit, limit + 1):
        body = start.ljust(size, b"x")
        content = body if declared else pieces(body)
        response = client.request(method, path, content=content, headers=headers)
        assert "secret7" not in response.text + str(response.headers)
        if size == limit:
            assert response.status_code == accepted
        else:
            assert answer(response) == too_large
    assert "secret7" not in caplog.text


def test_a_login_of_the_largest_size_is_a_normal_login(client, dana):
    body = b'{"username": "Dana", "password": "correct-horse"}'.ljust(16_384)
    headers = {"Content-Type": "application/json"}
    login = client.post("/api/login", content=body, headers=headers)
    assert login.status_code == 200
    login = client.post("/api/login", content=body + b" ", headers=headers)
    assert answer(login) == LARGE_REQUEST


@pytest.mark.parametrize("declared", [True, False], ids=["declared", "no length"])
def test_upload_of_the_largest_size(client, dana, declared):
    body = JPEG.ljust(307_200, b"x")
    content = body if declared else pieces(body)
    view = client.put(UPLOAD, content=content, headers=dana).json()
    assert client.get(view["picture"]["url"]).content == body


def call(path: str, length: str | None, chunks: Iterator[bytes]) -> tuple:
    """Call the app without a server, which would check the length itself. Returns the
    status, the answer, and how many pieces the app read.
    """
    sent, reads = [], []

    async def receive():
        reads.append(1)
        return {"type": "http.request", "body": next(chunks), "more_body": True}

    async def send(message):
        sent.append(message)

    headers = {} if length is None else {"content-length": length}
    asyncio.run(app(scope_of(path, headers, "POST"), receive, send))
    body = b"".join(message.get("body", b"") for message in sent)
    return sent[0]["status"], json.loads(body), len(reads)


@pytest.mark.parametrize(
    ("path", "too_large", "reads"),
    [("/api/login", LARGE_REQUEST, 17), (UPLOAD, LARGE_PICTURE, 301)],
)
def test_a_false_length(path, too_large, reads):
    def endless() -> Iterator[bytes]:
        while True:
            yield b"x" * 1024

    # Refused at once: not one piece is read.
    assert call(path, str(300 * 1024 * 1024), endless()) == (*too_large, 0)
    # Too small or missing: reading stops at the first piece over the limit.
    assert call(path, "10", endless()) == (*too_large, reads)
    assert call(path, None, endless()) == (*too_large, reads)
