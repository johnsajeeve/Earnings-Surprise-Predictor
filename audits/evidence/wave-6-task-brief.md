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

## Wave 6.2 readings (8 December 2026, added before the build; to confirm or change)
No new open value: the timeout, polling and display limit were approved by C-84.
1. **Polling.** One API call each 3 seconds while the job is pending or running, for at most 120 seconds; after that no automatic call, a "Check now" button, and the words "This is taking longer than expected. Check again later." The job id and the last answer stay in the session, and looking the ticker up again finds the stored job through the API.
2. **Display limit.** A cited sentence longer than 300 characters (`display_limit_chars`, C-84) is shown clipped to 300 with the words "(shortened)". The stored sentence is not changed. A test ties the dashboard's constant to the source register.
3. **Failed job.** Shows "Explanation could not be generated." and the stored reason as plain text; the prediction above it stays. A job that failed for lack of evidence shows the API's no-evidence message.
4. **Evaluation page.** One table per prediction point, baselines first (majority, previous class, consensus-revision with its stated reason), then the tabular-only model, then the full model in the same format and size. Every cell is the value with its 95% interval. Under it, a plain-words statement from the stored `headline:<metric>:full_minus_tabular` row: if the interval is entirely on the worse side the full model is said to be worse; entirely on the better side, better; if it contains 0, no clear difference. Brier is lower-is-better; the other metrics higher-is-better.
3. **History page.** Date, class, confidence, realised outcome ("Pending." until known), page controls. The "realised sector score" column of SCR-05 is left out because sector features are not built.
5. **Navigation.** A sidebar choice of Prediction, History and Evaluation; the ticker box stays on the first two.
## Not buildable in 6.2 (stated on the page and in the report)
Calibration plot, global SHAP and the label definition text of SCR-06 are not in the stored report rows, so the evaluation page names them as unavailable instead of drawing them. UX-09-AC1's page test covers the cited-sentence limit; a full transcript is never requested because no endpoint serves one.


## Wave 6.3 readings (8 December 2026)
- UX-08: Streamlit's default for usage statistics is on in the installed version (1.67.0), checked with `streamlit config show`, not assumed. It is switched off by an environment variable in the dashboard image and in the Compose service. Test: both, and the resolved value. Page source: no script tag, `components.html` or `unsafe_allow_html` in the dashboard code; the served page's scripts are all relative.
- UX-11: the service, pin, lock file and health check were built in 6.1 under the approval of C-84. 6.3 adds the check: the README command, the pin, Streamlit absent from the pending list, the live health answer.
- UX-10: task script for J1 and J2 in `docs/usability-tasks.md`, dated 8 December 2026, with the success rule and the counter-metric from the requirement. Nothing is recruited. The wording of the two prompts is mine and is for John to read. Ethics (D-16, ET-01) is still open, and the test cannot show that approval.
- No new open value. Out of scope: any session, any recruitment, Cloud Run.
- Test support: `dashboard` added to the no-proxy host list in `tests/conftest.py` so the live check can reach the service.
