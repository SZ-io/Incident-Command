"""Live turns, retry and prefetch (live-ai and server-limits specs). The AI is pretend."""

import asyncio
import json
import logging
import time
from collections import Counter
from collections.abc import Iterator
from itertools import permutations
from uuid import UUID, uuid4

import httpx
import pytest
from fastapi.testclient import TestClient
from helpers import STORY_ID, at_the_same_moment, login, new_login, play, read_later
from pretend import (
    EFFECTS,
    PretendAI,
    Table,
    bad_turn,
    failing,
    good,
    live_turn,
    nothing_is_left,
    turns_of_the_loop,
)
from sqlalchemy import select

from app import main
from app.api import RunStore, live, routes, saved, store
from app.api.live import Draft, LiveRun, Places, RetryRejected, Writer
from app.db import Run as SavedRun
from app.db import SaveFailed, Session
from app.game import START, Effects, Meters, Run, apply_effects, rank, score
from app.llm import AIClient, AIError, Settings
from app.llm import client as llm_client
from app.main import app
from app.prompts import Theme, pick_theme
from app.prompts.turns import LIMITED, Mistake
from app.prompts.turns import MISTAKES as MISTAKE_LIST

KEY = "sk-or-v1-" + "0123456789abcdef" * 4
MISTAKES = tuple(Mistake(f"family {i}", f"slip {i}", "speed") for i in range(6))
THEME = Theme("a museum", "cloud storage", "T1530", "a folder is open", "BCA", MISTAKES)
NOT_LIVE = (503, {"detail": "live mode is not available"})
CAN_RETRY = {"can_retry": True, "retries_left": 3}


def new_run() -> Run:
    return Run(uuid4(), 1, "live", None, ())


# The writer in its own loop, without the app


class Pauses:
    """In place of asyncio.sleep: notes the seconds and does not wait."""

    def __init__(self) -> None:
        self.seconds = []

    async def __call__(self, seconds: float) -> None:
        self.seconds.append(seconds)


def written(*replies, sleep=None) -> tuple[LiveRun, PretendAI, Writer]:
    """Turn 1 of a new run, with these replies one after the other."""
    left = list(replies)
    ai = PretendAI(lambda _call: left.pop(0))

    async def write():
        writer = Writer(ai, sleep or Pauses())
        run = LiveRun(writer, THEME)
        run.begin(new_run())
        await turns_of_the_loop()
        assert not writer._tasks and not run.tasks
        assert writer._places._free == 12
        return run, ai, writer

    return asyncio.run(write())


def test_the_limits_of_the_design():
    assert (live.MAX_CALLS, live.WRITE_MAX, live.MAX_PRESSES) == (12, 60, 3)
    assert (live.PAUSE, live.PAUSE_MAX, llm_client.TIMEOUT) == (2, 5, 20)


def test_a_turn_is_written():
    run, ai, _writer = written(live_turn())
    draft = run.drafts[""]
    assert (draft.turn.title, draft.failure) == ("Situation after nothing", None)
    assert ai.paths == [""]


def test_a_rejected_turn_is_written_again_with_the_broken_rule():
    run, ai, _writer = written(bad_turn(), live_turn())
    assert run.drafts[""].turn and run.drafts[""].failure is None
    first, second = ai.calls
    assert "rejected" not in first.prompt
    assert "Your last try was rejected" in second.prompt
    assert "effects of B: worsens no meter" in second.prompt
    assert json.dumps(bad_turn(), ensure_ascii=False) in second.prompt


def test_a_rejected_turn_without_the_right_format_is_not_repeated():
    broken = json.dumps(live_turn() | {"SECRET-FIELD": 1})
    _run, ai, _writer = written(broken, live_turn())
    assert broken not in ai.calls[1].prompt
    assert "Write a new turn" in ai.calls[1].prompt


@pytest.mark.parametrize("bad", [bad_turn(), "no JSON", "[" * 100_000, live_turn("A")])
def test_two_rejected_turns_fail(bad):
    run, ai, _writer = written(bad, bad)
    assert (run.drafts[""].turn, run.drafts[""].failure) == (None, "can_retry")
    assert len(ai.calls) == 2


@pytest.mark.parametrize("kind", ["key", "credit", "refused", "request"])
def test_an_error_that_cannot_be_fixed_makes_one_call(kind):
    run, ai, _writer = written(AIError(kind))
    assert run.drafts[""].failure == "cannot_retry"
    assert len(ai.calls) == 1


def test_an_error_that_cannot_be_fixed_in_the_second_attempt():
    run, ai, _writer = written(AIError("timeout"), AIError("credit"))
    assert run.drafts[""].failure == "cannot_retry"
    assert len(ai.calls) == 2


