"""The profile routes, uploads, and medals in results and on the leaderboard
(profile and runs specs). The rules of the medals are in test_medals.py.

These tests use a migrated SQLite file and real tokens.
"""

import asyncio
import json
from collections.abc import Iterator
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from helpers import (
    STORY_ID,
    at_the_same_moment,
    finished,
    login,
    new_login,
    play,
)
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session

from app.api.pictures import UPLOAD_MAX, upload_body
from app.db import Upload
from app.main import app

PNG = b"\x89PNG\r\n\x1a\n" + b"png"
JPEG = b"\xff\xd8\xff" + b"jpeg"
WEBP = b"RIFF\x01\x02\x03\x04WEBP" + b"webp"

ORDER = [
    "First response",
    "Good call",
    "Perfect command",
    "Always online",
    "Evidence keeper",
    "Locked down",
    "Rapid response",
    "Explorer",
    "Casebook",
]
NOT_LOGGED_IN = (401, {"detail": "not logged in"})
NOT_EARNED = (409, {"detail": "you have not earned this medal"})
NO_CHOICE = (409, {"detail": "you cannot choose this picture"})
TOO_LARGE = (413, {"detail": "the picture is larger than 300 KB"})
WRONG_TYPE = (415, {"detail": "the picture must be PNG, JPEG or WebP"})
NOT_FOUND = (404, {"detail": "picture not found"})

FIRST = {"id": "first", "name": "First response", "url": "/static/medals/first.svg"}
GOOD = {"id": "good", "name": "Good call", "url": "/static/medals/good.svg"}
ONLINE = {"id": "uptime", "name": "Always online", "url": "/static/medals/uptime.svg"}
FIRED = {"id": "secret", "name": "You're fired", "url": "/static/medals/secret.svg"}
CASEBOOK = {"id": "stories", "name": "Casebook", "url": "/static/medals/stories.svg"}
HIDDEN = {"id": "hidden", "name": "???", "url": "/static/medals/hidden.svg"}
ROBOT = {"id": "robot", "name": "Robot", "url": "/static/pictures/robot.svg"}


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


def answer(response) -> tuple[int, object]:
    return response.status_code, response.json()


def profile(client, headers) -> dict:
    response = client.get("/api/profile", headers=headers)
    assert response.status_code == 200
    return response.json()


def choose_medal(client, headers, medal):
    return client.put("/api/profile/medal", json={"medal": medal}, headers=headers)


def choose_picture(client, headers, picture):
    body = {"picture": picture}
    return client.put("/api/profile/picture", json=body, headers=headers)


def upload(client, headers, data: bytes, claimed: str = "image/png"):
    headers = {**(headers or {}), "Content-Type": claimed}
    return client.put("/api/profile/upload", content=data, headers=headers)


def remove_upload(client, headers):
    return client.delete("/api/profile/upload", headers=headers)


def leaderboard(client, headers) -> list[dict]:
    return client.get("/api/leaderboard", headers=headers).json()


def earned(view: dict) -> list[str]:
    return [medal["name"] for medal in view["medals"] if medal["earned"]]


def stored(database) -> list[bytes]:
    with Session(database) as session:
        return list(session.scalars(select(Upload.data)))


def secret_is_kept(answer: object) -> bool:
    text = json.dumps(answer)
    words = ["fired", "Finish with rank C", '"secret"', "secret.svg"]
    return not any(word in text for word in words)


# The profile


def test_new_user(client, dana):
    view = profile(client, dana)
    medals = view.pop("medals")
    assert view == {
        "username": "Dana",
        "runs": 0,
        "best_score": None,
        "medal": None,
        "picture": None,
        "frame": None,
        "pictures": view["pictures"],
    }
    assert [medal["name"] for medal in medals] == [*ORDER, "???"]
    assert not any(medal["earned"] for medal in medals)
    assert [picture["name"] for picture in view["pictures"]] == [
        "Intruder",
        "Commander",
        "Analyst",
        "Forensics",
        "On call",
        "Red team",
        "Blue team",
        "Robot",
    ]
    assert view["pictures"][-1] == ROBOT


def test_dana_after_one_run(client, dana):
    play(client, dana, "AAC")
    view = profile(client, dana)
    assert (view["runs"], view["best_score"]) == (1, 90)
    assert earned(view) == ORDER[:6]
    assert view["medals"][0] == {
        **FIRST,
        "rule": "Finish your first run",
        "earned": True,
        "progress": None,
    }
    speed, explorer, casebook, secret = view["medals"][6:]
    assert (speed["name"], speed["progress"]) == ("Rapid response", None)
    assert explorer["rule"] == "Finish 10 different paths"
    assert explorer["progress"] == {"done": 1, "goal": 10}
    assert casebook["rule"] == "Finish all three offline stories"
    assert casebook["progress"] == {"done": 1, "goal": 3}
    assert secret == {
        **HIDDEN,
        "rule": "A secret. Find it yourself.",
        "earned": False,
        "progress": None,
    }
    assert secret_is_kept(view)


