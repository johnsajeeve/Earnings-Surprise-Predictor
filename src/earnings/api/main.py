"""FastAPI application: the health check and the prediction endpoints (Wave 4.1)."""

import threading
import time

import redis
from fastapi import FastAPI
from fastapi.responses import JSONResponse, PlainTextResponse
from sqlalchemy import text

from earnings.api import artefacts, errors, metrics, middleware, routes
from earnings.celery_app import celery_app
from earnings.config import get_settings
from earnings.db import get_engine

app = FastAPI(title="Earnings Surprise Predictor", version="0.0.1")
middleware.install(app)
errors.install(app)
app.include_router(routes.router)


def _check_postgres() -> str:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return "ok"
    except Exception as exc:  # noqa: BLE001  report the failure, never crash the health check
        return f"error: {type(exc).__name__}"


def _check_redis() -> str:
    try:
        with redis.Redis.from_url(
            get_settings().celery_broker_url, socket_connect_timeout=2, socket_timeout=2
        ) as client:  # closes the connection pool, so each health check leaves nothing open
            client.ping()
        return "ok"
    except Exception as exc:  # noqa: BLE001  report the failure, never crash the health check
        return f"error: {type(exc).__name__}"


def _check_worker() -> str:
    try:
        # limit=1 returns as soon as one worker replies. Without it, ping waits the full timeout.
        replies = celery_app.control.ping(timeout=2.0, limit=1)
        return "ok" if replies else "error: no worker replied"
    except Exception as exc:  # noqa: BLE001  report the failure, never crash the health check
        return f"error: {type(exc).__name__}"


# /health is public, and each uncached call costs a broker round trip of up to 2 seconds.
# The result is therefore reused for a few seconds (audit finding F-07, Project-Wide SP-02).
# A failure can show up to that many seconds late.
_cache_lock = threading.Lock()
_cached: tuple[float, dict[str, object], int] | None = None  # (time, body, status)


def _reset_cache() -> None:
    global _cached
    with _cache_lock:
        _cached = None


def _check_artefacts() -> dict[str, object]:
    """SV-08: 'ok', 'none' (no stored prediction yet) or 'failed'; only 'failed' fails /health."""
    try:
        with get_engine().connect() as conn:
            return artefacts.check_all(conn)
    except Exception as exc:  # noqa: BLE001  report the failure, never crash the health check
        return {"status": f"error: {type(exc).__name__}"}


def _ingestion() -> dict[str, object]:
    """SV-12 and PL-03: the latest run of each job, dead letters of the last day, and the latest
    transcript date per ticker. Part of the body only: it never changes the HTTP status."""
    try:
        with get_engine().connect() as conn:
            runs = conn.execute(
                text("SELECT DISTINCT ON (job_name) job_name, status, started_at, ended_at "
                     "FROM ingestion_run ORDER BY job_name, started_at DESC")
            ).all()  # fmt: skip
            dead = conn.execute(
                text("SELECT count(*) FROM dead_letter WHERE failed_at > now() - interval '1 day'")
            ).scalar_one()
            dates = conn.execute(
                text("SELECT h.ticker, max(t.call_date) FROM transcript t JOIN ticker_history h "
                     "ON h.company_id = t.company_id AND h.valid_to IS NULL "
                     "WHERE t.status = 'kept' GROUP BY h.ticker ORDER BY h.ticker")
            ).all()  # fmt: skip
    except Exception as exc:  # noqa: BLE001  report the failure, never crash the health check
        return {"status": f"error: {type(exc).__name__}"}
    return {
        "jobs": {r[0]: {"status": r[1], "started_at": r[2].isoformat(),
                        "ended_at": r[3].isoformat() if r[3] else None} for r in runs},
        "dead_letters_last_day": int(dead),
        "latest_transcript_date": {t: d.isoformat() for t, d in dates},
    }  # fmt: skip


def _compute_health() -> tuple[dict[str, object], int]:
    artefact = _check_artefacts()
    checks = {
        "postgres": _check_postgres(),
        "redis": _check_redis(),
        "worker": _check_worker(),
        "artefact": "ok" if artefact.get("status") in ("ok", "none") else str(artefact["status"]),
    }
    healthy = all(value == "ok" for value in checks.values())
    body: dict[str, object] = {
        "status": "ok" if healthy else "degraded",
        "checks": checks,
        "artefact": artefact,
        "ingestion": _ingestion(),
        # Reports whether the SEC contact is set. It never returns the value.
        "sec_user_agent_set": bool(get_settings().sec_user_agent),
    }
    return body, 200 if healthy else 503


# A plain "def" runs in FastAPI's thread pool, so these blocking calls do not stall the server.
@app.get("/health")
def health() -> JSONResponse:
    global _cached
    ttl = get_settings().health_cache_seconds
    now = time.monotonic()
    with _cache_lock:
        if ttl > 0 and _cached is not None and now - _cached[0] < ttl:
            return JSONResponse(_cached[1], status_code=_cached[2])
    body, status = _compute_health()
    with _cache_lock:
        _cached = (now, body, status)
    return JSONResponse(body, status_code=status)


@app.get("/metrics", response_class=PlainTextResponse)
def scrape() -> PlainTextResponse:
    """SV-11: request counts, latency histogram and error counts by route template."""
    return PlainTextResponse(metrics.render(), media_type="text/plain; version=0.0.4")


@app.on_event("startup")
def check_artefacts_at_start() -> None:
    """SV-08: the check runs at start-up too. A database that is not up yet is logged, not fatal:
    the first request or /health checks again."""
    try:
        with get_engine().connect() as conn:
            artefacts.check_all(conn)
    except Exception as exc:  # noqa: BLE001
        middleware.logger.warning("warning=artefact_check_at_start type=%s", type(exc).__name__)