@pytest.mark.parametrize(
    ("error", "pauses"),
    [
        (AIError("busy"), [2]),
        (AIError("busy", retry_after=0), [0]),
        (AIError("busy", retry_after=3.5), [3.5]),
        (AIError("busy", retry_after=600), [5]),
        (AIError("unavailable"), [2]),
        (AIError("timeout"), []),
        (AIError("network"), []),
        (AIError("cut_off"), []),
        (AIError("empty"), []),
        (AIError("bad_response"), []),
        (AIError("refused", can_retry=True), []),
        (bad_turn(), []),
    ],
    ids=lambda value: getattr(value, "kind", None),
)
def test_the_pause_before_the_second_attempt(error, pauses):
    sleep = Pauses()
    run, ai, _writer = written(error, error, sleep=sleep)
    assert sleep.seconds == pauses  # none after the second attempt
    assert (run.drafts[""].failure, len(ai.calls)) == ("can_retry", 2)


def test_a_bug_ends_in_failed_and_shows_no_text(caplog):
    caplog.set_level(logging.DEBUG)
    run, _ai, _writer = written(ValueError("SECRET-TEXT"))
    assert run.drafts[""].failure == "can_retry"
    assert "a live turn failed: ValueError" in caplog.text
    assert "SECRET-TEXT" not in caplog.text


def test_the_log_names_the_rules_and_no_text(caplog):
    caplog.set_level(logging.DEBUG)
    bad = bad_turn() | {"title": "one two three four five six seven eight nine"}
    written(bad, live_turn())
    lines = [r.getMessage() for r in caplog.records if r.name.startswith("app")]
    assert lines == ["a live turn was rejected: length_limits, trade_off"]


def test_60_seconds_are_the_end(monkeypatch, caplog):
    monkeypatch.setattr(live, "WRITE_MAX", 0.02)
    ai = PretendAI()

    async def write():
        writer = Writer(ai, Pauses())
        run = LiveRun(writer, THEME)
        run.begin(new_run())
        await turns_of_the_loop()
        await asyncio.wait(run.tasks, timeout=5)
        return run.drafts[""], writer

    draft, writer = asyncio.run(write())
    assert (draft.turn, draft.failure) == (None, "can_retry")
    assert ai.calls[0].cancelled
    assert writer._places._free == 12
    assert "not written in 0.02 s" in caplog.text


def test_60_seconds_also_count_while_waiting_for_a_place(monkeypatch):
    monkeypatch.setattr(live, "WRITE_MAX", 0.02)
    ai = PretendAI()

    async def write():
        writer = Writer(ai, Pauses())
        for _ in range(12):
            await writer._places.take(Draft(new_run()))
        run = LiveRun(writer, THEME)
        run.begin(new_run())
        await turns_of_the_loop()
        await asyncio.wait(run.tasks, timeout=5)
        assert writer._places._waiting == []
        writer._places.give()
        assert writer._places._free == 1  # the turn did not keep a place
        return run.drafts[""].failure

    assert asyncio.run(write()) == "can_retry"
    assert ai.calls == []


# Places


def in_loop(test):
    asyncio.run(test())


def test_a_needed_draft_gets_the_next_place():
    async def test():
        places, order = Places(1), []

        async def use(name, draft):
            await places.take(draft)
            order.append(name)

        await places.take(Draft(new_run()))
        drafts = {name: Draft(new_run()) for name in "abcd"}
        tasks = [asyncio.create_task(use(*item)) for item in drafts.items()]
        await turns_of_the_loop()
        drafts["c"].needed = True  # chosen while it waited
        for _ in range(4):
            places.give()
            await turns_of_the_loop()
        assert order == ["c", "a", "b", "d"]
        places.give()
        assert places._free == 1
        await asyncio.gather(*tasks)

    in_loop(test)


def test_race_1_a_place_is_not_given_to_a_cancelled_call():
    async def test():
        places = Places(1)
        await places.take(Draft(new_run()))
        first = asyncio.create_task(places.take(Draft(new_run())))
        second = asyncio.create_task(places.take(Draft(new_run())))
        await turns_of_the_loop()
        first.cancel()
        places.give()  # before the task of `first` runs again
        await turns_of_the_loop()
        assert first.cancelled() and second.done() and not second.cancelled()
        places.give()
        assert (places._free, places._waiting) == (1, [])

    in_loop(test)


def test_race_2_a_call_that_is_cancelled_with_its_place_gives_it_back():
    async def test():
        places = Places(1)
        await places.take(Draft(new_run()))
        first = asyncio.create_task(places.take(Draft(new_run())))
        second = asyncio.create_task(places.take(Draft(new_run())))
        await turns_of_the_loop()
        places.give()  # to `first`
        first.cancel()  # before its task runs again
        await turns_of_the_loop()
        assert first.cancelled() and second.done() and not second.cancelled()
        places.give()
        assert (places._free, places._waiting) == (1, [])

    in_loop(test)


def test_race_3_a_run_is_dropped_while_a_request_starts_drafts():
    """The request holds the run's lock and the thread that drops it does not, so both
    orders are possible. Nothing may be left in either.
    """

    async def test(drop_first: bool):
        ai = PretendAI(lambda call: good(call) if call.path == "" else None)
        writer = Writer(ai, Pauses())
        run, draft_run = LiveRun(writer, THEME), new_run()
        run.begin(draft_run)
        await turns_of_the_loop()
        if drop_first:
            run.drop()
        run.deliver(draft_run)  # starts three drafts
        if not drop_first:
            await turns_of_the_loop()
            assert len(ai.open()) == 3
            run.drop()
        await turns_of_the_loop()
        assert (ai.open(), writer._tasks, run.tasks) == ([], set(), set())
        assert writer._places._free == 12

    for drop_first in (True, False):
        asyncio.run(test(drop_first))


