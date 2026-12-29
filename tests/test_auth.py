"""Accounts and tokens (accounts spec), on a migrated SQLite file."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from hashlib import sha256

import pytest
from alembic import command
from argon2 import Type, extract_parameters
from argon2.exceptions import InvalidHashError
from helpers import ALEMBIC
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import auth
from app.auth import passwords
from app.db import Token, User

PASSWORD = "correct-horse"


@pytest.fixture
def database(engine):
    command.upgrade(ALEMBIC, "head")
    return engine


@pytest.fixture
def session(database) -> Iterator[Session]:
    with Session(database) as session:
        yield session


def test_check_2_password_is_stored_as_a_hash(session):
    auth.register(session, "Dana", PASSWORD)
    user = session.scalars(select(User)).one()
    assert passwords.verify_password(user.password_hash, PASSWORD)
    for column in User.__table__.columns:
        assert PASSWORD not in str(getattr(user, column.name))


def test_real_hash_settings(real_hasher):
    parameters = extract_parameters(real_hasher.hash(PASSWORD))
    assert parameters.type is Type.ID
    assert (parameters.memory_cost, parameters.time_cost, parameters.parallelism) == (
        19 * 1024,
        2,
        1,
    )


def test_damaged_hash_is_an_error():
    with pytest.raises(InvalidHashError):
        passwords.verify_password("damaged", PASSWORD)


def test_token_is_rejected_at_exactly_24_hours(session):
    auth.register(session, "Dana", PASSWORD)
    now = datetime(2026, 1, 2, 3, 4, tzinfo=UTC)
    token = auth.login(session, "Dana", PASSWORD, now=now).token
    end = now + timedelta(hours=24)
    assert auth.user_for_token(session, token, now=end) is None
    just_before = end - timedelta(microseconds=1)
    assert auth.user_for_token(session, token, now=just_before).username == "Dana"


def test_login_removes_only_this_users_expired_tokens(session):
    now = datetime.now(UTC)
    old = now - timedelta(hours=25)
    for username in ("Dana", "Omer"):
        auth.register(session, username, PASSWORD)
    auth.login(session, "Dana", PASSWORD, now=old)
    omer_old = auth.login(session, "Omer", PASSWORD, now=old)
    dana_valid = auth.login(session, "Dana", PASSWORD, now=now - timedelta(hours=1))
    dana_new = auth.login(session, "Dana", PASSWORD, now=now)

    kept = {
        sha256(x.token.encode()).hexdigest() for x in (omer_old, dana_valid, dana_new)
    }
    assert set(session.scalars(select(Token.token_hash))) == kept


def test_token_is_not_stored_or_shown(session):
    auth.register(session, "Dana", PASSWORD)
    result = auth.login(session, "Dana", PASSWORD)
    assert result.token not in repr(result)
    assert session.scalars(select(Token.token_hash)).one() != result.token
