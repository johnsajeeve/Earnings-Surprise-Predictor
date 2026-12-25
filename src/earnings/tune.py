"""Tuning, calibration and the freeze of the chosen models (Modelling MD-05, MD-08, MD-11,
MD-19; Product ML-02; decision C-74).

The approved search is in `tuning_plan.json`: random draws from listed values, the same draws for
every model, one fit each, stopped on the 2022 log loss; the lowest loss chooses. Each chosen
model gets one temperature, fitted on its 2022 predictions. The 2022 rows therefore both choose
and calibrate, so the 2022 figures are optimistic; the test years are used for neither.

Tuning is handed the training years and 2022, never anything later. Every fit is written to a
ledger before it starts, so a fit that fails is counted too. Fitting runs in the worker image.
No model has been fitted on real data (C-73).
"""

import hashlib
import json
import math
import random
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import Engine

from earnings import features as ft
from earnings import split, thresholds, train

PLAN = Path(__file__).parent / "tuning_plan.json"
PLAN_KEYS = (
    "decision", "written", "seed", "trials", "max_rounds", "patience", "models",
    "prediction_points", "headline", "further_comparisons_method", "space",
)  # fmt: skip
SPACE_KEYS = (*train.HYPERPARAMETERS, "class_weights")
LEDGER_FILE, FROZEN_FILE, MODELS_DIR = "variants.jsonl", "frozen.json", "models"
CODE_MODULES = ("split.py", "train.py", "tune.py")
# the temperature is searched between these; a best value at either end is an error, not a result
TEMPERATURE_RANGE = (0.05, 20.0)


class CalibrationError(RuntimeError):
    pass


class AlreadyFrozen(RuntimeError):
    """The chosen models of this folder are frozen. Nothing more is fitted into it (MD-08)."""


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


# ---- the approved search -------------------------------------------------------------------------


def read_plan(path: Path = PLAN, today: date | None = None) -> dict[str, Any]:
    """The search, with every value stated. It must be dated no later than the run (MD-05)."""
    plan: dict[str, Any] = json.loads(path.read_text("utf-8"))
    for what, found, wanted in (
        ("plan", plan, PLAN_KEYS), ("space", plan.get("space", {}), SPACE_KEYS),
    ):  # fmt: skip
        missing, extra = sorted(set(wanted) - set(found)), sorted(set(found) - set(wanted))
        if missing or extra:
            raise train.ConfigError(f"{what}: missing {missing}, unknown {extra}")
    for key, values in plan["space"].items():
        if not values or len(values) != len({json.dumps(v) for v in values}):
            raise train.ConfigError(f"{key}: a list of different values is needed")
    if date.fromisoformat(plan["written"]) > (today or datetime.now(UTC).date()):
        raise train.ConfigError(f"the plan is dated {plan['written']}, after this run")
    size = math.prod(len(v) for v in plan["space"].values())
    if not 1 <= plan["trials"] <= size:
        raise train.ConfigError(f"between 1 and {size} trials are possible")
    return plan


def draws(plan: dict[str, Any]) -> list[dict[str, Any]]:
    """The trials: that many different combinations of the listed values, drawn with the plan's
    seed. Every model is given the same ones (MD-05)."""
    names = sorted(plan["space"])
    size = math.prod(len(plan["space"][n]) for n in names)
    out = []
    for number in random.Random(plan["seed"]).sample(range(size), plan["trials"]):
        chosen = {}
        for name in names:
            number, place = divmod(number, len(plan["space"][name]))
            chosen[name] = plan["space"][name][place]
        out.append(chosen)
    return out


def trial_config(plan: dict[str, Any], draw: dict[str, Any], model: str, point: str) -> Any:
    return {
        "model": model, "prediction_point": point, "seed": plan["seed"],
        "class_weights": draw["class_weights"], "rounds": plan["max_rounds"],
        "params": {k: draw[k] for k in train.HYPERPARAMETERS},
    }  # fmt: skip


# ---- calibration (MD-11) -------------------------------------------------------------------------


def with_temperature(
    probabilities: Sequence[Sequence[float]], temperature: float
) -> list[list[float]]:
    """Temperature scaling: the softmax of the log probabilities divided by the temperature. It
    never changes which class is the most likely."""
    if not temperature > 0:
        raise CalibrationError("a temperature is above zero")
    out = []
    for row in probabilities:
        logs = [math.log(max(p, 1e-15)) / temperature for p in row]
        top = max(logs)
        raised = [math.exp(v - top) for v in logs]
        out.append([v / sum(raised) for v in raised])
    return out


