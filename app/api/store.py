"""Runs in progress, kept in this process's memory (docs/adr/0007-runs-in-memory.md)."""

from collections.abc import Callable
from threading import Lock
from uuid import UUID

from app.game import Run

MAX_RUNS = 1000


class RunNotFound(Exception):
    """No run has this ID: it never existed, was dropped, or was lost in a restart."""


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

    def get(self, run_id: UUID) -> Run:
        with self._lock:
            return self._find(run_id)

    def update(self, run_id: UUID, change: Callable[[Run], Run]) -> Run:
        """Replace the run with change(run). If change raises, nothing is stored.

        The lock is held throughout, so two updates never start from the same run.
        """
        with self._lock:
            run = change(self._find(run_id))
            self._runs[run_id] = run
            return run

    def _find(self, run_id: UUID) -> Run:
        try:
            return self._runs[run_id]
        except KeyError:
            raise RunNotFound(run_id) from None
