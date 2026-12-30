"""Medals as the API sends them. The rules are in app/game/medals.py.

The secret medal leaves this file with its name and rule only for a user who earned it.
"""

from collections.abc import Mapping, Sequence
from uuid import UUID

from app import db
from app.game import MEDALS, FinishedRun, Medal, Meters, Standing, standings

from .schemas import MedalName, MedalView, Progress

Standings = Mapping[str, Standing]  # one user's, by medal ID


def named(id: str, name: str) -> MedalName:
    return MedalName(id=id, name=name, url=f"/static/medals/{id}.svg")


# Shown in place of a secret medal. This ID is not in MEDALS, so nobody can choose it.
HIDDEN = named("hidden", "???")
HIDDEN_RULE = "A secret. Find it yourself."


def finished_run(record: db.Run) -> FinishedRun:
    meters = Meters(record.uptime, record.exposure, record.evidence, record.speed)
    return FinishedRun(
        record.id, record.story_id, record.path, meters, record.rank, record.score
    )


def finished_runs(records: Sequence[db.Run]) -> list[FinishedRun]:
    """Oldest first, as the rules need them. `records` are all runs of one user, newest
    first, as db.list_runs gives them.
    """
    return [finished_run(record) for record in reversed(records)]


def user_standings(session: db.Session, user_id: int) -> Standings:
    return standings(finished_runs(db.list_runs(session, user_id)))


def is_earned(medal_id: str, standings: Standings) -> bool:
    """False for an ID that is no medal."""
    return medal_id in standings and standings[medal_id].run_id is not None


def visible_name(medal: Medal, standings: Standings) -> MedalName:
    if medal.secret and not is_earned(medal.id, standings):
        return HIDDEN
    return named(medal.id, medal.name)


def medal_name(medal_id: str | None, standings: Standings) -> MedalName | None:
    """A displayed medal, for the user of `standings`. None if there is no such medal."""
    for medal in MEDALS:
        if medal.id == medal_id:
            return visible_name(medal, standings)
    return None


def medals_of_run(standings: Standings, run_id: UUID) -> list[MedalName]:
    """The medals that this run of the user was the first to earn."""
    return [
        named(medal.id, medal.name)
        for medal in MEDALS
        if standings[medal.id].run_id == run_id
    ]


def medal_views(standings: Standings) -> list[MedalView]:
    """Every medal, for the user of `standings`."""
    return [medal_view(medal, standings) for medal in MEDALS]


def medal_view(medal: Medal, standings: Standings) -> MedalView:
    name = visible_name(medal, standings)
    earned = is_earned(medal.id, standings)
    progress = None
    if medal.goal > 1 and not earned and name is not HIDDEN:
        progress = Progress(done=standings[medal.id].done, goal=medal.goal)
    return MedalView(
        id=name.id,
        name=name.name,
        url=name.url,
        rule=HIDDEN_RULE if name is HIDDEN else medal.rule,
        earned=earned,
        progress=progress,
    )