def test_secret_medal_after_rank_c(client, dana):
    play(client, dana, "ABB")
    view = profile(client, dana)
    assert view["medals"][-1] == {
        **FIRED,
        "rule": "Finish with rank C",
        "earned": True,
        "progress": None,
    }


def test_best_score_of_zero_and_the_highest_of_several(client, dana, database):
    finished(database, "Dana", 0)
    assert profile(client, dana)["best_score"] == 0
    finished(database, "Dana", 75)
    finished(database, "Dana", 60)
    view = profile(client, dana)
    assert (view["runs"], view["best_score"]) == (3, 75)


def test_explorer_with_nine_and_ten_paths_from_before_the_medals(
    client, dana, database
):
    paths = ["AAA", "AAB", "AAC", "ABA", "ABB", "ABC", "ACA", "ACB", "ACC"]
    for path in paths:
        finished(database, "Dana", 60, path=path)
    explorer = profile(client, dana)["medals"][7]
    assert explorer["progress"] == {"done": 9, "goal": 10}
    assert not explorer["earned"]
    finished(database, "Dana", 60, path="BAA", story_id="removed-story")
    explorer = profile(client, dana)["medals"][7]
    assert (explorer["earned"], explorer["progress"]) == (True, None)


def test_casebook_place_and_progress(client, dana, database):
    finished(database, "Dana", 60, 1)
    finished(database, "Dana", 60, 2, path="ABB")  # the same story again
    finished(database, "Dana", 60, 3, story_id="mailbox-takeover")
    finished(database, "Dana", 60, 4, story_id=None, mode="live")
    medals = profile(client, dana)["medals"]
    assert len(medals) == 10
    assert [medal["name"] for medal in medals[7:]] == ["Explorer", "Casebook", "???"]
    assert not medals[8]["earned"]
    assert medals[8]["progress"] == {"done": 2, "goal": 3}


def test_casebook_is_earned_by_the_third_story_after_old_runs(client, dana, database):
    finished(database, "Dana", 60)
    finished(database, "Dana", 60, 1, story_id="mailbox-takeover")
    run = play(client, dana, "BBA", "ransomware-clinic")
    assert run["result"]["rank"] == "C"
    assert CASEBOOK in run["result"]["medals"]
    assert profile(client, dana)["medals"][8] == {
        **CASEBOOK,
        "rule": "Finish all three offline stories",
        "earned": True,
        "progress": None,
    }
    # Only that run earned it.
    again = play(client, dana, "CAB", "ransomware-clinic")
    assert CASEBOOK not in again["result"]["medals"]


def test_a_run_in_progress_and_another_users_runs_earn_nothing(client, dana, omer):
    play(client, omer, "AA")
    play(client, dana, "AAC")
    assert earned(profile(client, omer)) == []


# The displayed medal


def test_medal_is_displayed_changed_and_cleared(client, dana):
    play(client, dana, "AAC")
    assert choose_medal(client, dana, "first").json()["medal"] == FIRST
    changed = choose_medal(client, dana, "good")
    assert answer(changed) == (200, profile(client, dana))
    assert changed.json()["medal"] == GOOD
    assert choose_medal(client, dana, None).json()["medal"] is None
    assert profile(client, dana)["medal"] is None


def test_medal_that_is_not_earned(client, dana, omer):
    play(client, dana, "AAC")
    choose_medal(client, dana, "good")
    assert answer(choose_medal(client, dana, "speed")) == NOT_EARNED
    assert profile(client, dana)["medal"] == GOOD
    assert answer(choose_medal(client, omer, "good")) == NOT_EARNED
    assert profile(client, omer)["medal"] is None


def test_guessing_the_secret_medal(client, omer):
    for medal in ("secret", "hidden", "no-such-medal", ""):
        assert answer(choose_medal(client, omer, medal)) == NOT_EARNED


# Choosing a picture


def test_picture_is_chosen_kept_after_a_new_login_and_cleared(client, dana):
    chosen = choose_picture(client, dana, "robot")
    assert answer(chosen) == (200, profile(client, dana))
    assert chosen.json()["picture"] == ROBOT
    client.post("/api/logout", headers=dana)
    assert login(client).json()["picture"] == ROBOT

    dana = {"Authorization": f"Bearer {login(client).json()['token']}"}
    assert choose_picture(client, dana, None).json()["picture"] is None
    assert login(client).json()["picture"] is None


