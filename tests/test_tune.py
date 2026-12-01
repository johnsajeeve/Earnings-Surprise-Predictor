"""Tuning: what it may read, early stopping on 2022 and the count of every fit (Modelling MD-05,
MD-19; Product ML-02). Every row is SYNTHETIC. The fits are skipped where XGBoost is not installed
(the worker image has it).
"""

import json
import math
import random
from datetime import date, timedelta

import pytest

from earnings import features as ft
from earnings import split, train, tune
from test_train import CONFIG, FREEZE, rows


def later(n=80, seed=9, first=date(2022, 1, 3)):
    """SYNTHETIC rows of 2022, drawn like the training rows."""
    rng = random.Random(seed)
    names = ft.columns("T0")
    out = []
    for i in range(n):
        values = {name: rng.gauss(0, 1) for name in names}
        out.append(split.Row(5000 + i, first + timedelta(days=4 * i),
                             values[names[0]] + rng.gauss(0, 0.5), values))  # fmt: skip
    return out


@pytest.mark.req("MD-05")
@pytest.mark.code("src/earnings/tune.py")
def test_the_log_loss_is_the_hand_calculated_one():
    got = tune.log_loss([[0.5, 0.3, 0.2], [0.1, 0.1, 0.8]], [0, 2])
    assert got == pytest.approx(-(math.log(0.5) + math.log(0.8)) / 2)
    assert tune.log_loss([[1.0, 0.0, 0.0]], [1]) == pytest.approx(-math.log(1e-15))
    for bad in (([], []), ([[1, 0, 0]], [0, 1])):
        with pytest.raises(ValueError):
            tune.log_loss(*bad)


@pytest.mark.req("MD-19")
@pytest.mark.code("src/earnings/tune.py")
def test_the_ledger_only_grows_and_counts_every_line(tmp_path):
    ledger = tmp_path / "run" / "variants.jsonl"
    assert tune.count_variants(ledger) == 0
    assert tune.record_variant(ledger, {"n": 1}) == 1
    first = ledger.read_bytes()
    assert tune.record_variant(ledger, {"n": 1}) == 2  # the same settings again is another fit
    assert ledger.read_bytes().startswith(first)


def fit(tmp_path, config=None, training=None, validation=None, patience=5):
    pytest.importorskip("xgboost")
    config = config or {**CONFIG, "rounds": 200}
    return tune.fit_with_early_stopping(
        training or rows(), validation or later(), config, FREEZE, "v1", patience,
        tmp_path / "variants.jsonl",
    )  # fmt: skip


@pytest.mark.req("MD-05", "MD-19")
@pytest.mark.code("src/earnings/tune.py")
def test_the_fit_stops_on_the_2022_loss_and_keeps_the_best_rounds(tmp_path):
    xgb = pytest.importorskip("xgboost")
    validation = later()
    trial = fit(tmp_path, validation=validation)
    assert len(trial.losses) < 200  # it stopped early
    assert trial.rounds == trial.losses.index(min(trial.losses)) + 1
    assert len(trial.losses) == trial.rounds + 5
    assert trial.booster.num_boosted_rounds() == trial.rounds
    # the loss it reports is the loss of the model it keeps, on the 2022 rows
    columns = train.columns_for("full", "T0")
    data = xgb.DMatrix(
        __import__("numpy").array(train.matrix(validation, columns)), feature_names=columns
    )
    held = train.labels(validation, FREEZE.low, FREEZE.high)
    own = tune.log_loss(trial.booster.predict(data).tolist(), held)
    assert own == pytest.approx(trial.validation_log_loss, abs=1e-4)
    (line,) = (tmp_path / "variants.jsonl").read_text("utf-8").splitlines()
    assert json.loads(line)["patience"] == 5 and json.loads(line)["config"]["rounds"] == 200


@pytest.mark.req("MD-05", "ML-02")
@pytest.mark.code("src/earnings/tune.py", "src/earnings/split.py")
def test_a_row_of_2023_cannot_be_used_to_tune_and_nothing_is_fitted(tmp_path):
    pytest.importorskip("xgboost")
    planted = split.Row(1, date(2023, 1, 1), 0.0, rows()[0].values)
    for part in ("training", "validation"):
        given = {part: [*(rows() if part == "training" else later()), planted]}
        with pytest.raises(split.SplitError, match="2023-01-01"):
            fit(tmp_path, **given)
    assert tune.count_variants(tmp_path / "variants.jsonl") == 0


@pytest.mark.req("MD-19")
@pytest.mark.code("src/earnings/tune.py")
def test_a_fit_that_fails_is_still_counted(tmp_path, monkeypatch):
    xgb = pytest.importorskip("xgboost")

    def broken(*_args, **_kwargs):
        raise RuntimeError("injected")

    monkeypatch.setattr(xgb, "train", broken)
    with pytest.raises(RuntimeError, match="injected"):
        fit(tmp_path)
    assert tune.count_variants(tmp_path / "variants.jsonl") == 1


@pytest.mark.req("MD-05")
@pytest.mark.code("src/earnings/tune.py")
def test_the_patience_and_every_setting_must_be_given(tmp_path):
    pytest.importorskip("xgboost")
    for patience in (0, 2.5, None):
        with pytest.raises(train.ConfigError):
            fit(tmp_path, patience=patience)
    with pytest.raises(train.ConfigError):
        fit(tmp_path, config={k: v for k, v in CONFIG.items() if k != "rounds"})
    assert tune.count_variants(tmp_path / "variants.jsonl") == 0


@pytest.mark.req("MD-05", "MD-04")
@pytest.mark.code("src/earnings/tune.py")
def test_the_class_weights_reach_the_tuning_fit(tmp_path):
    pytest.importorskip("xgboost")
    # SYNTHETIC rows with few misses, so that weighting by class has something to change
    data = [split.Row(r.event_id, r.announced, abs(r.sue) if i % 8 else -abs(r.sue) - 1, r.values)
            for i, r in enumerate(rows())]  # fmt: skip

    def mean_miss(weighted):
        # one fixed number of rounds for both, so that only the weights differ
        config = {**CONFIG, "rounds": 12, "class_weights": weighted}
        trial = fit(tmp_path, config=config, training=data, patience=12)
        columns = train.columns_for("full", "T0")
        record = {"columns": columns}
        found = train.predict(trial.booster, record, later())
        return sum(p[0] for p in found) / len(found), trial.rounds

    (with_weights, a), (without, b) = mean_miss(True), mean_miss(False)
    assert with_weights > without + 0.03, (with_weights, without, a, b)
