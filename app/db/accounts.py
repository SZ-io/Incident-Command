"""Queries for users and login tokens. The functions that write also commit."""

from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from .models import Token, User


class UsernameTaken(Exception):
    """Another user has this name, in some letter case."""


def add_user(session: Session, username: str, password_hash: str) -> User:
    """Insert without looking first: the unique index decides, also in a race."""
    user = User(username=username, password_hash=password_hash)
    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        # "from None": the original error text holds the row's values.
        raise UsernameTaken from None
    return user


def find_user(session: Session, username: str) -> User | None:
    """The user with this name, in any letter case."""
    query = select(User).where(func.lower(User.username) == username.lower())
    return session.scalars(query).one_or_none()


def add_token(
    session: Session, user_id: int, token_hash: str, expires_at: datetime, now: datetime
) -> None:
    """Store a token, and delete this user's expired ones."""
    session.execute(
        delete(Token).where(Token.user_id == user_id, Token.expires_at <= now)
    )
    session.add(Token(token_hash=token_hash, user_id=user_id, expires_at=expires_at))
    session.commit()


def find_token_user(session: Session, token_hash: str, now: datetime) -> User | None:
    """The user of this token, if it has not expired."""
    query = (
        select(User)
        .join(Token, Token.user_id == User.id)
        .where(Token.token_hash == token_hash, Token.expires_at > now)
    )
    return session.scalars(query).one_or_none()


def delete_token(session: Session, token_hash: str) -> None:
    session.execute(delete(Token).where(Token.token_hash == token_hash))
    session.commit()
