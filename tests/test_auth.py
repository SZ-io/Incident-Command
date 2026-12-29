"""Accounts, tokens and who may play a run (accounts and runs specs).

These tests use the real path: a migrated SQLite file and real tokens.
"""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from hashlib import sha256
from uuid import uuid4

import pytest
from alembic import command
from argon2 import Type, extract_parameters
from argon2.exceptions import InvalidHashError
from fastapi.testclient import TestClient
from helpers import ALEMBIC, at_the_same_moment
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import auth
from app.auth import passwords
from app.db import Token, User
from app.main import app

PASSWORD = "correct-horse"
STORY_ID = "cicd-token-leak"
JSON = {"Content-Type": "application/json"}


@pytest.fixture
def database(engine):
    command.upgrade(ALEMBIC, "head")
    return engine


@pytest.fixture
def client(database) -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


@pytest.fixture
def session(database) -> Iterator[Session]:
    with Session(database) as session:
        yield session


def register(client: TestClient, username: str = "Dana", password: str = PASSWORD):
    return client.post(
        "/api/register", json={"username": username, "password": password}
    )


def login(client: TestClient, username: str = "Dana", password: str = PASSWORD):
    return client.post("/api/login", json={"username": username, "password": password})


def bearer(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def new_login(client: TestClient, username: str = "Dana") -> dict[str, str]:
    """Register this user and log in. Returns the header with the token."""
    assert register(client, username).status_code == 201
    return bearer(login(client, username).json()["token"])


def start(client: TestClient, headers: dict[str, str] | None = None):
    return client.post("/api/runs", json={"story_id": STORY_ID}, headers=headers)


def read(client: TestClient, run_id: object, headers: dict[str, str] | None = None):
    return client.get(f"/api/runs/{run_id}", headers=headers)


def choose(client: TestClient, run_id: object, headers: dict[str, str] | None = None):
    return client.post(
        f"/api/runs/{run_id}/choices",
        json={"turn": 1, "option": "A"},
        headers=headers,
    )


def assert_not_logged_in(response) -> None:
    assert response.status_code == 401
    assert response.json() == {"detail": "not logged in"}
    assert response.headers["WWW-Authenticate"] == "Bearer"


def usernames(session: Session) -> list[str]:
    return list(session.scalars(select(User.username)))


# Registration


def test_check_1_register_and_duplicate(client):
    response = register(client)
    assert (response.status_code, response.json()) == (201, {"username": "Dana"})

    again = register(client, password="other-pass1")
    assert (again.status_code, again.json()) == (409, {"detail": "username is taken"})

    assert login(client).status_code == 200
    assert login(client, password="other-pass1").status_code == 401


def test_check_1_two_registrations_at_the_same_moment(client, session):
    responses = at_the_same_moment(lambda: register(client))
    assert sorted(response.status_code for response in responses) == [201, 409]
    assert usernames(session) == ["Dana"]


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("ab", PASSWORD),
        ("a" * 21, PASSWORD),
        ("Da na", PASSWORD),
        ("Danaא", PASSWORD),
        ("Dana\n", PASSWORD),
        ("Dana", "a" * 7),
        ("Dana", "a" * 65),
    ],
)
def test_invalid_username_or_password(client, session, username, password):
    assert register(client, username, password).status_code == 422
    assert usernames(session) == []


@pytest.mark.parametrize("username", ["abc", "a" * 20])
@pytest.mark.parametrize("password", ["a" * 8, "a" * 64])
def test_shortest_and_longest_are_accepted(client, username, password):
    assert register(client, username, password).status_code == 201
    assert login(client, username, password).status_code == 200


def test_username_in_different_case(client):
    register(client, "Dana")
    assert register(client, "dana").status_code == 409
    for username in ("Dana", "dana"):
        response = login(client, username)
        assert (response.status_code, response.json()["username"]) == (200, "Dana")


def test_password_of_64_hebrew_letters(client):
    assert register(client, password="א" * 64).status_code == 201
    assert login(client, password="א" * 64).status_code == 200
    assert login(client, password="א" * 63 + "ב").status_code == 401


def test_spaces_in_a_password(client):
    register(client, password=f" {PASSWORD} ")
    assert login(client, password=PASSWORD).status_code == 401
    assert login(client, password=f" {PASSWORD} ").status_code == 200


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


# Login


def test_check_3_wrong_then_correct_password(client):
    register(client)
    wrong = login(client, password="wrong-pass")
    assert wrong.status_code == 401
    assert wrong.json() == {"detail": "wrong username or password"}

    before = datetime.now(UTC)
    right = login(client)
    assert right.status_code == 200
    assert right.json().keys() == {"token", "username", "expires_at"}
    expires_at = datetime.fromisoformat(right.json()["expires_at"])
    assert timedelta(0) <= expires_at - before - auth.TOKEN_LIFE < timedelta(minutes=1)
    assert start(client, bearer(right.json()["token"])).status_code == 201


class CountingHasher:
    def __init__(self, hasher) -> None:
        self.hasher = hasher
        self.checks = 0

    def verify(self, *args) -> bool:
        self.checks += 1
        return self.hasher.verify(*args)


@pytest.mark.parametrize(
    ("username", "password"),
    [
        ("Omer", PASSWORD),
        ("Da\0na", PASSWORD),
        ("Dana\n", PASSWORD),
        ("Dana", "short"),
        ("Dana", "a" * 100_000),
    ],
)
def test_unknown_username_looks_like_a_wrong_password(
    client, monkeypatch, username, password
):
    register(client)
    hasher = CountingHasher(passwords.HASHER)
    monkeypatch.setattr(passwords, "HASHER", hasher)

    wrong = login(client, password="wrong-pass")
    assert hasher.checks == 1
    unknown = login(client, username, password)
    assert hasher.checks == 2

    assert unknown.status_code == wrong.status_code == 401
    assert unknown.content == wrong.content
    assert unknown.headers == wrong.headers


