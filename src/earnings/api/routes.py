"""Routes: request and response shapes only (SV-02). A route holds no query and no rule."""

import functools
from collections.abc import Callable
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import Connection

from earnings.api import schemas, services
from earnings.api.connection import connection

router = APIRouter(prefix="/v1")  # every endpoint but /health and /metrics is under /v1 (API-02)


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
