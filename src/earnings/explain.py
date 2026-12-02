"""SHAP values of the predicted class, and the direction labels (Modelling MD-12, MD-13, MD-14;
Product FR-04, ML-04). Decision C-75 (D-42 b): the values are those of the class the model
predicts, and a feature's direction is stated relative to that class.

XGBoost's own contribution output is used (`pred_contribs`), on the model loaded from its checked
artefact, not on a copy in memory. Runs in the worker image, which has XGBoost.
"""

import math
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any

from earnings import split, train

TOLERANCE = 1e-4  # MD-12-AC1: values plus base equal the raw score to this


class ShapError(RuntimeError):
    """The output has a layout this code was not written for, or does not add up."""


@dataclass(frozen=True)
class Contribution:
    feature: str
    value: float | None  # None where the feature is missing
    shap: float
    direction: str  # "toward miss", "away from miss", ...


@dataclass(frozen=True)
class Explained:
    event_id: int
    predicted: str
    base_value: float
    raw_score: float
    contributions: list[Contribution]  # every feature, in the model's column order


def direction(shap: float, predicted_class: str) -> str:
    """MD-13: positive is toward the predicted class, negative is away from it."""
    if shap > 0:
        return f"toward {predicted_class}"
    if shap < 0:
        return f"away from {predicted_class}"
    return f"no effect on {predicted_class}"


def _matrices(booster: Any, record: dict[str, Any], rows: Sequence[split.Row]) -> tuple[Any, Any]:
    import numpy as np
    import xgboost as xgb

    data = xgb.DMatrix(
        np.array(train.matrix(rows, record["columns"])),
        missing=np.nan,
        feature_names=record["columns"],
    )
    contribs = booster.predict(data, pred_contribs=True)
    margin = booster.predict(data, output_margin=True)
    classes, features = len(record["classes"]), len(record["columns"])
    # the layout differs between versions (MD-12): this code is written for one array per row,
    # one block per class, the features and then the base value
    if contribs.shape != (len(rows), classes, features + 1) or margin.shape != (len(rows), classes):
        raise ShapError(
            f"unexpected shape {contribs.shape} for {len(rows)} rows, {classes} classes and "
            f"{features} features (xgboost {record['xgboost_version']})"
        )
    return contribs, margin


def explain(booster: Any, record: dict[str, Any], rows: Sequence[split.Row]) -> list[Explained]:
    """For each row, the SHAP values of the predicted class (the class with the largest raw
    score), with the base value for that class. The sum is checked against the raw score."""
    if not rows:
        return []
    contribs, margin = _matrices(booster, record, rows)
    names = record["classes"]
    out: list[Explained] = []
    for i, row in enumerate(rows):
        k = max(range(len(names)), key=lambda j: (float(margin[i][j]), -j))
        values = [float(v) for v in contribs[i][k]]
        base, shap = values[-1], values[:-1]
        if abs(sum(shap) + base - float(margin[i][k])) > TOLERANCE:
            raise ShapError(f"event {row.event_id}: values plus base differ from the raw score")
        out.append(Explained(
            row.event_id, names[k], base, float(margin[i][k]),
            [Contribution(c, row.values[c], s, direction(s, names[k]))
             for c, s in zip(record["columns"], shap, strict=True)],
        ))  # fmt: skip
    return out


def global_importance(
    booster: Any, record: dict[str, Any], rows: Sequence[split.Row]
) -> dict[str, Any]:
    """MD-14: the mean absolute SHAP value of each feature over the rows, using the predicted
    class's values; and beside it, for each class, the mean absolute value over the rows that
    were predicted as that class (a reading of mine: the text says only "a per-class table")."""
    explained = explain(booster, record, rows)
    if not explained:
        raise ShapError("no rows")
    names = record["columns"]
    overall = {
        c: sum(abs(e.contributions[j].shap) for e in explained) / len(explained)
        for j, c in enumerate(names)
    }
    by_class: dict[str, dict[str, float]] = {}
    groups: dict[str, list[Explained]] = defaultdict(list)
    for e in explained:
        groups[e.predicted].append(e)
    for cls in record["classes"]:
        group = groups.get(cls, [])
        by_class[cls] = {
            c: (sum(abs(e.contributions[j].shap) for e in group) / len(group))
            if group
            else math.nan
            for j, c in enumerate(names)
        }
    return {"overall": overall, "by_predicted_class": by_class,
            "events_by_class": {c: len(groups.get(c, [])) for c in record["classes"]}}  # fmt: skip
