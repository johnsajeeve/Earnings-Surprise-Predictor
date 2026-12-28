# Task brief: Wave 4.1, API layers and prediction endpoints (2 December 2026)

**Entry gate not met, and said so.** The plan's entry gate for P4 is "P3 exit gate; D-43 values approved". The P3 exit gate needs the one test read and an independent audit of it, which have not happened, and D-43 (rate limit and span values) is not approved. John said to start the next wave, so Wave 4.1 starts on SYNTHETIC predictions. It needs neither D-43 value (rate limit is Wave 4.2) nor a real model. Recorded as DR-69. Nothing built here can serve a real prediction until predictions exist.

## Requirements and checks
SV-01 (no model code in a request), SV-02 (three layers, no query in a route), SV-03 (latest T0 prediction, T1 separate and labelled, ticker resolved as of today), SV-04 and API-04 (envelope: data, warnings, model_version; as-of times), SV-05 (input validated before lookup; FR-20 ticker rule; date range; page size API-05), SV-07 (history with realised outcome or "Pending"), SV-14 (database error: ER-14 message, name of the failed part, no stack trace, logged with request id), API-01 (OpenAPI from code), API-02 (/v1 prefix, other paths 404), API-03 (one error shape: code, message, request id), EP-01, EP-06, EP-10, ER-01, ER-02, ER-03, ER-14, FR-21, FR-22.

## Built
- Migration 0020: `prediction` table (Product Section 11, with the prediction point of C-75): one row per event, point and model version; append-only; unique, so a second scoring run adds none (MD-22). Product Section 11 updated in the same change.
- `src/earnings/api/`: `errors.py` (one error shape), `schemas.py`, `repositories.py` (the only code with SQL), `services.py` (the rules), `routes.py` (shapes only), `main.py` wiring.
- Endpoints: `GET /v1/predictions/{ticker}`, `GET /v1/predictions/{ticker}/history?from=&to=&page=&page_size=`, `GET /v1/universe`.

## Readings of mine, for John
1. ER-01 (a ticker in the universe with no stored prediction): **404** with "No transcript available for this ticker." and code `no_transcript`. The text gives the message, not the status.
2. "Most recent event whose cutoff has passed" uses the earlier of the announcement date and the call date as the cutoff day (the call time of day is not used).
3. Class of a realised outcome is worked out from the stored SUE and the newest frozen thresholds with the same rule as `eda.class_of` (a test keeps the two equal). Outcome is "Pending" when the event has no SUE.
4. Sector context and the realised sector score are not built (Wave 2 sector features are off), so those fields are absent and the envelope says so in `warnings`.
5. The date range for history: `from` not after `to`; the maximum span is a D-43 value and is not set, so none is enforced yet and the code says so.
6. Page size default 20, maximum 100 (API-05, as written).

## Out of scope
Rate limiting, /metrics, size and time bounds, /health artefact check (4.2); evaluation endpoint and authentication (4.3, so nothing here is safe to expose yet: it listens on localhost only, as now); explanation job endpoints (Wave 5); the scoring task that writes predictions (Wave 3.4).
