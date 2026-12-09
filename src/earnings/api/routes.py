"""Routes: request and response shapes only (SV-02). A route holds no query and no rule."""

import functools
from collections.abc import AsyncIterator, Callable
from datetime import date
from typing import Annotated, Any, cast

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import Connection

from earnings.api import schemas, services
from earnings.db import get_engine

router = APIRouter(prefix="/v1")  # every endpoint but /health and /metrics is under /v1 (API-02)


class LazyConnection:
    """A connection of the read-only API role that is taken from the pool on first use.

    A request must not hold a pooled connection while it waits for a worker thread to run its
    route. Taken at the start, 100 requests at once held the 10 connections while the threads they
    needed were all blocked waiting for a connection: most requests waited out the 10 second pool
    timeout and failed with 503 (load test, Wave 7.3). Taken here, a connection is acquired inside
    the thread that runs the route and released when the route ends, from the event loop."""

    def __init__(self) -> None:
        self._conn: Connection | None = None

    def _get(self) -> Connection:
        if self._conn is None:
            self._conn = get_engine("api").connect()
        return self._conn

    def execute(self, *args: Any, **kwargs: Any) -> Any:
        return self._get().execute(*args, **kwargs)

    def commit(self) -> None:
        if self._conn is not None:
            self._conn.commit()

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None


async def connection() -> AsyncIterator[Connection]:
    """The connection of the request: opened when the route first uses it, closed when it ends.
    This is an async dependency on purpose: its clean-up then runs on the event loop and does not
    need one of the 40 worker threads, which can all be waiting for a connection at that moment."""
    lazy = LazyConnection()
    try:
        yield cast(Connection, lazy)
    finally:
        lazy.close()


def released(route: Callable[..., Any]) -> Callable[..., Any]:
    """Give the connection back in the thread that ran the route, before the response is built.
    FastAPI builds the response in another worker thread. A connection still held at that point,
    with every thread waiting for a connection, is a deadlock that lasts until the pool timeout."""

    @functools.wraps(route)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return route(*args, **kwargs)
        finally:
            kwargs["conn"].close()

    return wrapper


Conn = Annotated[Connection, Depends(connection)]
ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"model": schemas.ErrorBody}, 422: {"model": schemas.ErrorBody},
    503: {"model": schemas.ErrorBody},
}  # fmt: skip


@router.get("/predictions/{ticker}", response_model=schemas.PredictionResponse, responses=ERRORS)
@released
def latest(ticker: str, conn: Conn) -> dict[str, Any]:
    return services.latest_prediction(conn, ticker)


@router.get(
    "/predictions/{ticker}/history", response_model=schemas.HistoryResponse, responses=ERRORS
)
@released
def history(
    ticker: str,
    conn: Conn,
    start: Annotated[date | None, Query(alias="from")] = None,
    end: Annotated[date | None, Query(alias="to")] = None,
    page: int = 1,
    page_size: int = services.DEFAULT_PAGE_SIZE,
) -> dict[str, Any]:
    return services.prediction_history(conn, ticker, start, end, page, page_size)


@router.get("/universe", response_model=schemas.UniverseResponse, responses=ERRORS)
@released
def universe(conn: Conn) -> dict[str, Any]:
    return services.universe(conn)


@router.get("/evaluation/metrics", response_model=schemas.EvaluationResponse, responses=ERRORS)
@released
def evaluation(model: str, conn: Conn) -> dict[str, Any]:
    return services.evaluation(conn, model)


@router.get(
    "/predictions/{ticker}/explanation",
    response_model=schemas.ExplanationResponse,
    responses=ERRORS,
)
@released
def explanation(ticker: str, conn: Conn) -> dict[str, Any]:
    return services.explanation(conn, ticker)


@router.post(
    "/predictions/{ticker}/explanation/jobs",
    response_model=schemas.JobResponse,
    status_code=202,
    responses=ERRORS,
)
@released
def start_explanation(ticker: str, conn: Conn, response: Response) -> dict[str, Any]:
    status, body = services.start_job(conn, ticker)
    response.status_code = status  # 202 for a new job, 200 for the existing one
    return body


@router.get("/jobs/{job_id}", response_model=schemas.JobResponse, responses=ERRORS)
@released
def explanation_job(job_id: int, conn: Conn) -> dict[str, Any]:
    return services.job(conn, job_id)
