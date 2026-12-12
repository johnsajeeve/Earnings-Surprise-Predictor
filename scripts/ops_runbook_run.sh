#!/usr/bin/env bash
# Runs each step of docs/runbook.md once on a THROWAWAY Compose project (earnings-rb, own volumes,
# host ports 18000/15432/16379/18501), then the timed clean-checkout start (DO-01) on another
# (earnings-clean). Every step is recorded with scripts/run_step.py in
# audits/evidence/wave-7.3/runbook-runs.jsonl. The running stack is not touched. A step that fails
# is recorded as FAILED and the script goes on. Needs a dump of the live database from
# `python3 scripts/db_backup.py dump` (DUMP=backups/FILE.dump) and COMPANY_ID (a company in it).
set -uo pipefail
cd "$(dirname "$0")/.."
: "${DUMP:?set DUMP to a dump file}" "${COMPANY_ID:?set COMPANY_ID}"
RECORD=audits/evidence/wave-7.3/runbook-runs.jsonl
RB="docker compose -p earnings-rb"
export API_PORT=18000 POSTGRES_PORT=15432 REDIS_PORT=16379 DASHBOARD_PORT=18501
HEALTH='curl --retry 40 --retry-delay 3 --retry-connrefused -fs -o /dev/null -w "health %{http_code}\n"'
step() { python3 scripts/run_step.py "$RECORD" "$@"; }

step start -- bash -c "$RB up --build -d --wait && $HEALTH http://localhost:18000/health"
step stop -- $RB down
step start -- bash -c "$RB up -d --wait && $HEALTH http://localhost:18000/health"
step reset -- bash -c "$RB down -v && ! docker volume ls -q | grep -q '^earnings-rb_'"
# After a reset the database is empty. Restore the dump as the live database (runbook step 6).
step restore -- bash -c "$RB up -d --wait db && $RB run --rm -T migrate && \
  docker exec -i earnings-rb-db-1 sh -c 'pg_restore -U \"\$POSTGRES_USER\" -d \"\$POSTGRES_DB\" --clean --if-exists' < '$DUMP' && \
  $RB up -d --wait && $HEALTH http://localhost:18000/health"
step dump -- python3 scripts/db_backup.py dump --project earnings-rb
step rebuild-from-raw -- $RB exec -T worker python -m earnings.correct_data "$COMPANY_ID"
step rerun-ingestion -- $RB exec -T worker sh -c \
  'python -c "from earnings.tasks import check_new_transcripts as t; print(t.apply().get())" && python -c "from earnings.tasks import check_new_filings as t; print(t.apply().get())"'
step restart-worker -- bash -c "$RB restart worker && $RB up -d --wait worker && $RB ps worker"
# Rollback: the previous commit in a separate working copy, rebuilt and started over the same volumes.
WT="$(mktemp -d)/rollback"
step rollback --limit-seconds 600 -- bash -c "git worktree add --detach '$WT' HEAD~1 && cp .env '$WT/.env' && \
  cd '$WT' && $RB up --build -d --wait && $HEALTH http://localhost:18000/health"
git worktree remove --force "$WT" 2>/dev/null || true
$RB down -v > /dev/null 2>&1

# DO-01: a fresh clone of the committed state, the README command, /health 200.
CLEAN="$(mktemp -d)/clean"
git clone -q . "$CLEAN"
step clean-checkout-start -- bash -c "cd '$CLEAN' && cp .env.example .env && \
  docker compose -p earnings-clean up --build -d --wait && $HEALTH http://localhost:18000/health"
(cd "$CLEAN" && docker compose -p earnings-clean down -v > /dev/null 2>&1)
