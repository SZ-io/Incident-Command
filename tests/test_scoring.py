"""Meters, score and rank of the game spec."""

import pytest

from app.game import (
    START,
    Effects,
    Meters,
    Turn,
    apply_effects,
    rank,
    rank_note,
    score,
    validate_turn,
)


def effects(uptime: int, exposure: int, evidence: int, speed: int) -> Effects:
    return Effects(uptime=uptime, exposure=exposure, evidence=evidence, speed=speed)


def play(*choices: Effects) -> Meters:
    meters = START
    for choice in choices:
        meters = apply_effects(meters, choice)
    return meters


def test_start_meters():
    assert START == Meters(uptime=95, exposure=10, evidence=50, speed=50)


def test_applying_a_choice():
    after = apply_effects(START, effects(-10, -5, 0, 10))
    assert after == Meters(uptime=85, exposure=5, evidence=50, speed=60)


def test_original_meters_are_unchanged():
    before = Meters(95, 10, 50, 50)
    apply_effects(before, effects(-10, -5, 0, 10))
    assert before == Meters(95, 10, 50, 50)


def test_meter_at_its_limit():
    assert apply_effects(START, effects(20, 0, 0, 0)).uptime == 100


@pytest.mark.parametrize(
    ("level", "change", "expected"),
    [(90, 25, 100), (10, -25, 0), (75, 25, 100), (25, -25, 0)],
)
def test_every_meter_stays_within_0_and_100(level, change, expected):
    meters = Meters(level, level, level, level)
    after = apply_effects(meters, effects(change, change, change, change))
    assert after == Meters(expected, expected, expected, expected)


def test_limit_applies_after_each_choice():
    up = effects(20, 0, 0, -5)
    down = effects(-20, 0, 5, 0)
    last = effects(0, -5, 5, -5)
    # Uptime starts at 95, so +20 is mostly lost when it comes first.
    assert score(play(up, down, last)) == 69
    assert score(play(down, up, last)) == 73


@pytest.mark.parametrize(
    ("meters", "expected"),
    [
        (Meters(80, 20, 70, 70), 75),
        (Meters(62, 15, 80, 66), 73),  # average 73.25
        (Meters(80, 20, 70, 68), 75),  # average 74.5
        (Meters(80, 20, 70, 76), 77),  # average 76.5
        (Meters(0, 0, 0, 0), 25),  # no exposure is good
        (Meters(0, 100, 0, 0), 0),
        (Meters(100, 0, 100, 100), 100),
    ],
)
def test_score(meters, expected):
    assert score(meters) == expected


@pytest.mark.parametrize(
    ("points", "expected"),
    [
        (100, "S"),
        (90, "S"),
        (89, "A"),
        (75, "A"),
        (74, "B"),
        (60, "B"),
        (59, "C"),
        (0, "C"),
    ],
)
def test_rank_boundaries(points, expected):
    assert rank(points) == expected


@pytest.mark.parametrize(
    ("points", "money", "expected", "note"),
    [
        (90, "lost", "C", "Rank lowered from S to C because the money was lost."),
        (60, "lost", "C", "Rank lowered from B to C because the money was lost."),
        (59, "lost", "C", None),
        (90, "at_risk", "B", "Rank lowered from S to B because the money may be lost."),
        (75, "at_risk", "B", "Rank lowered from A to B because the money may be lost."),
        (74, "at_risk", "B", None),
        (59, "at_risk", "C", None),
        (90, None, "S", None),
    ],
)
def test_rank_cap_for_lost_money(points, money, expected, note):
    final = rank(points, money)
    assert (final, rank_note(points, final)) == (expected, note)


def test_rank_after_rounding():
    points = score(Meters(90, 10, 90, 88))  # average 89.5
    assert (points, rank(points)) == (90, "S")


def make_turn(number: int, **changes: tuple[int, int, int, int]) -> Turn:
    """A validated turn whose options A, B and C have the given changes."""
    meters = ("uptime", "exposure", "evidence", "speed")
    return validate_turn(
        {
            "turn": number,
            "title": "CI/CD token leak",
            "mitre": "T1530",
            "situation": "The attacker listed your S3 buckets.",
            "logs": ["[02:44:12] CRIT aws-iam: s3:ListBuckets from role/ci-runner-prod"]
            * 3,
            "options": [
                {
                    "id": id,
                    "text": f"Action {id}",
                    "hint": "stops the leak · releases stop",
                    "effects": dict(zip(meters, values, strict=True)),
                    "lesson": "Stops the leak, but pauses releases.",
                }
                for id, values in changes.items()
            ],
        },
        expected_turn=number,
    )


def play_path(path: str) -> tuple[Meters, int, str]:
    """Build the turns and play them, as a caller would."""
    turns = [
        make_turn(1, A=(-10, -20, 0, 10), B=(5, 10, 0, -5), C=(0, -5, 15, -15)),
        make_turn(2, A=(-10, -20, 0, 10), B=(5, 10, 0, -5), C=(0, -5, 15, -15)),
        make_turn(3, A=(-20, -10, 0, 15), B=(-5, -10, 15, 5), C=(5, 15, 0, -10)),
    ]
    meters = START
    for turn, choice in zip(turns, path, strict=True):
        chosen = next(option for option in turn.options if option.id == choice)
        meters = apply_effects(meters, chosen.effects)
    points = score(meters)
    return meters, points, rank(points)


def test_check_8_same_path_same_score():
    first = play_path("ACB")
    assert play_path("ACB") == first
    # The worked example in docs/how-it-works.md.
    assert first == (Meters(uptime=80, exposure=0, evidence=80, speed=50), 78, "A")
