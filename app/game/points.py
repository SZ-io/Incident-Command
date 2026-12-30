"""Points (store spec). Worked out from a user's finished runs, never stored."""

from collections.abc import Iterable
from uuid import UUID

from .medals import FinishedRun


def run_points(runs: Iterable[FinishedRun]) -> dict[UUID, int]:
    """What each run earned, by run ID. `runs` are one user's, oldest first."""
    best: dict[str, int] = {}  # by offline story
    earned: dict[UUID, int] = {}
    for run in runs:
        if run.story_id is None:  # a live run is always new
            earned[run.id] = run.score
            continue
        before = best.get(run.story_id, 0)
        best[run.story_id] = max(before, run.score)
        earned[run.id] = best[run.story_id] - before
    return earned
