"""The explanation job and its tables (Wave 5.4): Explanation Agent AG-01, AG-20, AG-21, AG-26;
API and Serving SV-06; Database DB-02, DB-17. The provider is a fake transport; every company,
sentence and prediction is SYNTHETIC. No test calls a provider.
"""

import json
from datetime import UTC, datetime

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, ProgrammingError

from earnings import evidence as ev
from earnings import explain_agent as ag
from earnings import explanations as ex
from test_evidence import feat, predict
from test_evidence import t0 as t0
from test_evidence import world as world
from test_explain_agent import KEY, Fake, response

HAND = "hand"
FEATURE = "prior_call_finbert_positive"  # its hand-made evidence is positions 0, 7 and 4


@pytest.fixture
def register(tmp_path):
    path = tmp_path / "register.csv"
    path.write_text("component,used\ngemini-api,yes\n", "utf-8")
    return path


def make_job(engine, prediction, prompt=None, model=None):
    with engine.begin() as conn:
        return conn.execute(
            text("INSERT INTO explanation (prediction_id, prompt_version, llm_model_version) "
                 "VALUES (:p, :v, :m) RETURNING explanation_id"),
            {"p": prediction, "v": prompt or ag.prompt()[0], "m": model or ag.APPROVED.model},
        ).scalar_one()  # fmt: skip


@pytest.fixture
def job(t0):  # noqa: F811
    engine, event, _record, as_of, ids = t0
    pred = predict(engine, event, "T0", [feat(FEATURE, 0.3, 0.5, "toward beat")], as_of)
    return engine, event, as_of, ids, pred, make_job(engine, pred)


def out(ids, *claims, summary="The model used the tone of the earlier call."):
    return {"claims": list(claims), "summary": summary}


def claim(ids, *positions, feature=FEATURE, direction="toward beat", statement=None):
    return {"feature": feature, "direction": direction,
            "statement": statement or "The model used the positive tone of the earlier call.",
            "evidence_ids": [f"S{ids[p]}" for p in positions]}  # fmt: skip


def run(engine, job_id, fake, register, **kw):
    return ex.run_job(engine, job_id, api_key=KEY, register=register, transport=fake,
                      sleep=lambda s: None, revision=HAND, **kw)  # fmt: skip


def row(engine, job_id):
    with engine.connect() as conn:
        return dict(conn.execute(text("SELECT * FROM explanation WHERE explanation_id = :i"),
                                 {"i": job_id}).mappings().one())  # fmt: skip


def claims(engine, job_id):
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(
            text("SELECT * FROM claim_label WHERE explanation_id = :i ORDER BY claim_id"),
            {"i": job_id}).mappings()]  # fmt: skip


@pytest.mark.req("AG-26-AC1", "AG-01", "AI-01-AC1")
@pytest.mark.code(
    "src/earnings/explanations.py", "src/earnings/migrations/versions/0021_explanation.py"
)
def test_a_job_runs_once_and_every_field_of_the_run_is_stored(job, register):
    engine, _event, _as_of, ids, _pred, jid = job
    fake = Fake(response(out(ids, claim(ids, 0, 7)), tin=900, tout=120))
    result = run(engine, jid, fake, register)
    assert result == {"status": "complete", "verification": "verified"}
    assert len(fake.requests) == 1  # exactly one generation call
    r = row(engine, jid)
    assert r["job_status"] == "complete" and r["verification_status"] == "verified"
    assert r["summary"] and r["completed_at"] is not None and r["failure_reason"] is None
    assert (r["input_tokens"], r["output_tokens"]) == (900, 120)
    assert float(r["cost_usd"]) == pytest.approx((900 * 0.30 + 120 * 2.50) / 1e6)
    assert r["generation_settings"]["model"] == "gemini-3.5-flash-lite"
    assert r["generation_settings"]["prompt_version"] == "explanation_v1"
    assert r["citations"] == sorted([f"S{ids[0]}", f"S{ids[7]}"])
    assert r["features"][0]["feature"] == FEATURE
    (c,) = claims(engine, jid)
    assert c["verification_status"] == "verified" and c["failed_check"] is None
    assert c["evidence_ids"] == [f"S{ids[0]}", f"S{ids[7]}"] and c["label"] == "toward beat"


