"""The story map: its rules, its route, and the search for anything not played
(story-map spec).

The first part needs no server. The second uses a migrated database and real tokens.
"""

from collections.abc import Iterable, Iterator
from dataclasses import replace
from itertools import product
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from helpers import finished, new_login, play

from app.api.schemas import StoryMap
from app.api.story_map import story_map
from app.game import FinishedRun, Run, rank, score
from app.main import app
from app.stories import Story, load_stories

STORIES = load_stories()
LEAK, MAILBOX, CLINIC = STORIES
PATHS = ["".join(path) for path in product("ABC", repeat=3)]
EVERY_PATH = [(story, path) for story in STORIES for path in PATHS]


def played(id: str, path: str, **changes) -> FinishedRun:
    """A finished run of a real story."""
    story = STORIES[id]
    run = Run(uuid4(), 1, "offline", story.id, (story.turns[""],))
    for turn, option in enumerate(path, start=1):
        run = run.choose(turn, option)
        if not run.finished:
            run = run.with_turn(story.turns[run.path])
    points = score(run.meters)
    final = rank(points, story.money.get(path))
    result = FinishedRun(run.id, story.id, path, run.meters, final, points)
    return replace(result, **changes)


def progress(view: StoryMap) -> dict[str, tuple[list[str], list[tuple]]]:
    """By story: the paths of the situations, and path, score and rank of the endings."""
    return {
        story.id: (
            [situation.path for situation in story.situations],
            [(end.path, end.score, end.rank) for end in story.endings],
        )
        for story in view.stories
    }


NOTHING = {id: ([], []) for id in STORIES}


# The rules


def test_no_runs():
    view = story_map([], STORIES)
    assert view.model_dump() == {
        "stories": [
            {"id": story.id, "title": story.title, "situations": [], "endings": []}
            for story in STORIES.values()
        ]
    }


def test_two_runs_with_the_cap_of_lost_money():
    view = story_map([played(LEAK, "AAC"), played(MAILBOX, "BAA")], STORIES)
    assert progress(view) == {
        LEAK: (["A", "AA"], [("AAC", 90, "S")]),
        MAILBOX: (["B", "BA"], [("BAA", 74, "C")]),  # rank B without the cap
        CLINIC: ([], []),
    }


def test_two_endings_of_one_situation():
    view = story_map([played(LEAK, "ABB"), played(LEAK, "ABA")], STORIES)
    situations, endings = progress(view)[LEAK]
    assert situations == ["A", "AB"]
    assert [path for path, *_ in endings] == ["ABA", "ABB"]


def test_the_same_path_twice_is_one_ending():
    runs = [played(LEAK, "AAC"), played(LEAK, "AAC")]
    assert progress(story_map(runs, STORIES))[LEAK] == (["A", "AA"], [("AAC", 90, "S")])


@pytest.mark.parametrize("results", [((80, "A"), (90, "S")), ((90, "S"), (80, "A"))])
def test_the_newest_run_of_a_path_counts(results):
    runs = [played(LEAK, "AAC", score=points, rank=final) for points, final in results]
    [ending] = progress(story_map(runs, STORIES))[LEAK][1]
    assert ending == ("AAC", *results[-1])


@pytest.mark.parametrize("story_id", [None, "removed-story"])
def test_runs_that_are_not_on_the_map(story_id):
    view = story_map([played(LEAK, "AAC", story_id=story_id)], STORIES)
    assert progress(view) == NOTHING
    assert "removed-story" not in view.model_dump_json()


def test_a_removed_story_is_not_named():
    left = {id: story for id, story in STORIES.items() if id != LEAK}
    view = story_map([played(LEAK, "AAC"), played(MAILBOX, "BAB")], left)
    assert [story.id for story in view.stories] == [MAILBOX, CLINIC]
    assert [end.path for end in view.stories[0].endings] == ["BAB"]
    assert LEAK not in view.model_dump_json()