def test_race_4_a_draft_that_starts_after_the_server_stopped():
    async def test():
        ai = PretendAI()
        writer = Writer(ai, Pauses())
        await writer.aclose()
        LiveRun(writer, THEME).begin(new_run())
        await turns_of_the_loop()
        assert (ai.calls, ai.closed, writer._tasks) == ([], True, set())

    in_loop(test)


# The app


@pytest.fixture
def ai() -> PretendAI:
    return PretendAI()


@pytest.fixture
def start_app(database, ai, monkeypatch):
    """The real app with the pretend AI in place of the client for OpenRouter."""
    monkeypatch.setattr(main, "load_settings", lambda: Settings(KEY))
    monkeypatch.setattr(main, "AIClient", lambda _settings: ai)

    def start() -> TestClient:
        return TestClient(app)

    return start


@pytest.fixture
def client(start_app) -> Iterator[TestClient]:
    with start_app() as client:
        app.state.writer._sleep = Pauses()
        yield client


@pytest.fixture
def dana(client) -> dict[str, str]:
    return new_login(client, "Dana")


@pytest.fixture
def table(client, dana, ai) -> Table:
    return Table(client, dana, ai)


def answer(response) -> tuple[int, object]:
    return response.status_code, response.json()


def situation(run: dict) -> str:
    return run["turn"]["title"]


def meters_after(path: str) -> Meters:
    names = ("uptime", "exposure", "evidence", "speed")
    meters = START
    for option in path:
        effects = Effects(**dict(zip(names, EFFECTS[option], strict=True)))
        meters = apply_effects(meters, effects)
    return meters


# When live mode is offered


@pytest.mark.parametrize("key", [None, "", "abc"])
def test_no_usable_key(database, monkeypatch, caplog, key):
    if key is not None:
        monkeypatch.setenv("OPENROUTER_API_KEY", key)
    with TestClient(app) as client:
        assert client.get("/api/live").json() == {"available": False}
        dana = new_login(client)
        body = {"mode": "live"}
        assert answer(client.post("/api/runs", json=body, headers=dana)) == NOT_LIVE
        assert app.state.runs._entries == {}
        assert play(client, dana, "AAC")["result"]["score"] == 90
    warnings = [r for r in caplog.records if r.name == "app.llm.client"]
    assert len(warnings) == 1


def test_live_mode_with_a_key(client):
    assert answer(client.get("/api/live")) == (200, {"available": True})


def test_live_run_without_login(client, ai):
    response = client.post("/api/runs", json={"mode": "live"})
    assert answer(response) == (401, {"detail": "not logged in"})
    assert ai.calls == [] and app.state.runs._entries == {}


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"mode": "live", "story_id": STORY_ID},
        {"mode": "offline"},
        {"mode": "offline", "story_id": None},
        {"mode": "pretend"},
        {"mode": "live", "pretend": True},
    ],
)
def test_mode_and_story_do_not_fit(client, dana, ai, body):
    assert client.post("/api/runs", json=body, headers=dana).status_code == 422
    assert ai.calls == [] and app.state.runs._entries == {}


def test_offline_answers_differ_only_in_the_failure(client, dana, ai):
    body = {"mode": "offline", "story_id": STORY_ID}
    run = client.post("/api/runs", json=body, headers=dana).json()
    assert run["failure"] is None
    assert run.keys() - {"failure"} == {
        *("id", "mode", "status", "story", "path", "meters", "turn", "result")
    }
    assert ai.calls == []


# A run


