"""Operations and performance checks (Deployment DP-01 to DP-05; Project-Wide EQ-05, DO-01, DO-04;
Product NFR-01). Wave 7.3.

Two kinds of test. The tools (memory limits, backup, step records, the API's connection handling)
are tested directly with made-up numbers. The measured results are tested by reading the records of
the runs in audits/evidence/wave-7.3/: those tests check that the record exists, was a success, and
meets the requirement's number. They do not repeat the run, and they skip as NEEDS REPO in the CI
test container, which has no audits/ folder. Every figure in the records was measured on the
author's machine on the date in the record; the data behind the load test is SYNTHETIC.
"""

import importlib.util
import json
import re
import subprocess
import sys
import uuid
from datetime import datetime

import pytest
import yaml
from sqlalchemy import text

from requirement_support import not_tested, repo_path

EVIDENCE = "audits/evidence/wave-7.3/"
SERVICES = {"db", "redis", "migrate", "worker", "api", "dashboard"}
RUNBOOK_STEPS = {  # the steps of Deployment DP-05, and rollback (Project-Wide DO-04)
    "start", "stop", "reset", "rebuild-from-raw", "dump", "restore", "rerun-ingestion",
    "restart-worker", "rollback",
}  # fmt: skip
ROLLBACK_LIMIT_SECONDS = 600  # DO-04: back in service in 10 minutes


def _script(name):
    path = repo_path(f"scripts/{name}.py")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules.setdefault(name, module)
    spec.loader.exec_module(module)
    return module


def _record(name):
    return json.loads(repo_path(EVIDENCE + name).read_text(encoding="utf-8"))


def _runs():
    lines = repo_path(EVIDENCE + "runbook-runs.jsonl").read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines if line.strip()]


def _last_run(step):
    found = [r for r in _runs() if r["step"] == step]
    assert found, f"no record of the step {step!r}"
    return found[-1]


def _compose_limits():
    compose = yaml.safe_load(repo_path("docker-compose.yml").read_text(encoding="utf-8"))
    limits = {}
    for name, service in compose["services"].items():
        if service.get("profiles"):  # the test services are not part of the stack
            continue
        match = re.fullmatch(r"(\d+)m", str(service.get("mem_limit", "")))
        assert match, f"{name} has no mem_limit in MiB"
        limits[name] = int(match.group(1))
    return limits


# ---- DP-02: memory ----


@pytest.mark.req("DP-02")
@pytest.mark.code("scripts/measure_memory.py")
def test_the_memory_limit_rule_is_the_peak_times_1_25_up_to_the_next_128_mib():
    tool = _script("measure_memory")
    assert tool.limit_mib(100.0) == 128  # 125 -> 128
    assert tool.limit_mib(102.4) == 128  # 128.0 exactly
    assert tool.limit_mib(102.5) == 256  # just over
    assert tool.limit_mib(0.5) == 128
    assert tool.limit_mib(1000.0) == 1280  # 1250 -> 1280


@pytest.mark.req("DP-02")
@pytest.mark.code("scripts/measure_memory.py")
def test_the_limits_use_the_highest_peak_of_every_run_and_fold_in_one_off_containers(tmp_path):
    tool = _script("measure_memory")
    files = []
    for i, peaks in enumerate([{"worker": 300.0, "db": 50.0}, {"worker (run)": 900.0, "db": 70.0}]):
        path = tmp_path / f"r{i}.json"
        path.write_text(json.dumps({"peak_mib": peaks}))
        files.append(str(path))
    result = tool.limits(files)
    assert result["services"]["worker"] == {"peak_mib": 900.0, "limit_mib": 1152}
    assert result["services"]["db"] == {"peak_mib": 70.0, "limit_mib": 128}
    assert result["total_limit_mib"] == 1152 + 128
    assert result["within_ceiling"] is True
    big = tmp_path / "big.json"
    big.write_text(json.dumps({"peak_mib": {"worker": 7000.0}}))
    assert tool.limits([str(big)])["within_ceiling"] is False  # 8750 MiB is over 8 GiB


@pytest.mark.req("DP-02")
@pytest.mark.code("scripts/measure_memory.py")
def test_a_docker_stats_memory_reading_is_parsed_in_binary_and_decimal_units():
    tool = _script("measure_memory")
    assert tool.to_bytes("244.2MiB") == int(244.2 * 1024**2)
    assert tool.to_bytes("1GiB") == 1024**3
    assert tool.to_bytes("512kB") == 512_000
    with pytest.raises(ValueError):
        tool.to_bytes("lots")


