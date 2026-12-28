"""The evaluation report: metrics, intervals, baselines and the headline comparison, written to
`evaluation_report` (Modelling MD-08, MD-10, MD-11, MD-15 to MD-19, MD-21; Product FR-06, TR-01,
TR-02, TR-06; Project-Wide SC-04).

`build` is pure: it takes probabilities and true classes and returns the rows. `predict_all`
needs XGBoost (worker image). `run` is the final evaluation job: it makes the one read of the test
years, so it runs only after John's written approval of that read, and it refuses synthetic input.
Nothing here is run on the real test years yet.
"""

import json
import sys
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import Engine, text

from earnings import metrics as m
from earnings import split, thresholds, train, tune

SOURCES = ("real", "synthetic")
# The rows of the one test read, saved beside the frozen models the moment they are read, so that a
# failure later in the job can be resumed from them without reading the test years again. They hold
# private data and stay on the data volume.
SAVED_READ = "test_read_rows.json"
BASELINES = ("majority", "previous")


class ReportError(RuntimeError):
    pass


class SyntheticInput(ReportError):
    """The evaluation job reads real data only (SC-04)."""


@dataclass(frozen=True)
class Row:
    model_version: str
    prediction_point: str
    metric: str
    value: float
    low: float | None
    high: float | None


@dataclass(frozen=True)
class Scored:
    """One model at one prediction point: its run name, and its probabilities for the events, as
    the model gave them (raw) and after the frozen temperature (calibrated)."""

    model: str  # tabular or full
    point: str
    version: str
    raw: list[list[float]]
    calibrated: list[list[float]]


def _all(version: str, point: str, y: Sequence[int], probs: Sequence[Sequence[float]],
         resamples: int, seed: int) -> list[Row]:  # fmt: skip
    """The six MD-15 metrics with 95% intervals, the log loss, and the per-class table."""
    out: list[Row] = []
    for name in m.METRICS:
        try:
            it = m.metric_interval(name, y, probs, resamples, seed)
        except m.MetricUndefined:
            continue  # a metric with no value on these events is not stored as a number
        out.append(Row(version, point, name, it.estimate, it.low, it.high))
    out.append(Row(version, point, "log_loss", tune.log_loss(probs, y), None, None))
    for c in m.per_class(y, probs):
        for key in ("precision", "recall", "f1"):
            if c[key] is not None:
                out.append(Row(version, point, f"{key}:{c['class']}", float(c[key]), None, None))
    return out


def build(
    scored: Sequence[Scored],
    event_ids: dict[str, list[int]],
    classes: dict[str, list[int]],
    announced_years: dict[str, list[int]],
    baseline_rows: dict[str, m.Comparison],
    resamples: int,
    seed: int,
    headline_metric: str,
    fits_counted: int,
) -> list[Row]:
    """All report rows. `event_ids`, `classes` and `announced_years` are by prediction point, in
    the order the probabilities are in. `baseline_rows` holds, for each point, the events left for
    comparison (MD-18) and the two naive baselines. Models are scored on those events only, so
    every model and baseline sees the same rows. `headline_metric` has no default: the choice of
    one headline number is not made yet."""
    if headline_metric not in m.METRICS:
        raise ReportError(f"headline_metric is one of {sorted(m.METRICS)}")
    rows: list[Row] = []
    for point, base in baseline_rows.items():
        keep = [event_ids[point].index(i) for i in base.event_ids]
        y = [classes[point][k] for k in keep]
        if y != base.y:
            raise ReportError("the baseline rows and the model rows are not the same events")
        rows.append(
            Row("baselines", point, "excluded_no_previous_event", len(base.excluded), None, None)
        )
        rows.append(Row("baselines", point, "events_scored", len(y), None, None))
        for name, probs in (("majority", base.majority), ("previous", base.previous)):
            rows += _all(f"baseline:{name}", point, y, probs, resamples, seed)
        # class shares of each year, and in all (MD-16)
        by_year: dict[int, list[int]] = defaultdict(list)
        for c, yr in zip(classes[point], announced_years[point], strict=True):
            by_year[yr].append(c)
        for yr, found in sorted(by_year.items()):
            for k, cname in enumerate(m.CLASSES):
                rows.append(
                    Row(
                        "labels",
                        point,
                        f"share:{yr}:{cname}",
                        found.count(k) / len(found),
                        None,
                        None,
                    )
                )
        for s in (x for x in scored if x.point == point):
            raw = [s.raw[k] for k in keep]
            cal = [s.calibrated[k] for k in keep]
            rows += _all(s.version, point, y, cal, resamples, seed)
            rows.append(Row(s.version, point, "brier_uncalibrated", m.brier(y, raw), None, None))
            rows.append(
                Row(s.version, point, "log_loss_uncalibrated", tune.log_loss(raw, y), None, None)
            )
            rows.append(Row(s.version, point, f"n_{s.model}", len(y), None, None))
        if point == "T0":  # the headline comparison, named before the test read (C-74 f)
            full = next((x for x in scored if x.point == point and x.model == "full"), None)
            tab = next((x for x in scored if x.point == point and x.model == "tabular"), None)
            if full is None or tab is None:
                raise ReportError("the headline comparison needs the full and tabular models at T0")
            it = m.difference_interval(
                headline_metric,
                y,
                [full.calibrated[k] for k in keep],
                [tab.calibrated[k] for k in keep],
                resamples,
                seed,
            )
            rows.append(Row(full.version, point, f"headline:{headline_metric}:full_minus_tabular",
                            it.estimate, it.low, it.high))  # fmt: skip
        rows.append(Row("report", point, "fits_counted", fits_counted, None, None))
        rows.append(Row("report", point, "resamples", resamples, None, None))
    return rows


