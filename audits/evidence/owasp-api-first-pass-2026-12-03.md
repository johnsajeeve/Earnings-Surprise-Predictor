# OWASP API Security Top 10: first pass (Wave 4.3, 3 December 2026)

Project-Wide SP-02 asks for a pre-release review covering at least five items, signed off before release. **This is a first pass written by Claude, who built the API. It is not the sign-off.** A reviewer signs the checklist before release (Week 15).

Each line states what was checked and how. "Gap" means not done; it is not hidden.

## The five items SP-02 names

| Item | What is in place | Evidence | Gaps |
|---|---|---|---|
| API1 Broken object-level authorisation | One owner, no user table, no per-user objects (Product NG4). Every object is readable by the one token holder by design | `src/earnings/api/auth.py`; SV-15 text | None for the single-owner design. Must be redone if accounts are ever added |
| API2 Broken authentication | HS256 fixed on the server; "none", other algorithms, altered, expired, no-expiry and wrong-subject tokens refused; secret of at least 32 bytes from the environment; no usable secret means every protected request is refused (503); no login endpoint; token and secret not logged | `tests/test_api_auth.py` (8 tests, 9 planted faults caught); live check: 401 without a token, 200 with one, token absent from the API log | No revocation except changing the secret; no maximum lifetime (the owner states it each time, C-80); the rate limit lets requests through when Redis is down (C-79) |
| API4 Unrestricted resource consumption | 60 requests a minute per client (Redis), checked before the token; body over 1 KiB refused; page size at most 100; history span at most 10 years; the API role's statement timeout is 10 s | `tests/test_api_ratelimit.py`, `tests/test_api_operability.py`; `src/earnings/migrate.py` | Latency under load not measured (SV-09, needs promoted models); the client is keyed by address, so clients behind one proxy share a limit |
| API8 Security misconfiguration | Ports of the API, database and Redis bound to 127.0.0.1; no cross-origin access granted; the specification and documentation pages need the token; errors carry code, message and request id only, no stack trace; /health returns no secret | `docker-compose.yml`; `tests/test_api_operability.py`, `tests/test_health_unit.py`, `tests/test_api_auth.py` | No TLS (local only; needed before any exposure); no security response headers set |
| API10 Unsafe consumption of APIs | The API makes no outbound call (SV-01, tested by a static check). Ingestion clients: the SEC contact string is sent only to sec.gov hosts; raw responses are stored with their hash | `tests/test_api_predictions.py` (static check); ingestion tests | The ingestion clients' handling of hostile responses was not reviewed in this pass |

## The other five, briefly
- API3 property-level: responses are built from fixed schemas (`schemas.py`); no input changes stored data. API5 function-level: one role, no admin functions. API6 sensitive business flows: none. API7 server-side request forgery: no input is used as a URL. API9 inventory: one version (`/v1`), the specification is generated from the code.

## Before release
A reviewer reads this file, checks the gaps, and signs it (SP-02-AC1). TLS and the gaps above are decided then.

## Refresh, 8 December 2026 (Wave 7.2). Still not the sign-off
Written by Claude, who built the API. Changes since 3 December and what they mean for the five items:
- **New endpoints** (Wave 5.4): `POST /v1/predictions/{ticker}/explanation/jobs`, `GET /v1/predictions/{ticker}/explanation`, `GET /v1/jobs/{job_id}`. All need the token (API-06, tested for every path but /health). Job ids are numeric and any token holder can read any job: acceptable for one owner (API1, Product NG4).
- **API4, resource consumption.** The one costly action is starting an explanation job. It is limited three ways: the 60 requests a minute limit; one job per prediction, prompt version and model version (asking again returns the same job, `tests/test_api_explanation.py`); and the worker's monthly spend cap of $10 with an alert at $8 (`src/earnings/explain_agent.py`, `tests/test_explain_agent.py`). The API makes no call to the provider.
- **API10, unsafe consumption.** Still no outbound call from the API. The worker's one provider call goes over HTTPS with a 30 second timeout, three retries, and treats the reply as data: every claim is checked against retrieved sentences and shown as plain text (`src/earnings/verify.py`; 20 planted cases stopped, `tests/test_verify.py`).
- **API8, misconfiguration.** The dashboard (Wave 6) is a client of the API, bound to 127.0.0.1, holds no database credentials; usage statistics are off and the page loads only its own scripts (`tests/test_dashboard_stack.py`). No image holds a value of `.env` (`scripts/check_image_secrets.py`, run 8 December: 6 images, none). The secret scanner is shown to fail on a planted key (`scripts/check_secret_scanner.py`).
- **Request logs** (SP-05): a file with only the five allowed fields, rolled at midnight UTC and kept 30 days (decision C-86, `tests/test_security_packaging.py`).
- **Resilience** (Wave 7.1) is not an OWASP item but shows that a killed worker or a Redis outage loses no row (`audits/evidence/wave-7.1.md`).

Gaps that remain, for the reviewer: no TLS (ports stay on 127.0.0.1 until the optional cloud wave); the dashboard token has no lifetime decided (needs John); the secret scan is red on DR-70 (needs John); SP-04, the provider register entry, is not recorded, so real explanation jobs fail "provider not approved". No human has signed this checklist (SP-02-AC1 stays NEEDS PERSON).
