"""The store: what a user owns and can buy, and purchases (store spec).

Not store.py, which holds the runs being played. No route takes a username or a user ID:
each reaches only the user who is logged in.
"""

from collections.abc import Iterable, Sequence
from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException

from app import db
from app.game import ITEMS, SECRETS, Item, Secret, run_points, unlocks

from .accounts import NOT_LOGGED_IN, CurrentUser, DbSession
from .medals import finished_runs
from .pictures import (
    EVERY_SECRET,
    choose_picture,
    frame_choices,
    frame_view,
    picture_url,
    picture_view,
)
from .schemas import (
    FrameChoice,
    PictureChoice,
    PurchaseRequest,
    SecretView,
    StoreItem,
    StoreView,
)

router = APIRouter(prefix="/api/store", tags=["store"])

NO_ITEM = {404: {"description": "No item for sale has this ID"}}
NOT_SOLD = {409: {"description": "Already owned, or not enough points"}}
NOT_BOUGHT = {503: {"description": "The purchase could not be saved"}}
NO_PICTURE = {409: {"description": "The user cannot choose a picture with this ID"}}
NO_FRAME = {409: {"description": "The user cannot use a frame with this ID"}}


class AlreadyOwned(Exception):
    """The user bought this item before."""


class NotEnoughPoints(Exception):
    """The balance is below the price."""


def balance(records: Sequence[db.Run], purchases: Iterable) -> int:
    """`records` are all runs of one user, newest first, as db.list_runs gives them."""
    earned = sum(run_points(finished_runs(records)).values())
    return earned - sum(purchase.price for purchase in purchases)


def buy(session: db.Session, user_id: int, item: Item) -> None:
    """One transaction. See docs/adr/0011-points-and-purchases.md."""
    # Before the reads: another purchase may be on its way.
    db.lock_user(session, user_id)
    purchases = db.list_purchases(session, user_id)
    if any(purchase.item == item.id for purchase in purchases):
        session.rollback()
        raise AlreadyOwned
    if balance(db.list_runs(session, user_id), purchases) < item.price:
        session.rollback()
        raise NotEnoughPoints
    db.add_purchase(session, user_id, item.id, item.price, datetime.now(UTC))


def store_view(session: db.Session, user: db.User) -> StoreView:
    # Purchases first: one that arrives between the two reads can then not make the
    # balance look negative.
    purchases = db.list_purchases(session, user.id)
    records = db.list_runs(session, user.id)
    owned = {purchase.item for purchase in purchases}
    unlocked = unlocks(finished_runs(records))
    points = balance(records, purchases)
    used = {user.picture, user.frame}
    upload_key = db.upload_key(session, user.id)
    return StoreView(
        balance=points,
        # What is in use was unlocked when it was chosen.
        picture=picture_view(user.picture, upload_key, EVERY_SECRET),
        frame=frame_view(user.frame, EVERY_SECRET),
        items=[
            StoreItem(
                id=item.id,
                kind=item.kind,
                name=item.name,
                price=item.price,
                missing=0 if item.id in owned else max(0, item.price - points),
                url=picture_url(item.id) if item.kind == "picture" else None,
                owned=item.id in owned,
                used=item.id in used,
            )
            for item in ITEMS
        ],
        secrets=[
            secret_view(secret, secret.id in unlocked, secret.id in used)
            for secret in SECRETS
        ],
    )


def secret_view(secret: Secret, unlocked: bool, used: bool) -> SecretView:
    if not unlocked:
        return SecretView(
            kind=secret.kind, name="???", id=None, rule=None, url=None, used=False
        )
    return SecretView(
        kind=secret.kind,
        name=secret.name,
        id=secret.id,
        rule=secret.rule,
        url=picture_url(secret.id) if secret.kind == "picture" else None,
        used=used,
    )


@router.get("", responses=NOT_LOGGED_IN)
def read_store(user: CurrentUser, session: DbSession) -> StoreView:
    return store_view(session, user)


@router.post(
    "/purchases",
    status_code=201,
    responses=NOT_LOGGED_IN | NO_ITEM | NOT_SOLD | NOT_BOUGHT,
)
def buy_item(body: PurchaseRequest, user: CurrentUser, session: DbSession) -> StoreView:
    """The price comes from the list of items and never from the request."""
    item = next((item for item in ITEMS if item.id == body.item), None)
    if item is None:
        raise HTTPException(404, "no such item")
    try:
        buy(session, user.id, item)
    except AlreadyOwned:
        raise HTTPException(409, "you already own this item") from None
    except NotEnoughPoints:
        raise HTTPException(409, "not enough points") from None
    except db.PurchaseFailed:
        raise HTTPException(503, "could not save the purchase") from None
    return store_view(session, user)


@router.put("/picture", responses=NOT_LOGGED_IN | NO_PICTURE)
def use_picture(
    body: PictureChoice, user: CurrentUser, session: DbSession
) -> StoreView:
    """The same as PUT /api/profile/picture, but the answer is the store."""
    choose_picture(session, user.id, body.picture)
    return store_view(session, user)


@router.put("/frame", responses=NOT_LOGGED_IN | NO_FRAME)
def use_frame(body: FrameChoice, user: CurrentUser, session: DbSession) -> StoreView:
    if body.frame is not None:
        owned = {bought.item for bought in db.list_purchases(session, user.id)}
        unlocked = unlocks(finished_runs(db.list_runs(session, user.id)))
        if body.frame not in frame_choices(owned, unlocked):
            raise HTTPException(409, "you cannot use this frame")
    db.set_frame(session, user.id, body.frame)
    return store_view(session, user)