@pytest.mark.parametrize("picture", ["no-such-picture", "upload", ""])
def test_picture_that_cannot_be_chosen(client, dana, omer, picture):
    upload(client, omer, PNG)  # another user's upload changes nothing
    choose_picture(client, dana, "robot")
    assert answer(choose_picture(client, dana, picture)) == NO_CHOICE
    assert profile(client, dana)["picture"] == ROBOT


@pytest.mark.parametrize("field", ["medal", "picture"])
def test_bodies_that_break_the_rules(client, dana, field):
    url = f"/api/profile/{field}"
    for body in ({}, {field: 1}, {field: None, "user_id": 1}, {"other": None}):
        assert client.put(url, json=body, headers=dana).status_code == 422


# Uploads


@pytest.mark.parametrize(
    ("data", "type"), [(PNG, "image/png"), (JPEG, "image/jpeg"), (WEBP, "image/webp")]
)
def test_upload_is_used_and_served(client, dana, data, type):
    response = upload(client, dana, data, claimed="image/jpeg")
    assert answer(response) == (200, profile(client, dana))
    picture = response.json()["picture"]
    assert (picture["id"], picture["name"]) == ("upload", "Uploaded picture")
    assert response.json()["pictures"][-1] == picture
    assert len(picture["url"].removeprefix("/api/pictures/")) == 22
    assert login(client).json()["picture"] == picture

    served = client.get(picture["url"])  # no login
    assert (served.status_code, served.content) == (200, data)
    assert served.headers["content-type"] == type
    assert served.headers["x-content-type-options"] == "nosniff"
    assert served.headers["cache-control"] == "private, no-store"


def test_upload_size_border(client, dana):
    assert UPLOAD_MAX == 307_200
    largest = JPEG.ljust(307_200, b"\0")
    assert answer(upload(client, dana, largest + b"\0")) == TOO_LARGE
    assert profile(client, dana)["picture"] is None
    response = upload(client, dana, largest)
    assert response.status_code == 200
    assert client.get(response.json()["picture"]["url"]).content == largest


def test_a_large_body_is_not_read_to_its_end():
    chunk, sent = b"x" * 100_000, []

    class Body:
        async def stream(self):
            for _ in range(1000):
                sent.append(chunk)
                yield chunk

    assert asyncio.run(upload_body(Body())) is None
    assert len(sent) == 4


@pytest.mark.parametrize(
    "data",
    [
        b"",
        b"GIF89a",
        b"<svg xmlns='http://www.w3.org/2000/svg'/>",
        b"<!DOCTYPE html><script>alert(1)</script>",
        PNG[:7],
        b"RIFF\x01\x02\x03\x04WAVE",
        b" " + PNG,
    ],
)
def test_other_files_are_rejected_and_change_nothing(client, dana, database, data):
    before = upload(client, dana, WEBP).json()
    assert answer(upload(client, dana, data, claimed="image/png")) == WRONG_TYPE
    assert profile(client, dana) == before
    assert stored(database) == [WEBP]


def test_second_upload_replaces_the_first(client, dana, database):
    first = upload(client, dana, PNG).json()["picture"]["url"]
    second = upload(client, dana, JPEG).json()["picture"]["url"]
    assert first != second
    assert stored(database) == [JPEG]
    assert client.get(second).content == JPEG
    assert answer(client.get(first)) == NOT_FOUND


def test_two_uploads_at_the_same_moment(client, dana, database):
    responses = at_the_same_moment(lambda: upload(client, dana, PNG))
    assert [response.status_code for response in responses] == [200, 200]
    assert stored(database) == [PNG]
    assert client.get(profile(client, dana)["picture"]["url"]).content == PNG


def test_other_choice_keeps_the_upload(client, dana):
    uploaded = upload(client, dana, PNG).json()["picture"]
    view = choose_picture(client, dana, "robot").json()
    assert (view["picture"], view["pictures"][-1]) == (ROBOT, uploaded)
    assert choose_picture(client, dana, "upload").json()["picture"] == uploaded


@pytest.mark.parametrize(("used", "left"), [("upload", None), ("robot", ROBOT)])
def test_removing_the_upload(client, dana, database, used, left):
    url = upload(client, dana, PNG).json()["picture"]["url"]
    choose_picture(client, dana, used)
    for _ in range(2):  # the second time there is nothing to remove
        response = remove_upload(client, dana)
        assert answer(response) == (200, profile(client, dana))
        assert response.json()["picture"] == left
        assert len(response.json()["pictures"]) == 8
    assert stored(database) == []
    assert answer(client.get(url)) == NOT_FOUND


@pytest.mark.parametrize("key", ["A" * 22, "x", "%00"])
def test_unknown_address(client, key):
    assert answer(client.get(f"/api/pictures/{key}")) == NOT_FOUND


def test_upload_after_a_restart(client, dana):
    before = upload(client, dana, PNG).json()
    with TestClient(app) as new_client:
        assert profile(new_client, dana) == before
        assert new_client.get(before["picture"]["url"]).content == PNG


