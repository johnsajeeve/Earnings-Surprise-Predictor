# Task brief: Wave 4.2, operability, the parts with no open value (3 December 2026)

Entry gate as for Wave 4.1 (DR-69): P3 is not passed. Built on synthetic predictions. No real prediction exists, so nothing here has served one.

## Built
| Requirement | What |
|---|---|
| SV-08, ER-13, MD-23-AC1 | `api/artefacts.py`: at start-up, in /health and before serving, the SHA-256 of the model file of every model behind a stored prediction is checked against its record. A mismatch or missing file: error-level log line naming the artefact, /health 503 with `artefact: failed`, prediction endpoints 503 with the Section 12 message |
| SV-12, PL-03, NFR-03 (DR-59, deferred here) | /health also gives the latest transcript date per ticker, the latest run of each job and the dead letters of the last day. Ingestion status never changes the HTTP status; the artefact check does. No secret in the body (tested) |
| SV-11, NFR-12 | `/metrics` in the Prometheus text format, written without a new package: request counts, latency histogram, error counts, labelled by route template, never by ticker |
| SV-13 | A request body above 1 KiB is refused with 413 in the error shape (no endpoint takes a body); no cross-origin access is granted (no CORS headers; pre-flight refused); page size capped at 100 (4.1); query time is the API role's 10-second statement timeout (already set) |

Tests: `tests/test_api_operability.py` and changes to `tests/test_health_unit.py`, `tests/test_api_predictions.py`. 7 planted faults, 1 survived (the log level), test tightened, all caught.

## Not built, and why
- **SV-10 rate limit and the SV-05 maximum date span:** both are D-43 values that are not approved. A pending value is never filled with a default.
- **SV-09 latency:** must be measured with a load test on real stored predictions; there are none until the test read, registration and scoring.
- **Deferrals per source (IG-07) in /health:** not stored as such today; the dead-letter count stands in, and this is a gap.

## Readings of mine
1. The body limit of 1 KiB is my choice, on the ground that no endpoint takes a body. It is not a D-43 value.
2. "No stored prediction yet" reports `artefact: none` and does not fail /health.
3. The latest transcript date is given per ticker held today.
