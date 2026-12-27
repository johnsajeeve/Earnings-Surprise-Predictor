"""Storing predictions (Modelling MD-22; Product FR-01, FR-11, FR-22). Every event, feature record
and model here is SYNTHETIC. The model step is replaced by a stand-in, so no XGBoost is needed;
the real step is tested in test_scoring_models."""

import json
from datetime import date

import pytest
from sqlalchemy import text

from earnings import scoring, train
from test_api_predictions import seed_company, seed_event, seed_model

CO = "0000000005"


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    return get_engine("worker")


def feature_row(engine, event_id, point="T0", version="fv1", as_of=None, values=None, reasons=None):
    body = {
        "values": values or {"a": 1.0, "b": None},
        "reasons": reasons or {"b": "no_earlier_call"},
        "as_of": as_of
        or {"day": "2023-05-01", "session": "2023-04-28", "text_call_date": "2023-02-01"},
    }
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO feature_vector (event_id, prediction_point, feature_set_version, "
                 "features) VALUES (:e, :p, :v, CAST(:f AS jsonb))"),
            {"e": event_id, "p": point, "v": version, "f": json.dumps(body)},
        )  # fmt: skip


def model_dir(tmp_path, name="run-1", point="T0", version="fv1"):
    d = tmp_path / name
    d.mkdir()
    record = {"config": {"prediction_point": point}, "feature_set_version": version}
    (d / train.RECORD_FILE).write_text(json.dumps(record), "utf-8")
    return d


def fake(probs=(0.1, 0.2, 0.7)):
    calls = []

    def scorer(folder, temperature, rows):
        calls.append((folder.name, temperature, [r.event_id for r in rows]))
        top = [{"feature": "a", "value": 1.0, "shap": 0.4, "direction": "toward beat"}]
        return [scoring.Output(r.event_id, list(probs), top) for r in rows]

    return scorer, calls


def set_temperature(value=1.2):
    """seed_model stores an empty calibration; the table is append-only for the worker, so the
    migrator fills it in, as a test set-up only."""
    from sqlalchemy import create_engine
    from sqlalchemy.pool import NullPool

    from earnings import migrate
    from earnings.config import get_settings

    mig = create_engine(migrate.migrator_url(get_settings().postgres_db), poolclass=NullPool)
    with mig.begin() as conn:
        conn.execute(text("UPDATE model_version SET calibration = CAST(:c AS jsonb)"),
                     {"c": json.dumps({"temperature": value})})  # fmt: skip
    mig.dispose()


def gate(engine, versions=("run-1", "run-2"), signed=True):
    """SYNTHETIC promotion gate: a stored report row, the one logged read naming the models, and
    a sign-off by someone who is not the owner, for each version."""
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO test_read_log (job, model_version, feature_set_version, "
                          "row_count) VALUES ('SYNTHETIC', :m, 'fv1', 2)"),
                     {"m": ",".join(versions)})  # fmt: skip
        for v in versions:
            conn.execute(text("INSERT INTO evaluation_report (model_version, prediction_point, "
                              "metric, value, label_route) VALUES (:m, 'T0', 'brier', 0.5, "
                              "'SYNTHETIC')"), {"m": v})  # fmt: skip
            if signed:
                conn.execute(
                    text("INSERT INTO signoff (subject_kind, subject, reviewer, signed_on, "
                         "record) VALUES ('model version', :m, 'Reviewer Two', '2026-12-03', "
                         "'SYNTHETIC')"),
                    {"m": v},
                )  # fmt: skip


def world(worker, tmp_path, signed=True):
    gate(worker, signed=signed)
    seed_company(worker, CO, "Synthetic Five", [("FIV", date(2010, 1, 1), None)])
    ids = [seed_event(worker, CO, i, date(2023, 5, 1), 0.1) for i in (1, 2)]
    for i in ids:
        feature_row(worker, i)
    seed_model(worker, "run-1")
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM model_version")).scalar() == 1
    return ids, model_dir(tmp_path)


@pytest.mark.req("MD-22-AC1", "MD-22-AC2")
@pytest.mark.code("src/earnings/scoring.py")
def test_each_event_gets_one_stored_prediction_and_a_second_run_adds_none(
    worker, tmp_path, monkeypatch
):
    ids, d = world(worker, tmp_path)
    set_temperature(1.2)
    scorer, calls = fake()
    assert scoring.score_new(worker, d, scorer) == {"scored": 2, "model_version_events": 2}
    assert calls == [("run-1", 1.2, ids)]
    assert scoring.score_new(worker, d, scorer) == {"scored": 0, "model_version_events": 0}
    with worker.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT event_id, prediction_point, model_version, "
                "feature_set_version, predicted_class, probabilities, confidence, "
                "top_features, input_as_of FROM prediction ORDER BY event_id"
            )
        ).all()
    assert [r.event_id for r in rows] == ids
    r = rows[0]
    assert (r.prediction_point, r.model_version, r.feature_set_version, r.predicted_class) == (
        "T0",
        "run-1",
        "fv1",
        "beat",
    )
    assert r.probabilities == {"miss": 0.1, "in-line": 0.2, "beat": 0.7} and r.confidence == 0.7
    assert r.top_features[0]["feature"] == "a"
    assert r.input_as_of["day"] == "2023-05-01"
    assert r.input_as_of["warnings"] == ["Limited history", "1 of 2 inputs unavailable"]


