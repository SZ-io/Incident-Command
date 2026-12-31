import os

# These could send a connection to another server than the URL says.
for name in [name for name in os.environ if name.startswith("PG")]:
    del os.environ[name]
# Set before any app code runs, so tests never use DATABASE_URL from .env.
os.environ["DATABASE_URL"] = "sqlite://"
# The same for the key and the model: no test can make a real AI call.
os.environ["OPENROUTER_API_KEY"] = ""
os.environ["OPENROUTER_MODEL"] = ""

import socket

import pytest
from alembic import command
from argon2 import PasswordHasher
from argon2.profiles import CHEAPEST
from helpers import ALEMBIC, postgres_server
from sqlalchemy import URL, create_engine, text

from app.auth import passwords
from app.db import get_engine

TEST_DATABASE = "ic_test_run"  # the only database that a test drops


def pytest_configure(config):
    config.addinivalue_line("markers", "sqlite_only: not run on Postgres")
    config.postgres = None
    if url := os.environ.get("TEST_POSTGRES_URL"):
        try:
            config.postgres = postgres_server(url)
        except ValueError as error:
            pytest.exit(f"TEST_POSTGRES_URL: {error}", returncode=4)


def pytest_collection_modifyitems(config, items):
    """On Postgres, run only the tests that use the database."""
    if config.postgres is None:
        return
    chosen = [
        item
        for item in items
        if "engine" in item.fixturenames and not item.get_closest_marker("sqlite_only")
    ]
    config.hook.pytest_deselected(items=[i for i in items if i not in chosen])
    items[:] = chosen


def empty_postgres(server: URL) -> URL:
    """A new, empty database on the test server."""
    admin = create_engine(server, isolation_level="AUTOCOMMIT")
    with admin.connect() as connection:
        # FORCE: a test can leave a transaction open, and the drop would wait for it.
        connection.execute(
            text(f"DROP DATABASE IF EXISTS {TEST_DATABASE} WITH (FORCE)")
        )
        connection.execute(text(f"CREATE DATABASE {TEST_DATABASE}"))
    admin.dispose()
    return server.set(database=TEST_DATABASE)


@pytest.fixture(autouse=True)
def no_connections(monkeypatch):
    """No test opens a network connection. One that tries fails, also if the code under
    test hides the error. Postgres is not affected: its driver has its own connections.
    """
    tried = []

    def refuse(*address, **_):
        tried.append(address)
        raise OSError("a test must not open a network connection")

    def connect(self, address):
        refuse(address)

    monkeypatch.setattr(socket, "getaddrinfo", refuse)
    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect)
    yield
    if tried:
        pytest.fail(f"the test tried to open a network connection: {tried}")


@pytest.fixture(autouse=True)
def real_hasher(monkeypatch) -> PasswordHasher:
    """Every test hashes with the cheapest settings. Returns the real hasher."""
    real = passwords.HASHER
    cheap = PasswordHasher.from_parameters(CHEAPEST)
    monkeypatch.setattr(passwords, "HASHER", cheap)
    monkeypatch.setattr(passwords, "NOTHING_HASH", cheap.hash(passwords.NOTHING))
    return real


@pytest.fixture
def engine(request, tmp_path, monkeypatch):
    """An empty database that both the app and Alembic use."""
    if server := request.config.postgres:
        url = empty_postgres(server).render_as_string(hide_password=False)
    else:
        url = f"sqlite:///{tmp_path / 'test.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    get_engine.cache_clear()
    engine = get_engine()
    yield engine
    engine.dispose()
    get_engine.cache_clear()


@pytest.fixture
def database(engine):
    """The same database with the real tables."""
    command.upgrade(ALEMBIC, "head")
    return engine
