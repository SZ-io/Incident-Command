"""Finished runs in the database (runs and game specs).

These tests use the real path: a migrated database and real tokens.
"""

import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime
from itertools import product
from threading import Event
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from helpers import at_the_same_moment, new_login, read_later
from sqlalchemy import event, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.api import saved
from app.db import Run, SaveFailed, User, save_run
from app.main import app
from app.stories import Story, load_stories

STORIES = load_stories()
STORY = STORIES["cicd-token-leak"]
MAILBOX = STORIES["mailbox-takeover"]
CLINIC = STORIES["ransomware-clinic"]
NOT_FOUND = (404, {"detail": "run not found"})
FINISHED = (409, {"detail": "the run is finished"})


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


def restarted() -> TestClient:
    """The same database with empty memory. Use it in a `with` statement."""
    return TestClient(app)


def answer(response) -> tuple[int, object]:
    return response.status_code, response.json()


def choose(client, headers, run_id, turn: int, option: str):
    body = {"turn": turn, "option": option}
    return client.post(f"/api/runs/{run_id}/choices", json=body, headers=headers)


def read(client, headers, run_id):
    return client.get(f"/api/runs/{run_id}", headers=headers)


def my_runs(client, headers) -> list[dict]:
    response = client.get("/api/runs", headers=headers)
    assert response.status_code == 200
    return response.json()


def play(client, headers, path: str, story_id: str = STORY.id) -> dict:
    """The last answer of a new run with these choices."""
    response = client.post("/api/runs", json={"story_id": story_id}, headers=headers)
    assert response.status_code == 201
    run_id = response.json()["id"]
    for turn, option in enumerate(path, start=1):
        response = choose(client, headers, run_id, turn, option)
        assert response.status_code == 200
    return response.json()


def records(database) -> list[Run]:
    with Session(database) as session:
        return list(session.scalars(select(Run)))


def lessons(run: dict) -> list[str]:
    return [lesson["lesson"] for lesson in run["result"]["debrief"]["lessons"]]


# Saving


def test_check_5_one_complete_record(client, dana, database):
    before = datetime.now(UTC)
    run = play(client, dana, "AAC")
    after = datetime.now(UTC)

    [record] = records(database)
    with Session(database) as session:
        assert session.get(User, record.user_id).username == "Dana"
    assert record.id == UUID(run["id"])
    assert record.path == "AAC"
    assert (record.uptime, record.exposure) == (95, 0)
    assert (record.evidence, record.speed) == (95, 70)
    assert (record.score, record.rank) == (90, "S")
    assert (record.mode, record.story_id) == ("offline", "cicd-token-leak")
    assert before <= record.finished_at <= after
    assert my_runs(client, dana)[0]["finished_at"].endswith("Z")


@pytest.mark.parametrize("option", ["C", "B"])
def test_check_5_last_choice_sent_twice(client, dana, database, option):
    run = play(client, dana, "AAC")
    [first] = records(database)
    assert answer(choose(client, dana, run["id"], 3, option)) == FINISHED
    [record] = records(database)
    assert (record.path, record.score, record.finished_at) == (
        "AAC",
        90,
        first.finished_at,
    )
    assert read(client, dana, run["id"]).json() == read_later(run)


def test_check_5_last_choice_twice_at_the_same_moment(client, dana, database):
    run = play(client, dana, "AA")
    responses = at_the_same_moment(lambda: choose(client, dana, run["id"], 3, "C"))
    assert sorted(response.status_code for response in responses) == [200, 409]
    assert [record.path for record in records(database)] == ["AAC"]


