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
