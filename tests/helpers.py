"""Data and small tools shared by the tests."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from threading import Barrier
from uuid import uuid4

from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import URL, make_url, select
from sqlalchemy.exc import ArgumentError

from app.db import Run, Session, User
from app.game import rank

ALEMBIC = Config(Path(__file__).parent.parent / "alembic.ini")

PASSWORD = "correct-horse"
STORY_ID = "cicd-token-leak"
NOON = datetime(2026, 1, 2, 12, 0, tzinfo=UTC)
LOG = "[02:44:12] CRIT aws-iam: s3:ListBuckets from role/ci-runner-prod"


def option(id: str, text: str, *changes: int) -> dict:
    meters = ("uptime", "exposure", "evidence", "speed")
    return {
        "id": id,
        "text": text,
        "hint": "stops the leak · releases stop",
        "effects": dict(zip(meters, changes, strict=True)),
        "lesson": "Stops the leak, but pauses releases.",
    }


def make_turn(path: str = "", value: object = None) -> dict:
    """A valid Turn 2, with the value at a path such as "options.1.hint" replaced."""
    turn = {
        "turn": 2,
        "title": "CI/CD token leak",
        "mitre": "T1530",
        "situation": "The attacker listed your S3 buckets. Release queues are backing up.",
        "logs": [
            LOG,
            "[02:44:19] ALERT net-egress: 42 MB outbound to 203.0.113.7:443",
            "[23:59:59] INFO backup-job: env-backups bucket being read",
        ],
        "options": [
            option("A", "Revoke the IAM role and pause all pipelines", -10, -20, 0, 10),
            option("B", "Rotate one secret key, keep jobs running", 5, 10, 0, -5),
            option("C", "Make the role read-only and watch", 0, -5, 15, -15),
        ],
    }
    if path:
        *parents, last = [int(key) if key.isdigit() else key for key in path.split(".")]
        target = turn
        for key in parents:
            target = target[key]
        target[last] = value
    return turn


def at_the_same_moment(*actions: Callable[[], object]) -> list[object]:
    """The results of threads that start together. One action runs twice, several run
    once each.
    """
    if len(actions) == 1:
        actions *= 2
    barrier = Barrier(len(actions))

    def start(action: Callable[[], object]) -> object:
        barrier.wait(timeout=5)
        return action()

    with ThreadPoolExecutor(len(actions)) as pool:
        return list(pool.map(start, actions))


def postgres_server(url: str) -> URL:
    """The test server of TEST_POSTGRES_URL. ValueError if it may be a real one."""
    try:
        server = make_url(url)
    except (ArgumentError, ValueError):  # ValueError: a bad port, and it quotes it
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


def register(client: TestClient, username: str = "Dana", password: str = PASSWORD):
    return client.post(
        "/api/register", json={"username": username, "password": password}
    )


def login(client: TestClient, username: str = "Dana", password: str = PASSWORD):
    return client.post("/api/login", json={"username": username, "password": password})


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def new_login(client: TestClient, username: str = "Dana") -> dict[str, str]:
    """Register this user and log in. Returns the header with the token."""
    assert register(client, username).status_code == 201
    return bearer(login(client, username).json()["token"])


def finished(database, username: str, score: int, minutes: int = 0, **changes) -> str:
    """Save a run of this user in the database. Returns its ID."""
    with Session(database) as session:
        user = session.scalars(select(User).where(User.username == username)).one()
        values = {
            "id": uuid4(),
            "user_id": user.id,
            "path": "AAC",
            "uptime": 95,
            "exposure": 0,
            "evidence": 95,
            "speed": 70,
            "score": score,
            "rank": rank(score),
            "mode": "offline",
            "story_id": STORY_ID,
            "finished_at": NOON + timedelta(minutes=minutes),
        }
        run = Run(**(values | changes))
        session.add(run)
        session.commit()
        return str(run.id)


def read_later(run: dict) -> dict:
    """The last answer of a run as every later answer gives it: rare unlocks come once."""
    if run["result"] is None:
        return run
    return run | {"result": run["result"] | {"unlocks": []}}


def play(client, headers, path: str, story_id: str = STORY_ID) -> dict:
    """The last answer of a new run with these choices."""
    response = client.post("/api/runs", json={"story_id": story_id}, headers=headers)
    url = f"/api/runs/{response.json()['id']}/choices"
    for turn, option in enumerate(path, start=1):
        body = {"turn": turn, "option": option}
        response = client.post(url, json=body, headers=headers)
        assert response.status_code == 200
    return response.json()
