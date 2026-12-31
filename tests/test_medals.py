"""The medal rules (profile spec). Pure: no database and no server."""

from itertools import product
from uuid import UUID, uuid4

import pytest

from app.game import (
    CASEBOOK_STORIES,
    MEDALS,
    FinishedRun,
    Meters,
    Run,
    rank,
    score,
    standings,
)
from app.stories import Story, load_stories

STORIES = load_stories()
STORY = STORIES["cicd-token-leak"]
PATHS = ["".join(path) for path in product("ABC", repeat=3)]


def make_run(path: str = "AAA", points: int = 70, **changes) -> FinishedRun:
    """A run that earns only First response, unless `changes` say otherwise."""
    meters = {"uptime": 50, "exposure": 50, "evidence": 50, "speed": 50}
    meters |= {name: changes.pop(name) for name in meters if name in changes}
    values = {
        "id": uuid4(),
        "story_id": "story",
        "path": path,
        "meters": Meters(**meters),
        "rank": rank(points),
        "score": points,
    }
    return FinishedRun(**(values | changes))


def played(path: str, story: Story = STORY) -> FinishedRun:
    """A finished run of a real story."""
    run = Run(uuid4(), 1, "offline", story.id, (story.turns[""],))
    for turn, option in enumerate(path, start=1):
        run = run.choose(turn, option)
        if not run.finished:
            run = run.with_turn(story.turns[run.path])
    points = score(run.meters)
    final = rank(points, story.money.get(path))
    return FinishedRun(run.id, story.id, path, run.meters, final, points)


def earned(*runs: FinishedRun) -> set[str]:
    return {id for id, standing in standings(runs).items() if standing.run_id}


def test_medals_have_their_own_ids_and_a_secret_id_gives_nothing_away():
    assert [medal.name for medal in MEDALS] == [
        "First response",
        "Good call",
        "Perfect command",
        "Always online",
        "Evidence keeper",
        "Locked down",
        "Rapid response",
        "Explorer",
        "Casebook",
        "You're fired",
    ]
    assert len({medal.id for medal in MEDALS}) == len(MEDALS)
    assert [medal.id for medal in MEDALS if medal.secret] == ["secret"]


def test_no_run_earns_nothing():
    assert earned() == set()
    assert {standing.done for standing in standings([]).values()} == {0}


@pytest.mark.parametrize(
    ("points", "medals"),
    [
        (90, {"good", "perfect"}),
        (89, {"good"}),
        (75, {"good"}),
        (74, set()),
        (60, set()),
        (59, {"secret"}),
        (0, {"secret"}),
    ],
)
def test_ranks(points, medals):
    assert earned(make_run(points=points)) == {"first"} | medals


@pytest.mark.parametrize(
    ("meter", "value", "medal"),
    [
        ("uptime", 94, None),
        ("uptime", 95, "uptime"),
        ("evidence", 94, None),
        ("evidence", 95, "evidence"),
        ("exposure", 1, None),
        ("exposure", 0, "locked"),
        ("speed", 89, None),
        ("speed", 90, "speed"),
    ],
)
def test_meter_borders(meter, value, medal):
    assert earned(make_run(**{meter: value})) == {"first", medal} - {None}


def test_several_medals_in_one_run_of_the_real_story():
    run = played("AAC")
    assert run.meters == Meters(uptime=95, exposure=0, evidence=95, speed=70)
    assert earned(run) == {"first", "good", "perfect", "uptime", "evidence", "locked"}


@pytest.mark.parametrize("story", STORIES.values(), ids=STORIES)
def test_every_medal_but_casebook_can_be_earned_in_each_stored_story(story):
    assert earned(*(played(path, story) for path in PATHS)) == {
        medal.id for medal in MEDALS
    } - {"stories"}


def test_explorer_is_earned_by_the_tenth_path():
    runs = [make_run(path) for path in PATHS[:11]]
    nine, ten, eleven = (standings(runs[:n])["explorer"] for n in (9, 10, 11))
    assert (nine.done, nine.run_id) == (9, None)
    assert (ten.done, ten.run_id) == (10, runs[9].id)
    assert eleven == ten


def test_explorer_counts_a_repeated_path_once():
    runs = [make_run(path) for path in [*PATHS[:9], PATHS[0]]]
    assert standings(runs)["explorer"].done == 9


def test_explorer_counts_the_same_letters_in_two_stories_twice():
    # A story that no longer exists is only another ID here, so it counts as well.
    runs = [make_run("AAC", story_id=story) for story in ("one", "removed")]
    assert standings(runs)["explorer"].done == 2


def test_the_stories_of_casebook_are_stored():
    assert len(set(CASEBOOK_STORIES)) == 3
    assert set(CASEBOOK_STORIES) <= set(STORIES)


def test_casebook_is_earned_by_the_third_story():
    runs = [make_run(story_id=story) for story in CASEBOOK_STORIES]
    runs.append(make_run(story_id="fourth-story"))  # added later: changes nothing
    two, three, four = (standings(runs[:n])["stories"] for n in (2, 3, 4))
    assert (two.done, two.run_id) == (2, None)
    assert (three.done, three.run_id) == (3, runs[2].id)
    assert four == three


@pytest.mark.parametrize(
    "third",
    [
        make_run("ABB", story_id=CASEBOOK_STORIES[0]),
        make_run(story_id=None),
        make_run(story_id="unknown-story"),
    ],
    ids=["repeated story", "live run", "unknown story"],
)
def test_runs_that_do_not_count_for_casebook(third):
    runs = [make_run(story_id=story) for story in CASEBOOK_STORIES[:2]]
    standing = standings([*runs, third])["stories"]
    assert (standing.done, standing.run_id) == (2, None)


def test_live_run_counts_for_every_medal_except_explorer_and_casebook():
    result = standings([make_run(points=90, story_id=None)])
    assert result["explorer"].done == 0
    assert result["stories"].done == 0
    assert result["good"].run_id
    assert result["perfect"].run_id


def test_the_first_run_earns_a_medal_and_later_ones_change_nothing():
    first, second, third = UUID(int=3), UUID(int=1), UUID(int=2)
    runs = [
        make_run(id=first),
        make_run(id=second, points=90),
        make_run(id=third, points=90),
    ]
    result = standings(runs)
    assert result["first"].run_id == first
    assert result["perfect"].run_id == second
    assert result["perfect"].done == 1
