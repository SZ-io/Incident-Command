from datetime import UTC, datetime, timedelta, timezone
from io import StringIO
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from helpers import ALEMBIC
from sqlalchemy import inspect, make_url, select, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateIndex

from app import db
from app.db import Base, Run, User, database_url, get_session, make_engine


@pytest.fixture
def session(engine):
    command.upgrade(ALEMBIC, "head")
    with Session(engine) as session:
        yield session


def make_run(**changes) -> Run:
    values = {
        "id": uuid4(),
        "path": "ACB",
        "uptime": 80,
        "exposure": 20,
        "evidence": 70,
        "speed": 70,
        "score": 75,
        "rank": "A",
        "mode": "offline",
        "finished_at": datetime(2026, 1, 2, 3, 4, tzinfo=UTC),
    }
    return Run(**(values | changes))


def add_user(session: Session, username: str = "Dana") -> User:
    user = User(username=username, password_hash="hash")
    session.add(user)
    session.commit()
    return user


def test_tests_do_not_use_the_env_file():
    assert database_url().get_backend_name() == "sqlite"


@pytest.mark.parametrize("scheme", ["postgresql", "postgres", " postgresql"])
def test_neon_url_uses_psycopg_3(monkeypatch, scheme):
    monkeypatch.setenv("DATABASE_URL", f"{scheme}://u:secret@host/db?sslmode=require")

    url = database_url()

    assert url.drivername == "postgresql+psycopg"
    assert url.query["sslmode"] == "require"
    assert "secret" not in str(url)
    make_engine(url)  # the driver is installed; this does not connect


def test_empty_url_falls_back_to_local_sqlite(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "")

    assert database_url().database.endswith("incident_command.db")


def test_migrations_upgrade_and_downgrade(engine):
    command.upgrade(ALEMBIC, "head")
    assert set(inspect(engine).get_table_names()) == {
        "alembic_version",
        "runs",
        "tokens",
        "users",
    }

    command.downgrade(ALEMBIC, "base")
    assert inspect(engine).get_table_names() == ["alembic_version"]


def test_migrations_match_the_models(engine):
    command.upgrade(ALEMBIC, "head")
    command.check(ALEMBIC)  # raises if the models have changes with no migration


# "alembic check" skips an index on an expression in SQLite, so the test above does not
# protect the username index. These two do.


def test_username_index_is_the_same_in_sqlite(engine):
    query = text("SELECT sql FROM sqlite_master WHERE name = 'uq_users_username_lower'")
    command.upgrade(ALEMBIC, "head")
    with engine.connect() as connection:
        migrated = connection.execute(query).scalar_one()
    models = make_engine(make_url("sqlite://"))
    Base.metadata.create_all(models)
    with models.connect() as connection:
        assert migrated == connection.execute(query).scalar_one()
    models.dispose()


def test_username_index_is_the_same_in_postgres(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u@host/db")  # never connects
    output = StringIO()
    command.upgrade(
        Config(ALEMBIC.config_file_name, output_buffer=output), "head", sql=True
    )
    [migrated] = [
        line
        for line in output.getvalue().splitlines()
        if "uq_users_username_lower" in line
    ]
    [index] = [i for i in User.__table__.indexes if i.name == "uq_users_username_lower"]
    assert migrated == f"{CreateIndex(index).compile(dialect=postgresql.dialect())};"


@pytest.mark.parametrize("duplicate", ["Dana", "dana"])
def test_username_is_unique_in_any_case(session, duplicate):
    add_user(session, "Dana")

    with pytest.raises(IntegrityError):
        add_user(session, duplicate)

    session.rollback()
    assert session.scalars(select(User.username)).all() == ["Dana"]


def test_run_is_saved_with_its_user(session):
    user = add_user(session)
    finished_at = datetime(2026, 1, 2, 5, 4, tzinfo=timezone(timedelta(hours=2)))
    session.add(make_run(user=user, finished_at=finished_at))
    session.commit()

    fresh = next(get_session())
    run = fresh.scalars(select(Run)).one()

    assert run.user.username == "Dana"
    assert (run.path, run.score, run.rank, run.mode) == ("ACB", 75, "A", "offline")
    assert (run.uptime, run.exposure, run.evidence, run.speed) == (80, 20, 70, 70)
    assert run.finished_at == finished_at
    assert run.finished_at.tzinfo is UTC


@pytest.mark.parametrize("user_id", [None, 999])
def test_run_needs_an_existing_user(session, user_id):
    session.add(make_run(user_id=user_id))

    with pytest.raises(IntegrityError):
        session.commit()


def test_same_run_cannot_be_saved_twice(session):
    user_id, run_id = add_user(session).id, uuid4()
    session.add(make_run(id=run_id, user_id=user_id))
    session.commit()
    session.expunge_all()

    session.add(make_run(id=run_id, user_id=user_id, path="AAA"))
    with pytest.raises(IntegrityError):
        session.commit()

    session.rollback()
    assert session.scalars(select(Run.path)).all() == ["ACB"]


@pytest.mark.parametrize(
    "bad",
    [{"score": 101}, {"exposure": -1}, {"rank": "D"}, {"mode": "x"}, {"path": "A"}],
)
def test_invalid_run_values_are_rejected(session, bad):
    user = add_user(session)
    session.add(make_run(user_id=user.id, **bad))

    with pytest.raises(IntegrityError):
        session.commit()


# Account queries


def test_a_taken_name_is_rejected_and_the_session_still_works(session):
    db.add_user(session, "Dana", "hash")
    with pytest.raises(db.UsernameTaken):
        db.add_user(session, "dana", "other")
    assert db.find_user(session, "DANA").password_hash == "hash"
    assert db.find_user(session, "Omer") is None


def test_token_finds_its_user_until_it_expires_or_is_deleted(session):
    now = datetime(2026, 1, 2, 3, 4, tzinfo=UTC)
    end = now + timedelta(hours=1)
    user_id = db.add_user(session, "Dana", "hash").id
    db.add_token(session, user_id, "token-hash", end, now)

    assert db.find_token_user(session, "token-hash", now).id == user_id
    assert db.find_token_user(session, "token-hash", end) is None
    db.delete_token(session, "token-hash")
    assert db.find_token_user(session, "token-hash", now) is None
