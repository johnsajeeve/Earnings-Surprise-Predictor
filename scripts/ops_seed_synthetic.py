"""SYNTHETIC predictions for the load test (Project-Wide EQ-05). Run inside the SCRATCH stack's api
container only, never the live one:

  docker compose -p earnings-ops -f docker-compose.yml -f ops/compose.ops.yml \\
    exec -T -e OPS_SCRATCH=1 api python - < scripts/ops_seed_synthetic.py

No model is promoted yet (decision D-09), so there are no real predictions to serve. This writes a
registered SYNTHETIC model (with its real file checksum, so the artefact check passes) and a
SYNTHETIC T0 prediction for the newest event of up to 20 companies. The numbers are made up and
say so (model purpose 'SYNTHETIC'). It refuses to run unless the database is a scratch copy: the
marker is the Compose project name, passed as OPS_SCRATCH=1 by the caller.
"""

import hashlib
import json
import os
import sys
from pathlib import Path

from sqlalchemy import text

from earnings.api.artefacts import MODEL_FILE
from earnings.db import get_engine

if os.environ.get("OPS_SCRATCH") != "1":
    sys.exit("refused: set OPS_SCRATCH=1 (scratch stack only)")
VERSION = "SYNTHETIC-ops-1"
FOLDER = Path("/data/models") / VERSION
FOLDER.mkdir(parents=True, exist_ok=True)
body = b'{"SYNTHETIC": "' + VERSION.encode() + b'"}'
(FOLDER / MODEL_FILE).write_bytes(body)
checksum = hashlib.sha256(body).hexdigest()
probs = {"miss": 0.2, "in-line": 0.3, "beat": 0.5}
top = [{"feature": f"f{i}", "value": float(i), "shap": s, "direction": "toward beat"}
       for i, s in enumerate([0.05, -0.4, 0.3, 0.1, -0.2])]  # fmt: skip
engine = get_engine("worker")
with engine.begin() as conn:
    conn.execute(
        text("INSERT INTO model_version (model_version, feature_set_version, trained_on_from, "
             "trained_on_to, training_event_count, metrics, calibration, artefact_path, checksum, "
             "seed, owner, purpose) VALUES (:m, 'fv1', '2015-01-05', '2021-12-20', 1768, '{}', "
             "'{}', :p, :h, 1, 'John', 'SYNTHETIC') ON CONFLICT DO NOTHING"),
        {"m": VERSION, "p": str(FOLDER), "h": checksum},
    )  # fmt: skip
    events = conn.execute(
        text("SELECT DISTINCT ON (company_id) event_id FROM earnings_event WHERE status = "
             "'included' ORDER BY company_id, transcript_date DESC LIMIT 20")
    ).scalars().all()  # fmt: skip
    for event in events:
        conn.execute(
            text("INSERT INTO prediction (event_id, prediction_point, model_version, "
                 "feature_set_version, predicted_class, probabilities, confidence, top_features, "
                 "input_as_of) VALUES (:e, 'T0', :m, 'fv1', 'beat', CAST(:pr AS jsonb), 0.5, "
                 "CAST(:tf AS jsonb), CAST(:ia AS jsonb))"),
            {"e": event, "m": VERSION, "pr": json.dumps(probs), "tf": json.dumps(top),
             "ia": json.dumps({"transcript": "2024-01-02T00:00:00Z", "warnings": []})},
        )  # fmt: skip
    tickers = conn.execute(
        text("SELECT DISTINCT t.ticker FROM prediction p JOIN earnings_event e USING (event_id) "
             "JOIN ticker_history t ON t.company_id = e.company_id AND t.valid_to IS NULL "
             "WHERE p.model_version = :m ORDER BY 1"), {"m": VERSION}).scalars().all()  # fmt: skip
print(json.dumps({"model": VERSION, "predictions": len(events), "tickers": tickers}))
