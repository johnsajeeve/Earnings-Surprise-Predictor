"""Audit findings per requirement, read by generate_traceability.py.

id -> (status, implementation files, test files, evidence)

Status values: PASS, PARTIAL, FAIL, BLOCKED, UNVERIFIED (Deterministic_audit.md Section 8).
Evidence points to two reports:
  - "audit N"        = audits/audit_2026-11-17.md (initial audit), section N.
  - "remediation N"  = audits/remediation_2026-11-17.md (re-verification after fixes), section N.
A requirement with no entry here is reported UNVERIFIED (not assessed). On 29 Nov 2026 the results of
the third independent audit were entered for the data and feature requirements it covered; where it
is lower than an earlier result, it stands. Assessed so far: those the
Docker skeleton touches (17 Nov 2026), and on 28 Nov 2026 the Wave 2.1 requirements and the pipeline
checks, and the Wave 2.2 requirements and AE-01, by Claude and not by an independent agent. Other built requirements are still to be assessed.
"""

ASSESSED = {
    "SC-01": (
        "PARTIAL",
        "docker-compose.yml; src/earnings/celery_app.py; src/earnings/tasks.py; docs/adr/0001-celery-redis-task-queue.md",
        "tests/test_stack_integration.py::test_celery_task_round_trip_through_redis_and_worker",
        "Celery with Redis runs and a task round-trips (19 tests pass, remediation 5). ADR 0001 is Accepted (John, 18 Nov 2026, decision C-22). The acceptance check also requires the deployment diagram to match the ADR, and that has not been checked.",
    ),
    "SC-02": (
        "PASS",
        "requirements-pending.txt (streamlit only; no React); docs/adr/0002-streamlit-frontend.md",
        "none (verified by command)",
        "ADR 0002 is Accepted (John, 18 Nov 2026, decision C-22). Streamlit 1.67.0 is now pinned in requirements-dashboard.txt (moved out of requirements-pending.txt, which test UX-11-AC1 checks) and runs in its own image. A search of code and configuration files outside docs/ found no React reference. Drift: docs/adr/0002-streamlit-frontend.md still says Streamlit is not installed yet. By Claude on 8 December 2026 from tests run that day (680 passed), not independently audited.",
    ),
    "EQ-01": (
        "PARTIAL",
        ".github/workflows/ci.yml; tests/",
        "tests/",
        "Tests run in CI on every pull request; the run for commit 683eb0c passed (read 28 Nov 2026). The test job is a required check on main (read back from GitHub). A planted failing test blocking a merge has not been demonstrated. The whole-repository job is not a required check.",
    ),
    "EQ-02": (
        "PARTIAL",
        "pyproject.toml; .github/workflows/ci.yml",
        "none",
        "The lint, format and type job runs in CI, is required on main and passed for 683eb0c; the same commands passed on a fresh clone on 27 Nov. A planted style error failing the CI job has not been demonstrated.",
    ),
    "EQ-03": (
        "PARTIAL",
        "GitHub repository settings (not a repository file)",
        "none (verified by GitHub API read-back)",
        "Branch protection was enabled on main on 18 Nov 2026 (decision C-23). Read back: pull request with 1 approving review required, the five CI checks required, force pushes and deletion blocked. Administrators can bypass (enforce_admins false), so a direct push by the owner is not blocked, and as a solo project there is no second reviewer. Before this, main was 'Branch not protected' (HTTP 404, 17 Nov 2026).",
    ),
    "EQ-04": (
        "PASS",
        "requirements.txt; requirements.lock; requirements-worker.txt; requirements-worker.lock; scripts/check_pins.py; Dockerfile; docker-compose.yml",
        "tests/test_req_project_wide.py",
        "A fresh clone of 1878329 built and every service became healthy with one documented command (27 Nov, separate project and ports). check_pins passes on all six requirement files; a planted unpinned line fails it (test). The spaCy model is installed from a release file checked by SHA-256.",
    ),
    "EQ-06": (
        "PARTIAL",
        "scripts/fault_injection.py; tests/fault_tasks.py; tests/fault/compose.fault.yml; src/earnings/redelivery.py; src/earnings/celery_app.py",
        "tests/test_fault_injection.py; tests/test_redelivery.py",
        "After the fix of C-85 the scripted run of 8 December 2026 passes all four cases on a throwaway stack (audits/evidence/wave-7.1.md): clean, worker killed, database restarted and Redis stopped each end with 20 of 20 rows and the clean hash; in the Redis case two tasks ran twice (idempotent, no extra rows). Before the fix the worker and Redis cases failed. PARTIAL because the fault test is skipped unless run with FAULT_INJECTION=1 on a host with Docker, so a standard test run does not repeat it; the redelivery step has its own unit tests. By Claude, not independently audited.",
    ),
    "EQ-07": (
        "UNVERIFIED",
        "src/earnings/tasks.py",
        "none",
        "The only task is a ping with no state. No ingestion task exists to test.",
    ),
    "EQ-08": (
        "PASS",
        ".github/workflows/ci.yml",
        "tests/test_req_project_wide.py",
        "The pip-audit job runs on every pull request, covers both lock files (the CPU build of torch under its release number), is required on main and passed for 683eb0c. It fails on any known vulnerability, so high-severity ones block.",
    ),
    "SP-05": (
        "PASS",
        "src/earnings/api/middleware.py; docker-compose.yml; Dockerfile",
        "tests/test_req_project_wide.py::test_sp_05_ac1_the_request_log_holds_only_the_allowed_fields; tests/test_security_packaging.py",
        "The request log holds only request id, method, path, status and latency (schema test). The file copy rolls at midnight UTC and keeps 30 daily files (test, Wave 7.2); the 30 days were confirmed by John on 11 December 2026 (decision C-88). By Claude, not independently audited.",
    ),
    "SP-06": (
        "PASS",
        ".gitignore; .env.example; .gitleaksignore; .github/workflows/ci.yml",
        "tests/test_req_project_wide.py",
        "The secret scan is a required CI job and passed for 683eb0c. It failed the job on commit b1ff4d9 for two findings, which were false positives on pinned file hashes and are ignored by exact fingerprint (C-68); a planted fake token failed the scan locally on 17 Nov.",
    ),
    "NFR-11": (
        "PASS",
        "src/earnings/api/middleware.py; src/earnings/api/main.py; docker-compose.yml",
        "none (verified by command; automated tests deferred by John's instruction)",
        "Verified by hand on three request kinds: a 200, a 404, and an unhandled exception logged as 500. Each log line has a request id, latency and status, and responses carry an X-Request-ID header (remediation 3.3). Limit: three request kinds were checked, not every one.",
    ),
    "API-01": (
        "PARTIAL",
        "src/earnings/api/main.py",
        "tests/test_api_predictions.py::test_the_specification_is_generated_and_lists_every_endpoint_under_v1",
        "The OpenAPI specification is generated from code and lists every built endpoint (predictions, explanation, jobs, history, universe, evaluation metrics, health). EP-02 (sector endpoint) is not built, so it cannot match all of Section 13. By Claude on 8 December 2026 from tests run that day (680 passed), not independently audited.",
    ),
    "API-02": (
        "PASS",
        "src/earnings/api/main.py",
        "tests/test_api_predictions.py::test_every_error_has_code_message_and_request_id_and_unversioned_paths_are_404; tests/test_api_predictions.py::test_the_specification_is_generated_and_lists_every_endpoint_under_v1",
        "Every built endpoint except /health and /metrics is under /v1, and unversioned paths return 404 (tests pass). By Claude on 8 December 2026 from tests run that day (680 passed), not independently audited.",
    ),
    "API-06": (
        "PASS",
        "none",
        "tests/test_api_auth.py::test_every_path_but_health_refuses_a_request_without_a_token; tests/test_stack_integration.py::test_the_running_api_refuses_a_request_without_a_token_and_health_is_open",
        "JWT is built: every path but /health returns 401 without a valid token, including /metrics; expired, altered and none-algorithm tokens are refused. Live probe on 8 December: /metrics and /v1/evaluation gave 401 without a token. By Claude on 8 December 2026 from tests run that day (680 passed), not independently audited.",
    ),
    "PL-03": (
        "PASS",
        "src/earnings/api/main.py",
        "tests/test_api_operability.py::test_health_lists_the_latest_transcript_date_per_ticker_and_the_ingestion_runs",
        "Health response lists the latest transcript date per ticker and the ingestion runs (test passes). By Claude on 8 December 2026 from tests run that day (680 passed), not independently audited.",
    ),
    "PL-05": (
        "PASS",
        "requirements-pending.txt (alembic listed, not installed)",
        "tests/test_req_product.py::test_pl_05_ac1_migration_history_matches_the_deployed_schema_on",
        "Alembic is installed and 21 versioned migrations exist; the check that migration history matches the deployed schema on a clean database passes. By Claude on 8 December 2026 from tests run that day (680 passed), not independently audited.",
    ),
    "EQ-09": (
        "PARTIAL",
        ".github/workflows/ci.yml",
        "tests/test_tabular.py",
        "audits/evidence/wave-2.3.md, 29 November 2026, by Claude, not independently audited. The third audit rated this FAIL because CI produced no coverage report. CI now reports coverage and holds each feature module to 80%, which answers that reason. Split logic and sector scoring, which the requirement also names, are not built.",
    ),
    "DP-01": (
        "PARTIAL",
        "docker-compose.yml; README.md; scripts/run_step.py",
        "tests/test_stack_integration.py; tests/test_operations.py::test_dp_01_ac2_a_timed_start_from_a_clean_checkout_is_recorded_with_health_200",
        "A fresh clone of the committed state, the README command and /health 200 took 30.2 s on 9 December 2026 (audits/evidence/wave-7.3/runbook-runs.jsonl, step clean-checkout-start). It ran with Docker's layer cache warm and on non-default ports, so a cold-cache time is not measured, and it was run by the builder: the independent clean-machine run (DO-01) is still to be arranged. By Claude, not independently audited.",
    ),
    "DP-02": (
        "PARTIAL",
        "docker-compose.yml; scripts/measure_memory.py; scripts/ops_pipeline_run.sh; ops/compose.ops.yml",
        "tests/test_operations.py",
        "Every stack service has a mem_limit from its measured peak x 1.25 up to 128 MiB, total 3,584 MiB of 8,192 (decision C-87, table in audits/evidence/wave-7.3/memory-table.json). The run with the limits on (9 December 2026, 39 min) ended with exit code 0 and no out-of-memory kill. PARTIAL because the run scored 60 of 3,394 transcripts (28,131 of 1.68 million sentences), not the full 100-company corpus (about 14.7 hours at 31.6 sentences a second, not run), and the dashboard was driven by Streamlit's test harness, not a browser. By Claude, not independently audited.",
    ),
    "DP-03": (
        "PASS",
        "Dockerfile; docker-compose.yml",
        "tests/test_operations.py::test_dp_03_ac1_the_api_image_has_no_model_package_and_is_within_its_recorded_size; tests/test_model_packages.py",
        "Checked 9 December 2026: 62 packages in the API image, none of torch, transformers, spaCy, XGBoost or SHAP. The image is 877 MB, not the 857 MB recorded at Wave 2.1: it grew by 20 MB and I have not found why. The new size is recorded in audits/evidence/wave-7.3/api-image.json and is the baseline from now on (a host check, DOCKER_CHECKS=1, fails if the image is larger). The earlier independent PASS rested on 857 MB. John accepted 877 MB as the baseline on 11 December 2026 (decision C-88). By Claude, not independently audited.",
    ),
    "DP-04": (
        "PASS",
        "scripts/db_backup.py; docker-compose.yml; .gitignore",
        "tests/test_operations.py",
        "A dump of the database (675 MB) restored into a scratch database on 9 December 2026: all 26 tables and 2,085,044 rows matched the counts taken at dump time (audits/evidence/wave-7.3/backup-restore-record.json). Dumps go to backups/, which is git-ignored. Named volumes pgdata, data and request_logs exist. By Claude, not independently audited.",
    ),
    "DP-05": (
        "PASS",
        "docs/runbook.md; scripts/run_step.py; scripts/ops_runbook_run.sh",
        "tests/test_operations.py::test_dp_05_ac1_every_runbook_step_has_a_dated_record_of_a_successful_run",
        "Each runbook step (start, stop, reset, rebuild from stored raw data, dump, restore, re-run ingestion, restart worker, rollback) was run once on a throwaway Compose project on 9 December 2026 and has a dated record that says ok (audits/evidence/wave-7.3/runbook-runs.jsonl). The ingestion step ran the transcript and filing checks once, with no new items. By Claude, not independently audited.",
    ),
    "DP-09": (
        "PASS",
        "src/earnings/api/middleware.py; src/earnings/celery_app.py",
        "tests/test_req_project_wide.py::test_sp_05_ac1_the_request_log_holds_only_the_allowed_fields; tests/test_redelivery.py::test_dp_09_ac1_a_plain_log_line_written_inside_a_task_carries_the_task_id",
        "The request log holds only the allowed fields (test). Worker log lines now carry the task id, also those from plain loggers inside tasks; before 9 December 2026 only Celery's own lines did. Retention is 30 days, confirmed by John on 11 December 2026 (decision C-88). Uptime from /health and no alert channel are by design. By Claude, not independently audited.",
    ),
    "EQ-05": (
        "PARTIAL",
        "scripts/load_test.py; scripts/ops_seed_synthetic.py; src/earnings/api/connection.py; src/earnings/api/routes.py",
        "tests/test_operations.py",
        "100 concurrent requests for one stored prediction, each from its own client address, on the local stack with SYNTHETIC predictions: all 200 in 6 runs, p95 between 307 and 438 ms. 100 requests from one address: 60 served and 40 answered 429 (the rate limit). The first run (before a fix) failed: 75 to 80 of 100 answered 503 and p95 was about 20 s, because routes held pooled connections while every thread waited for one. PARTIAL: synthetic data (no model is promoted), the client shares the container with the server, and no cloud deployment exists. By Claude.",
    ),
    "NFR-01": (
        "PARTIAL",
        "src/earnings/api/routes.py; src/earnings/api/connection.py",
        "tests/test_operations.py::test_eq_05_ac1_100_concurrent_requests_all_succeed_with_p95_under_500_ms",
        "p95 under 500 ms in every recorded load-test run (307 to 438 ms, 100 concurrent requests, synthetic predictions, local stack). Real predictions cannot be served until a model is promoted (D-09), so the figure is for the API's read path only. By Claude.",
    ),
    "DO-01": (
        "PARTIAL",
        "README.md; scripts/ops_runbook_run.sh",
        "tests/test_operations.py::test_dp_01_ac2_a_timed_start_from_a_clean_checkout_is_recorded_with_health_200",
        "A timed clean-checkout start is recorded (30.2 s, warm Docker cache, 9 December 2026). The requirement prefers a run by someone other than the builder: not yet arranged. By Claude.",
    ),
    "DO-04": (
        "PASS",
        "docs/runbook.md; scripts/run_step.py",
        "tests/test_operations.py::test_dp_05_ac1_every_runbook_step_has_a_dated_record_of_a_successful_run",
        "Every step has a dated record. Rollback (previous commit checked out in a separate working copy, images rebuilt, stack started over the same volumes, /health 200) took 316.9 s against the 10 minute limit. The meaning of rollback is in decision C-87. By Claude, not independently audited.",
    ),
    "SR-03": (
        "PARTIAL",
        "src/earnings/demo_bundle.json; src/earnings/licensing.py",
        "tests/test_licensing.py",
        "Wave 7.4, 12 December 2026: the public demo bundle lists five datasets with their source and licence, all of a class that may be deployed, and a personal-use (restricted) source in it fails the check (both acceptance checks have real tests). PARTIAL because no public demo exists yet: what the recorded demo shows is not decided (cited transcript sentences may not be published while D-18 is open), and SR-03 is about the data in that demo. By Claude, not independently audited.",
    ),
    "FE-01": (
        "PARTIAL",
        "src/earnings/sentences.py",
        "tests/test_sentence_models.py",
        "Independent result: PARTIAL. Basis: F13. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-02": (
        "PARTIAL",
        "src/earnings/sentences.py",
        "tests/test_sentence_scores.py",
        "The third audit rated this FAIL. Rule 4 is applied to all calls; disclaimer-like wording, searched widely, still counts in 617 sentences of 458 calls. By Claude, not independently audited.",
    ),
    "FE-03": (
        "PASS",
        "src/earnings/sentences.py; src/earnings/transcripts.py",
        "tests/test_sentence_models.py",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-04": (
        "PARTIAL",
        "src/earnings/linguistic.py; src/earnings/finbert.py",
        "tests/test_linguistic.py",
        "Independent result: PARTIAL. Basis: F13. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-05": (
        "PASS",
        "src/earnings/finbert.py; src/earnings/third_party_register.csv",
        "tests/test_sentence_scores.py; tests/test_finbert_wrapper.py",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-06": (
        "PASS",
        "src/earnings/finbert.py; src/earnings/eda.py",
        "tests/test_eda.py; tests/test_finbert_wrapper.py; tests/test_sentence_models.py",
        "A long sentence is cut and flagged, and the report gives the share: none of 1,203,091 sentences of calls to 2021, and none of all 1,675,517. By Claude, not independently audited.",
    ),
    "FE-07": (
        "PASS",
        "src/earnings/finbert.py",
        "tests/test_sentence_scores.py",
        "Independent result: PASS. Basis: unit. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-09": (
        "PASS",
        "src/earnings/finbert.py",
        "tests/test_finbert_wrapper.py",
        "Independent result: PASS. Basis: on record existence only (speed not re-measured). audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-29": (
        "PASS",
        "src/earnings/features.py; src/earnings/linguistic.py; src/earnings/finbert.py",
        "tests/test_features.py",
        "audits/evidence/wave-2.4.md, 29 Nov 2026: 3,536 real records; a second run changed nothing; a failed event leaves no row and is listed. By Claude, not independently audited.",
    ),
    "FR-16": (
        "PARTIAL",
        "src/earnings/finbert.py; src/earnings/migrations/versions/0012_transcript_sentence.py",
        "tests/test_sentence_scores.py; tests/test_finbert_wrapper.py",
        "Independent result: PARTIAL. Basis: F14. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-08": (
        "PASS",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-10": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py; tests/test_sentence_models.py",
        "Independent result: PARTIAL. Basis: AC2 missing. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-11": (
        "PASS",
        "src/earnings/third_party_register.csv",
        "tests/test_linguistic.py",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-12": (
        "PASS",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py; tests/test_sentence_models.py",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-13": (
        "PASS",
        "src/earnings/linguistic.py",
        "tests/test_sentence_models.py",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-14": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "audits/evidence/audit-fixes-2026-11-29.md, by Claude, not independently audited. The audit year forms are read and all counts made again. Counting of calls scored after this run is outstanding.",
    ),
    "FE-15": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "Independent result: PARTIAL. Basis: arithmetic right, inputs affected by F1 and F2. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424). Since, 30 Nov: speaker rule 2 applied and sentences re-marked; feature records made again. The result stands until a fresh audit.",
    ),
    "FE-16": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "Independent result: PARTIAL. Basis: arithmetic right, inputs affected by F1 and F2. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424). Since, 30 Nov: speaker rule 2 applied and sentences re-marked; feature records made again. The result stands until a fresh audit.",
    ),
    "FE-17": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "Independent result: PARTIAL. Basis: arithmetic right, inputs affected by F1 and F2. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424). Since, 30 Nov: speaker rule 2 applied and sentences re-marked; feature records made again. The result stands until a fresh audit.",
    ),
    "FE-18": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py; tests/test_features.py",
        "audits/evidence/audit-fixes-2026-11-29.md, by Claude, not independently audited. The window is limited to 460 days and a T1 reader exists. The Limited history label belongs to predictions.",
    ),
    "FR-17": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "Independent result: PARTIAL. Basis: F3. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FR-18": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "Independent result: PARTIAL (audits/evidence/independent-audit-third-2026-11-29.md, commit 4bec424). Since then the API serves the 'Limited history' warning (tests/test_api_predictions.py). FR-18-AC3 has no check-level test yet, so the status stands.",
    ),
    "AE-01": (
        "PASS",
        "src/earnings/label.py; src/earnings/events.py; src/earnings/validation.py",
        "tests/test_gaps.py",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "AE-02": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. Basis: by me (see Section 8). audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "AE-03": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "AE-04": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "CE-01": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: unit; no event uses a snapshot. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "CE-02": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: unit; no event uses a snapshot. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "CE-03": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "CE-05": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: no training set. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "DB-06": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: no prediction table. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "DB-09": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: F8. On real data, no same-type near-date duplicates; 121 periods return both reported and derived rows. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424). After the audit the DB-09-AC2 test was fixed to scan the feature modules.",
    ),
    "DB-15": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "DV-01": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: F15. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "DV-02": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: F15. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "DV-03": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "DV-04": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: F15. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "DV-05": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: on date order; price-window half unit only. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "DV-06": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: F15. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "DV-07": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "DV-08": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: EPS and events reproduced. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-26": (
        "PARTIAL",
        "src/earnings/features.py; src/earnings/replay.py",
        "tests/test_features.py",
        "The third audit rated this FAIL. Since then: one planted-later-record test over all 30 columns, and the VL-02 replay on 30 real events with no difference. It asks one passing test per registry entry; there is one test over all entries. By Claude, not independently audited.",
    ),
    "FR-02": (
        "PARTIAL",
        "src/earnings/transcripts.py; src/earnings/linked_releases.csv",
        "tests/test_transcripts.py",
        "The third audit rated this PASS subject to F7. Two announcement dates were a day late and are corrected from a reviewed list; three further close filings it listed were not read, so other late dates are not ruled out. By Claude, not independently audited.",
    ),
    "FR-14": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: unit. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FR-15": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: F1, F2 (44 failed segmentations flagged). audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424). Since, 30 Nov (C-73): speaker rule 2 applied and checked against the source lists (audits/evidence/speaker-rule/README.md); accuracy without lists is not measured and no hand check is done. The result stands until a fresh audit.",
    ),
    "GATE-1": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: on its definition (three dates, or marked incomplete: 166). audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "GATE-2": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: F7, F10, F11. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "GATE-3": (
        "PARTIAL",
        "src/earnings/events.py; src/earnings/reviewed_links.csv",
        "tests/test_events.py; tests/test_universe.py",
        "audits/evidence/audit-fixes-2026-11-29.md, by Claude, not independently audited. The third audit rated this FAIL for events outside membership; they are now left out. Sector peer sets are not built, and membership accuracy rests on one source with one reviewed correction.",
    ),
    "GATE-5": (
        "FAIL",
        "see the audit report",
        "see the audit report",
        "Independent result: FAIL. Basis: no sign-off. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "GS-01": (
        "FAIL",
        "see the audit report",
        "see the audit report",
        "Independent result: FAIL. Basis: no sign-off or reviewer. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "GS-02": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: stale card. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "IG-11": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. Basis: source not reloaded. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "IG-14": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: F7, F9.1. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424). After the audit a loader test for the own-call check was added.",
    ),
    "IG-17": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "IG-18": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: F2; hand sample missing. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424). Since, 30 Nov: a hand-over to a caller now starts the questions; the start moved in 45 calls. The hand sample is still missing. The result stands until a fresh audit.",
    ),
    "IG-19": (
        "FAIL",
        "see the audit report",
        "see the audit report",
        "Independent result: FAIL. Basis: F6. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424). Since, 30 Nov: F6 fixed: a full label build without a freeze record fails (tests/test_thresholds.py, audits/evidence/threshold-freeze.md). AC1 was not re-checked. The result stands until a fresh audit.",
    ),
    "IG-20": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: F10. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "IG-22": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: unit; hand count is synthetic; no sector split. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "LB-01": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: zero variance unit-tested. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "LB-02": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: zero variance unit-tested. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "LB-03": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: flags checked; press-release sample not rechecked. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "LB-04": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: zero variance unit-tested. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "LB-05": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: unit and recompute; split source not externally checked. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "PX-01": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: second-source check not done. My query found 3 jumps above 60% (CPRI, GEN, TRGP), not verified. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "PX-02": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: windows unit-tested; momentum not built. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "PX-03": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: unit. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "SRS-14": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TH-01": (
        "FAIL",
        "see the audit report",
        "see the audit report",
        "Independent result: FAIL. Basis: 2,860/3,241 = 88.2%; departed companies 58.6%. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TH-03": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. Basis: by me (see Section 8). audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TH-08": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. Basis: person. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TH-11": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: zero variance unit-tested. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TH-15": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TX-01": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: TX-02 subject to F7. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TX-02": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: TX-02 subject to F7. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TX-03": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TX-04": (
        "FAIL",
        "see the audit report",
        "see the audit report",
        "Independent result: FAIL. Basis: 2,860/3,241 = 88.2%; departed companies 58.6%. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TX-05": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: unit. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "TX-06": (
        "FAIL",
        "see the audit report",
        "see the audit report",
        "Independent result: FAIL. Basis: F1, F2; 20-call check not done. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424). Since, 30 Nov (C-73): speaker rule 2 applied and checked against the source lists (audits/evidence/speaker-rule/README.md); accuracy without lists is not measured and no hand check is done. The result stands until a fresh audit.",
    ),
    "TX-07": (
        "PARTIAL",
        "see the audit report",
        "see the audit report",
        "Independent result: PARTIAL. Basis: no sector. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "VL-01": (
        "PASS",
        "see the audit report",
        "see the audit report",
        "Independent result: PASS. Basis: unit. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "VL-05": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "VL-07": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "VL-08": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "VL-09": (
        "UNVERIFIED",
        "see the audit report",
        "see the audit report",
        "Independent result: UNVERIFIED. Basis: person. audits/evidence/independent-audit-third-2026-11-29.md (independent agent, commit 4bec424).",
    ),
    "FE-19": (
        "PASS",
        "src/earnings/tabular.py",
        "tests/test_tabular.py",
        "audits/evidence/wave-2.3.md, 29 November 2026, by Claude, not independently audited. The fixture matches; unavailable without a positive earlier revenue; agrees with a separate calculation on real events. Values are not stored yet (Wave 2.4).",
    ),
    "FE-20": (
        "PARTIAL",
        "src/earnings/tabular.py",
        "tests/test_tabular.py",
        "audits/evidence/wave-2.3.md, 29 November 2026, by Claude, not independently audited. Margins are right and unavailable without the figure. The unavailable share is not yet reported by year, which the requirement also asks.",
    ),
    "FE-21": (
        "PASS",
        "src/earnings/tabular.py",
        "tests/test_tabular.py",
        "audits/evidence/wave-2.3.md, 29 November 2026, by Claude, not independently audited. Rising surprises give a positive slope; three give Limited history. The 'Limited history' label is now served by the API (8 December 2026, tests/test_api_predictions.py).",
    ),
    "FE-22": (
        "PASS",
        "src/earnings/tabular.py",
        "tests/test_tabular.py",
        "audits/evidence/wave-2.3.md, 29 November 2026, by Claude, not independently audited. Hand-calculated fixtures match, a planted later price has no effect, and a sample agrees with a separate calculation on stored prices.",
    ),
    "FE-23": (
        "PASS",
        "src/earnings/features.py",
        "tests/test_features.py",
        "audits/evidence/wave-2.4.md, 29 November 2026, by Claude, not independently audited. Tags, the two points and the stored date of the earlier call are tested; 150 real T0 records used no own call.",
    ),
    "FE-27": (
        "PASS",
        "src/earnings/feature_registry.csv; src/earnings/features.py",
        "tests/test_features.py",
        "audits/evidence/wave-2.4.md, 29 November 2026, by Claude, not independently audited. Every column has an entry with all fields and a registered source; an unregistered column fails.",
    ),
    "FE-28": (
        "PASS",
        "src/earnings/features.py",
        "tests/test_features.py",
        "audits/evidence/wave-2.4.md, 29 November 2026, by Claude, not independently audited. Each part changes the version; two runs are identical.",
    ),
    "SR-02": (
        "PARTIAL",
        "src/earnings/features.py",
        "tests/test_features.py",
        "audits/evidence/wave-2.4.md, 29 November 2026, by Claude, not independently audited. Feature columns carry a source tag and an untagged one fails. The gate part of the requirement (a source passes every gate that depends on it) is not met: gates are not passed.",
    ),
    "VL-02": (
        "PARTIAL",
        "src/earnings/replay.py",
        "tests/test_features.py",
        "audits/evidence/wave-2.4.md, 29 Nov 2026: 30 real events, 60 records, no difference, with deletions confirmed. The stored SEC facts payload behind the split list is not cut back, and the real-data replay is run by hand, so a mismatch there does not by itself fail a build. By Claude, not independently audited.",
    ),
    "DB-12": (
        "PARTIAL",
        "src/earnings/migrations/versions/0016_feature_vector.py",
        "tests/test_features.py::test_a_record_needs_a_version_a_known_point_and_a_free_key",
        "A feature record without a version is refused (the acceptance check passes). Prediction and explanation tables now exist with model, prompt and model-identifier columns, but their rejection of a row without lineage is not tested by a check naming DB-12. By Claude on 8 December 2026 from tests run that day (680 passed), not independently audited.",
    ),
    "FE-31": (
        "PASS",
        "src/earnings/eda.py",
        "tests/test_eda.py",
        "audits/evidence/wave-2.5.md: the report of version b9e76e8f66fb5032 and the 2015 to 2021 baseline are stored; no dated sector history exists, so none is by sector. By Claude, not independently audited.",
    ),
    "LB-06": (
        "PARTIAL",
        "src/earnings/eda.py; src/earnings/thresholds.py",
        "tests/test_eda.py; tests/test_thresholds.py",
        "Shares per year exist and the cut-offs are frozen at plus or minus 0.25 on 2015 to 2021, with no class under 10% in any year (audits/evidence/threshold-freeze.md). Open: supervisor agreement (D-01); labels of 2022 to 2024 were stored, unread, before the block existed (DR-47). By Claude, not independently audited.",
    ),
    "VL-06": (
        "PARTIAL",
        "src/earnings/thresholds.py; src/earnings/migrations/versions/0017_threshold_freeze.py",
        "tests/test_thresholds.py; tests/test_eda.py",
        "Both checks have tests. The freeze is append-only. Open: as LB-06. By Claude, not independently audited.",
    ),
    "FE-32": (
        "PARTIAL",
        "notebooks/eda.ipynb",
        "tests/test_notebook.py",
        "Runs in the project container on real and synthetic rows; a planted 2023 row changes nothing it proposes. Not shown: a run from a fresh clone. By Claude, not independently audited.",
    ),
    "FR-03": (
        "PARTIAL",
        "src/earnings/split.py",
        "tests/test_split.py",
        "The split and its refusal are built and tested on synthetic rows; no model is trained on real data (audits/evidence/wave-3.1.md). By Claude, not independently audited.",
    ),
    "MD-01": (
        "PARTIAL",
        "src/earnings/train.py; src/earnings/split.py",
        "tests/test_train.py::test_predictions_have_three_probabilities_in_the_recorded_class_order",
        "Both acceptance checks pass: three probabilities summing to 1 in the recorded class order. The ModelVersion table now exists; that it stores the class order is not checked by a test naming MD-01. By Claude on 8 December 2026 from tests run that day (680 passed), not independently audited.",
    ),
    "MD-03": (
        "PARTIAL",
        "src/earnings/train.py; src/earnings/split.py",
        "tests/test_split.py; tests/test_features.py",
        "audits/evidence/wave-3.1.md: The split and both checks have tests on synthetic rows. By Claude, not independently audited.",
    ),
    "MD-04": (
        "PARTIAL",
        "src/earnings/train.py; src/earnings/split.py",
        "tests/test_train.py; tests/test_split.py",
        "audits/evidence/wave-3.1.md: Weights from training rows, stored with the run. Whether weighting helps is a tuning variant, not run. By Claude, not independently audited.",
    ),
    "MD-06": (
        "PARTIAL",
        "src/earnings/train.py; src/earnings/split.py",
        "tests/test_train.py",
        "audits/evidence/wave-3.1.md: Missing is passed as missing; tested in the worker image on synthetic rows. By Claude, not independently audited.",
    ),
    "MD-07": (
        "PARTIAL",
        "src/earnings/train.py; src/earnings/split.py",
        "tests/test_train.py; tests/test_split.py",
        "audits/evidence/wave-3.1.md: One command and byte-identical repeat runs on synthetic rows; no metrics yet, and the command has not run end to end on a database. By Claude, not independently audited.",
    ),
    "MD-09": (
        "PASS",
        "src/earnings/train.py; src/earnings/split.py",
        "tests/test_train.py::test_an_altered_artefact_fails_to_load_with_a_checksum_error; tests/test_split.py::test_md_09_ac2_the_repository_contains_no_artefact",
        "Both acceptance checks pass: an altered artefact fails to load, and the repository holds none. The ModelVersion table exists and registration refuses a different artefact (tests/test_registry.py). By Claude on 8 December 2026 from tests run that day (680 passed), not independently audited.",
    ),
    "ML-03": (
        "PARTIAL",
        "src/earnings/train.py; src/earnings/split.py",
        "tests/test_train.py",
        "audits/evidence/wave-3.1.md: Checksum verified on load; no served model or ModelVersion table yet. By Claude, not independently audited.",
    ),
}

