"""The dashboard, Wave 6.1: Frontend UX-01, UX-02, UX-05, UX-06, UX-12, UX-13; Product SCR-01 to
SCR-03 and the error states ER-01 to ER-07, ER-09, ER-13, ER-14 as the user sees them.

The API is a stub that returns SYNTHETIC responses shaped like the real ones; no test reaches a
server. The page is run with Streamlit's AppTest.
"""

import ast
import copy
from pathlib import Path

import pytest
import requests
from streamlit.testing.v1 import AppTest

import dashboard
from dashboard import client as api
from requirement_support import repo_path

SRC = Path(dashboard.__file__).parent
APP = str(SRC / "app.py")
TOKEN = "synthetic-dashboard-token"


class Response:
    def __init__(self, status, body=None, headers=None):
        self.status_code, self._body, self.headers = status, body, headers or {}

    def json(self):
        if self._body is None:
            raise ValueError("no body")
        return self._body


class Session:
    """Plays one reply (or raises one error) for the prediction, with a reply per URL part for the
    other calls, and records every call."""

    def __init__(self, play, routes=None):
        self.play, self.routes, self.calls = play, routes or {}, []

    def _answer(self, method, url, headers, timeout):
        self.calls.append({"method": method, "url": url, "headers": headers, "timeout": timeout})
        answer = self.play
        for key, value in self.routes.items():
            if key in url:
                answer = value(self) if callable(value) else value
                break
        if isinstance(answer, Exception):
            raise answer
        return answer

    def get(self, url, headers=None, timeout=None):
        return self._answer("get", url, headers, timeout)

    def post(self, url, headers=None, timeout=None):
        return self._answer("post", url, headers, timeout)


NO_EXPLANATION = Response(404, {"code": "no_explanation", "message": "x", "request_id": "r"})


def point(kind, cls="beat"):
    return {
        "prediction_id": 1 if kind == "T0" else 2, "prediction_point": kind,
        "predicted_class": cls, "probabilities": {"miss": 0.2, "in-line": 0.3, "beat": 0.5},
        "confidence": 0.5, "input_as_of": {"transcript": "2024-01-02T00:00:00Z", "warnings": []},
        "model_version": "run-1", "created_at": "2024-02-02T00:00:00Z",
        "label": "pre-call forecast" if kind == "T0" else "post-call nowcast",
        "top_features": [
            {"feature": "f1", "value": 0.5, "shap": 0.3, "direction": "toward beat"},
            {"feature": "f2", "value": None, "shap": -0.2, "direction": "away from beat"},
            {"feature": "f3", "value": 2.0, "shap": 0.1, "direction": "toward beat"},
        ],
    }  # fmt: skip


def body(points=("T0",), warnings=("Sector comparison unavailable.",)):
    return {
        "data": {
            "ticker": "SYN", "company": "Synthetic One",
            "event": {"period_end": "2023-12-31", "announcement_date": "2024-02-01"},
            "predictions": [point(k) for k in points],
            "evidence_base": {
                "training_window_from": "2015-01-05", "training_window_to": "2021-12-20",
                "test_window_from": "2023-01-01", "test_window_to": "2024-12-31",
                "training_events": 1768, "last_retrained": None,
            },
        },
        "warnings": list(warnings), "model_version": "run-1",
    }  # fmt: skip