def test_two_saves_at_the_same_moment(client, dana, database):
    """Two sessions, because the lock of a run in memory lets only one save through."""
    run = play(client, dana, "AA")
    with Session(database) as session:
        user_id = session.scalars(select(User.id)).one()

    def save(path: str) -> str:
        values = {"uptime": 95, "exposure": 0, "evidence": 95, "speed": 70}
        record = Run(
            id=UUID(run["id"]),
            user_id=user_id,
            path=path,
            score=90,
            rank="S",
            mode="offline",
            story_id=STORY.id,
            finished_at=datetime.now(UTC),
            **values,
        )
        with Session(database) as session:
            return save_run(session, record)

    def wait_after_insert(_conn, _cursor, statement, *_) -> None:
        if statement.startswith("INSERT INTO runs"):
            time.sleep(0.2)  # so the second insert meets the first, not committed

    event.listen(database, "after_cursor_execute", wait_after_insert)
    paths = at_the_same_moment(lambda: save("AAC"), lambda: save("AAB"))
    event.remove(database, "after_cursor_execute", wait_after_insert)

    [record] = records(database)
    assert record.path in {"AAC", "AAB"}
    assert paths == [record.path, record.path]


def test_check_10_offline_run_is_saved_without_a_key(
    client, dana, database, monkeypatch
):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    run = play(client, dana, "AAC")
    assert (run["result"]["score"], run["result"]["rank"]) == (90, "S")
    assert len(lessons(run)) == 3
    [record] = records(database)
    assert (record.mode, record.story_id) == ("offline", STORY.id)


def test_offline_by_choice_with_a_key(client, dana, database, monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "not-a-real-key")
    play(client, dana, "AAC")
    assert [record.mode for record in records(database)] == ["offline"]


# My runs


def test_order_and_content_of_my_runs(client, dana):
    older, newer = play(client, dana, "ABB"), play(client, dana, "AAC")
    play(client, dana, "A")  # in progress, so not in the list

    listed = my_runs(client, dana)
    times = [entry.pop("finished_at") for entry in listed]
    assert times == sorted(times, reverse=True)
    same = {"story": {"id": STORY.id, "title": "CI/CD token leak"}, "mode": "offline"}
    assert listed == [
        {"id": newer["id"], "score": 90, "rank": "S", "path": "AAC"} | same,
        {"id": older["id"], "score": 58, "rank": "C", "path": "ABB"} | same,
    ]


def test_check_6_my_runs_shows_only_my_own(client, dana, omer):
    danas = {play(client, dana, path)["id"] for path in ("AAC", "ABB")}
    assert my_runs(client, omer) == []
    omers = {play(client, omer, "CCC")["id"]}
    assert {run["id"] for run in my_runs(client, dana)} == danas
    assert {run["id"] for run in my_runs(client, omer)} == omers


def test_check_6_another_users_saved_run_looks_unknown(client, dana, omer, database):
    run = play(client, dana, "AAC")

    def try_as_omer(client: TestClient) -> None:
        for run_id in (run["id"], uuid4()):
            assert answer(read(client, omer, run_id)) == NOT_FOUND
            assert answer(choose(client, omer, run_id, 3, "B")) == NOT_FOUND

    try_as_omer(client)
    with restarted() as new_client:
        try_as_omer(new_client)
        assert read(new_client, dana, run["id"]).json() == read_later(run)
    assert [record.path for record in records(database)] == ["AAC"]


def test_check_6_my_runs_without_login(client):
    assert answer(client.get("/api/runs")) == (401, {"detail": "not logged in"})


# A save that fails


def test_failed_save_leaves_the_run_at_turn_3(client, dana, database):
    before = play(client, dana, "AA")

    def refuse(_conn, _cursor, statement, *_):
        if statement.startswith("INSERT INTO runs"):
            raise OperationalError(statement, None, Exception("database is locked"))

    event.listen(database, "before_cursor_execute", refuse)
    failed = choose(client, dana, before["id"], 3, "C")
    event.remove(database, "before_cursor_execute", refuse)

    assert answer(failed) == (503, {"detail": "could not save the run"})
    assert records(database) == []
    assert read(client, dana, before["id"]).json() == before

    again = choose(client, dana, before["id"], 3, "C")
    assert again.status_code == 200
    assert (again.json()["path"], again.json()["result"]["score"]) == ("AAC", 90)
    assert [run["id"] for run in my_runs(client, dana)] == [before["id"]]


