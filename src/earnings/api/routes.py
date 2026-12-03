"""Routes: request and response shapes only (SV-02). A route holds no query and no rule."""

from collections.abc import Iterator
from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy import Connection

from earnings.api import schemas, services
from earnings.db import get_engine

router = APIRouter(prefix="/v1")  # every endpoint but /health and /metrics is under /v1 (API-02)


def connection() -> Iterator[Connection]:
    """One connection of the read-only API role for the request."""
    with get_engine("api").connect() as conn:
        yield conn


Conn = Annotated[Connection, Depends(connection)]
ERRORS: dict[int | str, dict[str, Any]] = {
    404: {"model": schemas.ErrorBody}, 422: {"model": schemas.ErrorBody},
    503: {"model": schemas.ErrorBody},
}  # fmt: skip


@router.get("/predictions/{ticker}", response_model=schemas.PredictionResponse, responses=ERRORS)
def latest(ticker: str, conn: Conn) -> dict[str, Any]:
    return services.latest_prediction(conn, ticker)


@router.get(
    "/predictions/{ticker}/history", response_model=schemas.HistoryResponse, responses=ERRORS
)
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
def universe(conn: Conn) -> dict[str, Any]:
    return services.universe(conn)


@router.get("/evaluation/metrics", response_model=schemas.EvaluationResponse, responses=ERRORS)
def evaluation(model: str, conn: Conn) -> dict[str, Any]:
    return services.evaluation(conn, model)
