"""What the store sells, and the two secrets that are not for sale (store spec)."""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal
from uuid import UUID

from .medals import FinishedRun, standings

Kind = Literal["picture", "frame"]


@dataclass(frozen=True)
class Item:
    id: str  # also the name of its drawing, or of its style
    kind: Kind
    name: str
    price: int


@dataclass(frozen=True)
class Secret:
    id: str  # says nothing about the name or the rule
    kind: Kind
    name: str
    rule: str


# In the order of the store page. A new item is one entry here, and its drawing.
ITEMS = (
    Item("night-coffee", "picture", "Night coffee", 20),
    Item("terminal", "picture", "Terminal", 30),
    Item("bug", "picture", "Bug", 40),
    Item("phishing", "picture", "Phishing", 40),
    Item("stolen-key", "picture", "Stolen key", 60),
    Item("firewall", "picture", "Firewall", 60),
    Item("siren", "picture", "Siren", 80),
    Item("radar", "picture", "Radar", 90),
    Item("shield", "picture", "Shield", 120),
    Item("malware", "picture", "Malware", 120),
    Item("server-on-fire", "picture", "Server on fire", 200),
    Item("rubber-duck", "picture", "Rubber duck", 250),
    Item("neon-frame", "frame", "Neon frame", 50),
    Item("gold-frame", "frame", "Gold frame", 150),
    Item("red-alert-frame", "frame", "Red alert frame", 100),
    Item("glitch-frame", "frame", "Glitch frame", 200),
)

BOSS = Secret("secret-picture", "picture", "The boss", "Get fired in 3 different ways")
LEGEND = Secret(
    "secret-frame", "frame", "Legend frame", "Earn the nine original medals"
)
SECRETS = (BOSS, LEGEND)

BOSS_RUNS = 3
# Written out on purpose: a medal added later must not change the rule.
LEGEND_MEDALS = (
    "first",
    "good",
    "perfect",
    "uptime",
    "evidence",
    "locked",
    "speed",
    "explorer",
    "secret",
)


def unlocks(runs: Sequence[FinishedRun]) -> dict[str, UUID]:
    """The run that unlocked each secret, by secret ID. A locked one is left out.

    `runs` are one user's, oldest first.
    """
    found: dict[str, UUID] = {}
    fired = set()
    for run in runs:
        if run.rank == "C" and BOSS.id not in found:
            fired.add((run.story_id, run.path) if run.story_id else run.id)
            if len(fired) == BOSS_RUNS:
                found[BOSS.id] = run.id
    medals = standings(runs)
    earned_by = {medals[id].run_id for id in LEGEND_MEDALS}
    if None not in earned_by:
        # The last of the nine: the newest run among those that earned one.
        found[LEGEND.id] = next(r.id for r in reversed(runs) if r.id in earned_by)
    return found
