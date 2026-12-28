"""The prediction endpoints (Wave 4.1): layers, envelope, validation, errors, history, universe
(Product API-01 to API-05, EP-01, EP-06, EP-10, ER-01 to ER-03, ER-14, FR-01, FR-09, FR-20, FR-21;
API and Serving SV-01 to SV-05, SV-07, SV-14). Every company, event, model and prediction is
SYNTHETIC."""

import ast
import hashlib
import json
import logging
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from earnings import eda, split
from earnings.api import artefacts, main, metrics, repositories, services
from test_events import _transcript

API = Path(__file__).resolve().parents[1] / "src" / "earnings" / "api"
CO1, CO2, CO3 = "0000000001", "0000000002", "0000000003"
PROBS = {"miss": 0.2, "in-line": 0.3, "beat": 0.5}
FEATURES = [  # SYNTHETIC: five contributions, so that "top three" has something to cut
    {"feature": f"f{i}", "value": float(i), "shap": s, "direction": "toward beat"}
    for i, s in enumerate([0.05, -0.4, 0.3, 0.1, -0.2])
]


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    return get_engine("worker")


@pytest.fixture
def client(test_db):
    artefacts.reset()
    metrics.reset()
    return TestClient(main.app)


def seed_company(engine, cid, name, tickers):
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO company VALUES (:c, :n)"), {"c": cid, "n": name})
        for t, a, b in tickers:
            conn.execute(
                text("INSERT INTO ticker_history (company_id, ticker, valid_from, valid_to) "
                     "VALUES (:c, :t, :a, :b)"),
                {"c": cid, "t": t, "a": a, "b": b},
            )  # fmt: skip


def seed_event(engine, cid, i, day, sue, announced=None):
    tid = _transcript(engine, cid, i, day, f"api{cid}{i}")
    reason = None if sue is not None else "SYNTHETIC: no EPS filing yet"
    with engine.begin() as conn:
        return conn.execute(
            text(
                "INSERT INTO earnings_event (company_id, transcript_id, transcript_date, "
                "information_date, announcement_date, release_accession, eps_basis, label_route, "
                "sue, sue_reason, differences_used, splits_applied, incomplete, status) VALUES "
                "(:c, :t, :d, :d, :n, :a, 'diluted', 'time-series', :s, :r, 8, 0, false, "
                "'included') RETURNING event_id"
            ),
            {
                "c": cid,
                "t": tid,
                "d": day,
                "n": announced or day,
                "a": f"api{cid}{i}",
                "s": sue,
                "r": reason,
            },
        ).scalar_one()


def seed_model(engine, version="run-1", folder=None):
    """A registered model. With `folder`, a SYNTHETIC model file is written there and its real
    checksum stored, so the artefact check (SV-08) passes; without it the check fails."""
    checksum = "a" * 64
    if folder is not None:
        folder.mkdir(parents=True, exist_ok=True)
        body = b'{"SYNTHETIC": "' + version.encode() + b'"}'
        (folder / artefacts.MODEL_FILE).write_bytes(body)
        checksum = hashlib.sha256(body).hexdigest()
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO model_version (model_version, feature_set_version, trained_on_from, "
                 "trained_on_to, training_event_count, metrics, calibration, artefact_path, "
                 "checksum, seed, owner, purpose) VALUES (:m, 'fv1', '2015-01-05', '2021-12-20', "
                 "1768, '{}', '{}', :p, :h, 1, 'John', 'SYNTHETIC')"),
            {"m": version, "h": checksum, "p": str(folder) if folder else "/x"},
        )  # fmt: skip


def seed_prediction(engine, event_id, point="T0", cls="beat", version="run-1", warnings=()):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO prediction (event_id, prediction_point, model_version, "
                 "feature_set_version, predicted_class, probabilities, confidence, top_features, "
                 "input_as_of) VALUES (:e, :p, :m, 'fv1', :c, CAST(:pr AS jsonb), :cf, "
                 "CAST(:tf AS jsonb), CAST(:ia AS jsonb))"),
            {"e": event_id, "p": point, "m": version, "c": cls, "pr": json.dumps(PROBS),
             "cf": max(PROBS.values()), "tf": json.dumps(FEATURES),
             "ia": json.dumps({"transcript": "2024-01-02T00:00:00Z", "warnings": list(warnings)})},
        )  # fmt: skip


