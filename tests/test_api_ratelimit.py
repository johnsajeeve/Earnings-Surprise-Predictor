"""The rate limit and the date span (API and Serving SV-05, SV-10; Product API-07, ER-05; values of
decision C-79). The Redis counter is replaced by a stand-in where a test needs a full window; the
real script is used by test_ingestion_framework's limiter tests."""

import logging

import pytest
import redis
from fastapi.testclient import TestClient

from earnings.api import main, ratelimit, services
from earnings.api.errors import ApiError


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.mark.req("API-07-AC1", "SV-10-AC1", "ER-05", "ER-05-AC2")
@pytest.mark.code("src/earnings/api/ratelimit.py", "src/earnings/api/middleware.py")
def test_over_the_limit_a_request_gets_429_with_retry_after(client, monkeypatch):
    calls = []

    def full(address):
        calls.append(address)
        return 12.3

    monkeypatch.setattr(ratelimit, "wait_for", full)
    r = client.get("/v1/universe")
    assert r.status_code == 429 and r.headers["Retry-After"] == "13"
    body = r.json()
    assert body["message"] == "Too many requests. Try again shortly."
    assert body["request_id"] == r.headers["X-Request-ID"]
    assert calls  # the limiter was asked
    calls.clear()
    monkeypatch.setattr(main, "_compute_health", lambda: ({"status": "ok"}, 200))
    main._reset_cache()
    assert client.get("/health").status_code == 200 and client.get("/metrics").status_code == 200
    assert calls == []  # /health and /metrics are not limited


@pytest.mark.req("SV-10-AC1", "SV-10-AC2")
@pytest.mark.code("src/earnings/api/ratelimit.py")
def test_redis_down_lets_the_request_through_and_logs_a_warning(monkeypatch):
    seen = []

    class Lines(logging.Handler):
        def emit(self, record):
            seen.append((record.levelname, record.getMessage()))

    h = Lines()
    logging.getLogger("earnings.request").addHandler(h)

    def down(address):
        raise redis.ConnectionError("refused")

    try:
        assert ratelimit.decide("/v1/universe", "10.0.0.1", down) == 0.0
    finally:
        logging.getLogger("earnings.request").removeHandler(h)
    assert any(level == "WARNING" and "rate_limit_unavailable" in m for level, m in seen)
    assert ratelimit.decide("/v1/universe", "10.0.0.1", lambda a: 0.0) == 0.0


@pytest.mark.req("SV-10", "SP-05")
@pytest.mark.code("src/earnings/api/ratelimit.py")
def test_the_values_are_the_approved_ones_and_the_address_is_hashed():
    assert (ratelimit.LIMIT, ratelimit.WINDOW_SECONDS) == (60, 60.0)
    key = ratelimit.client_key("192.168.1.20")
    assert "192.168" not in key and key == ratelimit.client_key("192.168.1.20")
    assert key != ratelimit.client_key("192.168.1.21")


@pytest.mark.req("SV-05-AC1")
@pytest.mark.code("src/earnings/api/services.py")
def test_a_range_over_ten_years_is_refused_and_ten_years_is_allowed():
    from datetime import date

    services.valid_range(date(2015, 1, 1), date(2024, 12, 31))
    services.valid_range(date(2015, 1, 1), None)
    with pytest.raises(ApiError, match="longer than 10 years"):
        services.valid_range(date(2010, 1, 1), date(2024, 12, 31))