def test_whole_live_run(table, ai, client, database):
    started = table.start()
    assert started == {
        "id": table.id,
        "mode": "live",
        "status": "writing",
        "story": {"id": None, "title": None},
        "path": "",
        "meters": vars(START),
        "turn": None,
        "result": None,
        "failure": None,
    }
    assert table.read() == started
    ai.reply = good
    table.answer("")
    first = table.read()
    assert (first["status"], situation(first)) == ("playing", "Situation after nothing")
    second = table.choose(1, "B")
    assert (second["status"], situation(second)) == ("playing", "Situation after B")
    third = table.choose(2, "C")
    assert situation(third) == "Situation after BC"
    last = table.choose(3, "A")

    meters = meters_after("BCA")
    points = score(meters)
    assert (last["status"], last["path"], last["turn"]) == ("finished", "BCA", None)
    assert last["meters"] == vars(meters)
    result = last["result"]
    assert (result["score"], result["rank"]) == (points, rank(points))
    assert (result["rank_note"], result["points"]) == (None, points)
    lessons = [entry["lesson"] for entry in result["debrief"]["lessons"]]
    assert lessons == ["Lesson of B.", "Lesson of BC.", "Lesson of BCA."]
    assert table.read() == read_later(last)
    # A normal run makes 7 calls, and Turn 3 prepares nothing.
    assert Counter(ai.paths) == Counter(["", *"ABC", "BA", "BB", "BC"])
    assert nothing_is_left()

    with Session(database) as session:
        [record] = session.scalars(select(SavedRun)).all()
    assert (record.id, record.mode, record.story_id) == (UUID(table.id), "live", None)
    assert (record.path, record.score, record.rank) == ("BCA", points, rank(points))

    # The other pages.
    [entry] = client.get("/api/runs", headers=table.headers).json()
    assert (entry["mode"], entry["path"]) == ("live", "BCA")
    assert entry["story"] == {"id": None, "title": None}
    profile = client.get("/api/profile", headers=table.headers).json()
    assert (profile["runs"], profile["best_score"]) == (1, points)
    assert "first" in {m["id"] for m in profile["medals"] if m["earned"]}
    balance = client.get("/api/store", headers=table.headers).json()["balance"]
    assert balance == points
    [place] = client.get("/api/leaderboard", headers=table.headers).json()
    assert (place["mode"], place["score"], place["you"]) == ("live", points, True)
    story_map = client.get("/api/story-map", headers=table.headers).json()
    assert all(not s["situations"] and not s["endings"] for s in story_map["stories"])

    # The last choice again, and a retry.
    again = table.send("choices", {"turn": 3, "option": "A"})
    assert answer(again) == (409, {"detail": "the run is finished"})
    assert table.retry(3).status_code == 409


def test_a_finished_live_run_after_a_restart(table, ai, start_app):
    ai.reply = good
    table.start()
    table.read()
    for turn in (1, 2, 3):
        last = table.choose(turn, "A")
    app.state.runs._entries.clear()
    opened = table.read()
    assert opened["result"] == last["result"] | {"unlocks": [], "debrief": None}
    assert (opened["mode"], opened["status"]) == ("live", "finished")
    assert table.retry(3).status_code == 409


def test_a_failed_save_keeps_the_live_run(table, ai, monkeypatch, database):
    ai.reply = good
    table.start()
    table.read()
    table.choose(1, "A")
    table.choose(2, "A")
    before = table.read()

    def fail(*_):
        raise SaveFailed

    with monkeypatch.context() as patch:
        patch.setattr(saved, "save_run", fail)
        response = table.send("choices", {"turn": 3, "option": "A"})
    assert response.status_code == 503
    assert table.read() == before
    assert table.choose(3, "B")["path"] == "AAB"
    with Session(database) as session:
        assert len(session.scalars(select(SavedRun)).all()) == 1


def test_a_choice_before_the_turn_is_written(table, ai):
    started = table.start()
    assert answer(table.send("choices", {"turn": 1, "option": "A"})) == (
        409,
        {"detail": "turn 1 is not ready"},
    )
    assert table.read() == started
    table.answer("")
    table.read()
    waiting = table.choose(1, "A")
    assert (waiting["status"], waiting["path"]) == ("writing", "A")
    assert waiting["meters"] == vars(meters_after("A"))
    for turn in (1, 2, 3):
        response = table.send("choices", {"turn": turn, "option": "B"})
        assert response.status_code == 409
    assert table.read() == waiting


def test_two_slow_attempts_block_no_request(table, ai):
    assert table.start()["status"] == "writing"
    table.answer("", AIError("timeout"))
    assert table.read()["status"] == "writing"
    table.answer("")
    assert table.read()["status"] == "playing"
    assert ai.paths[:2] == ["", ""]


def test_eight_reads_at_the_same_moment(table, ai, client):
    table.start()
    table.answer("")
    url = f"/api/runs/{table.id}"
    reads = [lambda: client.get(url, headers=table.headers).json()] * 8
    runs = at_the_same_moment(*reads)
    table.settle()
    assert all(run == runs[0] for run in runs)
    assert situation(runs[0]) == "Situation after nothing"
    assert sorted(ai.paths) == ["", "A", "B", "C"]


def test_two_tabs_choose_at_the_same_moment(table, ai, client):
    table.start()
    table.answer("")
    table.read()
    url = f"/api/runs/{table.id}/choices"

    def choice(option):
        body = {"turn": 1, "option": option}
        return lambda: client.post(url, json=body, headers=table.headers)

    both = at_the_same_moment(choice("A"), choice("B"))
    assert sorted(r.status_code for r in both) == [200, 409]
    table.settle()
    run = table.read()
    assert len(run["path"]) == 1
    assert [call.path for call in ai.open()] == [run["path"]]
    assert len(ai.calls) == 4


def test_another_player_and_no_login(table, ai, client):
    omer = new_login(client, "Omer")
    ai.reply = failing()
    table.start()
    unknown = (404, {"detail": "run not found"})
    calls = len(ai.calls)
    for headers, expected in ((omer, unknown), ({"X": "x"}, None)):
        responses = [
            table.get(headers),
            table.send("choices", {"turn": 1, "option": "A"}, headers),
            table.send("retry", {"turn": 1}, headers),
        ]
        for response in responses:
            if expected:
                assert answer(response) == expected
            else:
                assert response.status_code == 401
    assert len(ai.calls) == calls
    assert table.read()["failure"] == CAN_RETRY


