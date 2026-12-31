"""The rare unlocks in the answer to the last choice (game, profile and store specs)."""

import json
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from helpers import at_the_same_moment, finished, new_login, play

from app.api import saved
from app.api.rare import MEDAL_EFFECTS, SECRET_EFFECTS
from app.db import SaveFailed
from app.game import MEDALS, SECRETS
from app.main import app

PERFECT = {
    "effect": "burst",
    "kind": "medal",
    "name": "Perfect command",
    "rule": "Finish with rank S",
    "url": "/static/medals/perfect.svg",
}
CASEBOOK = {
    "effect": "stack",
    "kind": "medal",
    "name": "Casebook",
    "rule": "Finish all three offline stories",
    "url": "/static/medals/stories.svg",
}
FIRED = {
    "effect": "impact",
    "kind": "medal",
    "name": "You're fired",
    "rule": "Finish with rank C",
    "url": "/static/medals/secret.svg",
}
BOSS = {
    "effect": "flicker",
    "kind": "picture",
    "name": "The boss",
    "rule": "Get fired in 3 different ways",
    "url": "/static/pictures/secret-picture.svg",
}
LEGEND = {
    "effect": "ring",
    "kind": "frame",
    "name": "Legend frame",
    "rule": "Earn the nine original medals",
    "url": None,
}
SECRET_WORDS = ["fired", "boss", "legend", "finish with rank c", "original medals"]
SECRET_WORDS += ["different ways", "secret.svg", "secret-picture", "secret-frame"]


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


def choose(client, headers, run: dict, option: str):
    body = {"turn": 3, "option": option}
    return client.post(f"/api/runs/{run['id']}/choices", json=body, headers=headers)


def read(client, headers, run: dict) -> dict:
    return client.get(f"/api/runs/{run['id']}", headers=headers).json()


def unlocks(run: dict) -> list[dict]:
    return run["result"]["unlocks"]


def gives_away_a_secret(value: object) -> bool:
    text = json.dumps(value).lower()
    return any(word in text for word in SECRET_WORDS)


def almost_legend(database) -> None:
    """All of the nine medals but Rapid response."""
    paths = ["AAA", "AAB", "ABA", "ABB", "ABC", "ACA", "ACB", "ACC", "BAA", "BAB"]
    for minute, path in enumerate(paths):
        score = 50 if minute == 0 else 90
        finished(database, "Dana", score, minute, path=path)


def test_first_rank_s(client, dana):
    run = play(client, dana, "AAC")
    assert unlocks(run) == [PERFECT]
    assert len(run["result"]["medals"]) == 6


def test_first_rank_c(client, dana, omer):
    assert unlocks(play(client, dana, "ABB")) == [FIRED]
    omers = play(client, omer, "BAA")
    assert (omers["result"]["rank"], unlocks(omers)) == ("B", [])
    assert not gives_away_a_secret(omers)


def test_two_unlocks_in_one_run_in_the_order_of_the_list(client, dana):
    play(client, dana, "BAA")
    play(client, dana, "BAC", "mailbox-takeover")
    run = play(client, dana, "BBA", "ransomware-clinic")
    assert run["result"]["rank"] == "C"
    assert unlocks(run) == [CASEBOOK, FIRED]


def test_the_third_way_to_rank_c(client, dana):
    runs = [play(client, dana, path) for path in ("ABB", "BAB", "CCC", "BBA")]
    assert [unlocks(run) for run in runs] == [[FIRED], [], [BOSS], []]
    for run in runs[:2]:
        assert "boss" not in json.dumps(run).lower()


def test_the_last_of_the_nine_medals(client, dana, database):
    almost_legend(database)
    # A run of the real story that ends with speed 90 or more.
    results = [
        play(client, dana, f"{a}{b}{c}") for a in "ABC" for b in "ABC" for c in "ABC"
    ]
    fast = [run for run in results if run["meters"]["speed"] >= 90]
    assert [run["id"] for run in results if LEGEND in unlocks(run)] == [fast[0]["id"]]


def test_common_medals_only(client, dana):
    run = play(client, dana, "ACB")
    assert run["result"]["rank"] == "A"
    assert {"first", "good"} <= {medal["id"] for medal in run["result"]["medals"]}
    assert unlocks(run) == []


def test_earned_before(client, dana, database):
    finished(database, "Dana", 90)
    assert unlocks(play(client, dana, "AAC")) == []
    assert unlocks(play(client, dana, "CBA")) == []


def test_every_later_answer_is_empty(client, dana):
    run = play(client, dana, "AAC")
    with TestClient(app) as restarted:
        for again in (read(client, dana, run), read(restarted, dana, run)):
            assert unlocks(again) == []
            assert again["result"] == run["result"] | {"unlocks": []}
            assert "perfect" in [medal["id"] for medal in again["result"]["medals"]]


def test_the_last_choice_twice(client, dana):
    run = play(client, dana, "AA")
    replies = at_the_same_moment(lambda: choose(client, dana, run, "C"))
    assert sorted(reply.status_code for reply in replies) == [200, 409]
    [counted] = [reply.json() for reply in replies if reply.status_code == 200]
    assert unlocks(counted) == [PERFECT]
    late = choose(client, dana, run, "C")
    assert (late.status_code, late.json()) == (409, {"detail": "the run is finished"})


@pytest.mark.parametrize("was_saved", [False, True])
def test_a_failed_save_that_is_repeated(client, dana, monkeypatch, was_saved):
    run = play(client, dana, "AA")
    real_save = saved.save_run

    def fail(session, record):
        if was_saved:
            real_save(session, record)
        raise SaveFailed

    with monkeypatch.context() as patch:
        patch.setattr(saved, "save_run", fail)
        failed = choose(client, dana, run, "C")
    assert (failed.status_code, failed.json()) == (
        503,
        {"detail": "could not save the run"},
    )
    assert unlocks(choose(client, dana, run, "C").json()) == [PERFECT]
    assert unlocks(read(client, dana, run)) == []


def test_no_answer_gives_away_a_secret(client, omer):
    run = play(client, omer, "AAC")
    pages = ["story-map", "runs", "leaderboard", "stories", f"runs/{run['id']}"]
    answers = [client.get(f"/api/{page}", headers=omer).json() for page in pages]
    for value in [run, *answers, client.get("/openapi.json").json()]:
        assert not gives_away_a_secret(value)
    assert gives_away_a_secret(play(client, omer, "ABB"))  # the check can fail


def test_effect_names_say_nothing():
    effects = {**MEDAL_EFFECTS, **SECRET_EFFECTS}
    assert set(MEDAL_EFFECTS) <= {medal.id for medal in MEDALS}
    assert set(SECRET_EFFECTS) == {secret.id for secret in SECRETS}
    assert {medal.id for medal in MEDALS if medal.secret} <= set(MEDAL_EFFECTS)
    assert len(set(effects.values())) == 5
    hidden = [medal for medal in MEDALS if medal.secret] + list(SECRETS)
    words = " ".join(
        f"{thing.id} {thing.name} {thing.rule}" for thing in hidden
    ).lower()
    for effect in effects.values():
        assert effect not in words
