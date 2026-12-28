"""The evaluation report (Modelling MD-11, MD-15 to MD-19, MD-21; Product FR-06, TR-01, TR-06;
Project-Wide SC-04). Every event, probability and model here is SYNTHETIC. The probabilities are
given directly, so no XGBoost is needed; the model-loading step is tested in test_report_models."""

import json

import pytest
from sqlalchemy import text

from earnings import metrics as m
from earnings import registry, report, split
from test_events import synthetic_freeze
from test_split import DAYS, _matrix

# 8 events of one point: (event_id, company, announced year, true class, raw probabilities)
EV = [
    (1, 10, 2023, 2, [.1, .2, .7]), (2, 10, 2023, 0, [.6, .3, .1]), (3, 20, 2023, 1, [.2, .5, .3]),
    (4, 20, 2024, 2, [.5, .2, .3]), (5, 10, 2024, 0, [.2, .3, .5]), (6, 30, 2024, 2, [.2, .2, .6]),
    (7, 30, 2024, 1, [.3, .4, .3]), (8, 40, 2024, 0, [.5, .3, .2]),
]  # fmt: skip
# the events before them: company 10 and 20 have a previous event, 30 and 40 do not
HIST = [m.Event(100, 10, "2022-05-01", 2), m.Event(101, 20, "2022-06-01", 1)]


def scored(point="T0"):
    ids = [e[0] for e in EV]
    raw = [e[4] for e in EV]
    cal = [[min(0.99, p * 1.0) for p in row] for row in raw]
    return [
        report.Scored("tabular", point, f"tab-{point}", raw, cal),
        report.Scored(
            "full", point, f"full-{point}", raw, [[0.9 * p + 0.1 / 3 for p in r] for r in raw]
        ),
    ], ids


def make(points=("T0",), headline="accuracy", resamples=40, fits=208):
    s, ids = scored()
    events = [m.Event(e[0], e[1], f"2023-0{e[0]}-15", e[3]) for e in EV] + HIST
    base = m.comparison_rows(events, ids, [0, 1, 1, 2, 2, 2])
    rows = report.build(
        s, {"T0": ids}, {"T0": [e[3] for e in EV]}, {"T0": [e[2] for e in EV]}, {"T0": base},
        resamples, 5, headline, fits,
    )  # fmt: skip
    return rows, base


def by(rows, version=None, metric=None, point="T0"):
    got = [r for r in rows if (version is None or r.model_version == version)
           and (metric is None or r.metric == metric) and r.prediction_point == point]  # fmt: skip
    return got


@pytest.mark.req("MD-18-AC1", "FR-06", "TR-06-AC1")
@pytest.mark.code("src/earnings/report.py")
def test_every_model_and_both_baselines_are_scored_on_the_same_events_with_the_exclusion_count():
    rows, base = make()
    # events 6 and 8 (the first of company 30, and company 40) have no previous event: left out
    # for every model. Event 7 has one, event 6
    assert base.excluded == [6, 8] and base.event_ids == [1, 2, 3, 4, 5, 7]
    assert by(rows, "baselines", "excluded_no_previous_event")[0].value == 2
    assert by(rows, "baselines", "events_scored")[0].value == 6
    for version in ("tab-T0", "full-T0"):
        assert (
            by(rows, version, "n_" + ("tabular" if version.startswith("tab") else "full"))[0].value
            == 6
        )
    # the majority baseline is the training majority (class 2); events 1 and 4 are beat
    (acc,) = by(rows, "baseline:majority", "accuracy")
    assert acc.value == pytest.approx(2 / 6)
    (acc,) = by(
        rows, "baseline:previous", "accuracy"
    )  # the previous class of each of the six events
    assert 0.0 <= acc.value <= 1.0 and acc.low <= acc.value <= acc.high


