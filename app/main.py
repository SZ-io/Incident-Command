from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import api, web
from app.stories import load_stories


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.stories = load_stories()  # a bad story stops the app here
    app.state.runs = api.RunStore()
    yield


app = FastAPI(title="Incident-Command", lifespan=lifespan)
app.include_router(api.router)
app.include_router(web.router)
app.mount("/static", StaticFiles(directory=web.STATIC), name="static")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
