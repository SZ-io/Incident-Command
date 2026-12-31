"""The OpenRouter client (live-ai spec). No test opens a connection or uses a real key."""

import asyncio
import json
import logging
import os
import socket
import subprocess
import sys
import traceback
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from helpers import new_login, play

from app.llm import AIClient, AIError, Settings, client, load_settings
from app.llm.__main__ import main as manual_command
from app.main import app

KEY = "sk-or-v1-" + "0123456789abcdef" * 4
MODEL = "maker/model"
PROMPT = "PROMPT-that-nobody-may-see"
ANSWER = "ANSWER-that-nobody-may-log"
SCHEMA = {"type": "object", "title": "SCHEMA-1"}
# What the service sends back in every error: it repeats the key and the prompt.
LEAK = f"{KEY} {PROMPT} {ANSWER}"


def good(**changes) -> dict:
    return {
        "model": LEAK,
        "choices": [{"finish_reason": "stop", "message": {"content": ANSWER}}],
        "usage": {"prompt_tokens": 12, "completion_tokens": 3, "cost": 0.0001},
    } | changes


def choice(**changes) -> dict:
    return good(choices=[good()["choices"][0] | changes])


def failure(code=None, source=None) -> dict:
    error = {"message": LEAK, "metadata": {"limit_source": source, "raw": LEAK}}
    return {"error": error | ({"code": code} if code is not None else {})}


async def ask(handler, settings=None):
    ai = AIClient(settings or Settings(KEY, MODEL), httpx.MockTransport(handler))
    try:
        return await ai.complete(
            [{"role": "user", "content": PROMPT}], temperature=0.4, schema=SCHEMA
        )
    finally:
        await ai.aclose()


def reply(status=200, body=None, headers=None):
    """A handler that always gives this answer. A body of bytes is sent as it is."""
    content = body if isinstance(body, bytes) else json.dumps(body).encode()
    return lambda request: httpx.Response(status, content=content, headers=headers)


def failed(handler) -> AIError:
    with pytest.raises(AIError) as caught:
        asyncio.run(ask(handler))
    return caught.value


def linked(error: BaseException | None) -> list[BaseException]:
    """The error and everything that Python attached to it."""
    if error is None:
        return []
    return [error, *linked(error.__cause__), *linked(error.__context__)]


def assert_safe(error: AIError, log: str) -> None:
    assert linked(error) == [error]
    trace = traceback.TracebackException.from_exception(error, capture_locals=True)
    seen = "\n".join([str(error), repr(error), repr(vars(error)), *trace.format(), log])
    assert "in complete" in seen  # the frame that had the prompt
    for secret in (KEY, KEY[9:], PROMPT, ANSWER):
        assert secret not in seen
    assert str(error) == client.MESSAGES[error.kind]


# The request and a good answer


def test_request_body():
    seen = []

    def handler(request):
        seen.append(request)
        return httpx.Response(200, json=good())

    asyncio.run(ask(handler))
    [request] = seen
    assert (request.method, str(request.url)) == (
        "POST",
        "https://openrouter.ai/api/v1/chat/completions",
    )
    assert request.headers["Authorization"] == f"Bearer {KEY}"
    assert json.loads(request.content) == {
        "model": MODEL,
        "messages": [{"role": "user", "content": PROMPT}],
        "temperature": 0.4,
        "max_tokens": 2000,
        "reasoning": {"enabled": False},
        "provider": {
            "require_parameters": True,
            "max_price": {"prompt": 0.3, "completion": 1.2},
        },
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "answer", "strict": True, "schema": SCHEMA},
        },
    }


def test_good_answer(caplog):
    caplog.set_level(logging.DEBUG)
    answer = asyncio.run(ask(reply(body=good())))
    assert (answer.text, answer.model) == (ANSWER, MODEL)
    assert (answer.input_tokens, answer.output_tokens, answer.cost) == (12, 3, 0.0001)
    assert answer.seconds >= 0
    assert "model maker/model" in caplog.text
    assert "12 tokens in, 3 tokens out, cost $0.0001" in caplog.text
    for secret in (KEY, PROMPT, ANSWER):
        assert secret not in caplog.text + repr(answer)


@pytest.mark.parametrize("usage", [None, [], {}, {"cost": LEAK, "prompt_tokens": LEAK}])
def test_answer_without_a_usable_usage(usage, caplog):
    caplog.set_level(logging.DEBUG)
    answer = asyncio.run(ask(reply(body=good(usage=usage))))
    assert (answer.text, answer.input_tokens, answer.cost) == (ANSWER, None, None)
    assert KEY not in caplog.text


