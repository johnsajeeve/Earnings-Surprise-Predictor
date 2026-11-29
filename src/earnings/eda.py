"""Exploratory figures for the class thresholds, and the feature report (Feature Engineering
FE-31, FE-06; Data LB-06, VL-06, TH-07).

Everything that informs a decision is computed from 2015 to 2021 only: later rows are left out by
the query itself. Nothing is frozen here. The thresholds are the owner's decision.
"""

import json
import statistics as st
import sys
from collections.abc import Sequence
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, text

from earnings import features as ft

FIRST_DAY, LAST_DAY = date(2015, 1, 1), date(2021, 12, 31)  # the training window
CLASSES = ("miss", "in-line", "beat")
MIN_CLASS_SHARE = 0.10  # TH-07, per class and year
SYMMETRIC_CUTOFFS = (0.25, 0.5, 0.75, 1.0, 1.25, 1.5)


def training_surprises(engine: Engine) -> list[tuple[int, float]]:
    """(year of the announcement, SUE) of every usable event of the training window."""
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT extract(year FROM announcement_date)::int, sue FROM earnings_event "
                 "WHERE status = 'included' AND sue IS NOT NULL AND announcement_date "
                 "BETWEEN :a AND :b ORDER BY announcement_date, event_id"),
            {"a": FIRST_DAY, "b": LAST_DAY},
        ).all()  # fmt: skip
    return [(r[0], float(r[1])) for r in rows]


def class_of(sue: float, low: float, high: float) -> str:
    """Beat above the upper cut-off, miss below the lower one, in-line between and on them."""
    return "beat" if sue > high else "miss" if sue < low else "in-line"


def class_shares(rows: Sequence[tuple[int, float]], low: float, high: float) -> dict[str, Any]:
    """Shares per year and over the window, with each year and class under 10% listed (VL-06)."""
    if low > high:
        raise ValueError("the lower cut-off is above the upper one")
    years: dict[int, list[str]] = {}
    for year, sue in rows:
        years.setdefault(year, []).append(class_of(sue, low, high))

    def shares(labels: list[str]) -> dict[str, float]:
        return {c: labels.count(c) / len(labels) for c in CLASSES}

    per_year = {y: {"events": len(v), **shares(v)} for y, v in sorted(years.items())}
    everything = [label for v in years.values() for label in v]
    below = [
        {"year": y, "class": c, "share": s[c]}
        for y, s in per_year.items()
        for c in CLASSES
        if s[c] < MIN_CLASS_SHARE
    ]
    return {
        "low": low,
        "high": high,
        "per_year": per_year,
        "all_years": shares(everything) if everything else {},
        "smallest_class_share_in_a_year": min(
            (s[c] for s in per_year.values() for c in CLASSES), default=None
        ),
        "below_10_percent": below,
    }


def quantile_cutoffs(rows: Sequence[tuple[int, float]]) -> tuple[float, float]:
    """The two values that cut the training surprises into thirds."""
    lower, upper = st.quantiles([s for _, s in rows], n=3, method="inclusive")
    return lower, upper


def threshold_options(rows: Sequence[tuple[int, float]]) -> dict[str, Any]:
    values = [s for _, s in rows]
    out: dict[str, Any] = {
        "window": [FIRST_DAY.isoformat(), LAST_DAY.isoformat()],
        "events": len(values),
        "sue": {
            "median": st.median(values),
            "quartiles": st.quantiles(values, n=4, method="inclusive"),
        },
        "options": {f"plus or minus {c}": class_shares(rows, -c, c) for c in SYMMETRIC_CUTOFFS},
    }
    out["options"]["thirds of the training window"] = class_shares(rows, *quantile_cutoffs(rows))
    return out


# ---- the feature report (FE-31) ------------------------------------------------------------------


def feature_report(engine: Engine, version: str | None = None) -> dict[str, Any]:
    """From the stored records of one version: for each point and column, how many events, the
    share unavailable by year with its reasons, and the mean and standard deviation by year. The
    figures over the whole training window are the baseline for drift (Product MR-05). Records of
    later years are not read. By sector: not possible, no dated sector history exists."""
    version = version or ft.feature_set_version()
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT extract(year FROM e.announcement_date)::int AS year, "
                 "f.prediction_point AS point, f.features FROM feature_vector f "
                 "JOIN earnings_event e USING (event_id) WHERE f.feature_set_version = :v "
                 "AND e.announcement_date BETWEEN :a AND :b ORDER BY e.event_id"),
            {"v": version, "a": FIRST_DAY, "b": LAST_DAY},
        ).all()  # fmt: skip
        total, cut = conn.execute(
            text("SELECT count(*), count(*) FILTER (WHERE s.truncated) FROM transcript_sentence s "
                 "JOIN transcript t USING (transcript_id) WHERE t.call_date <= :b"),
            {"b": LAST_DAY},
        ).one()  # fmt: skip
    if not rows:
        raise LookupError(f"no stored records under version {version}")

    def summary(values: list[float | None]) -> dict[str, Any]:
        known = [v for v in values if v is not None]
        return {
            "events": len(values),
            "unavailable_share": 1 - len(known) / len(values),
            "mean": st.fmean(known) if known else None,
            "standard_deviation": st.stdev(known) if len(known) > 1 else None,
        }

    points: dict[str, Any] = {}
    for point in ft.POINTS:
        mine = [r for r in rows if r.point == point]
        if not mine:
            continue
        columns = {}
        for name in ft.columns(point):
            reasons: dict[str, int] = {}
            for r in mine:
                code = r.features["reasons"].get(name)
                if code:
                    reasons[code] = reasons.get(code, 0) + 1
            columns[name] = {
                "training_window": summary([r.features["values"][name] for r in mine]),
                "by_year": {
                    y: summary([r.features["values"][name] for r in mine if r.year == y])
                    for y in sorted({r.year for r in mine})
                },
                "reasons": dict(sorted(reasons.items())),
            }
        points[point] = {"events": len(mine), "columns": columns}
    return {
        "feature_set_version": version,
        "window": [FIRST_DAY.isoformat(), LAST_DAY.isoformat()],
        "sector": "no dated sector history exists (Data SEC-01)",
        "sentences_to_the_end_of_the_window": total,
        "truncated_sentences": cut,
        "truncated_share": cut / total if total else None,
        "points": points,
    }


def main(argv: list[str]) -> int:
    """python -m earnings.eda thresholds OUT.json | report OUT.json"""
    from earnings.db import get_engine

    if len(argv) < 3 or argv[1] not in ("thresholds", "report"):
        print(main.__doc__)
        return 2
    engine = get_engine("worker")
    out = (
        threshold_options(training_surprises(engine))
        if argv[1] == "thresholds"
        else feature_report(engine)
    )
    Path(argv[2]).write_text(json.dumps(out, indent=1, default=str) + "\n", encoding="utf-8")
    print("written", argv[2])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
