"""The dashboard, Wave 6.2: the explanation (Frontend UX-03, UX-04, UX-09; Product SCR-04, ER-11,
ER-12), the history page (SCR-05, ER-10) and the evaluation page (UX-07, SCR-06).

The API is a stub with SYNTHETIC answers. The clock is a variable, so polling is tested without
waiting.
"""

import pytest

from dashboard import app as dash_app
from dashboard import timing
from test_dashboard import NO_EXPLANATION, Response, body, page, shown

DISCLAIMER = "This is not investment advice. It describes what a statistical model used."
SUMMARY = "The model used the tone of the earlier call."


def explanation(status="complete", verification="verified", claims=None, **kw):
    claims = claims if claims is not None else [
        {"feature": "f1", "direction": "toward beat",
         "statement": "The model used the positive tone of the earlier call.",
         "reason": "passed the rank, sign, citation, value and leak checks",
         "citations": [{"id": "S1", "text": "Orders improved a little.",
                        "call_date": "2023-01-15"}]},
    ]  # fmt: skip
    data = {"job_id": 5, "status": status, "failure_reason": None, "message": None,
            "verification_status": verification if status == "complete" else None,
            "summary": SUMMARY if status == "complete" else None,
            "claims": claims if status == "complete" else [], "prompt_version": "explanation_v1",
            "model_version": "gemini-3.5-flash-lite", "disclaimer": DISCLAIMER}  # fmt: skip
    data.update(kw)
    return Response(200, {"data": data, "warnings": []})