# Every kind of error


def broken_connection(request):
    raise httpx.ConnectError(LEAK, request=request)


def broken_reading(request):
    raise httpx.ReadError(LEAK, request=request)


SECONDS = {"Retry-After": "7"}
STOP = {"X-Should-Retry": "false"}
FLIGHT = "openrouter_in_flight_budget"
DEEP = b"[" * 200_000
HUGE = json.dumps(choice(message={"content": ANSWER * 100_000})).encode()

# id: (handler, kind, can_retry, status, retry_after)
ERRORS = {
    "no connection": (broken_connection, "network", True, None, None),
    "lost connection": (broken_reading, "network", True, None, None),
    "408": (reply(408, failure()), "timeout", True, 408, None),
    "401": (reply(401, failure()), "key", False, 401, None),
    "402": (reply(402, failure()), "credit", False, 402, None),
    "402 other": (reply(402, failure(source="x")), "credit", False, 402, None),
    "402 budget": (
        reply(402, failure(source=FLIGHT), SECONDS),
        "busy",
        True,
        402,
        7,
    ),
    "403": (reply(403, failure()), "refused", False, 403, None),
    "403 list": (reply(403, failure(source=[])), "refused", False, 403, None),
    "429": (reply(429, failure(), SECONDS), "busy", True, 429, 7),
    "429 no time": (reply(429, failure()), "busy", True, 429, None),
    "429 date": (
        reply(429, failure(), {"Retry-After": "Thu, 31 Dec 2026 23:59:59 GMT"}),
        "busy",
        True,
        429,
        None,
    ),
    "429 stop": (reply(429, failure(), STOP), "busy", False, 429, None),
    "400": (reply(400, failure()), "request", False, 400, None),
    "404": (reply(404, failure()), "request", False, 404, None),
    "500": (reply(500, LEAK), "unavailable", True, 500, None),
    "502 not JSON": (reply(502, LEAK.encode()), "unavailable", True, 502, None),
    "503": (reply(503, failure()), "unavailable", True, 503, None),
    "200 with 401": (reply(body=failure(401)), "key", False, 401, None),
    "200 with 429": (reply(body=failure(429), headers=SECONDS), "busy", True, 429, 7),
    "200 with 402 budget": (
        reply(body=failure(402, FLIGHT)),
        "busy",
        True,
        402,
        None,
    ),
    "200 with 502": (reply(body=failure(502)), "unavailable", True, 502, None),
    "200 no code": (reply(body=failure()), "unavailable", True, 200, None),
    "200 odd code": (reply(body=failure(LEAK)), "unavailable", True, 200, None),
    "200 text error": (reply(body={"error": LEAK}), "unavailable", True, 200, None),
    "200 error in choice": (
        reply(body=choice(**failure(403))),
        "refused",
        False,
        403,
        None,
    ),
    "finish error": (
        reply(body=choice(finish_reason="error")),
        "unavailable",
        True,
        200,
        None,
    ),
    "filter": (
        reply(body=choice(finish_reason="content_filter")),
        "refused",
        True,
        200,
        None,
    ),
    "cut off": (
        reply(body=choice(finish_reason="length")),
        "cut_off",
        True,
        200,
        None,
    ),
    "null text": (
        reply(body=choice(message={"content": None})),
        "empty",
        True,
        200,
        None,
    ),
    "blank text": (
        reply(body=choice(message={"content": " \n"})),
        "empty",
        True,
        200,
        None,
    ),
    "no message": (reply(body=choice(message=None)), "empty", True, 200, None),
    "not JSON": (reply(body=LEAK.encode()), "bad_response", True, 200, None),
    "no body": (reply(body=b""), "bad_response", True, 200, None),
    "not UTF-8": (reply(body=b"\xff\xfe\xfa"), "bad_response", True, 200, None),
    "deep JSON": (reply(body=DEEP), "bad_response", True, 200, None),
    "list": (reply(body=[LEAK]), "bad_response", True, 200, None),
    "no choice": (reply(body=good(choices=[])), "bad_response", True, 200, None),
    "odd choice": (reply(body=good(choices=[LEAK])), "bad_response", True, 200, None),
    "huge": (reply(body=HUGE), "bad_response", True, 200, None),
    "redirect": (
        reply(302, LEAK, {"Location": "https://example.com/"}),
        "bad_response",
        True,
        302,
        None,
    ),
} | {
    f"403 {source}": (
        reply(403, failure(source=f"openrouter_{source}")),
        "credit",
        False,
        403,
        None,
    )
    for source in ("key_limit", "guardrail_budget", "workspace_budget")
}