def test_logout_and_login_while_the_ai_writes(table, ai, client):
    table.start()
    client.post("/api/logout", headers=table.headers)
    assert table.get().status_code == 401
    table.answer("")  # the writing went on
    token = login(client).json()["token"]
    table.headers = {"Authorization": f"Bearer {token}"}
    assert table.read()["status"] == "playing"
    assert ai.calls[0].cancelled is False


# Prefetch


@pytest.mark.parametrize("order", ["".join(p) for p in permutations("ABC")])
@pytest.mark.parametrize("option", "ABC")
def test_the_three_answers_in_each_order(table, ai, order, option):
    table.start()
    table.answer("")
    shown = table.read()
    assert sorted(ai.paths) == ["", "A", "B", "C"]
    for path in order:
        table.answer(path)
        assert table.read() == shown  # nothing says that a version is ready
    run = table.choose(1, option)
    assert situation(run) == f"Situation after {option}"
    # Only the turns after this one were started.
    assert sorted(ai.paths[4:]) == [option + next for next in "ABC"]


@pytest.mark.parametrize("option", "ABC")
def test_a_choice_before_its_turn_is_ready_waits_for_the_same_call(table, ai, option):
    table.start()
    table.answer("")
    table.read()
    others = [path for path in "ABC" if path != option]
    table.answer(others[0])  # ready first, and never shown
    assert table.choose(1, option)["status"] == "writing"
    assert [call.path for call in ai.calls if call.cancelled] == [others[1]]
    assert table.read()["status"] == "writing"
    assert len(ai.calls) == 4  # the same call, and no new one
    table.answer(option)
    assert situation(table.read()) == f"Situation after {option}"
    texts = "".join(text for _status, text in table.answers)
    for other in others:
        assert f"Situation after {other}" not in texts


def test_a_choice_cancels_the_other_two_and_frees_their_places(table, ai):
    table.start()
    table.answer("")
    table.read()
    assert app.state.writer._places._free == 9
    table.choose(1, "B")
    assert app.state.writer._places._free == 11
    assert {call.path for call in ai.calls if call.cancelled} == {"A", "C"}
    assert len(app.state.writer._tasks) == 1


@pytest.mark.parametrize("bad", ["A", "AB", "ABC"])
@pytest.mark.parametrize("retry_works", [True, False], ids=["retry works", "it fails"])
@pytest.mark.parametrize("option", "ABC")
def test_some_prepared_turns_fail(table, ai, bad, retry_works, option):
    table.start()
    table.answer("")
    shown = table.read()
    for path in "ABC":
        if path in bad:
            table.answer(path, AIError("unavailable"))
            table.answer(path, None if retry_works else bad_turn(path))
        else:
            table.answer(path)
    assert table.read() == shown  # no error before the choice
    calls = len(ai.calls)
    assert calls == 4 + len(bad)
    run = table.choose(1, option)
    if option in bad and not retry_works:
        assert (run["status"], run["failure"]) == ("failed", CAN_RETRY)
        assert (run["path"], run["turn"]) == (option, None)
        assert len(ai.calls) == calls
        # One new version, only for the chosen option.
        pressed = table.retry(2)
        assert answer(pressed)[1]["status"] == "writing"
        assert ai.paths[calls:] == [option]
        table.answer(option)
        run = table.read()
    assert situation(run) == f"Situation after {option}"
    assert run["failure"] is None


def test_the_automatic_retry_runs_while_the_player_chooses(table, ai):
    table.start()
    table.answer("")
    table.read()
    table.answer("A", bad_turn("A"))
    assert table.choose(1, "A")["status"] == "writing"
    assert ai.paths == ["", *"ABC", "A"]
    table.answer("A")
    assert situation(table.read()) == "Situation after A"


def test_nothing_is_prepared_for_a_player_who_is_gone(table, ai):
    ai.reply = good
    table.start()
    assert ai.paths == [""]  # Turn 1 is ready, but nobody asked for it
    table.read()
    assert len(ai.calls) == 4
    assert nothing_is_left()


def test_a_player_who_leaves_in_turn_1_costs_at_most_6_more_calls(table, ai):
    table.start()
    table.answer("")
    table.read()
    ai.reply = failing()
    for path in "ABC":
        table.answer(path, AIError("unavailable"))
    assert len(ai.calls) - 1 == 6
    assert nothing_is_left()


# Retry


def test_presses_are_counted_and_used_up(table, ai):
    ai.reply = failing()
    table.start()
    left = [table.read()["failure"]["retries_left"]]
    for press in range(1, 4):
        response = table.retry(1)
        assert response.status_code == 200
        assert len(ai.calls) == 2 + 2 * press
        left.append(table.read()["failure"]["retries_left"])
    assert left == [3, 2, 1, 0]
    run = table.read()
    assert run["failure"] == {"can_retry": False, "retries_left": 0}
    assert (run["path"], run["status"]) == ("", "failed")
    refused = table.retry(1)
    assert answer(refused) == (409, {"detail": "no retry is left for this turn"})
    assert len(ai.calls) == 8
    assert nothing_is_left()