def figure_problems(rows: Sequence[Row], label_route: str) -> list[str]:
    """MD-26: every figure of a model or baseline has an interval, and its point has the period
    (the years of the label shares), the number of events, the label definition (the route) and
    the baselines scored on the same events. A report with a gap is not written."""
    problems: list[str] = []
    if not label_route.strip():
        problems.append("no label route (the label definition)")
    points = sorted({r.prediction_point for r in rows})
    for point in points:
        here = [r for r in rows if r.prediction_point == point]
        if not any(r.model_version == "labels" and r.metric.startswith("share:") for r in here):
            problems.append(f"{point}: no period (label shares by year)")
        if not any(r.model_version == "baselines" and r.metric == "events_scored" for r in here):
            problems.append(f"{point}: no baselines scored on the same events")
        for r in here:
            figure = r.metric in m.METRICS and r.model_version not in ("labels", "report")
            if figure and (r.low is None or r.high is None):
                problems.append(f"{point} {r.model_version} {r.metric}: no interval")
            if figure and r.model_version.startswith("baseline:") is False:
                if not any(x.metric.startswith("n_") and x.model_version == r.model_version
                           for x in here):  # fmt: skip
                    problems.append(f"{point} {r.model_version} {r.metric}: no number of events")
    return problems


def predict_all(frozen_dir: Path, rows_by_point: dict[str, list[split.Row]]) -> list[Scored]:
    """Load the four frozen models (checksum verified) and give each event's raw and calibrated
    probabilities. Needs XGBoost."""
    frozen = json.loads((frozen_dir / tune.FROZEN_FILE).read_text("utf-8"))
    out: list[Scored] = []
    for entry in frozen["models"]:
        booster, record = train.load_model(frozen_dir / tune.MODELS_DIR / entry["run"])
        raw = train.predict(booster, record, rows_by_point[entry["prediction_point"]])
        cal = tune.with_temperature(raw, float(entry["temperature"]))
        out.append(Scored(entry["model"], entry["prediction_point"], entry["run"], raw, cal))
    return out


def write_rows(engine: Engine, rows: Sequence[Row], label_route: str) -> int:
    """Append the rows to evaluation_report. Returns how many."""
    with engine.begin() as conn:
        for r in rows:
            conn.execute(
                text("INSERT INTO evaluation_report (model_version, prediction_point, metric, "
                     "value, low, high, label_route) VALUES (:m, :p, :n, :v, :l, :h, :r)"),
                {"m": r.model_version, "p": r.prediction_point, "n": r.metric, "v": r.value,
                 "l": r.low, "h": r.high, "r": label_route},
            )  # fmt: skip
    return len(rows)


def refuse_synthetic(source: str) -> None:
    if source not in SOURCES:
        raise ReportError(f"source is one of {SOURCES}")
    if source != "real":
        raise SyntheticInput("the evaluation job reads real data only (SC-04)")


def companies_of(engine: Engine, event_ids: Sequence[int]) -> dict[int, str]:
    with engine.connect() as conn:
        found = conn.execute(
            text("SELECT event_id, company_id FROM earnings_event WHERE event_id = ANY(:i)"),
            {"i": list(event_ids)},
        ).all()
    return {int(i): c for i, c in found}


def _save(path: Path, got: dict[str, list[split.Row]]) -> None:
    body = {p: [{"event_id": r.event_id, "announced": r.announced.isoformat(), "sue": r.sue,
                 "values": r.values} for r in rows] for p, rows in got.items()}  # fmt: skip
    with path.open("x", encoding="utf-8") as fh:  # never overwritten
        json.dump(body, fh)


