# Wave 7.2 evidence: security and supply chain (8 December 2026)

Status: PARTIAL. Written by Claude, not independently audited. Brief: [wave-7.2-task-brief.md](wave-7.2-task-brief.md). Decision C-86.

## Built and the result
| Requirement | What | Result |
|---|---|---|
| SP-05-AC2 | Request log also written to `/logs/requests.log` (named volume, owner `app`), rolled at midnight UTC, 30 daily files kept (`middleware.add_file_handler`; compose volume; Dockerfile `chown`). Test plants 35 old daily files, rolls over, and finds 30 left and the oldest gone | PASS (`tests/test_security_packaging.py`). Live stack: file written, five allowed fields only |
| SP-06-AC2 | `scripts/check_secret_scanner.py`: plants a token made up at run time and runs the pinned gitleaks image on it: exit 1; on an empty folder: exit 0. A CI step runs it | PASS on the host, 8 December. The test is skipped (NEEDS ENVIRONMENT) unless `DOCKER_CHECKS=1` on a host with Docker. The CI step has not run on GitHub yet |
| DP-06-AC2 | `scripts/check_image_secrets.py`: values of `.env` settings named PASSWORD, SECRET, TOKEN or KEY (8 or more characters) searched in `docker history` and `docker inspect` of every image of the compose file; never prints a value. A CI step runs it | PASS on the host: 7 secret values, 6 images, none found. Positive control: a string known to be in the history was found. Same skip rule. CI step not run on GitHub yet |
| SP-03-AC1 | The existing 20-case test (`test_every_one_of_the_twenty_planted_cases_is_stopped`) now also names SP-03-AC1 | PASS. Limit: it simulates a model that obeys each planted instruction and shows the verifier stops the result; it does not call a real model |
| SP-02 | OWASP first pass refreshed (`owasp-api-first-pass-2026-12-03.md`, section "Refresh, 8 December 2026") | Not a sign-off. NEEDS PERSON |
| EQ-08 | A comment in `ci.yml` that pip-audit blocks on any severity | No behaviour change |

## Not done, and why
- DR-70 (secret scan red), SP-04 (provider register entry), the SP-02 sign-off: John's acts.
- DP-06-AC1 (secret scan passes): depends on DR-70.
- The CI changes (two steps) are untested until they run on GitHub.
- The SP-05 period of 30 days is read from the requirement's "proposed at 30 days" and my recommendation; John to confirm.
