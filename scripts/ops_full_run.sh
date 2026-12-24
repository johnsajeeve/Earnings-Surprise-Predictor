#!/usr/bin/env bash
# The full 100-company pipeline run with the memory limits on (Deployment DP-02-AC1, decision C-88).
# About 15 hours of heavy CPU: start it when the machine is free, for example overnight:
#   nohup bash scripts/ops_full_run.sh > /tmp/full-run.log 2>&1 &
# It builds a scratch stack (project earnings-ops), restores the newest dump in backups/ into it
# (make one first: python3 scripts/db_backup.py dump), re-scores EVERY transcript there, runs the
# feature stages, the load test and the dashboard loads, and records the peaks in
# audits/evidence/wave-7.3/memory-full-run.json. Your running stack is not touched. The scratch
# stack and its volumes are removed at the end.
set -euo pipefail
cd "$(dirname "$0")/.."
OPS="docker compose -p earnings-ops -f docker-compose.yml -f ops/compose.ops.yml"
DUMP=$(ls -t backups/*.dump | head -1)
# RESUME=1 continues an interrupted run on the existing scratch stack (no restore, no delete).
if [ "${RESUME:-0}" != 1 ]; then
  $OPS up -d --wait db redis
  $OPS run --rm -T migrate
  docker exec -i earnings-ops-db-1 sh -c 'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists' < "$DUMP"
  $OPS up -d --wait api
  $OPS exec -T -e OPS_SCRATCH=1 api python - < scripts/ops_seed_synthetic.py
fi
RESUME="${RESUME:-0}" TRANSCRIPTS=all OUT_SUFFIX=-full python3 scripts/measure_memory.py earnings-ops \
  audits/evidence/wave-7.3/memory-full-run.json -- bash scripts/ops_pipeline_run.sh
$OPS down -v
