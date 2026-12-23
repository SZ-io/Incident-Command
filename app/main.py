from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import RunStore, router
from app.stories import load_stories


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.stories = load_stories()  # a bad story stops the app here
    app.state.runs = RunStore()
    yield


app = FastAPI(title="Incident-Command", lifespan=lifespan)
app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