def freeze(engine, low=-0.25, high=0.25):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO threshold_freeze (low, high, clip_low, clip_high, window_from, "
                 "window_to, events, code_version, record) VALUES (:l, :h, -3, 3, '2015-01-01', "
                 "'2021-12-31', 1, 'synthetic', 'SYNTHETIC')"),
            {"l": low, "h": high},
        )  # fmt: skip


@pytest.fixture
def world(worker, tmp_path):
    """Company 1 (ticker SYN) with three events and T0 predictions, a T1 on the newest; company 2
    renamed OLD to NEW; company 3 in the universe with no prediction."""
    seed_company(worker, CO1, "Synthetic One", [("SYN", date(2010, 1, 1), None)])
    seed_company(worker, CO2, "Synthetic Two", [("OLD", date(2010, 1, 1), date(2020, 1, 1)),
                                                ("NEW", date(2020, 1, 1), None)])  # fmt: skip
    seed_company(worker, CO3, "Synthetic Three", [("NOP", date(2010, 1, 1), None)])
    seed_model(worker, folder=tmp_path / "run-1")
    freeze(worker)
    ids = {
        "a": seed_event(worker, CO1, 1, date(2023, 2, 1), 0.9),  # beat
        "b": seed_event(worker, CO1, 2, date(2023, 5, 1), -0.9),  # miss
        "c": seed_event(worker, CO1, 3, date(2023, 8, 1), None),  # outcome unknown: Pending
        "far": seed_event(worker, CO1, 4, date(2999, 1, 1), None),  # cutoff not passed
        "two": seed_event(worker, CO2, 1, date(2023, 3, 1), 0.0),
    }
    for k in ("a", "b", "c", "far", "two"):
        seed_prediction(worker, ids[k], warnings=["Limited history"] if k == "c" else ())
    seed_prediction(worker, ids["c"], "T1")
    return ids


@pytest.mark.req("API-04", "SV-04", "FR-22", "FR-01", "SV-03-AC2", "FR-01-AC2", "EP-01-AC1")
@pytest.mark.code("src/earnings/api/services.py", "src/earnings/api/routes.py")
def test_the_latest_prediction_has_the_envelope_and_a_separate_labelled_t1_item(client, world):
    r = client.get("/v1/predictions/syn")  # the ticker is not case sensitive
    assert r.status_code == 200
    body = r.json()
    assert set(body) == {"data", "warnings", "model_version"} and body["model_version"] == "run-1"
    data = body["data"]
    assert (data["ticker"], data["company"]) == ("SYN", "Synthetic One")
    assert data["event"]["event_id"] == world["c"]  # the newest event whose cutoff has passed
    items = {p["prediction_point"]: p for p in data["predictions"]}
    assert set(items) == {"T0", "T1"}
    assert (
        items["T0"]["label"] == "pre-call forecast" and items["T1"]["label"] == "post-call nowcast"
    )
    assert sum(items["T0"]["probabilities"].values()) == pytest.approx(1.0)
    assert items["T0"]["confidence"] == max(items["T0"]["probabilities"].values())
    assert "transcript" in items["T0"]["input_as_of"]  # the as-of times are in the response
    assert (
        "Limited history" in body["warnings"]
        and "Sector comparison unavailable." in body["warnings"]
    )
    assert r.json() == client.get("/v1/predictions/SYN").json()  # the same answer twice (FR-01)