@pytest.fixture
def unnoticed(client, dana, monkeypatch) -> str:
    """The ID of a run with a record AAC, while the server still has it at Turn 3."""
    run_id = play(client, dana, "AA")["id"]
    real_save = saved.save_run

    def save_but_look_failed(session, record):
        real_save(session, record)
        raise SaveFailed

    with monkeypatch.context() as patch:
        patch.setattr(saved, "save_run", save_but_look_failed)
        assert choose(client, dana, run_id, 3, "C").status_code == 503
    return run_id


def test_reading_after_an_unnoticed_save(client, dana, database, unnoticed):
    run = read(client, dana, unnoticed).json()
    assert (run["status"], run["path"], run["turn"]) == ("finished", "AAC", None)
    assert (run["result"]["score"], len(lessons(run))) == (90, 3)
    assert len(records(database)) == 1


def test_same_option_after_an_unnoticed_save(client, dana, database, unnoticed):
    [first] = records(database)
    response = choose(client, dana, unnoticed, 3, "C")
    assert response.status_code == 200
    assert (response.json()["path"], response.json()["result"]["score"]) == ("AAC", 90)
    [record] = records(database)
    assert record.finished_at == first.finished_at


def test_other_option_after_an_unnoticed_save(client, dana, database, unnoticed):
    [first] = records(database)
    assert answer(choose(client, dana, unnoticed, 3, "B")) == FINISHED
    [record] = records(database)
    assert (record.path, record.finished_at) == ("AAC", first.finished_at)
    assert read(client, dana, unnoticed).json()["path"] == "AAC"


# A slow save


@pytest.fixture
def slow_save(monkeypatch) -> Iterator[tuple[Event, Event]]:
    """Every save sets the first event, and then waits for the second one."""
    saving, go_on = Event(), Event()
    real_save = saved.save_run

    def save(session, record):
        saving.set()
        assert go_on.wait(timeout=5)
        return real_save(session, record)

    monkeypatch.setattr(saved, "save_run", save)
    yield saving, go_on
    go_on.set()


def test_slow_save_does_not_hold_up_other_runs(client, dana, omer, slow_save):
    saving, go_on = slow_save
    danas, omers = play(client, dana, "AA"), play(client, omer, "A")
    with ThreadPoolExecutor() as pool:
        try:
            last = pool.submit(choose, client, dana, danas["id"], 3, "C")
            assert saving.wait(timeout=5)
            # Choosing, reading and starting: none of them waits for the save.
            omers_choice = pool.submit(choose, client, omer, omers["id"], 2, "A")
            assert omers_choice.result(timeout=1).json()["turn"]["number"] == 3
            reading = pool.submit(read, client, dana, danas["id"])
            assert reading.result(timeout=1).json() == danas  # still Turn 3
            starting = pool.submit(play, client, omer, "A")
            assert starting.result(timeout=1)["path"] == "A"
            assert not last.done()
        finally:
            go_on.set()
        assert last.result(timeout=5).status_code == 200


def test_second_choice_waits_for_the_save(client, dana, database, slow_save):
    saving, go_on = slow_save
    run = play(client, dana, "AA")
    with ThreadPoolExecutor() as pool:
        try:
            first = pool.submit(choose, client, dana, run["id"], 3, "C")
            assert saving.wait(timeout=5)
            second = pool.submit(choose, client, dana, run["id"], 3, "B")
            with pytest.raises(TimeoutError):
                second.result(timeout=0.1)
        finally:
            go_on.set()
        assert first.result(timeout=5).status_code == 200
        assert answer(second.result(timeout=5)) == FINISHED
    assert [record.path for record in records(database)] == ["AAC"]


# After a restart


def test_finished_run_after_a_restart(client, dana, database):
    run = play(client, dana, "AAC")
    with restarted() as new_client:
        assert read(new_client, dana, run["id"]).json() == read_later(run)
        assert answer(choose(new_client, dana, run["id"], 3, "B")) == FINISHED
        assert answer(choose(new_client, dana, run["id"], 1, "A")) == FINISHED
        assert [entry["id"] for entry in my_runs(new_client, dana)] == [run["id"]]
    assert [record.path for record in records(database)] == ["AAC"]


