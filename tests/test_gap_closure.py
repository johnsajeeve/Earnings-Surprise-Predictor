# ruff: noqa: F811  (pytest fixtures are imported and then used as arguments)
"""Checks added on 25 December 2026 for acceptance checks that had only a placeholder: no model
call in a request (SV-01-AC2), no ROUGE or BERTScore gate (SC-05-AC1), the demo service account
cannot write the evaluation tables (OR-03-AC1). Every row is SYNTHETIC."""

import json
import re
import sys
from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, OperationalError

from earnings.db import get_engine
from test_api_predictions import PROBS, client, worker, world  # noqa: F401

SRC = Path(__file__).resolve().parents[1] / "src" / "earnings"
MODEL_PACKAGES = ("xgboost", "torch", "transformers", "spacy", "shap", "sklearn", "lightgbm")


@pytest.mark.req("SV-01-AC2")
@pytest.mark.code("src/earnings/api/routes.py", "src/earnings/api/services.py")
def test_a_request_makes_no_model_call_even_if_every_model_package_is_unimportable(
    client,
    world,
    monkeypatch,
):
    for name in MODEL_PACKAGES:
        monkeypatch.setitem(sys.modules, name, None)  # an import now raises ImportError
    for path in ("/v1/predictions/SYN", "/v1/predictions/SYN/history", "/v1/universe", "/health"):
        r = client.get(path)
        assert r.status_code == 200, (path, r.text[:200])


@pytest.mark.req("SC-05-AC1")
@pytest.mark.code("src/earnings/explain_agent.py", "src/earnings/verify.py")
def test_no_rouge_or_bertscore_measure_or_threshold_exists_in_the_code():
    found = [
        str(p.relative_to(SRC))
        for p in SRC.rglob("*.py")
        if re.search(r"rouge|bert_?score", p.read_text("utf-8"), re.IGNORECASE)
    ]
    assert found == []


@pytest.mark.req("OR-03-AC1")
@pytest.mark.code("src/earnings/migrations/versions/0018_report_test_read_signoff.py")
def test_the_api_role_cannot_write_any_table_of_the_evaluation_or_training_data(world):
    api = get_engine("api")
    statements = (
        "INSERT INTO evaluation_report (model_version, prediction_point, metric, value, "
        "label_route) VALUES ('x', 'T0', 'm', 1, 'time-series')",
        "UPDATE earnings_event SET sue = 0",
        "UPDATE prediction SET confidence = 1",
        "UPDATE feature_vector SET features = '{}'",
        "DELETE FROM test_read_log",
        "INSERT INTO signoff DEFAULT VALUES",
    )
    try:
        for sql in statements:
            with pytest.raises(DBAPIError) as caught:
                with api.begin() as conn:
                    conn.execute(text(sql))
            assert "permission denied" in str(caught.value), sql
    finally:
        api.dispose()  # an open pooled connection would stop the test database being dropped


@pytest.mark.req("UX-12-AC1")
@pytest.mark.code("src/earnings/api/repositories.py", "src/earnings/api/services.py")
def test_the_prediction_says_whether_the_company_is_in_the_index_left_it_or_is_not_recorded(
    client,
    world,
    worker,
):
    from test_api_predictions import CO1, CO2

    with worker.begin() as conn:
        conn.execute(text("INSERT INTO index_membership (company_id, valid_from, valid_to) "
                          "VALUES (:c, '2010-01-01', '2023-06-01')"), {"c": CO1})  # fmt: skip
        conn.execute(text("INSERT INTO index_membership (company_id, valid_from) "
                          "VALUES (:c, '2010-01-01')"), {"c": CO2})  # fmt: skip
    left = client.get("/v1/predictions/SYN").json()["data"]["index_status"]
    assert left == {"status": "left", "left_on": "2023-06-01"}
    member = client.get("/v1/predictions/NEW").json()["data"]["index_status"]
    assert member == {"status": "member", "left_on": None}
    from datetime import date

    from earnings.api import repositories

    with worker.connect() as conn:  # company 3 has no membership row stored
        assert repositories.index_status(conn, "0000000003", date(2026, 1, 1)) == {
            "status": "unknown", "left_on": None}  # fmt: skip


