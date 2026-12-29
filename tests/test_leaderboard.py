"""GET /api/leaderboard (runs spec). The order of equal scores is in test_db.py.

These tests use a migrated SQLite file and real tokens.
"""

import json
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from helpers import new_login
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import Run, User
from app.main import app
from app.stories import load_stories

STORY = load_stories()["cicd-token-leak"]
STORY_NAME = {"id": STORY.id, "title": STORY.title}
NOON = datetime(2026, 1, 2, 12, 0, tzinfo=UTC)


@pytest.fixture
def client(database) -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


@pytest.fixture
def dana(client) -> dict[str, str]:
    return new_login(client, "Dana")


@pytest.fixture
def omer(client) -> dict[str, str]:
    return new_login(client, "Omer")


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
            "rank": "S" if score >= 90 else "A" if score >= 75 else "B",
            "mode": "offline",
            "story_id": STORY.id,
            "finished_at": NOON + timedelta(minutes=minutes),
        }
        run = Run(**(values | changes))
        session.add(run)
        session.commit()
        return str(run.id)


def leaderboard(client, headers) -> list[dict]:
    response = client.get("/api/leaderboard", headers=headers)
    assert response.status_code == 200
    return response.json()


def play(client, headers, path: str) -> dict:
    """The last answer of a new run with these choices."""
    response = client.post("/api/runs", json={"story_id": STORY.id}, headers=headers)
    url = f"/api/runs/{response.json()['id']}/choices"
    for turn, option in enumerate(path, start=1):
        body = {"turn": turn, "option": option}
        response = client.post(url, json=body, headers=headers)
        assert response.status_code == 200
    return response.json()


def test_check_7_leaderboard_order(client, dana, database):
    new_login(client, "Omer")
    new_login(client, "Noa")
    for username, score in [("Dana", 60), ("Omer", 90), ("Noa", 75)]:
        finished(database, username, score)
    rows = leaderboard(client, dana)
    assert [row["score"] for row in rows] == [90, 75, 60]
    assert [row["username"] for row in rows] == ["Omer", "Noa", "Dana"]


def test_one_row_per_player_with_the_best_of_both_modes(client, dana, omer, database):
    finished(database, "Dana", 90)
    finished(database, "Dana", 75, 1, mode="live", story_id=None)
    finished(database, "Omer", 83, 2)
    assert leaderboard(client, dana) == [
        {
            "username": "Dana",
            "score": 90,
            "rank": "S",
            "mode": "offline",
            "story": STORY_NAME,
            "you": True,
        },
        {
            "username": "Omer",
            "score": 83,
            "rank": "A",
            "mode": "offline",
            "story": STORY_NAME,
            "you": False,
        },
    ]


def test_a_played_run_is_listed_and_only_a_better_one_replaces_it(client, dana):
    play(client, dana, "ABB")
    assert [row["score"] for row in leaderboard(client, dana)] == [58]
    play(client, dana, "AAC")
    assert [row["score"] for row in leaderboard(client, dana)] == [90]
    play(client, dana, "ABB")
    assert [row["score"] for row in leaderboard(client, dana)] == [90]


def test_a_run_in_progress_is_not_listed(client, dana):
    play(client, dana, "AA")
    assert leaderboard(client, dana) == []


def test_only_the_row_of_the_user_who_asks_is_marked(client, dana, omer, database):
    finished(database, "Dana", 90)
    finished(database, "Omer", 83)

    def marked(headers) -> list[str]:
        rows = leaderboard(client, headers)
        return [row["username"] for row in rows if row["you"]]

    assert marked(dana) == ["Dana"]
    assert marked(omer) == ["Omer"]
    assert marked(new_login(client, "Noa")) == []


def test_live_run_and_removed_story(client, dana, omer, database):
    finished(database, "Dana", 90, mode="live", story_id=None)
    finished(database, "Omer", 83, story_id="removed-story")
    live, removed = leaderboard(client, dana)
    assert (live["mode"], live["story"]) == ("live", {"id": None, "title": None})
    assert removed["story"] == {"id": "removed-story", "title": None}


def test_nothing_gives_away_a_path(client, dana, omer, database):
    # This user ID cannot be another number of the answer by chance.
    with Session(database) as session:
        session.add(User(id=987654, username="Noa", password_hash="hash"))
        session.commit()
    run_id = play(client, dana, "AAC")["id"]
    other_id = finished(database, "Noa", 83)
    rows = leaderboard(client, omer)
    assert len(rows) == 2
    for row in rows:
        assert set(row) == {"username", "score", "rank", "mode", "story", "you"}
        assert set(row["story"]) == {"id", "title"}
    text = json.dumps(rows)
    lessons = [
        option.lesson for turn in STORY.turns.values() for option in turn.options
    ]
    for secret in ["AAC", run_id, other_id, "987654", *lessons]:
        assert secret not in text


def test_no_finished_runs(client, dana):
    assert leaderboard(client, dana) == []


def test_leaderboard_needs_a_login(client):
    response = client.get("/api/leaderboard")
    assert (response.status_code, response.json()) == (401, {"detail": "not logged in"})
