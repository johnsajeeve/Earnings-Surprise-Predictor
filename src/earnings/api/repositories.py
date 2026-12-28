"""The only code that touches the database (SV-02). Every function takes an open connection of the
API role, which can read and cannot write. Nothing here calls a data source or a model (SV-01)."""

from datetime import date
from typing import Any

from sqlalchemy import Connection, text

# the cutoff day of an event: the earlier of its announcement date and its call date
CUTOFF = "LEAST(e.announcement_date, COALESCE(e.transcript_date, e.announcement_date))"


def ticker_known(conn: Connection, ticker: str) -> bool:
    return (
        conn.execute(
            text("SELECT 1 FROM ticker_history WHERE upper(ticker) = :t LIMIT 1"), {"t": ticker}
        ).first()
        is not None
    )


def company_for(conn: Connection, ticker: str, today: date) -> tuple[str, str] | None:
    """The company that holds the ticker today; for a ticker no longer held, the last holder."""
    row = conn.execute(
        text("SELECT c.company_id, c.name FROM ticker_history h JOIN company c USING (company_id) "
             "WHERE upper(h.ticker) = :t AND h.valid_from <= :d "
             "ORDER BY (h.valid_to IS NULL OR h.valid_to > :d) DESC, h.valid_from DESC LIMIT 1"),
        {"t": ticker, "d": today},
    ).first()  # fmt: skip
    return None if row is None else (row[0], row[1])


def index_status(conn: Connection, company_id: str, today: date) -> dict[str, Any]:
    """UX-12: whether the company is in the index today. "member", "left" (with the day its last
    membership ended) or "unknown" when no membership is stored."""
    row = conn.execute(
        text("SELECT valid_from, valid_to FROM index_membership WHERE company_id = :c "
             "AND valid_from <= :d ORDER BY valid_from DESC LIMIT 1"),
        {"c": company_id, "d": today},
    ).first()  # fmt: skip
    if row is None:
        return {"status": "unknown", "left_on": None}
    if row[1] is None or row[1] > today:
        return {"status": "member", "left_on": None}
    return {"status": "left", "left_on": row[1]}


def refresh_failed_on(conn: Connection) -> date | None:
    """ER-04, FR-07: the day the latest run of a failed job ended, or None when no job's latest run
    failed. A job that has run well since its failure no longer counts."""
    row = conn.execute(
        text("SELECT max(coalesce(ended_at, started_at)) FROM (SELECT DISTINCT ON (job_name) "
             "status, started_at, ended_at FROM ingestion_run "
             "ORDER BY job_name, started_at DESC) r WHERE status = 'failed'")
    ).scalar()  # fmt: skip
    return None if row is None else row.date()


def latest_event(conn: Connection, company_id: str, today: date) -> dict[str, Any] | None:
    """The most recent event of the company whose cutoff has passed and that has a stored T0
    prediction."""
    row = conn.execute(
        text(f"SELECT e.event_id, e.period_end, e.announcement_date FROM earnings_event e "
             f"WHERE e.company_id = :c AND {CUTOFF} <= :d AND EXISTS (SELECT 1 FROM prediction p "
             f"WHERE p.event_id = e.event_id AND p.prediction_point = 'T0') "
             f"ORDER BY {CUTOFF} DESC, e.event_id DESC LIMIT 1"),
        {"c": company_id, "d": today},
    ).mappings().first()  # fmt: skip
    return None if row is None else dict(row)


def predictions_of(conn: Connection, event_id: int) -> list[dict[str, Any]]:
    """The newest stored prediction of each prediction point of the event."""
    rows = conn.execute(
        text("SELECT DISTINCT ON (prediction_point) prediction_id, prediction_point, "
             "model_version, predicted_class, probabilities, confidence, top_features, "
             "input_as_of, created_at "
             "FROM prediction WHERE event_id = :e ORDER BY prediction_point, created_at DESC, "
             "prediction_id DESC"),
        {"e": event_id},
    ).mappings().all()  # fmt: skip
    return [dict(r) for r in rows]


def model_record(conn: Connection, model_version: str) -> dict[str, Any] | None:
    row = conn.execute(
        text("SELECT trained_on_from, trained_on_to, training_event_count, retrained_at "
             "FROM model_version WHERE model_version = :m"),
        {"m": model_version},
    ).mappings().first()  # fmt: skip
    return None if row is None else dict(row)


def thresholds_in_force(conn: Connection) -> tuple[float, float] | None:
    row = conn.execute(
        text("SELECT low, high FROM threshold_freeze ORDER BY freeze_id DESC LIMIT 1")
    ).first()
    return None if row is None else (float(row[0]), float(row[1]))