def test_a_new_turn_has_new_presses_and_the_worst_run_makes_32_calls(table, ai):
    def fail_until_the_last_attempt(turn: int, path: str) -> dict:
        for press in range(1, 4):
            run = table.read()
            assert (run["status"], run["path"]) == ("failed", path)
            assert run["failure"]["retries_left"] == 4 - press
            if press == 3:
                ai.reply = lambda _call: None
            assert table.retry(turn).status_code == 200
        table.answer(path, AIError("empty"))
        ai.reply = failing()
        table.answer(path)
        return table.read()

    ai.reply = failing()
    table.start()
    run = fail_until_the_last_attempt(1, "")
    assert situation(run) == "Situation after nothing"
    assert table.choose(1, "C")["failure"] == CAN_RETRY
    run = fail_until_the_last_attempt(2, "C")
    assert run["meters"] == vars(meters_after("C"))
    table.choose(2, "B")
    fail_until_the_last_attempt(3, "CB")
    assert table.choose(3, "A")["status"] == "finished"
    assert len(ai.calls) == 32
    assert nothing_is_left()


def test_a_press_names_the_rules_but_asks_for_a_new_turn(table, ai):
    """The AI has just failed to correct its turn, so it does not get it again."""
    ai.reply = lambda call: bad_turn(call.path)
    table.start()
    table.retry(1)
    rejected = json.dumps(bad_turn(), ensure_ascii=False)
    assert [rejected in call.prompt for call in ai.calls] == [False, True] * 2
    assert "Write a new turn" in ai.calls[2].prompt
    assert "effects of B: worsens no meter" in ai.calls[2].prompt


def test_two_presses_at_the_same_moment(table, ai, client):
    ai.reply = failing()
    table.start()
    ai.reply = lambda _call: None
    url, body = f"/api/runs/{table.id}/retry", {"turn": 1}
    both = at_the_same_moment(
        lambda: client.post(url, json=body, headers=table.headers)
    )
    table.settle()
    assert sorted(r.status_code for r in both) == [200, 409]
    assert len(ai.calls) == 3
    table.answer("", AIError("timeout"))
    table.answer("", AIError("timeout"))
    assert table.read()["failure"]["retries_left"] == 2


def test_retry_while_the_ai_writes_and_when_nothing_failed(table, ai):
    table.start()
    detail = {"detail": "this turn is being written"}
    assert answer(table.retry(1)) == (409, detail)
    table.answer("")
    assert answer(table.retry(1))[0] == 409  # ready, but not read yet: not failed
    playing = table.read()
    for turn in (1, 2):
        assert table.retry(turn).status_code == 409
    assert table.read() == playing
    assert len(ai.calls) == 4


def test_a_late_press_for_an_earlier_turn(table, ai):
    table.start()
    table.answer("")
    table.read()
    ai.reply = failing()
    for path in "ABC":
        table.answer(path, AIError("unavailable"))
    table.choose(1, "A")
    calls = len(ai.calls)
    assert table.retry(1).status_code == table.retry(3).status_code == 409
    assert len(ai.calls) == calls


@pytest.mark.parametrize("turn", [0, 4, "1", 1.5, None])
def test_a_malformed_retry(table, ai, turn):
    table.start()
    assert table.retry(turn).status_code == 422


def test_retry_of_an_offline_and_an_unknown_run(client, dana, table):
    run = client.post("/api/runs", json={"story_id": STORY_ID}, headers=dana).json()
    table.id = run["id"]
    assert answer(table.retry(1)) == (409, {"detail": "this run is not live"})
    table.id = str(uuid4())
    assert answer(table.retry(1)) == (404, {"detail": "run not found"})


def test_an_error_that_a_retry_cannot_fix(table, ai):
    ai.reply = failing("key", status=401)
    table.start()
    run = table.read()
    assert (run["status"], run["failure"]["can_retry"]) == ("failed", False)
    detail = {"detail": "live mode is not available"}
    assert answer(table.retry(1)) == (409, detail)
    assert len(ai.calls) == 1


# Limits, and runs that end early


def test_at_most_12_calls_and_a_needed_turn_first(client, dana, ai):
    tables = [Table(client, dana, ai) for _ in range(5)]
    ai.reply = lambda call: None if call.path else good(call)
    for each in tables:
        each.start()
    for each in tables:
        each.read()
    # 15 drafts, 12 of them running. The three of the last player wait.
    assert (ai.running, ai.most) == (12, 12)
    assert len(app.state.writer._places._waiting) == 3
    # The last player chooses C: A and B leave the queue, and C is needed.
    assert tables[4].choose(1, "C")["status"] == "writing"
    late = Table(client, dana, ai)
    late.start()
    calls = len(ai.calls)
    first = ai.open()[0]

    async def give() -> None:
        first.future.set_result(live_turn(first.path))

    client.portal.call(give)
    late.settle()
    assert ai.paths[calls:] == ["C"]  # it waited longer than the new run
    assert ai.most == 12


