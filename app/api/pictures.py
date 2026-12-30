"""The pictures and frames a user can choose, and the checks of an upload.

The name of a secret leaves this file only for a user who has unlocked it.
"""

from collections.abc import Collection

from fastapi import HTTPException, Request

from app import db
from app.game import ITEMS, SECRETS, unlocks

from .medals import finished_runs
from .schemas import FrameView, PictureView

# ID and name, in the order of the profile page. Each has a drawing in app/web/static.
PICTURES = (
    ("intruder", "Intruder"),
    ("commander", "Commander"),
    ("analyst", "Analyst"),
    ("forensics", "Forensics"),
    ("on-call", "On call"),
    ("red-team", "Red team"),
    ("blue-team", "Blue team"),
    ("robot", "Robot"),
)

UPLOAD_MAX = 300 * 1024

# For a user's own picture and frame: what is in use was unlocked when it was chosen.
EVERY_SECRET = frozenset(secret.id for secret in SECRETS)


def picture_url(id: str) -> str:
    return f"/static/pictures/{id}.svg"


def picture_choices(
    upload_key: str | None, owned: Collection[str], unlocked: Collection[str]
) -> list[PictureView]:
    """What a user can choose. `upload_key` is the user's upload, or None. `owned` and
    `unlocked` are the IDs of the user's items and secrets.
    """
    ids = [id for id, _name in PICTURES]
    ids += [item.id for item in ITEMS if item.kind == "picture" and item.id in owned]
    ids += [s.id for s in SECRETS if s.kind == "picture" and s.id in unlocked]
    if upload_key:
        ids.append(db.UPLOAD)
    return [picture_view(id, upload_key, unlocked) for id in ids]


def picture_view(
    choice: str | None, upload_key: str | None, unlocked: Collection[str]
) -> PictureView | None:
    """The picture of a user, or None for the first letter of the username.

    `unlocked` are the secrets of the user who asks. Another secret has the name "???".
    """
    if choice == db.UPLOAD:
        if upload_key is None:
            return None
        url = f"/api/pictures/{upload_key}"
        return PictureView(id=db.UPLOAD, name="Uploaded picture", url=url)
    name = dict(PICTURES).get(choice) or name_in_store("picture", choice, unlocked)
    return name and PictureView(id=choice, name=name, url=picture_url(choice))


def frame_choices(owned: Collection[str], unlocked: Collection[str]) -> list[str]:
    """The IDs of the frames that a user can use."""
    return [
        *(item.id for item in ITEMS if item.kind == "frame" and item.id in owned),
        *(s.id for s in SECRETS if s.kind == "frame" and s.id in unlocked),
    ]


def frame_view(choice: str | None, unlocked: Collection[str]) -> FrameView | None:
    """The frame of a user, or None. `unlocked` as in picture_view()."""
    name = name_in_store("frame", choice, unlocked)
    return name and FrameView(id=choice, name=name)


def name_in_store(kind: str, id: str | None, unlocked: Collection[str]) -> str | None:
    """None if the store has no picture or frame with this ID."""
    for item in ITEMS:
        if (item.kind, item.id) == (kind, id):
            return item.name
    for secret in SECRETS:
        if (secret.kind, secret.id) == (kind, id):
            return secret.name if id in unlocked else "???"
    return None


def choose_picture(session: db.Session, user_id: int, choice: str | None) -> None:
    """Use this picture, or none. 409 if the user cannot choose it."""
    if choice is not None:
        owned = {bought.item for bought in db.list_purchases(session, user_id)}
        unlocked = unlocks(finished_runs(db.list_runs(session, user_id)))
        choices = picture_choices(db.upload_key(session, user_id), owned, unlocked)
        if choice not in [picture.id for picture in choices]:
            raise HTTPException(409, "you cannot choose this picture")
    db.set_picture(session, user_id, choice)


async def upload_body(request: Request) -> bytes | None:
    """The body, or None if it is too large. Stops reading there."""
    data = b""
    async for chunk in request.stream():
        data += chunk
        if len(data) > UPLOAD_MAX:
            return None
    return data


def image_type(data: bytes) -> str | None:
    """The type that the first bytes show, or None. The claimed type is never read."""
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None
