"""The explanation endpoints (Wave 5.4): API and Serving SV-06; Product FR-19, ER-12, ER-14,
EP-03, EP-04, EP-05; Explanation Agent AG-11. Every company, sentence and job is SYNTHETIC.
"""

import time
from datetime import date

import pytest
from sqlalchemy import text

from earnings import explain_agent as ag
from earnings.api import services
from test_api_predictions import CO1
from test_api_predictions import client as client
from test_api_predictions import worker as worker
from test_api_predictions import world as world

VERSION, MODEL = ag.prompt()[0], ag.APPROVED.model


@pytest.fixture
def sent(monkeypatch):
    """Replace the queue with a recorder: nothing is sent to a broker in these tests."""
    calls = []
    monkeypatch.setattr(services, "enqueue", calls.append)
    return calls


def predictions(client):
    body = client.get("/v1/predictions/SYN").json()["data"]["predictions"]
    return {p["prediction_point"]: p["prediction_id"] for p in body}


def job_row(worker, job_id):
    with worker.connect() as conn:
        return dict(conn.execute(text("SELECT * FROM explanation WHERE explanation_id = :i"),
                                 {"i": job_id}).mappings().one())  # fmt: skip


@pytest.mark.req("SV-06", "FR-19", "EP-04", "EP-04-AC1", "FR-19-AC1")
@pytest.mark.code("src/earnings/api/services.py", "src/earnings/api/routes.py")
def test_a_request_makes_one_pending_row_queues_it_and_answers_fast(client, world, worker, sent):
    start = time.perf_counter()
    r = client.post("/v1/predictions/SYN/explanation/jobs")
    took = time.perf_counter() - start
    assert r.status_code == 202 and took < 0.5
    body = r.json()
    assert body["status"] == "pending" and sent == [body["job_id"]]
    row = job_row(worker, body["job_id"])
    assert row["job_status"] == "pending" and row["prompt_version"] == VERSION
    assert row["llm_model_version"] == MODEL
    assert row["prediction_id"] == predictions(client)["T1"]  # the post-call one exists: it is used


@pytest.mark.req("SV-06", "AG-21", "SV-06-AC1")
@pytest.mark.code("src/earnings/api/services.py")
def test_asking_again_returns_the_same_job_and_queues_nothing(client, world, worker, sent):
    first = client.post("/v1/predictions/SYN/explanation/jobs").json()
    second = client.post("/v1/predictions/SYN/explanation/jobs")
    assert second.status_code == 200 and second.json()["job_id"] == first["job_id"]
    assert sent == [first["job_id"]]
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM explanation")).scalar_one() == 1


@pytest.mark.req("SV-06", "ER-14", "SV-06-AC3")
@pytest.mark.code("src/earnings/api/services.py", "src/earnings/api/repositories.py")
def test_when_the_queue_is_down_the_row_is_marked_failed_and_the_answer_is_503(
    client, world, worker, monkeypatch
):
    def down(job):
        raise ConnectionError("redis down: secret detail")

    monkeypatch.setattr(services, "enqueue", down)
    r = client.post("/v1/predictions/SYN/explanation/jobs")
    assert r.status_code == 503
    assert set(r.json()) >= {"code", "message", "request_id"}
    assert "secret" not in r.text and r.json()["message"] == "Service temporarily unavailable."
    with worker.connect() as conn:
        row = conn.execute(text("SELECT job_status, failure_reason FROM explanation")).one()
    assert tuple(row) == ("failed", "queue unavailable")


@pytest.mark.req("SV-06", "EP-05", "EP-05-AC1", "SV-06-AC4")
@pytest.mark.code("src/earnings/api/services.py")
def test_a_job_has_a_status_and_an_unknown_job_is_404_in_the_error_shape(client, world, sent):
    job = client.post("/v1/predictions/SYN/explanation/jobs").json()["job_id"]
    got = client.get(f"/v1/jobs/{job}")
    assert got.status_code == 200 and got.json()["status"] == "pending"
    missing = client.get("/v1/jobs/999999")
    assert missing.status_code == 404 and set(missing.json()) >= {"code", "message", "request_id"}
    assert client.get("/v1/jobs/abc").status_code == 422


@pytest.mark.req("FR-19", "ER-12", "ER-12-AC2", "FR-19-AC3")
@pytest.mark.code("src/earnings/api/services.py")
def test_a_failed_job_returns_its_reason_and_the_stated_message(client, world, worker, sent):
    job = client.post("/v1/predictions/SYN/explanation/jobs").json()["job_id"]
    with worker.begin() as conn:
        conn.execute(
            text(
                "UPDATE explanation SET job_status = 'failed', failure_reason = "
                "'budget reached', completed_at = now()"
            )
        )
    body = client.get(f"/v1/jobs/{job}").json()
    assert body["status"] == "failed" and body["failure_reason"] == "budget reached"
    assert body["message"] == "Explanation could not be generated."


