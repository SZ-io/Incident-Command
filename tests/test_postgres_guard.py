"""The tests can use a local test database, and never another one (ADR 0002)."""

import os
import subprocess
import sys
from pathlib import Path

import pytest
from helpers import postgres_server

GOOD = "postgresql://postgres:secret7@127.0.0.1:5433/ic_test"
NEON = "postgresql://u:secret7@ep-x.eu-central-1.aws.neon.tech/neondb?sslmode=require"


@pytest.mark.parametrize("host", ["127.0.0.1", "localhost"])
def test_local_test_database_is_accepted(host):
    server = postgres_server(GOOD.replace("127.0.0.1", host))
    assert server.drivername == "postgresql+psycopg"
    assert (server.host, server.port, server.database) == (host, 5433, "ic_test")
    assert server.password == "secret7"


@pytest.mark.parametrize(
    "url",
    [
        NEON,
        GOOD.replace("127.0.0.1", "ep-x.eu-central-1.aws.neon.tech"),
        GOOD.replace("ic_test", "neondb"),
        GOOD.replace("/ic_test", ""),
        f"{GOOD}?host=ep-x.eu-central-1.aws.neon.tech",
        f"{GOOD}?hostaddr=192.0.2.1",
        GOOD.replace(":5433", ""),
        GOOD.replace("127.0.0.1:5433", ""),
        "sqlite:///secret7/ic_test",
        "secret7",
        GOOD.replace("5433", "secret7"),  # SQLAlchemy's own error repeats this port
    ],
)
def test_any_other_address_is_refused_and_never_repeated(url):
    with pytest.raises(ValueError) as caught:
        postgres_server(url)
    assert str(caught.value) in {"not a local test database", "not a database address"}


def test_pytest_stops_before_the_first_test():
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "tests/test_health.py"],
        check=False,
        cwd=Path(__file__).parent.parent,
        env=os.environ | {"TEST_POSTGRES_URL": NEON},
        capture_output=True,
        text=True,
        timeout=60,
    )
    output = done.stdout + done.stderr
    assert done.returncode == 4
    assert "TEST_POSTGRES_URL: not a local test database" in output
    assert "passed" not in output
    assert "secret7" not in output and "neon.tech" not in output
