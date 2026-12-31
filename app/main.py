from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app import api, web
from app.stories import load_stories


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    app.state.stories = load_stories()  # a bad story stops the app here
    app.state.runs = api.RunStore()
    app.state.database_places = api.database_places()
    yield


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