@pytest.mark.req("SV-05", "FR-20")
@pytest.mark.code("src/earnings/api/services.py")
def test_a_bad_or_unknown_ticker_is_refused_before_any_row_is_made(client, world, worker, sent):
    assert client.post("/v1/predictions/BAD TICKER!/explanation/jobs").status_code == 422
    assert client.post("/v1/predictions/ZZZZ/explanation/jobs").status_code == 404
    assert client.get("/v1/predictions/SYN/explanation").status_code == 404  # none requested yet
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM explanation")).scalar_one() == 0
    assert sent == []


def add_sentence(worker, body):
    """A SYNTHETIC transcript of company 1 with one sentence; returns its id."""
    with worker.begin() as conn:
        tid = conn.execute(
            text(
                "INSERT INTO transcript (company_id, ticker, fiscal_year, fiscal_quarter, "
                "call_date, call_at, source, source_ref, release_accession, "
                "release_accepted_at, raw_text, raw_hash, cleaned_text, cleaning_rules_version, "
                "turns, segmentation_status, boundary_turn) VALUES (:c, 'SYN', 2020, 1, "
                "'2023-01-15', NULL, 's', 'x-1', 'x-1', now(), 'x', :h, 'x', '1', '[]', 'ok', 1) "
                "RETURNING transcript_id"
            ),
            {"c": CO1, "h": "a" * 64},
        ).scalar_one()
        sec = conn.execute(
            text(
                "INSERT INTO transcript_section (transcript_id, kind, text) VALUES (:t, "
                "'prepared', 'x') RETURNING section_id"
            ),
            {"t": tid},
        ).scalar_one()
        return conn.execute(
            text("INSERT INTO transcript_sentence (transcript_id, section_id, position, text, "
                 "speaker, role, analytic, truncated, finbert_positive, finbert_negative, "
                 "finbert_neutral, model_revision, word_count, hedge_count, negation_count, "
                 "forward_guidance, linguistic_version) VALUES (:t, :s, 0, :x, 'X', 'management', "
                 "true, false, 0.9, 0.05, 0.05, 'r', 3, 0, 0, false, 'v') RETURNING sentence_id"),
            {"t": tid, "s": sec, "x": body}).scalar_one()  # fmt: skip


@pytest.mark.req("EP-03", "AG-11-AC2", "EP-03-AC1", "FR-19-AC2")
@pytest.mark.code("src/earnings/api/services.py", "src/earnings/api/repositories.py")
def test_a_complete_explanation_shows_verified_claims_with_the_stored_text(
    client, world, worker, sent
):
    stored = "Orders improved <b>a little</b> this quarter, see http://x.example/a."
    sid = add_sentence(worker, stored)
    job = client.post("/v1/predictions/SYN/explanation/jobs").json()["job_id"]
    with worker.begin() as conn:
        conn.execute(text("UPDATE explanation SET job_status = 'running'"))
        conn.execute(
            text(
                "INSERT INTO claim_label (explanation_id, feature, claim_text, label, reason, "
                "evidence_ids, verification_status, failed_check) VALUES "
                "(:e, 'f1', 'Tone [click](http://evil.example) was used.', 'toward beat', 'ok', "
                "CAST(:ids AS jsonb), 'verified', NULL), "
                "(:e, 'f2', 'A removed claim.', 'toward miss', 'failed the sign check', '[]', "
                "'removed', 'sign')"
            ),
            {"e": job, "ids": f'["S{sid}"]'},
        )
        conn.execute(
            text(
                "UPDATE explanation SET job_status = 'complete', "
                "verification_status = 'partially verified', summary = 'A summary.', "
                "completed_at = now()"
            )
        )
    r = client.get("/v1/predictions/SYN/explanation")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["status"] == "complete" and data["verification_status"] == "partially verified"
    assert [c["feature"] for c in data["claims"]] == ["f1"]  # the removed claim is not shown
    (cite,) = data["claims"][0]["citations"]
    assert cite["text"].encode() == stored.encode()  # the stored sentence, byte for byte
    assert cite["call_date"] == date(2023, 1, 15).isoformat()
    assert (
        "http" not in data["claims"][0]["statement"] and "](" not in data["claims"][0]["statement"]
    )
    assert "not investment advice" in data["disclaimer"]
    assert data["prompt_version"] == VERSION and data["model_version"] == MODEL
