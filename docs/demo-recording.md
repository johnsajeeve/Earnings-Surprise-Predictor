# Demo recording (decision C-89 Option A, C-91)

**Status:** the recording is not made. It needs you at the screen. Everything below is ready.

**What the recording shows:** the dashboard on SYNTHETIC data only. No real prediction exists (no model is promoted, D-09), and the transcript source licence is unclear (D-18), so a public video must not show real cited transcript sentences. The synthetic company names and sentences are made up. Say so in the video and on the first frame.

## Steps (about 10 minutes)

1. Start a scratch stack that does not touch your data:
   `docker compose -p earnings-demo -f docker-compose.yml -f ops/compose.ops.yml up -d --wait db redis api dashboard`
2. Put the synthetic world in it (scratch databases only, the script refuses others):
   `docker compose -p earnings-demo -f docker-compose.yml -f ops/compose.ops.yml exec -T -e OPS_SCRATCH=1 api python - < scripts/ops_seed_synthetic.py`
3. Make a 24-hour token (decision C-89) and open the dashboard on port 8501 with it:
   `docker compose -p earnings-demo -f docker-compose.yml -f ops/compose.ops.yml exec -T api python -c "from datetime import timedelta;from earnings.api import auth;print(auth.issue(auth.secret(), timedelta(hours=24)))"`
4. Record, in this order: the not-investment-advice notice on first load (FR-28); a ticker and its prediction card with the three class probabilities, the confidence, the three features and the as-of times (FR-01, FR-22); a ticker with no transcript and an unknown ticker (ER-01, ER-02); the history page; the evaluation page with its intervals (TR-01).
5. Stop and remove the scratch stack: `docker compose -p earnings-demo -f docker-compose.yml -f ops/compose.ops.yml down -v`

Do not publish the token, and do not leave the stack running. A public video needs no data from the bundle beyond the five classes in `src/earnings/demo_bundle.json` (SR-03).
