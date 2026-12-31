from datetime import UTC, datetime, timedelta, timezone
from io import StringIO
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from helpers import ALEMBIC, at_the_same_moment
from sqlalchemy import (
    Engine,
    TextClause,
    event,
    inspect,
    make_url,
    select,
    text,
)
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.schema import CreateIndex

from app import db
from app.db import (
    Base,
    Purchase,
    Run,
    Upload,
    User,
    database_url,
    get_session,
    make_engine,
)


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
        "purchases",
        "runs",
        "tokens",
        "uploads",
        "users",
    }

    command.downgrade(ALEMBIC, "base")
    assert inspect(engine).get_table_names() == ["alembic_version"]


def test_migrations_match_the_models(engine):
    command.upgrade(ALEMBIC, "head")
    command.check(ALEMBIC)  # raises if the models have changes with no migration


# "alembic check" skips an index on an expression in SQLite, so the test above does not
# protect the username index. These two do.


@pytest.mark.sqlite_only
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
    schema = "SELECT name, sql FROM sqlite_master ORDER BY name"
    if engine.dialect.name == "postgresql":
        schema = (
            "SELECT table_name, column_name, data_type, is_nullable"
            " FROM information_schema.columns WHERE table_schema = 'public'"
            " ORDER BY table_name, column_name"
        )
    queries = (
        schema,
        "SELECT version_num FROM alembic_version",
        "SELECT * FROM runs",
    )
    with engine.connect() as connection:
        return [connection.execute(text(query)).all() for query in queries]


def username_index(engine: Engine) -> TextClause:
    """The query for the text of the username index."""
    if engine.dialect.name == "postgresql":
        return text(
            "SELECT indexdef FROM pg_indexes"
            " WHERE indexname = 'uq_users_username_lower'"
        )
    return text("SELECT sql FROM sqlite_master WHERE name = 'uq_users_username_lower'")


def test_going_back_to_0003_keeps_users_tokens_and_the_username_index(engine):
    index = username_index(engine)
    command.upgrade(ALEMBIC, "0003")
    with engine.connect() as connection:
        before = connection.execute(index).scalar_one()
    command.upgrade(ALEMBIC, "head")
    with Session(engine) as session:
        user_id = add_user(session).id
        now = datetime.now(UTC)
        db.add_token(session, user_id, "token-hash", now + timedelta(hours=1), now)
        db.save_upload(session, user_id, "key", "image/png", b"data")

    command.downgrade(ALEMBIC, "0003")
    with engine.connect() as connection:
        users = connection.execute(text("SELECT * FROM users")).all()
        tokens = connection.execute(text("SELECT token_hash FROM tokens")).all()
        assert (users, tokens) == ([(user_id, "Dana", "hash")], [("token-hash",)])
        assert connection.execute(index).scalar_one() == before
    assert "uploads" not in inspect(engine).get_table_names()

    command.upgrade(ALEMBIC, "head")
    with engine.connect() as connection:
        assert connection.execute(index).scalar_one() == before


def test_going_back_to_0004_keeps_everything_but_the_store(engine):
    index = username_index(engine)
    command.upgrade(ALEMBIC, "0004")
    with engine.connect() as connection:
        before = connection.execute(index).scalar_one()
    command.upgrade(ALEMBIC, "head")
    with Session(engine) as session:
        user_id = add_user(session).id
        now = datetime.now(UTC)
        db.add_token(session, user_id, "token-hash", now + timedelta(hours=1), now)
        db.save_run(session, make_run(user_id=user_id))
        db.set_picture(session, user_id, "robot")
        db.set_frame(session, user_id, "neon-frame")
        db.add_purchase(session, user_id, "neon-frame", 50, now)

    command.downgrade(ALEMBIC, "0004")
    with engine.connect() as connection:
        users = connection.execute(text("SELECT * FROM users")).all()
        tokens = connection.execute(text("SELECT token_hash FROM tokens")).all()
        runs = connection.execute(text("SELECT path, score FROM runs")).all()
        assert users == [(user_id, "Dana", "hash", None, "robot")]
        assert (tokens, runs) == ([("token-hash",)], [("ACB", 75)])
        assert connection.execute(index).scalar_one() == before
    assert "purchases" not in inspect(engine).get_table_names()
    with Session(engine) as session, pytest.raises(IntegrityError):
        session.execute(
            text("INSERT INTO users (username, password_hash) VALUES ('dana', 'x')")
        )

    command.upgrade(ALEMBIC, "head")
    with engine.connect() as connection:
        assert connection.execute(index).scalar_one() == before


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


# The leaderboard

NOON = datetime(2026, 1, 2, 12, 0, tzinfo=UTC)


def finish(session, user_id: int, score: int, minutes: int = 0, **changes) -> None:
    """Save a run that finished this many minutes after noon."""
    finished_at = NOON + timedelta(minutes=minutes)
    changes = {"finished_at": finished_at, "score": score, **changes}
    db.save_run(session, make_run(user_id=user_id, **changes))