@pytest.mark.req("DP-02-AC2")
@pytest.mark.code("scripts/measure_memory.py", "docker-compose.yml")
def test_dp_02_ac2_the_peak_memory_table_gives_every_service_a_limit_that_follows_the_rule():
    tool = _script("measure_memory")
    table = _record("memory-table.json")
    assert set(table["services"]) == SERVICES
    in_compose = _compose_limits()
    assert set(in_compose) == SERVICES  # no service is left without a limit
    for name, row in table["services"].items():
        assert row["peak_mib"] > 0, name
        assert row["limit_mib"] == tool.limit_mib(row["peak_mib"]), name
        assert in_compose[name] == row["limit_mib"], f"{name}: compose and table differ"
    assert sum(in_compose.values()) == table["total_limit_mib"]
    assert table["total_limit_mib"] <= 8 * 1024  # decision C-87; the machine gives WSL 9 GB


@pytest.mark.req("DP-02-AC1")
@pytest.mark.code("scripts/measure_memory.py", "scripts/ops_pipeline_run.sh")
def test_dp_02_ac1_the_pipeline_run_with_the_limits_on_finishes_with_no_out_of_memory_kill():
    run = _record("memory-limited-run.json")
    assert run["exit_code"] == 0
    assert run["oom_killed"] == []
    limits = _compose_limits()
    assert "worker (run)" in run["peak_mib"], "the scoring step did not run"
    for name, peak in run["peak_mib"].items():
        assert peak <= limits[name.removesuffix(" (run)")], f"{name} went over its limit"


# ---- DP-03: image ----


@pytest.mark.req("DP-03-AC1")
@pytest.mark.code("Dockerfile", "requirements.txt")
def test_dp_03_ac1_the_api_image_has_no_model_package_and_is_within_its_recorded_size():
    record = _record("api-image.json")
    assert record["model_packages_found"] == []
    assert set(record["checked_for"]) >= {"torch", "transformers", "spacy", "xgboost", "shap"}
    requirements = repo_path("requirements.txt").read_text(encoding="utf-8").lower()
    for package in record["checked_for"]:
        assert not re.search(rf"^{package}\b", requirements, re.M), package
    assert 0 < record["size_bytes"] < 1_000_000_000


