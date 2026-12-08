"""Request logging (Product NFR-11, audit finding F-03), body limit, rate limit and the token check
(SV-15). The Authorization header is read by auth.check only and never logged.

Every request is logged with a request identifier, latency and status code. Per Project-Wide SP-05
the log carries only those fields plus the method and path (which holds the requested ticker). It
does not log the client address, headers or query string, so uvicorn's own access log is switched
off in the run command.
"""

import logging
import logging.handlers
import math
import os
import sys
import time
import uuid
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse

from earnings.api import auth, metrics, ratelimit
from earnings.api.errors import UNAVAILABLE

logger = logging.getLogger("earnings.request")
# No endpoint takes a request body (all are GET), so any body above this is refused (SV-13)
MAX_BODY_BYTES = 1024
if not logger.handlers:
    _handler = logging.StreamHandler(sys.stdout)
    _handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    logger.addHandler(_handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

# Request logs are kept for 30 days and then deleted (Project-Wide SP-05; decision C-86).
REQUEST_LOG_DAYS = 30
REQUEST_LOG_FILE = "requests.log"


def add_file_handler(directory: str, days: int = REQUEST_LOG_DAYS) -> logging.Handler:
    """Also write the request log to a file that rolls over at midnight UTC. Each rollover deletes
    the daily files beyond `days`, which is the retention job of SP-05-AC2."""
    handler = logging.handlers.TimedRotatingFileHandler(
        os.path.join(directory, REQUEST_LOG_FILE),
        when="midnight", backupCount=days, utc=True, encoding="utf-8",
    )  # fmt: skip
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    logger.addHandler(handler)
    return handler


if os.environ.get("REQUEST_LOG_DIR"):  # set for the api service in docker-compose.yml
    add_file_handler(os.environ["REQUEST_LOG_DIR"])


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_requests(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        # A new identifier per request. A client-supplied one is ignored (avoids log injection).
        request_id = uuid.uuid4().hex
        request.state.request_id = request_id  # for the error body (Product API-03)
        started = time.perf_counter()
        status = 500  # stays 500 if the handler raises, so failures are logged too
        try:
            size = request.headers.get("content-length", "0")
            if not size.isdigit() or int(size) > MAX_BODY_BYTES:
                status = 413
                return JSONResponse(
                    {"code": "too_large", "message": "Request body too large.",
                     "request_id": request_id},
                    status_code=413, headers={"X-Request-ID": request_id},
                )  # fmt: skip
            address = request.client.host if request.client else "unknown"
            wait = ratelimit.decide(request.url.path, address)
            if wait > 0:
                status = 429
                return JSONResponse(
                    {"code": "rate_limited", "message": ratelimit.MESSAGE,
                     "request_id": request_id},
                    status_code=429,
                    headers={"X-Request-ID": request_id, "Retry-After": str(math.ceil(wait))},
                )  # fmt: skip
            if auth.required(request.url.path):
                try:
                    auth.check(request.headers.get("authorization"))
                except auth.NotConfigured:
                    status = 503
                    logger.error("request_id=%s error=auth part=auth reason=not_configured",
                                 request_id)  # fmt: skip
                    return JSONResponse(
                        {"code": "service_unavailable", "message": UNAVAILABLE,
                         "request_id": request_id, "part": "auth"},
                        status_code=503, headers={"X-Request-ID": request_id},
                    )  # fmt: skip
                except auth.BadToken:
                    status = 401
                    return JSONResponse(
                        {"code": "unauthorized", "message": auth.MESSAGE,
                         "request_id": request_id},
                        status_code=401,
                        headers={"X-Request-ID": request_id, "WWW-Authenticate": "Bearer"},
                    )  # fmt: skip
            response = await call_next(request)
            status = response.status_code
            response.headers["X-Request-ID"] = request_id
            return response
        finally:
            elapsed = time.perf_counter() - started
            latency_ms = elapsed * 1000
            # the route template, never the raw path: a ticker is never a label (SV-11)
            route = getattr(request.scope.get("route"), "path", "unmatched")
            metrics.observe(request.method, route, status, elapsed)
            logger.info(
                "request_id=%s method=%s path=%s status=%d latency_ms=%.1f",
                request_id,
                request.method,
                request.url.path,
                status,
                latency_ms,
            )
