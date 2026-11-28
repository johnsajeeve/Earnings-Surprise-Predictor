"""Audit findings per requirement, read by generate_traceability.py.

id -> (status, implementation files, test files, evidence)

Status values: PASS, PARTIAL, FAIL, BLOCKED, UNVERIFIED (Deterministic_audit.md Section 8).
Evidence points to two reports:
  - "audit N"        = audits/audit_2026-11-17.md (initial audit), section N.
  - "remediation N"  = audits/remediation_2026-11-17.md (re-verification after fixes), section N.
A requirement with no entry here is reported UNVERIFIED (not assessed). Assessed so far: those the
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
        "ADR 0002 is Accepted (John, 18 Nov 2026, decision C-22). A search of code and configuration files outside docs/ found no React reference, and Streamlit is the only frontend package listed, in requirements-pending.txt. Limit: Streamlit is not installed yet.",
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
        "docker-compose.yml; src/earnings/api/main.py",
        "none",
        "Stopping the worker, Redis and the database was observed by hand: /health returned 503 naming the failing parts and the stack recovered after restart (audit 3.2). No scripted tests exist and there are no jobs or rows, so duplicate or missing rows could not be checked.",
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
        "PARTIAL",
        "src/earnings/api/middleware.py; docker-compose.yml; Dockerfile",
        "none",
        "Log lines carry timestamp, request id, method, path, status and latency only. The client address and the query string are not logged (remediation 3.3). No retention job exists and there is no log schema test.",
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
        "tests/test_stack_integration.py::test_openapi_specification_is_served_and_lists_health",
        "OpenAPI is served and lists /health (passes). Only one of the Section 13 endpoints exists, so it cannot match them all.",
    ),
    "API-02": (
        "PARTIAL",
        "src/earnings/api/main.py",
        "tests/test_stack_integration.py::test_unknown_unversioned_path_returns_404",
        "An unknown unversioned path returns 404 (passes). Satisfied only vacuously: /health is the only endpoint and there is no /v1 endpoint or /metrics yet.",
    ),
    "API-06": (
        "UNVERIFIED",
        "none",
        "none",
        "No JWT is implemented. /health is exempt by the requirement, and no other endpoint exists, so the 401 check cannot be run.",
    ),
    "PL-03": (
        "FAIL",
        "src/earnings/api/main.py",
        "none",
        "Not implemented: /health reports service status only, not the latest transcript date. No transcripts exist yet.",
    ),
    "PL-05": (
        "UNVERIFIED",
        "requirements-pending.txt (alembic listed, not installed)",
        "none",
        "Alembic is not installed (moved to requirements-pending.txt) and no migration or schema exists, so the migration check cannot be run.",
    ),
    "EQ-09": (
        "PARTIAL",
        "src/earnings/finbert.py; src/earnings/sentences.py",
        "tests/test_sentence_scores.py; tests/test_finbert_wrapper.py",
        "Measured on 28 Nov 2026: finbert.py 98%, sentences.py 91% line coverage in the full run (finbert.py was 62% before this audit). Continuous integration produces no coverage report, which the check asks for. Split logic and sector scoring are not built.",
    ),
    "DP-03": (
        "PASS",
        "Dockerfile; docker-compose.yml",
        "none (verified by command)",
        "Checked 28 Nov 2026: the API image has none of torch, transformers, spaCy, XGBoost, SHAP or the spaCy model, and is 857 MB, as recorded at the last build; the worker image is 2.62 GB. XGBoost and SHAP are not installed anywhere yet.",
    ),
    "FE-01": (
        "PARTIAL",
        "src/earnings/sentences.py",
        "tests/test_sentence_models.py",
        "Both checks pass with the real spaCy model on synthetic text, and 25 real calls split again gave identical sentences. The spaCy versions are recorded per run, not yet in a feature-set version (FE-28 is not built). audits/evidence/wave-2.1.md, audit of 28 November 2026",
    ),
    "FE-02": (
        "PARTIAL",
        "src/earnings/sentences.py",
        "tests/test_sentence_scores.py; tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Rule version 2 and the participant lists are built; the hedge count is the same with and without the passage. The 20 example matches have no verdicts. The requirement text still says the rule is pending D-36.",
    ),
    "FE-03": (
        "PASS",
        "src/earnings/sentences.py; src/earnings/transcripts.py",
        "tests/test_sentence_models.py",
        "All 1,675,517 sentences of 3,394 calls were found in the cleaned text by exact match (27 Nov); every stored row on 28 Nov also. Cleaning rules are listed and versioned. audits/evidence/wave-2.1.md, audit of 28 November 2026",
    ),
    "FE-04": (
        "PASS",
        "src/earnings/linguistic.py; src/earnings/finbert.py",
        "tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Without roles the delta is unavailable with the reason, and mean sentiment is present.",
    ),
    "FE-05": (
        "PASS",
        "src/earnings/finbert.py; src/earnings/third_party_register.csv",
        "tests/test_sentence_scores.py; tests/test_finbert_wrapper.py",
        "Every stored row carries the pinned revision and the database refuses an empty one; file hashes are checked on download; inference mode; not fine-tuned; licence and training data in the register. 400 stored scores recomputed one at a time with plain Transformers calls differed by at most 0.0000009 (28 Nov).",
    ),
    "FE-06": (
        "PARTIAL",
        "src/earnings/finbert.py",
        "tests/test_sentence_models.py; tests/test_finbert_wrapper.py",
        "A longer sentence is cut and flagged (stand-ins in CI, real tokenizer locally). No stored sentence was cut in the rows checked. The share in the feature report is not built (FE-31).",
    ),
    "FE-07": (
        "PASS",
        "src/earnings/finbert.py",
        "tests/test_sentence_scores.py",
        "The hand-calculated fixture matches to four decimals, and the means of all 230 calls scored by 28 Nov match a separate calculation from the rows. Product FR-24 reads analytic sentences.",
    ),
    "FE-09": (
        "PASS",
        "src/earnings/finbert.py",
        "tests/test_finbert_wrapper.py",
        "audits/evidence/wave-2.1.md records the measured speed, the hardware and the projected hours for the 100-company set; the figure for all index members is a scaling. Later runs were slower (about 20 sentences a second).",
    ),
    "FE-29": (
        "PARTIAL",
        "src/earnings/finbert.py; src/earnings/tasks.py",
        "tests/test_sentence_scores.py",
        "For sentence rows: a second run writes nothing (also on real rows), a failed call stores nothing and is listed. Feature rows per event and feature-set version are not built.",
    ),
    "FR-16": (
        "PARTIAL",
        "src/earnings/finbert.py; src/earnings/migrations/versions/0012_transcript_sentence.py",
        "tests/test_sentence_scores.py; tests/test_finbert_wrapper.py",
        "Both checks pass. Not covered: a changed transcript with fewer sentences than stored stops with an error, because the worker may not delete rows (DB-02). Scoring of all calls was still running on 28 Nov.",
    ),
    "FE-08": (
        "PASS",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Hand-calculated fixtures match; three sentences give unavailable. Computed on 524 real calls; values are not stored (Wave 2.4).",
    ),
    "FE-10": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py; tests/test_sentence_models.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Pinned list, matched on the token because it holds inflected forms; never committed. The version in a feature-set version is not built.",
    ),
    "FE-11": (
        "PASS",
        "src/earnings/third_party_register.csv",
        "tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. The licence page was read and the register row written; the file is not in the repository.",
    ),
    "FE-12": (
        "PASS",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py; tests/test_sentence_models.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Known fixture counts, with a stand-in and with the real parser; a separate recount of 3,758 real sentences agreed.",
    ),
    "FE-13": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_sentence_models.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. The approved rule gives the known counts with the real parser. The count is not stored with a rule version: no column exists (D-53).",
    ),
    "FE-14": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Flag and ratio match the fixtures. Whether the call's own fiscal year counts is a reading John has not confirmed (D-53). Not yet counted on all calls.",
    ),
    "FE-15": (
        "PASS",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Five questions give five; without roles the value is flagged.",
    ),
    "FE-16": (
        "PASS",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Matches a hand calculation over the whole Q&A section; net sentiment is my reading (D-53).",
    ),
    "FE-17": (
        "PASS",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Matches, and unavailable with no analyst or no management sentences. Question sentences are those ending in a question mark (D-53).",
    ),
    "FE-18": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Sample standard deviation, four prior calls before the cutoff, and a planted later call changes nothing. The T0 reader is built; there is no T1 reader.",
    ),
    "FR-17": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. Both checks pass. The word lists are not yet part of a feature-set version.",
    ),
    "FR-18": (
        "PARTIAL",
        "src/earnings/linguistic.py",
        "tests/test_linguistic.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. The first two checks pass. The Limited history label is not built.",
    ),
    "AE-01": (
        "PASS",
        "src/earnings/label.py; src/earnings/events.py; src/earnings/validation.py",
        "tests/test_gaps.py",
        "audits/evidence/wave-2.2.md, 28 November 2026, by Claude. On the rebuilt data, 3,394 events all have a document and an announcement date, and all 3,298 with an announced quarter have its EPS filing. 96 have no announced quarter by the label rule: 56 with no quarter ending in the window and 40 whose EPS was first filed more than 100 days later.",
    ),
}
