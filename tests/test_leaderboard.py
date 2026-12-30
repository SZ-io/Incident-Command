"""GET /api/leaderboard (runs spec). The order of equal scores is in test_db.py.

These tests use a migrated SQLite file and real tokens.
"""

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from helpers import finished, new_login, play
from sqlalchemy.orm import Session

from app.db import User
from app.main import app
from app.stories import load_stories

STORY = load_stories()["cicd-token-leak"]
STORY_NAME = {"id": STORY.id, "title": STORY.title}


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


def leaderboard(client, headers) -> list[dict]:
    response = client.get("/api/leaderboard", headers=headers)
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
            "picture": None,
            "frame": None,
            "medal": None,
        },
        {
            "username": "Omer",
            "score": 83,
            "rank": "A",
            "mode": "offline",
            "story": STORY_NAME,
            "you": False,
            "picture": None,
            "frame": None,
            "medal": None,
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
        assert set(row) == {
            "username",
            "score",
            "rank",
            "mode",
            "story",
            "you",
            "picture",
            "frame",
            "medal",
        }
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
