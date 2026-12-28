"""The rules of the prediction endpoints (SV-02). Validation comes first, before any lookup
(SV-05). Nothing here runs a model or calls a data source (SV-01)."""

import re
from collections.abc import Callable
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import Connection

from earnings import evidence
from earnings import explain_agent as ag
from earnings.api import artefacts
from earnings.api import repositories as repo
from earnings.api.errors import UNAVAILABLE, ApiError

TICKER = re.compile(r"^[A-Za-z0-9.\-]{1,10}$")  # Product FR-20
DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE = 20, 100  # Product API-05
# the test years, fixed by the split (Modelling MD-03); a test keeps this equal to split.PARTS
TEST_WINDOW = (date(2023, 1, 1), date(2024, 12, 31))
LABELS = {"T0": "pre-call forecast", "T1": "post-call nowcast"}  # decision C-17
REFRESH_FAILED = "Data refresh failed on {}. Showing the last stored result."  # ER-04
STANDING_WARNINGS = ["Sector comparison unavailable."]  # sector features are not built (ER-09)


def today() -> date:
    return datetime.now(UTC).date()


def valid_ticker(raw: str) -> str:
    """The ticker in upper case, or the 422 of Product ER-03."""
    if not TICKER.fullmatch(raw):
        raise ApiError(422, "invalid_ticker", "Invalid ticker format.")
    return raw.upper()


MAX_SPAN_YEARS = 10  # decision C-79 (D-43)


def valid_range(start: date | None, end: date | None) -> None:
    """The start not after the end, and at most ten years between them when both are given."""
    if start is not None and end is not None:
        if start > end:
            raise ApiError(422, "invalid_range", "The start date is after the end date.")
        if (end - start).days > MAX_SPAN_YEARS * 366:
            raise ApiError(
                422, "invalid_range", f"The range is longer than {MAX_SPAN_YEARS} years."
            )


def valid_page(page: int, page_size: int) -> tuple[int, int]:
    """A page of 1 or more; a page size above the maximum is cut to it (API-05)."""
    if page < 1 or page_size < 1:
        raise ApiError(422, "invalid_page", "Page and page size start at 1.")
    return page, min(page_size, MAX_PAGE_SIZE)


def class_of(sue: float, low: float, high: float) -> str:
    """The same rule as `eda.class_of`, repeated so the API does not import the analysis code."""
    return "beat" if sue > high else "miss" if sue < low else "in-line"


def _company(conn: Connection, ticker: str, now: date) -> tuple[str, str]:
    if not repo.ticker_known(conn, ticker):
        raise ApiError(404, "unknown_ticker", "Ticker not in universe.")
    found = repo.company_for(conn, ticker, now)
    if found is None:  # known, but only from a later date
        raise ApiError(404, "unknown_ticker", "Ticker not in universe.")
    return found


def latest_prediction(conn: Connection, raw_ticker: str, now: date | None = None) -> dict[str, Any]:
    """EP-01: the latest T0 prediction and, where it exists, the T1 one as a separate labelled
    item, with the evidence base of the model that made it and the as-of times (FR-21, FR-22)."""
    ticker = valid_ticker(raw_ticker)
    now = now or today()
    company_id, name = _company(conn, ticker, now)
    event = repo.latest_event(conn, company_id, now)
    if event is None:
        raise ApiError(404, "no_transcript", "No transcript available for this ticker.")
    found = repo.predictions_of(conn, event["event_id"])
    t0 = next(p for p in found if p["prediction_point"] == "T0")
    record = repo.model_record(conn, t0["model_version"])
    if record is None:  # a prediction whose model is not on record is not served
        raise ApiError(503, "service_unavailable", "Service temporarily unavailable.", "model")
    for version in {p["model_version"] for p in found}:
        if not artefacts.served_ok(conn, version):  # SV-08, ER-13: logged by the check
            raise ApiError(503, "service_unavailable", "Service temporarily unavailable.",
                           "artefact")  # fmt: skip
    warnings = list(STANDING_WARNINGS)
    failed_on = repo.refresh_failed_on(conn)
    if failed_on is not None:  # ER-04: the stored result is still served
        warnings.append(REFRESH_FAILED.format(failed_on.isoformat()))
    items = []
    for p in sorted(found, key=lambda x: x["prediction_point"]):
        warnings += [w for w in p["input_as_of"].get("warnings", []) if w not in warnings]
        top = sorted(p["top_features"], key=lambda f: -abs(f["shap"]))[:3]
        items.append({**{k: p[k] for k in ("prediction_id", "prediction_point", "predicted_class",
                                           "probabilities", "confidence", "input_as_of",
                                           "model_version", "created_at")},
                      "label": LABELS[p["prediction_point"]], "top_features": top})  # fmt: skip
    return {
        "data": {
            "ticker": ticker, "company": name, "event": event, "predictions": items,
            "index_status": repo.index_status(conn, company_id, now),
            "evidence_base": {
                "training_window_from": record["trained_on_from"],
                "training_window_to": record["trained_on_to"],
                "test_window_from": TEST_WINDOW[0], "test_window_to": TEST_WINDOW[1],
                "training_events": record["training_event_count"],
                "last_retrained": record["retrained_at"],
            },
        },
        "warnings": warnings,
        "model_version": t0["model_version"],
    }  # fmt: skip