@pytest.mark.req("AG-21-AC1")
@pytest.mark.code("src/earnings/explanations.py")
def test_a_job_that_is_not_pending_makes_no_second_provider_call(job, register):
    engine, _e, _a, ids, _p, jid = job
    fake = Fake(response(out(ids, claim(ids, 0))))
    assert run(engine, jid, fake, register)["status"] == "complete"
    again = run(engine, jid, fake, register)
    assert again["status"] == "skipped" and len(fake.requests) == 1
    assert row(engine, jid)["job_status"] == "complete"


@pytest.mark.req("AG-26-AC1")
@pytest.mark.code("src/earnings/explanations.py")
def test_a_removed_claim_is_kept_with_its_failed_check_and_the_explanation_is_partial(
    job, register
):
    engine, _e, _a, ids, _p, jid = job
    good = claim(ids, 4)
    wrong = claim(ids, 0)  # passes the output rule, fails the value check below
    wrong["statement"] = "The measured value was 0.9."  # the stored value is 0.5
    result = run(engine, jid, Fake(response(out(ids, good, wrong))), register)
    assert result["verification"] == "partially verified"
    r = row(engine, jid)
    assert r["verification_status"] == "partially verified" and r["summary"] is None
    by_status = {c["verification_status"]: c for c in claims(engine, jid)}
    assert by_status["removed"]["failed_check"] == "value"
    assert by_status["verified"]["failed_check"] is None


@pytest.mark.req("AG-26-AC1")
@pytest.mark.code("src/earnings/explanations.py")
def test_when_every_claim_fails_verification_the_job_fails_with_the_stated_reason(job, register):
    engine, _e, _a, ids, _p, jid = job
    wrong = claim(ids, 0)
    wrong["statement"] = "The measured value was 0.9."
    result = run(engine, jid, Fake(response(out(ids, wrong))), register)
    assert result == {"status": "failed", "reason": "no claim passed verification"}
    r = row(engine, jid)
    assert r["job_status"] == "failed" and r["failure_reason"] == "no claim passed verification"
    assert r["input_tokens"] > 0  # the call was made and paid for: its cost is stored
    assert [c["verification_status"] for c in claims(engine, jid)] == ["removed"]


@pytest.mark.req("AG-18-AC2")
@pytest.mark.code("src/earnings/explanations.py")
def test_without_a_register_entry_the_job_fails_and_nothing_is_sent(job, tmp_path):
    engine, _e, _a, ids, _p, jid = job
    empty = tmp_path / "empty.csv"
    empty.write_text("component,used\n", "utf-8")
    fake = Fake(response(out(ids, claim(ids, 0))))
    assert run(engine, jid, fake, empty) == {"status": "failed", "reason": "provider not approved"}
    assert fake.requests == []


@pytest.mark.req("AG-20-AC1")
@pytest.mark.code("src/earnings/explanations.py")
def test_the_monthly_spend_is_read_from_stored_costs_and_the_cap_stops_the_call(job, register):
    engine, event, as_of, ids, _p, jid = job
    other = predict(engine, event, "T1", [feat(FEATURE, 0.3, 0.5)], as_of)
    with engine.begin() as conn:  # SYNTHETIC earlier job that cost almost the whole cap
        conn.execute(
            text(
                "INSERT INTO explanation (prediction_id, prompt_version, llm_model_version) "
                "VALUES (:p, 'old', 'old')"
            ),
            {"p": other},
        )
        conn.execute(
            text(
                "UPDATE explanation SET job_status = 'failed', failure_reason = 'x', "
                "completed_at = now(), cost_usd = 9.999 WHERE prompt_version = 'old'"
            )
        )
    now = datetime.now(UTC)
    assert ex.spent_this_month(engine, now) == pytest.approx(9.999)
    fake = Fake(response(out(ids, claim(ids, 0))))
    assert run(engine, jid, fake, register, now=now) == {
        "status": "failed",
        "reason": "budget reached",
    }
    assert fake.requests == []
    assert ex.spent_this_month(engine, datetime(2999, 1, 1, tzinfo=UTC)) == 0.0  # a new month


@pytest.mark.req("AG-22-AC1", "FR-19")
@pytest.mark.code("src/earnings/explanations.py")
def test_a_provider_that_keeps_failing_ends_the_job_failed_with_the_error_class(job, register):
    engine, _e, _a, ids, _p, jid = job
    fake = Fake((429, {"error": {"message": "SECRET BODY"}}))
    result = run(engine, jid, fake, register)
    assert result == {"status": "failed", "reason": "provider error: HTTP 429"}
    r = row(engine, jid)
    assert r["failure_reason"] == "provider error: HTTP 429" and "SECRET" not in json.dumps(
        r, default=str
    )
    assert len(fake.requests) == 4


