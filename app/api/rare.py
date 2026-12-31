"""The rare unlocks: those with their own animation in the debrief (game spec).

Sent once, in the answer to the choice that finished the run. The browser learns the name,
the rule and the drawing of a secret only here.
"""

from collections.abc import Mapping
from uuid import UUID

from app.game import MEDALS, SECRETS

from .medals import Standings, named
from .pictures import picture_url
from .schemas import RareUnlock

# By ID, in the order in which they play. An effect name says how it moves, not what it
# is for, because the page files hold these names.
MEDAL_EFFECTS = {"perfect": "burst", "stories": "stack", "secret": "impact"}
SECRET_EFFECTS = {"secret-picture": "flicker", "secret-frame": "ring"}


def rare_unlocks(
    standings: Standings, unlocked_by: Mapping[str, UUID], run_id: UUID
) -> list[RareUnlock]:
    """Those that this run of the user was the first to bring."""
    medals = {medal.id: medal for medal in MEDALS}
    secrets = {secret.id: secret for secret in SECRETS}
    return [
        RareUnlock(
            effect=effect,
            kind="medal",
            name=medals[id].name,
            rule=medals[id].rule,
            url=named(id, medals[id].name).url,
        )
        for id, effect in MEDAL_EFFECTS.items()
        if standings[id].run_id == run_id
    ] + [
        RareUnlock(
            effect=effect,
            kind=secrets[id].kind,
            name=secrets[id].name,
            rule=secrets[id].rule,
            url=picture_url(id) if secrets[id].kind == "picture" else None,
        )
        for id, effect in SECRET_EFFECTS.items()
        if unlocked_by.get(id) == run_id
    ]
