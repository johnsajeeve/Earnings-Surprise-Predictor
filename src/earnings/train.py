"""Train one XGBoost model from a configuration file (Modelling MD-01 to MD-04, MD-06, MD-07,
MD-09; Product FR-03, ML-01, ML-03; Project-Wide SP-01).

Only training rows are read. The configuration states every value: none has a default, because the
modelling choices are not approved (D-42). Runs in the worker image, which has XGBoost.
"""

import csv
import hashlib
import json
import math
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict
from datetime import date
from pathlib import Path
from typing import Any

from sqlalchemy import Engine

from earnings import eda, split, thresholds
from earnings import features as ft

CLASSES = eda.CLASSES  # the order of the output columns: miss, in-line, beat
MODELS = ("tabular", "full")
CONFIG_KEYS = ("model", "prediction_point", "seed", "class_weights", "rounds", "params")
HYPERPARAMETERS = (
    "max_depth", "learning_rate", "min_child_weight", "subsample", "colsample_bytree",
    "reg_lambda", "reg_alpha", "gamma",
)  # fmt: skip
# set by the code, the same for every run; one thread so that a run can be repeated
FIXED = {"objective": "multi:softprob", "num_class": len(CLASSES), "tree_method": "hist",
         "nthread": 1}  # fmt: skip
CODE_MODULES = ("split.py", "train.py", "eda.py", "features.py")
MODEL_FILE, RECORD_FILE, WEIGHTS_FILE = "model.ubj", "record.json", "weights.csv"
# the rows trained on, kept so the run can be repeated after the database has moved on (ML-01).
# It holds values derived from private data: it stays on the data volume
ROWS_FILE = "training_rows.json"


class ConfigError(ValueError):
    pass


class ArtefactError(RuntimeError):
    """The model file is not the one that was saved, or is not in the native format."""


def check_config(config: dict[str, Any]) -> dict[str, Any]:
    def same(what: str, found: Any, wanted: tuple[str, ...]) -> None:
        missing, extra = sorted(set(wanted) - set(found)), sorted(set(found) - set(wanted))
        if missing or extra:
            raise ConfigError(f"{what}: missing {missing}, unknown {extra}. No value has a default")

    same("configuration", config, CONFIG_KEYS)
    same("params", config["params"], HYPERPARAMETERS)
    if config["model"] not in MODELS or config["prediction_point"] not in ft.POINTS:
        raise ConfigError("model is tabular or full, and the prediction point T0 or T1")
    if not isinstance(config["class_weights"], bool):
        raise ConfigError("class_weights is true or false")
    for key in ("seed", "rounds"):
        if type(config[key]) is not int or config[key] < (0 if key == "seed" else 1):
            raise ConfigError(f"{key} is a whole number")
    if any(type(v) not in (int, float) for v in config["params"].values()):
        raise ConfigError("every hyperparameter is a number")
    return config


def columns_for(model: str, point: str) -> list[str]:
    """The tabular-only model takes the registry's tabular group; the full model every column of
    its prediction point."""
    entries = ft.registry()
    wanted = ft.columns(point)
    return [n for n in wanted if model == "full" or entries[n].group == "tabular"]


def labels(rows: Sequence[split.Row], low: float, high: float) -> list[int]:
    return [CLASSES.index(eda.class_of(r.sue, low, high)) for r in rows]


def class_weights(found: Sequence[int]) -> list[float]:
    """rows / (classes x rows of the class): each class then weighs the same in total (MD-04)."""
    counts = Counter(found)
    empty = [name for i, name in enumerate(CLASSES) if not counts[i]]
    if empty:
        raise split.SplitError(f"no training row of the class {', '.join(empty)}")
    return [len(found) / (len(CLASSES) * counts[i]) for i in range(len(CLASSES))]


