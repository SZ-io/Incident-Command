"""The profile routes: medals, the displayed medal and the picture (profile spec).

No route takes a username or a user ID: each reaches only the user who is logged in.
The one public route serves an uploaded picture at its random address (ADR 0010).
"""

import secrets
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response

from app import db
from app.game import standings, unlocks

from .accounts import NOT_LOGGED_IN, CurrentUser, DbSession
from .medals import (
    finished_runs,
    is_earned,
    medal_name,
    medal_views,
    user_standings,
)
from .pictures import (
    EVERY_SECRET,
    choose_picture,
    frame_view,
    image_type,
    picture_choices,
    picture_view,
    upload_body,
)
from .schemas import MedalChoice, PictureChoice, ProfileView

router = APIRouter(prefix="/api", tags=["profile"])

NOT_EARNED = {409: {"description": "The user has not earned a medal with this ID"}}
NO_CHOICE = {409: {"description": "The user cannot choose a picture with this ID"}}
BAD_UPLOAD = {
    413: {"description": "Larger than 300 KB"},
    415: {"description": "Not a PNG, JPEG or WebP picture"},
}
NO_PICTURE = {404: {"description": "No uploaded picture has this address"}}

SERVED_AS = {
    # The browser cannot treat the file as a page or a script.
    "X-Content-Type-Options": "nosniff",
    # After logout, no copy stays in the browser.
    "Cache-Control": "private, no-store",
}


def profile_view(session: db.Session, user: db.User) -> ProfileView:
    runs = db.list_runs(session, user.id)
    finished = finished_runs(runs)
    earned = standings(finished)
    owned = {bought.item for bought in db.list_purchases(session, user.id)}
    upload_key = db.upload_key(session, user.id)
    return ProfileView(
        username=user.username,
        runs=len(runs),
        best_score=max((run.score for run in runs), default=None),
        medal=medal_name(user.medal, earned),
        # What is in use was unlocked when it was chosen.
        picture=picture_view(user.picture, upload_key, EVERY_SECRET),
        frame=frame_view(user.frame, EVERY_SECRET),
        medals=medal_views(earned),
        pictures=picture_choices(upload_key, owned, unlocks(finished)),
    )


@router.get("/profile", responses=NOT_LOGGED_IN)
def read_profile(user: CurrentUser, session: DbSession) -> ProfileView:
    return profile_view(session, user)


@router.put("/profile/medal", responses=NOT_LOGGED_IN | NOT_EARNED)
def choose_medal(
    body: MedalChoice, user: CurrentUser, session: DbSession
) -> ProfileView:
    """Display an earned medal, or none. An unknown medal is one not earned."""
    chosen = body.medal
    if chosen is not None and not is_earned(chosen, user_standings(session, user.id)):
        raise HTTPException(409, "you have not earned this medal")
    db.set_medal(session, user.id, chosen)
    return profile_view(session, user)


@router.put("/profile/picture", responses=NOT_LOGGED_IN | NO_CHOICE)
def change_picture(
    body: PictureChoice, user: CurrentUser, session: DbSession
) -> ProfileView:
    choose_picture(session, user.id, body.picture)
    return profile_view(session, user)


# `data` stands before `user`, so the body is read before the login check takes a
# database connection. Slow uploads then cannot use up the connections.
@router.put("/profile/upload", responses=NOT_LOGGED_IN | BAD_UPLOAD)
def upload_picture(
    data: Annotated[bytes | None, Depends(upload_body)],
    user: CurrentUser,
    session: DbSession,
) -> ProfileView:
    """The body is the picture itself. It replaces the last upload and is used at once."""
    if data is None:
        raise HTTPException(413, "the picture is larger than 300 KB")
    content_type = image_type(data)
    if content_type is None:
        raise HTTPException(415, "the picture must be PNG, JPEG or WebP")
    key = secrets.token_urlsafe(16)
    db.save_upload(session, user.id, key, content_type, data)
    return profile_view(session, user)


@router.delete("/profile/upload", responses=NOT_LOGGED_IN)
def remove_upload(user: CurrentUser, session: DbSession) -> ProfileView:
    db.delete_upload(session, user.id)
    return profile_view(session, user)


@router.get("/pictures/{key}", response_class=Response, responses=NO_PICTURE)
def read_picture(key: str, session: DbSession) -> Response:
    # Postgres does not accept a NUL character in text.
    upload = None if "\0" in key else db.find_upload(session, key)
    if upload is None:
        raise HTTPException(404, "picture not found")
    return Response(upload.data, media_type=upload.content_type, headers=SERVED_AS)