def test_a_run_of_the_mailbox_story(client, dana):
    run = play(client, dana, "BAB", MAILBOX.id)
    assert run["story"] == {"id": "mailbox-takeover", "title": "Mailbox takeover"}
    assert (run["result"]["score"], run["result"]["rank"]) == (90, "S")
    assert lessons(run) == [
        MAILBOX.turns[""].options[1].lesson,
        MAILBOX.turns["B"].options[0].lesson,
        MAILBOX.turns["BA"].options[1].lesson,
    ]
    [entry] = my_runs(client, dana)
    assert (entry["story"], entry["path"]) == (run["story"], "BAB")


def test_a_run_of_the_ransomware_story(client, dana):
    run = play(client, dana, "CAB", CLINIC.id)
    title = "Ransomware at the clinic"
    assert run["story"] == {"id": "ransomware-clinic", "title": title}
    assert (run["result"]["score"], run["result"]["rank"]) == (90, "S")
    assert run["result"]["rank_note"] is None
    assert lessons(run) == [
        CLINIC.turns[""].options[2].lesson,
        CLINIC.turns["C"].options[0].lesson,
        CLINIC.turns["CA"].options[1].lesson,
    ]
    [entry] = my_runs(client, dana)
    assert (entry["story"], entry["path"]) == (run["story"], "CAB")
    assert (entry["score"], entry["rank"]) == (90, "S")


# The rank cap for lost money

TO_C = "Rank lowered from B to C because the money was lost."
TO_B = "Rank lowered from A to B because the money may be lost."
CAPPED = {
    "AAA": (59, "C", None),
    "ABB": (53, "C", None),
    "ACA": (69, "C", TO_C),
    "BAA": (74, "C", TO_C),
    "BBC": (59, "C", None),
    "BCA": (68, "C", TO_C),
    "BCB": (69, "C", TO_C),
    "CCA": (58, "C", None),
    "AAC": (66, "B", None),
    "CCB": (75, "B", TO_B),
    "CCC": (64, "B", None),
}


def test_exactly_these_paths_have_a_cap():
    lost = dict.fromkeys(list(CAPPED)[:8], "lost")
    assert MAILBOX.money == lost | dict.fromkeys(["AAC", "CCB", "CCC"], "at_risk")


@pytest.mark.parametrize("path", CAPPED)
def test_rank_cap_in_the_result_and_in_the_record(client, dana, path):
    points, letter, _ = CAPPED[path]
    run = play(client, dana, path, MAILBOX.id)
    result = run["result"]
    assert (result["score"], result["rank"], result["rank_note"]) == CAPPED[path]
    assert result["points"] == points
    with restarted() as new_client:
        assert read(new_client, dana, run["id"]).json() == read_later(run)
        [entry] = my_runs(new_client, dana)
        [row] = new_client.get("/api/leaderboard", headers=dana).json()
    for saved_run in (entry, row):
        assert (saved_run["score"], saved_run["rank"]) == (points, letter)


def test_exactly_the_paid_paths_of_the_ransomware_story_are_lost():
    paid = ["AAA", "ACC", "BBA", "BBB", "BBC", "CAA", "CBA"]
    assert CLINIC.money == dict.fromkeys(paid, "lost")


def test_a_paid_ransom_lowers_the_rank_from_a_to_c(client, dana):
    run = play(client, dana, "BBA", CLINIC.id)
    result = run["result"]
    note = "Rank lowered from A to C because the money was lost."
    assert (result["score"], result["rank"], result["rank_note"]) == (79, "C", note)
    with restarted() as new_client:
        assert read(new_client, dana, run["id"]).json() == read_later(run)
        [entry] = my_runs(new_client, dana)
        [row] = new_client.get("/api/leaderboard", headers=dana).json()
    for saved_run in (entry, row):
        assert (saved_run["score"], saved_run["rank"]) == (79, "C")


