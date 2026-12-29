"""Registration, login and login tokens (accounts spec)."""

import re
import secrets
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from hashlib import sha256

from app.db import (
    Session,
    User,
    add_token,
    add_user,
    delete_token,
    find_token_user,
    find_user,
)

from .passwords import hash_password, verify_nothing, verify_password

USERNAME_PATTERN = r"^[A-Za-z0-9_]{3,20}$"
PASSWORD_MIN = 8
PASSWORD_MAX = 64
TOKEN_LIFE = timedelta(hours=24)


class LoginRejected(Exception):
    """Wrong username or password. It does not say which."""


@dataclass(frozen=True)
class Login:
    token: str = field(repr=False)  # so it cannot reach a log by accident
    username: str
    expires_at: datetime


def register(session: Session, username: str, password: str) -> User:
    """Create the user, or raise UsernameTaken. The API schema checks the rules."""
    return add_user(session, username, hash_password(password))


def login(
    session: Session, username: str, password: str, now: datetime | None = None
) -> Login:
    """A new token, or LoginRejected. Every path runs exactly one hash check."""
    # No account can have these, so there is no query and no hash of a huge password.
    # Postgres does not accept a NUL character in text, and half of a surrogate pair
    # cannot be hashed. fullmatch, because "$" alone allows a final newline.
    possible = (
        re.fullmatch(USERNAME_PATTERN, username)
        and PASSWORD_MIN <= len(password) <= PASSWORD_MAX
        and not re.search(r"[\ud800-\udfff]", password)
    )
    user = find_user(session, username) if possible else None
    if user is None:
        verify_nothing()
        raise LoginRejected
    if not verify_password(user.password_hash, password):
        raise LoginRejected

    now = now or datetime.now(UTC)
    token = secrets.token_urlsafe(32)
    result = Login(token, user.username, now + TOKEN_LIFE)
    add_token(session, user.id, _token_hash(token), result.expires_at, now)
    return result


def user_for_token(
    session: Session, token: str, now: datetime | None = None
) -> User | None:
    """The user this token logs in, or None if it is unknown, expired or logged out."""
    return find_token_user(session, _token_hash(token), now or datetime.now(UTC))


def logout(session: Session, token: str) -> None:
    delete_token(session, _token_hash(token))


def _token_hash(token: str) -> str:
    # A fast hash is enough: the token is random, so it cannot be guessed.
    return sha256(token.encode()).hexdigest()