def history(
    conn: Connection, company_id: str, start: date | None, end: date | None, limit: int, offset: int
) -> tuple[list[dict[str, Any]], int]:
    """T0 predictions of the company's events with the event's SUE (None while unknown), newest
    first, and the total number in the range."""
    params = {"c": company_id, "a": start, "b": end}
    where = ("e.company_id = :c AND p.prediction_point = 'T0' "
             "AND (CAST(:a AS date) IS NULL OR e.announcement_date >= :a) "
             "AND (CAST(:b AS date) IS NULL OR e.announcement_date <= :b)")  # fmt: skip
    total = conn.execute(
        text(
            f"SELECT count(*) FROM prediction p JOIN earnings_event e USING (event_id) "
            f"WHERE {where}"
        ),
        params,
    ).scalar_one()
    rows = conn.execute(
        text(f"SELECT e.event_id, e.announcement_date, e.sue, p.created_at, p.predicted_class, "
             f"p.confidence, p.model_version FROM prediction p JOIN earnings_event e USING "
             f"(event_id) WHERE {where} ORDER BY e.announcement_date DESC, p.prediction_id DESC "
             f"LIMIT :l OFFSET :o"),
        {**params, "l": limit, "o": offset},
    ).mappings().all()  # fmt: skip
    return [dict(r) for r in rows], int(total)


def universe(conn: Connection, today: date) -> list[tuple[str, str]]:
    rows = conn.execute(
        text("SELECT h.ticker, c.name FROM ticker_history h JOIN company c USING (company_id) "
             "WHERE h.valid_from <= :d AND (h.valid_to IS NULL OR h.valid_to > :d) "
             "ORDER BY h.ticker"),
        {"d": today},
    ).all()  # fmt: skip
    return [(r[0], r[1]) for r in rows]


# the evaluation report (EP-07, MD-21): read only, never recomputed

REPORT_COLUMNS = ("report_id, model_version, prediction_point, metric, value, low, high, "
                  "label_route, created_at")  # fmt: skip


def report_rows_of(conn: Connection, versions: list[str]) -> list[dict[str, Any]]:
    """Every stored report row of the given report names, in a fixed order."""
    rows = conn.execute(
        text(f"SELECT {REPORT_COLUMNS} FROM evaluation_report "
             f"WHERE model_version = ANY(:v) ORDER BY prediction_point, model_version, metric, "
             f"report_id"),
        {"v": versions},
    ).mappings().all()  # fmt: skip
    return [dict(r) for r in rows]


def versions_marked(conn: Connection, marker: str) -> list[str]:
    """The model versions the report job marked as the full or the tabular model, by the row
    `n_full` or `n_tabular` it stored for them."""
    rows = conn.execute(
        text("SELECT DISTINCT model_version FROM evaluation_report WHERE metric = :m "
             "ORDER BY model_version"),
        {"m": marker},
    ).all()  # fmt: skip
    return [r[0] for r in rows]


def signed_off(conn: Connection, versions: list[str]) -> set[str]:
    rows = conn.execute(
        text("SELECT DISTINCT subject FROM signoff WHERE subject_kind = 'model version' "
             "AND subject = ANY(:v)"),
        {"v": versions},
    ).all()  # fmt: skip
    return {r[0] for r in rows}


# ---- explanation jobs (SV-06). The API role may insert a pending row and nothing else (DB-02) ----


def explanation_key(
    conn: Connection, prediction_id: int, prompt: str, model: str
) -> dict[str, Any] | None:
    row = conn.execute(
        text("SELECT * FROM explanation WHERE prediction_id = :p AND prompt_version = :v "
             "AND llm_model_version = :m"),
        {"p": prediction_id, "v": prompt, "m": model},
    ).mappings().first()  # fmt: skip
    return None if row is None else dict(row)


def insert_pending(conn: Connection, prediction_id: int, prompt: str, model: str) -> int | None:
    """The new job's id, or None when the key already exists (a second request, or a race)."""
    new = conn.execute(
        text("INSERT INTO explanation (prediction_id, prompt_version, llm_model_version) "
             "VALUES (:p, :v, :m) ON CONFLICT ON CONSTRAINT explanation_key DO NOTHING "
             "RETURNING explanation_id"),
        {"p": prediction_id, "v": prompt, "m": model},
    ).scalar()  # fmt: skip
    conn.commit()
    return None if new is None else int(new)


def mark_queue_failed(conn: Connection, job: int) -> None:
    """The one change the API role may make to a row: pending to failed, "queue unavailable"."""
    conn.execute(text("SELECT fail_queued_explanation(:id)"), {"id": job})
    conn.commit()


def explanation_by_id(conn: Connection, job: int) -> dict[str, Any] | None:
    row = conn.execute(
        text("SELECT * FROM explanation WHERE explanation_id = :id"), {"id": job}
    ).mappings().first()  # fmt: skip
    return None if row is None else dict(row)


def verified_claims(conn: Connection, job: int) -> list[dict[str, Any]]:
    rows = conn.execute(
        text("SELECT feature, claim_text, label, reason, evidence_ids FROM claim_label "
             "WHERE explanation_id = :id AND verification_status = 'verified' ORDER BY claim_id"),
        {"id": job},
    ).mappings().all()  # fmt: skip
    return [dict(r) for r in rows]


def sentences_by_id(conn: Connection, ids: list[int]) -> dict[int, dict[str, Any]]:
    """AG-11: the stored text of the cited sentences, with the date of their call."""
    if not ids:
        return {}
    rows = conn.execute(
        text("SELECT s.sentence_id, s.text, t.call_date FROM transcript_sentence s "
             "JOIN transcript t ON t.transcript_id = s.transcript_id "
             "WHERE s.sentence_id = ANY(:ids)"),
        {"ids": ids},
    ).mappings().all()  # fmt: skip
    return {int(r["sentence_id"]): dict(r) for r in rows}
