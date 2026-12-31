"""Live turns: written in the background, never inside a request (live-ai spec, ADR 0014).

Two worlds meet here. Routes run in threads and own the runs. The calls run as tasks in
the server's event loop and only fill in a Draft. No task touches a run or its lock, and
no route waits for a task.
"""

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Literal

from app.game import TURNS, RuleError, Run, Turn, TurnRejected, parse_turn
from app.llm import AIClient, AIError
from app.prompts import Theme, turn_prompt

logger = logging.getLogger(__name__)

MAX_CALLS = 12  # AI calls at once, for the whole server
WRITE_MAX = 60  # seconds for one turn: both attempts and every wait
PAUSE = 2  # seconds before the second attempt if the AI service was busy
PAUSE_MAX = 5
MAX_PRESSES = 3


class RetryRejected(Exception):
    """This turn cannot be tried again now. Nothing was changed."""


@dataclass(eq=False)
class Draft:
    """The turn after one path. The task sets `turn` or `failure` once, as its last step."""

    run: Run  # as it will be after the choice, still without this turn
    needed: bool = False  # the player waits for it, so it goes before the others
    turn: Turn | None = None
    failure: Literal["can_retry", "cannot_retry"] | None = None
    errors: tuple[RuleError, ...] = ()  # of the last rejected attempt
    rejected: Turn | None = field(default=None, repr=False)  # its turn, never logged
    presses: int = 0
    task: asyncio.Task | None = None  # used only in the event loop


class Places:
    """At most `count` calls at once. A free place goes to a needed draft first, and then
    to the one that has waited longest. Used only in the event loop.
    """

    def __init__(self, count: int) -> None:
        self._free = count
        self._waiting: list[tuple[Draft, asyncio.Future]] = []

    async def take(self, draft: Draft) -> None:
        if self._free:
            self._free -= 1
            return
        place = asyncio.get_running_loop().create_future()
        entry = (draft, place)
        self._waiting.append(entry)
        try:
            await place
        except asyncio.CancelledError:
            if place.done() and not place.cancelled():
                self.give()  # it got the place and was cancelled at the same moment
            else:
                self._waiting.remove(entry)
            raise

    def give(self) -> None:
        # A cancelled one stays in the list until its task runs again.
        waiting = [entry for entry in self._waiting if not entry[1].done()]
        if not waiting:
            self._free += 1
            return
        entry = next((e for e in waiting if e[0].needed), waiting[0])
        self._waiting.remove(entry)
        entry[1].set_result(None)


class Writer:
    """Writes drafts in the background. One for the whole server, made in its event loop."""

    def __init__(self, client: AIClient, sleep=asyncio.sleep) -> None:
        self._client = client
        self._sleep = sleep
        self._loop = asyncio.get_running_loop()
        self._places = Places(MAX_CALLS)
        self._tasks: set[asyncio.Task] = set()  # a task without a reference can vanish
        self._closed = False

    # For routes, from any thread. None waits. The loop runs them in this order.

    def start(self, draft: Draft, live: "LiveRun") -> None:
        self._loop.call_soon_threadsafe(self._start, draft, live)

    def stop(self, draft: Draft) -> None:
        self._loop.call_soon_threadsafe(self._stop, draft)

    def drop(self, live: "LiveRun") -> None:
        self._loop.call_soon_threadsafe(self._drop, live)

    async def aclose(self) -> None:
        """Cancel what is still being written. For the end of the server."""
        self._closed = True
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        await self._client.aclose()

    # In the event loop.

    def _start(self, draft: Draft, live: "LiveRun") -> None:
        if self._closed or live.dropped:
            return
        draft.task = asyncio.create_task(self._write(draft, live.theme))
        for tasks in (self._tasks, live.tasks):
            tasks.add(draft.task)
            draft.task.add_done_callback(tasks.discard)

    def _stop(self, draft: Draft) -> None:
        if draft.task:
            draft.task.cancel()

    def _drop(self, live: "LiveRun") -> None:
        live.dropped = True
        for task in live.tasks:
            task.cancel()

    async def _write(self, draft: Draft, theme: Theme) -> None:
        try:
            async with asyncio.timeout(WRITE_MAX):
                if not await self._attempt(draft, theme):
                    await self._attempt(draft, theme, last=True)
        except TimeoutError:
            draft.failure = "can_retry"
            logger.warning("a live turn was not written in %s s", WRITE_MAX)
        except Exception as error:  # noqa: BLE001 - a bug must not leave the player waiting
            draft.failure = "can_retry"
            logger.error("a live turn failed: %s", type(error).__name__)

    async def _attempt(self, draft: Draft, theme: Theme, last: bool = False) -> bool:
        """One call. True if the draft is done, with a turn or a failure."""
        prompt = turn_prompt(draft.run, theme, draft.errors, draft.rejected)
        try:
            await self._places.take(draft)
            try:
                answer = await self._client.complete(
                    prompt.messages,
                    temperature=prompt.temperature,
                    schema=prompt.schema,
                )
            finally:
                self._places.give()
            draft.turn = parse_turn(answer.text, len(draft.run.path) + 1)
            return True
        except TurnRejected as rejected:
            draft.errors = tuple(rejected.errors)
            draft.rejected = rejected.turn
            rules = sorted({error.rule for error in rejected.errors})
            logger.warning("a live turn was rejected: %s", ", ".join(rules))
        except AIError as error:
            if not error.can_retry:
                draft.failure = "cannot_retry"
                return True
            if not last and error.kind in ("busy", "unavailable"):
                asked = PAUSE if error.retry_after is None else error.retry_after
                await self._sleep(min(asked, PAUSE_MAX))
        if last:
            draft.failure = "can_retry"
        return False


