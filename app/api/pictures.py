"""The pictures a user can choose, and the checks of an upload."""

from fastapi import Request

from app import db

from .schemas import PictureView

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


def picture_choices(upload_key: str | None) -> list[PictureView]:
    """What a user can choose. `upload_key` is the user's upload, or None."""
    choices = [
        PictureView(id=id, name=name, url=f"/static/pictures/{id}.svg")
        for id, name in PICTURES
    ]
    if upload_key:
        url = f"/api/pictures/{upload_key}"
        choices.append(PictureView(id=db.UPLOAD, name="Uploaded picture", url=url))
    return choices


def picture_view(choice: str | None, upload_key: str | None) -> PictureView | None:
    """The user's picture, or None for the first letter of the username."""
    for picture in picture_choices(upload_key):
        if picture.id == choice:
            return picture
    return None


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