def _load(path: Path) -> dict[str, list[split.Row]]:
    from datetime import date

    body = json.loads(path.read_text("utf-8"))
    return {p: [split.Row(r["event_id"], date.fromisoformat(r["announced"]), float(r["sue"]),
                          r["values"]) for r in rows] for p, rows in body.items()}  # fmt: skip


def _read_or_resume(
    engine: Engine, saved: Path, version: str, runs: str, job: str
) -> dict[str, list[split.Row]]:
    """The one read, saved at once; or, after a failure later in the job, the saved rows, but only
    when the log holds the read for these models and no report row has been written for them."""
    with engine.connect() as conn:
        logged = conn.execute(text("SELECT model_version, row_count FROM test_read_log")).first()
    if logged is None:
        if saved.exists():
            raise ReportError(f"{saved} exists but the log holds no read: it is not used")
        got = split.read_test_once(engine, version, runs, job)
        _save(saved, got)
        return got
    if logged[0] != runs or not saved.exists():
        raise split.AlreadyRead("the test years were read once already (ML-02)")
    with engine.connect() as conn:
        done = conn.execute(
            text("SELECT 1 FROM evaluation_report WHERE model_version = ANY(:m) LIMIT 1"),
            {"m": runs.split(",")},
        ).first()
    if done:
        raise split.AlreadyRead("the test years were read and the report is written")
    got = _load(saved)
    if len(got.get("T0", [])) != logged[1]:
        raise ReportError("the saved read does not match the logged row count")
    return got


def run(
    engine: Engine,
    frozen_dir: Path,
    source: str,
    approval: str,
    headline_metric: str,
    resamples: int,
    seed: int,
    label_route: str = "time-series",
) -> int:
    """THE final evaluation job. Refuses synthetic input and refuses without the decision that
    holds John's written approval of the one test read. Reads the test years once, writes the
    report, returns the number of rows written."""
    refuse_synthetic(source)
    if not approval.strip():
        raise ReportError("the one test read needs the decision that holds John's written approval")
    frozen = json.loads((frozen_dir / tune.FROZEN_FILE).read_text("utf-8"))
    freeze = thresholds.current(engine)
    if (
        freeze is None
        or freeze.low != float(frozen["thresholds"]["low"])
        or freeze.high != float(frozen["thresholds"]["high"])
    ):
        raise ReportError("the thresholds in force are not the ones frozen with the models")
    version = frozen["feature_set_version"]
    runs = ",".join(sorted(e["run"] for e in frozen["models"]))
    got = _read_or_resume(engine, frozen_dir / SAVED_READ, version, runs, f"report ({approval})")
    earlier = split.load(engine, "train", "T0", version) + split.load(
        engine, "validation", "T0", version
    )
    ids = {p: [r.event_id for r in rows] for p, rows in got.items()}
    classes = {p: train.labels(rows, freeze.low, freeze.high) for p, rows in got.items()}
    years = {p: [r.announced.year for r in rows] for p, rows in got.items()}
    company = companies_of(engine, [r.event_id for r in earlier] + ids["T0"])
    cls_of = {
        r.event_id: train.labels([r], freeze.low, freeze.high)[0] for r in earlier + got["T0"]
    }
    history = [m.Event(i, int(company[i]), d, cls_of[i]) for i, d in
               ((r.event_id, r.announced.isoformat()) for r in earlier + got["T0"])]  # fmt: skip
    train_classes = train.labels(
        split.load(engine, "train", "T0", version), freeze.low, freeze.high
    )
    base = {p: m.comparison_rows(history, ids[p], train_classes) for p in got}
    rows = build(predict_all(frozen_dir, got), ids, classes, years, base, resamples, seed,
                 headline_metric, int(frozen["variants"]))  # fmt: skip
    problems = figure_problems(rows, label_route)
    if problems:
        raise ReportError("the report has figures without their context: " + "; ".join(problems))
    return write_rows(engine, rows, label_route)


def main(argv: list[str]) -> int:
    """python -m earnings.report FROZEN_DIR APPROVAL_DECISION HEADLINE_METRIC RESAMPLES SEED

    Reads the test years ONCE. Do not run without John's written approval of that read."""
    from earnings.db import get_engine

    if len(argv) != 6:
        print(main.__doc__)
        return 2
    n = run(
        get_engine("worker"), Path(argv[1]), "real", argv[2], argv[3], int(argv[4]), int(argv[5])
    )
    print(f"{n} rows written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