@pytest.mark.req("MD-16-AC1", "MD-15-AC1", "TR-01")
@pytest.mark.code("src/earnings/report.py")
def test_the_report_has_the_per_class_table_the_class_shares_and_an_interval_on_each_metric():
    rows, _ = make()
    names = {r.metric for r in by(rows, "full-T0")}
    for metric in ("accuracy", "weighted_f1", "brier", "precision_at_top_20", "log_loss",
                   "auc_three_class", "precision:beat", "recall:miss", "f1:in-line"):  # fmt: skip
        assert metric in names or metric.startswith("auc"), metric
    (acc,) = by(rows, "full-T0", "accuracy")
    assert acc.low is not None and acc.high is not None
    # the shares of each year, over all the test events of the point (3 in 2023, 5 in 2024)
    assert by(rows, "labels", "share:2023:beat")[0].value == pytest.approx(1 / 3)
    assert by(rows, "labels", "share:2024:miss")[0].value == pytest.approx(2 / 5)
    # the values are those of the metric code, on the six scored events
    s, ids = scored()
    keep = [0, 1, 2, 3, 4, 6]
    y = [EV[k][3] for k in keep]
    cal = [s[0].calibrated[k] for k in keep]
    assert by(rows, "tab-T0", "brier")[0].value == pytest.approx(m.brier(y, cal))


@pytest.mark.req("MD-11-AC2")
@pytest.mark.code("src/earnings/report.py")
def test_both_the_uncalibrated_and_the_calibrated_brier_score_are_reported():
    rows, _ = make()
    for version in ("tab-T0", "full-T0"):
        assert by(rows, version, "brier") and by(rows, version, "brier_uncalibrated")
        assert by(rows, version, "log_loss_uncalibrated")
    (cal,) = by(rows, "full-T0", "brier")
    (raw,) = by(rows, "full-T0", "brier_uncalibrated")
    assert cal.value != raw.value  # the two differ here: the calibrated rows were changed


@pytest.mark.req("MD-19-AC1")
@pytest.mark.code("src/earnings/report.py")
def test_the_report_states_the_count_of_fits_and_the_headline_comparison_and_its_interval():
    rows, _ = make(headline="brier", fits=208)
    assert by(rows, "report", "fits_counted")[0].value == 208
    assert by(rows, "report", "resamples")[0].value == 40
    (head,) = by(rows, "full-T0", "headline:brier:full_minus_tabular")
    assert head.low <= head.value <= head.high
    # the estimate is the full model's Brier score minus the tabular model's, not the reverse
    (full_b,) = by(rows, "full-T0", "brier")
    (tab_b,) = by(rows, "tab-T0", "brier")
    assert full_b.value != tab_b.value
    assert head.value == pytest.approx(full_b.value - tab_b.value)
    # a negative or null result is stored as it is: the interval may include zero
    assert not by(rows, "tab-T0", "headline:brier:full_minus_tabular")  # only one headline row


@pytest.mark.req("MD-17")
@pytest.mark.code("src/earnings/report.py")
def test_the_headline_metric_has_no_default_and_the_comparison_needs_both_models():
    s, ids = scored()
    events = [m.Event(e[0], e[1], f"2023-0{e[0]}-15", e[3]) for e in EV] + HIST
    base = m.comparison_rows(events, ids, [0, 1, 2])
    args = ({"T0": ids}, {"T0": [e[3] for e in EV]}, {"T0": [e[2] for e in EV]}, {"T0": base})
    with pytest.raises(TypeError):
        report.build(s, *args, 10, 1, fits_counted=3)  # type: ignore[call-arg]
    with pytest.raises(report.ReportError, match="headline_metric"):
        report.build(s, *args, 10, 1, "nonsense", 3)
    with pytest.raises(report.ReportError, match="full and tabular"):
        report.build(s[:1], *args, 10, 1, "accuracy", 3)
    with pytest.raises(report.ReportError, match="same events"):
        bad = {"T0": [1, 2, 3, 4, 5, 6, 7, 8]}
        report.build(
            s, bad, {"T0": [0] * 8}, {"T0": [2023] * 8}, {"T0": base}, 10, 1, "accuracy", 3
        )


