# Task brief: Wave 4.3, evaluation endpoint and authentication (3 December 2026)

Entry gate as for Wave 4.1 (DR-69): P3 is not passed. The evaluation endpoint reads the report stored by the one test read (C-79). It recomputes nothing.

## Requirements served
| Requirement | Acceptance reference | Status in this brief |
|---|---|---|
| EP-07, SV-07, MD-21 (the endpoint part), FR-06 (the API part) | EP-07-AC1, SV-07-AC2 | Built (step 4.3.1) |
| SV-15, API-06, C-40 | API-06-AC1, SV-15-AC1 | **Not built: waits on John** (step 4.3.2) |
| SV-16 | SV-16-AC1 | **Not built: waits on John** (step 4.3.3) |
| SP-02 | SP-02-AC1 | Not in this wave: the OWASP review is signed off before release (Week 15) |

## Built: `GET /v1/evaluation/metrics?model=`
- Files: `src/earnings/api/repositories.py`, `services.py`, `schemas.py`, `routes.py`; tests `tests/test_api_evaluation.py` (12; 5 planted faults, all caught), the endpoint list in `tests/test_api_predictions.py`; placeholders for EP-07-AC1 and SV-07-AC2 removed.
- The name is checked against the five names of EP-07 before any lookup; anything else is 422 `invalid_model` (SV-07-AC2, SV-05).
- Each returned row is a stored `evaluation_report` row with its `report_id`, value, interval and label route, so every number can be traced to its row (MD-21). Rows that say which events were scored (`baselines`, `report`) come back as `context`.
- Run on the real stored report: full 39 rows (T0 Brier 0.6029, headline +0.0150), tabular 38, majority 28, previous 30, consensus unavailable with its reason, an unknown name 422.

## Readings of mine (to confirm or change)
1. **Which version is "full" and which "tabular"** is read from the report itself: the job stores a row `n_full` or `n_tabular` under each model version. Not from the model card's purpose text.
2. **The report of an unpromoted model is served**, with a warning per version: "Not promoted to serving: no reviewer sign-off is recorded for ...". Reason: ML-06 governs serving predictions, and FR-06 says a negative result is shown. The four models today all carry the warning.
3. Both prediction points are returned together; the row says which. EP-07 names no point parameter.
4. A model with no stored report is 404 `no_report`. The consensus baseline with no report is 200 with `available: false` and the reason (SV-07), because its absence is expected.
5. The consensus reason text: "no historical estimate revisions are held (Data CE-01), and with the time-series label it exists only for the prospective set".

## Not built, and what it needs from John
Authentication (SV-15, SV-16) needs three things before it is built:
1. **Adding PyJWT** to `requirements.txt` (change control, Section 6; SV-15 names it). Proposed `PyJWT==2.15.1`, the latest on the package index today. HS256 needs no other package.
2. **The token lifetime.** SV-15 says the token "has an expiry" and gives no value. Not filled with a default.
3. **The signing algorithm.** Proposed HS256 (one shared secret from the environment, one owner); every other algorithm, "none" included, is refused.
Once these are given: `/v1/*` and `/metrics` need `Authorization: Bearer`, /health does not (API-06, C-40); a missing, expired, altered or "none" token is 401 in the error shape; `scripts/issue_token.py` signs a token from `API_TOKEN_SECRET`; the secret and token are never logged (SV-16; the request log already has no headers). Tests: one per AC, plus a log scan for the token.

## Out of scope
The dashboard (Wave 5), the OWASP review (SP-02, before release), the latency test (SV-09, needs promoted models), calibration plot and decile data in the endpoint (FR-10, TR-05: not in the stored report today), global SHAP in the endpoint (FR-26: not stored as report rows).
