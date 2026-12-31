"""The client for OpenRouter (live-ai spec, ADR 0013). The only code that knows the key."""

import asyncio
import json
import logging
import os
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

import httpx
from dotenv import load_dotenv

logger = logging.getLogger(__name__)
# httpcore writes the headers of a request, and so the key, to the log at DEBUG.
for _name in ("httpx", "httpcore"):
    logging.getLogger(_name).setLevel(logging.WARNING)

ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
URL = "https://openrouter.ai/api/v1/chat/completions"
DEFAULT_MODEL = "deepseek/deepseek-v4.1-flash"
KEY_FORM = re.compile(r"sk-or-v1-[0-9a-f]{64}")

TIMEOUT = 20  # seconds for a whole call
MAX_TOKENS = 2000  # of the answer
MAX_BYTES = 1_000_000  # of the answer; 2,000 tokens are about 10 KB
MAX_PRICE = {"prompt": 0.3, "completion": 1.2}  # dollars per million tokens

# Every kind of error with its fixed message.
MESSAGES = {
    "timeout": "the AI service did not answer in time",
    "network": "the AI service could not be reached",
    "key": "the AI service did not accept the key",
    "credit": "the credit or the spend limit of the key is used up",
    "refused": "the AI service refused the request",
    "busy": "the AI service is busy",
    "request": "the AI service cannot handle this request or model",
    "unavailable": "the AI service has a problem",
    "cut_off": "the answer was cut off",
    "empty": "the answer has no text",
    "bad_response": "the answer has an unknown form",
}
NO_RETRY = {"key", "credit", "refused", "request"}

# error.metadata.limit_source of OpenRouter
RUNNING_CALLS = "openrouter_in_flight_budget"
SPENT = {
    "openrouter_key_limit",
    "openrouter_guardrail_budget",
    "openrouter_workspace_budget",
}


@dataclass(frozen=True)
class Settings:
    key: str = field(repr=False)
    model: str = DEFAULT_MODEL


def load_settings() -> Settings | None:
    """The settings from the environment, then .env. None, with one warning, without a
    usable key: then there is no live mode.
    """
    load_dotenv(ENV_FILE)  # does not override variables that are already set
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not KEY_FORM.fullmatch(key):
        problem = "does not look like a key of OpenRouter" if key else "is not set"
        logger.warning("live mode is off: OPENROUTER_API_KEY %s", problem)
        return None
    return Settings(
        key, os.environ.get("OPENROUTER_MODEL", "").strip() or DEFAULT_MODEL
    )


class AIError(Exception):
    """A failed call. It holds only fixed texts and numbers: never the key, the prompt or
    anything that the service wrote.
    """

    def __init__(
        self,
        kind: str,
        status: int | None = None,
        retry_after: float | None = None,
        can_retry: bool | None = None,
    ) -> None:
        super().__init__(MESSAGES[kind])
        self.kind = kind
        self.status = status
        self.retry_after = retry_after  # seconds, if the service asked for a pause
        self.can_retry = kind not in NO_RETRY if can_retry is None else can_retry


@dataclass(frozen=True)
class Answer:
    text: str = field(repr=False)
    model: str  # as it was asked for
    seconds: float
    input_tokens: int | None
    output_tokens: int | None
    cost: float | None  # dollars


@dataclass(frozen=True)
class Reply:
    """What came back over HTTP."""

    status: int
    headers: httpx.Headers
    content: bytes


