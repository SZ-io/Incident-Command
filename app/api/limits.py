"""Limits on what one server accepts at once (server-limits spec, ADR 0012)."""

import asyncio
from collections.abc import AsyncIterator, Iterator
from typing import Annotated

from fastapi import Depends, HTTPException, Request

from app.db import MAX_CONNECTIONS, Session, get_session

DATABASE_WAIT = 5  # seconds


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
