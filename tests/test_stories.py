"""Offline story rules of the validation spec. Each test changes one valid story."""

import json
from itertools import permutations, product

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
    assert story.money == {}  # the field is optional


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


# Money


def test_money_of_a_path():
    money = {"BAA": "lost", "CCB": "at_risk"}
    story = parse_story("leak", json.dumps(make_story() | {"money": money}))
    assert story.money == money


@pytest.mark.parametrize(
    ("money", "where"),
    [
        ({"BA": "lost"}, 'leak.money["BA"]'),
        ({"BAD": "lost"}, 'leak.money["BAD"]'),
        ({"BAA": "gone"}, 'leak.money["BAA"]'),
        ({"BAA": ["lost"]}, 'leak.money["BAA"]'),
        ({"BAA": None}, 'leak.money["BAA"]'),
        (["BAA"], "leak.money"),
        (None, "leak.money"),
    ],
)
def test_bad_money(money, where):
    assert rejected(make_story() | {"money": money}) == [("story_format", where)]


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


# From section 5 of each story's design.
RESULTS = {
    "cicd-token-leak": """
        AAA 74 B  AAB 83 A  AAC 90 S  ABA 76 A  ABB 58 C  ABC 66 B  ACA 80 A  ACB 79 A  ACC 66 B
        BAA 68 B  BAB 58 C  BAC 69 B  BBA 59 C  BBB 65 B  BBC 70 B  BCA 70 B  BCB 75 A  BCC 66 B
        CAA 75 A  CAB 59 C  CAC 63 B  CBA 90 S  CBB 73 B  CBC 85 A  CCA 74 B  CCB 75 A  CCC 59 C
    """,
    "mailbox-takeover": """
        AAA 59 C  AAB 71 B  AAC 66 B  ABA 70 B  ABB 53 C  ABC 65 B  ACA 69 C  ACB 78 A  ACC 84 A
        BAA 74 C  BAB 90 S  BAC 80 A  BBA 79 A  BBB 70 B  BBC 59 C  BCA 68 C  BCB 69 C  BCC 78 A
        CAA 70 B  CAB 73 B  CAC 79 A  CBA 90 S  CBB 74 B  CBC 80 A  CCA 58 C  CCB 75 B  CCC 64 B
    """,
    "ransomware-clinic": """
        AAA 56 C  AAB 50 C  AAC 68 B  ABA 84 A  ABB 73 B  ABC 79 A  ACA 59 C  ACB 78 A  ACC 64 C
        BAA 68 B  BAB 79 A  BAC 59 C  BBA 79 C  BBB 66 C  BBC 64 C  BCA 90 S  BCB 74 B  BCC 74 B
        CAA 74 C  CAB 90 S  CAC 73 B  CBA 69 C  CBB 64 B  CBC 81 A  CCA 83 A  CCB 68 B  CCC 70 B
    """,
}
STORED = load_stories()


@pytest.fixture(params=STORED)
def stored(request):
    """Each stored story in turn."""
    return STORED[request.param]


def final_score(story, path: str) -> int:
    meters = START
    for i, choice in enumerate(path):
        chosen = story.turns[path[:i]].options["ABC".index(choice)]
        meters = apply_effects(meters, chosen.effects)
    return score(meters)


def final_rank(story, path: str) -> str:
    return rank(final_score(story, path), story.money.get(path))


def test_score_and_rank_of_all_27_paths(stored):
    assert stored.id in RESULTS, "add the 27 results of this story"
    words = RESULTS[stored.id].split()
    expected = {
        path: (int(points), letter)
        for path, points, letter in zip(*[iter(words)] * 3, strict=True)
    }
    assert len(expected) == 27
    assert {
        path: (final_score(stored, path), final_rank(stored, path)) for path in expected
    } == expected


def test_the_same_letter_three_times_never_gives_more_than_b(stored):
    assert {final_rank(stored, letter * 3) for letter in "ABC"} <= {"B", "C"}


# Paths of ransomware-clinic that do serious harm without losing money: the patients
# were knowingly not told, the program came back or locked more, or a good copy was lost.
HARM = ["BCB", "BCC", "CAC", "ABB", "ACA", "BAC", "CBB", "AAB", "CCB"]


@pytest.mark.parametrize("path", HARM)
def test_serious_harm_without_lost_money_never_gives_more_than_b(path):
    story = STORED["ransomware-clinic"]
    assert path not in story.money  # so only the effects keep the rank down
    assert final_rank(story, path) in {"B", "C"}


def gains(option) -> tuple[int, ...]:
    """The changes of an option, higher is better."""
    effects = option.effects
    return effects.uptime, -effects.exposure, effects.evidence, effects.speed


def clearly_better(turn) -> list[str]:
    """Pairs such as "AB": A is at least as good as B on all four meters."""
    return [
        first.id + second.id
        for first, second in permutations(turn.options, 2)
        if all(a >= b for a, b in zip(gains(first), gains(second), strict=True))
    ]


def test_no_option_is_clearly_better_than_another(stored):
    found = {path: clearly_better(turn) for path, turn in stored.turns.items()}
    assert found == {path: [] for path in PATHS}


def test_a_clearly_better_option_is_found():
    turn = make_turn()
    turn["options"][0] = option("A", "Revoke the role", 5, 10, 0, 0)
    turn["options"][1] = option("B", "Rotate the key", 5, 10, 0, -10)
    assert clearly_better(validate_turn(turn, 2)) == ["AB"]


def test_every_stored_story_has_an_s_and_a_c_path():
    for story in load_stories().values():
        ranks = {final_rank(story, "".join(path)) for path in product("ABC", repeat=3)}
        assert {"S", "C"} <= ranks, f"{story.id} only reaches {sorted(ranks)}"
