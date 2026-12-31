"""Limits on what one server accepts at once (server-limits spec, ADR 0012)."""

import asyncio
from collections.abc import AsyncIterator, Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.responses import JSONResponse
from starlette.datastructures import Headers
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app.db import MAX_CONNECTIONS, Session, get_session

DATABASE_WAIT = 5  # seconds
BODY_MAX = 16 * 1024
UPLOAD_MAX = 300 * 1024
UPLOAD_PATH = "/api/profile/upload"


def database_places() -> asyncio.Semaphore:
    """One place for each connection of the pool. Made once, when the app starts."""
    return asyncio.Semaphore(MAX_CONNECTIONS)


async def database_place(request: Request) -> AsyncIterator[None]:
    """Wait for a place without using a thread or a connection. 503 if none gets free."""
    places = request.app.state.database_places
    try:
        async with asyncio.timeout(DATABASE_WAIT):
            await places.acquire()
    except TimeoutError:
        raise HTTPException(
            503, "the server is busy", headers={"Retry-After": "5"}
        ) from None
    try:
        yield
    finally:
        places.release()


# scope="function": both end before the answer is sent. Otherwise a client that never
# reads its answer would keep its place.
def limited_session(
    _place: Annotated[None, Depends(database_place, scope="function")],
) -> Iterator[Session]:
    yield from get_session()


DbSession = Annotated[Session, Depends(limited_session, scope="function")]


class BodyLimit:
    """Reads each body before the app does, and answers 413 if it is too large."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        limit, detail = BODY_MAX, "the request is larger than 16 KB"
        if scope["path"] == UPLOAD_PATH:
            limit, detail = UPLOAD_MAX, "the picture is larger than 300 KB"
        # No "Connection: close": the client could then lose the answer.
        too_large = JSONResponse({"detail": detail}, 413)

        length = Headers(scope=scope).get("content-length", "")
        if length.isdecimal() and int(length) > limit:
            return await too_large(scope, receive, send)
        body = bytearray()
        more = True
        while more:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            body += message.get("body", b"")
            if len(body) > limit:
                return await too_large(scope, receive, send)
            more = message.get("more_body", False)

        unread: list[Message] = [{"type": "http.request", "body": bytes(body)}]

        async def replay() -> Message:
            return unread.pop() if unread else await receive()

        await self.app(scope, replay, send)
