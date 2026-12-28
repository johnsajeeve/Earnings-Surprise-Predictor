# Runbook

Requirements: Deployment DP-05 (the steps), DP-04 (backup and restore), Project-Wide DO-04 (each step run once and dated; rollback timed). Each step has a dated record in [audits/evidence/wave-7.3/runbook-runs.jsonl](../audits/evidence/wave-7.3/runbook-runs.jsonl), written by `scripts/run_step.py` when the step was run. A step that has no record has not been run.

All commands run from the repository root, with a `.env` file in place (`cp .env.example .env`). The steps were run on a throwaway Compose project (`-p earnings-rb`), never on the running stack. To use a step on your stack, leave out `-p earnings-rb`.

## 1. Start
`docker compose up --build -d`, then `curl http://localhost:8000/health` answers 200 (DP-01). The database waits for its health check, then the migration step runs, then the worker, the API and the dashboard.

## 2. Stop
`docker compose down`. Volumes (the database, the model files, the request logs) are kept.

## 3. Reset
`docker compose down -v` deletes the named volumes too (`pgdata`, `data`, `request_logs`). The database, the downloaded model files and the logs are gone. Start again with step 1 and reload the data in the README order. Take a dump first (step 5) if the database holds anything you want.

## 4. Rebuild a company's tables from stored raw data (Data DV-08)
`docker compose exec worker python -m earnings.correct_data COMPANY_ID`. It parses the stored SEC payload first, then deletes and rebuilds that company's EPS history and fundamentals tables, and prints the rows removed and added. A rebuild of unchanged raw data removes nothing and adds nothing, which is the DV-08 check. Payloads themselves are never edited (DB-11).

## 5. Dump the database
`python3 scripts/db_backup.py dump`. It writes `backups/earnings-DATE-TIME.dump` and, beside it, the row count of every table. `backups/` is git-ignored. The dump holds source data with licence limits (Data SR-03): keep it on your machine, never in git or in the cloud.

## 6. Restore
`python3 scripts/db_backup.py restore backups/FILE.dump --scratch NAME_restore` restores into a new scratch database, compares every table's row count with the dump's record, prints the result and drops the scratch database (`--keep` keeps it). Exit code 0 means every count matched. To restore as the live database (an empty stack after a reset): `docker compose up -d db`, `docker compose run --rm migrate` (creates the roles and tables), then `docker compose exec -T db sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists' < backups/FILE.dump`.

## 7. Re-run one day's ingestion
The daily jobs are Celery tasks. Run the transcript check and the filing check once, in the worker, without waiting for the schedule:
`docker compose exec worker python -c "from earnings.tasks import check_new_transcripts as t; print(t.apply().get())"`
`docker compose exec worker python -c "from earnings.tasks import check_new_filings as t; print(t.apply().get())"` (needs `SEC_USER_AGENT` in your shell).
Each writes an `ingestion_run` row. Running them again changes nothing that is already stored (IG-04).

## 8. Restart the worker
`docker compose restart worker`. Tasks that were running are queued again (decision C-85). The worker is healthy again when `docker compose ps` shows it healthy.

## 9. Roll back to the previous release
Meaning of "rollback" (DO-04, decision C-87): the previous commit is checked out, the images are rebuilt and the stack is started, and `/health` answers 200 inside 10 minutes. Data volumes are not touched. A migration that was applied is not undone: Alembic migrations here are forward only, so a rollback past a schema change needs the restore in step 6.
`git switch --detach PREVIOUS_COMMIT && docker compose up --build -d`, then wait for `curl http://localhost:8000/health` to answer 200. Return with `git switch -`.

## 10. Check memory and limits
`python3 scripts/measure_memory.py PROJECT OUT.json -- COMMAND` records the peak memory of each service while COMMAND runs. The limits in `docker-compose.yml` (`mem_limit`) come from those peaks (rule in decision C-87). A service killed for memory shows as exit code 137 in `docker compose ps -a`.

## 11. Load test
`scripts/load_test.py`, run in a scratch stack on SYNTHETIC predictions, as described at the top of the script. The report is in [audits/evidence/wave-7.3/](../audits/evidence/wave-7.3/).
