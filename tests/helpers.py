"""Data and small tools shared by the tests."""

from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

from alembic.config import Config
from fastapi.testclient import TestClient

ALEMBIC = Config(Path(__file__).parent.parent / "alembic.ini")

PASSWORD = "correct-horse"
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


def at_the_same_moment(action: Callable[[], object]) -> list[object]:
    """The results of two threads that start the action together."""
    barrier = Barrier(2)

    def start(_: int) -> object:
        barrier.wait(timeout=5)
        return action()

    with ThreadPoolExecutor(2) as pool:
        return list(pool.map(start, range(2)))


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
