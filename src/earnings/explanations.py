"""The explanation job, worker side (Wave 5.4): Explanation Agent AG-01, AG-20, AG-21, AG-26;
API and Serving SV-06; Product FR-19, ER-12.

One job is one `explanation` row. It runs once: retrieve the evidence, make one generation call,
verify, store. A row that is not pending is never run again, so two requests for the same
prediction, prompt version and model version make one provider call (AG-21). The status moves
pending, running, then complete or failed, never back (the migration enforces it).
"""

import json
import logging
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, text

from earnings import evidence as ev
from earnings import explain_agent as ag
from earnings import verify as vf

log = logging.getLogger(__name__)

NOT_APPROVED = "provider not approved"  # no register entry (AG-18): nothing was sent
CHECKS_PASSED = "passed the rank, sign, citation, value and leak checks"


def month_start(now: datetime) -> datetime:
    return datetime(now.year, now.month, 1, tzinfo=UTC)


def spent_this_month(engine: Engine, now: datetime) -> float:
    """AG-20: what this UTC month's explanations cost, from the stored estimates."""
    with engine.connect() as conn:
        total = conn.execute(
            text("SELECT COALESCE(SUM(cost_usd), 0) FROM explanation WHERE created_at >= :m"),
            {"m": month_start(now)},
        ).scalar_one()
    return float(total)


def _fail(
    engine: Engine, job: int, reason: str, tin: int = 0, tout: int = 0, cost: float = 0.0
) -> dict[str, Any]:
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE explanation SET job_status = 'failed', failure_reason = :r, "
                 "completed_at = now(), input_tokens = :i, output_tokens = :o, cost_usd = :c "
                 "WHERE explanation_id = :id AND job_status = 'running'"),
            {"r": reason, "i": tin, "o": tout, "c": cost, "id": job},
        )  # fmt: skip
    log.warning("explanation job %s failed: %s", job, reason)
    return {"status": "failed", "reason": reason}


def run_job(
    engine: Engine,
    job: int,
    *,
    api_key: str,
    register: Path = ag.REGISTER,
    transport: ag.Transport = ag.https_transport,
    sleep: Callable[[float], None] | None = None,
    now: datetime | None = None,
    revision: str | None = None,
) -> dict[str, Any]:
    now = now or datetime.now(UTC)
    with engine.begin() as conn:  # take the job: only a pending row can be taken
        row = conn.execute(
            text("UPDATE explanation SET job_status = 'running' WHERE explanation_id = :id "
                 "AND job_status = 'pending' RETURNING prediction_id, prompt_version, "
                 "llm_model_version"),
            {"id": job},
        ).first()  # fmt: skip
    if row is None:
        return {"status": "skipped", "reason": "the job is not pending"}  # AG-21: no second call
    prediction, prompt_version, model = row
    try:
        version, _ = ag.prompt()
        if (prompt_version, model) != (version, ag.APPROVED.model):
            return _fail(engine, job, "prompt or model version is no longer the one served")
        if not ag.provider_recorded(register):
            return _fail(engine, job, NOT_APPROVED)
        extra = {} if revision is None else {"revision": revision}
        e = ev.retrieve(engine, prediction, ag.APPROVED.evidence_limit, **extra)
        budget = ag.Budget(
            ag.MONTHLY_CAP_USD, spent_this_month(engine, now), *ag.PRICE_PER_MILLION,
            alert_usd=ag.ALERT_AT_USD,
        )  # fmt: skip
        if budget.alerting():
            log.warning("explanation spend is at or over the alert level")
        kwargs: dict[str, Any] = {"api_key": api_key, "register": register, "transport": transport}
        if sleep is not None:
            kwargs["sleep"] = sleep
        result = ag.generate(e, ag.APPROVED, budget, **kwargs)
        if result.status == "no_evidence":
            return _fail(engine, job, ev.NO_EVIDENCE)  # AG-08, Product EX-04
        used = (result.input_tokens, result.output_tokens, result.cost_usd)
        if result.status == "failed" or result.output is None:
            return _fail(engine, job, result.reason or "generation failed", *used)
        checked = vf.verify(e, result.output)
        _store_claims(engine, job, result.output.claims, checked)
        if checked.status == vf.FAILED:
            return _fail(engine, job, checked.reason or vf.NO_CLAIM_PASSED, *used)
        _complete(engine, job, e, result, checked)
        return {"status": "complete", "verification": checked.status}
    except ev.EvidenceError as exc:
        return _fail(engine, job, f"evidence: {exc}")
    except ag.GenerationRefused as exc:
        return _fail(engine, job, f"not permitted: {exc}")
    except Exception as exc:  # noqa: BLE001  a job ends failed with the class name, never a body
        log.exception("explanation job %s raised", job)
        return _fail(engine, job, f"error: {type(exc).__name__}")


def _store_claims(engine: Engine, job: int, claims: list[ag.Claim], checked: vf.Verified) -> None:
    removed = {id(r.claim): r.check for r in checked.removed}
    with engine.begin() as conn:
        for c in claims:
            check = removed.get(id(c))
            conn.execute(
                text("INSERT INTO claim_label (explanation_id, feature, claim_text, label, "
                     "reason, evidence_ids, verification_status, failed_check) VALUES (:e, :f, "
                     ":t, :l, :r, CAST(:ids AS jsonb), :s, :c)"),
                {"e": job, "f": c.feature, "t": c.statement, "l": c.direction,
                 "r": f"failed the {check} check" if check else CHECKS_PASSED,
                 "ids": json.dumps(c.evidence_ids),
                 "s": "removed" if check else "verified", "c": check},
            )  # fmt: skip


def _complete(
    engine: Engine, job: int, e: ev.Evidence, result: ag.Result, checked: vf.Verified
) -> None:
    features = [
        {"feature": i.feature, "shap": i.shap, "value": i.value, "direction": i.direction}
        for i in e.items
    ]
    cited = sorted({i for c in checked.claims for i in c.evidence_ids})
    assert result.settings is not None
    settings = {**asdict(result.settings), "prompt_version": result.prompt_version}
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE explanation SET job_status = 'complete', verification_status = :v, "
                 "summary = :s, features = CAST(:f AS jsonb), citations = CAST(:c AS jsonb), "
                 "generation_settings = CAST(:g AS jsonb), input_tokens = :i, output_tokens = :o, "
                 "cost_usd = :cost, completed_at = now() "
                 "WHERE explanation_id = :id AND job_status = 'running'"),
            {"v": checked.status, "s": checked.summary, "f": json.dumps(features),
             "c": json.dumps(cited), "g": json.dumps(settings), "i": result.input_tokens,
             "o": result.output_tokens, "cost": result.cost_usd, "id": job},
        )  # fmt: skip