def page(monkeypatch, play, ticker="syn", env=None, routes=None):
    merged = dict(routes or {})  # the caller's routes come first: the first match wins
    merged.setdefault("/explanation", NO_EXPLANATION)
    session = Session(play, merged)
    monkeypatch.setattr(
        api, "from_environment", lambda: api.ApiClient("http://api", TOKEN, session)
    )
    for k, v in (env or {}).items():
        monkeypatch.setenv(k, v)
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.text_input[0].input(ticker)
    at.button[0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    return at, session


def shown(at):
    """Every string the page shows."""
    out = []
    for kind in ("error", "warning", "info", "header", "subheader", "caption", "text", "markdown"):
        out += [str(e.value) for e in getattr(at, kind)]
    out += [str(e.value) for e in at.metric]
    out += [e.value.to_string() for e in at.table]
    return "\n".join(out)


# ---- UX-01 -------------------------------------------------------------------------------------


@pytest.mark.req("UX-01-AC2")
@pytest.mark.code("src/dashboard/app.py", "src/dashboard/client.py")
def test_the_dashboard_imports_no_database_model_feature_or_agent_code():
    banned = {"earnings", "sqlalchemy", "psycopg", "psycopg2", "alembic", "celery", "redis",
              "xgboost", "sklearn", "torch", "transformers", "spacy", "shap", "numpy"}  # fmt: skip
    for path in SRC.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            names = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                names = [node.module.split(".")[0]]
            assert not set(names) & banned, f"{path.name} imports {set(names) & banned}"


@pytest.mark.req("UX-01-AC1")
@pytest.mark.code("docker-compose.yml", "Dockerfile")
def test_the_dashboard_container_has_no_database_credentials_and_no_provider_key():
    lines = repo_path("docker-compose.yml").read_text("utf-8").splitlines()
    start = lines.index("  dashboard:")
    block = []
    for line in lines[start + 1 :]:
        if line and not line.startswith("   "):
            break
        block.append(line)
    text_ = "\n".join(block).upper()
    for forbidden in (
        "POSTGRES",
        "DB_",
        "PASSWORD",
        "DATABASE",
        "GEMINI",
        "<<:",
        "*COMMON",
        "*APP-ENV",
    ):
        assert forbidden not in text_, forbidden
    assert "API_BASE_URL" in text_ and "127.0.0.1" in text_  # the API address; local port only
    dockerfile = repo_path("Dockerfile").read_text("utf-8")
    stage = dockerfile.split("AS dashboard")[1].split("\nFROM ")[0]
    assert (
        "src/dashboard" in stage and "src/earnings" not in stage and "requirements.txt" not in stage
    )


# ---- UX-02 and the error states ------------------------------------------------------------------


@pytest.mark.req("ER-01-AC1", "FR-01-AC3")
@pytest.mark.code("src/dashboard/client.py", "src/dashboard/app.py")
def test_er_01_no_transcript(monkeypatch):
    at, _ = page(
        monkeypatch, Response(404, {"code": "no_transcript", "message": "x", "request_id": "r"})
    )
    assert [e.value for e in at.error] == ["No transcript available for this ticker."]


@pytest.mark.req("ER-04-AC1")
@pytest.mark.code("src/dashboard/client.py", "src/dashboard/app.py")
def test_er_04_a_failed_refresh_is_noted_beside_the_stored_result(monkeypatch):
    failed = {"ingestion": {"jobs": {
        "transcripts": {"status": "failed", "started_at": "2026-12-20T01:00:00Z",
                        "ended_at": "2026-12-20T01:05:00Z"},
        "prices": {"status": "succeeded", "started_at": None, "ended_at": "2026-12-21T01:00:00Z"},
    }}}  # fmt: skip
    at, _ = page(monkeypatch, Response(200, body()), routes={"/health": Response(200, failed)})
    assert "Data refresh failed on 2026-12-20. Showing the last stored result." in [
        e.value for e in at.warning
    ]
    assert "Synthetic One" in shown(at)  # the stored result is still shown
    ok = {"ingestion": {"jobs": {"prices": {"status": "succeeded", "ended_at": None}}}}
    at, _ = page(monkeypatch, Response(200, body()), routes={"/health": Response(200, ok)})
    assert not any("Data refresh failed" in str(e.value) for e in at.warning)
    at, _ = page(monkeypatch, Response(200, body()), routes={"/health": Response(503, None)})
    assert not any("Data refresh failed" in str(e.value) for e in at.warning)


@pytest.mark.req("ER-02-AC1")
@pytest.mark.code("src/dashboard/client.py", "src/dashboard/app.py")
def test_er_02_ticker_not_in_universe(monkeypatch):
    at, _ = page(
        monkeypatch, Response(404, {"code": "unknown_ticker", "message": "x", "request_id": "r"})
    )
    assert [e.value for e in at.error] == ["Ticker not in universe."]


@pytest.mark.req("ER-03-AC1", "SCR-01-AC1")
@pytest.mark.code("src/dashboard/client.py", "src/dashboard/app.py")
def test_er_03_a_bad_ticker_is_refused_before_any_call(monkeypatch):
    at, session = page(monkeypatch, Response(200, body()), ticker="BAD TICKER!")
    assert [e.value for e in at.error] == ["Invalid ticker format."]
    assert session.calls == []  # it never left the dashboard
    assert at.text_input[0].label == "Ticker" and at.button[0].label == "Show prediction"
    at, session = page(monkeypatch, Response(422, {"code": "invalid_ticker"}))
    assert [e.value for e in at.error] == ["Invalid ticker format."]


@pytest.mark.req("ER-05-AC1")
@pytest.mark.code("src/dashboard/client.py", "src/dashboard/app.py")
def test_er_05_rate_limit_message_and_retry_after(monkeypatch):
    at, _ = page(monkeypatch, Response(429, {"code": "rate_limited"}, {"Retry-After": "7"}))
    assert [e.value for e in at.error] == ["Too many requests. Try again shortly."]
    assert "Try again in 7 seconds." in [c.value for c in at.caption]


@pytest.mark.req("ER-13-AC1")
@pytest.mark.code("src/dashboard/client.py", "src/dashboard/app.py")
def test_er_13_artefact_fault_is_the_one_503_message_with_no_detail(monkeypatch):
    err = {"code": "service_unavailable", "message": "artefact checksum mismatch",
           "part": "artefact", "request_id": "r"}  # fmt: skip
    at, _ = page(monkeypatch, Response(503, err))
    assert [e.value for e in at.error] == ["Service temporarily unavailable."]
    assert "checksum" not in shown(at) and "artefact" not in shown(at)


@pytest.mark.req("ER-14-AC1", "UX-02")
@pytest.mark.code("src/dashboard/client.py", "src/dashboard/app.py")
@pytest.mark.parametrize(
    "play",
    [
        Response(503, {"code": "service_unavailable", "part": "queue"}),
        Response(500, None),
        Response(401, {"code": "unauthorised"}),  # a setup fault: the page does not explain it
        Response(200, ["not", "an", "object"]),
        requests.Timeout("http://api/secret-path timed out"),
        requests.ConnectionError("Traceback: secret detail"),
    ],
)
def test_er_14_every_other_failure_is_the_same_message_and_shows_no_exception(monkeypatch, play):
    at, _ = page(monkeypatch, play)
    assert [e.value for e in at.error] == ["Service temporarily unavailable."]
    page_text = shown(at)
    for leak in ("secret", "Traceback", "Timeout", "ConnectionError", TOKEN):
        assert leak not in page_text


@pytest.mark.req("UX-02")
@pytest.mark.code("src/dashboard/client.py")
def test_every_call_has_a_timeout_and_sends_the_token_in_the_header_only(monkeypatch):
    at, session = page(monkeypatch, Response(200, body()))
    call = session.calls[0]  # the prediction; the explanation lookup follows it
    assert call["timeout"] == 10.0 == api.READ_TIMEOUT_SECONDS  # decision C-84 (D-39)
    assert api.JOB_TIMEOUT_SECONDS == 5.0
    assert call["headers"] == {"Authorization": f"Bearer {TOKEN}"}
    assert call["url"] == "http://api/v1/predictions/SYN"  # upper case, under /v1
    assert TOKEN not in shown(at)


# ---- the card: SCR-02, SCR-03, UX-05, UX-06, UX-12, UX-13 ----------------------------------------


@pytest.mark.req("SCR-02-AC1", "FR-01-AC1", "FR-22-AC2", "FR-08-AC1", "ET-04-AC2", "FR-21-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_scr_02_the_card_shows_class_probabilities_confidence_evidence_as_of_and_the_notice(
    monkeypatch,
):
    at, _ = page(monkeypatch, Response(200, body()))
    text_ = shown(at)
    assert [m.value for m in at.metric] == ["beat", "50.0%"]
    for part in ("miss", "in-line", "20.0%", "30.0%", "transcript", "2024-01-02T00:00:00Z",
                 "trained on 1768 events from 2015-01-05 to 2021-12-20",
                 "not investment advice"):  # fmt: skip
        assert part in text_, part
    assert "last retrained not recorded" in text_
    assert [i.value for i in at.info][0].startswith("This is not investment advice")  # same view


@pytest.mark.req("SCR-03-AC1", "UI-02-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_scr_03_horizontal_bars_by_direction_and_the_same_numbers_as_a_table(monkeypatch):
    at, _ = page(monkeypatch, Response(200, body()))
    charts = at.get("vega_lite_chart")
    assert len(charts) == 1
    spec = charts[0].proto.spec
    assert '"color"' in spec and "direction" in spec  # coloured by direction
    table = next(t.value for t in at.table if "SHAP value" in t.value.columns)
    assert list(table["feature"]) == ["f1", "f2", "f3"]
    assert list(table["direction"]) == ["toward beat", "away from beat", "toward beat"]
    assert list(table["value"]) == ["0.5", "missing", "2"]  # a missing value says so


@pytest.mark.req("UX-05-AC1", "ER-06-AC1", "ER-07-AC1", "ER-09-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_every_warning_in_the_envelope_is_shown_none_collapsed(monkeypatch):
    warnings = ["Limited history", "Q&A analysis unavailable for this call.",
                "Sector comparison unavailable."]  # fmt: skip
    at, _ = page(monkeypatch, Response(200, body(warnings=warnings)))
    assert len(at.warning) == 3
    text_ = shown(at)
    for w in ("Limited history", "unavailable for this call", "Sector comparison unavailable"):
        assert w in text_.replace("\\", "")  # the escape characters are not part of the words
    at, _ = page(monkeypatch, Response(200, body(warnings=["Limited history", "Another one."])))
    assert len(at.warning) == 2


@pytest.mark.req("UX-06-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_t0_and_t1_are_two_labelled_cards_and_the_t1_one_says_it_is_not_a_forecast(monkeypatch):
    at, _ = page(monkeypatch, Response(200, body(points=("T1", "T0"))))
    cards = [s.value for s in at.subheader if s.value != "Explanation"]
    assert cards == ["Pre-call forecast", "Post-call nowcast"]
    assert [c.value for c in at.caption] == [
        "This uses the event's own transcript. It is not a forecast."
    ]
    assert len(at.metric) == 4  # a class and a confidence for each: never one number
    at, _ = page(monkeypatch, Response(200, body(points=("T0",))))
    cards = [s.value for s in at.subheader if s.value != "Explanation"]
    assert cards == ["Pre-call forecast"] and not at.caption


@pytest.mark.req("UX-12")
@pytest.mark.code("src/dashboard/app.py")
def test_the_card_says_how_many_events_the_model_rests_on(monkeypatch):
    at, _ = page(monkeypatch, Response(200, body()))
    assert "What this result rests on" in [m.value for m in at.markdown][0]
    assert "1768 events" in shown(at)


@pytest.mark.req("UX-13")
@pytest.mark.code("src/dashboard/app.py")
def test_the_report_link_shows_only_when_the_owner_has_set_a_web_address(monkeypatch):
    monkeypatch.delenv("REPORT_LINK", raising=False)
    at, _ = page(monkeypatch, Response(200, body()))
    assert not at.get("link_button")
    at, _ = page(monkeypatch, Response(200, body()), env={"REPORT_LINK": "javascript:alert(1)"})
    assert not at.get("link_button")  # only http and https
    at, _ = page(
        monkeypatch, Response(200, body()), env={"REPORT_LINK": "https://example.invalid/report"}
    )
    assert len(at.get("link_button")) == 1


@pytest.mark.req("UX-05")
@pytest.mark.code("src/dashboard/app.py")
def test_text_from_the_api_is_shown_as_the_characters_it_holds(monkeypatch):
    evil = copy.deepcopy(body())
    evil["data"]["company"] = "<b>Bold</b> [link](http://evil.example) *x*"
    evil["warnings"] = ["<script>alert(1)</script> [click](http://evil.example)"]
    at, _ = page(monkeypatch, Response(200, evil))
    for value in [h.value for h in at.header] + [w.value for w in at.warning]:
        assert "\\[" in value or "\\<" in value  # the Markdown and HTML characters are escaped
        assert "](" not in value.replace("\\]\\(", "")


@pytest.mark.req("UX-12-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_the_card_notes_missing_inputs_and_whether_the_company_left_the_index(monkeypatch):
    removed = body()
    removed["data"]["index_status"] = {"status": "left", "left_on": "2023-06-01"}
    at, _ = page(monkeypatch, Response(200, removed))
    text_ = shown(at)
    assert "This company left the index on 2023-06-01." in text_
    assert "Inputs missing for this result: f2." in text_  # the fixture's f2 has no value
    member = body()
    member["data"]["index_status"] = {"status": "member", "left_on": None}
    member["data"]["predictions"][0]["top_features"][1]["value"] = 1.0  # nothing missing now
    at, _ = page(monkeypatch, Response(200, member))
    assert "This company is in the index." in shown(at)
    assert "Inputs missing" not in shown(at)
    unknown = body()
    unknown["data"]["index_status"] = {"status": "unknown", "left_on": None}
    at, _ = page(monkeypatch, Response(200, unknown))
    assert "Index membership is not recorded for this company." in shown(at)
