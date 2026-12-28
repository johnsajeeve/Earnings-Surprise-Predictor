"""SHAP of the predicted class and the direction labels (Modelling MD-12, MD-13, MD-14). Skipped
where XGBoost is not installed (the worker image has it). Every row is SYNTHETIC."""

import math

import pytest

from earnings import explain, train
from test_train import rows, trained

pytest.importorskip("xgboost")


def model(tmp_path):
    data = rows()
    booster, record = train.load_model(trained(tmp_path, found=data))
    return booster, record, data


@pytest.mark.req("MD-12-AC1", "MD-12-AC2")
@pytest.mark.code("src/earnings/explain.py")
def test_the_values_plus_the_base_equal_the_raw_score_of_the_predicted_class(tmp_path):
    booster, record, data = model(tmp_path)
    out = explain.explain(booster, record, data[:60])
    assert {e.predicted for e in out} == set(record["classes"])  # all three classes occur
    for e in out:
        total = sum(c.shap for c in e.contributions) + e.base_value
        assert total == pytest.approx(e.raw_score, abs=1e-4)
        assert [c.feature for c in e.contributions] == record["columns"]
    # the base value of a class is the same for every event predicted as that class
    for cls in record["classes"]:
        bases = {round(e.base_value, 9) for e in out if e.predicted == cls}
        assert len(bases) == 1
    # a missing value is reported as missing, not as zero
    first = out[0].contributions
    assert any(c.value is None for e in out for c in e.contributions)
    assert all(c.value is None or not math.isnan(c.value) for c in first)
    # the raw score of the predicted class is the largest of the three, by xgboost's own margin
    import numpy as np
    import xgboost as xgb

    margin = booster.predict(
        xgb.DMatrix(np.array(train.matrix(data[:60], record["columns"])), missing=np.nan,
                    feature_names=record["columns"]), output_margin=True)  # fmt: skip
    assert [record["classes"][int(i)] for i in margin.argmax(axis=1)] == [e.predicted for e in out]
    # MD-12-AC2: the layout of this installed version is the one the code expects
    contribs = booster.predict(
        xgb.DMatrix(np.array(train.matrix(data[:5], record["columns"])), missing=np.nan,
                    feature_names=record["columns"]), pred_contribs=True)  # fmt: skip
    assert contribs.shape == (5, 3, len(record["columns"]) + 1)


@pytest.mark.req("MD-12-AC2")
@pytest.mark.code("src/earnings/explain.py")
def test_an_unexpected_layout_is_refused(tmp_path, monkeypatch):
    booster, record, data = model(tmp_path)
    wrong = {**record, "classes": ["miss", "beat"]}
    with pytest.raises(explain.ShapError, match="unexpected shape"):
        explain.explain(booster, wrong, data[:3])


@pytest.mark.req("MD-13-AC1", "FR-04-AC2")
@pytest.mark.code("src/earnings/explain.py")
def test_the_direction_is_relative_to_the_predicted_class_for_each_class():
    for name in ("miss", "in-line", "beat"):
        assert explain.direction(0.4, name) == f"toward {name}"
        assert explain.direction(-0.4, name) == f"away from {name}"
        assert explain.direction(0.0, name) == f"no effect on {name}"


@pytest.mark.req("MD-13-AC1")
@pytest.mark.code("src/earnings/explain.py")
def test_every_label_in_a_real_explanation_agrees_with_the_sign_and_the_class(tmp_path):
    booster, record, data = model(tmp_path)
    for e in explain.explain(booster, record, data[:40]):
        for c in e.contributions:
            assert c.direction == explain.direction(c.shap, e.predicted)
            assert e.predicted in c.direction


@pytest.mark.req("MD-14-AC1")
@pytest.mark.code("src/earnings/explain.py")
def test_global_importance_lists_every_feature_with_its_mean_absolute_value(tmp_path):
    booster, record, data = model(tmp_path)
    sub = data[:50]
    got = explain.global_importance(booster, record, sub)
    assert list(got["overall"]) == record["columns"]
    by_hand = explain.explain(booster, record, sub)
    for j, name in enumerate(record["columns"]):
        mean = sum(abs(e.contributions[j].shap) for e in by_hand) / len(by_hand)
        assert got["overall"][name] == pytest.approx(mean)
    assert sum(got["events_by_class"].values()) == 50
    for cls in record["classes"]:
        assert got["events_by_class"][cls] == sum(e.predicted == cls for e in by_hand)
    assert set(got["by_predicted_class"]) == set(record["classes"])
    with pytest.raises(explain.ShapError):
        explain.global_importance(booster, record, [])


@pytest.mark.req("MD-12")
@pytest.mark.code("src/earnings/explain.py")
def test_a_sum_that_does_not_match_the_raw_score_is_refused(tmp_path, monkeypatch):
    booster, record, data = model(tmp_path)
    monkeypatch.setattr(explain, "TOLERANCE", -1.0)  # no sum can be this close
    with pytest.raises(explain.ShapError, match="differ from the raw score"):
        explain.explain(booster, record, data[:3])
