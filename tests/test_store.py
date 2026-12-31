"""Purchases, the store routes, and points, secrets and frames in other answers
(store, profile, runs and game specs). The rules are in test_points.py and test_items.py.

These tests use a migrated database and real tokens.
"""

import json
import time
from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from helpers import (
    NOON,
    at_the_same_moment,
    finished,
    login,
    new_login,
    play,
    read_later,
)
from sqlalchemy import event, select, text
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app import db
from app.api import shop
from app.db import Purchase, User
from app.game import ITEMS, SECRETS
from app.main import app

PNG = b"\x89PNG\r\n\x1a\n" + b"png"

NOT_LOGGED_IN = (401, {"detail": "not logged in"})
NO_ITEM = (404, {"detail": "no such item"})
OWNED = (409, {"detail": "you already own this item"})
TOO_FEW = (409, {"detail": "not enough points"})
NOT_SAVED = (503, {"detail": "could not save the purchase"})
NO_PICTURE = (409, {"detail": "you cannot choose this picture"})
NO_FRAME = (409, {"detail": "you cannot use this frame"})

BUG = {"id": "bug", "name": "Bug", "url": "/static/pictures/bug.svg"}
GOLD = {"id": "gold-frame", "name": "Gold frame"}
BOSS = {
    "id": "secret-picture",
    "name": "The boss",
    "url": "/static/pictures/secret-picture.svg",
}
LEGEND = {"id": "secret-frame", "name": "Legend frame"}
BOSS_RESULT = {"kind": "picture", **BOSS}
LEGEND_RESULT = {"kind": "frame", **LEGEND, "url": None}
LOCKED = {"name": "???", "id": None, "rule": None, "url": None, "used": False}
FIRED = ("ABB", "BAB", "CCC")  # three paths with rank C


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


def store(client, headers) -> dict:
    response = client.get("/api/store", headers=headers)
    assert response.status_code == 200
    return response.json()


def profile(client, headers) -> dict:
    return client.get("/api/profile", headers=headers).json()


def leaderboard(client, headers) -> list[dict]:
    return client.get("/api/leaderboard", headers=headers).json()


def buy(client, headers, item, **more):
    body = {"item": item, **more}
    return client.post("/api/store/purchases", json=body, headers=headers)


def use(client, headers, kind: str, id: str | None, page: str = "store"):
    return client.put(f"/api/{page}/{kind}", json={kind: id}, headers=headers)


def item(view: dict, id: str) -> dict:
    [found] = [item for item in view["items"] if item["id"] == id]
    return found


def rows(database) -> list[tuple[str, str, int]]:
    query = (
        select(User.username, Purchase.item, Purchase.price)
        .join(Purchase, Purchase.user_id == User.id)
        .order_by(User.id, Purchase.item)
    )
    with Session(database) as session:
        return [tuple(row) for row in session.execute(query)]


def points(database, username: str, amount: int) -> None:
    """Add this many points, with live runs."""
    while amount > 0:
        score = min(amount, 100)
        finished(database, username, score, mode="live", story_id=None)
        amount -= score


def unlock_picture(database, username: str) -> None:
    for path in FIRED:
        finished(database, username, 0, path=path)


def unlock_frame(database, username: str) -> None:
    """The nine original medals, with rank C only once."""
    for number, path in enumerate(
        ["AAA", "AAB", "AAC", "ABA", "ABB", "ABC", "ACA", "ACB", "ACC"]
    ):
        finished(database, username, 60, number, path=path)
    finished(database, username, 50, 20, path="BAA")
    finished(database, username, 90, 21, path="BAB", speed=90)


def keeps_the_secrets(value: object) -> bool:
    found = json.dumps(value).lower()
    words = ["boss", "legend", "secret-picture", "secret-frame"]
    words += [secret.rule.lower() for secret in SECRETS]
    return not any(word in found for word in words)


# buy(), which the purchase route calls


@pytest.fixture
def accounts(database) -> dict[str, int]:
    """Dana and Omer without a login, by name."""
    with Session(database) as session:
        return {
            name: db.add_user(session, name, "hash").id for name in ("Dana", "Omer")
        }


def bought(database, user_id: int, id: str) -> str:
    """What buy() did."""
    [thing] = [item for item in ITEMS if item.id == id]
    with Session(database) as session:
        try:
            shop.buy(session, user_id, thing)
        except (shop.AlreadyOwned, shop.NotEnoughPoints, db.PurchaseFailed) as error:
            assert not session.in_transaction()  # nothing stays locked
            return type(error).__name__
    return "bought"


