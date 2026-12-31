"""Runs being played, kept in this process's memory (docs/adr/0007-runs-in-memory.md)."""

from collections.abc import Callable
from dataclasses import dataclass, field
from threading import Lock
from uuid import UUID

from app.game import Run

from .live import LiveRun

MAX_RUNS = 1000


class RunNotFound(Exception):
    """This user has no run with this ID.

    It never existed, was dropped, was lost in a restart, or belongs to someone else.
    """


@dataclass
class _Entry:
    run: Run
    live: LiveRun | None  # None for an offline run
    lock: Lock = field(default_factory=Lock)  # held while this run changes


class RunStore:
    """The shared lock only covers finding, adding and dropping entries.

    It is never held during a change, which can include a slow save, and never taken
    while holding a run's lock. So one run cannot hold up another, and no two locks
    wait for each other.
    """

    def __init__(self) -> None:
        self._entries: dict[UUID, _Entry] = {}  # oldest first
        self._lock = Lock()

    def add(self, run: Run, live: LiveRun | None = None) -> None:
        """Store a new run, and drop the oldest one if there are too many."""
        dropped = None
        with self._lock:
            self._entries[run.id] = _Entry(run, live)
            if len(self._entries) > MAX_RUNS:
                dropped = self._entries.pop(next(iter(self._entries)))
        if dropped and dropped.live:
            dropped.live.drop()

    def get(self, run_id: UUID, user_id: int) -> Run:
        """The run as it is now. Never waits for a change."""
        return self._find(run_id, user_id).run

    def live(self, run_id: UUID, user_id: int) -> LiveRun | None:
        """What belongs to the run if it is a live one."""
        return self._find(run_id, user_id).live

    def update(self, run_id: UUID, user_id: int, change: Callable[[Run], Run]) -> Run:
        """Replace the run with change(run). If change raises, nothing is stored.

        The run's lock is held throughout, so two updates never start from the same run.
        """
        entry = self._find(run_id, user_id)
        with entry.lock:
            entry.run = change(entry.run)
            return entry.run

    def _find(self, run_id: UUID, user_id: int) -> _Entry:
        with self._lock:
            entry = self._entries.get(run_id)
            if entry is None or entry.run.user_id != user_id:
                raise RunNotFound(run_id)
            return entry