def listed(session) -> list[tuple[str, int]]:
    return [(row.username, row.score) for row in db.leaderboard(session)]


def test_leaderboard_has_the_best_run_of_each_player(session):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    finish(session, dana, 60, 0, rank="B")
    finish(session, dana, 90, 1, rank="S", mode="live", story_id=None)
    finish(session, dana, 75, 2, rank="A")
    finish(session, omer, 83, 3, rank="A")
    assert [tuple(row) for row in db.leaderboard(session)] == [
        (dana, "Dana", 90, "S", "live", None, None, None, None, None),
        (omer, "Omer", 83, "A", "offline", "cicd-token-leak", None, None, None, None),
    ]


@pytest.mark.parametrize("minutes", [(0, 10), (10, 0)])
def test_leaderboard_uses_the_first_of_equal_best_scores_of_a_player(session, minutes):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    for minute in minutes:
        run_id = UUID(int=100 - minute)  # the ID order is not the time order
        finish(session, dana, 90, minute, id=run_id, story_id=f"minute-{minute}")
    finish(session, omer, 90, 5)
    assert listed(session) == [("Dana", 90), ("Omer", 90)]
    assert db.leaderboard(session)[0].story_id == "minute-0"


@pytest.mark.parametrize("omer_first", [False, True])
def test_leaderboard_puts_the_earlier_of_equal_scores_first(session, omer_first):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    runs = [(dana, 5), (omer, 0)]
    for user_id, minutes in reversed(runs) if omer_first else runs:
        finish(session, user_id, 90, minutes, id=UUID(int=100 - minutes))
    assert listed(session) == [("Omer", 90), ("Dana", 90)]


@pytest.mark.parametrize("omer_first", [False, True])
def test_leaderboard_has_a_fixed_order_for_equal_score_and_time(session, omer_first):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    runs = [(dana, UUID(int=2)), (omer, UUID(int=1)), (dana, UUID(int=3))]
    for user_id, run_id in reversed(runs) if omer_first else runs:
        finish(session, user_id, 90, id=run_id, story_id=f"run-{run_id.int}")
    rows = db.leaderboard(session)
    assert [(row.username, row.story_id) for row in rows] == [
        ("Omer", "run-1"),
        ("Dana", "run-2"),
    ]


def test_leaderboard_stops_after_20_players(session):
    for number in range(21):
        finish(session, add_user(session, f"player_{number}").id, 50 + number)
    assert listed(session) == [(f"player_{n}", 50 + n) for n in range(20, 0, -1)]


def test_many_runs_of_one_player_push_nobody_out(session):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    for minute in range(25):
        finish(session, dana, 90, minute)
    finish(session, omer, 58, rank="C")
    assert listed(session) == [("Dana", 90), ("Omer", 58)]


def test_leaderboard_without_runs_is_empty(session):
    add_user(session)
    assert listed(session) == []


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


# The profile


def uploads(session) -> list[tuple[int, str, str, bytes]]:
    query = select(Upload.user_id, Upload.key, Upload.content_type, Upload.data)
    return [tuple(row) for row in session.execute(query)]


def choices(session, user_id: int) -> tuple[str | None, str | None]:
    query = select(User.medal, User.picture).where(User.id == user_id)
    return tuple(session.execute(query).one())


def test_medal_and_picture_are_set_and_cleared_for_one_user(session):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    assert choices(session, dana) == (None, None)
    db.set_medal(session, omer, "first")
    db.set_picture(session, omer, "robot")

    db.set_medal(session, dana, "good")
    db.set_picture(session, dana, "analyst")
    assert choices(session, dana) == ("good", "analyst")
    db.set_medal(session, dana, None)
    db.set_picture(session, dana, None)
    assert choices(session, dana) == (None, None)
    assert choices(session, omer) == ("first", "robot")


def test_an_upload_replaces_the_last_one_of_this_user_only(session):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    db.save_upload(session, omer, "omers", "image/webp", b"omer")
    db.save_upload(session, dana, "first", "image/png", b"one")
    db.save_upload(session, dana, "second", "image/jpeg", b"two")

    assert sorted(uploads(session)) == [
        (dana, "second", "image/jpeg", b"two"),
        (omer, "omers", "image/webp", b"omer"),
    ]
    assert choices(session, dana) == (None, "upload")
    assert db.upload_key(session, dana) == "second"
    assert tuple(db.find_upload(session, "second")) == ("image/jpeg", b"two")
    assert db.find_upload(session, "first") is None


def test_two_uploads_at_the_same_moment(engine, session):
    user_id = add_user(session).id

    def upload() -> str:
        key = uuid4().hex[:22]
        with Session(engine) as other:
            db.save_upload(other, user_id, key, "image/png", key.encode())
        return key

    keys = at_the_same_moment(upload)
    [(_, key, _, data)] = uploads(session)
    assert key in keys
    assert data == key.encode()


