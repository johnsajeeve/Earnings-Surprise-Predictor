"""The database refuses duplicates and out-of-range values itself (Database DB-05, DB-06). Every
row here is SYNTHETIC. Each insert copies an existing row, so only the named key can be the reason
for the refusal; the test reads the name of the constraint from the error."""

import json
from datetime import date

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from test_api_predictions import CO1, PROBS, seed_prediction, worker, world  # noqa: F401
from test_events import _transcript


def refused(engine, sql, params, constraint):
    with pytest.raises(IntegrityError) as caught:
        with engine.begin() as conn:
            conn.execute(text(sql), params)
    assert constraint in str(caught.value), str(caught.value)[:300]


@pytest.mark.req("DB-05-AC1")
@pytest.mark.code("src/earnings/migrations/versions")
def test_a_second_row_with_the_same_key_is_refused_by_the_database_for_each_table(world, worker):  # noqa: F811
    event = world["a"]
    # one kept transcript per release
    refused(worker,
            "INSERT INTO transcript (company_id, ticker, call_date, source, source_ref, "
            "release_accession, release_accepted_at, raw_text, raw_hash, cleaned_text, "
            "cleaning_rules_version, turns, segmentation_status, boundary_turn) "
            "SELECT company_id, ticker, call_date, source, 'another-row', release_accession, "
            "release_accepted_at, raw_text, raw_hash, cleaned_text, cleaning_rules_version, "
            "turns, segmentation_status, boundary_turn FROM transcript "
            "WHERE transcript_id = (SELECT transcript_id FROM earnings_event WHERE event_id = :e)",
            {"e": event}, "transcript_one_kept_per_release")  # fmt: skip
    # one event for a company, fiscal period and announcement date
    columns = ("company_id, release_accession, eps_basis, label_route, incomplete, status, "
               "transcript_date, information_date, announcement_date, sue, sue_reason, "
               "differences_used, splits_applied")  # fmt: skip
    insert = (
        f"INSERT INTO earnings_event (transcript_id, period_end, {columns}) "
        f"SELECT :t, DATE '2022-12-31', {columns} FROM earnings_event WHERE event_id = :e"
    )
    first = _transcript(worker, CO1, 91, date(2023, 2, 1), "dup-1")
    second = _transcript(worker, CO1, 92, date(2023, 2, 1), "dup-2")
    with worker.begin() as conn:
        conn.execute(text(insert), {"t": first, "e": event})
    refused(worker, insert, {"t": second, "e": event}, "earnings_event_one_per_quarter")
    # one record for an event, feature-set version and prediction point
    record = ("INSERT INTO feature_vector (event_id, prediction_point, feature_set_version, "
              "features) VALUES (:e, 'T0', 'fv1', '{}')")  # fmt: skip
    with worker.begin() as conn:
        conn.execute(text(record), {"e": event})
    refused(worker, record, {"e": event}, "feature_vector_one_record")
    # one prediction for an event, prediction point and model version
    with pytest.raises(IntegrityError) as caught:
        seed_prediction(worker, event)  # the world already holds this one
    assert "prediction_one_per_point" in str(caught.value)
    # one explanation for a prediction, prompt version and model version
    explanation = ("INSERT INTO explanation (prediction_id, prompt_version, llm_model_version) "
                   "SELECT prediction_id, 'p1', 'm1' FROM prediction WHERE event_id = :e "
                   "AND prediction_point = 'T0'")  # fmt: skip
    with worker.begin() as conn:
        conn.execute(text(explanation), {"e": event})
    refused(worker, explanation, {"e": event}, "explanation_key")


@pytest.mark.req("DB-06-AC1")
@pytest.mark.code("src/earnings/migrations/versions/0022_prediction_probabilities_check.py")
def test_an_out_of_range_or_malformed_probability_is_refused_and_a_valid_one_is_kept(world, worker):  # noqa: F811
    insert = ("INSERT INTO prediction (event_id, prediction_point, model_version, "
              "feature_set_version, predicted_class, probabilities, confidence, top_features, "
              "input_as_of) VALUES (:e, 'T1', 'run-1', 'fv1', 'beat', CAST(:p AS jsonb), 0.5, "
              "'[]', '{}')")  # fmt: skip
    event = world["a"]  # has a T0 only
    bad = (
        {"miss": 1.2, "in-line": -0.1, "beat": -0.1},  # out of range, sums to 1
        {"miss": 0.2, "in-line": 0.3, "beat": 0.6},  # sums to 1.1
        {"miss": 0.5, "beat": 0.5},  # a class is missing
        {"miss": 0.2, "in-line": 0.3, "beat": 0.5, "extra": 0.0},  # a class too many
        {"miss": "0.2", "in-line": "0.3", "beat": "0.5"},  # not numbers
        [0.2, 0.3, 0.5],  # not an object
    )
    for probabilities in bad:
        refused(worker, insert, {"e": event, "p": json.dumps(probabilities)},
                "prediction_probabilities")  # fmt: skip
    with worker.begin() as conn:
        conn.execute(text(insert), {"e": event, "p": json.dumps(PROBS)})
        stored = conn.execute(
            text("SELECT count(*) FROM prediction WHERE event_id = :e"), {"e": event}
        ).scalar_one()
    assert stored == 2  # the T0 of the world and the valid T1
