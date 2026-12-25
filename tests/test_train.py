"""Training, the saved run and loading it (Modelling MD-01, MD-04, MD-06, MD-07, MD-09; Product
ML-01, ML-03; Project-Wide SP-01). Skipped where XGBoost is not installed (the worker image has
it). No database is used and every row is SYNTHETIC.
"""

import csv
import hashlib
import json
import math
import pickle
import random
from datetime import date, timedelta
from pathlib import Path

import pytest

from earnings import features as ft
from earnings import split, thresholds, train

xgb = pytest.importorskip("xgboost")

FREEZE = thresholds.Freeze(-0.25, 0.25, -3.0, 3.0, date(2015, 1, 1), date(2021, 12, 31), 200,
                           "synthetic", "SYNTHETIC")  # fmt: skip
CONFIG = {
    "model": "full", "prediction_point": "T0", "seed": 11, "class_weights": True, "rounds": 12,
    # SYNTHETIC values for the test only; none is a choice for the project (D-42)
    "params": {"max_depth": 3, "learning_rate": 0.3, "min_child_weight": 1, "subsample": 0.8,
               "colsample_bytree": 0.8, "reg_lambda": 1, "reg_alpha": 0, "gamma": 0},
}  # fmt: skip


def rows(n=200, seed=5):
    rng = random.Random(seed)
    names = ft.columns("T0")
    out = []
    for i in range(n):
        values = {name: rng.gauss(0, 1) for name in names}
        values[names[i % len(names)]] = None  # a value is missing in every row
        sue = (values[names[0]] or 0.0) + rng.gauss(0, 0.5)
        out.append(split.Row(i + 1, date(2015, 2, 1) + timedelta(days=12 * i), sue, values))
    return out


def trained(tmp_path, name="a", found=None, config=CONFIG):
    return train.train_rows(found or rows(), config, FREEZE, "v1", tmp_path / name)


@pytest.mark.req("MD-01-AC1", "MD-01-AC2", "MD-06-AC1", "FE-24-AC1")
@pytest.mark.code("src/earnings/train.py")
def test_predictions_have_three_probabilities_in_the_recorded_class_order(tmp_path):
    data = rows()
    booster, record = train.load_model(trained(tmp_path, found=data))
    assert record["classes"] == ["miss", "in-line", "beat"]
    assert any(v is None for r in data for v in r.values.values())  # trained with missing values
    assert record["xgboost_version"] == xgb.__version__ == "3.4.1"  # the pinned version
    probe = split.Row(999, date(2016, 1, 1), 0.0, {c: None for c in record["columns"]})
    for probabilities in train.predict(booster, record, [*data[:20], probe]):
        assert len(probabilities) == 3 and sum(probabilities) == pytest.approx(1.0, abs=1e-6)
    # the columns follow the record's order: strongly negative first values lean to the first
    first = record["columns"][0]
    for sue, expected in ((-3.0, "miss"), (3.0, "beat")):
        extreme = split.Row(1, date(2016, 1, 1), 0.0, {**probe.values, first: sue})
        (p,) = train.predict(booster, record, [extreme])
        assert record["classes"][p.index(max(p))] == expected
    # missing is passed as missing, never as zero
    assert all(math.isnan(v) for v in train.matrix([probe], record["columns"])[0])


@pytest.mark.req("MD-04-AC1", "MD-04-AC2")
@pytest.mark.code("src/earnings/train.py", "src/earnings/split.py")
def test_the_weights_are_stored_and_rows_of_2022_cannot_change_them(tmp_path):
    data = rows()
    folder = trained(tmp_path, found=data)
    with (folder / train.WEIGHTS_FILE).open(encoding="utf-8", newline="") as fh:
        stored = list(csv.DictReader(fh))
    assert [int(r["event_id"]) for r in stored] == [r.event_id for r in data]
    record = json.loads((folder / train.RECORD_FILE).read_text("utf-8"))
    totals = {c: 0.0 for c in train.CLASSES}
    for r in stored:
        assert float(r["weight"]) == record["class_weights"][r["class"]]
        totals[r["class"]] += float(r["weight"])
    assert all(t == pytest.approx(len(data) / 3) for t in totals.values())
    later = [split.Row(1000 + i, date(2022, 3, 1), 9.0, data[0].values) for i in range(50)]
    # the trainer takes training rows only, so rows of 2022 cannot reach the weights
    with pytest.raises(split.SplitError):
        trained(tmp_path, "b", found=data + later)
    mine = [r for r in data + later if split.part_of(r.announced) == "train"]
    assert (trained(tmp_path, "c", found=mine) / train.WEIGHTS_FILE).read_bytes() == (
        folder / train.WEIGHTS_FILE
    ).read_bytes()
    plain = trained(tmp_path, "d", config={**CONFIG, "class_weights": False})
    assert set(json.loads((plain / train.RECORD_FILE).read_text())["class_weights"].values()) == {1}