def test_a_chosen_turn_passes_the_prepared_ones(client, dana, ai):
    tables = [Table(client, dana, ai) for _ in range(6)]
    ai.reply = lambda call: None if call.path else good(call)
    for each in tables:
        each.start()
    for each in tables:
        each.read()
    # Tables 5 and 6 wait with six drafts. The last one chooses.
    tables[5].choose(1, "B")
    calls = len(ai.calls)
    tables[0].choose(1, "A")  # cancels two running calls
    assert ai.paths[calls:] == ["B", "A"]
    assert "Take way B now" in ai.calls[calls].prompt


def test_a_dropped_run_stops_its_calls(table, ai, client, dana, monkeypatch):
    monkeypatch.setattr(store, "MAX_RUNS", 1)
    table.start()
    table.answer("")
    table.read()
    assert len(ai.open()) == 3
    body = {"story_id": STORY_ID}  # an offline run can drop a live one
    assert client.post("/api/runs", json=body, headers=dana).status_code == 201
    table.settle()
    assert ai.open() == [] and nothing_is_left()
    assert answer(table.get()) == (404, {"detail": "run not found"})
    assert table.retry(1).status_code == 404


def test_the_store_drops_the_oldest_live_run_only():
    dropped = []

    class Dropped:
        def __init__(self, name):
            self.name = name

        def drop(self):
            dropped.append(self.name)

    runs = RunStore()
    for name in range(store.MAX_RUNS + 2):
        runs.add(new_run(), Dropped(name))
    assert dropped == [0, 1]


def test_the_server_stops_while_12_calls_run(start_app, ai):
    with start_app() as client:
        dana = new_login(client)
        for _ in range(15):
            Table(client, dana, ai).start()
        writer = app.state.writer
        assert (ai.running, len(writer._tasks)) == (12, 15)
        start = time.monotonic()
    assert time.monotonic() - start < 1
    assert all(call.cancelled for call in ai.calls)
    assert (len(ai.calls), ai.running, ai.closed) == (12, 0, True)
    assert nothing_is_left()


def test_hanging_calls_hold_nothing(client, dana, ai):
    """20 live runs wait for an AI that never answers (ADR 0012)."""
    for _ in range(20):
        Table(client, dana, ai).start()
    assert (ai.running, len(app.state.writer._places._waiting)) == (12, 8)
    assert app.state.database_places._value == 15
    entries = app.state.runs._entries.values()
    assert not any(entry.lock.locked() for entry in entries)

    def offline() -> int:
        body = {"story_id": STORY_ID}
        return client.post("/api/runs", json=body, headers=dana).status_code

    def board() -> int:
        return client.get("/api/leaderboard", headers=dana).status_code

    def log_in() -> int:
        return login(client).status_code

    start = time.monotonic()
    codes = at_the_same_moment(*[offline] * 40, *[board] * 5, *[log_in] * 5)
    assert Counter(codes) == {201: 40, 200: 10}
    assert play(client, dana, "AAC")["result"]["score"] == 90
    assert time.monotonic() - start < 5  # the browser gives up after 15
    assert ai.running == 12


# Nothing reaches the browser or the log too early


KEYS = {
    "run": {
        *("id", "mode", "status", "story", "path", "meters", "turn", "result"),
        "failure",
    },
    "turn": {"number", "title", "mitre", "situation", "logs", "options"},
    "failure": {"can_retry", "retries_left"},
}


def play_with_everything(table: Table, ai: PretendAI) -> None:
    """Every status, with a failed turn and a rejected choice, up to Turn 3."""
    ai.reply = lambda _call: None
    table.start()
    table.read()
    table.answer("", bad_turn())
    table.answer("", bad_turn())
    table.read()
    table.retry(1)
    table.retry(1)
    table.answer("")
    table.read()
    table.answer("A", bad_turn("A"))
    table.answer("A", bad_turn("A"))
    table.answer("B")
    table.read()
    table.choose(1, "A")
    table.retry(2)
    table.answer("A")
    table.read()
    table.send("choices", {"turn": 1, "option": "B"})
    table.answer("AC")
    table.choose(2, "C")
    table.read()


def test_no_answer_before_the_last_choice_gives_anything_away(table, ai, caplog):
    caplog.set_level(logging.DEBUG)
    play_with_everything(table, ai)
    statuses = Counter()
    for status, text in table.answers:
        lower = text.lower()
        for secret in ("lesson", "effect", "sound", "draft", "prompt", KEY, KEY[9:]):
            assert secret not in lower, secret
        if status >= 400:
            assert json.loads(text).keys() == {"detail"}
            continue
        run = json.loads(text)
        statuses[run["status"]] += 1
        assert run.keys() == KEYS["run"]
        assert run["result"] is None
        if run["turn"]:
            assert run["turn"].keys() == KEYS["turn"]
            for shown in run["turn"]["options"]:
                assert shown.keys() == {"id", "text", "hint"}
            assert run["turn"]["title"] == f"Situation after {run['path'] or 'nothing'}"
        if run["failure"]:
            assert run["failure"].keys() == KEYS["failure"]
    assert statuses.keys() == {"writing", "failed", "playing"}
    for call in ai.calls:
        assert call.prompt not in caplog.text
    for secret in (KEY[9:], "Lesson of", "Take way", "is the sound decision", "slip "):
        assert secret not in caplog.text


