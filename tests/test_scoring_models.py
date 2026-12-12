"""The model step of scoring (Modelling MD-12, MD-22). Skipped where XGBoost is not installed (the
worker image has it). Every model and row is SYNTHETIC."""

import pytest

from earnings import metrics as m
from earnings import scoring, train
from test_train import rows, trained

pytest.importorskip("xgboost")


@pytest.mark.req("MD-22", "MD-12")
@pytest.mark.code("src/earnings/scoring.py")
def test_the_scorer_gives_calibrated_probabilities_and_the_three_largest_shap_values(tmp_path):
    data = rows()
    folder = trained(tmp_path, found=data)
    out = scoring.outputs(folder, 1.5, data[:20])
    assert [o.event_id for o in out] == [r.event_id for r in data[:20]]
    booster, record = train.load_model(folder)
    raw = train.predict(booster, record, data[:20])
    for o, r in zip(out, raw, strict=True):
        assert sum(o.probabilities) == pytest.approx(1.0)
        assert m.predicted(o.probabilities) == m.predicted(r)  # the class is the model's
        assert o.probabilities != r  # the temperature was applied
        sizes = [abs(f["shap"]) for f in o.top_features]
        assert len(sizes) == 3 and sizes == sorted(sizes, reverse=True)
        assert all(
            m.CLASSES[m.predicted(o.probabilities)] in f["direction"] for f in o.top_features
        )
