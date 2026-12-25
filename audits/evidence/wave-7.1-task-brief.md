# Task brief: Wave 7.1, resilience (8 December 2026). Not built: waiting for the approvals below

## What it is
Plan step: three scripted fault-injection tests (worker killed, database restarted, Redis unavailable), each ending with no duplicate or missing rows; every task run twice; the remaining migrations (D-38) checked against Product Section 11.

## Requirements served
| Requirement | Acceptance reference | Status now | What 7.1 adds |
|---|---|---|---|
| EQ-06 | EQ-06-AC1 "Three scripted tests pass" | placeholder (NOT IMPLEMENTED) | The three scripted tests |
| IG-01 | IG-01-AC1, IG-01-AC2 | both real, passing (in-process kill) | Nothing new; the worker-kill test below is the live version of AC2 |
| EQ-07 | EQ-07-AC1 | real, passing (every registered task has a run-twice test) | Re-run on the final task list; no new work expected |
| IG-06 | IG-06-AC1 | real, passing | Nothing new |
| DB-17 | DB-17-AC1 "Section 11 matches the migrated schema" | placeholder (BLOCKED on D-38) | D-38 was decided in C-75, so it is unblocked. The test is written |

Out of scope: any new feature, sector tables (switched off, C-29), the load test (7.3), cloud (7.4).

## Open values
None cited by these requirements (`audits/pending_values.md` lists only DB-17 -> D-38, now closed by C-75). Nothing is filled in with a default.

## Proposals (need your approval, because they add a script, a test-only task and a second container stack)
1. **Run the faults on a separate Compose project, not your running stack.** `docker compose -p earnings-fault ...` with its own network and volumes and no published ports, synthetic data only. Reason: restarting the database and killing the worker on your live stack would interrupt your work and could hurt data. It is removed at the end. Cost: a second set of containers (Postgres, Valkey, one worker, no FinBERT) for a few minutes; the api image is reused.
2. **Where the tests live.** The tests must control Docker, so they cannot run inside the `api` test container. A host script `scripts/fault_injection.py` (standard library only) drives them; `tests/test_fault_injection.py` holds the three tests marked `EQ-06-AC1`, and they run only when `FAULT_INJECTION=1` is set on the host (otherwise skipped, reported NOT TESTED, never PASS). The PASS evidence is the script's output, saved in `audits/evidence/wave-7.1.md`.
3. **A test-only probe task.** To kill a worker mid-task I need a task that takes a few seconds. The real tasks call the SEC, Yahoo or a model. I propose a task defined only in `tests/fault_tasks.py` (mounted into the fault stack's worker, never in `src/`), built on the project's real task base (`acks_late`, `reject_on_worker_lost`, DB-13 writes), that writes N rows idempotently. It tests the framework the real tasks rely on. It does not prove each real task survives a kill; their run-twice tests (EQ-07) and the in-process kill test (IG-01-AC2) cover those.
4. **The three scenarios and the pass rule.** Each queues the probe task for 20 units, injects the fault part-way, lets the stack recover, then compares with a clean run: row count equal, no duplicate key, table hash equal. (a) `docker kill` the worker, start it again, (b) `docker restart` the database, (c) stop Valkey, start it again. Recovery time limit per scenario: **60 seconds** (my proposal; the requirement gives none).
5. **DB-17 test.** Reads Product Section 11, and for every entity that names a table (for example "Table `prediction`") compares its key-field names with the migrated columns; entities with no table named are listed as "not built" in the test output. A mismatch fails the test; the document is corrected only with your approval, never to fit the code.
6. Files to change: new `scripts/fault_injection.py`, `tests/fault_tasks.py`, `tests/test_fault_injection.py`; replace the DB-17 placeholder in `tests/test_req_database.py` and the EQ-06 placeholder in `tests/test_req_project_wide.py`; ledger, logbook, evidence file; generated files rebuilt.

## Risks and assumptions
- Docker Desktop on this machine was unresponsive once before; a second stack adds load. I will run the scenarios one at a time and stop on the first failure.
- A scenario that fails is reported as FAIL with the output, not retried until it passes.
- Celery's Redis transport can redeliver a task after the visibility timeout (4 hours, IG-04). A killed worker with `reject_on_worker_lost` returns the task at once; the test checks that this is what happens, which I have not yet measured.
- If the DB-17 comparison finds a mismatch between Section 11 and the schema, that is a drift report to you, not an auto-fix.

## Decisions I need from you
- Approve proposals 1 to 4 (separate project, host script with env gate, test-only probe task, the 60-second limit), or change them.
- Approve proposal 5 (how DB-17 compares).
