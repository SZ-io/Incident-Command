"""Meters, score and rank (game spec). The same for live and offline runs."""

from dataclasses import dataclass

from .turn import Effects


@dataclass(frozen=True)
class Meters:
    uptime: int
    exposure: int  # lower is better; reversed only inside score()
    evidence: int
    speed: int


RANKS = "SABC"  # best first
# The best rank of a path on which money is lost, or may be lost.
RANK_CAPS = {"lost": "C", "at_risk": "B"}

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


def rank(score: int, money: str | None = None) -> str:
    """The rank for a rounded score, capped if the path loses money or may lose it.

    `money` is a key of RANK_CAPS, or None.
    """
    if score >= 90:
        earned = "S"
    elif score >= 75:
        earned = "A"
    elif score >= 60:
        earned = "B"
    else:
        earned = "C"
    return max(earned, RANK_CAPS[money], key=RANKS.index) if money else earned


def rank_note(score: int, final: str) -> str | None:
    """Why the final rank is lower than the score's own rank, or None if it is not.

    Each cap is another rank, so the final rank is enough to know the reason.
    """
    earned = rank(score)
    if final == earned:
        return None
    lost = "was" if final == RANK_CAPS["lost"] else "may be"
    return f"Rank lowered from {earned} to {final} because the money {lost} lost."