def test_no_idea_of_the_code_reaches_an_answer_or_the_log(
    table, ai, monkeypatch, caplog
):
    """With the real lists, for a whole run up to the debrief."""
    caplog.set_level(logging.DEBUG)
    themes = []

    def pick():
        themes.append(pick_theme())
        return themes[-1]

    monkeypatch.setattr(routes, "pick_theme", pick)
    play_with_everything(table, ai)
    assert table.choose(3, "A")["status"] == "finished"
    [theme] = themes
    prompts = "\n".join(call.prompt for call in ai.calls)
    given = "\n".join(text for _status, text in table.answers)
    assert all(mistake.idea in prompts for mistake in theme.mistakes)
    for mistake in MISTAKE_LIST:
        for secret in (mistake.idea, f'"{mistake.family}"'):
            assert secret not in given
        assert mistake.idea not in caplog.text
    for limit in LIMITED.values():
        assert limit not in given + caplog.text


def test_the_prepared_turns_of_a_run_share_their_mistakes(table, ai, monkeypatch):
    theme = pick_theme()
    monkeypatch.setattr(routes, "pick_theme", lambda: theme)
    ai.reply = good
    table.start()
    table.read()
    table.choose(1, "B")
    table.choose(2, "C")
    assert len(ai.calls) == 7
    by_turn = {}
    for call in ai.calls:
        task = call.prompt[call.prompt.index("The ideas of the two mistakes") :]
        found = {m.family for m in theme.mistakes if m.idea in task}
        assert len(found) == 2
        assert by_turn.setdefault(len(call.path), found) == found
    assert len(by_turn[0] | by_turn[1] | by_turn[2]) == 6


def test_the_sound_letters_change_no_answer_and_no_log_line(
    table, ai, monkeypatch, caplog
):
    """Only the prompt knows them: with other letters, everything else is the same."""
    caplog.set_level(logging.DEBUG, logger="app")
    seen, prompts = [], []
    for sound in ("ABC", "BCA", "CAA"):
        theme = Theme(
            "a museum", "cloud storage", "T1530", "it is open", sound, MISTAKES
        )
        monkeypatch.setattr(routes, "pick_theme", lambda theme=theme: theme)
        ai.calls.clear()
        table.answers.clear()
        caplog.clear()
        play_with_everything(table, ai)
        answers = [text.replace(table.id, "ID") for _status, text in table.answers]
        log = [r.getMessage() for r in caplog.records if r.name.startswith("app")]
        seen.append((answers, log))
        prompts.append(ai.calls[0].prompt)
        assert f"Option {sound[0]} is the sound decision." in prompts[-1]
    assert seen[0] == seen[1] == seen[2]
    assert len(set(prompts)) == 3


@pytest.mark.parametrize(
    ("status", "body", "can_retry", "calls"),
    [
        (401, {}, False, 1),
        (402, {}, False, 1),
        (403, {"metadata": {"limit_source": "openrouter_key_limit"}}, False, 1),
        (404, {}, False, 1),
        (402, {"metadata": {"limit_source": "openrouter_in_flight_budget"}}, True, 2),
        (429, {}, True, 2),
        (500, {}, True, 2),
        (200, {}, True, 2),
    ],
)
def test_errors_of_the_real_client(
    database, monkeypatch, caplog, status, body, can_retry, calls
):
    """The real client with a pretend service that repeats the key and the prompt."""
    caplog.set_level(logging.DEBUG)
    asked = []

    def handler(request: httpx.Request) -> httpx.Response:
        asked.append(request)
        leak = f"{request.headers['Authorization']} {request.content.decode()}"
        error = body | {"message": leak}
        return httpx.Response(status, json={"error": error})

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(main, "load_settings", lambda: Settings(KEY, "maker/model"))
    monkeypatch.setattr(main, "AIClient", lambda s: AIClient(s, transport))
    with TestClient(app) as client:
        app.state.writer._sleep = Pauses()
        table = Table(client, new_login(client), None)
        table.start()
        while (run := table.read())["status"] == "writing":
            pass
        if not can_retry:
            assert table.retry(1).status_code == 409
    assert run["failure"] == {"can_retry": can_retry, "retries_left": 3}
    assert len(asked) == calls
    assert f"status {status}, model maker/model" in caplog.text
    everything = caplog.text + "".join(text for _status, text in table.answers)
    for secret in (KEY, KEY[9:30], "sound decision", "Bearer sk"):
        assert secret not in everything


def test_the_log_line_of_a_call_has_a_logger_that_shows_it():
    assert logging.getLogger("app.llm.client").isEnabledFor(logging.INFO)
    assert logging.getLogger().handlers


def test_a_rejected_retry_changes_nothing():
    async def test():
        run = LiveRun(Writer(PretendAI(), Pauses()), THEME)
        first = new_run()
        run.begin(first)
        before = dict(run.drafts)
        with pytest.raises(RetryRejected):
            run.retry(first, 1)
        assert run.drafts == before
        await run.writer.aclose()

    in_loop(test)