@pytest.mark.req("SC-04", "SC-04-AC2")
@pytest.mark.code("src/earnings/report.py")
def test_the_evaluation_job_refuses_synthetic_input_before_it_touches_anything():
    with pytest.raises(report.SyntheticInput):
        report.run(None, None, "synthetic", "C-99", "accuracy", 10, 1)  # type: ignore[arg-type]
    with pytest.raises(report.ReportError, match="source is one of"):
        report.run(None, None, "mock", "C-99", "accuracy", 10, 1)  # type: ignore[arg-type]
    with pytest.raises(report.ReportError, match="written approval"):
        report.run(None, None, "real", "  ", "accuracy", 10, 1)  # type: ignore[arg-type]


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    return get_engine("worker")


@pytest.mark.req("MD-21")
@pytest.mark.code("src/earnings/report.py", "src/earnings/registry.py")
def test_the_rows_are_stored_and_a_registered_version_reads_them_back(worker, tmp_path):
    rows, _ = make()
    assert report.write_rows(worker, rows, "SYNTHETIC-route") == len(rows)
    stored = registry.stored_report(worker, "full-T0")
    assert stored["T0"]["accuracy"]["value"] == by(rows, "full-T0", "accuracy")[0].value
    assert stored["T0"]["accuracy"]["low"] is not None
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM evaluation_report")).scalar() == len(rows)


def frozen_dir(tmp_path, version):
    d = tmp_path / "frozen"
    d.mkdir()
    runs = [("tabular", "T0"), ("full", "T0"), ("tabular", "T1"), ("full", "T1")]
    models = [{"model": a, "prediction_point": p, "run": f"{a}-{p}", "temperature": 1.0}
              for a, p in runs]  # fmt: skip
    (d / "frozen.json").write_text(json.dumps({
        "feature_set_version": version, "variants": 208,
        "thresholds": {"low": "-1.0", "high": "1.0"}, "models": models}),
        encoding="utf-8")  # fmt: skip
    return d


@pytest.mark.req("ML-02", "MD-08-AC2", "MD-21")
@pytest.mark.code("src/earnings/report.py", "src/earnings/split.py")
def test_the_final_job_reads_the_test_years_once_and_a_second_run_is_refused(
    worker, tmp_path, monkeypatch
):
    ids = _matrix(worker, "v1")
    synthetic_freeze(worker)  # SYNTHETIC cut-offs of -1 and +1

    def fake_predict(frozen, rows_by_point):
        out = []
        for model, point in (("tabular", "T0"), ("full", "T0"), ("tabular", "T1"), ("full", "T1")):
            n = len(rows_by_point[point])
            probs = [[0.2, 0.3, 0.5]] * n
            out.append(report.Scored(model, point, f"{model}-{point}", probs, probs))
        return out

    monkeypatch.setattr(report, "predict_all", fake_predict)  # no XGBoost in this image
    d = frozen_dir(tmp_path, "v1")
    # SYNTHETIC rows declared "real" only to run the whole path once on a test database
    n = report.run(worker, d, "real", "C-TEST", "accuracy", 20, 3, label_route="SYNTHETIC")
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM evaluation_report")).scalar() == n
        log = conn.execute(text("SELECT job, row_count FROM test_read_log")).all()
        assert [tuple(r) for r in log] == [("report (C-TEST)", 2)]
        pts = {
            r[0]
            for r in conn.execute(text("SELECT DISTINCT prediction_point FROM evaluation_report"))
        }
    assert pts == {"T0", "T1"}
    assert ids[DAYS[6]] and ids[DAYS[7]]
    with pytest.raises(split.AlreadyRead):
        report.run(worker, d, "real", "C-TEST", "accuracy", 20, 3)
    with worker.connect() as conn:  # nothing more was written
        assert conn.execute(text("SELECT count(*) FROM evaluation_report")).scalar() == n


