"""One run: three turns, one choice each (game spec). The same for live and offline."""

from dataclasses import dataclass, replace
from uuid import UUID

from .scoring import START, Meters, apply_effects
from .turn import Turn

TURNS = 3


class ChoiceRejected(Exception):
    """The choice does not fit the run. The run is unchanged."""


@dataclass(frozen=True)
class Run:
    id: UUID
    user_id: int  # the player who started it
    mode: str  # "live" or "offline"
    story_id: str | None  # a label only; None for a live run
    turns: tuple[Turn, ...]  # the turns shown so far
    path: str = ""  # the choices so far, such as "AB"
    meters: Meters = START

    @property
    def finished(self) -> bool:
        return len(self.path) == TURNS

    @property
    def waiting(self) -> bool:
        """The turn for the choices so far is not there yet. Only in a live run."""
        return not self.finished and len(self.turns) == len(self.path)

    def choose(self, turn: int, option: str) -> "Run":
        """The run after this choice, or ChoiceRejected. Add the next turn after it."""
        if self.finished:
            raise ChoiceRejected("the run is finished")
        current = len(self.path) + 1
        if turn != current:
            raise ChoiceRejected(f"the current turn is {current}, not {turn}")
        if len(self.turns) < current:
            raise ChoiceRejected(f"turn {current} is not ready")
        for candidate in self.turns[-1].options:
            if candidate.id == option:
                return replace(
                    self,
                    path=self.path + option,
                    meters=apply_effects(self.meters, candidate.effects),
                )
        raise ChoiceRejected("the option must be A, B or C")

    def with_turn(self, turn: Turn) -> "Run":
        """The run with its next turn added. The caller finds or writes that turn."""
        return replace(self, turns=(*self.turns, turn))