@pytest.mark.parametrize("case", ERRORS)
def test_every_error(case, caplog):
    caplog.set_level(logging.DEBUG)
    handler, *expected = ERRORS[case]
    error = failed(handler)
    assert [error.kind, error.can_retry, error.status, error.retry_after] == expected
    assert_safe(error, caplog.text)
    assert f"AI call failed: {error.kind}, status {error.status}" in caplog.text


def test_every_kind_has_a_test():
    assert {kind for _, kind, *_ in ERRORS.values()} == set(client.MESSAGES)
    assert len(client.MESSAGES) == 11


def test_the_loggers_that_would_show_the_key_are_quiet():
    # With DEBUG for everything, httpcore logs the headers of a request.
    for name in ("httpx", "httpcore.connection", "httpcore.http11"):
        assert not logging.getLogger(name).isEnabledFor(logging.INFO)


# Time limit, cancelling, redirect and proxy


async def silence(request):
    await asyncio.Event().wait()


class Drip(httpx.AsyncByteStream):
    async def __aiter__(self):
        while True:
            yield b" "
            await asyncio.sleep(0.001)


@pytest.mark.parametrize(
    "handler", [silence, lambda request: httpx.Response(200, stream=Drip())]
)
def test_slow_answer_is_stopped(handler, monkeypatch, caplog):
    assert client.TIMEOUT == 20
    monkeypatch.setattr(client, "TIMEOUT", 0.02)
    caplog.set_level(logging.DEBUG)
    error = failed(handler)
    assert (error.kind, error.can_retry, error.status) == ("timeout", True, None)
    assert_safe(error, caplog.text)


def test_cancelled_call(caplog):
    caplog.set_level(logging.DEBUG)
    stopped = []
    started = asyncio.Event()

    async def handler(request):
        started.set()
        try:
            await asyncio.Event().wait()
        except asyncio.CancelledError:
            stopped.append(True)
            raise

    async def cancel() -> bool:
        task = asyncio.create_task(ask(handler))
        await started.wait()
        task.cancel()
        await asyncio.gather(task, return_exceptions=True)
        return task.cancelled()  # not turned into an AIError, or nothing could stop it

    assert asyncio.run(cancel())
    assert stopped == [True]
    for secret in (KEY, PROMPT):
        assert secret not in caplog.text


def test_redirect_is_not_followed():
    asked = []

    def handler(request):
        asked.append(request.url.host)
        return httpx.Response(307, headers={"Location": "https://example.com/"})

    assert failed(handler).kind == "bad_response"
    assert asked == ["openrouter.ai"]


def test_proxy_of_the_environment_is_not_used(monkeypatch):
    for name in ("HTTPS_PROXY", "ALL_PROXY"):
        monkeypatch.setenv(name, "http://proxy.invalid:9")
    looked_up = []

    def lookup(host, *args, **kwargs):
        looked_up.append(host)
        raise OSError("not in a test")

    monkeypatch.setattr(socket, "getaddrinfo", lookup)

    async def call():
        ai = AIClient(Settings(KEY, MODEL))  # with the real transport
        try:
            await ai.complete([], temperature=0.4, schema={})
        finally:
            await ai.aclose()

    with pytest.raises(AIError) as caught:
        asyncio.run(call())
    assert caught.value.kind == "network"
    assert set(looked_up) <= {"openrouter.ai", b"openrouter.ai"}
    assert looked_up


# Settings


@pytest.fixture
def env(monkeypatch, tmp_path):
    """Sets the two variables. None removes one. The real .env is never read."""
    monkeypatch.setattr(client, "ENV_FILE", tmp_path / ".env")

    def change(key, model=None):
        for name, value in {
            "OPENROUTER_API_KEY": key,
            "OPENROUTER_MODEL": model,
        }.items():
            if value is None:
                monkeypatch.delenv(name)
            else:
                monkeypatch.setenv(name, value)

    return change


BAD_KEYS = [None, "", "  ", "abc", KEY[:-1], KEY + "0", KEY.upper(), f"{KEY}\n{KEY}"]