def _strings_shown_to_people(folder):
    """Every string literal in the modules except docstrings (what a user could be shown)."""
    import ast

    found = []
    for path in (
        sorted((SRC.parent / folder).rglob("*.py"))
        if folder == "dashboard"
        else sorted((SRC / folder).rglob("*.py"))
    ):
        tree = ast.parse(path.read_text("utf-8"))
        docs = set()
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                body = node.body
                if (
                    body
                    and isinstance(body[0], ast.Expr)
                    and isinstance(body[0].value, ast.Constant)
                ):
                    docs.add(id(body[0].value))
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and id(node) not in docs
            ):
                found.append((path.name, node.value))
    return found


@pytest.mark.req("ET-04-AC1")
@pytest.mark.code("src/dashboard/app.py", "src/earnings/api/services.py")
def test_no_text_the_dashboard_or_the_api_can_show_uses_buy_sell_hold_or_target_language():
    from earnings import explain_agent

    shown = _strings_shown_to_people("dashboard") + _strings_shown_to_people("api")
    assert len(shown) > 100  # the scan reached the code
    hits = [(f, s[:80]) for f, s in shown if explain_agent.BANNED.search(s)]
    assert hits == []


@pytest.mark.req("SRS-14-AC1", "ER-09-AC2")
@pytest.mark.code("src/earnings/feature_registry.csv", "src/earnings/api/services.py")
def test_with_sector_scoring_switched_off_no_sector_column_exists_and_the_card_says_so():
    from earnings import features as ft
    from earnings.api import services

    for point in ("T0", "T1"):
        assert not [c for c in ft.columns(point) if "sector" in c.lower()]
    registry = (SRC / "feature_registry.csv").read_text("utf-8").lower()
    assert "sector" not in registry
    assert "Sector comparison unavailable." in services.STANDING_WARNINGS


@pytest.mark.req("API-04-AC1", "SV-04-AC1")
@pytest.mark.code("src/earnings/api/schemas.py", "src/earnings/api/services.py")
def test_each_prediction_endpoint_returns_the_envelope_and_the_as_of_times(client, world):
    latest = client.get("/v1/predictions/SYN").json()
    history = client.get("/v1/predictions/SYN/history").json()
    for body in (latest, history):
        assert {"data", "warnings", "model_version"} <= set(body)
        assert isinstance(body["warnings"], list)
    for item in latest["data"]["predictions"]:  # the as-of times of the inputs
        assert item["input_as_of"]["transcript"].endswith("Z")
    assert latest["model_version"] == "run-1"
    for row in history["data"]:  # when each prediction was made, and by which model
        assert row["predicted_at"] and row["model_version"] == "run-1"


@pytest.mark.req("EQ-02-AC1")
@pytest.mark.code(".github/workflows/ci.yml", "pyproject.toml")
def test_a_planted_style_error_fails_the_command_the_lint_job_runs(tmp_path):
    import subprocess

    root = SRC.parents[1]
    if not (root / ".github" / "workflows" / "ci.yml").exists():
        from requirement_support import not_tested

        not_tested("NEEDS REPO", "the test image does not hold .github")
    assert "- run: ruff check ." in (root / ".github/workflows/ci.yml").read_text("utf-8")
    ruff = [
        sys.executable,
        "-m",
        "ruff",
        "check",
        "--no-cache",
        "--config",
        str(root / "pyproject.toml"),
    ]
    probe = subprocess.run([*ruff, "--version"], capture_output=True, text=True)  # noqa: S603
    if probe.returncode != 0:
        from requirement_support import not_tested

        not_tested("NEEDS ENVIRONMENT", "ruff is not installed in this environment")
    bad = tmp_path / "planted.py"
    bad.write_text("import os\n", "utf-8")  # an unused import
    failed = subprocess.run([*ruff, str(bad)], capture_output=True, text=True)  # noqa: S603
    assert failed.returncode == 1 and "F401" in failed.stdout
    good = tmp_path / "clean.py"
    good.write_text("VALUE = 1\n", "utf-8")
    assert subprocess.run([*ruff, str(good)], capture_output=True).returncode == 0  # noqa: S603


