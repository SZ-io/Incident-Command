"""Queries for finished runs. Every read needs the user ID, except leaderboard()."""

import logging
from collections.abc import Sequence
from uuid import UUID

from sqlalchemy import Row, func, select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from .models import Run, Upload, User

logger = logging.getLogger(__name__)

LEADERBOARD_SIZE = 20


class SaveFailed(Exception):
    """The run could not be saved."""


def save_run(session: Session, record: Run) -> str:
    """Save the run and commit. Returns the path of the record that counts.

    If this run already has a record, that one counts, and it is not changed.
    """
    # Read before the commit: after it, each of these would need another query.
    run_id, user_id, path = record.id, record.user_id, record.path
    try:
        try:
            session.add(record)
            session.commit()
            return path
        except IntegrityError:
            session.rollback()
            saved = find_run(session, run_id, user_id)
            if saved is None:  # not a repeated run, but another broken rule
                raise
            return saved.path
    except SQLAlchemyError as error:
        session.rollback()
        logger.warning("run %s was not saved: %s", run_id, type(error).__name__)
        # "from None": the original error text holds the row's values.
        raise SaveFailed from None


def list_runs(session: Session, user_id: int) -> list[Run]:
    """All finished runs of this user, newest first."""
    query = (
        select(Run)
        .where(Run.user_id == user_id)
        .order_by(Run.finished_at.desc(), Run.id.desc())
    )
    return list(session.scalars(query))


def find_run(session: Session, run_id: UUID, user_id: int) -> Run | None:
    """The finished run with this ID, if it belongs to this user."""
    query = select(Run).where(Run.id == run_id, Run.user_id == user_id)
    return session.scalars(query).one_or_none()


def leaderboard(session: Session) -> Sequence[Row]:
    """The best run of each user, best first. The only read of other users' runs.

    It selects no path and no run ID, so they cannot leak, and only the address of an
    uploaded picture.
    """
    order = (Run.score.desc(), Run.finished_at, Run.id)
    place = func.row_number().over(partition_by=Run.user_id, order_by=order)
    best = select(Run.id, place.label("place")).subquery()
    query = (
        select(
            Run.user_id,
            User.username,
            Run.score,
            Run.rank,
            Run.mode,
            Run.story_id,
            User.medal,
            User.picture,
            User.frame,
            Upload.key.label("upload_key"),
        )
        .join(best, best.c.id == Run.id)
        .join(User, User.id == Run.user_id)
        .outerjoin(Upload, Upload.user_id == Run.user_id)
        .where(best.c.place == 1)
        .order_by(*order)
        .limit(LEADERBOARD_SIZE)
    )
    return session.execute(query).all()