# Own profile only


def test_every_route_needs_a_login(client, database):
    responses = [
        client.get("/api/profile"),
        choose_medal(client, None, "first"),
        choose_medal(client, None, None),
        choose_picture(client, None, "robot"),
        upload(client, None, PNG),
        upload(client, None, b"text"),
        upload(client, None, b"x" * 400_000),  # 401 comes before 413
        remove_upload(client, None),
    ]
    for response in responses:
        assert answer(response) == NOT_LOGGED_IN
    assert stored(database) == []


def test_danas_changes_do_not_reach_omer(client, dana, omer):
    for headers in (omer, dana):
        play(client, headers, "AAC")
    choose_medal(client, omer, "first")
    upload(client, omer, WEBP)
    before = profile(client, omer)

    choose_medal(client, dana, "good")
    choose_picture(client, dana, "robot")
    upload(client, dana, PNG)
    assert profile(client, omer) == before
    remove_upload(client, dana)
    choose_medal(client, dana, None)
    assert profile(client, omer) == before
    assert client.get(before["picture"]["url"]).content == WEBP


# Medals in the result of a run


def test_medals_of_a_run_stay_the_same(client, dana):
    first = play(client, dana, "ABB")
    assert first["result"]["medals"] == [FIRST, ONLINE, FIRED]  # it ends at uptime 100
    second = play(client, dana, "ABB")
    assert second["result"]["medals"] == []

    def read(client, run) -> dict:
        return client.get(f"/api/runs/{run['id']}", headers=dana).json()

    assert (read(client, first), read(client, second)) == (first, second)
    with TestClient(app) as new_client:  # from the record
        assert read(new_client, first) == first
        assert read(new_client, second) == second


def test_medals_of_a_saved_first_run_with_rank_c(client, dana, database):
    run_id = finished(database, "Dana", 50, uptime=50, exposure=50, evidence=50)
    run = client.get(f"/api/runs/{run_id}", headers=dana).json()
    assert run["result"]["medals"] == [FIRST, FIRED]


def test_medal_belongs_to_the_first_of_two_runs(client, dana):
    assert "perfect" in [m["id"] for m in play(client, dana, "AAC")["result"]["medals"]]
    assert play(client, dana, "AAC")["result"]["medals"] == []
    assert earned(profile(client, dana)).count("Perfect command") == 1


def test_result_without_rank_c_keeps_the_secret(client, dana):
    assert secret_is_kept(play(client, dana, "AAC")["result"]["medals"])


def test_no_result_and_no_medals_while_playing(client, dana):
    assert play(client, dana, "AA")["result"] is None


# The leaderboard


def test_picture_and_medal_on_the_leaderboard(client, dana, omer):
    play(client, dana, "AAC")
    play(client, omer, "ABB")
    choose_picture(client, dana, "robot")
    choose_medal(client, dana, "good")
    danas, omers = leaderboard(client, new_login(client, "Noa"))
    assert (danas["picture"], danas["medal"]) == (ROBOT, GOOD)
    assert (omers["picture"], omers["medal"]) == (None, None)


def test_uploaded_picture_on_the_leaderboard(client, dana, omer):
    play(client, dana, "AAC")
    picture = upload(client, dana, PNG).json()["picture"]
    [row] = leaderboard(client, omer)
    assert row["picture"] == picture
    assert client.get(picture["url"], headers=omer).content == PNG


def test_secret_medal_displayed_by_another_player(client, dana, omer):
    play(client, dana, "ABB")
    choose_medal(client, dana, "secret")
    assert leaderboard(client, dana)[0]["medal"] == FIRED
    rows = leaderboard(client, omer)
    assert rows[0]["medal"] == HIDDEN
    assert secret_is_kept(rows)

    play(client, omer, "ABB")
    assert leaderboard(client, omer)[0]["medal"] == FIRED


def test_no_query_per_player_and_no_picture_data(client, dana, database):
    statements = []

    def listen(_conn, _cursor, statement, *_) -> None:
        statements.append(statement)

    def queries(url: str) -> int:
        statements.clear()
        assert client.get(url, headers=dana).status_code == 200
        assert not any("uploads.data" in statement for statement in statements)
        return len(statements)

    finished(database, "Dana", 90)
    upload(client, dana, PNG)
    event.listen(database, "before_cursor_execute", listen)
    alone = queries("/api/leaderboard")
    for name in ("Omer", "Noa", "Gal"):
        upload(client, new_login(client, name), PNG)
        finished(database, name, 80, id=uuid4(), story_id=STORY_ID)
    assert queries("/api/leaderboard") == alone
    queries("/api/profile")
    event.remove(database, "before_cursor_execute", listen)
    with Session(database) as session:
        assert session.scalar(select(func.count()).select_from(Upload)) == 4