class AIClient:
    """One for the whole server. Close it at the end."""

    def __init__(
        self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None
    ) -> None:
        self._model = settings.model
        # No proxy from the environment and no redirect: the key goes only to OpenRouter.
        self._http = httpx.AsyncClient(
            headers={"Authorization": f"Bearer {settings.key}"},
            timeout=None,  # the one limit is in _send()
            follow_redirects=False,
            trust_env=False,
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._http.aclose()

    async def complete(
        self, messages: list[dict[str, str]], *, temperature: float, schema: dict
    ) -> Answer:
        """One call, without a retry. Raises AIError, and nothing else for a bad answer."""
        body = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": MAX_TOKENS,
            "reasoning": {"enabled": False},
            "provider": {"require_parameters": True, "max_price": MAX_PRICE},
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "answer", "strict": True, "schema": schema},
            },
        }
        start = time.monotonic()
        reply = await self._send(body)
        seconds = time.monotonic() - start
        result = reply if isinstance(reply, AIError) else read(reply)
        # A traceback can show local values, so none of them may hold the prompt or the
        # reply when the error is raised.
        del messages, schema, body, reply
        if isinstance(result, AIError):
            logger.warning(
                "AI call failed: %s, status %s, model %s, %.1f s",
                result.kind,
                result.status,
                self._model,
                seconds,
            )
            raise result
        text, usage = result
        answer = Answer(
            text,
            self._model,
            seconds,
            number(usage.get("prompt_tokens")),
            number(usage.get("completion_tokens")),
            number(usage.get("cost")),
        )
        logger.info(
            "AI call: model %s, %.1f s, %s tokens in, %s tokens out, cost $%s",
            answer.model,
            seconds,
            answer.input_tokens,
            answer.output_tokens,
            answer.cost,
        )
        return answer

    async def _send(self, body: dict) -> Reply | AIError:
        """An error is returned, not raised: raised in an except block, it would hold the
        httpx error, which holds the request and so the key.
        """
        try:
            async with (
                asyncio.timeout(TIMEOUT),
                self._http.stream("POST", URL, json=body) as response,
            ):
                content = bytearray()
                async for chunk in response.aiter_bytes():
                    content += chunk
                    if len(content) > MAX_BYTES:
                        return AIError("bad_response", response.status_code)
                return Reply(response.status_code, response.headers, bytes(content))
        except TimeoutError:
            return AIError("timeout")
        except httpx.HTTPError:
            return AIError("network")


def read(reply: Reply) -> tuple[str, dict] | AIError:
    """The text and the usage of an answer, or what is wrong with it."""
    try:
        data = json.loads(reply.content)
    except (ValueError, RecursionError):
        data = None
    data = as_dict(data)
    if reply.status != 200:
        return service_error(reply.status, data.get("error"), reply.headers)
    if data.get("error"):
        return error_in_answer(data["error"], reply.headers)
    choices = data.get("choices")
    if not isinstance(choices, list) or not choices or not isinstance(choices[0], dict):
        return AIError("bad_response", 200)
    choice = choices[0]
    if choice.get("error"):
        return error_in_answer(choice["error"], reply.headers)
    match choice.get("finish_reason"):
        case "error":
            return AIError("unavailable", 200)
        case "content_filter":
            return AIError("refused", 200, can_retry=True)  # another try can pass
        case "length":
            return AIError("cut_off", 200)
    text = as_dict(choice.get("message")).get("content")
    if not isinstance(text, str) or not text.strip():
        return AIError("empty", 200)
    return text, as_dict(data.get("usage"))


def error_in_answer(error: object, headers: httpx.Headers) -> AIError:
    """An error inside an answer with status 200. Its code is the real status."""
    code = as_dict(error).get("code")
    if type(code) is not int or not 400 <= code <= 599:
        return AIError("unavailable", 200)
    return service_error(code, error, headers)


def service_error(status: int, error: object, headers: httpx.Headers) -> AIError:
    source = as_dict(as_dict(error).get("metadata")).get("limit_source")
    can_retry = None
    if status == 408:
        kind = "timeout"
    elif status == 401:
        kind = "key"
    elif status == 402:
        kind = "busy" if source == RUNNING_CALLS else "credit"
    elif status == 403:
        spent = isinstance(source, str) and source in SPENT
        kind = "credit" if spent else "refused"
    elif status == 429:
        kind = "busy"
        if headers.get("X-Should-Retry", "").strip().lower() == "false":
            can_retry = False
    elif 400 <= status < 500:
        kind = "request"
    elif status >= 500:
        kind = "unavailable"
    else:  # such as a redirect
        kind = "bad_response"
    return AIError(kind, status, pause(headers), can_retry)


def pause(headers: httpx.Headers) -> float | None:
    """The seconds of Retry-After. Its other form, a date, is ignored."""
    value = headers.get("Retry-After", "").strip()
    return float(value) if re.fullmatch(r"[0-9]{1,6}(\.[0-9]{1,6})?", value) else None


def as_dict(value: object) -> dict:
    return value if isinstance(value, dict) else {}


def number(value: object) -> int | float | None:
    return value if type(value) in (int, float) else None