def test_changed_words_and_effects():
    """The words are those of the story now, and the score is the saved one."""
    run = played(LEAK, "AAC")
    story = STORIES[LEAK]
    turn = story.turns["AA"]
    option = turn.options[2]
    effects = option.effects.model_copy(update={"speed": -20})
    option = option.model_copy(update={"text": "New words", "effects": effects})
    options = (*turn.options[:2], option)
    turn = turn.model_copy(update={"title": "New", "options": options})
    turns = {**story.turns, "AA": turn}
    view = story_map([run], STORIES | {LEAK: replace(story, turns=turns)})
    [ending] = view.stories[0].endings
    assert (ending.option, ending.score, ending.rank) == ("New words", 90, "S")
    assert view.stories[0].situations[1].title == "New"


# The search. It compares sets of words, because two options of one story have the same.


def words_of(story: Story) -> set[str]:
    """Every text of the story file but its title."""
    found = {story.intro}
    for turn in story.turns.values():
        found |= {turn.title, turn.situation, *turn.logs}
        for option in turn.options:
            found |= {option.text, option.hint, option.lesson}
    return found


ALL_WORDS = set().union(*(words_of(story) for story in STORIES.values()))


def words_on(paths: Iterable[tuple[str, str]]) -> set[str]:
    """What a player of these paths may read on the map."""
    allowed = set()
    for story_id, path in paths:
        turns = STORIES[story_id].turns
        for length, letter in enumerate(path):
            turn = turns[path[:length]]
            allowed |= {turn.title} if length else set()
            allowed |= {option.text for option in turn.options if option.id == letter}
    return allowed


def texts_in(value: object) -> list[str]:
    """Every key and every text in a JSON answer."""
    if isinstance(value, dict):
        return [*value, *texts_in(list(value.values()))]
    if isinstance(value, list):
        return [text for item in value for text in texts_in(item)]
    return [value] if isinstance(value, str) else []


def words_in(answer: object) -> set[str]:
    """The words of the stories anywhere in the answer, also inside a longer text."""
    everything = "\n".join(texts_in(answer))
    return {words for words in ALL_WORDS if words in everything}


def check_the_whole_answer(answer: dict, paths: list[tuple[str, str]]) -> None:
    allowed = words_on(paths)
    assert words_in(answer) == {
        words for words in ALL_WORDS if any(words in text for text in allowed)
    }
    # Every other text is a key, an ID, a title of a story, a path or a rank.
    known = {"stories", "id", "title", "situations", "endings"}
    known |= {"path", "option", "score", "rank", *"SABC"}
    known |= {text for story in STORIES.values() for text in (story.id, story.title)}
    known |= {path[:length] for _, path in paths for length in (1, 2, 3)}
    assert set(texts_in(answer)) <= allowed | known


@pytest.mark.parametrize(("story_id", "path"), EVERY_PATH)
def test_one_path_gives_away_nothing_else(story_id, path):
    answer = story_map([played(story_id, path)], STORIES).model_dump(mode="json")
    check_the_whole_answer(answer, [(story_id, path)])


@pytest.mark.parametrize("count", [0, 2, 5, 20, 81])
def test_several_paths_give_away_nothing_else(count):
    paths = [EVERY_PATH[number * 31 % 81] for number in range(count)]  # 31: all stories
    runs = [played(*path) for path in paths]
    answer = story_map(runs, STORIES).model_dump(mode="json")
    check_the_whole_answer(answer, paths)
    assert sum(len(story["endings"]) for story in answer["stories"]) == count


@pytest.mark.parametrize("field", ["title", "option", "hint", "lesson", "log", "path"])
def test_the_search_finds_a_leak(field):
    turn = STORIES[LEAK].turns["B"]
    leak = {
        "title": turn.title,
        "option": turn.options[0].text,
        "hint": turn.options[0].hint,
        "lesson": turn.options[0].lesson,
        "log": f"see {turn.logs[0]}",
        "path": "BB",
    }[field]
    answer = story_map([played(LEAK, "AAC")], STORIES).model_dump(mode="json")
    answer["stories"][0]["situations"].append({"title": leak})
    with pytest.raises(AssertionError):
        check_the_whole_answer(answer, [(LEAK, "AAC")])


