# ruff: noqa: F811  (the `world` fixture is imported from test_api_predictions)
"""Operability of the API (Wave 4.2, the parts with no open value): the artefact check, the fuller
/health, /metrics, and the bounds (API and Serving SV-08, SV-11, SV-12, SV-13; Product ER-13,
NFR-12, PL-03). Every company, model and prediction is SYNTHETIC."""

import logging
import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from earnings import train
from earnings.api import artefacts, main, metrics
from test_api_predictions import world  # noqa: F401  (the fixture)


@pytest.fixture
def client(test_db, monkeypatch):
    artefacts.reset()
    metrics.reset()
    main._reset_cache()
    monkeypatch.setattr(main, "_check_redis", lambda: "ok")  # the queue is not under test here
    monkeypatch.setattr(main, "_check_worker", lambda: "ok")
    return TestClient(main.app)


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    return get_engine("worker")


class Lines(logging.Handler):
    def __init__(self):
        super().__init__()
        self.lines = []

    def emit(self, record):
        self.lines.append(f"{record.levelname} {record.getMessage()}")


@pytest.mark.req("SV-08-AC1", "ER-13", "MD-23-AC1", "ER-13-AC2", "SV-08-AC2")
@pytest.mark.code("src/earnings/api/artefacts.py", "src/earnings/api/services.py")
def test_an_altered_artefact_stops_the_prediction_endpoint_and_fails_health(
    client, world, tmp_path
):
    assert artefacts.MODEL_FILE == train.MODEL_FILE
    assert client.get("/v1/predictions/SYN").status_code == 200
    assert client.get("/health").json()["checks"]["artefact"] == "ok"
    (tmp_path / "run-1" / artefacts.MODEL_FILE).write_bytes(b'{"altered": true}')
    artefacts.reset()
    main._reset_cache()
    log = Lines()
    logging.getLogger("earnings.request").addHandler(log)
    try:
        r = client.get("/v1/predictions/SYN")
        h = client.get("/health")
    finally:
        logging.getLogger("earnings.request").removeHandler(log)
    assert r.status_code == 503 and r.json()["message"] == "Service temporarily unavailable."
    assert r.json()["part"] == "artefact"
    assert h.status_code == 503 and h.json()["checks"]["artefact"] == "failed"
    assert h.json()["artefact"]["failed"] == ["run-1"]
    assert any(x.startswith("ERROR ") and "error=artefact" in x and "model_version=run-1" in x
               and "model.ubj" in x
               for x in log.lines)  # fmt: skip


@pytest.mark.req("SV-08")
@pytest.mark.code("src/earnings/api/artefacts.py")
def test_a_missing_artefact_fails_and_no_stored_prediction_is_not_a_failure(client, test_db):
    assert client.get("/health").json()["artefact"]["status"] == "none"
    assert artefacts.verify("/nowhere/at/all", "a" * 64) is False


@pytest.mark.req(
    "SV-12-AC1", "PL-03-AC1", "NFR-03", "SV-12-AC2", "EP-08-AC1", "ER-04-AC2", "FR-07-AC1"
)
@pytest.mark.code("src/earnings/api/main.py")
def test_health_lists_the_latest_transcript_date_per_ticker_and_the_ingestion_runs(
    client, world, worker
):
    with worker.begin() as conn:
        conn.execute(text("INSERT INTO ingestion_run (job_name, source, status, ended_at, "
                          "error_class) VALUES ('check-new-transcripts', 'synthetic', 'failed', "
                          "now(), 'SyntheticError')"))  # fmt: skip
    r = client.get("/health")
    body = r.json()
    assert body["ingestion"]["latest_transcript_date"]["SYN"] == "2999-01-01"
    assert body["ingestion"]["jobs"]["check-new-transcripts"]["status"] == "failed"
    assert r.status_code == 200  # a failed ingestion run never changes the HTTP status
    # no secret and no configuration value is in the body
    for name in ("POSTGRES_PASSWORD", "SEC_USER_AGENT", "DATABASE_URL", "WORKER_DB_PASSWORD",
                 "API_DB_PASSWORD", "MIGRATOR_DB_PASSWORD"):  # fmt: skip
        value = os.environ.get(name)
        if value and len(value) > 3:
            assert value not in r.text, name


@pytest.mark.req("SV-11-AC1", "NFR-12-AC1", "EP-09-AC1")
@pytest.mark.code("src/earnings/api/metrics.py", "src/earnings/api/middleware.py")
def test_metrics_count_by_route_template_and_never_name_a_ticker(client, world):
    client.get("/v1/predictions/SYN")
    client.get("/v1/predictions/ZZZ")
    client.get("/v1/predictions/SYN/history")
    body = client.get("/metrics").text
    assert 'route="/v1/predictions/{ticker}"' in body
    assert 'route="/v1/predictions/{ticker}/history"' in body
    assert "SYN" not in body and "ZZZ" not in body
    assert (
        'api_requests_total{method="GET",route="/v1/predictions/{ticker}",status="200"} 1' in body
    )
    assert 'status="404"} 1' in body
    assert (
        'api_request_seconds_bucket{method="GET",route="/v1/predictions/{ticker}",le="+Inf"} 2'
        in body
    )


@pytest.mark.req("SV-11")
@pytest.mark.code("src/earnings/api/metrics.py")
def test_the_histogram_counts_each_request_in_every_bucket_at_or_above_it():
    metrics.reset()
    metrics.observe("GET", "/x", 200, 0.03)
    metrics.observe("GET", "/x", 500, 0.7)
    body = metrics.render()
    assert 'api_request_seconds_bucket{method="GET",route="/x",le="0.025"} 0' in body
    assert 'api_request_seconds_bucket{method="GET",route="/x",le="0.05"} 1' in body
    assert 'api_request_seconds_bucket{method="GET",route="/x",le="1.0"} 2' in body
    assert 'api_errors_total{method="GET",route="/x"} 1' in body
    assert 'api_request_seconds_sum{method="GET",route="/x"} 0.730000' in body


@pytest.mark.req("SV-13-AC1", "SV-13-AC2")
@pytest.mark.code("src/earnings/api/middleware.py")
def test_an_oversized_body_is_refused_and_no_origin_is_allowed_across_sites(client, world):
    r = client.post("/v1/universe", content=b"x" * 5000)
    assert r.status_code == 413 and r.json()["code"] == "too_large"
    assert r.json()["request_id"] == r.headers["X-Request-ID"]
    r = client.get("/v1/universe", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in {k.lower() for k in r.headers}
    pre = client.options("/v1/universe", headers={
        "Origin": "https://evil.example", "Access-Control-Request-Method": "GET"})  # fmt: skip
    assert pre.status_code in (404, 405)
    assert "access-control-allow-origin" not in {k.lower() for k in pre.headers}
