"""Medals (profile spec). Worked out from a user's finished runs, never stored."""

from collections.abc import Callable, Hashable, Iterable
from dataclasses import dataclass
from uuid import UUID

from .scoring import Meters


@dataclass(frozen=True)
class FinishedRun:
    """What the rules of medals, points and secrets know about a run."""

    id: UUID
    story_id: str | None  # None for a live run
    path: str
    meters: Meters
    rank: str
    score: int


@dataclass(frozen=True)
class Medal:
    id: str  # also the name of its drawing
    name: str
    rule: str
    # Something false if the run does not count. Runs with equal values count once.
    counts: Callable[[FinishedRun], Hashable]
    goal: int = 1  # how many different values earn the medal
    secret: bool = False


@dataclass(frozen=True)
class Standing:
    done: int  # at most the medal's goal
    run_id: UUID | None  # the run that earned the medal, or None


# Written out on purpose: a story added later must not change the rule of Casebook.
CASEBOOK_STORIES = ("cicd-token-leak", "mailbox-takeover", "ransomware-clinic")

# In the order of the profile page. A new medal is one entry here, and its drawing.
MEDALS = (
    Medal("first", "First response", "Finish your first run", lambda run: True),
    Medal(
        "good",
        "Good call",
        "Finish with rank A or S",
        lambda run: run.rank in ("A", "S"),
    ),
    Medal(
        "perfect", "Perfect command", "Finish with rank S", lambda run: run.rank == "S"
    ),
    Medal(
        "uptime",
        "Always online",
        "End with uptime 95 or more",
        lambda run: run.meters.uptime >= 95,
    ),
    Medal(
        "evidence",
        "Evidence keeper",
        "End with evidence 95 or more",
        lambda run: run.meters.evidence >= 95,
    ),
    Medal(
        "locked",
        "Locked down",
        "End with exposure 0",
        lambda run: run.meters.exposure == 0,
    ),
    Medal(
        "speed",
        "Rapid response",
        "End with speed 90 or more",
        lambda run: run.meters.speed >= 90,
    ),
    Medal(
        "explorer",
        "Explorer",
        "Finish 10 different paths",
        lambda run: run.story_id and (run.story_id, run.path),
        goal=10,
    ),
    Medal(
        "stories",
        "Casebook",
        "Finish all three offline stories",
        lambda run: run.story_id in CASEBOOK_STORIES and run.story_id,
        goal=len(CASEBOOK_STORIES),
    ),
    Medal(
        "secret",
        "You're fired",
        "Finish with rank C",
        lambda run: run.rank == "C",
        secret=True,
    ),
)


def standings(runs: Iterable[FinishedRun]) -> dict[str, Standing]:
    """How far each medal is, by medal ID. `runs` are one user's, oldest first."""
    seen: dict[str, set] = {medal.id: set() for medal in MEDALS}
    earned_by: dict[str, UUID] = {}
    for run in runs:
        for medal in MEDALS:
            value = medal.counts(run)
            if value and medal.id not in earned_by:
                seen[medal.id].add(value)
                if len(seen[medal.id]) == medal.goal:
                    earned_by[medal.id] = run.id
    return {
        medal.id: Standing(len(seen[medal.id]), earned_by.get(medal.id))
        for medal in MEDALS
    }
