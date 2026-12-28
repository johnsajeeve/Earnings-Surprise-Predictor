# Task brief: Wave 7.2, security and supply chain (8 December 2026). Not built: waiting for the approvals and values below

## What it is
Plan step: OWASP API checklist signed off (SP-02); dependency vulnerability scan blocks high findings (EQ-08); no secrets, data or model artefacts in the public repository (DP-10). Wave 7.2 also lists SP-01 to SP-06, DP-06, API-06 and API-07.

## State of each requirement now (read from the test matrix and the code today)
| Requirement | Acceptance check | State | What 7.2 would add |
|---|---|---|---|
| SP-01 | SP-01-AC1 | real, passing (pickle refused) | Nothing |
| SP-02 | SP-02-AC1 sign-off | placeholder, NEEDS PERSON. A first pass exists: `audits/evidence/owasp-api-first-pass-2026-12-03.md`, written by me | **You or a reviewer sign it.** I update the pass for the changes since 3 December (job endpoints, dashboard, redelivery) |
| SP-03 | SP-03-AC1 | placeholder, but `test_every_one_of_the_twenty_planted_cases_is_stopped` (20 planted cases) already exists under AG-17-AC1 | Mark that test for SP-03-AC1 after re-reading it against the check text; delete the placeholder |
| SP-04 | SP-04-AC1 register entry for the provider | placeholder, NEEDS PERSON | Your licence judgement (C-81 list); then one register entry with the terms and the date checked. Until then real explanation jobs fail "provider not approved" |
| SP-05 | AC1 log schema (real); AC2 "retention job runs" | AC2 placeholder | **Needs a value and a design from you** (below) |
| SP-06 | AC1 scanner passes (real in CI); AC2 "a planted key fails the job" | AC2 placeholder; **the scan is red on DR-70** | A test that plants a synthetic key and shows the scanner fails. DR-70 is yours |
| EQ-08 | EQ-08-AC1 scan job on every pull request | real. The job (`pip-audit`) fails on any known vulnerability, not only high ones | Optional: state in the CI file that all severities block (stricter than "high") |
| DP-06 | AC1 secret scan; AC2 image history has no secret value | both placeholders | A host-run script that reads `docker history` and `docker inspect` of the four images and fails if any value from `.env` appears; a CI step for the same |
| DP-10 | DP-10-AC1 | real, passing (no private file tracked) | Nothing |
| API-06, API-07 | | real, passing | Nothing |

Out of scope: TLS (Cloud, 7.4), any new endpoint, any change to authentication.

## Open values and decisions (nothing is filled in with a default)
1. **SP-05 retention period.** The requirement says "proposed at 30 days". It is not approved, so I will not build on it. Also: request logs go to the container's output, kept by Docker with no time limit, so "a retention job" has nothing to delete. Options: (a) write request logs to a file in a named volume with a daily rotation that keeps 30 days (new file handler and volume; small), (b) set Docker's log size limit in Compose (rotation by size, not time: does not meet "after a set period"), (c) record that nothing persistent is kept and ask to reword SP-05-AC2 (a requirement change, yours). **I recommend (a) with 30 days.** Tell me the number.
2. **DR-70** (the one `.gitleaksignore` line, or a history rewrite). It keeps the secret scan red, and SP-06-AC1 and DP-06-AC1 cannot pass while it does.
3. **SP-04**: your judgement on sending transcript excerpts to the provider (C-81), the $5 prepayment and cap.
4. **SP-02 reviewer.** The requirement says "signed off before release". It does not say who. The same reviewer as D-09 would do.

## Proposals (approve or change)
1. Write the host-run image check as `scripts/check_image_secrets.py` (standard library only; reads `.env`, never prints a value) and add its step to the CI stack job. It needs the images built, as that job does.
2. SP-06-AC2: a test that writes a synthetic key to a temporary directory and runs the pinned scanner against it (the same Docker image CI uses), expecting a non-zero exit. Needs Docker, so it runs on the host like the fault test and is skipped (NEEDS ENVIRONMENT) in a standard run.
3. Re-mark the 20-case test for SP-03-AC1 (as in the audit fixes A1).
4. Refresh the OWASP first pass and put the three tests and scripts it cites in it. Not a sign-off.

## Files to change
New `scripts/check_image_secrets.py`, a test for it and for the planted key; `tests/test_verify.py` marker; `tests/test_req_project_wide.py` and `tests/test_req_deployment_and_operations.py` placeholders replaced; `.github/workflows/ci.yml` (one step; a CI change needs your approval); the OWASP file; if you choose (a) for SP-05: `src/earnings/api/` logging setup and a compose volume, plus a migration-free retention check.

## Risks
- The image check reads `.env` values; it must never print or store one.
- A CI change cannot be tested until it runs on GitHub.
- Wave 7.2 cannot reach PASS without your acts: the OWASP sign-off, DR-70 and SP-04.
