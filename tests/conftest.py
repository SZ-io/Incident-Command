import os

# Set before any app code runs, so tests never use DATABASE_URL from .env.
os.environ["DATABASE_URL"] = "sqlite://"

import pytest

from app.db import get_engine


@pytest.fixture
def engine(tmp_path, monkeypatch):
    """An empty SQLite file that both the app and Alembic use."""
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    get_engine.cache_clear()
    engine = get_engine()
    yield engine
    engine.dispose()
    get_engine.cache_clear()
