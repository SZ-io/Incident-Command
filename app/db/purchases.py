"""Queries for purchases. buy() in app/api/shop.py puts them together in one transaction."""

import logging
from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Row, select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .models import Purchase, User

logger = logging.getLogger(__name__)


class PurchaseFailed(Exception):
    """The database had a problem. The purchase may or may not be saved."""


def lock_user(session: Session, user_id: int) -> None:
    """Make other purchases of this user wait until this transaction ends."""
    try:
        session.execute(update(User).where(User.id == user_id).values(frame=User.frame))
    except SQLAlchemyError as error:
        raise _failed(session, error) from None


def list_purchases(session: Session, user_id: int) -> Sequence[Row]:
    """The item and the price paid of each purchase of this user."""
    query = select(Purchase.item, Purchase.price).where(Purchase.user_id == user_id)
    return session.execute(query).all()


def add_purchase(
    session: Session, user_id: int, item: str, price: int, bought_at: datetime
) -> None:
    """Save the purchase and commit, which also frees the user's row."""
    try:
        session.add(
            Purchase(user_id=user_id, item=item, price=price, bought_at=bought_at)
        )
        session.commit()
    except SQLAlchemyError as error:
        raise _failed(session, error) from None


def _failed(session: Session, error: SQLAlchemyError) -> PurchaseFailed:
    session.rollback()
    # Only the type: the text of the error holds the row's values.
    logger.warning("a purchase was not saved: %s", type(error).__name__)
    return PurchaseFailed()
