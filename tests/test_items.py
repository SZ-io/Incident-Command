"""The items of the store and the rules of the two secrets (store spec). Pure."""

from uuid import uuid4

import pytest

from app.api.pictures import PICTURES
from app.db import UPLOAD
from app.game import (
    CASEBOOK_STORIES,
    ITEMS,
    LEGEND_MEDALS,
    MEDALS,
    SECRETS,
    FinishedRun,
    Medal,
    Meters,
    medals,
    rank,
    unlocks,
)

PICTURE, FRAME = "secret-picture", "secret-frame"
NINE_PATHS = [a + b + c for a in "ABC" for b in "ABC" for c in "A"]


def make_run(path="AAA", score=70, story_id="story", **meters) -> FinishedRun:
    """Rank B and no medal but First response, unless the arguments say otherwise."""
    values = {"uptime": 50, "exposure": 50, "evidence": 50, "speed": 50} | meters
    return FinishedRun(uuid4(), story_id, path, Meters(**values), rank(score), score)


def fired(path: str, story_id: str | None = "story") -> FinishedRun:
    return make_run(path, 50, story_id)


def test_items_and_prices_of_the_spec():
    def list_of(kind: str) -> list[tuple[str, int]]:
        return [(item.name, item.price) for item in ITEMS if item.kind == kind]

    assert list_of("picture") == [
        ("Night coffee", 20),
        ("Terminal", 30),
        ("Bug", 40),
        ("Phishing", 40),
        ("Stolen key", 60),
        ("Firewall", 60),
        ("Siren", 80),
        ("Radar", 90),
        ("Shield", 120),
        ("Malware", 120),
        ("Server on fire", 200),
        ("Rubber duck", 250),
    ]
    assert list_of("frame") == [
        ("Neon frame", 50),
        ("Gold frame", 150),
        ("Red alert frame", 100),
        ("Glitch frame", 200),
    ]
    assert len(ITEMS) == 16
    assert all(item.price > 0 for item in ITEMS)


def test_every_id_is_used_once_and_fits_the_database():
    ids = [thing.id for thing in (*ITEMS, *SECRETS)]
    ids += [id for id, _name in PICTURES] + [UPLOAD, "hidden"]
    assert len(set(ids)) == len(ids)
    assert all(len(id) <= 32 for id in ids)


def test_the_id_of_a_secret_says_only_its_kind():
    assert [(s.id, s.kind) for s in SECRETS] == [(PICTURE, "picture"), (FRAME, "frame")]


def test_no_runs_unlock_nothing():
    assert unlocks([]) == {}


def test_third_different_path_with_rank_c_unlocks_the_picture():
    runs = [fired("ABB"), fired("BAB"), fired("CCC"), fired("CCB")]
    assert unlocks(runs[:2]) == {}
    assert unlocks(runs[:3]) == unlocks(runs) == {PICTURE: runs[2].id}


@pytest.mark.parametrize(
    "runs",
    [
        [fired("ABB"), fired("ABB"), fired("ABB")],
        [fired("ABB"), fired("BAB"), make_run("CCC", 60)],
    ],
    ids=["repeated path", "rank B"],
)
def test_runs_that_do_not_unlock_the_picture(runs):
    assert unlocks(runs) == {}


def test_live_runs_and_two_stories_count_as_different():
    live = [fired("ABB"), fired("ABB", None), fired("ABB", None)]
    assert unlocks(live) == {PICTURE: live[2].id}
    stories = [fired("ABB"), fired("ABB", "other"), fired("BAB")]
    assert unlocks(stories) == {PICTURE: stories[2].id}


def eight_medals() -> list[FinishedRun]:
    """Every medal but Rapid response."""
    best = make_run("CCC", 90, uptime=95, exposure=0, evidence=95)
    return [best, fired("CCB"), *map(make_run, NINE_PATHS)]


def test_the_ninth_medal_unlocks_the_frame():
    runs = [*eight_medals(), make_run(speed=89), make_run(speed=90), make_run()]
    assert unlocks(runs[:-2]) == {}
    assert unlocks(runs[:-1]) == unlocks(runs) == {FRAME: runs[-2].id}


def test_a_new_medal_changes_nothing(monkeypatch):
    assert LEGEND_MEDALS == tuple(m.id for m in MEDALS if m.id != "stories")
    never = Medal("new", "New", "Never", lambda run: False)
    monkeypatch.setattr(medals, "MEDALS", (*MEDALS, never))
    runs = [*eight_medals(), make_run(speed=90)]
    assert "new" in medals.standings(runs)
    assert unlocks(runs) == {FRAME: runs[-1].id}


def test_casebook_does_not_count_for_the_frame():
    runs = eight_medals()
    runs += [make_run(story_id=story) for story in CASEBOOK_STORIES]
    assert medals.standings(runs)["stories"].run_id  # nine medals, but not the nine
    assert unlocks(runs) == {}
    # The other direction: test_the_ninth_medal_unlocks_the_frame has no Casebook.
    without = [*eight_medals(), make_run(speed=90)]
    assert medals.standings(without)["stories"].run_id is None
    assert unlocks(without) == {FRAME: without[-1].id}


def test_one_run_can_unlock_both():
    best = make_run("CCC", 90, uptime=95, exposure=0, evidence=95)
    runs = [best, *map(make_run, NINE_PATHS), fired("CCB", None), fired("CCA", None)]
    runs.append(make_run("CAB", 50, speed=90))
    assert unlocks(runs) == {PICTURE: runs[-1].id, FRAME: runs[-1].id}
