"""The game API and its run store (game spec)."""

import time
from collections.abc import Iterator
from itertools import product
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from helpers import at_the_same_moment, read_later

from app.api import RunNotFound, RunStore, current_user
from app.db import Base, Session, User
from app.game import ChoiceRejected, Run
from app.main import app
from app.stories import StoryRejected, load_stories

STORY = load_stories()["cicd-token-leak"]
START_METERS = {"uptime": 95, "exposure": 10, "evidence": 50, "speed": 50}
USER_ID = 7


@pytest.fixture(autouse=True)
def logged_in(monkeypatch) -> None:
    """Every request comes from one user, with no token."""
    user = User(id=USER_ID, username="Dana")
    monkeypatch.setitem(app.dependency_overrides, current_user, lambda: user)


@pytest.fixture
def user_in_database(engine) -> None:
    """The tables and that user, because a finished run is saved."""
    Base.metadata.create_all(engine)  # faster than the migrations
    with Session(engine) as session:
        session.add(User(id=USER_ID, username="Dana", password_hash="hash"))
        session.commit()


@pytest.fixture
def client(user_in_database) -> Iterator[TestClient]:
    with TestClient(app) as client:  # runs the startup, so every test gets a new store
        yield client


def start(client: TestClient) -> dict:
    response = client.post("/api/runs", json={"story_id": STORY.id})
    assert response.status_code == 201
    return response.json()


def choose(client: TestClient, run_id: str, turn: object, option: object):
    return client.post(
        f"/api/runs/{run_id}/choices", json={"turn": turn, "option": option}
    )


def read(client: TestClient, run_id: str) -> dict:
    response = client.get(f"/api/runs/{run_id}")
    assert response.status_code == 200
    return response.json()


def play(client: TestClient, path: str) -> list[dict]:
    """Every response of a new run with these choices, from the start on."""
    responses = [start(client)]
    for number, option in enumerate(path, start=1):
        response = choose(client, responses[0]["id"], number, option)
        assert response.status_code == 200
        responses.append(response.json())
    return responses


def chosen_lessons(path: str) -> list[str]:
    return [
        STORY.turns[path[:i]].options["ABC".index(option)].lesson
        for i, option in enumerate(path)
    ]


def new_run() -> Run:
    return Run(uuid4(), USER_ID, "offline", STORY.id, (STORY.turns[""],))


# The store


def test_two_identical_updates_at_the_same_moment():
    store = RunStore()
    run = new_run()
    store.add(run)

    def slow_choice(run: Run) -> Run:
        time.sleep(0.05)  # without the lock, both threads would read the same run
        return run.choose(1, "A")

    def choose() -> str:
        try:
            return store.update(run.id, USER_ID, slow_choice).path
        except ChoiceRejected:
            return "rejected"

    assert sorted(at_the_same_moment(choose)) == ["A", "rejected"]
    assert store.get(run.id, USER_ID) == run.choose(1, "A")


def test_failed_update_stores_nothing():
    store = RunStore()
    run = new_run()
    store.add(run)

    def fail_late(run: Run) -> Run:
        run.choose(1, "A")
        raise RuntimeError("after the choice")

    with pytest.raises(RuntimeError):
        store.update(run.id, USER_ID, fail_late)
    assert store.get(run.id, USER_ID) == run
    # The lock is free again.
    assert store.update(run.id, USER_ID, lambda run: run.choose(1, "B")).path == "B"


def test_unknown_run_in_the_store():
    store = RunStore()
    with pytest.raises(RunNotFound):
        store.get(uuid4(), USER_ID)
    with pytest.raises(RunNotFound):
        store.update(uuid4(), USER_ID, lambda run: run)


def test_oldest_run_is_dropped_above_1000():
    store = RunStore()
    oldest, *newer = [new_run() for _ in range(1001)]
    store.add(oldest)
    for run in newer[:-1]:
        store.add(run)
    # Exactly 1,000 so far. A choice does not make the oldest run newer.
    store.update(oldest.id, USER_ID, lambda run: run.choose(1, "A"))
    store.add(newer[-1])
    with pytest.raises(RunNotFound):
        store.get(oldest.id, USER_ID)
    for run in newer:
        assert store.update(run.id, USER_ID, lambda run: run.choose(1, "A")).path == "A"


