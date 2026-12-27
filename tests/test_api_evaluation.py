"""The evaluation endpoint (Wave 4.3): Product EP-07, FR-06; API and Serving SV-07; Modelling
MD-21 (the endpoint reads the stored report and never recomputes). Every report row, model name
and sign-off here is SYNTHETIC."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from earnings.api import artefacts, main, metrics, repositories, services

FULL_T0, FULL_T1, TAB_T0 = "synth-full-t0", "synth-full-t1", "synth-tab-t0"


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    return get_engine("worker")


@pytest.fixture
def client(test_db):
    artefacts.reset()
    metrics.reset()
    return TestClient(main.app)


def add(engine, version, point, metric, value, low=None, high=None):
    with engine.begin() as conn:
        return conn.execute(
            text("INSERT INTO evaluation_report (model_version, prediction_point, metric, value, "
                 "low, high, label_route) VALUES (:m, :p, :k, :v, :l, :h, 'SYNTHETIC') "
                 "RETURNING report_id"),
            {"m": version, "p": point, "k": metric, "v": value, "l": low, "h": high},
        ).scalar_one()  # fmt: skip


def sign(engine, version):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO signoff (subject_kind, subject, reviewer, signed_on, record) "
                 "VALUES ('model version', :m, 'Reviewer Two', '2026-12-03', 'SYNTHETIC')"),
            {"m": version},
        )  # fmt: skip


@pytest.fixture
def report(worker):
    """A SYNTHETIC stored report shaped like the one the report job writes."""
    ids = {
        "full_brier": add(worker, FULL_T0, "T0", "brier", 0.6031, 0.58, 0.62),
        "full_n": add(worker, FULL_T0, "T0", "n_full", 613),
        "full_t1": add(worker, FULL_T1, "T1", "accuracy", 0.524, 0.48, 0.56),
        "full_t1_n": add(worker, FULL_T1, "T1", "n_full", 613),
        "tab_brier": add(worker, TAB_T0, "T0", "brier", 0.5881, 0.57, 0.61),
        "tab_n": add(worker, TAB_T0, "T0", "n_tabular", 613),
        "major": add(worker, "baseline:majority", "T0", "accuracy", 0.413, 0.37, 0.45),
        "prev": add(worker, "baseline:previous", "T0", "accuracy", 0.498, 0.46, 0.54),
        "scored": add(worker, "baselines", "T0", "events_scored", 613),
        "resamples": add(worker, "report", "T0", "resamples", 1000),
    }
    return ids


@pytest.mark.req("EP-07-AC1", "MD-21", "FR-06", "MD-21-AC1")
@pytest.mark.code("src/earnings/api/services.py", "src/earnings/api/repositories.py")
def test_the_full_model_gives_its_stored_rows_with_their_ids_and_the_scored_events(client, report):
    r = client.get("/v1/evaluation/metrics", params={"model": "full"})
    assert r.status_code == 200
    body = r.json()
    rows = body["data"]["rows"]
    assert {x["model_version"] for x in rows} == {FULL_T0, FULL_T1}
    brier = next(x for x in rows if x["metric"] == "brier")
    assert (brier["report_id"], brier["value"], brier["low"], brier["high"]) == (
        report["full_brier"], 0.6031, 0.58, 0.62,
    )  # fmt: skip
    mine = ("full_brier", "full_n", "full_t1", "full_t1_n")
    assert {x["report_id"] for x in rows} == {report[k] for k in mine}
    assert {x["report_id"] for x in body["data"]["context"]} == {
        report["scored"],
        report["resamples"],
    }
    assert body["data"]["available"] is True
    assert body["model_version"] == f"{FULL_T0},{FULL_T1}"


@pytest.mark.req("EP-07-AC1", "FR-06")
@pytest.mark.code("src/earnings/api/services.py")
@pytest.mark.parametrize(
    ("model", "key", "version"),
    [("tabular", "tab_brier", TAB_T0), ("majority", "major", "baseline:majority"),
     ("previous", "prev", "baseline:previous")],
)  # fmt: skip
def test_each_baseline_gives_only_its_own_rows(client, report, model, key, version):
    body = client.get("/v1/evaluation/metrics", params={"model": model}).json()
    assert {x["model_version"] for x in body["data"]["rows"]} == {version}
    assert report[key] in {x["report_id"] for x in body["data"]["rows"]}


@pytest.mark.req("SV-07", "FR-06")
@pytest.mark.code("src/earnings/api/services.py")
def test_the_consensus_baseline_is_stated_unavailable_with_its_reason(client, report):
    r = client.get("/v1/evaluation/metrics", params={"model": "consensus"})
    assert r.status_code == 200
    body = r.json()
    assert body["data"] == {"model": "consensus", "available": False, "rows": [], "context": []}
    assert body["warnings"] == [services.CONSENSUS_REASON]


@pytest.mark.req("SV-07", "FR-06")
@pytest.mark.code("src/earnings/api/services.py")
def test_a_stored_consensus_report_would_be_served(client, worker, report):
    rid = add(worker, "baseline:consensus", "T0", "accuracy", 0.5)
    body = client.get("/v1/evaluation/metrics", params={"model": "consensus"}).json()
    assert [x["report_id"] for x in body["data"]["rows"]] == [rid]
    assert body["warnings"] == []


@pytest.mark.req("SV-07-AC2", "SV-05")
@pytest.mark.code("src/earnings/api/services.py")
@pytest.mark.parametrize("params", [{"model": "xgboost"}, {"model": "FULL"}, {}])
def test_an_unknown_or_missing_model_name_is_422_before_any_lookup(
    client, report, monkeypatch, params
):
    def no_lookup(*a, **k):
        raise AssertionError("looked up")

    for name in ("report_rows_of", "versions_marked", "signed_off"):
        monkeypatch.setattr(repositories, name, no_lookup)
    r = client.get("/v1/evaluation/metrics", params=params)
    assert r.status_code == 422
    assert r.json()["code"] in {"invalid_model", "invalid_request"}
    if params:
        assert r.json()["code"] == "invalid_model"


@pytest.mark.req("EP-07-AC1")
@pytest.mark.code("src/earnings/api/services.py")
def test_a_model_with_no_stored_report_is_404(client, test_db):
    r = client.get("/v1/evaluation/metrics", params={"model": "full"})
    assert (r.status_code, r.json()["code"]) == (404, "no_report")


@pytest.mark.req("ML-06", "EP-07-AC1")
@pytest.mark.code("src/earnings/api/services.py", "src/earnings/api/repositories.py")
def test_a_model_without_a_sign_off_is_reported_as_not_promoted(client, worker, report):
    body = client.get("/v1/evaluation/metrics", params={"model": "full"}).json()
    assert body["warnings"] == [services.NOT_PROMOTED.format(v) for v in (FULL_T0, FULL_T1)]
    sign(worker, FULL_T0)
    body = client.get("/v1/evaluation/metrics", params={"model": "full"}).json()
    assert body["warnings"] == [services.NOT_PROMOTED.format(FULL_T1)]
    assert (
        client.get("/v1/evaluation/metrics", params={"model": "majority"}).json()["warnings"] == []
    )


@pytest.mark.req("MD-21", "SV-01")
@pytest.mark.code("src/earnings/api/repositories.py")
def test_the_endpoint_writes_nothing_and_computes_no_metric(client, worker, report):
    with worker.connect() as conn:
        before = conn.execute(text("SELECT count(*) FROM evaluation_report")).scalar()
    client.get("/v1/evaluation/metrics", params={"model": "full"})
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM evaluation_report")).scalar() == before
    source = (services.__file__, repositories.__file__)
    for path in source:
        assert "earnings.metrics" not in open(path, encoding="utf-8").read()
