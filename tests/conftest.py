import os

# Set before any app code runs, so tests never use DATABASE_URL from .env.
os.environ["DATABASE_URL"] = "sqlite://"

import pytest
from alembic import command
from argon2 import PasswordHasher
from argon2.profiles import CHEAPEST
from helpers import ALEMBIC

from app.auth import passwords
from app.db import get_engine


@pytest.fixture(autouse=True)
def real_hasher(monkeypatch) -> PasswordHasher:
    """Every test hashes with the cheapest settings. Returns the real hasher."""
    real = passwords.HASHER
    cheap = PasswordHasher.from_parameters(CHEAPEST)
    monkeypatch.setattr(passwords, "HASHER", cheap)
    monkeypatch.setattr(passwords, "NOTHING_HASH", cheap.hash(passwords.NOTHING))
    return real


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
def database(engine):
    """The same file with the real tables."""
    command.upgrade(ALEMBIC, "head")
    return engine