@pytest.mark.req("FR-11-AC1")
@pytest.mark.code("src/earnings/migrations/versions/0020_prediction.py")
def test_a_stored_prediction_names_a_registered_model_and_the_feature_set_of_that_model(
    world,
    worker,
):
    from sqlalchemy.exc import IntegrityError

    with worker.connect() as conn:
        rows = conn.execute(text(
            "SELECT p.model_version, p.feature_set_version, m.feature_set_version, m.checksum "
            "FROM prediction p JOIN model_version m USING (model_version)"
        )).all()  # fmt: skip
        everything = conn.execute(text("SELECT count(*) FROM prediction")).scalar_one()
    assert rows and len(rows) == everything  # every prediction joins to a registered model
    for model, feature_set, model_feature_set, checksum in rows:
        assert model and feature_set == model_feature_set and len(checksum) == 64
    with pytest.raises(IntegrityError, match="prediction_model_version_fkey"):
        with worker.begin() as conn:
            conn.execute(text(
                "INSERT INTO prediction (event_id, prediction_point, model_version, "
                "feature_set_version, predicted_class, probabilities, confidence, top_features, "
                "input_as_of) VALUES (:e, 'T1', 'not-registered', 'fv1', 'beat', "
                "CAST(:p AS jsonb), 0.5, '[]', '{}')"
            ), {"e": world["a"], "p": json.dumps(PROBS)})  # fmt: skip


@pytest.mark.req("ER-01-AC2", "ER-02-AC2")
@pytest.mark.code("src/earnings/api/middleware.py", "src/earnings/api/services.py")
def test_a_ticker_with_no_transcript_or_not_in_the_universe_is_logged_and_stores_nothing(
    client, world, worker, request_log
):
    def stored():
        with worker.connect() as conn:
            return conn.execute(text("SELECT count(*) FROM prediction")).scalar_one()

    before = stored()
    no_transcript = client.get("/v1/predictions/NOP")
    unknown = client.get("/v1/predictions/ZZZ")
    assert (no_transcript.status_code, unknown.status_code) == (404, 404)
    assert any(
        f"request_id={no_transcript.headers['X-Request-ID']} " in line and "status=404" in line
        for line in request_log
    )
    assert any(
        f"request_id={unknown.headers['X-Request-ID']} " in line and "status=404" in line
        for line in request_log
    )
    assert stored() == before  # no prediction was stored by either request


@pytest.mark.req("FR-07-AC2")
@pytest.mark.code("src/earnings/api/connection.py", "src/earnings/api/services.py")
def test_with_the_database_down_every_data_endpoint_is_503_and_with_redis_down_only_the_job_is(
    client, world, monkeypatch
):
    from earnings.api import connection, services

    reads = ("/v1/predictions/SYN", "/v1/predictions/SYN/history", "/v1/universe",
             "/v1/evaluation/metrics?model=full", "/v1/predictions/SYN/explanation")  # fmt: skip

    def redis_down(job):
        raise ConnectionError("redis down")

    monkeypatch.setattr(services, "enqueue", redis_down)
    for path in reads:  # Redis down: reads are not affected
        assert client.get(path).status_code in (200, 404), path
    assert client.post("/v1/predictions/SYN/explanation/jobs").status_code == 503

    def database_down():
        raise OperationalError("SELECT 1", {}, Exception("connection refused"))

    monkeypatch.setattr(connection, "get_engine", lambda role="api": database_down())
    for path in reads:
        r = client.get(path)
        assert r.status_code == 503, path
        assert r.json()["message"] == "Service temporarily unavailable."
        assert "data" not in r.json(), path  # no partial result


