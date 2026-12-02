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