def prediction_history(
    conn: Connection, raw_ticker: str, start: date | None, end: date | None, page: int,
    page_size: int, now: date | None = None,
) -> dict[str, Any]:  # fmt: skip
    """EP-06: past T0 predictions with the realised outcome, or "Pending" while it is unknown."""
    ticker = valid_ticker(raw_ticker)
    valid_range(start, end)
    page, page_size = valid_page(page, page_size)
    company_id, _ = _company(conn, ticker, now or today())
    rows, total = repo.history(conn, company_id, start, end, page_size, (page - 1) * page_size)
    cuts = repo.thresholds_in_force(conn)
    data = []
    for r in rows:
        outcome = (
            "Pending" if r["sue"] is None or cuts is None else class_of(float(r["sue"]), *cuts)
        )
        data.append({"event_id": r["event_id"], "announcement_date": r["announcement_date"],
                     "predicted_at": r["created_at"], "predicted_class": r["predicted_class"],
                     "confidence": r["confidence"], "realised_outcome": outcome,
                     "model_version": r["model_version"]})  # fmt: skip
    more = page * page_size < total
    link = None
    if more:
        query = [f"page={page + 1}", f"page_size={page_size}"]
        query += [f"from={start}"] if start else []
        query += [f"to={end}"] if end else []
        link = f"/v1/predictions/{ticker}/history?" + "&".join(query)
    newest = rows[0]["model_version"] if rows else None
    return {"data": data, "warnings": [], "model_version": newest, "page": page,
            "page_size": page_size, "total": total, "next": link}  # fmt: skip


def universe(conn: Connection, now: date | None = None) -> dict[str, Any]:
    """EP-10: the tickers held today, with company names."""
    return {"data": [{"ticker": t, "name": n} for t, n in repo.universe(conn, now or today())],
            "warnings": [], "model_version": None}  # fmt: skip


# EP-07: the stored evaluation report (SV-07, MD-21). Nothing is recomputed here.

EVALUATED = ("full", "tabular", "majority", "previous", "consensus")  # Product EP-07
MARKERS = {"full": "n_full", "tabular": "n_tabular"}  # rows the report job stores per model
BASELINES = {"majority": "baseline:majority", "previous": "baseline:previous",
             "consensus": "baseline:consensus"}  # fmt: skip
CONTEXT = ["baselines", "report"]  # events scored and left out, resamples, fits counted
CONSENSUS_REASON = (
    "Consensus-revision baseline unavailable: no historical estimate revisions are held "
    "(Data CE-01), and with the time-series label it exists only for the prospective set."
)
NOT_PROMOTED = "Not promoted to serving: no reviewer sign-off is recorded for {}."


def valid_model(raw: str) -> str:
    """One of the five names of EP-07, or 422 (SV-07)."""
    if raw not in EVALUATED:
        raise ApiError(422, "invalid_model", "Unknown model. Use one of: " + ", ".join(EVALUATED))
    return raw


def evaluation(conn: Connection, raw_model: str) -> dict[str, Any]:
    """EP-07: every stored report row of the model, with its interval and its report_id, and the
    rows that say which events were scored. A model with no stored report is 404; the consensus
    baseline with none is stated as unavailable with its reason (SV-07)."""
    model = valid_model(raw_model)
    names = repo.versions_marked(conn, MARKERS[model]) if model in MARKERS else [BASELINES[model]]
    rows = repo.report_rows_of(conn, names) if names else []
    warnings: list[str] = []
    if not rows:
        if model != "consensus":
            raise ApiError(404, "no_report", "No evaluation report is stored for this model.")
        warnings.append(CONSENSUS_REASON)
    if model in MARKERS:
        unsigned = sorted(set(names) - repo.signed_off(conn, names))
        warnings += [NOT_PROMOTED.format(v) for v in unsigned]
    context = repo.report_rows_of(conn, CONTEXT) if rows else []
    return {
        "data": {"model": model, "available": bool(rows), "rows": rows, "context": context},
        "warnings": warnings,
        "model_version": ",".join(names) if model in MARKERS and names else None,
    }