@pytest.mark.req("MD-22", "ML-03")
@pytest.mark.code("src/earnings/scoring.py")
def test_only_a_registered_model_with_a_temperature_scores(worker, tmp_path):
    ids, d = world(worker, tmp_path)
    scorer, calls = fake()
    with pytest.raises(scoring.ScoringError, match="no temperature"):
        scoring.score_new(worker, d, scorer)  # seed_model stores an empty calibration
    other = model_dir(tmp_path, "run-unknown")
    with pytest.raises(scoring.ScoringError, match="not registered"):
        scoring.score_new(worker, other, scorer)
    assert calls == []
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM prediction")).scalar() == 0


@pytest.mark.req("FR-22-AC1")
@pytest.mark.code("src/earnings/scoring.py")
def test_a_t0_input_dated_on_or_after_the_cutoff_is_refused_and_a_t1_call_is_allowed():
    ok = {"day": "2023-05-01", "session": "2023-04-28", "text_call_date": "2023-02-01"}
    scoring.check_as_of("T0", ok)
    for bad in ({**ok, "session": "2023-05-01"}, {**ok, "text_call_date": "2023-05-02"}):
        with pytest.raises(scoring.ScoringError, match="on or after the cutoff"):
            scoring.check_as_of("T0", bad)
    scoring.check_as_of("T1", {**ok, "text_call_date": "2023-05-01"})  # its own call


@pytest.mark.req("FR-22-AC1", "MD-22")
@pytest.mark.code("src/earnings/scoring.py")
def test_nothing_is_stored_when_one_record_breaks_the_as_of_rule(worker, tmp_path):
    ids, d = world(worker, tmp_path)
    set_temperature(1.2)
    e3 = seed_event(worker, CO, 3, date(2023, 8, 1), 0.1)
    feature_row(worker, e3, as_of={"day": "2023-08-01", "session": "2023-08-02"})
    scorer, calls = fake()
    with pytest.raises(scoring.ScoringError, match="on or after the cutoff"):
        scoring.score_new(worker, d, scorer)
    assert calls == []
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM prediction")).scalar() == 0


@pytest.mark.req("MD-22", "FR-18-AC3")
@pytest.mark.code("src/earnings/scoring.py")
def test_the_warnings_name_limited_history_and_the_unavailable_count():
    assert scoring.warnings_of({}, {"a": 1.0}) == []
    assert scoring.warnings_of({"x": "no_earlier_call"}, {"a": None, "b": 2.0}) == [
        "Limited history",
        "1 of 2 inputs unavailable",
    ]


@pytest.mark.req("MD-22")
@pytest.mark.code("src/earnings/scoring.py")
def test_another_registered_model_scores_the_same_events_for_itself(worker, tmp_path):
    ids, d = world(worker, tmp_path)
    seed_model(worker, "run-2")
    set_temperature(1.1)
    scorer, _ = fake()
    assert scoring.score_new(worker, d, scorer)["scored"] == 2
    assert scoring.score_new(worker, model_dir(tmp_path, "run-2"), scorer)["scored"] == 2
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM prediction")).scalar() == 4


@pytest.mark.req("MD-22-AC2")
@pytest.mark.code("src/earnings/scoring.py")
def test_a_prediction_stored_meanwhile_by_another_run_is_not_stored_twice(worker, tmp_path):
    ids, d = world(worker, tmp_path)
    set_temperature(1.2)
    scorer, _ = fake()

    def racing(folder, temperature, rows):
        # another run stores the first event while this one is scoring
        with worker.begin() as conn:
            conn.execute(
                text("INSERT INTO prediction (event_id, prediction_point, model_version, "
                     "feature_set_version, predicted_class, probabilities, confidence, "
                     "top_features, input_as_of) VALUES (:e, 'T0', 'run-1', 'fv1', 'miss', "
                     "'{}', 0.5, '[]', '{}')"),
                {"e": ids[0]},
            )  # fmt: skip
        return scorer(folder, temperature, rows)

    assert scoring.score_new(worker, d, racing)["scored"] == 1
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM prediction")).scalar() == 2


@pytest.mark.req("MD-22")
@pytest.mark.code("src/earnings/scoring.py")
def test_results_returned_for_other_events_are_refused(worker, tmp_path):
    ids, d = world(worker, tmp_path)
    set_temperature(1.2)
    scorer, _ = fake()
    with pytest.raises(scoring.ScoringError, match="another order"):
        scoring.score_new(worker, d, lambda f, t, rows: scorer(f, t, list(reversed(rows))))
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM prediction")).scalar() == 0


@pytest.mark.req("ML-06-AC1", "MD-22")
@pytest.mark.code("src/earnings/scoring.py")
def test_a_registered_model_without_the_sign_off_does_not_score(worker, tmp_path):
    ids, d = world(worker, tmp_path, signed=False)
    set_temperature(1.2)
    scorer, calls = fake()
    with pytest.raises(scoring.ScoringError, match="promotion gate.*no sign-off"):
        scoring.score_new(worker, d, scorer)
    assert calls == []