def left(database, user_id: int) -> int:
    with Session(database) as session:
        runs = db.list_runs(session, user_id)
        return shop.balance(runs, db.list_purchases(session, user_id))


def test_a_balance_equal_to_the_price_and_one_point_below(database, accounts):
    dana = accounts["Dana"]
    finished(database, "Dana", 89)
    assert bought(database, dana, "radar") == "NotEnoughPoints"
    assert (left(database, dana), rows(database)) == (89, [])
    finished(database, "Dana", 90, 1)
    assert bought(database, dana, "radar") == "bought"
    assert (left(database, dana), rows(database)) == (0, [("Dana", "radar", 90)])


def test_an_item_is_bought_once(database, accounts):
    points(database, "Dana", 170)
    dana = accounts["Dana"]
    assert bought(database, dana, "bug") == "bought"
    assert bought(database, dana, "bug") == "AlreadyOwned"
    assert left(database, dana) == 130


def test_a_new_price_changes_no_old_balance(database, accounts):
    points(database, "Dana", 90)
    with Session(database) as session:
        db.add_purchase(session, accounts["Dana"], "bug", 25, NOON)  # an older price
    assert left(database, accounts["Dana"]) == 65


# Without lock_user(), each of the first two purchases of these tests reads the balance
# before the other one is saved. The pause makes sure of it.


@pytest.fixture
def slow_reads(monkeypatch) -> None:
    read = db.list_runs

    def slow(session, user_id):
        runs = read(session, user_id)
        time.sleep(0.05)
        return runs

    monkeypatch.setattr(db, "list_runs", slow)


@pytest.mark.parametrize(
    ("earned", "items", "results", "balance"),
    [
        (90, ("bug", "bug"), ["AlreadyOwned", "bought"], 50),
        (90, ("stolen-key", "firewall"), ["NotEnoughPoints", "bought"], 30),
        (80, ("bug", "phishing"), ["bought", "bought"], 0),
    ],
    ids=["same item", "points for one", "points for both"],
)
def test_purchases_of_one_user_at_the_same_moment(
    database, accounts, slow_reads, earned, items, results, balance
):
    points(database, "Dana", earned)
    dana = accounts["Dana"]
    done = at_the_same_moment(
        *(lambda id=id: bought(database, dana, id) for id in items)
    )
    assert sorted(done) == results
    assert left(database, dana) == balance
    assert len(rows(database)) == results.count("bought")


def test_purchases_of_two_users_at_the_same_moment(database, accounts, slow_reads):
    for name in accounts:
        points(database, name, 90)
    done = at_the_same_moment(
        *(lambda id=id: bought(database, id, "radar") for id in accounts.values())
    )
    assert done == ["bought", "bought"]
    assert [left(database, id) for id in accounts.values()] == [0, 0]


# The store


def test_new_user(client, omer):
    view = store(client, omer)
    assert [thing.id for thing in ITEMS] == [thing["id"] for thing in view["items"]]
    assert view == {
        "balance": 0,
        "picture": None,
        "frame": None,
        "items": view["items"],
        "secrets": [{"kind": "picture", **LOCKED}, {"kind": "frame", **LOCKED}],
    }
    for sold, shown in zip(ITEMS, view["items"], strict=True):
        picture = sold.kind == "picture"
        assert shown == {
            "id": sold.id,
            "kind": sold.kind,
            "name": sold.name,
            "price": sold.price,
            "missing": sold.price,
            "url": f"/static/pictures/{sold.id}.svg" if picture else None,
            "owned": False,
            "used": False,
        }


def test_dana_with_170_points_and_bug(client, dana, database):
    points(database, "Dana", 170)
    assert answer(buy(client, dana, "bug")) == (201, store(client, dana))
    use(client, dana, "picture", "bug")
    view = store(client, dana)
    assert (view["balance"], view["picture"], view["frame"]) == (130, BUG, None)
    bug, duck = item(view, "bug"), item(view, "rubber-duck")
    assert (bug["owned"], bug["used"], bug["missing"]) == (True, True, 0)
    assert (duck["owned"], duck["used"], duck["missing"]) == (False, False, 120)
    assert item(view, "shield")["missing"] == 0
    assert item(view, "gold-frame")["missing"] == 20

    dana = {"Authorization": f"Bearer {login(client).json()['token']}"}
    with TestClient(app) as restarted:
        assert store(restarted, dana) == view