# Tokens


@pytest.mark.parametrize(
    ("age", "status"),
    [
        (timedelta(hours=24, seconds=1), 401),
        (timedelta(hours=24, seconds=-1), 201),
    ],
    ids=["expired", "not expired"],
)
def test_token_expires_after_24_hours(client, session, age, status):
    register(client)
    old = auth.login(session, "Dana", PASSWORD, now=datetime.now(UTC) - age)
    assert start(client, bearer(old.token)).status_code == status


def test_token_is_rejected_at_exactly_24_hours(session):
    auth.register(session, "Dana", PASSWORD)
    now = datetime(2026, 1, 2, 3, 4, tzinfo=UTC)
    token = auth.login(session, "Dana", PASSWORD, now=now).token
    end = now + timedelta(hours=24)
    assert auth.user_for_token(session, token, now=end) is None
    just_before = end - timedelta(microseconds=1)
    assert auth.user_for_token(session, token, now=just_before).username == "Dana"


@pytest.mark.parametrize(
    "headers",
    [{}, bearer("never-issued"), {"Authorization": "Basic RGFuYTpwYXNz"}],
    ids=["missing", "unknown", "basic"],
)
def test_missing_or_invalid_token(client, headers):
    assert_not_logged_in(start(client, headers))


def test_server_restart_keeps_the_login(database):
    with TestClient(app) as client:
        headers = new_login(client)
    with TestClient(app) as client:
        assert start(client, headers).status_code == 201


def test_token_after_logout(client):
    headers = new_login(client)
    response = client.post("/api/logout", headers=headers)
    assert (response.status_code, response.content) == (204, b"")
    assert_not_logged_in(start(client, headers))


def test_logout_keeps_the_other_login(client):
    first = new_login(client)
    second = bearer(login(client).json()["token"])
    client.post("/api/logout", headers=first)
    assert start(client, second).status_code == 201


def test_logout_without_login(client):
    assert_not_logged_in(client.post("/api/logout"))


def test_token_of_a_deleted_user(client, session):
    headers = new_login(client)
    session.delete(session.scalars(select(User)).one())
    session.commit()
    assert_not_logged_in(start(client, headers))
    assert session.scalars(select(Token)).all() == []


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


# Error answers


def test_too_short_password_is_not_repeated(client):
    response = register(client, password="secret7")
    assert response.status_code == 422
    [error] = response.json()["detail"]
    assert error.keys() == {"type", "loc", "msg"}
    assert error["loc"] == ["body", "password"]
    assert "at least 8" in error["msg"]
    assert "secret7" not in response.text


@pytest.mark.parametrize("route", ["register", "login"])
def test_password_is_not_repeated_when_the_username_is_missing(client, route):
    response = client.post(f"/api/{route}", json={"password": PASSWORD})
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "username"]
    assert PASSWORD not in response.text


def test_password_that_is_not_valid_text(client):
    body = r'{"username": "Dana", "password": "secret\ud800horse"}'
    response = client.post("/api/register", content=body, headers=JSON)
    assert response.status_code == 422
    for part in ("secret", "ud800", "horse"):
        assert part not in response.text


def test_login_with_a_password_that_is_not_valid_text(client):
    """No account can have it, so it is a normal 401, also when the name exists."""
    register(client)
    body = r'{"username": "Dana", "password": "secret\ud800horse"}'
    response = client.post("/api/login", content=body, headers=JSON)
    wrong = login(client, password="wrong-pass")
    assert (response.status_code, response.content) == (401, wrong.content)


def test_errors_of_other_routes_do_not_repeat_the_input(client):
    body = {"story_id": STORY_ID, "password": PASSWORD}
    response = client.post("/api/runs", json=body, headers=new_login(client))
    assert response.status_code == 422
    assert PASSWORD not in response.text


# Who may play a run


def test_check_4_start_without_login(client, monkeypatch):
    added = []
    monkeypatch.setattr(app.state.runs, "add", added.append)
    assert_not_logged_in(start(client))
    assert added == []


def test_read_or_continue_without_login(client):
    headers = new_login(client)
    run = start(client, headers).json()
    assert_not_logged_in(read(client, run["id"]))
    assert_not_logged_in(choose(client, run["id"]))
    assert read(client, run["id"], headers).json() == run


def test_story_list_without_login(client):
    response = client.get("/api/stories")
    assert response.status_code == 200
    assert STORY_ID in [story["id"] for story in response.json()]


def test_another_users_run_looks_like_an_unknown_run(client):
    dana, omer = new_login(client, "Dana"), new_login(client, "Omer")
    run = start(client, dana).json()
    for request in (read, choose):
        theirs = request(client, run["id"], omer)
        unknown = request(client, uuid4(), omer)
        assert theirs.status_code == unknown.status_code == 404
        assert theirs.json() == unknown.json() == {"detail": "run not found"}
    assert read(client, run["id"], dana).json() == run


def test_login_is_checked_before_the_run_id_and_the_fields(client):
    assert_not_logged_in(read(client, "not-an-id"))
    assert_not_logged_in(client.post("/api/runs", json={"wrong": 1}))
    assert_not_logged_in(client.post("/api/runs/not-an-id/choices", json={}))
    # The body is read first, so broken JSON is 422 even without a token.
    broken = client.post("/api/runs", content="{", headers=JSON)
    assert broken.status_code == 422
