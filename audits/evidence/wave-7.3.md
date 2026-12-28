# Wave 7.3 evidence: operations and performance (9 December 2026)

Status: PARTIAL. Written by Claude, not independently audited. Brief: [wave-7.3-task-brief.md](wave-7.3-task-brief.md). Decision C-87. Raw records are in [wave-7.3/](wave-7.3/). All runs were on a scratch copy of the stack (`earnings-ops`, `earnings-rb`, `earnings-clean`), never the running one. The machine: 6 logical CPUs, 9.7 GB for WSL.

## Built and the result
| Requirement | What | Result |
|---|---|---|
| DP-02-AC2 | `scripts/measure_memory.py` samples `docker stats` and turns the peaks into limits; `mem_limit` set on all six stack services | PASS (the table follows the rule and matches `docker-compose.yml`, tested). Total 3,584 MiB of the 8,192 MiB ceiling |
| DP-02-AC1 | `scripts/ops_pipeline_run.sh` with the limits on: re-score 60 transcripts (28,131 sentences), count linguistic features, re-mark roles, store features, 100 concurrent requests, 30 dashboard page loads | Exit code 0, no out-of-memory kill, every peak under its limit (39 min). **PARTIAL: a sample, not the full corpus** |
| DP-03-AC1 | Package check and size record of the API image | No model package among 62. 877 MB, up 20 MB from the 857 MB recorded in Wave 2.1; cause not found. New baseline recorded |
| DP-04-AC1 | `scripts/db_backup.py dump` and `restore` | 675 MB dump restored into a scratch database in 136 s; 26 tables, 2,085,044 rows, no difference |
| DP-05-AC1, DO-04-AC1 | `docs/runbook.md`, `scripts/run_step.py`, `scripts/ops_runbook_run.sh` | Nine steps run once each, all ok. Rollback 316.9 s of 600 s |
| DP-01-AC2, DO-01-AC1 | Fresh clone, README command, `/health` 200 | 30.2 s. Warm Docker cache, non-default ports, run by me |
| DP-09-AC1 | SP-05-AC1 test re-marked; worker log format puts the task id on every line | PASS for the schema test and the task id test |
| EQ-05-AC1, NFR-01-AC1 | `scripts/load_test.py`: 100 concurrent requests, one client address each, SYNTHETIC predictions | 6 runs after the fix, all 200, p95 307 to 438 ms. One client address: 60 x 200 and 40 x 429 |

## Measured peaks (MiB, docker stats, highest over all runs without limits)
| Service | Peak | Limit | Where the peak came from |
|---|---|---|---|
| db | 1,257.5 | 1,664 | feature stage (linguistic count) |
| worker | 928.4 | 1,280 | FinBERT scoring, one-off container |
| dashboard | 184.9 | 256 | 30 page loads with Streamlit's AppTest (idle: 72) |
| api | 88.0 | 128 | feature stage; 83 to 138 during load tests |
| migrate | 48.8 | 128 | cgroup `memory.peak`, the step ends in under one sample interval |
| redis | 12.8 | 128 | |

FinBERT scored 31.6 sentences a second on this CPU (60 transcripts, 889 s). The whole corpus is 1,675,517 sentences: about 14.7 hours. Not run.

## Defects the work found
1. **API failed under 100 concurrent requests.** 75 to 80 requests answered 503 after 10 s and p95 was about 20 s. Cause: each route took a pooled connection (pool of 10, decision C-44) in a dependency, then needed a worker thread to run, and FastAPI builds the response in another worker thread. With 40 threads all waiting for a connection, the connection holders could not get a thread to finish, and the wait ended at the pool timeout. Fix: connections are taken on first use inside the route's thread and given back there (`src/earnings/api/connection.py`, `released` in `routes.py`). Tested at unit level (checked-out connections) and by the load test. First attempts that only moved the release did not fix it: the final fix is the second part.
2. **Worker log lines had no task id** for lines written by ordinary loggers inside tasks (DP-09). Fixed in `celery_app.py`.
3. **The `api` service limit (128 MiB) killed pytest** when the suite ran in that service. Tests now run in `tests` and `tests-worker` (profile-only services).
4. **A token in an evidence file.** gitleaks flagged a one-hour JWT in a command line recorded in a result file. It was removed before the commit was pushed (the commit was amended; it never left this machine).

## Not done, and why
- The full 100-company run finished on 27 Dec 2026 (4.3 h, resumed after restarts): `scripts/ops_pipeline_run.sh`, exit code 0, no out-of-memory kill, peaks in MiB: api 91.7, dashboard 143.9, db 1016.0, redis 20.7, worker 735.4, worker (run) 1214.5 ([memory-full-run.json](wave-7.3/memory-full-run.json)). Each peak is under the stored limit, and the rule (peak x 1.25, up to the next 128 MiB) gives no new limit. The scratch stack was removed afterwards, so the sentence counts cannot be re-read. The load test on that data answered 100 of 100 with status 200, p95 752.2 ms against the 500 ms target ([load-test-spread-limited-full.json](wave-7.3/load-test-spread-limited-full.json)): that is a miss on NFR-01 on this laptop and is reported as such.
- The independent DO-01 run: someone other than me must do it.
- A cold-cache clean build time: not measured.
- Load test on real predictions and on a deployed (cloud) environment: no promoted model (D-09), no cloud (7.4).
- The dashboard was driven with Streamlit's test harness, not a browser, so its peak with a real browser session may be higher.
- The CI changes (service names `tests` and `tests-worker`) have not run on GitHub yet.
- The SP-05 retention number (30 days) is still for John to confirm.
