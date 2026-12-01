"""Tuning: what it may read, early stopping on 2022 and the count of every fit (Modelling MD-05,
MD-19; Product ML-02). Every row is SYNTHETIC. The fits are skipped where XGBoost is not installed
(the worker image has it).
"""

import json
import math
import random
from datetime import date, timedelta
from pathlib import Path

import pytest

from earnings import features as ft
from earnings import split, thresholds, train, tune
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


@pytest.mark.req("MD-05")
@pytest.mark.code("src/earnings/tune.py", "src/earnings/tuning_plan.json")
def test_the_committed_plan_is_the_approved_one():
    plan = tune.read_plan(today=date(2026, 12, 1))
    assert (plan["trials"], plan["max_rounds"], plan["patience"]) == (50, 1000, 50)
    assert plan["models"] == ["tabular", "full"] and plan["prediction_points"] == ["T0", "T1"]
    assert plan["headline"] == {"compare": ["full", "tabular"], "prediction_point": "T0"}
    assert plan["further_comparisons_method"] == "holm" and plan["decision"] == "C-74"
    assert plan["space"] == {
        "max_depth": [2, 3, 4, 5], "learning_rate": [0.01, 0.03, 0.05, 0.1],
        "min_child_weight": [1, 5, 10, 20], "subsample": [0.6, 0.8, 1.0],
        "colsample_bytree": [0.6, 0.8, 1.0], "reg_lambda": [1, 5, 10], "reg_alpha": [0, 0.1, 1],
        "gamma": [0, 0.5, 1], "class_weights": [True, False],
    }  # fmt: skip
    got = tune.draws(plan)
    assert len(got) == 50 == len({json.dumps(d, sort_keys=True) for d in got})
    assert got == tune.draws(plan) and got != tune.draws({**plan, "seed": 1})
    for draw in got:
        assert all(draw[k] in plan["space"][k] for k in plan["space"])


@pytest.mark.req("MD-05-AC1")
@pytest.mark.code("src/earnings/tune.py", "src/earnings/tuning_plan.json")
def test_a_search_file_without_a_date_or_dated_after_the_run_is_refused(tmp_path):
    with pytest.raises(train.ConfigError, match="after this run"):
        tune.read_plan(today=date(2026, 11, 30))
    whole = json.loads(tune.PLAN.read_text("utf-8"))
    path = tmp_path / "plan.json"
    for broken in (
        {k: v for k, v in whole.items() if k != "written"},
        {**whole, "extra": 1},
        {**whole, "space": {k: v for k, v in whole["space"].items() if k != "gamma"}},
        {**whole, "space": {**whole["space"], "gamma": [0, 0]}},
        {**whole, "space": {**whole["space"], "gamma": []}},
        {**whole, "trials": 0},
        {**whole, "trials": 10**9},
    ):
        path.write_text(json.dumps(broken), "utf-8")
        with pytest.raises(train.ConfigError):
            tune.read_plan(path, today=date(2027, 1, 1))


@pytest.mark.req("MD-11", "MD-10")
@pytest.mark.code("src/earnings/tune.py")
def test_temperature_scaling_matches_hand_values_and_finds_a_known_temperature():
    ((a, b, c),) = tune.with_temperature([[0.64, 0.32, 0.04]], 2.0)
    total = 0.8 + math.sqrt(0.32) + 0.2  # square roots, shared out
    assert (a, b, c) == pytest.approx((0.8 / total, math.sqrt(0.32) / total, 0.2 / total))
    assert tune.with_temperature([[0.5, 0.3, 0.2]], 1.0)[0] == pytest.approx([0.5, 0.3, 0.2])
    # SYNTHETIC: classes drawn from known probabilities, then made over-confident by a
    # temperature of one half. The temperature that undoes it is 2
    rng = random.Random(4)
    truth, found = [], []
    for _ in range(4000):
        row = [rng.random() + 0.05 for _ in range(3)]
        row = [v / sum(row) for v in row]
        truth.append(row)
        found.append(rng.choices(range(3), weights=row)[0])
    sharp = tune.with_temperature(truth, 0.5)
    got = tune.fit_temperature(sharp, found)
    assert got == pytest.approx(2.0, rel=0.08)
    best = tune.log_loss(tune.with_temperature(sharp, got), found)
    for other in (got * 0.9, got * 1.1, 1.0):
        assert best < tune.log_loss(tune.with_temperature(sharp, other), found)
    for row, scaled in zip(sharp[:200], tune.with_temperature(sharp[:200], got), strict=True):
        assert row.index(max(row)) == scaled.index(max(scaled))
    with pytest.raises(tune.CalibrationError, match="end of"):
        tune.fit_temperature([[0.9, 0.05, 0.05]] * 20, [0] * 20)  # never wrong: no minimum
    with pytest.raises(tune.CalibrationError):
        tune.with_temperature(truth[:1], 0.0)


def at_point(found, point):
    """The SYNTHETIC rows with the column names of a prediction point."""
    names = ft.columns(point)
    return [
        split.Row(r.event_id, r.announced, r.sue,
                  dict(zip(names, (r.values.get(c) for c in ft.columns("T0")), strict=False)))
        for r in found
    ]  # fmt: skip


def small_plan(tmp_path, trials=3):
    """The approved plan with fewer trials and rounds, SYNTHETIC use only."""
    plan = {**json.loads(tune.PLAN.read_text("utf-8")), "trials": trials, "max_rounds": 40,
            "patience": 5}  # fmt: skip
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan), "utf-8")
    return path


def stand_ins(monkeypatch, asked):
    """No database: SYNTHETIC rows for the two parts tuning may ask for, and a record of what
    was asked."""

    def load(engine, part, point, version):
        asked.append((part, point))
        return at_point({"train": rows(), "validation": later()}[part], point)

    monkeypatch.setattr(tune.split, "load", load)
    monkeypatch.setattr(tune.thresholds, "current", lambda engine: FREEZE)