def test_missing_points_at_the_border(client, dana, database):
    finished(database, "Dana", 89)
    assert item(store(client, dana), "radar")["missing"] == 1
    assert item(store(client, dana), "siren")["missing"] == 0
    finished(database, "Dana", 90, 1)
    assert item(store(client, dana), "radar")["missing"] == 0


def test_runs_from_before_the_store_and_of_removed_stories_count(
    client, dana, database
):
    finished(database, "Dana", 90)
    finished(database, "Dana", 60, 1, story_id="removed-story")
    assert store(client, dana)["balance"] == 150


# Buying


def test_every_purchase_that_is_rejected_changes_nothing(client, dana, database):
    points(database, "Dana", 130)
    assert buy(client, dana, "bug").status_code == 201
    before = store(client, dana)
    assert answer(buy(client, dana, "bug")) == OWNED
    assert answer(buy(client, dana, "shield")) == TOO_FEW
    for unknown in ("no-such-item", "", "robot", "upload", "secret-picture"):
        assert answer(buy(client, dana, unknown)) == NO_ITEM
    assert store(client, dana) == before
    assert rows(database) == [("Dana", "bug", 40)]


def test_an_unlocked_secret_is_not_for_sale(client, dana, database):
    unlock_picture(database, "Dana")
    points(database, "Dana", 300)
    assert answer(buy(client, dana, "secret-picture")) == NO_ITEM
    assert rows(database) == []


def test_bodies_that_break_the_rules(client, dana, database):
    points(database, "Dana", 300)
    url = "/api/store/purchases"
    bodies = [{}, {"item": 1}, {"item": None}, {"item": "bug", "price": 1}]
    bodies += [{"item": "rubber-duck", "price": 1}, {"item": "bug", "user_id": 1}]
    for body in bodies:
        assert client.post(url, json=body, headers=dana).status_code == 422
    for kind in ("picture", "frame"):
        for body in ({}, {kind: 1}, {kind: None, "user_id": 1}, {"other": None}):
            response = client.put(f"/api/store/{kind}", json=body, headers=dana)
            assert response.status_code == 422
    assert rows(database) == []


@pytest.mark.parametrize("statement", ["UPDATE users", "INSERT INTO purchases"])
def test_database_that_fails_during_a_purchase(client, dana, database, statement):
    points(database, "Dana", 90)

    def fail(_conn, _cursor, sql, *_):
        if sql.startswith(statement):
            raise OperationalError(sql, {}, Exception("disk I/O error"))

    event.listen(database, "before_cursor_execute", fail)
    assert answer(buy(client, dana, "bug")) == NOT_SAVED
    event.remove(database, "before_cursor_execute", fail)
    assert (store(client, dana)["balance"], rows(database)) == (90, [])
    assert buy(client, dana, "bug").status_code == 201


def test_the_same_request_twice_at_the_same_moment(client, dana, database, slow_reads):
    points(database, "Dana", 90)
    responses = at_the_same_moment(lambda: buy(client, dana, "bug"))
    assert sorted(response.status_code for response in responses) == [201, 409]
    assert store(client, dana)["balance"] == 50


# Pictures and frames


def test_using_a_bought_picture_and_a_frame(client, dana, database):
    points(database, "Dana", 400)
    for id in ("bug", "gold-frame", "neon-frame"):
        buy(client, dana, id)
    framed = use(client, dana, "frame", "gold-frame")
    assert answer(framed) == (200, store(client, dana))
    # Around the letter, a bought picture, a ready-made one and an upload.
    assert (framed.json()["picture"], framed.json()["frame"]) == (None, GOLD)
    view = use(client, dana, "picture", "bug").json()
    assert (view["picture"], view["frame"]) == (BUG, GOLD)
    assert use(client, dana, "picture", "robot").json()["frame"] == GOLD
    view = client.put("/api/profile/upload", content=PNG, headers=dana).json()
    assert (view["picture"]["id"], view["frame"]) == ("upload", GOLD)
    assert login(client).json()["frame"] == GOLD

    view = use(client, dana, "frame", "neon-frame").json()
    used = [thing["id"] for thing in view["items"] if thing["used"]]
    assert used == ["neon-frame"]
    assert item(view, "gold-frame")["owned"]
    assert use(client, dana, "frame", None).json()["frame"] is None
    assert use(client, dana, "picture", None).json()["picture"] is None
    assert login(client).json()["frame"] is None


@pytest.mark.parametrize("page", ["store", "profile"])
def test_pictures_that_cannot_be_chosen(client, dana, database, page):
    points(database, "Dana", 50)
    buy(client, dana, "neon-frame")
    use(client, dana, "picture", "robot")
    ids = ("radar", "no-such-picture", "secret-picture", "upload", "neon-frame", "")
    for id in ids:
        assert answer(use(client, dana, "picture", id, page)) == NO_PICTURE
    assert store(client, dana)["picture"]["id"] == "robot"


