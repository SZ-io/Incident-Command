import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app import api, web
from app.llm import AIClient, load_settings
from app.stories import load_stories

# uvicorn shows only its own loggers. The time and the cost of an AI call are INFO.
logging.basicConfig(format="%(levelname)s:     %(name)s: %(message)s")
logging.getLogger("app").setLevel(logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.stories = load_stories()  # a bad story stops the app here
    app.state.runs = api.RunStore()
    app.state.database_places = api.database_places()
    settings = load_settings()  # None without a usable key: then there is no live mode
    app.state.writer = writer = api.Writer(AIClient(settings)) if settings else None
    try:
        yield
    finally:
        if writer:
            await writer.aclose()


app = FastAPI(title="Incident-Command", lifespan=lifespan)
app.add_middleware(api.BodyLimit)
app.add_exception_handler(RequestValidationError, api.invalid_request)
app.include_router(api.accounts_router)
app.include_router(api.router)
app.include_router(api.profile_router)
app.include_router(api.store_router)
app.include_router(web.router)
app.mount("/static", web.PageFiles(directory=web.STATIC), name="static")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
