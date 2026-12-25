"""The demo token (Wave 4.3): API and Serving SV-15, SV-16; Product API-06; decisions C-40, C-80.
The secret and every token here are SYNTHETIC, made for the test."""

import base64
import json
import logging
import secrets
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace

import jwt
import pytest
from fastapi.testclient import TestClient

from earnings.api import auth, issue_token, main, middleware

# SYNTHETIC secrets, made fresh for each run so that none is written in the repository (SP-06)
KEY = secrets.token_hex(24)  # 48 bytes
OTHER_KEY = secrets.token_hex(24)


@pytest.fixture
def secret(monkeypatch):
    def use(value):
        monkeypatch.setattr(auth, "get_settings", lambda: SimpleNamespace(api_token_secret=value))

    use(KEY)
    return use


@pytest.fixture
def client(test_db, secret, monkeypatch):
    monkeypatch.setattr(main, "_check_postgres", lambda: "ok")
    monkeypatch.setattr(main, "_check_redis", lambda: "ok")
    monkeypatch.setattr(main, "_check_worker", lambda: "ok")
    monkeypatch.setattr(main, "_check_artefacts", lambda: {"status": "none"})
    monkeypatch.setattr(main, "_ingestion", lambda: {})
    main._reset_cache()
    yield TestClient(main.app)
    main._reset_cache()


def good(lifetime=timedelta(minutes=5)):
    return auth.issue(KEY.encode(), lifetime)


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def every_path():
    """Every route the app serves (the top-level routes and every path of the specification),
    path parameters filled in, plus paths that match none."""
    paths = {r.path for r in main.app.routes if hasattr(r, "path")} | set(
        main.app.openapi()["paths"]
    )
    filled = {p.replace("{ticker}", "AAPL") for p in paths}
    return sorted(filled | {"/not-a-real-path", "/v2/anything"})


@pytest.mark.req("API-06-AC1", "SV-15-AC1")
@pytest.mark.code("src/earnings/api/auth.py", "src/earnings/api/middleware.py")
def test_every_path_but_health_refuses_a_request_without_a_token(client):
    paths = every_path()
    assert {"/metrics", "/openapi.json", "/docs", "/v1/evaluation/metrics"} <= set(paths)
    for path in paths:
        r = client.get(path)
        if path == "/health":
            assert r.status_code == 200
            continue
        assert r.status_code == 401, path
        assert r.headers["WWW-Authenticate"] == "Bearer"
        body = r.json()
        assert (body["code"], body["message"]) == ("unauthorized", auth.MESSAGE)
        assert body["request_id"] == r.headers["X-Request-ID"]


def _forge(claims, key=KEY, algorithm="HS256"):
    return jwt.encode(claims, key, algorithm=algorithm)


def _now():
    return datetime.now(UTC)


def bad_tokens():
    now = _now()
    ok = good()
    head, payload, sig = ok.split(".")
    other_claims = (
        base64.urlsafe_b64encode(
            json.dumps({"sub": "owner", "iat": 0, "exp": 9_999_999_999}).encode()
        )
        .rstrip(b"=")
        .decode()
    )
    return {
        "expired": auth.issue(KEY.encode(), timedelta(minutes=5), now - timedelta(hours=1)),
        "altered payload": f"{head}.{other_claims}.{sig}",
        "altered signature": f"{head}.{payload}.{sig[:-2]}{'AA' if sig[-2:] != 'AA' else 'BB'}",
        "algorithm none": jwt.encode(
            {"sub": "owner", "iat": now, "exp": now + timedelta(minutes=5)}, None, algorithm="none"
        ),
        "another algorithm": _forge(
            {"sub": "owner", "iat": now, "exp": now + timedelta(minutes=5)}, algorithm="HS512"
        ),
        "another secret": _forge(
            {"sub": "owner", "iat": now, "exp": now + timedelta(minutes=5)}, key=OTHER_KEY
        ),
        "no expiry": _forge({"sub": "owner", "iat": now}),
        "another subject": _forge(
            {"sub": "someone", "iat": now, "exp": now + timedelta(minutes=5)}
        ),
        "not a token": "abc.def.ghi",
    }


