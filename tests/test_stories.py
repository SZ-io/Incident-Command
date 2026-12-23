"""Offline story rules of the validation spec. Each test changes one valid story."""

import json
from itertools import product

import pytest
from helpers import make_turn, option

from app.game import START, apply_effects, rank, score, validate_turn
from app.stories import StoryRejected, load_stories, parse_story

PATHS = ["", "A", "B", "C", "AA", "AB", "AC", "BA", "BB", "BC", "CA", "CB", "CC"]


def make_story() -> dict:
    return {
        "title": "CI/CD token leak",
        "intro": "A build pipeline is behaving strangely at 2 a.m.",
        "turns": {path: make_turn("turn", len(path) + 1) for path in PATHS},
    }


def rejected(story: object) -> list[tuple[str, str]]:
    """The rule and path of every problem. Fails if the story is accepted."""
    with pytest.raises(StoryRejected) as caught:
        parse_story("leak", json.dumps(story))
    return [(error.rule, error.path) for error in caught.value.errors]


def test_valid_story_is_unchanged():
    data = make_story()
    for path in PATHS:  # so that a mixed-up branch is noticed
        data["turns"][path]["title"] = f"Branch {path}"
    story = parse_story("leak", json.dumps(data))
    assert (story.id, story.title, story.intro) == (
        "leak",
        data["title"],
        data["intro"],
    )
    assert story.turns == {
        path: validate_turn(turn, len(path) + 1) for path, turn in data["turns"].items()
    }


def test_story_cannot_be_changed():
    story = parse_story("leak", json.dumps(make_story()))
    with pytest.raises(AttributeError):
        story.title = "Other"
    with pytest.raises(TypeError):
        story.turns["A"] = story.turns["B"]


# Story details


def test_missing_title():
    story = make_story()
    del story["title"]
    assert rejected(story) == [("story_format", "leak.title")]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("intro", "   "),
        ("title", 5),
        ("start", {"uptime": 95, "exposure": 10, "evidence": 50, "speed": 50}),
        ("turns", []),
    ],
)
def test_bad_field(field, value):
    assert rejected(make_story() | {field: value}) == [
        ("story_format", f"leak.{field}")
    ]


def test_story_is_not_an_object():
    assert rejected([]) == [("story_format", "leak")]


def test_broken_json():
    with pytest.raises(StoryRejected, match=r"story_format \(leak\): invalid JSON"):
        parse_story("leak", '{"title": ')


# Branches and turns


@pytest.mark.parametrize("path", PATHS)
def test_missing_branch(path):
    story = make_story()
    del story["turns"][path]
    assert rejected(story) == [("story_tree", f'leak.turns["{path}"]')]


def test_unexpected_branch():
    story = make_story()
    story["turns"]["ABC"] = make_turn("turn", 3)
    assert rejected(story) == [("story_tree", 'leak.turns["ABC"]')]


def test_wrong_turn_number():
    story = make_story()
    story["turns"]["B"]["turn"] = 3
    assert rejected(story) == [("turn_number", 'leak.turns["B"].turn')]


def test_turn_is_not_an_object():
    story = make_story()
    story["turns"]["A"] = "text"
    assert rejected(story) == [("turn_format", 'leak.turns["A"]')]


def test_several_problems():
    story = make_story()
    del story["title"]
    del story["turns"]["CB"]
    # Option B of this turn improves every meter.
    story["turns"]["AC"]["options"][1] = option("B", "Rotate the key", 10, -10, 5, 5)
    with pytest.raises(StoryRejected) as caught:
        parse_story("leak", json.dumps(story))
    assert str(caught.value).splitlines() == [
        "story_format (leak.title): must be text, not blank",
        (
            'trade_off (leak.turns["AC"].options.B): '
            "worsens no meter; it must worsen at least one"
        ),
        'story_tree (leak.turns["CB"]): is missing',
    ]


# Loading a folder


def write(folder, id: str, story: dict) -> None:
    (folder / f"{id}.json").write_text(json.dumps(story), encoding="utf-8")


def test_ids_come_from_file_names(tmp_path):
    write(tmp_path, "token-leak", make_story())
    write(tmp_path, "ransomware", make_story())
    stories = load_stories(tmp_path)
    assert {id: story.id for id, story in stories.items()} == {
        "ransomware": "ransomware",
        "token-leak": "token-leak",
    }


def test_problems_of_all_bad_stories_are_reported(tmp_path):
    write(tmp_path, "good", make_story())
    write(tmp_path, "no-intro", make_story() | {"intro": ""})
    (tmp_path / "broken.json").write_text("{", encoding="utf-8")
    with pytest.raises(StoryRejected) as caught:
        load_stories(tmp_path)
    assert [error.path for error in caught.value.errors] == ["broken", "no-intro.intro"]


# Stored stories


def test_check_12_every_stored_story_loads():
    assert load_stories()  # raises if any story is bad; an empty folder also fails


def final_rank(story, path: str) -> str:
    meters = START
    for i, choice in enumerate(path):
        chosen = story.turns[path[:i]].options["ABC".index(choice)]
        meters = apply_effects(meters, chosen.effects)
    return rank(score(meters))


def test_every_stored_story_has_an_s_and_a_c_path():
    for story in load_stories().values():
        ranks = {final_rank(story, "".join(path)) for path in product("ABC", repeat=3)}
        assert {"S", "C"} <= ranks, f"{story.id} only reaches {sorted(ranks)}"