@pytest.mark.req("DP-03-AC1")
@pytest.mark.code("Dockerfile")
def test_dp_03_ac1_the_image_on_this_host_is_not_larger_than_its_record():
    import os
    import shutil

    if os.environ.get("DOCKER_CHECKS") != "1" or not shutil.which("docker"):
        not_tested("NEEDS ENVIRONMENT", "set DOCKER_CHECKS=1 on a host with Docker")
    record = _record("api-image.json")
    size = subprocess.run(
        ["docker", "image", "inspect", record["image"], "--format", "{{.Size}}"],
        capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    assert int(size) <= record["size_bytes"], "the API image grew: record the new size and say why"


# ---- DP-04: backup and restore ----


@pytest.mark.req("DP-04")
@pytest.mark.code("scripts/db_backup.py")
def test_a_restore_refuses_a_database_name_that_does_not_end_in_restore():
    tool = _script("db_backup")
    for name in ("earnings", "earnings_test", "restore", "Earnings_restore", "x; DROP_restore"):
        with pytest.raises(SystemExit, match="refused"):
            tool.restore(None, "", tool.BACKUPS / "none.dump", name, keep=False)


@pytest.mark.req("DP-04-AC1", "OR-01-AC1")
@pytest.mark.code("scripts/db_backup.py")
def test_dp_04_ac1_the_restore_record_shows_every_table_with_matching_counts():
    record = _record("backup-restore-record.json")
    assert record["match"] is True
    assert record["differences"] == {}
    assert record["tables"] >= 20 and record["rows"] > 0
    assert record["scratch_database_dropped"] is True
    assert record["date_utc"].startswith("2026-")


# ---- DP-05, DO-04: runbook ----


@pytest.mark.req("DP-05")
@pytest.mark.code("scripts/run_step.py")
def test_a_step_record_holds_the_date_command_result_and_time_and_a_failure_is_recorded(tmp_path):
    tool = _script("run_step")
    record = tmp_path / "runs.jsonl"
    marker = uuid.uuid4().hex
    assert tool.main([str(record), "ok-step", "--limit-seconds", "60", "--", "echo", marker]) == 0
    assert (
        tool.main([str(record), "bad-step", "--", sys.executable, "-c", "raise SystemExit(3)"]) == 3
    )
    ok, bad = (json.loads(line) for line in record.read_text().splitlines())
    assert ok["result"] == "ok" and ok["exit_code"] == 0 and ok["within_limit"] is True
    assert marker in ok["output_tail"][-1]
    datetime.strptime(ok["started_utc"], "%Y-%m-%d %H:%M:%S")
    assert bad["result"] == "FAILED" and bad["exit_code"] == 3 and bad["within_limit"] is None


@pytest.mark.req("DP-05-AC1", "DO-04-AC1", "DP-14-AC1")
@pytest.mark.code("scripts/run_step.py", "docs/runbook.md")
def test_dp_05_ac1_every_runbook_step_has_a_dated_record_of_a_successful_run():
    runbook = repo_path("docs/runbook.md").read_text(encoding="utf-8")
    assert len(re.findall(r"^## \d+\. ", runbook, re.M)) >= len(RUNBOOK_STEPS)
    for step in RUNBOOK_STEPS:
        record = _last_run(step)
        assert record["result"] == "ok" and record["exit_code"] == 0, step
        datetime.strptime(record["started_utc"], "%Y-%m-%d %H:%M:%S")
        assert record["seconds"] > 0, step
    rollback = _last_run("rollback")
    assert rollback["limit_seconds"] == ROLLBACK_LIMIT_SECONDS
    assert rollback["within_limit"] is True and rollback["seconds"] <= ROLLBACK_LIMIT_SECONDS


# ---- DO-01, DP-01: clean start ----


@pytest.mark.req("DP-01-AC2", "DO-01-AC1")
@pytest.mark.code("scripts/run_step.py", "README.md")
def test_dp_01_ac2_a_timed_start_from_a_clean_checkout_is_recorded_with_health_200():
    record = _last_run("clean-checkout-start")
    assert record["result"] == "ok" and record["seconds"] > 0
    assert any("health 200" in line for line in record["output_tail"])
    datetime.strptime(record["started_utc"], "%Y-%m-%d %H:%M:%S")


# ---- EQ-05, NFR-01: load test ----


def _check_report(report):
    assert report["requests"] == report["completed"] == 100
    assert report["warm_up_status"] == 200


@pytest.mark.req("EQ-05-AC1")
@pytest.mark.code(
    "scripts/load_test.py", "src/earnings/api/routes.py", "src/earnings/api/connection.py"
)
def test_eq_05_ac1_100_concurrent_requests_all_succeed_on_the_synthetic_data_runs():
    reports = [
        "load-test-spread.json", "load-test-spread-2.json", "load-test-spread-3.json",
        "load-test-spread-limited.json", "load-test-final.json", "load-test-final-2.json",
    ]  # fmt: skip
    for name in reports:
        report = _record(name)
        _check_report(report)
        assert report["mode"] == "spread"
        assert report["statuses"] == {"200": 100}, name
        assert report["all_ms"]["p95"] < report["target_p95_ms"] == 500, name


@pytest.mark.req("NFR-01-AC1", "SV-09-AC1")
@pytest.mark.code("scripts/load_test.py", "src/earnings/api/routes.py")
@pytest.mark.xfail(
    strict=True,
    reason="the newest load test on the full 100-company data gave p95 752.2 ms against 500 ms "
    "(27 December 2026). A request that stops at 'no transcript' took p95 597 ms on 28 December, "
    "so the cost is the fixed work of each request in one server process, not the data. John "
    "decides whether the target or the set-up changes (audit 28 December, F-1).",
)
def test_nfr_01_ac1_the_newest_full_data_load_test_has_p95_under_500_ms():
    report = _record("load-test-spread-limited-full.json")
    _check_report(report)
    assert report["all_ms"]["p95"] < report["target_p95_ms"] == 500


@pytest.mark.req("EQ-05-AC1")
@pytest.mark.code("scripts/load_test.py", "src/earnings/api/ratelimit.py")
def test_eq_05_ac1_100_requests_from_one_client_get_the_rate_limit_at_60():
    report = _record("load-test-single.json")
    _check_report(report)
    assert report["mode"] == "single"
    assert report["statuses"] == {"200": 60, "429": 40}  # decision C-79


# ---- the API's connection handling (the defect the load test found) ----


@pytest.mark.req("NFR-01")
@pytest.mark.code("src/earnings/api/connection.py")
def test_a_request_takes_no_pooled_connection_until_its_route_uses_one(test_db):
    import asyncio

    from earnings.api import connection as connection_module
    from earnings.db import get_engine

    pool = get_engine("api").pool

    async def scenario():
        generator = connection_module.connection()
        conn = await generator.__anext__()
        assert pool.checkedout() == 0  # the dependency alone holds nothing
        conn.execute(text("SELECT 1"))
        assert pool.checkedout() == 1
        await generator.aclose()
        assert pool.checkedout() == 0

    asyncio.run(scenario())


@pytest.mark.req("NFR-01")
@pytest.mark.code("src/earnings/api/routes.py", "src/earnings/api/connection.py")
def test_a_route_gives_its_connection_back_before_the_response_is_built_also_on_an_error(test_db):
    from earnings.api import routes
    from earnings.api.connection import LazyConnection
    from earnings.db import get_engine

    pool = get_engine("api").pool
    lazy = LazyConnection()

    @routes.released
    def route(conn, fail):
        conn.execute(text("SELECT 1"))
        assert pool.checkedout() == 1
        if fail:
            raise RuntimeError("route failed")
        return "body"

    assert route(conn=lazy, fail=False) == "body"
    assert pool.checkedout() == 0
    with pytest.raises(RuntimeError):
        route(conn=lazy, fail=True)
    assert pool.checkedout() == 0