@dataclass(eq=False)
class LiveRun:
    """The drafts of one run, at most three. It lives and dies with the run in RunStore.
    begin(), deliver(), chosen() and retry() are called only while no other request can
    change the run: before it is stored, or while its lock is held.
    """

    writer: Writer
    theme: Theme
    drafts: dict[str, Draft] = field(default_factory=dict)  # by path
    # Used only in the event loop. A request can start drafts at the moment when the run
    # is dropped. So the loop decides, and not the thread that drops the run.
    tasks: set[asyncio.Task] = field(default_factory=set)
    dropped: bool = False

    def begin(self, run: Run) -> None:
        self._write(run, needed=True)

    def deliver(self, run: Run) -> Run:
        """The run with its next turn, if that is written. Then the turns after it are
        started, so they are only written for a player who has this one.
        """
        draft = self.drafts.get(run.path)
        if not run.waiting or draft is None or draft.turn is None:
            return run
        run = run.with_turn(draft.turn)
        self.drafts = {}
        if len(run.turns) < TURNS:
            for option in "ABC":
                self._write(run.choose(len(run.turns), option))
        return run

    def chosen(self, run: Run) -> Run:
        """After a choice: keep the draft for it, and throw the other two away."""
        kept = self.drafts[run.path]
        for draft in self.drafts.values():
            if draft is not kept:
                self.writer.stop(draft)
        self.drafts = {run.path: kept}
        kept.needed = True
        return self.deliver(run)

    def retry(self, run: Run, turn: int) -> Run:
        """Start this turn again. RetryRejected if that is not possible now."""
        draft = self.drafts.get(run.path)
        if not run.waiting or turn != len(run.path) + 1 or draft is None:
            raise RetryRejected("this turn is not waiting for a retry")
        if draft.failure is None:
            raise RetryRejected("this turn is being written")
        if draft.failure == "cannot_retry":
            raise RetryRejected("live mode is not available")
        if draft.presses == MAX_PRESSES:
            raise RetryRejected("no retry is left for this turn")
        # Without the rejected turn, so the AI writes a new one. It has already failed to
        # correct the old one, and would only repeat it.
        self._write(run, True, draft.errors, draft.presses + 1)
        return run

    def drop(self) -> None:
        """The run is gone, so nothing more is written for it. Works without its lock."""
        self.writer.drop(self)

    def failure(self, run: Run) -> tuple[bool, int] | None:
        """(can be tried again, presses left), or None while the turn is being written."""
        draft = self.drafts.get(run.path)
        if not run.waiting or draft is None or draft.failure is None:
            return None
        left = MAX_PRESSES - draft.presses
        return draft.failure == "can_retry" and left > 0, left

    def _write(
        self,
        run: Run,
        needed: bool = False,
        errors: tuple[RuleError, ...] = (),
        presses: int = 0,
    ) -> None:
        # A new object for each press, so an old task cannot write into a new one.
        draft = Draft(run, needed, errors=errors, presses=presses)
        self.drafts[run.path] = draft
        self.writer.start(draft, self)