@pytest.mark.req("FR-01", "FR-21", "FR-01-AC1", "FR-04-AC1", "EP-01-AC1", "FR-21-AC1")
@pytest.mark.code("src/earnings/api/services.py")
def test_three_features_largest_first_and_the_evidence_base_of_the_model(client, world):
    data = client.get("/v1/predictions/SYN").json()["data"]
    top = data["predictions"][0]["top_features"]
    assert [f["shap"] for f in top] == [-0.4, 0.3, -0.2]  # by size, three of the five
    eb = data["evidence_base"]
    assert (eb["training_window_from"], eb["training_window_to"]) == ("2015-01-05", "2021-12-20")
    assert (eb["test_window_from"], eb["test_window_to"]) == ("2023-01-01", "2024-12-31")
    assert eb["training_events"] == 1768 and eb["last_retrained"]
    assert services.TEST_WINDOW == split.PARTS["test"]  # the window is the split's


@pytest.mark.req("SV-03", "SV-05", "SV-03-AC1")
@pytest.mark.code("src/earnings/api/repositories.py")
def test_a_renamed_ticker_resolves_to_one_company_and_the_old_one_still_does(client, world):
    for ticker in ("NEW", "OLD"):
        body = client.get(f"/v1/predictions/{ticker}").json()
        assert body["data"]["company"] == "Synthetic Two"
    assert client.get("/v1/predictions/NEW").json()["data"]["event"]["event_id"] == world["two"]


@pytest.mark.req("ER-01", "ER-02", "ER-03", "FR-20-AC1", "FR-20-AC2", "ER-03-AC2")
@pytest.mark.code("src/earnings/api/services.py")
def test_no_transcript_unknown_ticker_and_bad_format_have_their_messages_and_statuses(
    client, world, monkeypatch
):
    r = client.get("/v1/predictions/NOP")
    assert (
        r.status_code == 404 and r.json()["message"] == "No transcript available for this ticker."
    )
    r = client.get("/v1/predictions/ZZZ")
    assert r.status_code == 404 and r.json()["message"] == "Ticker not in universe."
    assert client.get("/v1/predictions/BRK.B").status_code == 404  # a dot is allowed: looked up

    # bad formats are refused before any lookup: a lookup would fail the test
    def boom(*a, **k):
        raise AssertionError("a lookup was made")

    monkeypatch.setattr(repositories, "ticker_known", boom)
    for bad in ("AB$", "ABCDEFGHIJK", "A B"):
        r = client.get(f"/v1/predictions/{bad}")
        assert r.status_code == 422 and r.json()["message"] == "Invalid ticker format."


@pytest.mark.req("API-03-AC1", "API-02-AC1")
@pytest.mark.code("src/earnings/api/errors.py", "src/earnings/api/main.py")
def test_every_error_has_code_message_and_request_id_and_unversioned_paths_are_404(client, world):
    cases = [
        client.get("/v1/predictions/ZZZ"), client.get("/v1/predictions/AB$"),
        client.get("/predictions/SYN"), client.get("/v1/nothing"), client.get("/universe"),
        client.get("/v1/predictions/SYN/history?from=not-a-date"),
    ]  # fmt: skip
    assert [c.status_code for c in cases] == [404, 422, 404, 404, 404, 422]
    for c in cases:
        body = c.json()
        assert set(body) == {"code", "message", "request_id"}, body
        assert body["request_id"] == c.headers["X-Request-ID"]
    assert client.get("/health").status_code in (200, 503)  # /health stays unversioned