@pytest.mark.req("MD-08")
@pytest.mark.code("src/earnings/report.py")
def test_the_job_refuses_models_frozen_under_other_thresholds_before_reading_the_test_years(
    worker, tmp_path
):
    _matrix(worker, "v1")
    synthetic_freeze(worker)
    d = frozen_dir(tmp_path, "v1")
    body = json.loads((d / "frozen.json").read_text("utf-8"))
    body["thresholds"]["low"] = "-0.25"
    (d / "frozen.json").write_text(json.dumps(body), encoding="utf-8")
    with pytest.raises(report.ReportError, match="thresholds in force"):
        report.run(worker, d, "real", "C-TEST", "accuracy", 20, 3)
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM test_read_log")).scalar() == 0


@pytest.mark.req("ML-02", "MD-08-AC2")
@pytest.mark.code("src/earnings/report.py")
def test_a_failure_after_the_read_resumes_from_the_saved_rows_without_a_second_read(
    worker, tmp_path, monkeypatch
):
    _matrix(worker, "v1")
    synthetic_freeze(worker)
    d = frozen_dir(tmp_path, "v1")
    calls = {"n": 0}

    def failing(frozen, rows_by_point):
        calls["n"] += 1
        raise RuntimeError("SYNTHETIC failure after the read")

    monkeypatch.setattr(report, "predict_all", failing)
    with pytest.raises(RuntimeError):
        report.run(worker, d, "real", "C-TEST", "accuracy", 20, 3, label_route="SYNTHETIC")
    assert (d / report.SAVED_READ).exists()

    reads = {"n": 0}
    real_read = split.read_test_once

    def counted(*a, **k):
        reads["n"] += 1
        return real_read(*a, **k)

    monkeypatch.setattr(split, "read_test_once", counted)

    def fake_predict(frozen, rows_by_point):
        out = []
        for model, point in (("tabular", "T0"), ("full", "T0"), ("tabular", "T1"), ("full", "T1")):
            probs = [[0.2, 0.3, 0.5]] * len(rows_by_point[point])
            out.append(report.Scored(model, point, f"{model}-{point}", probs, probs))
        return out

    monkeypatch.setattr(report, "predict_all", fake_predict)
    n = report.run(worker, d, "real", "C-TEST", "accuracy", 20, 3, label_route="SYNTHETIC")
    assert n > 0 and reads["n"] == 0  # resumed from the saved rows: no second read
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM test_read_log")).scalar() == 1
    with pytest.raises(split.AlreadyRead, match="report is written"):
        report.run(worker, d, "real", "C-TEST", "accuracy", 20, 3)


@pytest.mark.req("ML-02")
@pytest.mark.code("src/earnings/report.py")
def test_a_saved_file_without_a_logged_read_is_refused(worker, tmp_path):
    _matrix(worker, "v1")
    synthetic_freeze(worker)
    d = frozen_dir(tmp_path, "v1")
    (d / report.SAVED_READ).write_text("{}", encoding="utf-8")
    with pytest.raises(report.ReportError, match="log holds no read"):
        report.run(worker, d, "real", "C-TEST", "accuracy", 20, 3)


@pytest.mark.req("MD-26-AC1")
@pytest.mark.code("src/earnings/report.py")
def test_a_figure_without_its_interval_period_events_label_or_baselines_fails_the_check():
    rows, _ = make()
    assert report.figure_problems(rows, "time-series") == []
    assert report.figure_problems(rows, " ") == ["no label route (the label definition)"]
    (target,) = by(rows, "full-T0", "accuracy")
    no_interval = [r if r is not target else report.Row(r.model_version, r.prediction_point,
                   r.metric, r.value, None, None) for r in rows]  # fmt: skip
    found = report.figure_problems(no_interval, "time-series")
    assert found == ["T0 full-T0 accuracy: no interval"]
    no_baselines = [r for r in rows if r.model_version != "baselines"]
    assert "T0: no baselines scored on the same events" in report.figure_problems(
        no_baselines, "time-series"
    )
    no_period = [r for r in rows if r.model_version != "labels"]
    assert "T0: no period (label shares by year)" in report.figure_problems(
        no_period, "time-series"
    )
    no_count = [r for r in rows if r.metric != "n_full"]
    assert any("no number of events" in p for p in report.figure_problems(no_count, "time-series"))
