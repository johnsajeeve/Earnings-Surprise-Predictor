# ruff: noqa: E501  (the SQL of the named queries is written out whole)
"""Query plans for the named queries of Database DB-14, on the loaded database.

  python3 scripts/explain_queries.py OUT.json [DB_CONTAINER]

Runs `EXPLAIN (FORMAT JSON)` through `docker exec ... psql` for each query, with ids taken from the
database itself, and writes one record with the node types each plan uses. It changes nothing in
the database. The sentence-by-score query is the retrieval of Explanation Agent AG-06.
"""

import json
import subprocess
import sys
from datetime import UTC, datetime

CONTAINER = sys.argv[2] if len(sys.argv) > 2 else "earnings-surprise-predictor-db-1"


def psql(sql: str) -> str:
    out = subprocess.run(
        ["docker", "exec", CONTAINER, "psql", "-U", "earnings", "-d", "earnings", "-At", "-c", sql],
        capture_output=True, text=True, check=True,
    )  # fmt: skip
    return out.stdout.strip()


def nodes(plan: dict) -> list[str]:
    found = [
        plan["Node Type"] + (" on " + plan["Relation Name"] if "Relation Name" in plan else "")
    ]
    for child in plan.get("Plans", []):
        found += nodes(child)
    return found


def main() -> None:
    company = psql(
        "SELECT company_id FROM ticker_history WHERE valid_to IS NULL ORDER BY ticker LIMIT 1"
    )
    ticker = psql(
        f"SELECT ticker FROM ticker_history WHERE company_id = '{company}' AND valid_to IS NULL LIMIT 1"
    )
    event = psql(
        f"SELECT event_id FROM earnings_event WHERE company_id = '{company}' ORDER BY event_id DESC LIMIT 1"
    )
    transcript = psql(
        "SELECT transcript_id FROM transcript_sentence GROUP BY transcript_id ORDER BY transcript_id LIMIT 1"
    )
    revision = psql("SELECT model_revision FROM transcript_sentence LIMIT 1")
    version = psql("SELECT feature_set_version FROM feature_vector LIMIT 1")
    queries = {
        "ticker as of a date": f"SELECT company_id FROM ticker_history WHERE ticker = '{ticker}' AND valid_from <= current_date AND (valid_to IS NULL OR valid_to > current_date)",
        "event by company and fiscal period": f"SELECT event_id FROM earnings_event WHERE company_id = '{company}' AND period_end = (SELECT max(period_end) FROM earnings_event WHERE company_id = '{company}')",
        "sentences by transcript and position": f"SELECT sentence_id FROM transcript_sentence WHERE transcript_id = {transcript} ORDER BY position",
        "sentences by transcript ordered by a feature score": f"SELECT sentence_id FROM transcript_sentence WHERE transcript_id = {transcript} AND analytic ORDER BY finbert_negative DESC LIMIT 5",
        "features by event and feature-set version": f"SELECT features FROM feature_vector WHERE event_id = {event} AND feature_set_version = '{version}'",
        "predictions by event": f"SELECT prediction_id FROM prediction WHERE event_id = {event}",
    }  # fmt: skip
    record = {
        "database": CONTAINER, "drawn_at": datetime.now(UTC).isoformat(),
        "sentences": int(psql("SELECT count(*) FROM transcript_sentence")),
        "revision_sampled": revision, "queries": {},
    }  # fmt: skip
    for name, sql in queries.items():
        plan = json.loads(psql("EXPLAIN (FORMAT JSON) " + sql))[0]["Plan"]
        entry = {"sql": sql, "nodes": nodes(plan)}
        if any(n.startswith("Seq Scan") for n in entry["nodes"]):
            # a small table is read in full because that is cheaper; show that an index exists
            # and is used when the full read is switched off for this one statement
            out = psql("SET enable_seqscan = off; EXPLAIN (FORMAT JSON) " + sql)
            forced = json.loads(out[out.index("[") :])[0]["Plan"]
            entry["nodes_with_seq_scan_off"] = nodes(forced)
            table = [n for n in entry["nodes"] if n.startswith("Seq Scan on ")][0][12:]
            entry["rows_in_table"] = int(psql(f"SELECT count(*) FROM {table}"))
        record["queries"][name] = entry
    with open(sys.argv[1], "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=1)


if __name__ == "__main__":
    main()