def matrix(rows: Sequence[split.Row], columns: Sequence[str]) -> list[list[float]]:
    """Missing stays missing (NaN), never zero (MD-06). A column absent from a record is an
    error."""
    return [
        [math.nan if r.values[c] is None else float(r.values[c]) for c in columns]  # type: ignore[arg-type]
        for r in rows
    ]


def snapshot_id(rows: Sequence[split.Row], columns: Sequence[str], found: Sequence[int]) -> str:
    """A fingerprint of exactly what was trained on."""
    body = [list(columns)] + [
        [r.event_id, r.announced.isoformat(), y, [r.values[c] for c in columns]]
        for r, y in zip(rows, found, strict=True)
    ]
    return hashlib.sha256(json.dumps(body, allow_nan=False).encode()).hexdigest()


def rows_body(rows: Sequence[split.Row], columns: Sequence[str]) -> bytes:
    kept = [[r.event_id, r.announced.isoformat(), r.sue, [r.values[c] for c in columns]]
            for r in rows]  # fmt: skip
    return json.dumps({"columns": list(columns), "rows": kept}, allow_nan=False).encode()


def stored_rows(folder: Path) -> list[split.Row]:
    """The rows a run was trained on, after their checksum is verified."""
    record = json.loads((folder / RECORD_FILE).read_text("utf-8"))
    body = (folder / ROWS_FILE).read_bytes()
    if hashlib.sha256(body).hexdigest() != record["rows_sha256"]:
        raise ArtefactError("checksum mismatch: the stored training rows were changed")
    kept = json.loads(body)
    return [
        split.Row(i, date.fromisoformat(day), sue, dict(zip(kept["columns"], values, strict=True)))
        for i, day, sue, values in kept["rows"]
    ]


def retrain(folder: Path, out_root: Path) -> Path:
    """Fit again from a run's stored rows, configuration and cut-offs. No database is read. A
    different model is an error (ML-01)."""
    record = json.loads((folder / RECORD_FILE).read_text("utf-8"))
    kept = record["thresholds"]
    freeze = thresholds.Freeze(
        float(kept["low"]), float(kept["high"]), float(kept["clip_low"]),
        float(kept["clip_high"]), date.fromisoformat(kept["window_from"]),
        date.fromisoformat(kept["window_to"]), int(kept["events"]), kept["code_version"],
        kept["record"],
    )  # fmt: skip
    again = train_rows(
        stored_rows(folder), record["config"], freeze, record["feature_set_version"], out_root
    )
    if json.loads((again / RECORD_FILE).read_text("utf-8"))["sha256"] != record["sha256"]:
        raise ArtefactError("retraining from the stored rows gave a different model")
    return again


def code_version() -> str:
    h = hashlib.sha256()
    for name in CODE_MODULES:
        h.update(name.encode())
        h.update((Path(__file__).parent / name).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:16]