def test_frames_that_cannot_be_used(client, dana, database):
    points(database, "Dana", 90)
    buy(client, dana, "neon-frame")
    buy(client, dana, "bug")
    use(client, dana, "frame", "neon-frame")
    for id in ("glitch-frame", "no-such-frame", "secret-frame", "bug", ""):
        assert answer(use(client, dana, "frame", id)) == NO_FRAME
    assert store(client, dana)["frame"]["id"] == "neon-frame"


def test_bought_and_secret_pictures_on_the_profile(client, dana, database):
    assert len(profile(client, dana)["pictures"]) == 8
    points(database, "Dana", 130)
    unlock_picture(database, "Dana")
    buy(client, dana, "radar")
    buy(client, dana, "bug")
    client.put("/api/profile/upload", content=PNG, headers=dana)
    pictures = profile(client, dana)["pictures"]
    assert len(pictures) == 12
    assert [picture["id"] for picture in pictures[8:]] == [
        "bug",
        "radar",
        "secret-picture",
        "upload",
    ]
    assert pictures[10] == BOSS
    chosen = use(client, dana, "picture", "bug", page="profile")
    assert answer(chosen) == (200, profile(client, dana))
    assert store(client, dana)["picture"] == BUG


def test_using_the_secrets_costs_nothing(client, dana, database):
    unlock_picture(database, "Dana")
    view = store(client, dana)
    assert view["balance"] == 0
    assert view["secrets"] == [
        {
            "kind": "picture",
            **BOSS,
            "rule": "Get fired in 3 different ways",
            "used": False,
        },
        {"kind": "frame", **LOCKED},
    ]
    view = use(client, dana, "picture", "secret-picture").json()
    assert (view["balance"], view["picture"]) == (0, BOSS)
    assert view["secrets"][0]["used"]

    unlock_frame(database, "Dana")
    view = use(client, dana, "frame", "secret-frame").json()
    assert view["frame"] == LEGEND
    assert view["secrets"][1] == {
        "kind": "frame",
        **LEGEND,
        "url": None,
        "rule": "Earn the nine original medals",
        "used": True,
    }
    assert login(client).json()["picture"] == BOSS
    assert login(client).json()["frame"] == LEGEND
    assert profile(client, dana)["frame"] == LEGEND


# Own store only


def test_every_route_needs_a_login(client, dana, database):
    points(database, "Dana", 300)
    responses = [
        client.get("/api/store"),
        buy(client, None, "bug"),
        buy(client, None, "no-such-item"),
        use(client, None, "picture", "robot"),
        use(client, None, "frame", None),
        buy(client, {"Authorization": "Bearer wrong"}, "bug"),
    ]
    for response in responses:
        assert answer(response) == NOT_LOGGED_IN
    with Session(database) as session:
        session.execute(text("UPDATE tokens SET expires_at = '2020-01-01 00:00:00'"))
        session.commit()
    assert answer(buy(client, dana, "bug")) == NOT_LOGGED_IN
    assert rows(database) == []


def test_danas_changes_do_not_reach_omer(client, dana, omer, database):
    points(database, "Dana", 200)
    points(database, "Omer", 200)
    buy(client, omer, "bug")
    use(client, omer, "picture", "bug")
    before = store(client, omer), profile(client, omer)
    buy(client, dana, "neon-frame")
    use(client, dana, "frame", "neon-frame")
    use(client, dana, "picture", "robot")
    assert (store(client, omer), profile(client, omer)) == before
    assert answer(use(client, omer, "frame", "neon-frame")) == NO_FRAME


# The result of a run


def result_of(client, headers, run_id) -> dict:
    return client.get(f"/api/runs/{run_id}", headers=headers).json()["result"]


def test_points_of_a_run_stay_the_same(client, dana):
    first = play(client, dana, "AAC")
    assert (first["result"]["points"], first["result"]["secrets"]) == (90, [])
    second = play(client, dana, "AAC")
    assert second["result"]["points"] == 0
    assert store(client, dana)["balance"] == 90
    with TestClient(app) as restarted:  # from the record
        for run in (first, second):
            assert result_of(client, dana, run["id"]) == read_later(run)["result"]
            assert result_of(restarted, dana, run["id"]) == read_later(run)["result"]


