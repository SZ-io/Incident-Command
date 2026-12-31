"""A pretend AI for the tests of live runs. No key, no network and no real waiting."""

import asyncio
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field

from fastapi.testclient import TestClient
from helpers import make_turn, option

from app.llm import AIError, Answer
from app.main import app

EFFECTS = {"A": (-5, -10, 15, 15), "B": (5, 10, 0, -5), "C": (0, -5, 10, -15)}


def live_turn(path: str = "") -> dict:
    """A valid turn after these choices. Each text names its path, so a turn or a lesson
    of another path is easy to see.
    """
    options = [
        option(id, f"Take way {path}{id} now", *effects)
        | {"hint": f"hint {path}{id}", "lesson": f"Lesson of {path}{id}."}
        for id, effects in EFFECTS.items()
    ]
    return make_turn() | {
        "turn": len(path) + 1,
        "title": f"Situation after {path or 'nothing'}",
        "options": options,
    }


def bad_turn(path: str = "") -> dict:
    """Option B improves every meter: the rule trade_off."""
    turn = live_turn(path)
    effects = {"uptime": 5, "exposure": -5, "evidence": 5, "speed": 5}
    turn["options"][1]["effects"] = effects
    return turn


@dataclass(eq=False)
class Call:
    """One AI call. It is written for the turn after `path`."""

    path: str
    prompt: str
    schema: dict
    future: asyncio.Future = field(repr=False)
    cancelled: bool = False

    @property
    def open(self) -> bool:
        return not self.future.done()


class PretendAI:
    """In place of AIClient. `reply` gets the call and returns a turn, a text or an
    AIError. None leaves the call open until answer().
    """

    def __init__(self, reply: Callable[[Call], object] = lambda _call: None) -> None:
        self.reply = reply
        self.calls: list[Call] = []
        self.running = 0
        self.most = 0  # calls at the same moment
        self.closed = False

    async def complete(self, messages, *, temperature, schema) -> Answer:
        prompt = messages[-1]["content"]
        path = re.findall(r"The player chose: Take way ([ABC]+) now", prompt)
        future = asyncio.get_running_loop().create_future()
        call = Call(path[-1] if path else "", prompt, schema, future)
        self.calls.append(call)
        self.running += 1
        self.most = max(self.most, self.running)
        try:
            result = self.reply(call)
            if result is None:
                result = await future
            else:
                future.set_result(None)
        except asyncio.CancelledError:
            call.cancelled = True
            raise
        finally:
            self.running -= 1
        if isinstance(result, Exception):
            raise result
        text = result if isinstance(result, str) else json.dumps(result)
        return Answer(text, "pretend/model", 0.0, 1, 1, 0.0)

    async def aclose(self) -> None:
        self.closed = True

    @property
    def paths(self) -> list[str]:
        return [call.path for call in self.calls]

    def open(self, path: str | None = None) -> list[Call]:
        return [c for c in self.calls if c.open and path in (None, c.path)]


def good(call: Call) -> dict:
    return live_turn(call.path)


def failing(kind: str = "unavailable", **changes) -> Callable[[Call], AIError]:
    return lambda _call: AIError(kind, **changes)


async def turns_of_the_loop() -> None:
    """Long enough for everything that can go on without an answer."""
    for _ in range(40):
        await asyncio.sleep(0)


class Table:
    """A player at the browser: requests, and the pretend AI behind the server."""

    def __init__(self, client: TestClient, headers: dict, ai: PretendAI) -> None:
        self.client, self.headers, self.ai = client, headers, ai
        self.answers: list[tuple[int, str]] = []  # every answer that was given
        self.id = None

    def _seen(self, response):
        self.answers.append((response.status_code, response.text))
        return response

    def settle(self) -> None:
        self.client.portal.call(turns_of_the_loop)

    def answer(self, path: str, result: object = None) -> None:
        """Answer the open call for this path, with a good turn if nothing is given."""
        [call] = self.ai.open(path)
        result = live_turn(path) if result is None else result

        async def give() -> None:
            call.future.set_result(result)

        self.client.portal.call(give)
        self.settle()

    def start(self) -> dict:
        body = {"mode": "live"}
        response = self.client.post("/api/runs", json=body, headers=self.headers)
        self._seen(response)
        assert response.status_code == 201, response.text
        self.id = response.json()["id"]
        self.settle()
        return response.json()

    def get(self, headers: dict | None = None):
        url = f"/api/runs/{self.id}"
        response = self._seen(self.client.get(url, headers=headers or self.headers))
        self.settle()
        return response

    def read(self) -> dict:
        response = self.get()
        assert response.status_code == 200
        return response.json()

    def send(self, action: str, body: dict, headers: dict | None = None):
        url = f"/api/runs/{self.id}/{action}"
        response = self.client.post(url, json=body, headers=headers or self.headers)
        self._seen(response)
        self.settle()
        return response

    def choose(self, turn: int, option: str) -> dict:
        response = self.send("choices", {"turn": turn, "option": option})
        assert response.status_code == 200, response.text
        return response.json()

    def retry(self, turn: int):
        return self.send("retry", {"turn": turn})


def nothing_is_left(places: int = 12) -> bool:
    """No task, and every place for a call is free."""
    writer = app.state.writer
    waiting, free = writer._places._waiting, writer._places._free
    return (len(writer._tasks), len(waiting), free) == (0, 0, places)