def train_rows(
    rows: Sequence[split.Row],
    config: dict[str, Any],
    freeze: thresholds.Freeze,
    version: str,
    out_root: Path,
) -> Path:
    """Fit on the given rows, which must all be training rows, and save the run. Returns its
    folder. An existing run is never overwritten."""
    import numpy as np
    import xgboost as xgb

    check_config(config)
    split.check_part(rows, "train")
    columns = columns_for(config["model"], config["prediction_point"])
    found = labels(rows, freeze.low, freeze.high)
    per_class = class_weights(found) if config["class_weights"] else [1.0] * len(CLASSES)
    class_weights(found)  # every class must be present, weighted or not
    weights = [per_class[y] for y in found]
    data = xgb.DMatrix(
        np.array(matrix(rows, columns)), label=found, weight=weights, missing=np.nan,
        feature_names=columns,
    )  # fmt: skip
    booster = xgb.train(
        {**config["params"], **FIXED, "seed": config["seed"]}, data,
        num_boost_round=config["rounds"],
    )  # fmt: skip
    body = bytes(booster.save_raw(raw_format="ubj"))
    kept_rows = rows_body(rows, columns)
    record: dict[str, Any] = {
        "config": config,
        "fixed": FIXED,
        "classes": list(CLASSES),
        "columns": columns,
        "training_rows": len(rows),
        "trained_on_from": rows[0].announced.isoformat(),
        "trained_on_to": rows[-1].announced.isoformat(),
        "snapshot": snapshot_id(rows, columns, found),
        "rows_sha256": hashlib.sha256(kept_rows).hexdigest(),
        "feature_set_version": version,
        "thresholds": {k: str(v) for k, v in asdict(freeze).items()},
        "class_weights": dict(zip(CLASSES, per_class, strict=True)),
        "code_version": code_version(),
        "xgboost_version": xgb.__version__,
        "model_file": MODEL_FILE,
        "sha256": hashlib.sha256(body).hexdigest(),
    }
    made_by = ("config", "snapshot", "feature_set_version", "code_version", "xgboost_version")
    key = json.dumps([record[k] for k in made_by], sort_keys=True)
    folder = out_root / hashlib.sha256(key.encode()).hexdigest()[:16]
    if (folder / RECORD_FILE).exists():
        if json.loads((folder / RECORD_FILE).read_text("utf-8"))["sha256"] != record["sha256"]:
            raise ArtefactError(f"the same run gave a different model: {folder}")
        return folder
    folder.mkdir(parents=True, exist_ok=True)
    (folder / MODEL_FILE).write_bytes(body)
    (folder / ROWS_FILE).write_bytes(kept_rows)
    with (folder / WEIGHTS_FILE).open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["event_id", "class", "weight"])
        writer.writerows(
            (r.event_id, CLASSES[y], repr(w)) for r, y, w in zip(rows, found, weights, strict=True)
        )
    (folder / RECORD_FILE).write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
    return folder


def load_model(folder: Path) -> tuple[Any, dict[str, Any]]:
    """The model of a run, after its checksum is verified. Only XGBoost's native format is read;
    nothing is unpickled (SP-01)."""
    record = json.loads((folder / RECORD_FILE).read_text("utf-8"))
    if record["model_file"] != MODEL_FILE:
        raise ArtefactError(f"not the native model file: {record['model_file']}")
    body = (folder / MODEL_FILE).read_bytes()
    if hashlib.sha256(body).hexdigest() != record["sha256"]:
        raise ArtefactError("checksum mismatch: the model file is not the one that was saved")
    if not body.startswith(b"{"):  # both of XGBoost's formats, JSON and UBJSON, open an object
        raise ArtefactError("not XGBoost's native format")
    import xgboost as xgb

    booster = xgb.Booster()
    booster.load_model(bytearray(body))
    return booster, record


def predict(booster: Any, record: dict[str, Any], rows: Sequence[split.Row]) -> list[list[float]]:
    """Probabilities in the record's class order, one list per row (MD-01)."""
    import numpy as np
    import xgboost as xgb

    data = xgb.DMatrix(
        np.array(matrix(rows, record["columns"])), missing=np.nan, feature_names=record["columns"]
    )
    return [[float(p) for p in row] for row in booster.predict(data)]


def run(engine: Engine, config: dict[str, Any], out_root: Path) -> Path:
    """The one command: the frozen thresholds, the training rows of the current feature-set
    version, one fit (MD-07)."""
    check_config(config)
    freeze = thresholds.current(engine)
    if freeze is None:
        raise thresholds.NotFrozen("no threshold freeze record: there are no class labels")
    version = ft.feature_set_version()
    rows = split.load(engine, "train", config["prediction_point"], version)
    if not rows:
        raise split.SplitError("no training rows")
    return train_rows(rows, config, freeze, version, out_root)


def main(argv: list[str]) -> int:
    """python -m earnings.train CONFIG.json OUT_DIR"""
    from earnings.db import get_engine

    if len(argv) != 3:
        print(main.__doc__)
        return 2
    config = json.loads(Path(argv[1]).read_text("utf-8"))
    print(run(get_engine("worker"), config, Path(argv[2])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