@pytest.mark.req("SV-07", "FR-09-AC1", "FR-09-AC2", "API-05-AC1", "SV-07-AC1", "EP-06-AC1")
@pytest.mark.code("src/earnings/api/services.py", "src/earnings/api/repositories.py")
def test_history_has_the_realised_outcome_or_pending_and_is_paginated(client, world):
    r = client.get("/v1/predictions/SYN/history")
    body = r.json()
    assert r.status_code == 200 and body["total"] == 4 and body["page"] == 1
    rows = {x["event_id"]: x for x in body["data"]}
    assert rows[world["a"]]["realised_outcome"] == "beat"
    assert rows[world["b"]]["realised_outcome"] == "miss"
    assert rows[world["c"]]["realised_outcome"] == "Pending"
    assert rows[world["far"]]["realised_outcome"] == "Pending"
    assert [x["announcement_date"] for x in body["data"]] == sorted(
        (x["announcement_date"] for x in body["data"]), reverse=True
    )  # newest first
    # a range of two events
    r = client.get("/v1/predictions/SYN/history?from=2023-01-01&to=2023-06-30")
    assert [x["event_id"] for x in r.json()["data"]] == [world["b"], world["a"]]
    # a page of two, and the link to the next
    r = client.get("/v1/predictions/SYN/history?page_size=2").json()
    assert len(r["data"]) == 2 and r["next"] == "/v1/predictions/SYN/history?page=2&page_size=2"
    r2 = client.get(r["next"]).json()
    assert len(r2["data"]) == 2 and r2["next"] is None
    assert {x["event_id"] for x in r["data"]} | {x["event_id"] for x in r2["data"]} == set(
        x["event_id"] for x in body["data"])  # fmt: skip
    # a request for 500 rows gets 100 as the page size
    assert client.get("/v1/predictions/SYN/history?page_size=500").json()["page_size"] == 100


@pytest.mark.req("SV-05")
@pytest.mark.code("src/earnings/api/services.py")
def test_history_input_is_checked_before_any_lookup(client, world, monkeypatch):
    def boom(*a, **k):
        raise AssertionError("a lookup was made")

    monkeypatch.setattr(repositories, "ticker_known", boom)
    cases = (("from=2023-06-01&to=2023-01-01", "invalid_range"), ("page=0", "invalid_page"),
             ("page_size=0", "invalid_page"))  # fmt: skip
    for query, code in cases:
        r = client.get(f"/v1/predictions/SYN/history?{query}")
        assert r.status_code == 422 and r.json()["code"] == code, query
    r = client.get("/v1/predictions/AB$/history?from=2023-06-01&to=2023-01-01")
    assert r.json()["code"] == "invalid_ticker"  # the ticker is looked at first


@pytest.mark.req("EP-10", "EP-10-AC1")
@pytest.mark.code("src/earnings/api/repositories.py")
def test_the_universe_lists_the_tickers_held_today_with_names(client, world):
    body = client.get("/v1/universe").json()
    assert set(body) == {"data", "warnings", "model_version"}
    assert body["data"] == [
        {"ticker": "NEW", "name": "Synthetic Two"},
        {"ticker": "NOP", "name": "Synthetic Three"},
        {"ticker": "SYN", "name": "Synthetic One"},
    ]  # OLD ended in 2020


@pytest.mark.req("SV-14-AC1", "ER-14", "ER-14-AC2")
@pytest.mark.code("src/earnings/api/errors.py")
def test_a_database_failure_gives_the_er_14_message_the_part_and_a_logged_request_id(
    client, world, monkeypatch
):
    logged = []

    class Capture(logging.Handler):
        def emit(self, record):
            logged.append(record.getMessage())

    handler = Capture()
    logging.getLogger("earnings.request").addHandler(handler)

    def down(*a, **k):
        raise OperationalError("SELECT secret_table", {}, Exception("connection refused host=db"))

    monkeypatch.setattr(repositories, "ticker_known", down)
    try:
        r = client.get("/v1/predictions/SYN")
    finally:
        logging.getLogger("earnings.request").removeHandler(handler)
    body = r.json()
    assert r.status_code == 503
    assert body["message"] == "Service temporarily unavailable." and body["part"] == "postgres"
    assert set(body) == {"code", "message", "request_id", "part"}
    assert "secret_table" not in r.text and "Traceback" not in r.text and "host=db" not in r.text
    assert any(f"request_id={body['request_id']}" in line and "error=database" in line
               for line in logged)  # fmt: skip


