from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db import Run, User, database_url, get_engine, get_session, make_engine

ALEMBIC = Config(Path(__file__).parent.parent / "alembic.ini")


@pytest.fixture
def engine(tmp_path, monkeypatch):
    """An empty SQLite file that both the app and Alembic use."""
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    get_engine.cache_clear()
    engine = get_engine()
    yield engine
    engine.dispose()
    get_engine.cache_clear()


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
        "users",
    }

    command.downgrade(ALEMBIC, "base")
    assert inspect(engine).get_table_names() == ["alembic_version"]


def test_migrations_match_the_models(engine):
    command.upgrade(ALEMBIC, "head")
    command.check(ALEMBIC)  # raises if the models have changes with no migration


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
