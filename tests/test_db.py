from datetime import UTC, datetime, timedelta, timezone
from io import StringIO
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from helpers import ALEMBIC
from sqlalchemy import Engine, event, inspect, make_url, select, text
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
        "story_id": "cicd-token-leak",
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
    engine = make_engine(url)  # the driver is installed; this does not connect
    assert connect_arguments(engine)["connect_timeout"] == 10


def connect_arguments(engine: Engine) -> dict:
    """What the engine gives to the driver. Stops before a connection is made."""
    seen = {}

    @event.listens_for(engine, "do_connect")
    def stop(_dialect, _record, _args, arguments):
        seen.update(arguments)
        raise InterruptedError

    with pytest.raises(InterruptedError):
        engine.connect()
    return seen


def test_sqlite_gets_no_connection_timeout():
    assert "connect_timeout" not in connect_arguments(
        make_engine(make_url("sqlite://"))
    )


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
    [
        {"score": 101},
        {"uptime": 101},
        {"exposure": -1},
        {"evidence": 101},
        {"speed": -1},
        {"rank": "D"},
        {"mode": "x", "story_id": None},  # without a story, only the mode is wrong
        {"path": "A"},
        {"mode": "offline", "story_id": None},
        {"mode": "live"},  # with a story
    ],
)
def test_invalid_run_values_are_rejected(session, bad):
    user = add_user(session)
    session.add(make_run(user_id=user.id, **bad))

    with pytest.raises(IntegrityError):
        session.commit()


def test_live_run_without_a_story_is_saved(session):
    user = add_user(session)
    session.add(make_run(user_id=user.id, mode="live", story_id=None))
    session.commit()
    assert session.scalars(select(Run.story_id)).all() == [None]


def test_an_old_offline_run_stops_the_upgrade(engine):
    command.upgrade(ALEMBIC, "0002")
    with engine.begin() as connection:
        connection.execute(text("INSERT INTO users VALUES (1, 'Dana', 'hash')"))
        connection.execute(
            text(
                "INSERT INTO runs VALUES ('0123456789abcdef0123456789abcdef', 1, 'AAC',"
                " 95, 0, 95, 70, 90, 'S', 'offline', '2026-01-02 03:04:00.000000')"
            )
        )
    before = schema_and_runs(engine)

    with pytest.raises(RuntimeError, match="1 offline runs have no story ID"):
        command.upgrade(ALEMBIC, "head")
    assert schema_and_runs(engine) == before

    with engine.begin() as connection:
        connection.execute(text("DELETE FROM runs"))
    command.upgrade(ALEMBIC, "head")
    columns = [column["name"] for column in inspect(engine).get_columns("runs")]
    assert "story_id" in columns


def schema_and_runs(engine: Engine) -> list[list]:
    queries = (
        "SELECT name, sql FROM sqlite_master ORDER BY name",
        "SELECT version_num FROM alembic_version",
        "SELECT * FROM runs",
    )
    with engine.connect() as connection:
        return [connection.execute(text(query)).all() for query in queries]


# Finished runs


def test_save_run_keeps_the_first_record(session):
    user_id, run_id = add_user(session).id, uuid4()
    first = datetime(2026, 1, 2, 3, 4, tzinfo=UTC)
    record = make_run(id=run_id, user_id=user_id, finished_at=first)
    assert db.save_run(session, record) == "ACB"
    session.expunge_all()

    later = first + timedelta(minutes=1)
    again = make_run(id=run_id, user_id=user_id, path="AAA", finished_at=later)
    assert db.save_run(session, again) == "ACB"

    [saved] = db.list_runs(session, user_id)
    assert (saved.id, saved.path, saved.finished_at) == (run_id, "ACB", first)


def test_run_of_an_unknown_user_is_not_saved(session, caplog):
    user_id, run_id = add_user(session).id, uuid4()
    with pytest.raises(db.SaveFailed):
        db.save_run(session, make_run(id=run_id, user_id=999))
    [warning] = caplog.messages
    assert warning == f"run {run_id} was not saved: IntegrityError"
    # The session still works.
    assert db.save_run(session, make_run(id=run_id, user_id=user_id)) == "ACB"


def test_id_of_another_users_record_is_not_saved(session):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    run_id = uuid4()
    db.save_run(session, make_run(id=run_id, user_id=dana))
    with pytest.raises(db.SaveFailed):
        db.save_run(session, make_run(id=run_id, user_id=omer, path="AAA"))
    assert db.find_run(session, run_id, dana).path == "ACB"


def test_runs_are_listed_newest_first_in_a_fixed_order(session):
    user_id = add_user(session).id
    time = datetime(2026, 1, 2, 3, 4, tzinfo=UTC)
    low, high, old, new = UUID(int=1), UUID(int=2), UUID(int=3), UUID(int=0)
    for run_id, minutes in [(low, 0), (new, 1), (old, -1), (high, 0)]:
        finished_at = time + timedelta(minutes=minutes)
        db.save_run(
            session, make_run(id=run_id, user_id=user_id, finished_at=finished_at)
        )
    assert [run.id for run in db.list_runs(session, user_id)] == [new, high, low, old]


def test_runs_are_found_only_for_their_user(session):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    run_id = uuid4()
    db.save_run(session, make_run(id=run_id, user_id=dana))
    assert db.find_run(session, run_id, dana).id == run_id
    assert db.find_run(session, run_id, omer) is None
    assert db.find_run(session, uuid4(), dana) is None
    assert db.list_runs(session, omer) == []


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
