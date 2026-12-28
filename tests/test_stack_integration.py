"""Integration tests against the running Docker Compose stack (real Postgres, Redis, worker, API).

Start the stack first:  docker compose up -d --wait
These tests fail, not skip, if the stack is down. A skipped test would hide a BLOCKED state.

Traces to: Project-Wide SC-01 (Celery with Redis), Product API-01 and API-02, Product Section 13.
"""

import json
import os
import urllib.error
import urllib.request

import pytest

API_URL = os.environ.get("TEST_API_URL", "http://api:8000")


def _token():
    """A short-lived token signed with the stack's secret, read from the environment (SV-16)."""
    from datetime import timedelta

    from earnings.api import auth

    return auth.issue(auth.secret(), timedelta(minutes=5))


def _get(path, token=True):
    headers = {"Authorization": f"Bearer {_token()}"} if token else {}
    request = urllib.request.Request(API_URL + path, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as err:
        return err.code, err.read().decode()


@pytest.mark.req("NFR-04-AC1", "DP-01-AC1")
@pytest.mark.code("src/earnings/api/main.py", "docker-compose.yml")
def test_health_reports_all_services_ok():
    status, text = _get("/health")
    body = json.loads(text)
    assert status == 200, text
    assert body["checks"] == {"postgres": "ok", "redis": "ok", "worker": "ok", "artefact": "ok"}


@pytest.mark.req("SC-01")
@pytest.mark.code("src/earnings/celery_app.py", "src/earnings/tasks.py")
def test_celery_task_round_trip_through_redis_and_worker():
    from earnings.tasks import ping

    assert ping.delay().get(timeout=20) == "pong"


@pytest.mark.req("DP-01-AC1")
@pytest.mark.code("src/earnings/db.py", "docker-compose.yml")
def test_postgres_accepts_a_query_with_the_app_credentials():
    from sqlalchemy import text

    from earnings.db import get_engine

    with get_engine().connect() as conn:
        assert conn.execute(text("SELECT 1")).scalar() == 1


@pytest.mark.req("API-01-AC1")
@pytest.mark.code("src/earnings/api/main.py")
def test_openapi_specification_is_served_and_lists_health():
    status, text = _get("/openapi.json")
    assert status == 200
    assert "/health" in json.loads(text)["paths"]


@pytest.mark.req("API-02-AC1")
@pytest.mark.code("src/earnings/api/main.py")
def test_unknown_unversioned_path_returns_404():
    status, _ = _get("/not-a-real-path")
    assert status == 404


@pytest.mark.req("API-06-AC1", "SV-15-AC1")
@pytest.mark.code("src/earnings/api/auth.py", "docker-compose.yml")
def test_the_running_api_refuses_a_request_without_a_token_and_health_is_open():
    assert _get("/v1/universe", token=False)[0] == 401
    assert _get("/metrics", token=False)[0] == 401
    assert _get("/health", token=False)[0] == 200