# ---- explanation jobs (EP-03, EP-04, EP-05; SV-06; FR-19) ---------------------------------

plain = ag.plain_text  # model text is shown as plain text (AG-16)
FAILED_MESSAGE = "Explanation could not be generated."  # Product ER-12


def enqueue(job: int) -> None:
    """Queue the job for the worker. Raises if the queue cannot be reached (ER-14)."""
    from earnings.celery_app import celery_app

    celery_app.send_task(
        "earnings.generate_explanation", args=[job], retry=True, retry_policy={"max_retries": 0}
    )


def _target(
    conn: Connection, raw_ticker: str, now: date | None = None
) -> tuple[str, dict[str, Any]]:
    """The prediction an explanation is of: the newest of the latest event, the post-call one when
    it exists (reading 1 of the Wave 5.4 brief)."""
    ticker = valid_ticker(raw_ticker)
    company_id, _ = _company(conn, ticker, now or today())
    event = repo.latest_event(conn, company_id, now or today())
    if event is None:
        raise ApiError(404, "no_transcript", "No transcript available for this ticker.")
    found = repo.predictions_of(conn, event["event_id"])
    return ticker, max(found, key=lambda p: p["prediction_point"])  # "T1" sorts after "T0"


def _versions() -> tuple[str, str]:
    return ag.prompt()[0], ag.APPROVED.model


def job_body(row: dict[str, Any]) -> dict[str, Any]:
    reason = row["failure_reason"]
    message = None
    if row["job_status"] == "failed":  # ER-12; the no-evidence wording is Product EX-04
        message = reason if reason == evidence.NO_EVIDENCE else FAILED_MESSAGE
    return {
        "job_id": row["explanation_id"],
        "status": row["job_status"],
        "failure_reason": reason,
        "message": message,
        "verification_status": row["verification_status"],
    }


def start_job(
    conn: Connection, raw_ticker: str, send: Callable[[int], None] | None = None,
    now: date | None = None,
) -> tuple[int, dict[str, Any]]:  # fmt: skip
    """EP-04: a pending row, then the queue. 202 for a new job, 200 for the existing one."""
    _, p = _target(conn, raw_ticker, now)
    prompt_version, model = _versions()
    existing = repo.explanation_key(conn, p["prediction_id"], prompt_version, model)
    if existing is None:
        job = repo.insert_pending(conn, p["prediction_id"], prompt_version, model)
        if job is not None:
            try:
                (send or enqueue)(job)
            except Exception:  # noqa: BLE001  any queue fault is the same 503 (ER-14)
                repo.mark_queue_failed(conn, job)
                raise ApiError(503, "service_unavailable", UNAVAILABLE, "queue") from None
            return 202, {"job_id": job, "status": "pending"}
        existing = repo.explanation_key(conn, p["prediction_id"], prompt_version, model)
    assert existing is not None
    return 200, job_body(existing)


def job(conn: Connection, job_id: int) -> dict[str, Any]:
    """EP-05."""
    row = repo.explanation_by_id(conn, job_id)
    if row is None:
        raise ApiError(404, "unknown_job", "Unknown job.")
    return job_body(row)


def explanation(conn: Connection, raw_ticker: str, now: date | None = None) -> dict[str, Any]:
    """EP-03: the explanation of the latest prediction for the prompt and model now served. The
    cited excerpts are the stored sentences (AG-11); only claims that passed verification show."""
    _, p = _target(conn, raw_ticker, now)
    prompt_version, model = _versions()
    row = repo.explanation_key(conn, p["prediction_id"], prompt_version, model)
    if row is None:
        raise ApiError(404, "no_explanation", "No explanation has been requested yet.")
    body = job_body(row)
    claims: list[dict[str, Any]] = []
    if row["job_status"] == "complete":
        found = repo.verified_claims(conn, row["explanation_id"])
        wanted = [int(i[1:]) for c in found for i in c["evidence_ids"] if i[:1] == "S"]
        stored = repo.sentences_by_id(conn, wanted)
        for c in found:
            cites = []
            for i in c["evidence_ids"]:
                s = stored.get(int(i[1:])) if i[:1] == "S" else None
                cites.append({"id": i, "text": s["text"] if s else None,
                              "call_date": s["call_date"] if s else None})  # fmt: skip
            claims.append({"feature": c["feature"], "direction": c["label"],
                           "statement": plain(c["claim_text"]), "reason": c["reason"],
                           "citations": cites})  # fmt: skip
    return {
        "data": {
            **body,
            "summary": plain(row["summary"]) if row["summary"] else None,
            "claims": claims,
            "prompt_version": prompt_version,
            "model_version": model,
            "disclaimer": ag.DISCLAIMER,
        },
        "warnings": [],
    }
