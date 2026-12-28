# Task brief: Wave 5.4, job endpoints and storage (8 December 2026)

## Requirements served
| Requirement | Acceptance reference | What |
|---|---|---|
| SV-06, FR-19, ER-12, ER-14 | SV-06 checks, FR-19 checks | `POST /v1/predictions/{ticker}/explanation/jobs` makes a pending `explanation` row (its id is the job id), queues the task and answers within 500 ms; a failed queue send marks the row failed ("queue unavailable") and answers 503. The same prediction, prompt version and model version gives the existing job. Status only moves pending, running, complete or failed. Unknown job: 404 |
| EP-03, EP-04, EP-05 | per SV-06 | `GET /v1/predictions/{ticker}/explanation`, `POST ...explanation/jobs`, `GET /v1/jobs/{job_id}` |
| AG-21 | AG-21-AC1 | A stored explanation is reused for the same prediction, prompt version and model version: two requests, one provider call |
| AG-26, DB-17 | AG-26-AC1 | Migration 0021: tables `explanation` and `claim_label` with evidence ids per claim, verification status, tokens, estimated cost, `failure_reason`, `completed_at` |
| AG-11 | AG-11-AC2 | The excerpt the endpoint returns is read from `transcript_sentence`, never from the model |
| AG-01, AG-20 | AG-01-AC1 (part), AG-20-AC1 | The job: retrieve, generate once, verify, store; the monthly spend is the sum of stored costs |

Files: `src/earnings/migrations/versions/0021_explanation.py` (new); `src/earnings/explanations.py` (the job, worker side); a task in `tasks.py`; `src/earnings/api/` (repositories, services, routes, schemas); Product Section 11 table rows updated in the same change (DB-17). Tests: `tests/test_explanations.py`, `tests/test_api_explanation.py`.

## Open values and approvals
- None of the requirements has an open value.
- Approved by C-83: the migration. **Not approved, not built:** a database role for the explanation agent (AG-02, DB-02): the job runs as the worker role.
- **Sample size for the faithfulness run (D-37, AG-24) is still open.**

## Conflict found, and how I resolved it without widening any role (decision for John)
DB-02 makes the API role insert-only on the explanation table. SV-06 needs the API to mark a row failed when the queue is down, which is an update. I did not give the API role UPDATE. Instead the migration adds one function, `fail_queued_explanation(id)`, that the API may call: it changes one row from pending to failed with the reason "queue unavailable" and nothing else. If you prefer a column grant instead, it is a one-line change.

## Readings of mine (to confirm or change)
1. The explanation is of the newest prediction of the latest event: the post-call (T1) one if it exists, otherwise T0.
2. A failed job is not retried by asking again: the same key returns the existing failed job (SV-06). A new prompt or model version gives a new job.
3. Monthly spend is the sum of `cost_usd` of explanations created in the current UTC month, priced at `PRICE_PER_MILLION`.
4. A claim that fails verification is stored with status `removed` and the name of the failed check, for the audit trail; the endpoints return only the claims that passed.
5. With no register entry for the provider (SP-04) a job fails with the reason "provider not approved": nothing is sent. Real jobs therefore fail until you record the entry.

## Not built (reasons)
- AG-23 to AG-25, the faithfulness run: needs real promoted predictions (D-09) and the sample size (D-37).
- AG-02 agent role: not approved.
- No live provider call in any test.