# The fourth independent audit (1 December 2026, commit 95b1ea0). Where its status is lower than
# the entry above, it stands, including where a fix has since been made that no independent agent
# has checked (implementation_audit Section 4). An ID it did not pass and that has no entry above
# stays UNVERIFIED.
_FOURTH = {
    "PARTIAL": (
        "DB-02 IG-03 FE-29 IG-07 IG-10 IG-09 IM-02 FD-01 NFR-03 ER-07 IG-22 CE-05 AE-03 DV-02 "
        "DB-06 SC-07 SRS-14 GATE-5 ET-03 FE-02 FR-18 FR-24 ML-01 MD-01 MD-09 MD-02 MD-07 MD-04"
    ),
    "UNVERIFIED": (
        "SR-05 GS-01 DV-04 VL-07 VL-08 VL-09 TH-08 AE-02 TH-03 TH-12 CE-03 VL-05 TX-03 IG-18 "
        "TH-02 TX-06 IG-04 NFR-09 DB-14 FE-30 VL-04"
    ),
    "BLOCKED": "PX-01",
    "FAIL": "SR-06 SR-10 TX-04 TH-01",
}
_RANK = {"PASS": 3, "PARTIAL": 2, "UNVERIFIED": 1, "BLOCKED": 1, "FAIL": 0}
for _status, _ids in _FOURTH.items():
    for _id in _ids.split():
        if _id in ASSESSED and _RANK[_status] < _RANK[ASSESSED[_id][0]]:
            _was, _files, _tests, _why = ASSESSED[_id]
            ASSESSED[_id] = (
                _status, _files, _tests,
                f"Fourth independent audit, 1 December: {_status} "
                f"(evidence/independent-audit-fourth-2026-12-01.md). Before it: {_was}. {_why}",
            )  # fmt: skip


# ---- the independent audit of 28 December 2026 -----------------------------------------------------
# It re-ran the suite and judged every requirement from the current repository. Where it assessed a
# requirement the ledger already held, its class stands (it is the later, independent reading) and the
# earlier entry is kept in the text. A requirement it classifies that had no entry is entered now.
from assessments_2026_12_28 import AUDIT_2026_12_28  # noqa: E402

for _id, (_status, _why) in AUDIT_2026_12_28.items():
    _note = (
        f"Independent audit, 28 December 2026 (audit_2026-12-28.md, Section 4): {_status}. {_why}"
    )
    if _id in ASSESSED:
        _was, _files, _tests, _before = ASSESSED[_id]
        _text = _note if _was == _status else f"{_note} Before it: {_was}. {_before}"
        ASSESSED[_id] = (_status, _files, _tests, _text)
    else:
        ASSESSED[_id] = (_status, "-", "-", _note)
