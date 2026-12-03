"""The rules of the prediction endpoints (SV-02). Validation comes first, before any lookup
(SV-05). Nothing here runs a model or calls a data source (SV-01)."""

import re
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import Connection

from earnings.api import artefacts
from earnings.api import repositories as repo
from earnings.api.errors import ApiError

TICKER = re.compile(r"^[A-Za-z0-9.\-]{1,10}$")  # Product FR-20
DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE = 20, 100  # Product API-05
# the test years, fixed by the split (Modelling MD-03); a test keeps this equal to split.PARTS
TEST_WINDOW = (date(2023, 1, 1), date(2024, 12, 31))
LABELS = {"T0": "pre-call forecast", "T1": "post-call nowcast"}  # decision C-17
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
