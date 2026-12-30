"""Engine and session, configured by DATABASE_URL."""

import os
from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import URL, Engine, create_engine, event, make_url
from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_URL = f"sqlite:///{ROOT / 'incident_command.db'}"


def database_url() -> URL:
    """DATABASE_URL from the environment, then .env, then a local SQLite file.

    Returned as a URL object because its string form hides the password.
    """
    load_dotenv(ROOT / ".env")  # does not override variables that are already set
    url = make_url(os.environ.get("DATABASE_URL", "").strip() or DEFAULT_URL)
    if url.drivername in {"postgres", "postgresql"}:  # the form Neon gives out
        url = url.set(drivername="postgresql+psycopg")
    return url


def make_engine(url: URL) -> Engine:
    # The browser gives up after 15 seconds, so the server gives up earlier.
    # SQLite does not know this setting.
    postgres = url.get_backend_name() == "postgresql"
    connect_args = {"connect_timeout": 10} if postgres else {}
    # pre_ping: Neon drops idle connections, so check one before using it.
    # hide_parameters: a failed query must not write a password hash to the log.
    engine = create_engine(
        url, pool_pre_ping=True, connect_args=connect_args, hide_parameters=True
    )
    if engine.dialect.name == "sqlite":

        @event.listens_for(engine, "connect")
        def enable_foreign_keys(connection, _record):
            connection.execute("PRAGMA foreign_keys=ON")

    return engine


@lru_cache
def get_engine() -> Engine:
    return make_engine(database_url())


def get_session() -> Iterator[Session]:
    """One session per request, for use as a FastAPI dependency."""
    with Session(get_engine()) as session:
        yield session