def test_no_other_path_has_a_lowered_rank(client, dana):
    paths = {"".join(path) for path in product("ABC", repeat=3)} - set(CAPPED)
    notes = {
        path: play(client, dana, path, MAILBOX.id)["result"]["rank_note"]
        for path in paths
    }
    assert notes == dict.fromkeys(paths)


def test_the_reason_stays_if_the_story_is_removed(client, dana):
    run = play(client, dana, "BAA", MAILBOX.id)
    with restarted() as new_client:
        app.state.stories = {}
        result = read(new_client, dana, run["id"]).json()["result"]
    assert (result["rank"], result["rank_note"]) == ("C", TO_C)


def changed_story(**changes) -> Story:
    """The story with other values in option C of the last turn of path A, A, C."""
    turn = STORY.turns["AA"]
    option = turn.options[2].model_copy(update=changes)
    turn = turn.model_copy(update={"options": (*turn.options[:2], option)})
    return replace(STORY, turns={**STORY.turns, "AA": turn})


def test_story_with_other_effects(client, dana):
    run = play(client, dana, "AAC")
    effects = STORY.turns["AA"].options[2].effects
    other = changed_story(effects=effects.model_copy(update={"speed": -20}))
    with restarted() as new_client:
        app.state.stories = {STORY.id: other}
        opened = read(new_client, dana, run["id"]).json()
    result = read_later(run)["result"]
    assert opened == run | {"result": result | {"debrief": None}}


def test_removed_story(client, dana):
    run = play(client, dana, "AAC")
    with restarted() as new_client:
        app.state.stories = {}
        opened = read(new_client, dana, run["id"]).json()
        [entry] = my_runs(new_client, dana)
    no_title = {"id": STORY.id, "title": None}
    assert opened == run | {
        "story": no_title,
        "result": read_later(run)["result"] | {"debrief": None},
    }
    assert (entry["story"], entry["score"]) == (no_title, 90)


def test_story_with_only_new_words(client, dana):
    run = play(client, dana, "AAC")
    with restarted() as new_client:
        app.state.stories = {STORY.id: changed_story(lesson="New words.")}
        opened = read(new_client, dana, run["id"]).json()
    assert lessons(opened) == [*lessons(run)[:2], "New words."]
    assert opened["meters"] == run["meters"]


def test_saved_live_run(client, dana, database):
    with Session(database) as session:
        user_id = session.scalars(select(User.id)).one()
        live = Run(
            id=uuid4(),
            user_id=user_id,
            path="CBA",
            uptime=80,
            exposure=20,
            evidence=70,
            speed=70,
            score=75,
            rank="A",
            mode="live",
            story_id=None,
            finished_at=datetime(2026, 1, 2, 3, 4, tzinfo=UTC),
        )
        session.add(live)
        session.commit()
        run_id = str(live.id)

    nothing = {"id": None, "title": None}
    opened = read(client, dana, run_id).json()
    assert opened == {
        "id": run_id,
        "mode": "live",
        "status": "finished",
        "story": nothing,
        "path": "CBA",
        "meters": {"uptime": 80, "exposure": 20, "evidence": 70, "speed": 70},
        "turn": None,
        "result": {
            "score": 75,
            "rank": "A",
            "rank_note": None,
            "points": 75,
            "secrets": [],
            "medals": [
                {
                    "id": "first",
                    "name": "First response",
                    "url": "/static/medals/first.svg",
                },
                {"id": "good", "name": "Good call", "url": "/static/medals/good.svg"},
            ],
            "unlocks": [],
            "debrief": None,
        },
        "failure": None,
    }
    [entry] = my_runs(client, dana)
    assert (entry["mode"], entry["story"]) == ("live", nothing)
    assert entry["finished_at"] == "2026-01-02T03:04:00Z"


def test_every_story_id_fits_the_database():
    """SQLite does not check the length, but Postgres would refuse the last choice."""
    limit = Run.__table__.c.story_id.type.length
    assert limit == 64
    assert all(len(story_id) <= limit for story_id in load_stories())
