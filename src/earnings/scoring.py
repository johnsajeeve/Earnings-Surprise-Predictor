"""Score events with a registered model and store one prediction per event, point and model
version (Modelling MD-12, MD-22; Product FR-01, FR-04, FR-11, FR-22).

`outputs` needs XGBoost (worker image): it loads the checked artefact and gives each event's
calibrated probabilities and the SHAP values of the predicted class. `score_new` finds the events
with a feature record and no prediction yet, and stores them; a second run adds none. A T0
prediction is refused if any input it records is dated on or after the event's cutoff day (FR-22).
"""

import json
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, text

from earnings import metrics as m
from earnings import registry, split, train, tune

TOP = 3  # the three largest SHAP values are stored (FR-01, FR-04)


class ScoringError(RuntimeError):
    pass


@dataclass(frozen=True)
class Output:
    event_id: int
    probabilities: list[float]  # calibrated, in the class order miss, in-line, beat
    top_features: list[dict[str, Any]]


def outputs(folder: Path, temperature: float, rows: Sequence[split.Row]) -> list[Output]:
    """Calibrated probabilities and the top SHAP values of the predicted class. Needs XGBoost."""
    from earnings import explain

    booster, record = train.load_model(folder)
    raw = train.predict(booster, record, rows)
    cal = tune.with_temperature(raw, temperature)
    out = []
    for row, probs, e in zip(rows, cal, explain.explain(booster, record, rows), strict=True):
        if m.CLASSES[m.predicted(probs)] != e.predicted:
            raise ScoringError(f"event {row.event_id}: SHAP explains another class")
        # ties at the cut broken by feature name, as the agent selects (AG-03)
        top = sorted(e.contributions, key=lambda c: (-abs(c.shap), c.feature))[:TOP]
        out.append(Output(row.event_id, probs, [
            {"feature": c.feature, "value": c.value, "shap": c.shap, "direction": c.direction}
            for c in top
        ]))  # fmt: skip
    return out


def check_as_of(point: str, as_of: dict[str, Any]) -> None:
    """FR-22: every input of a T0 prediction is dated before the cutoff day. A T1 prediction uses
    its own call, which is after it, and says so by its label."""
    cutoff = date.fromisoformat(as_of["day"])
    dated = {k: v for k, v in as_of.items() if k != "day" and k.endswith(("date", "session"))}
    if point == "T0":
        late = {k: v for k, v in dated.items() if date.fromisoformat(v) >= cutoff}
        if late:
            raise ScoringError(f"a T0 input is dated on or after the cutoff {cutoff}: {late}")


def warnings_of(reasons: dict[str, str], values: dict[str, Any]) -> list[str]:
    out = []
    if any("earlier" in r or "history" in r for r in reasons.values()):
        out.append("Limited history")  # Product ER-06
    missing = sum(v is None for v in values.values())
    if missing:
        out.append(f"{missing} of {len(values)} inputs unavailable")
    return out


Scorer = Callable[[Path, float, Sequence[split.Row]], list[Output]]


def score_new(engine: Engine, folder: Path, scorer: Scorer = outputs) -> dict[str, int]:
    """Score every event that has a feature record at the model's version and point and no
    prediction from this model yet. The model must be registered, with its temperature."""
    record = json.loads((folder / train.RECORD_FILE).read_text("utf-8"))
    version, point = folder.name, record["config"]["prediction_point"]
    # stored predictions are served, so only a promoted model scores (Product ML-06)
    try:
        registry.check_promotable(engine, version)
    except registry.NotPromotable as err:
        raise ScoringError(f"only a model that passed the promotion gate scores: {err}") from err
    with engine.connect() as conn:
        cal = conn.execute(
            text("SELECT calibration FROM model_version WHERE model_version = :m"), {"m": version}
        ).scalar()
        if cal is None:
            raise ScoringError(f"{version} is not registered: only a registered model scores")
        if "temperature" not in cal:
            raise ScoringError(f"{version} has no temperature in its record (MD-11)")
        found = conn.execute(
            text("SELECT f.event_id, e.announcement_date, f.features FROM feature_vector f "
                 "JOIN earnings_event e USING (event_id) WHERE f.prediction_point = :p AND "
                 "f.feature_set_version = :v AND NOT EXISTS (SELECT 1 FROM prediction x WHERE "
                 "x.event_id = f.event_id AND x.prediction_point = :p AND x.model_version = :m) "
                 "ORDER BY f.event_id"),
            {"p": point, "v": record["feature_set_version"], "m": version},
        ).all()  # fmt: skip
    if not found:
        return {"scored": 0, "model_version_events": 0}
    rows = [split.Row(i, d, math.nan, f["values"]) for i, d, f in found]
    for _, _, f in found:
        check_as_of(point, f["as_of"])
    results = scorer(folder, float(cal["temperature"]), rows)
    stored = 0
    with engine.begin() as conn:
        for (event_id, _, f), out in zip(found, results, strict=True):
            if out.event_id != event_id:
                raise ScoringError("the scorer returned the events in another order")
            k = m.predicted(out.probabilities)
            as_of = {**f["as_of"], "warnings": warnings_of(f.get("reasons", {}), f["values"])}
            stored += conn.execute(
                text("INSERT INTO prediction (event_id, prediction_point, model_version, "
                     "feature_set_version, predicted_class, probabilities, confidence, "
                     "top_features, input_as_of) VALUES (:e, :p, :m, :v, :c, CAST(:pr AS jsonb), "
                     ":cf, CAST(:tf AS jsonb), CAST(:ia AS jsonb)) "
                     "ON CONFLICT ON CONSTRAINT prediction_one_per_point DO NOTHING"),
                {"e": event_id, "p": point, "m": version, "v": record["feature_set_version"],
                 "c": m.CLASSES[k],
                 "pr": json.dumps(dict(zip(m.CLASSES, out.probabilities, strict=True))),
                 "cf": m.confidence(out.probabilities), "tf": json.dumps(out.top_features),
                 "ia": json.dumps(as_of)},
            ).rowcount  # fmt: skip
    return {"scored": stored, "model_version_events": len(found)}
