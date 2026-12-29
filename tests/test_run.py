"""The three-turn run of the game spec, without the API."""

from uuid import uuid4

import pytest

from app.game import START, ChoiceRejected, Meters, Run
from app.stories import load_stories

STORY = load_stories()["cicd-token-leak"]


def play(path: str) -> Run:
    """The run after these choices, with its next turn added as the API does."""
    run = Run(uuid4(), 1, "offline", STORY.id, (STORY.turns[""],))
    for number, option in enumerate(path, start=1):
        run = run.choose(number, option)
        if not run.finished:
            run = run.with_turn(STORY.turns[run.path])
    return run


def test_new_run_starts_at_the_starting_meters():
    run = play("")
    assert (run.path, run.meters, run.finished) == ("", START, False)


@pytest.mark.parametrize(
    ("path", "meters"),
    [
        ("A", Meters(90, 20, 70, 60)),
        ("AA", Meters(80, 5, 75, 80)),
        ("AAC", Meters(95, 0, 95, 70)),
    ],
)
def test_meters_after_each_choice(path, meters):
    run = play(path)
    assert (run.path, run.meters) == (path, meters)


def test_run_finishes_after_three_choices():
    assert not play("AA").finished
    finished = play("AAC")
    assert finished.finished
    assert finished.turns == (STORY.turns[""], STORY.turns["A"], STORY.turns["AA"])


def test_choose_returns_a_new_run():
    run = play("")
    assert run.choose(1, "A") != run
    assert run == Run(run.id, 1, "offline", STORY.id, (STORY.turns[""],), "", START)


@pytest.mark.parametrize(
    ("path", "turn", "option"),
    [
        ("", 1, "D"),
        ("", 1, "a"),
        ("", 1, ""),
        ("", 1, "AB"),
        ("", 0, "A"),
        ("", 2, "A"),  # a later turn
        ("A", 1, "A"),  # the same choice again
        ("A", 1, "B"),  # an earlier turn
        ("AAC", 3, "C"),  # after the end
        ("AAC", 4, "A"),
    ],
)
def test_rejected_choice_leaves_the_run_unchanged(path, turn, option):
    run = play(path)
    before = (run.turns, run.path, run.meters)
    with pytest.raises(ChoiceRejected):
        run.choose(turn, option)
    assert (run.turns, run.path, run.meters) == before


def test_choice_before_the_next_turn_is_added():
    run = play("").choose(1, "A")
    with pytest.raises(ChoiceRejected, match="turn 2 is not ready"):
        run.choose(2, "A")
