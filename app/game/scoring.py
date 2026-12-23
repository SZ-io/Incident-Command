"""Meters, score and rank (game spec). The same for live and offline runs."""

from dataclasses import dataclass

from .turn import Effects


@dataclass(frozen=True)
class Meters:
    uptime: int
    exposure: int  # lower is better; reversed only inside score()
    evidence: int
    speed: int


START = Meters(uptime=95, exposure=10, evidence=50, speed=50)


def apply_effects(meters: Meters, effects: Effects) -> Meters:
    """The meters after one choice, each kept within 0-100."""
    return Meters(
        uptime=limit(meters.uptime + effects.uptime),
        exposure=limit(meters.exposure + effects.exposure),
        evidence=limit(meters.evidence + effects.evidence),
        speed=limit(meters.speed + effects.speed),
    )


def limit(value: int) -> int:
    return max(0, min(100, value))


def score(meters: Meters) -> int:
    """The equal-weight average, with exposure in reverse."""
    total = meters.uptime + (100 - meters.exposure) + meters.evidence + meters.speed
    # Rounds halves up. round() would turn 74.5 into 74.
    return (total + 2) // 4


def rank(score: int) -> str:
    """The rank for a rounded score."""
    if score >= 90:
        return "S"
    if score >= 75:
        return "A"
    if score >= 60:
        return "B"
    return "C"