def test_words_that_two_paths_share():
    """B, A and C, C have an option with the same words. Nothing says that they do."""
    turns = STORIES[LEAK].turns
    assert turns["BA"].options[0].text == turns["CC"].options[0].text
    text = turns["BA"].options[0].text
    view = story_map([played(LEAK, "BAA")], STORIES)
    assert view.model_dump_json().count(text) == 1
    assert view.stories[0].endings[0].path == "BAA"


# The route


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


def read_map(client, headers) -> dict:
    response = client.get("/api/story-map", headers=headers)
    assert response.status_code == 200
    return response.json()


def test_the_answer_for_two_runs(client, dana):
    play(client, dana, "AAC")
    play(client, dana, "BAA", MAILBOX)
    leak, mailbox = STORIES[LEAK].turns, STORIES[MAILBOX].turns
    assert read_map(client, dana) == {
        "stories": [
            {
                "id": LEAK,
                "title": STORIES[LEAK].title,
                "situations": [
                    {
                        "path": "A",
                        "option": leak[""].options[0].text,
                        "title": leak["A"].title,
                    },
                    {
                        "path": "AA",
                        "option": leak["A"].options[0].text,
                        "title": leak["AA"].title,
                    },
                ],
                "endings": [
                    {
                        "path": "AAC",
                        "option": leak["AA"].options[2].text,
                        "score": 90,
                        "rank": "S",
                    }
                ],
            },
            {
                "id": MAILBOX,
                "title": STORIES[MAILBOX].title,
                "situations": [
                    {
                        "path": "B",
                        "option": mailbox[""].options[1].text,
                        "title": mailbox["B"].title,
                    },
                    {
                        "path": "BA",
                        "option": mailbox["B"].options[0].text,
                        "title": mailbox["BA"].title,
                    },
                ],
                "endings": [
                    {
                        "path": "BAA",
                        "option": mailbox["BA"].options[0].text,
                        "score": 74,
                        "rank": "C",
                    }
                ],
            },
            {
                "id": CLINIC,
                "title": STORIES[CLINIC].title,
                "situations": [],
                "endings": [],
            },
        ]
    }


def test_the_route_gives_away_nothing_else(client, dana):
    paths = []
    check_the_whole_answer(read_map(client, dana), paths)
    for story_id, path in [(LEAK, "AAC"), (CLINIC, "CAB"), (MAILBOX, "BAA")]:
        play(client, dana, path, story_id)
        paths.append((story_id, path))
        check_the_whole_answer(read_map(client, dana), paths)


def test_a_run_in_progress_is_not_on_the_map(client, dana):
    play(client, dana, "AA")
    check_the_whole_answer(read_map(client, dana), [])


def test_another_players_runs(client, dana, omer):
    for path in PATHS[:10]:
        play(client, dana, path)
    check_the_whole_answer(read_map(client, omer), [])
    assert len(read_map(client, dana)["stories"][0]["endings"]) == 10


def test_no_login(client, dana):
    play(client, dana, "AAC")
    for headers in ({}, {"Authorization": "Bearer wrong"}):
        response = client.get("/api/story-map", headers=headers)
        assert response.status_code == 401
        assert response.json() == {"detail": "not logged in"}


def test_a_live_run_and_a_removed_story_in_the_database(client, dana, database):
    finished(database, "Dana", 90, mode="live", story_id=None)
    finished(database, "Dana", 90, 1, story_id="removed-story")
    answer = read_map(client, dana)
    check_the_whole_answer(answer, [])
    assert "removed-story" not in str(answer)
    assert len(client.get("/api/runs", headers=dana).json()) == 2


def test_the_newest_record_counts(client, dana, database):
    finished(database, "Dana", 90, minutes=1)
    finished(database, "Dana", 80, minutes=0)
    [ending] = read_map(client, dana)["stories"][0]["endings"]
    assert (ending["score"], ending["rank"]) == (90, "S")
