# Task brief: Wave 6, the dashboard (8 December 2026). Not built: waiting for the values and approvals below

## What it is
A Streamlit client of the API only (UX-01). Three waves from the plan: 6.1 client and prediction card; 6.2 explanation and evaluation views; 6.3 packaging and study readiness.

## Requirements served
| Wave | Requirement | Acceptance reference | What |
|---|---|---|---|
| 6.1 | UX-01 | UX-01 check | No database connection, no import of `earnings` code. A search finds none |
| 6.1 | UX-02, ER-01 to ER-14 | one test per state | One client module: timeout, and each failure mapped to the Section 12 message; no stack trace shown. Tested against a stubbed API |
| 6.1 | UX-05, UX-06, SCR-01, SCR-02, SCR-03 | UX checks | Ticker input with validation; prediction card; every API warning shown; T0 and T1 as two labelled cards, T1 saying it is not a forecast; top-three feature chart with a data table |
| 6.1 | UX-12, UX-13 | UX checks | Notes on the card (events used, missing data, left the index); a link to report a wrong output, no account and no personal data |
| 6.2 | UX-03, SCR-04 | UX-03 check | Job states pending, complete, failed; checked at a fixed interval to a limit; job id kept in the session; a failed job shows its stored reason and does not hide the prediction |
| 6.2 | UX-04, UX-09 | UX checks | Beside each claim: its label, reason, the cited sentence and its call date; "partially verified" said at the top; only cited sentences, never a transcript |
| 6.2 | UX-07, SCR-05, SCR-06 | UX-07 check | Evaluation page, baseline table first with intervals, a negative result stated plainly; history table |
| 6.3 | UX-08, UX-11, UX-10 | UX checks | Usage statistics off, no third-party scripts; own Compose service with an exact pin and health check; usability tasks written before any session |

Files (planned): `dashboard/` (new, top level, so it cannot import `earnings`): `client.py`, `app.py`, `views/`; a `dashboard` target in the Dockerfile; a `dashboard` service in `docker-compose.yml`; `requirements-dashboard.txt` and lock; `tests/test_dashboard_*.py` with Streamlit's AppTest and a stubbed API; one stack test against the real API.

## Open values (nothing is filled in with a default). My proposals
| Value | Source | Proposal |
|---|---|---|
| API call timeout | D-39, UX-02 | 10 seconds for a read, 5 seconds for starting a job (the API answers that within 0.5 s) |
| Job check interval and limit | D-39, UX-03 | every 3 seconds, up to 120 seconds, then "check again later" (a job can take over a minute with retries) |
| Does the demo show transcript text beyond the cited sentences | D-39, UX-09 | No |
| Where the "report a wrong output" link goes | UX-13 | needs your choice (a mailbox you control, or a GitHub issues page); it must ask for no personal data |
| Token for the dashboard | SV-16, C-80 | The dashboard reads `API_TOKEN` from its own environment. C-80 builds in no lifetime: you state the lifetime each time a token is issued. Tell me the lifetime for the dev token |

## Conflict found: the excerpt limit (decision for John)
Option A of C-83 set `quote_limit_chars = 0` for the transcript source in the source register. I meant it as a limit on committed fixtures. But SR-11 and UX-04 use the same register column as the limit on sentences shown to users. With 0, the dashboard may show no cited sentence at all, which empties UX-04. C-83 left the displayed limit undecided, and the one column cannot hold two numbers. Options:
1. **Recommended:** keep 0 for fixtures and add a second column, `display_limit_chars`, with your number. Provisional proposal: 300 characters (one long sentence), applying to the local dashboard only, never to a public demo until D-18 (licence of the transcript text) is answered.
2. Show only a link to the sentence, not its text, until D-18 is answered. Safest, but UX-04 would be unmet.
3. Raise the single limit above 0, which also lets real transcript text into fixtures. Not recommended.
This changes the register schema and SR-11's meaning, so it needs your approval.

## Approvals needed (change control)
- **Streamlit 1.67.0** moves from `requirements-pending.txt` to the runtime list with a lock file (UX-11, D-28): a new dependency and a new container image.
- A new Compose service on `127.0.0.1` only, with no database credentials and no provider key.
- The register change above.

## Known gaps I will report, not hide
- SCR-06 calibration plot and global SHAP (FR-10, TR-05, FR-26): the stored report has no rows for them (Wave 4.3 brief), so the evaluation page cannot show them. The endpoint would need them first.
- SCR-07 sector comparison: sector features are not built. Out of scope.
- No model is promoted (D-09). The dashboard can only show a stored prediction when one exists; the stack tests use SYNTHETIC predictions, labelled as such.
- The user study (UX-10 sessions) waits for ethics approval (D-16): NEEDS PERSON.
