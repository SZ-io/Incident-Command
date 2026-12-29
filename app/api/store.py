"""Runs in progress, kept in this process's memory (docs/adr/0007-runs-in-memory.md)."""

from collections.abc import Callable
from threading import Lock
from uuid import UUID

from app.game import Run

MAX_RUNS = 1000


class RunNotFound(Exception):
    """This user has no run with this ID.

    It never existed, was dropped, was lost in a restart, or belongs to someone else.
    """


class RunStore:
    def __init__(self) -> None:
        self._runs: dict[UUID, Run] = {}  # oldest first
        self._lock = Lock()

    def add(self, run: Run) -> None:
        """Store a new run, and drop the oldest one if there are too many."""
        with self._lock:
            self._runs[run.id] = run
            if len(self._runs) > MAX_RUNS:
                del self._runs[next(iter(self._runs))]

    def get(self, run_id: UUID, user_id: int) -> Run:
        with self._lock:
            return self._find(run_id, user_id)

    def update(self, run_id: UUID, user_id: int, change: Callable[[Run], Run]) -> Run:
        """Replace the run with change(run). If change raises, nothing is stored.

        The lock is held throughout, so two updates never start from the same run.
        """
        with self._lock:
            run = change(self._find(run_id, user_id))
            self._runs[run_id] = run
            return run

    def _find(self, run_id: UUID, user_id: int) -> Run:
        run = self._runs.get(run_id)
        if run is None or run.user_id != user_id:
            raise RunNotFound(run_id)
        return run
