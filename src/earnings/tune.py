"""The parts of tuning that do not depend on the open modelling choices (Modelling MD-05, MD-19;
Product ML-02). The search itself, calibration and the freeze wait for D-42.

Tuning is handed the training years and 2022, never anything later. Every fit is written to a
ledger before it starts, so a fit that fails is counted too. Fitting runs in the worker image.
"""

import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import Engine

from earnings import split, thresholds, train


def rows_for_tuning(
    engine: Engine, point: str, version: str
) -> tuple[list[split.Row], list[split.Row]]:
    """The training rows and the 2022 rows of one prediction point (MD-05)."""
    found = split.load(engine, "train", point, version)
    validation = split.load(engine, "validation", point, version)
    if not found or not validation:
        raise split.SplitError("tuning needs training rows and 2022 rows")
    return found, validation


def log_loss(probabilities: Sequence[Sequence[float]], found: Sequence[int]) -> float:
    """The mean of minus the log of the probability given to the true class."""
    if not found or len(probabilities) != len(found):
        raise ValueError("one row of probabilities for each true class")
    return -sum(
        math.log(max(p[y], 1e-15)) for p, y in zip(probabilities, found, strict=True)
    ) / len(found)


def record_variant(ledger: Path, entry: dict[str, Any]) -> int:
    """Add one line to the ledger and return the number of variants in it (MD-19). Lines are only
    ever added."""
    line = json.dumps(entry, sort_keys=True, allow_nan=False)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    with ledger.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write(line + "\n")
    return count_variants(ledger)


def count_variants(ledger: Path) -> int:
    if not ledger.exists():
        return 0
    return sum(1 for line in ledger.read_text("utf-8").splitlines() if line.strip())


@dataclass(frozen=True)
class Trial:
    rounds: int  # the number of rounds with the lowest 2022 log loss
    validation_log_loss: float
    losses: list[float]  # the 2022 log loss after each round that was run
    booster: Any


def fit_with_early_stopping(
    training: Sequence[split.Row],
    validation: Sequence[split.Row],
    config: dict[str, Any],
    freeze: thresholds.Freeze,
    version: str,
    patience: int,
    ledger: Path,
) -> Trial:
    """One fit on the training rows, stopped on the 2022 log loss. `config["rounds"]` is the most
    rounds allowed. Neither it nor the patience has a default."""
    import numpy as np
    import xgboost as xgb

    train.check_config(config)
    if type(patience) is not int or patience < 1:
        raise train.ConfigError("patience is a whole number of rounds")
    split.check_part(training, "train")
    split.check_part(validation, "validation")
    columns = train.columns_for(config["model"], config["prediction_point"])
    found = train.labels(training, freeze.low, freeze.high)
    held = train.labels(validation, freeze.low, freeze.high)
    per_class = train.class_weights(found)
    if not config["class_weights"]:
        per_class = [1.0] * len(train.CLASSES)
    record_variant(ledger, {
        "kind": "tuning fit", "config": config, "patience": patience,
        "feature_set_version": version, "snapshot": train.snapshot_id(training, columns, found),
        "validation_snapshot": train.snapshot_id(validation, columns, held),
    })  # fmt: skip

    def matrix(rows: Sequence[split.Row], labels: list[int], weights: list[float] | None) -> Any:
        return xgb.DMatrix(
            np.array(train.matrix(rows, columns)), label=labels, weight=weights, missing=np.nan,
            feature_names=columns,
        )  # fmt: skip

    history: dict[str, Any] = {}
    booster = xgb.train(
        {**config["params"], **train.FIXED, "seed": config["seed"], "eval_metric": "mlogloss"},
        matrix(training, found, [per_class[y] for y in found]),
        num_boost_round=config["rounds"],
        evals=[(matrix(validation, held, None), "validation")],  # 2022 rows are not weighted
        early_stopping_rounds=patience,
        evals_result=history,
        verbose_eval=False,
    )
    losses = [float(v) for v in history["validation"]["mlogloss"]]
    best = int(booster.best_iteration) + 1
    return Trial(best, losses[best - 1], losses, booster[:best])