TABLE_FEATURES = {  # the FR-24 table, each row to the registry columns that hold it
    "finbert scores": ["finbert_positive", "finbert_negative", "finbert_neutral"],
    "sentiment trajectory": ["sentiment_trajectory"],
    "uncertainty score": ["uncertainty_score"],
    "negation frequency": ["negation_frequency"],
    "question count": ["question_count"],
    "forward-guidance ratio": ["forward_guidance_ratio"],
    "q&a sentiment delta": ["qa_sentiment_delta"],
    "q&a only": ["qa_net_sentiment", "qa_hedge_rate"],
    "sentiment surprise": ["sentiment_surprise"],
    "surprise trend": ["surprise_trend"],
    "margins and growth": ["revenue_growth", "gross_margin", "operating_margin"],
    "surprise dispersion": ["surprise_dispersion"],
    "price momentum": ["price_momentum"],
}


@pytest.mark.req("FR-24-AC1")
@pytest.mark.code("src/earnings/feature_registry.csv", "src/earnings/features.py")
def test_every_feature_of_the_fr_24_table_is_registered_with_a_source_and_an_as_of_rule():
    from earnings import features as ft

    reg = ft.registry()  # refuses an empty source, an empty as-of rule or an unknown source tag
    names = set(reg)
    for row, columns in TABLE_FEATURES.items():
        for c in columns:
            held = [n for n in names if n == c or n.endswith("_" + c)]
            assert held, f"{row}: no registry column for {c}"
            assert all(reg[n].source and reg[n].as_of for n in held)
    # the sector row is not registered, and its drop is recorded in the decision log (C-29)
    assert not [n for n in names if "sector" in n or "peer" in n]
    log = SRC.parents[1] / "docs" / "decision-log.md"
    if not log.exists():
        from requirement_support import not_tested

        not_tested("NEEDS REPO", "the test image does not hold docs")
    assert re.search(r"^\| C-29 \| \*\*Sector scoring off", log.read_text("utf-8"), re.M)


@pytest.mark.req("ER-04-AC1", "FR-07-AC1")
@pytest.mark.code("src/earnings/api/services.py", "src/earnings/api/repositories.py")
def test_a_failed_refresh_puts_the_warning_in_the_prediction_response(client, world, worker):
    note = "Data refresh failed on {}. Showing the last stored result."

    def insert(job, status, day):
        with worker.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO ingestion_run (job_name, source, status, started_at, ended_at) "
                    "VALUES (:j, 'synthetic', :s, :d, :d)"
                ),
                {"j": job, "s": status, "d": day},
            )

    ok = client.get("/v1/predictions/SYN").json()
    assert not [w for w in ok["warnings"] if w.startswith("Data refresh failed")]
    insert("job-a", "failed", "2026-12-20T01:00:00+00:00")
    r = client.get("/v1/predictions/SYN")
    assert r.status_code == 200  # the stored result is still served
    assert note.format("2026-12-20") in r.json()["warnings"]
    assert r.json()["data"]["predictions"]
    insert("job-a", "succeeded", "2026-12-21T01:00:00+00:00")  # it has run well since
    again = client.get("/v1/predictions/SYN").json()
    assert not [w for w in again["warnings"] if w.startswith("Data refresh failed")]


@pytest.mark.req("DB-14-AC1")
@pytest.mark.code("scripts/explain_queries.py")
def test_the_stored_plans_of_the_six_named_queries_use_an_index_on_the_loaded_data():
    """Reads the record that `scripts/explain_queries.py` wrote from the loaded database. A table
    of 110 rows (ticker_history) is read in full because that is cheaper; the record shows the
    index is used when the full read is switched off. The sentence table is never read in full."""
    path = SRC.parents[1] / "audits" / "evidence" / "wave-8.1" / "explain_queries.json"
    if not path.exists():
        from requirement_support import not_tested

        not_tested("NEEDS REPO", "the test image does not hold audits")
    record = json.loads(path.read_text("utf-8"))
    assert record["sentences"] > 1_000_000  # the loaded 100-company data
    assert len(record["queries"]) == 6
    for name, q in record["queries"].items():
        assert not [n for n in q["nodes"] if n == "Seq Scan on transcript_sentence"], name
        natural = [n for n in q["nodes"] if "Index" in n]
        if not natural:  # a small table: the index must still exist and be usable
            assert q["rows_in_table"] < 1000, name
            assert [n for n in q["nodes_with_seq_scan_off"] if "Index" in n], name
