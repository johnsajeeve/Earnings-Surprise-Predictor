# Wave 7.1 evidence: resilience (8 December 2026)

Status: PARTIAL. Updated later on 8 December 2026: the fix (C-85) is built and the run now passes (section 'After the fix'). Written by Claude, not independently audited. Brief: [wave-7.1-task-brief.md](wave-7.1-task-brief.md).

## What was built
- `scripts/fault_injection.py`: starts a throwaway Compose project `earnings-fault` (own network and volumes, no host ports, no scheduler, the images of the running stack), queues 20 units of a test-only task (`tests/fault_tasks.py`, built on the real `IdempotentTask`), injects one fault 3 seconds in, waits up to 60 seconds after the service is back, and compares rows and a hash with the clean run. The running stack was not touched.
- `tests/test_fault_injection.py`: one test marked EQ-06-AC1 that runs the clean control and the three faults (the matrix guard forbids a passing test beside a failing one under the same check). It runs only with `FAULT_INJECTION=1` on a host with Docker; otherwise they are skipped as NEEDS ENVIRONMENT.
- DB-17-AC1: a real test comparing Product Section 11 with the migrated schema (`tests/test_req_database.py`).

## Result of the fault run (command: `python3 scripts/fault_injection.py all`; raw: `wave-7.1-fault-results.json`)
| Scenario | Rows of 20 | Missing | Recovered in | Result |
|---|---|---|---|---|
| Clean run | 20 | none | 18.3 s | PASS |
| Database restarted (`docker restart db`) | 20 | none | 22.9 s | PASS |
| Worker killed (`docker kill`, SIGKILL) | 12 | units 2 to 9 | not within 60 s | **FAIL** |
| Redis stopped for 10 s | 14 | units 4 to 9 | not within 60 s | **FAIL** |

No scenario produced a duplicate or an unexpected row; the failures are missing rows.

## Cause (read from Redis, not guessed)
Re-ran the worker and Redis scenarios with the stack kept. After the worker kill Redis held 8 messages in `unacked` and none in the queue; after the Redis outage it held 6 in `unacked`. So the tasks are not lost. They were delivered to a consumer that died, and Redis redelivers them only after the visibility timeout, which IG-04 sets to 4 hours. Within that time the stack misses those rows. The worker log in the Redis case shows "Restoring 8 unacknowledged message(s)" while Redis was down, which failed.
Not verified: that the tasks do come back after 4 hours (not waited for).

## What this means for the requirements
- EQ-06-AC1 (three scripted tests pass): **FAIL**. Two of three fail.
- IG-01-AC2 ("killing a worker mid-task and restarting gives the row count of a clean run"): its existing test is an in-process simulation and passes; the live kill does not give a clean row count within 60 seconds. This is drift between a passing test and the real stack; I have not changed the test or the requirement.
- IG-04 sets the long timeout so a running task is not delivered twice. That choice is what delays recovery after a crash. The two goals conflict.

## Options (a change to the worker settings or code needs John's approval, so nothing is changed)
1. Set `worker_prefetch_multiplier = 1` and add a worker start-up step that restores the unacknowledged messages left by dead consumers (they would be run again, which is safe because every task is idempotent, EQ-07). Recommended: keeps IG-04's long timeout for slow tasks and fixes both scenarios. It adds code to `celery_app.py`/`tasks.py` and a test.
2. Shorten the visibility timeout to a few minutes. Simple, but a task longer than that would run twice at once (IG-04 says the longest planned task decides the value; FinBERT scoring is long).
3. Accept and document: after a crash, wait for the timeout. Does not meet EQ-06.

## DB-17-AC1
Compared with the migrated schema (28 Section 11 entities): 23 match exactly, 2 differ, 3 have no table. Differences, reported to John, not fixed:
- Section 11 omits the surrogate keys `ticker_history_id` and `index_membership_id`.
- Section 11 lists `ActualEps`, which has no table.
- `SectorAssignment` and `SectorBenchmark` have no table (switched off, C-29, allowed).
The test is a strict expected failure until John decides whether the document changes.

## Not done
- No fix of the redelivery (needs approval).
- The 4 hour redelivery was not waited for.
- EQ-07 (every task run twice) and IG-06 were not re-run beyond the full test suite.

## After the fix (C-85, John approved option 1)
Built: `worker_prefetch_multiplier = 1` and `src/earnings/redelivery.py`, a consumer step that puts every unacknowledged task back in its queue when the consumer starts and after each reconnection (on a cloned connection: the consumer's own is inside the worker's event loop and a command on it returns nothing). Unit tests: `tests/test_redelivery.py` (3 tests, Redis database 15, never the live queue). A first version took the Celery app and reached the live database 0, because the broker address in the environment overrides an app's own; it was changed to take a connection before any run.
Second run, `python3 scripts/fault_injection.py all` after rebuilding the images:
| Scenario | Rows of 20 | Missing | Recovered in | Result |
|---|---|---|---|---|
| Clean run | 20 | none | 17.7 s | PASS |
| Worker killed | 20 | none | 15.1 s | PASS |
| Database restarted | 20 | none | 12.8 s | PASS |
| Redis stopped for 10 s | 20 | none | 17.7 s | PASS (units 2 and 3 ran twice; no extra row) |
Raw: `wave-7.1-fault-results.json`. Limits: the fix assumes one worker service; a task still running at a reconnection runs a second time (safe because tasks are idempotent). A first run of the same fix failed to start the worker (the consumer's connection returned no answer); that was caught by the run and corrected.
EQ-06 is PARTIAL, not PASS: the fault test is skipped in a standard run. DB-17 is unchanged (waiting on John).
