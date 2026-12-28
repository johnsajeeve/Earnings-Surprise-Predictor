#!/usr/bin/env bash
# The pipeline run of Deployment DP-02 on the scratch stack (project earnings-ops, see
# ops/compose.ops.yml), with the memory limits from docker-compose.yml switched on.
# Called by `python3 scripts/measure_memory.py earnings-ops OUT.json -- bash scripts/ops_pipeline_run.sh`.
# Stops at the first failing step. Needs the scratch stack's database to hold a restore of a dump
# (docs/runbook.md step 6) and the live data volume with the FinBERT files.
#
# TRANSCRIPTS=60 (default) re-scores the first 60 transcripts; TRANSCRIPTS=all re-scores every one
# (the full 100-company run, about 15 hours on the owner's machine, decision C-88).
#
# RESUME=1 skips the delete, so a run that was interrupted continues with the unscored transcripts.
#
# Steps: score the sentences of the first TRANSCRIPTS transcripts again (their stored scores are deleted
# first, in the SCRATCH database only), count linguistic features, re-mark roles, store the feature
# records, then 100 concurrent requests to the API and 30 dashboard page loads.
set -euo pipefail
cd "$(dirname "$0")/.."
OPS="docker compose -p earnings-ops -f docker-compose.yml -f ops/compose.ops.yml"
SQL='psql -U earnings -d earnings -v ON_ERROR_STOP=1 -Atc'

$OPS up -d --force-recreate db redis
$OPS up -d --force-recreate worker api dashboard
TRANSCRIPTS="${TRANSCRIPTS:-60}"
LIMIT=$([ "$TRANSCRIPTS" = all ] && echo "ALL" || echo "$TRANSCRIPTS")
echo "step: score $TRANSCRIPTS transcripts"
# RESUME=1 keeps the scores already stored (an interrupted full run continues where it stopped).
[ "${RESUME:-0}" = 1 ] || docker exec earnings-ops-db-1 $SQL "DELETE FROM transcript_sentence WHERE transcript_id IN (SELECT transcript_id FROM transcript WHERE status = 'kept' ORDER BY call_date, transcript_id LIMIT $LIMIT)"
$OPS run --rm -T worker python -m earnings.finbert score
echo "step: linguistic count, remark, features store"
$OPS exec -T worker sh -c 'python -m earnings.linguistic count && python -m earnings.finbert remark && python -m earnings.features store'
echo "step: 100 concurrent requests"
docker exec earnings-ops-redis-1 sh -c 'valkey-cli --scan --pattern "api-rate:*" | xargs -r valkey-cli del' > /dev/null
$OPS exec -T -e TICKER=IBM -e MODE=spread api python - < scripts/load_test.py > "audits/evidence/wave-7.3/load-test-spread-limited${OUT_SUFFIX:-}.json"
echo "step: 30 dashboard page loads"
TOKEN=$($OPS exec -T api python -c "from datetime import timedelta;from earnings.api import auth;print(auth.issue(auth.secret(), timedelta(hours=1)))")
$OPS cp scripts/ops_dashboard_drive.py dashboard:/tmp/ops_dashboard_drive.py
$OPS exec -T -e API_BASE_URL=http://api:8000 -e API_TOKEN="$TOKEN" dashboard python /tmp/ops_dashboard_drive.py
echo "all steps finished"
