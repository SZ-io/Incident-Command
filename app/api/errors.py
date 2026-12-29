"""The answer to a request that breaks the rules."""

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


async def invalid_request(
    _request: Request, error: RequestValidationError
) -> JSONResponse:
    """422 without FastAPI's `input` and `ctx`: they repeat what was sent, passwords too."""
    detail = [
        {"type": e["type"], "loc": e["loc"], "msg": e["msg"]} for e in error.errors()
    ]
    return JSONResponse({"detail": detail}, status_code=422)
