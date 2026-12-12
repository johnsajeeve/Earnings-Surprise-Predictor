"""One error shape for every error response: code, message and request identifier (Product API-03).

A database error is reported with the ER-14 message and the name of the failed part, with no
partial result and no stack trace, and is logged with the request identifier (SV-14).
"""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("earnings.request")

UNAVAILABLE = "Service temporarily unavailable."  # ER-13, ER-14


class ApiError(Exception):
    def __init__(self, status: int, code: str, message: str, part: str | None = None) -> None:
        super().__init__(message)
        self.status, self.code, self.message, self.part = status, code, message, part


def body(request: Request, code: str, message: str, part: str | None = None) -> dict[str, str]:
    out = {"code": code, "message": message,
           "request_id": getattr(request.state, "request_id", "")}  # fmt: skip
    if part:
        out["part"] = part
    return out


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    async def api_error(request: Request, exc: ApiError) -> JSONResponse:
        return JSONResponse(body(request, exc.code, exc.message, exc.part), status_code=exc.status)

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        code = {404: "not_found", 405: "method_not_allowed"}.get(exc.status_code, "error")
        message = "Not found." if exc.status_code == 404 else str(exc.detail)
        return JSONResponse(body(request, code, message), status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
        # the fields named, never the values sent
        fields = ", ".join(sorted({str(e["loc"][-1]) for e in exc.errors()}))
        return JSONResponse(body(request, "invalid_request", f"Invalid request: {fields}."),
                            status_code=422)  # fmt: skip

    @app.exception_handler(SQLAlchemyError)
    async def database(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.error("request_id=%s error=database part=postgres type=%s",
                     getattr(request.state, "request_id", ""), type(exc).__name__)  # fmt: skip
        return JSONResponse(body(request, "service_unavailable", UNAVAILABLE, "postgres"),
                            status_code=503)  # fmt: skip