# Startup


def test_bad_story_stops_startup(tmp_path, monkeypatch):
    (tmp_path / "broken.json").write_text("{", encoding="utf-8")
    monkeypatch.setattr("app.main.load_stories", lambda: load_stories(tmp_path))
    with pytest.raises(StoryRejected, match="broken"), TestClient(app):
        pass


def test_health_after_startup(client):
    assert client.get("/health").json() == {"status": "ok"}


# Listing, starting and reading


def test_story_list_has_only_id_title_and_intro(client):
    response = client.get("/api/stories")
    assert response.status_code == 200
    assert response.json() == [
        {"id": story.id, "title": story.title, "intro": story.intro}
        for story in load_stories().values()
    ]


def test_new_run(client):
    run = start(client)
    first = STORY.turns[""]
    assert run == {
        "id": run["id"],
        "mode": "offline",
        "status": "playing",
        "story": {"id": STORY.id, "title": STORY.title},
        "path": "",
        "meters": START_METERS,
        "turn": {
            "number": 1,
            "title": first.title,
            "mitre": {"id": "T1552", "name": "Unsecured Credentials"},
            "situation": first.situation,
            "logs": list(first.logs),
            "options": [
                {"id": option.id, "text": option.text, "hint": option.hint}
                for option in first.options
            ],
        },
        "result": None,
        "failure": None,
    }
    assert read(client, run["id"]) == run


def test_unknown_story(client):
    response = client.post("/api/runs", json={"story_id": "no-such-story"})
    assert (response.status_code, response.json()) == (
        404,
        {"detail": "story not found"},
    )


@pytest.mark.parametrize("body", [{}, {"story_id": STORY.id, "mode": "live"}])
def test_bad_start_request(client, body):
    assert client.post("/api/runs", json=body).status_code == 422


def test_unknown_run(client):
    for response in (
        client.get(f"/api/runs/{uuid4()}"),
        choose(client, uuid4(), 1, "A"),
    ):
        assert (response.status_code, response.json()) == (
            404,
            {"detail": "run not found"},
        )


def test_malformed_run_id(client):
    assert client.get("/api/runs/not-an-id").status_code == 422
    assert choose(client, "not-an-id", 1, "A").status_code == 422


# Playing