def fit_temperature(probabilities: Sequence[Sequence[float]], found: Sequence[int]) -> float:
    """The one temperature with the lowest log loss on these rows. The loss has one minimum, so a
    golden-section search finds it."""

    def loss(log_t: float) -> float:
        return log_loss(with_temperature(probabilities, math.exp(log_t)), found)

    low, high = (math.log(v) for v in TEMPERATURE_RANGE)
    a, b, ratio = low, high, (math.sqrt(5) - 1) / 2
    for _ in range(100):
        left, right = b - ratio * (b - a), a + ratio * (b - a)
        if loss(left) < loss(right):
            b = right
        else:
            a = left
    best = (a + b) / 2
    # an end that does as well means there is no minimum inside: the loss can also be flat there
    if min(loss(low), loss(high)) <= loss(best) + 1e-12:
        raise CalibrationError(
            f"the best temperature is at an end of {TEMPERATURE_RANGE}: look at the predictions"
        )
    return math.exp(best)


# ---- search, choose, calibrate, freeze (MD-05, MD-08, MD-19) -------------------------------------


def code_version() -> str:
    h = hashlib.sha256()
    for name in CODE_MODULES:
        h.update(name.encode())
        h.update((Path(__file__).parent / name).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def tune_one(
    training: Sequence[split.Row],
    validation: Sequence[split.Row],
    plan: dict[str, Any],
    model: str,
    point: str,
    freeze: thresholds.Freeze,
    version: str,
    out_dir: Path,
) -> dict[str, Any]:
    """Every trial of one model at one prediction point, then the chosen one saved and
    calibrated."""
    ledger = out_dir / LEDGER_FILE
    best: tuple[float, int, dict[str, Any]] | None = None
    for number, draw in enumerate(draws(plan)):
        config = trial_config(plan, draw, model, point)
        trial = fit_with_early_stopping(
            training, validation, config, freeze, version, plan["patience"], ledger
        )
        if best is None or trial.validation_log_loss < best[0]:  # the first of equals stays
            best = (trial.validation_log_loss, number, {**config, "rounds": trial.rounds})
    assert best is not None
    loss, number, config = best
    record_variant(ledger, {"kind": "chosen model fit", "config": config, "trial": number,
                            "feature_set_version": version})  # fmt: skip
    folder = train.train_rows(training, config, freeze, version, out_dir / MODELS_DIR)
    booster, record = train.load_model(folder)
    probabilities = train.predict(booster, record, validation)
    held = train.labels(validation, freeze.low, freeze.high)
    again = log_loss(probabilities, held)
    if abs(again - loss) > 1e-5:
        raise train.ArtefactError(f"the saved model's 2022 loss is {again}, the trial's {loss}")
    record_variant(ledger, {"kind": "calibration", "method": "temperature", "config": config,
                            "feature_set_version": version})  # fmt: skip
    temperature = fit_temperature(probabilities, held)
    return {
        "model": model, "prediction_point": point, "trials": plan["trials"],
        "chosen_trial": number, "config": config, "run": folder.name, "sha256": record["sha256"],
        "temperature": temperature, "validation_rows": len(validation),
        "validation_log_loss": again,
        "validation_log_loss_calibrated": log_loss(
            with_temperature(probabilities, temperature), held
        ),
    }  # fmt: skip


def run(engine: Engine, out_dir: Path, plan_path: Path = PLAN) -> Path:
    """The whole of tuning, ending in the frozen record that the one test read will need. The
    ledger belongs to the folder, so use one folder for all tuning: its lines are the count."""
    if (out_dir / FROZEN_FILE).exists():
        raise AlreadyFrozen(f"{out_dir / FROZEN_FILE} exists")
    plan = read_plan(plan_path)
    freeze = thresholds.current(engine)
    if freeze is None:
        raise thresholds.NotFrozen("no threshold freeze record: there are no class labels")
    version = ft.feature_set_version()
    # read everything before the first fit, so that a missing record stops before any variant
    rows = {p: rows_for_tuning(engine, p, version) for p in plan["prediction_points"]}
    chosen = [
        tune_one(*rows[point], plan, model, point, freeze, version, out_dir)
        for point in plan["prediction_points"]
        for model in plan["models"]
    ]
    ledger = out_dir / LEDGER_FILE
    frozen = {
        "frozen_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "plan": plan,
        "plan_sha256": hashlib.sha256(plan_path.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        "feature_set_version": version,
        "thresholds": {k: str(v) for k, v in asdict(freeze).items()},
        "code_version": code_version(),
        "models": chosen,
        "variants": count_variants(ledger),
        "ledger_sha256": hashlib.sha256(ledger.read_bytes()).hexdigest(),
        "multiple_testing": {
            "headline": plan["headline"],
            "further_comparisons": plan["further_comparisons_method"],
        },
        "limit": "2022 both chooses and calibrates each model: its 2022 figures are optimistic",
    }
    path = out_dir / FROZEN_FILE
    with path.open("x", encoding="utf-8") as fh:
        fh.write(json.dumps(frozen, indent=1) + "\n")
    return path


def main(argv: list[str]) -> int:
    """python -m earnings.tune OUT_DIR"""
    from earnings.db import get_engine

    if len(argv) != 2:
        print(main.__doc__)
        return 2
    print(run(get_engine("worker"), Path(argv[1])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