@pytest.fixture
def clock(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(timing, "now", lambda: now[0])
    return now


JOB = Response(202, {"job_id": 5, "status": "pending"})


@pytest.mark.req("UX-03-AC1")
@pytest.mark.code("src/dashboard/app.py", "src/dashboard/timing.py")
def test_a_job_that_completes_after_six_seconds_shows_the_three_states(monkeypatch, clock):
    def status(session):  # pending until six seconds after the start, then complete
        started = session.started
        return explanation("pending") if clock[0] - started < 6 else explanation()

    session_holder = {}

    def explain(session):
        session_holder["s"] = session
        if not hasattr(session, "started"):
            return NO_EXPLANATION
        return status(session)

    at, session = page(
        monkeypatch,
        Response(200, body()),
        routes={"/explanation/jobs": JOB, "/explanation": explain},
    )
    assert at.button(key="explain")  # nothing requested yet
    session.started = clock[0]
    at.button(key="explain").click().run()
    assert any(i.value == "The explanation is being generated." for i in at.info)  # pending
    clock[0] += 3
    at.run()
    assert any(i.value == "The explanation is being generated." for i in at.info)  # still pending
    clock[0] += 3  # six seconds
    at.run()
    assert not any(i.value == "The explanation is being generated." for i in at.info)
    assert "The model used the positive tone" in shown(at)  # complete
    assert session.calls[-1]["method"] == "get"


@pytest.mark.req("UX-03")
@pytest.mark.code("src/dashboard/app.py", "src/dashboard/client.py")
def test_starting_a_job_posts_with_the_short_timeout_and_the_job_stays_in_the_session(
    monkeypatch, clock
):
    routes = {"/explanation/jobs": JOB, "/explanation": NO_EXPLANATION}
    at, session = page(monkeypatch, Response(200, body()), routes=routes)
    at.button(key="explain").click().run()
    post = next(c for c in session.calls if c["method"] == "post")
    assert post["timeout"] == 5.0 and post["url"].endswith("/v1/predictions/SYN/explanation/jobs")
    assert at.session_state["expl"]["started"] == clock[0]  # kept for the polling limit


@pytest.mark.req("UX-03")
@pytest.mark.code("src/dashboard/app.py")
def test_after_120_seconds_the_page_stops_checking_and_says_so(monkeypatch, clock):
    pending = explanation("pending")
    at, session = page(monkeypatch, Response(200, body()), routes={"/explanation": pending})
    clock[0] += 119
    at.run()
    checked = len(session.calls)
    clock[0] += 2  # past 120 seconds
    at.run()
    assert len(session.calls) == checked  # no automatic call any more
    assert any(w.value == dash_app.SLOW for w in at.warning)
    at.button(key="check").click().run()
    assert len(session.calls) > checked  # the user can still ask once


@pytest.mark.req("UX-04-AC1", "SCR-04-AC1", "UI-03-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_each_claim_shows_its_label_reason_cited_sentence_date_and_status(monkeypatch, clock):
    at, _ = page(monkeypatch, Response(200, body()), routes={"/explanation": explanation()})
    text_ = shown(at)
    for part in ("The model used the positive tone of the earlier call.", "f1: toward beat",
                 "Reason: passed the rank", "Verification: verified", "Orders improved a little.",
                 "From the call of 2023-01-15", SUMMARY):  # fmt: skip
        assert part.replace("_", "") in text_.replace("\\", ""), part
    assert not any("Partially verified" in w.value for w in at.warning)
    assert DISCLAIMER in [i.value for i in at.info]


@pytest.mark.req("ER-11-AC1", "UX-04-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_a_partially_verified_explanation_says_so_at_the_top(monkeypatch, clock):
    partial = explanation(verification="partially verified")
    at, _ = page(monkeypatch, Response(200, body()), routes={"/explanation": partial})
    assert any(w.value.startswith("Partially verified") for w in at.warning)


@pytest.mark.req("ER-12-AC1", "UX-03")
@pytest.mark.code("src/dashboard/app.py")
def test_a_failed_job_shows_the_stated_message_and_reason_and_keeps_the_prediction(
    monkeypatch, clock
):
    failed = explanation("failed", failure_reason="budget reached",
                         message="Explanation could not be generated.")  # fmt: skip
    at, _ = page(monkeypatch, Response(200, body()), routes={"/explanation": failed})
    assert [e.value for e in at.error] == ["Explanation could not be generated."]
    assert "Reason: budget reached" in [c.value for c in at.caption]
    assert at.header[0].value == "SYN: Synthetic One" and len(at.metric) == 2  # the card is there


@pytest.mark.req("ER-12-AC1")
@pytest.mark.code("src/dashboard/app.py", "src/dashboard/client.py")
def test_a_job_that_cannot_be_started_is_the_one_503_message(monkeypatch, clock):
    at, _ = page(monkeypatch, Response(200, body()),
                 routes={"/explanation/jobs": Response(503, {"code": "service_unavailable"}),
                         "/explanation": NO_EXPLANATION})  # fmt: skip
    at.button(key="explain").click().run()
    assert "Service temporarily unavailable." in [e.value for e in at.error]


@pytest.mark.req("UX-09-AC1", "SR-11-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_a_cited_sentence_over_the_display_limit_is_clipped_and_nothing_else_is_shown(
    monkeypatch, clock
):
    long = "Orders improved. " * 40  # 680 characters
    claims = [{"feature": "f1", "direction": "toward beat", "statement": "A claim.", "reason": "ok",
               "citations": [{"id": "S1", "text": long, "call_date": "2023-01-15"}]}]  # fmt: skip
    at, _ = page(
        monkeypatch, Response(200, body()), routes={"/explanation": explanation(claims=claims)}
    )
    shown_texts = [t.value for t in at.text if "Orders improved" in t.value]
    assert len(shown_texts) == 1
    assert shown_texts[0].endswith("(shortened)")
    assert len(shown_texts[0]) <= dash_app.DISPLAY_LIMIT_CHARS + len(" ... (shortened)")
    # nothing but the cited sentence carries transcript words, and no call asks for a transcript
    assert "transcript" not in " ".join(t.value for t in at.text).lower().replace(
        "input transcript", ""
    )


@pytest.mark.req("UX-09", "SR-11-AC1")
@pytest.mark.code("src/dashboard/app.py", "src/earnings/source_register.csv")
def test_the_display_limit_is_the_one_in_the_source_register():
    from earnings import licensing as lic

    limits = {r["dataset_id"]: r["display_limit_chars"] for r in lic.datasets()}
    assert int(limits["transcripts_hf"]) == dash_app.DISPLAY_LIMIT_CHARS == 300


@pytest.mark.req("UX-03")
@pytest.mark.code("src/dashboard/app.py")
def test_a_stored_explanation_is_found_on_lookup_with_no_button(monkeypatch, clock):
    at, session = page(monkeypatch, Response(200, body()), routes={"/explanation": explanation()})
    assert [b for b in at.button if b.key == "explain"] == []  # nothing left to request
    assert "The model used the positive tone" in shown(at)
    assert not [c for c in session.calls if c["method"] == "post"]


# ---- the history page --------------------------------------------------------------------------


def history(page_no=1, total=45, rows=None):
    rows = rows if rows is not None else [
        {"event_id": 1, "announcement_date": "2023-02-01", "predicted_at": "2023-01-30T00:00:00Z",
         "predicted_class": "beat", "confidence": 0.5, "realised_outcome": "beat",
         "model_version": "run-1"},
        {"event_id": 2, "announcement_date": "2023-05-01", "predicted_at": "2023-04-30T00:00:00Z",
         "predicted_class": "miss", "confidence": 0.6, "realised_outcome": "Pending",
         "model_version": "run-1"},
    ]  # fmt: skip
    return Response(200, {"data": rows, "warnings": [], "model_version": "run-1", "page": page_no,
                          "page_size": 20, "total": total, "next": None})  # fmt: skip


def open_history(at):
    at.sidebar.radio[0].set_value("History").run()
    return at


@pytest.mark.req("SCR-05-AC1", "ER-10-AC1")
@pytest.mark.code("src/dashboard/app.py", "src/dashboard/client.py")
def test_the_history_table_shows_date_class_confidence_outcome_and_pending(monkeypatch, clock):
    at, session = page(monkeypatch, Response(200, body()), routes={"/history": history()})
    open_history(at)
    table = next(t.value for t in at.table if "Realised outcome" in t.value.columns)
    assert list(table.columns) == ["Announced", "Predicted class", "Confidence", "Realised outcome"]
    assert list(table["Realised outcome"]) == ["beat", "Pending."]
    assert list(table["Confidence"]) == ["50.0%", "60.0%"]
    assert "Page 1 of 3, 45 predictions." in [c.value for c in at.caption]
    assert session.calls[-1]["url"].endswith("/history?page=1&page_size=20")


@pytest.mark.req("SCR-05-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_the_history_page_controls_move_between_pages(monkeypatch, clock):
    at, session = page(monkeypatch, Response(200, body()), routes={"/history": history()})
    open_history(at)
    assert (
        at.button[1].disabled is True or at.button[0].disabled is True
    )  # no page before the first
    nxt = next(b for b in at.button if b.label == "Next page")
    nxt.click().run()
    assert session.calls[-1]["url"].endswith("/history?page=2&page_size=20")
    assert not next(b for b in at.button if b.label == "Previous page").disabled


@pytest.mark.req("SCR-05-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_a_history_failure_is_the_one_message_and_an_empty_history_says_so(monkeypatch, clock):
    at, _ = page(
        monkeypatch, Response(200, body()), routes={"/history": Response(503, {"code": "x"})}
    )
    open_history(at)
    assert [e.value for e in at.error] == ["Service temporarily unavailable."]
    at, _ = page(monkeypatch, Response(200, body()), routes={"/history": history(rows=[], total=0)})
    open_history(at)
    assert "No past predictions are stored for this ticker." in shown(at)


# ---- the evaluation page -----------------------------------------------------------------------


def row(model, point, metric, value, low=None, high=None, route="time-series"):
    return {"report_id": 1, "model_version": model, "prediction_point": point, "metric": metric,
            "value": value, "low": low, "high": high, "label_route": route,
            "created_at": "2026-12-03T20:32:00Z"}  # fmt: skip


def report(model, brier, accuracy=0.5, headline=None, available=True, warnings=()):
    rows = []
    if available:
        for point in ("T0", "T1"):
            rows.append(row(model, point, "brier", brier, brier - 0.02, brier + 0.02))
            rows.append(row(model, point, "accuracy", accuracy, accuracy - 0.04, accuracy + 0.04))
        if headline is not None:
            rows.append(row(model, "T0", "headline:brier:full_minus_tabular", *headline))
    data = {"model": model, "available": available, "rows": rows, "context": []}
    return Response(200, {"data": data, "warnings": list(warnings), "model_version": model})


def evaluation_routes(headline=(0.0150, 0.0024, 0.0276)):
    return {
        "model=majority": report("baseline:majority", 0.70, 0.41),
        "model=previous": report("baseline:previous", 0.66, 0.50),
        "model=consensus": report(
            "baseline:consensus",
            0,
            available=False,
            warnings=["Consensus-revision baseline unavailable: none held."],
        ),  # fmt: skip
        "model=tabular": report("run-tab", 0.588, 0.519),
        "model=full": report(
            "run-full",
            0.603,
            0.483,
            headline=headline,
            warnings=["Not promoted to serving: no reviewer sign-off is recorded for run-full."],
        ),  # fmt: skip
    }


def open_evaluation(monkeypatch, routes):
    at, session = page(monkeypatch, Response(200, body()), routes=routes)
    at.sidebar.radio[0].set_value("Evaluation").run()
    assert not at.exception, [e.value for e in at.exception]
    return at, session


@pytest.mark.req("UX-07-AC1", "FR-06-AC3", "MD-21-AC1")
@pytest.mark.code("src/dashboard/app.py", "src/dashboard/client.py")
def test_a_full_model_that_loses_to_the_baseline_is_stated_in_plain_words(monkeypatch, clock):
    at, _ = open_evaluation(monkeypatch, evaluation_routes())
    statements = [t.value for t in at.text if "scored worse" in t.value]
    assert statements == [
        "Before the call, the full model scored worse than the tabular-only model on brier "
        "(difference +0.0150, 95% interval 0.0024 to 0.0276)."
    ]
    first = next(t.value for t in at.table if "Model" in t.value.columns)
    assert list(first["Model"]) == [
        "Majority class", "Previous class", "Consensus revision",
        "Tabular features only", "Full model (text and tabular)",
    ]  # fmt: skip
    # the baselines come before the full model, and every row has the same cells in the same format
    assert (
        first["brier"][4] == "0.603 [0.583, 0.623]" and first["brier"][3] == "0.588 [0.568, 0.608]"
    )
    assert first["brier"][2] == "unavailable"


@pytest.mark.req("UX-07-AC1")
@pytest.mark.code("src/dashboard/app.py")
@pytest.mark.parametrize(
    ("headline", "words"),
    [
        ((-0.0150, -0.0276, -0.0024), "scored better"),
        ((0.001, -0.01, 0.012), "no clear difference"),
    ],
)
def test_a_win_and_a_tie_are_stated_with_the_same_prominence(monkeypatch, clock, headline, words):
    at, _ = open_evaluation(monkeypatch, evaluation_routes(headline))
    assert [t.value for t in at.text if "tabular-only model" in t.value and words in t.value]


@pytest.mark.req("UX-07-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_the_page_shows_the_unpromoted_warning_the_consensus_reason_and_what_it_cannot_show(
    monkeypatch, clock
):
    at, _ = open_evaluation(monkeypatch, evaluation_routes())
    warnings = [w.value.replace("\\", "") for w in at.warning]
    assert any("Not promoted to serving" in w for w in warnings)
    assert any("Consensus-revision baseline unavailable" in w for w in warnings)
    assert any("calibration plot" in i.value for i in at.info)
    assert any("Label route: time-series" in c.value.replace("\\", "") for c in at.caption)


@pytest.mark.req("UX-07-AC1")
@pytest.mark.code("src/dashboard/client.py", "src/dashboard/app.py")
def test_when_no_report_is_stored_the_page_says_so(monkeypatch, clock):
    none = Response(404, {"code": "no_report", "message": "x", "request_id": "r"})
    at, _ = open_evaluation(
        monkeypatch,
        {f"model={m}": none for m in ("majority", "previous", "consensus", "tabular", "full")},
    )
    assert [e.value for e in at.error] == ["No evaluation report is stored for this model."]


def _tables(at):
    return [t.value for t in at.table if "Model" in t.value.columns]


@pytest.mark.req("FR-29-AC1", "FR-29-AC2", "FR-06-AC1", "TR-01-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_the_t1_result_has_its_own_labelled_table_with_the_same_rows_metrics_and_intervals(
    monkeypatch, clock
):
    at, _ = open_evaluation(monkeypatch, evaluation_routes())
    titles = [s.value for s in at.subheader if s.value.startswith("Results")]
    assert titles == [
        "Results before the call (pre-call forecast)",
        "Results after the call (post-call nowcast, not a forecast)",
    ]
    t0, t1 = _tables(at)
    assert list(t0.columns) == list(t1.columns) and list(t0["Model"]) == list(t1["Model"])
    for needed in ("accuracy", "weighted f1", "auc three class", "auc beat against miss",
                   "brier", "precision at top 20"):  # fmt: skip
        assert needed in t0.columns, needed  # FR-06-AC1: the metrics of every model shown
    for table in (t0, t1):  # TR-01-AC1: a stored value is shown with its interval
        for column in ("accuracy", "brier"):
            for cell in table[column]:
                assert cell == "unavailable" or "[" in cell, (column, cell)
    # FR-29-AC2: the headline claim says which point it is about
    assert [t.value for t in at.text if t.value.startswith("Before the call")]


@pytest.mark.req("TR-01-AC1")
@pytest.mark.code("src/dashboard/app.py")
def test_a_stored_value_without_an_interval_is_shown_as_having_none():
    from dashboard import app

    assert app.interval({"value": 0.5, "low": None, "high": None}) == "0.500 (no interval stored)"
    assert app.interval({"value": 0.5, "low": 0.4, "high": 0.6}) == "0.500 [0.400, 0.600]"


@pytest.mark.req("FR-28-AC1", "FR-28-AC2")
@pytest.mark.code("src/dashboard/app.py")
def test_the_notice_is_shown_on_a_first_visit_and_can_be_reopened_from_every_view(monkeypatch):
    from streamlit.testing.v1 import AppTest

    from dashboard import client as api
    from test_dashboard import APP

    monkeypatch.setattr(api, "from_environment", lambda: api.ApiClient("http://api", "t", None))
    at = AppTest.from_file(APP, default_timeout=30).run()  # a first visit: nothing asked yet
    assert [i.value for i in at.info][:1] == [dash_app.DISCLAIMER]
    for view in ("Prediction", "History"):
        at.sidebar.radio[0].set_value(view).run()
        notice = [e for e in at.sidebar.expander if e.label == "Notice"]
        assert len(notice) == 1 and dash_app.DISCLAIMER in [m.value for m in notice[0].markdown]
