"""The points of a run (store spec). Pure: no database and no server."""

from itertools import permutations
from uuid import uuid4

import pytest

from app.game import FinishedRun, Meters, rank, run_points


def make_run(score: int, path: str = "AAC", story_id: str | None = "story"):
    meters = Meters(uptime=50, exposure=50, evidence=50, speed=50)
    return FinishedRun(uuid4(), story_id, path, meters, rank(score), score)


def points(*runs: FinishedRun) -> list[int]:
    earned = run_points(runs)
    return [earned[run.id] for run in runs]


@pytest.mark.parametrize(
    ("scores", "expected"),
    [
        ([], []),
        ([0], [0]),
        ([90, 90], [90, 0]),  # the same path twice
        ([89, 90], [89, 1]),
        ([58, 83, 70, 90], [58, 25, 0, 7]),
    ],
)
def test_one_story_pays_only_what_beats_the_best_score(scores, expected):
    assert points(*map(make_run, scores)) == expected


def test_equal_score_on_another_path_pays_nothing():
    assert points(make_run(90, "AAC"), make_run(90, "CBA")) == [90, 0]


def test_each_story_has_its_own_best_score():
    runs = [
        make_run(90),
        make_run(60, story_id="other"),
        make_run(70, story_id="other"),
    ]
    assert points(*runs) == [90, 60, 10]


def test_every_live_run_pays_its_score():
    runs = [make_run(70, story_id=None), make_run(65, story_id=None), make_run(40)]
    assert points(*runs) == [70, 65, 40]


def test_the_total_does_not_depend_on_the_order():
    runs = [make_run(score) for score in (58, 83, 70, 90)]
    runs.append(make_run(30, story_id=None))
    assert {sum(points(*order)) for order in permutations(runs)} == {120}