@pytest.mark.req("AG-08-AC1")
@pytest.mark.code("src/earnings/explanations.py")
def test_a_prediction_with_no_evidence_fails_with_the_message_and_makes_no_call(t0, register):
    engine, event, _record, as_of, _ids = t0
    pred = predict(engine, event, "T0", [feat(FEATURE, 0.3, None)], as_of)
    jid = make_job(engine, pred)
    fake = Fake(response({"claims": [], "summary": "x"}))
    result = run(engine, jid, fake, register)
    assert result == {"status": "failed", "reason": ev.NO_EVIDENCE} and fake.requests == []


@pytest.mark.req("SV-06", "SV-06-AC2")
@pytest.mark.code("src/earnings/migrations/versions/0021_explanation.py")
def test_a_job_never_moves_back_and_is_born_pending(job):
    engine, _e, _a, ids, _p, jid = job
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE explanation SET job_status = 'running' WHERE explanation_id = :i"),
            {"i": jid},
        )
    for target in ("pending",):
        with pytest.raises(DBAPIError), engine.begin() as conn:
            conn.execute(
                text("UPDATE explanation SET job_status = :s WHERE explanation_id = :i"),
                {"s": target, "i": jid},
            )
    with engine.begin() as conn:
        conn.execute(
            text(
                "UPDATE explanation SET job_status = 'failed', failure_reason = 'x', "
                "completed_at = now() WHERE explanation_id = :i"
            ),
            {"i": jid},
        )
    with pytest.raises(DBAPIError), engine.begin() as conn:  # a finished job does not run again
        conn.execute(
            text("UPDATE explanation SET job_status = 'running' WHERE explanation_id = :i"),
            {"i": jid},
        )
    with pytest.raises(DBAPIError), engine.begin() as conn:  # a row is created pending
        conn.execute(
            text(
                "INSERT INTO explanation (prediction_id, prompt_version, llm_model_version, "
                "job_status) VALUES (:p, 'a', 'b', 'running')"
            ),
            {"p": _p},
        )


@pytest.mark.req("DB-02", "AG-21")
@pytest.mark.code("src/earnings/migrations/versions/0021_explanation.py")
def test_the_api_role_may_insert_a_pending_row_and_mark_only_a_pending_row_failed(job):
    from earnings.db import get_engine

    engine, _e, _a, _ids, pred, _jid = job
    api = get_engine("api")
    with api.begin() as conn:
        new = conn.execute(
            text(
                "INSERT INTO explanation (prediction_id, prompt_version, llm_model_version) "
                "VALUES (:p, 'p2', 'm2') RETURNING explanation_id"
            ),
            {"p": pred},
        ).scalar_one()
    with pytest.raises(ProgrammingError), api.begin() as conn:  # no UPDATE of its own
        conn.execute(
            text("UPDATE explanation SET summary = 'x' WHERE explanation_id = :i"), {"i": new}
        )
    with pytest.raises(ProgrammingError), api.begin() as conn:  # no DELETE
        conn.execute(text("DELETE FROM explanation WHERE explanation_id = :i"), {"i": new})
    with pytest.raises(ProgrammingError), api.begin() as conn:  # no write to the claims
        conn.execute(
            text(
                "INSERT INTO claim_label (explanation_id, feature, claim_text, label, "
                "reason, evidence_ids, verification_status) VALUES (:i, 'f', 't', 'l', "
                "'r', '[]', 'verified')"
            ),
            {"i": new},
        )
    with api.begin() as conn:
        assert (
            conn.execute(text("SELECT fail_queued_explanation(:i)"), {"i": new}).scalar_one()
            is True
        )
        assert (
            conn.execute(text("SELECT fail_queued_explanation(:i)"), {"i": new}).scalar_one()
            is False
        )
    r = row(engine, new)
    assert r["job_status"] == "failed" and r["failure_reason"] == "queue unavailable"
    with engine.begin() as conn:  # the worker cannot rewrite a claim either
        conn.execute(
            text(
                "INSERT INTO claim_label (explanation_id, feature, claim_text, label, reason, "
                "evidence_ids, verification_status) VALUES (:i, 'f', 't', 'l', 'r', '[]', "
                "'verified')"
            ),
            {"i": new},
        )
    with pytest.raises(ProgrammingError), engine.begin() as conn:
        conn.execute(text("UPDATE claim_label SET claim_text = 'changed'"))