def test_points_of_better_and_worse_runs(client, dana, database):
    ids = [
        finished(database, "Dana", score, minute)
        for minute, score in enumerate((58, 83, 70, 90))
    ]
    results = [result_of(client, dana, id) for id in ids]
    assert [result["points"] for result in results] == [58, 25, 0, 7]


def test_only_the_run_that_unlocks_a_secret_shows_it(client, dana):
    paths = [*FIRED, "BBA"]
    runs = [play(client, dana, path) for path in paths]
    assert [run["result"]["rank"] for run in runs] == ["C"] * 4
    secrets = [run["result"]["secrets"] for run in runs]
    assert secrets == [[], [], [BOSS_RESULT], []]
    with TestClient(app) as restarted:
        again = [result_of(restarted, dana, run["id"]) for run in runs]
    assert again == [read_later(run)["result"] for run in runs]


def test_a_medal_and_a_secret_in_one_run(client, dana, database):
    unlock_frame(database, "Dana")
    with Session(database) as session:
        last = session.scalars(select(db.Run).order_by(db.Run.finished_at)).all()[-1]
        run_id = last.id
    result = result_of(client, dana, run_id)
    assert "speed" in [medal["id"] for medal in result["medals"]]
    assert result["secrets"] == [LEGEND_RESULT]


# The leaderboard


def test_frames_on_the_leaderboard(client, dana, omer, database):
    points(database, "Dana", 150)
    finished(database, "Omer", 80)
    buy(client, dana, "gold-frame")
    use(client, dana, "frame", "gold-frame")
    danas, omers = leaderboard(client, new_login(client, "Noa"))
    assert (danas["frame"], omers["frame"]) == (GOLD, None)
    fields = "username score rank mode story you picture frame medal"
    assert set(danas) == set(omers) == set(fields.split())


def test_secrets_of_another_player_on_the_leaderboard(client, dana, omer, database):
    unlock_frame(database, "Dana")
    unlock_picture(database, "Dana")
    use(client, dana, "picture", "secret-picture")
    use(client, dana, "frame", "secret-frame")
    assert leaderboard(client, dana)[0]["picture"] == BOSS
    assert leaderboard(client, dana)[0]["frame"] == LEGEND

    [row] = leaderboard(client, omer)
    assert row["picture"] == BOSS | {"name": "???"}
    assert row["frame"] == LEGEND | {"name": "???"}
    assert "boss" not in json.dumps(row).lower()
    assert "legend" not in json.dumps(row).lower()

    noa = new_login(client, "Noa")
    unlock_picture(database, "Noa")
    row = leaderboard(client, noa)[0]
    assert (row["picture"], row["frame"]) == (BOSS, LEGEND | {"name": "???"})


def test_the_leaderboard_sends_no_query_per_player(client, dana, database):
    statements = []

    def listen(_conn, _cursor, statement, *_) -> None:
        statements.append(statement)

    def queries(players: int) -> int:
        statements.clear()
        assert len(leaderboard(client, dana)) == players
        return len(statements)

    def add(name: str) -> None:
        finished(database, name, 80)
        with Session(database) as session:
            user = session.scalars(select(User).where(User.username == name)).one()
            user.picture, user.frame, user.medal = "bug", "gold-frame", "first"
            session.commit()

    def add_player(name: str) -> None:
        with Session(database) as session:
            db.add_user(session, name, "hash")
        add(name)

    add("Dana")
    add_player("Omer")
    event.listen(database, "before_cursor_execute", listen)
    two = queries(2)
    for number in range(18):
        add_player(f"player_{number}")
    twenty = queries(20)
    event.remove(database, "before_cursor_execute", listen)
    assert two == twenty > 0


# Locked secrets


def test_no_answer_gives_away_a_locked_secret(client, omer, database):
    run = play(client, omer, "ABB")
    points(database, "Omer", 100)
    answers = [
        run,
        result_of(client, omer, run["id"]),
        store(client, omer),
        profile(client, omer),
        login(client, "Omer").json(),
        leaderboard(client, omer),
        client.get("/api/runs", headers=omer).json(),
        buy(client, omer, "bug").json(),
        buy(client, omer, "secret-picture").json(),
        use(client, omer, "picture", "secret-picture").json(),
        use(client, omer, "picture", "secret-picture", "profile").json(),
        use(client, omer, "frame", "secret-frame").json(),
        client.get("/openapi.json").json(),
    ]
    for value in answers:
        assert keeps_the_secrets(value)
    unlock_picture(database, "Omer")
    assert not keeps_the_secrets(store(client, omer))  # the check above can fail