def test_check_10_a_a_c_without_a_key(client, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    _, first, second, last = play(client, "AAC")
    assert (first["path"], first["turn"]["number"]) == ("A", 2)
    assert first["turn"]["title"] == STORY.turns["A"].title
    assert first["meters"] == {
        "uptime": 90,
        "exposure": 20,
        "evidence": 70,
        "speed": 60,
    }
    assert (second["path"], second["turn"]["number"]) == ("AA", 3)
    assert second["turn"]["title"] == STORY.turns["AA"].title
    assert second["meters"] == {
        "uptime": 80,
        "exposure": 5,
        "evidence": 75,
        "speed": 80,
    }
    assert (last["path"], last["status"], last["turn"]) == ("AAC", "finished", None)
    assert last["meters"] == {
        "uptime": 95,
        "exposure": 0,
        "evidence": 95,
        "speed": 70,
    }
    assert (last["result"]["score"], last["result"]["rank"]) == (90, "S")
    # The debrief can be loaded again.
    assert read(client, last["id"]) == read_later(last)


def test_debrief_follows_the_path(client):
    last = play(client, "ACB")[-1]
    turns = [STORY.turns[""], STORY.turns["A"], STORY.turns["AC"]]
    chosen = [turns[0].options[0], turns[1].options[2], turns[2].options[1]]
    assert last["result"]["debrief"] == {
        "lessons": [
            {
                "turn": number,
                "title": turn.title,
                "option": option.id,
                "text": option.text,
                "lesson": option.lesson,
            }
            for number, turn, option in zip((1, 2, 3), turns, chosen, strict=True)
        ]
    }


@pytest.mark.parametrize(
    ("path", "turn", "option", "status"),
    [
        ("", 1, "D", 422),
        ("", 1, "a", 422),
        ("", 0, "A", 422),
        ("", 4, "A", 422),
        ("", "1", "A", 422),
        ("", True, "A", 422),
        ("", 2, "A", 409),  # a later turn
        ("AA", 1, "B", 409),  # an earlier turn
        ("A", 1, "A", 409),  # the same choice again
        ("AAC", 3, "C", 409),  # after the end
    ],
)
def test_rejected_choice_leaves_the_run_unchanged(client, path, turn, option, status):
    before = play(client, path)[-1]
    response = choose(client, before["id"], turn, option)
    assert response.status_code == status
    assert response.json().keys() == {"detail"}
    assert read(client, before["id"]) == read_later(before)


def test_unexpected_field_in_a_choice(client):
    run = start(client)
    response = client.post(
        f"/api/runs/{run['id']}/choices",
        json={"turn": 1, "option": "A", "effects": {"uptime": 100}},
    )
    assert response.status_code == 422
    assert read(client, run["id"]) == run


def test_two_identical_choices_at_the_same_moment(client, monkeypatch):
    run = start(client)
    real_choose = Run.choose

    def slow_choose(run: Run, turn: int, option: str) -> Run:
        time.sleep(0.05)  # without the lock, both requests would read the same run
        return real_choose(run, turn, option)

    monkeypatch.setattr(Run, "choose", slow_choose)
    responses = at_the_same_moment(lambda: choose(client, run["id"], 1, "A"))
    assert sorted(response.status_code for response in responses) == [200, 409]
    after = read(client, run["id"])
    assert (after["path"], after["turn"]["number"]) == ("A", 2)
    assert after["meters"]["uptime"] == 90  # -5 once, not twice


# Rules across whole runs


def keys_and_texts(data: object) -> Iterator[str]:
    """Every key and every text anywhere in a JSON response."""
    if isinstance(data, dict):
        yield from data
        data = list(data.values())
    if isinstance(data, list):
        for item in data:
            yield from keys_and_texts(item)
    elif isinstance(data, str):
        yield data


@pytest.mark.parametrize("path", ["".join(p) for p in product("ABC", repeat=3)])
def test_no_effects_and_no_early_lessons(client, path):
    all_lessons = {o.lesson for turn in STORY.turns.values() for o in turn.options}
    stories = client.get("/api/stories").json()
    *playing, last = play(client, path)

    for response in [stories, *playing]:
        found = set(keys_and_texts(response))
        assert not found & {"effects", "lesson", "lessons"}
        assert not found & all_lessons
    for response in playing:
        for option in response["turn"]["options"]:
            assert option.keys() == {"id", "text", "hint"}

    for response in [last, read(client, last["id"])]:
        found = set(keys_and_texts(response))
        assert "effects" not in found
        assert found & all_lessons == set(chosen_lessons(path))


def test_check_8_same_path_same_result(client):
    first, second = play(client, "AAC")[-1], play(client, "AAC")[-1]
    assert first["id"] != second["id"]
    # Only the first of them can earn a medal, and one of these is rare.
    assert first["result"].pop("unlocks") and not second["result"].pop("unlocks")
    assert first["result"].pop("medals") and not second["result"].pop("medals")
    points = [run["result"].pop("points") for run in (first, second)]
    assert points == [90, 0]
    assert first | {"id": None} == second | {"id": None}


def test_exposure_is_raw(client):
    last = play(client, "CAA")[-1]
    assert last["meters"]["exposure"] == 5  # not 95


def test_two_runs_do_not_affect_each_other(client):
    first, second = start(client), start(client)
    after = choose(client, first["id"], 1, "A").json()
    assert read(client, second["id"]) == second
    choose(client, second["id"], 1, "C")
    assert read(client, first["id"]) == after


def test_restart_loses_a_run_in_progress(user_in_database):
    with TestClient(app) as client:
        run = play(client, "A")[-1]
    with TestClient(app) as client:
        assert choose(client, run["id"], 2, "A").status_code == 404
        assert client.get(f"/api/runs/{run['id']}").status_code == 404
        assert play(client, "AAC")[-1]["status"] == "finished"