@pytest.mark.parametrize(("used", "left"), [("upload", None), ("robot", "robot")])
def test_removing_an_upload(session, used, left):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    db.save_upload(session, omer, "omers", "image/png", b"omer")
    db.save_upload(session, dana, "danas", "image/png", b"dana")
    db.set_picture(session, dana, used)

    db.delete_upload(session, dana)
    db.delete_upload(session, dana)  # there is none now
    assert choices(session, dana) == (None, left)
    assert db.upload_key(session, dana) is None
    assert choices(session, omer) == (None, "upload")
    assert db.upload_key(session, omer) == "omers"


def test_deleting_a_user_deletes_the_upload(session):
    user = add_user(session)
    db.save_upload(session, user.id, "key", "image/png", b"data")
    session.delete(user)
    session.commit()
    assert uploads(session) == []


def test_an_upload_of_another_type_is_rejected(session):
    user_id = add_user(session).id
    with pytest.raises(IntegrityError):
        db.save_upload(session, user_id, "key", "text/html", b"data")


def test_leaderboard_has_the_choices_and_never_loads_a_picture(engine, session):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    finish(session, dana, 90)
    finish(session, omer, 80)
    db.set_medal(session, dana, "good")
    db.save_upload(session, dana, "key", "image/png", b"data")

    statements = []
    event.listen(
        engine, "before_cursor_execute", lambda *args: statements.append(args[2])
    )
    rows = db.leaderboard(session)
    db.upload_key(session, dana)
    assert [(row.medal, row.picture, row.upload_key) for row in rows] == [
        ("good", "upload", "key"),
        (None, None, None),
    ]
    assert len(statements) == 2  # one for the leaderboard, for any number of players
    assert not any("uploads.data" in statement for statement in statements)
    db.find_upload(session, "key")
    assert "uploads.data" in statements[-1]  # the check above can fail


# The store


def bought(session, user_id: int) -> list[tuple[str, int]]:
    return sorted(tuple(row) for row in db.list_purchases(session, user_id))


def test_purchases_and_the_frame_belong_to_one_user(session):
    dana, omer = add_user(session, "Dana").id, add_user(session, "Omer").id
    db.add_purchase(session, dana, "bug", 40, NOON)
    db.add_purchase(session, dana, "radar", 90, NOON)
    db.add_purchase(session, omer, "bug", 35, NOON)
    db.set_frame(session, dana, "gold-frame")
    assert bought(session, dana) == [("bug", 40), ("radar", 90)]
    assert bought(session, omer) == [("bug", 35)]
    frames = select(User.frame).order_by(User.id)
    assert session.scalars(frames).all() == ["gold-frame", None]
    db.set_frame(session, dana, None)
    assert session.scalars(frames).all() == [None, None]


def test_the_time_of_a_purchase_is_saved_as_utc(session):
    user_id = add_user(session).id
    time = datetime(2026, 1, 2, 14, 0, tzinfo=timezone(timedelta(hours=2)))
    db.add_purchase(session, user_id, "bug", 40, time)
    session.expunge_all()
    saved = session.scalars(select(Purchase.bought_at)).one()
    assert (saved, saved.tzinfo) == (NOON, UTC)


@pytest.mark.parametrize(("item", "price"), [("radar", 0), ("radar", -1), ("bug", 40)])
def test_a_purchase_that_fails_leaves_nothing(session, caplog, item, price):
    user_id = add_user(session).id
    db.add_purchase(session, user_id, "bug", 40, NOON)
    with pytest.raises(db.PurchaseFailed) as failed:
        db.add_purchase(session, user_id, item, price, NOON)
    assert caplog.messages == ["a purchase was not saved: IntegrityError"]
    assert failed.value.__cause__ is None and str(failed.value) == ""
    assert bought(session, user_id) == [("bug", 40)]
    db.add_purchase(session, user_id, "siren", 80, NOON)  # the session still works
    assert bought(session, user_id) == [("bug", 40), ("siren", 80)]


def test_deleting_a_user_deletes_the_purchases(session):
    user, omer = add_user(session), add_user(session, "Omer").id
    db.add_purchase(session, user.id, "bug", 40, NOON)
    db.add_purchase(session, omer, "bug", 40, NOON)
    session.delete(user)
    session.commit()
    assert session.scalars(select(Purchase.user_id)).all() == [omer]


def test_the_lock_changes_nothing(session):
    user_id = add_user(session).id
    db.set_frame(session, user_id, "neon-frame")
    db.lock_user(session, user_id)
    session.commit()
    assert session.scalars(select(User.frame)).one() == "neon-frame"


def test_leaderboard_has_the_frame(session):
    user_id = add_user(session).id
    finish(session, user_id, 90)
    db.set_frame(session, user_id, "neon-frame")
    assert [row.frame for row in db.leaderboard(session)] == ["neon-frame"]