@pytest.mark.parametrize("key", BAD_KEYS)
def test_no_usable_key(key, env, caplog):
    env(key)
    assert load_settings() is None
    [record] = caplog.records
    assert record.levelname == "WARNING"
    assert "OPENROUTER_API_KEY" in record.getMessage()
    if key and key.strip():
        assert key not in caplog.text
        assert KEY[9:30] not in caplog.text


@pytest.mark.parametrize("key", [None, "", KEY[:-1]])
def test_the_app_and_the_offline_game_work_without_a_usable_key(
    key, env, database, caplog
):
    env(key)
    caplog.set_level(logging.DEBUG)
    with TestClient(app) as browser:
        assert browser.get("/health").status_code == 200
        run = play(browser, new_login(browser), "AAC")
    assert run["status"] == "finished"
    assert KEY[9:30] not in caplog.text


@pytest.mark.parametrize("model", [None, "", "  "])
def test_default_model(model, env, caplog):
    env(f" {KEY}\n", model)
    settings = load_settings()
    assert settings == Settings(KEY, "deepseek/deepseek-v4.1-flash")
    assert KEY[9:] not in repr(settings)
    assert not caplog.records


def test_model_setting(env):
    env(KEY, " qwen/qwen4-35b-a3b ")
    assert load_settings().model == "qwen/qwen4-35b-a3b"


def test_settings_come_from_the_env_file_too(env, tmp_path):
    env(None)
    (tmp_path / ".env").write_text(f"OPENROUTER_API_KEY={KEY}\n", encoding="utf-8")
    assert load_settings().key == KEY


# The manual command


@pytest.fixture
def no_ci(monkeypatch):
    monkeypatch.delenv("CI", raising=False)


def pretend(handler):
    return lambda settings: AIClient(settings, httpx.MockTransport(handler))


def test_manual_command_shows_the_numbers(env, no_ci, capsys):
    env(KEY, MODEL)
    assert manual_command(pretend(reply(body=good()))) == 0
    printed = capsys.readouterr().out
    for part in ("maker/model", "Time:", "12 in, 3 out", "$0.0001"):
        assert part in printed
    assert KEY not in printed


def test_manual_command_shows_the_kind_of_error(env, no_ci, capsys):
    env(KEY, MODEL)
    assert manual_command(pretend(reply(401, failure()))) == 1
    printed = capsys.readouterr().out
    assert "Failed: key (status 401)" in printed
    assert KEY not in printed


@pytest.mark.parametrize("ci", ["true", ""])
def test_manual_command_stops_in_ci(ci, env, monkeypatch, capsys):
    env(KEY, MODEL)
    monkeypatch.setenv("CI", ci)
    assert manual_command(lambda settings: pytest.fail("a client was made")) == 1
    assert "CI" in capsys.readouterr().out


def test_manual_command_without_a_key(env, no_ci):
    env("abc")
    assert manual_command(lambda settings: pytest.fail("a client was made")) == 1


# The guard of conftest.py

# Both addresses lead nowhere, also if the guard is broken.
GUARDED = """
import asyncio

import pytest

from app.llm import AIClient, AIError, Settings, client


@pytest.mark.parametrize("host", ["127.0.0.1:9", "nobody.invalid"])
def test_hides_the_error(host, monkeypatch):
    monkeypatch.setattr(client, "URL", f"https://{host}/")
    try:
        asyncio.run(AIClient(Settings("x")).complete([], temperature=0, schema={}))
    except AIError as error:
        assert error.kind == "network"


def test_opens_nothing():
    pass
"""


def test_a_test_that_opens_a_connection_fails(tmp_path):
    file = tmp_path / "test_guarded.py"
    file.write_text(GUARDED, encoding="utf-8")
    root = Path(__file__).parent.parent
    run = subprocess.run(
        [sys.executable, "-m", "pytest", "-p", "conftest", "-p", "no:cacheprovider"]
        + ["--rootdir", str(tmp_path), "-c", os.devnull, str(file)],
        env={"PATH": os.environ["PATH"], "PYTHONPATH": f"{root}:{root / 'tests'}"},
        cwd=tmp_path,
        capture_output=True,
        check=False,
        text=True,
        timeout=60,
    )
    assert run.returncode == 1, run.stdout + run.stderr
    assert "3 passed, 2 errors" in run.stdout.replace("1 warning, ", "")
    assert run.stdout.count("Failed: the test tried to open a network connection") >= 2