@pytest.mark.req("MD-05-AC2", "MD-05-AC3", "MD-08", "MD-19", "MD-11")
@pytest.mark.code("src/earnings/tune.py", "src/earnings/train.py")
def test_every_model_gets_the_same_trials_and_the_choices_are_frozen_once(tmp_path, monkeypatch):
    pytest.importorskip("xgboost")
    asked = []
    stand_ins(monkeypatch, asked)
    plan, out = small_plan(tmp_path), tmp_path / "out"
    path = tune.run(None, out, plan)
    assert sorted(asked) == sorted((part, p) for part in ("train", "validation")
                                   for p in ("T0", "T1"))  # fmt: skip
    lines = [json.loads(v) for v in (out / tune.LEDGER_FILE).read_text("utf-8").splitlines()]
    frozen = json.loads(path.read_text("utf-8"))
    slots = [(m["model"], m["prediction_point"]) for m in frozen["models"]]
    assert sorted(slots) == [("full", "T0"), ("full", "T1"), ("tabular", "T0"), ("tabular", "T1")]

    def tried(slot):
        return [
            {**v["config"]["params"], "class_weights": v["config"]["class_weights"]}
            for v in lines
            if v["kind"] == "tuning fit"
            and (v["config"]["model"], v["config"]["prediction_point"]) == slot
        ]

    assert all(len(tried(s)) == 3 and tried(s) == tried(slots[0]) for s in slots)
    # three trials, the chosen model's own fit and its calibration, for each of the four
    assert len(lines) == frozen["variants"] == 4 * 5
    for chosen in frozen["models"]:
        mine = [v for v in lines if v["kind"] == "tuning fit"
                and (v["config"]["model"], v["config"]["prediction_point"])
                == (chosen["model"], chosen["prediction_point"])]  # fmt: skip
        assert mine[chosen["chosen_trial"]]["config"]["params"] == chosen["config"]["params"]
        assert chosen["config"]["rounds"] <= 40 and chosen["temperature"] > 0
        assert chosen["validation_log_loss_calibrated"] <= chosen["validation_log_loss"] + 1e-9
        _, record = train.load_model(out / tune.MODELS_DIR / chosen["run"])
        assert record["sha256"] == chosen["sha256"]
    assert frozen["multiple_testing"]["headline"]["prediction_point"] == "T0"
    assert frozen["thresholds"]["low"] == "-0.25" and len(frozen["ledger_sha256"]) == 64
    before = path.read_bytes(), (out / tune.LEDGER_FILE).read_bytes()
    with pytest.raises(tune.AlreadyFrozen):
        tune.run(None, out, plan)
    assert (path.read_bytes(), (out / tune.LEDGER_FILE).read_bytes()) == before


@pytest.mark.req("MD-05")
@pytest.mark.code("src/earnings/tune.py")
def test_the_trial_with_the_lowest_2022_loss_is_the_one_chosen(tmp_path):
    pytest.importorskip("xgboost")
    plan = tune.read_plan(small_plan(tmp_path, trials=5))
    data, held = rows(), later()
    got = tune.tune_one(data, held, plan, "full", "T0", FREEZE, "v1", tmp_path / "a")
    losses = [
        tune.fit_with_early_stopping(
            data,
            held,
            tune.trial_config(plan, d, "full", "T0"),
            FREEZE,
            "v1",
            plan["patience"],
            tmp_path / "check.jsonl",
        ).validation_log_loss
        for d in tune.draws(plan)
    ]
    assert len(set(losses)) > 1
    assert got["chosen_trial"] == losses.index(min(losses))
    assert got["validation_log_loss"] == pytest.approx(min(losses), abs=1e-5)


@pytest.mark.req("MD-08", "IG-19")
@pytest.mark.code("src/earnings/tune.py")
def test_without_frozen_thresholds_or_with_a_missing_record_nothing_is_fitted(
    tmp_path, monkeypatch
):
    asked = []
    stand_ins(monkeypatch, asked)
    monkeypatch.setattr(tune.thresholds, "current", lambda engine: None)
    with pytest.raises(thresholds.NotFrozen):
        tune.run(None, tmp_path / "out", small_plan(tmp_path))
    monkeypatch.setattr(tune.thresholds, "current", lambda engine: FREEZE)

    def missing(engine, part, point, version):
        if (part, point) == ("validation", "T1"):  # the last thing read
            raise split.SplitError("no record")
        return at_point(rows() if part == "train" else later(), point)

    monkeypatch.setattr(tune.split, "load", missing)
    with pytest.raises(split.SplitError):
        tune.run(None, tmp_path / "out", small_plan(tmp_path))
    assert not Path(tmp_path / "out").exists()


@pytest.mark.req("MD-05")
@pytest.mark.code("src/earnings/tune.py")
def test_the_saved_model_has_the_rounds_at_which_the_chosen_trial_was_best(tmp_path):
    pytest.importorskip("xgboost")
    plan = tune.read_plan(small_plan(tmp_path, trials=2))
    # SYNTHETIC: a fast learning rate and many allowed rounds, so that every trial stops early
    plan = {**plan, "max_rounds": 300, "space": {**plan["space"], "learning_rate": [0.1]}}
    got = tune.tune_one(rows(), later(), plan, "full", "T0", FREEZE, "v1", tmp_path / "a")
    booster, record = train.load_model(tmp_path / "a" / tune.MODELS_DIR / got["run"])
    assert got["config"]["rounds"] < 300
    assert booster.num_boosted_rounds() == got["config"]["rounds"] == record["config"]["rounds"]