def imports_of(path):
    tree = ast.parse(path.read_text("utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module.split(".")[0])
    return names


@pytest.mark.req("SV-01-AC1", "SV-02-AC1")
@pytest.mark.code("src/earnings/api")
def test_the_api_has_no_model_or_data_source_code_and_no_query_outside_the_repository():
    heavy = {"torch", "transformers", "spacy", "xgboost", "sklearn", "numpy", "pandas", "shap"}
    sources = {"yfinance", "requests", "httpx", "edgar"}
    for path in API.glob("*.py"):
        names = imports_of(path)
        assert not names & heavy, f"{path.name} imports {names & heavy}"
        assert not names & sources, f"{path.name} imports {names & sources}"
        text_ = path.read_text("utf-8")
        assert "earnings.clients" not in text_ and "earnings.finbert" not in text_, path.name
        if path.name in ("routes.py", "services.py", "schemas.py", "errors.py"):
            assert "execute(" not in text_ and "SELECT " not in text_ and "text(" not in text_, (
                path.name
            )
    routes = (API / "routes.py").read_text("utf-8")
    assert "repositories" not in routes  # a route calls a service, never the repository


@pytest.mark.req("API-01-AC1", "API-02")
@pytest.mark.code(
    "src/earnings/api/routes.py", "src/earnings/api/main.py", "src/earnings/api/schemas.py"
)
def test_the_specification_is_generated_and_lists_every_endpoint_under_v1(client):
    spec = client.get("/openapi.json").json()
    assert set(spec["paths"]) == {
        "/health", "/metrics", "/v1/predictions/{ticker}", "/v1/predictions/{ticker}/history",
        "/v1/universe", "/v1/evaluation/metrics", "/v1/predictions/{ticker}/explanation",
        "/v1/predictions/{ticker}/explanation/jobs", "/v1/jobs/{job_id}",
    }  # fmt: skip
    schemas_ = spec["components"]["schemas"]
    assert {"PredictionResponse", "HistoryResponse", "UniverseResponse", "ErrorBody"} <= set(
        schemas_
    )


@pytest.mark.req("SV-07")
@pytest.mark.code("src/earnings/api/services.py")
def test_the_outcome_class_rule_is_the_analysis_rule():
    for sue in (-5.0, -0.25, -0.2499, 0.0, 0.25, 0.2501, 5.0):
        assert services.class_of(sue, -0.25, 0.25) == eda.class_of(sue, -0.25, 0.25)


@pytest.mark.req("SV-03")
@pytest.mark.code("src/earnings/api/repositories.py")
def test_when_an_event_has_two_stored_predictions_the_newest_is_served(
    client, world, worker, tmp_path
):
    seed_model(worker, "run-2", folder=tmp_path / "run-2")
    seed_prediction(worker, world["c"], "T0", cls="miss", version="run-2")
    body = client.get("/v1/predictions/SYN").json()
    t0 = next(p for p in body["data"]["predictions"] if p["prediction_point"] == "T0")
    assert (t0["model_version"], t0["predicted_class"]) == ("run-2", "miss")
    assert body["model_version"] == "run-2"


@pytest.mark.req("SV-03")
@pytest.mark.code("src/earnings/api/repositories.py")
def test_the_cutoff_is_the_earlier_of_the_call_day_and_the_announcement_day(client, world, worker):
    # SYNTHETIC: the call was held in 2023 but the filing is dated far ahead, so the cutoff day is
    # the call day and has passed
    early = seed_event(worker, CO1, 9, date(2023, 11, 1), 0.0, announced=date(2999, 6, 1))
    seed_prediction(worker, early)
    assert client.get("/v1/predictions/SYN").json()["data"]["event"]["event_id"] == early


@pytest.mark.req("ER-13", "SV-14")
@pytest.mark.code("src/earnings/api/services.py")
def test_a_prediction_whose_model_is_not_on_record_is_not_served(client, world, monkeypatch):
    monkeypatch.setattr(repositories, "model_record", lambda conn, version: None)
    r = client.get("/v1/predictions/SYN")
    assert r.status_code == 503 and r.json()["message"] == "Service temporarily unavailable."
    assert r.json()["part"] == "model"