@pytest.mark.req("SV-15-AC2", "API-06-AC1")
@pytest.mark.code("src/earnings/api/auth.py", "src/earnings/api/middleware.py")
def test_expired_altered_none_and_otherwise_wrong_tokens_are_refused(client):
    for name, token in bad_tokens().items():
        for path in ("/v1/universe", "/metrics"):
            r = client.get(path, headers=bearer(token))
            assert r.status_code == 401, (name, path)
    # a good token under another scheme or with no scheme, and a scheme with no token
    for header in ("Basic " + good(), "Token " + good(), "Bearer", "Bearer    ", good()):
        assert client.get("/metrics", headers={"Authorization": header}).status_code == 401


@pytest.mark.req("SV-15", "API-06")
@pytest.mark.code("src/earnings/api/auth.py", "src/earnings/api/middleware.py")
def test_a_good_token_is_let_through(client):
    token = good()
    assert client.get("/metrics", headers=bearer(token)).status_code == 200
    r = client.get("/v1/evaluation/metrics", params={"model": "nope"}, headers=bearer(token))
    assert (r.status_code, r.json()["code"]) == (422, "invalid_model")  # reached the route
    lower = {"authorization": f"bearer {token}"}
    assert client.get("/metrics", headers=lower).status_code == 200


@pytest.mark.req("SV-15")
@pytest.mark.code("src/earnings/api/auth.py", "src/earnings/api/middleware.py")
@pytest.mark.parametrize("value", ["", "x" * 31])  # 31 bytes: one short of RFC 7518 3.2
def test_with_no_usable_secret_every_protected_request_is_refused(client, secret, value):
    token = good()
    secret(value)
    r = client.get("/metrics", headers=bearer(token))
    assert (r.status_code, r.json()["part"]) == (503, "auth")
    assert client.get("/health").status_code == 200
    with pytest.raises(auth.NotConfigured):
        auth.issue(value.encode(), timedelta(minutes=5))


@pytest.mark.req("SV-16-AC2", "SV-16", "SP-06")
@pytest.mark.code("src/earnings/api/middleware.py", "src/earnings/api/auth.py")
def test_neither_the_token_nor_the_secret_reaches_a_log_or_a_response(client):
    records: list[str] = []

    class Keep(logging.Handler):
        def emit(self, record):
            records.append(self.format(record))

    handler = Keep()
    middleware.logger.addHandler(handler)
    root = logging.getLogger()
    root.addHandler(handler)
    try:
        token = good()
        bodies = []
        for path in ("/metrics", "/v1/evaluation/metrics?model=nope", "/health", "/nothing"):
            bodies.append(client.get(path, headers=bearer(token)).text)
        for bad in bad_tokens().values():
            bodies.append(client.get("/metrics", headers=bearer(bad)).text)
    finally:
        middleware.logger.removeHandler(handler)
        root.removeHandler(handler)
    assert len(records) >= 4
    text = "\n".join(records + bodies)
    for part in (token, token.split(".")[2], KEY):
        assert part not in text


@pytest.mark.req("SV-15")
@pytest.mark.code("src/earnings/api/issue_token.py", "src/earnings/api/auth.py")
def test_the_owner_command_needs_a_lifetime_and_prints_a_token_that_works(secret, capsys):
    with pytest.raises(SystemExit) as stop:
        issue_token.main([])  # no default lifetime
    assert stop.value.code == 2
    with pytest.raises(SystemExit):
        issue_token.main(["--hours", "0"])
    capsys.readouterr()
    assert issue_token.main(["--hours", "2"]) == 0
    token = capsys.readouterr().out.strip()
    auth.verify(token, KEY.encode())
    claims = jwt.decode(token, KEY, algorithms=["HS256"])
    assert claims["exp"] - claims["iat"] == 2 * 3600
    secret("")
    assert issue_token.main(["--hours", "2"]) == 2
    out = capsys.readouterr()
    assert out.out == "" and "API_TOKEN_SECRET" in out.err


@pytest.mark.req("SV-15")
@pytest.mark.code("src/earnings/api/auth.py")
def test_the_algorithm_is_fixed_and_a_lifetime_must_be_positive():
    assert auth.ALGORITHM == "HS256"
    assert jwt.get_unverified_header(good())["alg"] == "HS256"
    for lifetime in (timedelta(0), timedelta(seconds=-1)):
        with pytest.raises(ValueError):
            auth.issue(KEY.encode(), lifetime)
    assert auth.OPEN_PATHS == frozenset({"/health"})