@pytest.mark.req("MD-07", "ML-01", "MD-07-AC1", "ML-01-AC1")
@pytest.mark.code("src/earnings/train.py")
def test_two_runs_give_the_same_model_and_the_run_records_what_made_it(tmp_path):
    one, two = trained(tmp_path, "a"), trained(tmp_path, "b")
    assert one.name == two.name
    assert (one / train.MODEL_FILE).read_bytes() == (two / train.MODEL_FILE).read_bytes()
    data = rows()
    first = train.predict(*train.load_model(one), data)
    assert first == train.predict(*train.load_model(two), data)
    record = json.loads((one / train.RECORD_FILE).read_text("utf-8"))
    assert record["config"] == CONFIG and record["fixed"]["nthread"] == 1
    assert record["feature_set_version"] == "v1" and record["code_version"] == train.code_version()
    assert len(record["snapshot"]) == 64 and record["xgboost_version"] == "3.4.1"
    assert record["thresholds"]["low"] == "-0.25" and record["training_rows"] == 200
    assert trained(tmp_path, "a") == one  # run again: the same run, left as it is
    # another seed, or one changed value in the data, is another run
    seeded = trained(tmp_path, "a", config={**CONFIG, "seed": 12})
    changed = rows()
    name = ft.columns("T0")[3]
    changed[0] = split.Row(1, changed[0].announced, changed[0].sue,
                           {**changed[0].values, name: 42.0})  # fmt: skip
    other = trained(tmp_path, "a", found=changed)
    assert len({one.name, seeded.name, other.name}) == 3
    record["sha256"] = "0" * 64
    (one / train.RECORD_FILE).write_text(json.dumps(record), "utf-8")
    with pytest.raises(train.ArtefactError, match="different model"):
        trained(tmp_path, "a")


@pytest.mark.req("MD-09-AC1", "ML-03-AC1")
@pytest.mark.code("src/earnings/train.py")
def test_an_altered_artefact_fails_to_load_with_a_checksum_error(tmp_path):
    folder = trained(tmp_path)
    path = folder / train.MODEL_FILE
    body = bytearray(path.read_bytes())
    body[len(body) // 2] ^= 1  # one bit
    path.write_bytes(bytes(body))
    with pytest.raises(train.ArtefactError, match="checksum"):
        train.load_model(folder)


class _Planted:
    def __reduce__(self):
        return (Path.touch, (Path(_Planted.marker),))


@pytest.mark.req("SP-01-AC1")
@pytest.mark.code("src/earnings/train.py")
def test_sp_01_ac1_loader_test_with_a_pickle_file_fails(tmp_path):
    folder = trained(tmp_path)
    _Planted.marker = str(tmp_path / "executed")
    body = pickle.dumps(_Planted())
    (folder / train.MODEL_FILE).write_bytes(body)
    record = json.loads((folder / train.RECORD_FILE).read_text("utf-8"))
    record["sha256"] = hashlib.sha256(body).hexdigest()  # even with a matching checksum
    (folder / train.RECORD_FILE).write_text(json.dumps(record), "utf-8")
    with pytest.raises(train.ArtefactError, match="native format"):
        train.load_model(folder)
    record["model_file"] = "model.pkl"
    (folder / train.RECORD_FILE).write_text(json.dumps(record), "utf-8")
    with pytest.raises(train.ArtefactError, match="native model file"):
        train.load_model(folder)
    assert not Path(_Planted.marker).exists()  # nothing in the file was run


@pytest.mark.req("MD-01", "MD-04")
@pytest.mark.code("src/earnings/train.py")
def test_a_class_with_no_training_row_stops_the_run_weighted_or_not(tmp_path):
    only = [split.Row(r.event_id, r.announced, abs(r.sue) + 1, r.values) for r in rows()]
    only[0] = split.Row(1, only[0].announced, 0.0, only[0].values)  # beats and one in-line
    for weighted in (True, False):
        with pytest.raises(split.SplitError, match="miss"):
            trained(tmp_path, found=only, config={**CONFIG, "class_weights": weighted})
    assert not (tmp_path / "a").exists()


@pytest.mark.req("MD-04")
@pytest.mark.code("src/earnings/train.py")
def test_the_class_weights_reach_the_fit(tmp_path):
    # SYNTHETIC rows with few misses, so that weighting by class has something to change
    data = [split.Row(r.event_id, r.announced, abs(r.sue) if i % 8 else -abs(r.sue) - 1, r.values)
            for i, r in enumerate(rows())]  # fmt: skip
    weighted, plain = (
        trained(tmp_path, name, found=data, config={**CONFIG, "class_weights": flag})
        for name, flag in (("w", True), ("p", False))
    )

    def mean_miss(folder):
        found = train.predict(*train.load_model(folder), data)
        return sum(p[0] for p in found) / len(found)

    assert mean_miss(weighted) > mean_miss(plain) + 0.05  # the rare class weighs more


@pytest.mark.req("ML-01", "MD-09")
@pytest.mark.code("src/earnings/train.py")
def test_a_run_can_be_trained_again_from_its_own_stored_rows(tmp_path):
    data = rows()
    folder = trained(tmp_path, found=data)
    assert train.stored_rows(folder) == [
        split.Row(r.event_id, r.announced, r.sue, {c: r.values[c] for c in ft.columns("T0")})
        for r in data
    ]
    again = train.retrain(folder, tmp_path / "again")
    assert (again / train.MODEL_FILE).read_bytes() == (folder / train.MODEL_FILE).read_bytes()
    path = folder / train.ROWS_FILE
    path.write_bytes(path.read_bytes().replace(b"2015", b"2016", 1))
    with pytest.raises(train.ArtefactError, match="training rows were changed"):
        train.retrain(folder, tmp_path / "third")
    assert not (tmp_path / "third").exists()
