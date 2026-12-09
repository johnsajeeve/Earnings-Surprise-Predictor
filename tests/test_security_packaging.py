"""Security and supply-chain checks (Project-Wide SP-05, SP-06; Deployment DP-06).

The two checks that need the Docker engine on the host (a planted key, the image history) run only
with DOCKER_CHECKS=1 on a host with Docker; elsewhere they are skipped as NEEDS ENVIRONMENT, never
counted as passed. The recorded host run is in audits/evidence/wave-7.2.md. Values are synthetic.
"""

import importlib.util
import logging
import os
import shutil
import uuid
from datetime import date, timedelta

import pytest

from requirement_support import not_tested, repo_path


def _script(name):
    path = repo_path(f"scripts/{name}.py")
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _needs_docker():
    if os.environ.get("DOCKER_CHECKS") != "1" or not shutil.which("docker"):
        not_tested("NEEDS ENVIRONMENT", "set DOCKER_CHECKS=1 on a host with Docker")


@pytest.mark.req("SP-06-AC2")
@pytest.mark.code("scripts/check_secret_scanner.py", ".github/workflows/ci.yml")
def test_the_scanner_ci_uses_fails_on_a_planted_key_and_is_quiet_without_one():
    _needs_docker()
    assert _script("check_secret_scanner").main() == 0


@pytest.mark.req("DP-06-AC2")
@pytest.mark.code("scripts/check_image_secrets.py", "Dockerfile")
def test_no_secret_value_of_the_env_file_is_in_the_history_or_config_of_any_image():
    _needs_docker()
    assert _script("check_image_secrets").main([]) == 0


@pytest.mark.req("DP-06")
@pytest.mark.code("scripts/check_image_secrets.py")
def test_the_image_check_finds_a_planted_value_and_never_prints_it():
    check = _script("check_image_secrets")
    # Made up at run time, so no key-shaped value is ever written in this file.
    first, second = f"x{uuid.uuid4().hex}", f"y{uuid.uuid4().hex}"
    env = "\n".join(
        [
            "# comment",
            f"POSTGRES_PASSWORD={first}",
            f"DB_API_PASSWORD='{second}'",
            "API_TOKEN_SECRET=",
            "SEC_USER_AGENT=a long contact string",
            "CAPTURE_CATCH_UP=false",
            "GEMINI_API_KEY=short",
        ]
    )
    secrets = check.secret_values(env)
    assert secrets == {  # only secret-looking names with a value of 8 or more characters
        "POSTGRES_PASSWORD": first,
        "DB_API_PASSWORD": second,
    }
    assert check.leaks(secrets, f"RUN echo {first} > /x") == ["POSTGRES_PASSWORD"]
    assert check.leaks(secrets, "RUN pip install something") == []


@pytest.mark.req("SP-05-AC2")
@pytest.mark.code("src/earnings/api/middleware.py", "docker-compose.yml", "Dockerfile")
def test_the_request_log_keeps_thirty_days_and_each_rollover_deletes_older_files(tmp_path):
    from earnings.api import middleware as mw

    assert mw.REQUEST_LOG_DAYS == 30
    handler = mw.add_file_handler(str(tmp_path))
    try:
        first = date(2026, 1, 1)
        for day in range(35):  # 35 daily files from an earlier run, SYNTHETIC
            (tmp_path / f"requests.log.{first + timedelta(days=day)}").write_text("old\n")
        logging.getLogger("earnings.request").info("request_id=x method=GET path=/ status=200")
        handler.doRollover()  # what happens at midnight UTC
        kept = sorted(p.name for p in tmp_path.glob("requests.log.*"))
        assert len(kept) == 30  # the newest 30 days
        assert f"requests.log.{first}" not in kept  # the oldest went
        assert (tmp_path / "requests.log").exists()
    finally:
        logging.getLogger("earnings.request").removeHandler(handler)
        handler.close()
    compose = repo_path("docker-compose.yml").read_text("utf-8")
    assert "REQUEST_LOG_DIR: /logs" in compose and "request_logs:/logs" in compose
    assert "chown app /logs" in repo_path("Dockerfile").read_text("utf-8")
