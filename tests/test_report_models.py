"""Loading the frozen models for the report (Modelling MD-09, MD-11). Skipped where XGBoost is
not installed (the worker image has it). Every model and row is SYNTHETIC."""

import json

import pytest

from earnings import report, train, tune
from test_train import CONFIG, rows, trained

pytest.importorskip("xgboost")


@pytest.mark.req("MD-11", "MD-09")
@pytest.mark.code("src/earnings/report.py")
def test_the_frozen_models_give_raw_and_calibrated_probabilities_that_keep_the_class(tmp_path):
    data = rows()
    folder = trained(tmp_path / "frozen", name=tune.MODELS_DIR, found=data)
    run = folder.name
    (tmp_path / "frozen" / "frozen.json").write_text(
        json.dumps(
            {
                "models": [
                    {"model": "full", "prediction_point": "T0", "run": run, "temperature": 1.8}
                ]
            }
        ),
        "utf-8",
    )
    got = report.predict_all(tmp_path / "frozen", {"T0": data[:30]})
    (s,) = got
    assert (s.model, s.point, s.version) == ("full", "T0", run)
    assert len(s.raw) == len(s.calibrated) == 30
    for raw, cal in zip(s.raw, s.calibrated, strict=True):
        assert sum(cal) == pytest.approx(1.0)
        assert raw.index(max(raw)) == cal.index(max(cal))  # temperature never changes the class
    assert s.raw != s.calibrated  # a temperature of 1.8 does change the probabilities
    # an altered model file is refused by the checksum, not scored
    (folder / train.MODEL_FILE).write_bytes((folder / train.MODEL_FILE).read_bytes() + b" ")
    with pytest.raises(train.ArtefactError):
        report.predict_all(tmp_path / "frozen", {"T0": data[:5]})
    assert CONFIG["model"] == "full"
