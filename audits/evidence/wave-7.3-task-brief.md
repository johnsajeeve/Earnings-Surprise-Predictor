# Task brief: Wave 7.3, operations and performance (9 December 2026). Not built: waiting for the approvals and values below

## What it is
Plan step: memory limits so the stack with FinBERT fits the machine (DP-02); named volumes (DP-04); a runbook with each step run once and the rollback timed (DP-05, DO-04); a load test of 100 concurrent cached requests (EQ-05); the README start tested in a timed clean run (DO-01).

## State now (read from the test matrix and the compose file on 9 December)
| Requirement | Check | State | What 7.3 adds |
|---|---|---|---|
| DP-01 | AC1 README command and /health 200 | real, passing | AC2 a timed clean run, recorded |
| DP-02 | AC1 100-company pipeline, no out-of-memory kill; AC2 peak memory table | both placeholders (NEEDS MEASUREMENT). No service has a memory limit in `docker-compose.yml` | Measure each service's peak, then set limits |
| DP-03 | AC1 API image has no model package, under a recorded size | placeholder | A check of the image's package list and a size recorded now |
| DP-04 | AC1 restore record, counts match | placeholder. Named volumes exist (`pgdata`, `data`, `request_logs`); no dump or restore command exists | A dump command (to a git-ignored folder) and one restore into a scratch database |
| DP-05, DO-04 | AC1 each runbook step has a dated run record | placeholders. No runbook file exists | `docs/runbook.md` and a dated run record for each step |
| DP-09 | AC1 log schema test | placeholder, but SP-05-AC1 (the log holds only the allowed fields) is a real passing test | Re-mark it after reading it against DP-09's text; check that worker log lines carry the task id |
| EQ-05, NFR-01 | AC1 load test report; p95 under 500 ms | placeholders (NEEDS MEASUREMENT) | A load test and its report |
| DO-01 | AC1 timed run recorded | placeholder | A timed run (mine); the independent run is yours to arrange |

Out of scope: the optional cloud (7.4); any alerting (DP-09 says none in this version); paid monitoring.

## Open values and decisions (nothing is filled in with a default)
1. **Memory limit rule (DP-02).** The requirement says limits must fit 9 GB for the whole stack, measured. I propose: limit = measured peak x 1.25, rounded up to the next 128 MB, and the sum must stay under 8 GB (leaves 1 GB for WSL). The 1.25 and the 8 GB are mine. Approve or give numbers.
2. **The 100-company run (DP-02-AC1).** To measure peak memory honestly I must run the pipeline for the 100-company subset from the stored raw data (DV-08 rebuild: features and FinBERT scoring). FinBERT speed on your CPU is unmeasured (C-18) and could take hours and use the machine heavily. Options: (a) run the whole thing in the background now and record the time, (b) run one stage on 10 companies and say plainly the table covers that sample only (DP-02-AC2 would then be PARTIAL). **I recommend (a), started when you are not using the machine.**
3. **Load test target.** "Deployed environment" is the local Compose stack, with **synthetic** predictions in a scratch stack, because no model is promoted (D-09) and real predictions cannot be served. The report will say so. Approve.
4. **What "rollback" means (DO-04).** I propose: check out the previous commit, rebuild and start, then `/health` answers 200, timed against the 10 minutes. Approve or define.
5. **DO-01 independent run.** I can time a clean checkout myself, but the requirement prefers someone else. Tell me who, or accept mine as the first record.

## Proposals (approve or change)
1. `docs/runbook.md` and `audits/evidence/wave-7.3-runbook-runs.md`: every step run once on a throwaway Compose project, never your running stack, each with date, command, result and seconds. Includes: start, stop, reset, rebuild the database from raw data, restore, re-run one day's ingestion, restart the worker, rollback.
2. `scripts/db_backup.py` (pg_dump to `backups/`, git-ignored; restore to a scratch database; compare row counts of every table). Standard library plus `docker exec`; no new dependency.
3. `scripts/load_test.py`: 100 concurrent GETs of one cached prediction endpoint with the standard library (threads), p50/p95/max, request count, errors. No new dependency.
4. `scripts/measure_memory.py`: samples `docker stats` every 5 seconds during the run and writes the peak per service.
5. Compose `mem_limit` per service from the rule in value 1 (a compose change; needs your approval, and a limit set too low would kill a service, so the 100-company run is repeated once with the limits on).
6. Re-mark SP-05-AC1 for DP-09-AC1 after reading both texts.
7. Record the API image size and package check (DP-03-AC1).

## Risks
- Memory limits set wrongly kill a service. I will set them only from a measured peak, and run once with them on.
- The 100-company run may be long and slow the machine. I will not start it without your word.
- The load test on synthetic data shows the API's cached read latency, not the model's.
- Wave 7.3 cannot reach PASS without the independent DO-01 run.
