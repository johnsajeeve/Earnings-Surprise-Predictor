"""The dashboard (Frontend UX-01 to UX-13; Product SCR-01 to SCR-03). Wave 6.1: the ticker box and
the prediction card. It talks to the API through `dashboard.client` and to nothing else.

Text that comes from the API is escaped before it is shown, so a string with Markdown or HTML in it
is displayed as the characters it holds (Explanation Agent AG-16, Project-Wide SP-03).
"""

import os
import re
from typing import Any

import pandas as pd
import streamlit as st

from dashboard import client as api
from dashboard import timing

DISCLAIMER = (
    "This is not investment advice. It describes what a statistical model used, not why a "
    "company's results or share price moved."
)  # Product FR-08, shown in the same view as the prediction
LABELS = {"T0": "Pre-call forecast", "T1": "Post-call nowcast"}  # decision C-17, UX-06
T1_NOTE = "This uses the event's own transcript. It is not a forecast."
POLL_SECONDS = 3  # decision C-84 (D-39): one check each 3 seconds ...
POLL_LIMIT_SECONDS = 120  # ... for at most 120 seconds
DISPLAY_LIMIT_CHARS = 300  # source register display_limit_chars (C-84); a test keeps them equal
SLOW = "This is taking longer than expected. Check again later."
FAILED = "Explanation could not be generated."  # Product ER-12
_SPECIAL = re.compile(r"([\\`*_{}\[\]<>()#+!|~$&-])")


def plain(value: Any) -> str:
    """Escape Markdown and HTML characters so API text is shown literally."""
    return _SPECIAL.sub(r"\\\1", str(value))


def percent(x: Any) -> str:
    try:
        return f"{float(x):.1%}"
    except (TypeError, ValueError):
        return "unavailable"


def feature_chart(top: list[dict[str, Any]]) -> None:
    """SCR-03: horizontal bars, coloured by direction, with the same numbers as a table."""
    if not top:
        st.write("No feature contributions are stored for this prediction.")
        return
    frame = pd.DataFrame(
        {
            "feature": [str(f["feature"]) for f in top],
            "SHAP value": [float(f["shap"]) for f in top],
            "direction": [str(f["direction"]) for f in top],
            "value": ["missing" if f.get("value") is None else f"{f['value']:.4g}" for f in top],
        }
    )
    st.bar_chart(frame, x="feature", y="SHAP value", color="direction", horizontal=True)
    st.table(frame)  # the data table alternative


def prediction_card(p: dict[str, Any]) -> None:
    point = str(p.get("prediction_point"))
    st.subheader(LABELS.get(point, "Prediction"))
    if point == "T1":
        st.caption(T1_NOTE)
    c1, c2 = st.columns(2)
    c1.metric("Predicted class", plain(p["predicted_class"]))
    c2.metric("Confidence", percent(p.get("confidence")))
    probs = p.get("probabilities") or {}
    st.table(
        pd.DataFrame({"class": list(probs), "probability": [percent(v) for v in probs.values()]})
    )
    feature_chart(p.get("top_features") or [])
    as_of = {k: v for k, v in (p.get("input_as_of") or {}).items() if k != "warnings"}
    if as_of:
        st.table(
            pd.DataFrame(
                {"input": [str(k) for k in as_of], "as of": [str(v) for v in as_of.values()]}
            )
        )
    st.text(f"Model {p.get('model_version', 'unknown')}, stored {p.get('created_at', 'unknown')}")


def index_note(index: dict[str, Any]) -> str:
    status = index.get("status")
    if status == "left":
        return f"This company left the index on {index.get('left_on')}."
    if status == "member":
        return "This company is in the index."
    return "Index membership is not recorded for this company."


def missing_inputs(predictions: list[dict[str, Any]]) -> list[str]:
    """The top features of any prediction whose value is missing (UX-12)."""
    names: list[str] = []
    for p in predictions:
        for f in p.get("top_features", []):
            if f.get("value") is None and f.get("feature") not in names:
                names.append(str(f.get("feature")))
    return names


def evidence_base(
    base: dict[str, Any],
    index: dict[str, Any] | None = None,
    predictions: list[dict[str, Any]] | None = None,
) -> None:
    """UX-12: what the result rests on."""
    st.markdown("**What this result rests on**")
    st.text(
        f"The model was trained on {base.get('training_events', 'an unknown number of')} events "
        f"from {base.get('training_window_from')} to {base.get('training_window_to')}, "
        f"last retrained {base.get('last_retrained') or 'not recorded'}. "
        f"Test window: {base.get('test_window_from')} to {base.get('test_window_to')}."
    )
    if index is not None:
        st.text(index_note(index))
    missing = missing_inputs(predictions or [])
    if missing:
        st.text("Inputs missing for this result: " + ", ".join(plain(m) for m in missing) + ".")


def refresh_failure(health: api.Reply | None) -> str | None:
    """ER-04: the note beside a stored result when the last data refresh failed, else None."""
    if health is None or not health.ok or not isinstance(health.data, dict):
        return None
    ingestion = health.data.get("ingestion") or {}
    jobs = ingestion.get("jobs") or {}
    ended = [
        str(j.get("ended_at") or "")[:10]
        for j in jobs.values()
        if isinstance(j, dict) and j.get("status") == "failed"
    ]
    if not ended:
        return None
    day = max(ended) or "an unknown date"
    return f"Data refresh failed on {day}. Showing the last stored result."


def show(reply: api.Reply) -> None:
    if not reply.ok or reply.data is None:
        st.error(reply.message or api.UNAVAILABLE)
        if reply.retry_after:
            st.caption(f"Try again in {reply.retry_after} seconds.")
        return
    body = reply.data
    data = body.get("data", {})
    st.info(DISCLAIMER)
    note = refresh_failure(st.session_state.get("health"))
    if note and note not in body.get("warnings", []):  # the API may already say it (FR-07-AC1)
        st.warning(note)  # ER-04
    st.header(plain(f"{data.get('ticker', '')}: {data.get('company', '')}"))
    event = data.get("event") or {}
    st.text(f"Period ending {event.get('period_end')}, announced {event.get('announcement_date')}")
    for warning in body.get("warnings", []):  # UX-05: every warning, none collapsed
        st.warning(plain(warning))
    for p in sorted(data.get("predictions", []), key=lambda x: x.get("prediction_point", "")):
        with st.container(border=True):
            prediction_card(p)
    evidence_base(
        data.get("evidence_base") or {}, data.get("index_status") or {}, data.get("predictions", [])
    )
    link = os.environ.get("REPORT_LINK", "")
    if re.match(r"^https?://", link):  # UX-13: the owner sets it; no link until then
        st.link_button("Report a wrong or disputed output", link)


# ---- the explanation (Wave 6.2: UX-03, UX-04, UX-09; SCR-04) -----------------------------------


def clip(sentence: str) -> str:
    """UX-09: a cited sentence over the display limit is shown clipped and says so. The stored
    sentence is not changed."""
    if len(sentence) <= DISPLAY_LIMIT_CHARS:
        return sentence
    return sentence[:DISPLAY_LIMIT_CHARS].rstrip() + " ... (shortened)"


def explanation_view(d: dict[str, Any]) -> None:
    status = d.get("status")
    if status in ("pending", "running"):
        st.info("The explanation is being generated.")
        return
    if status == "failed":
        st.error(d.get("message") or FAILED)  # ER-12; the prediction above stays on the page
        if d.get("failure_reason"):
            st.caption(plain(f"Reason: {d['failure_reason']}"))
        return
    if d.get("verification_status") == "partially verified":  # ER-11, UX-04: said at the top
        st.warning("Partially verified: some claims were removed because they failed a check.")
    if d.get("summary"):
        st.text(d["summary"])
    for claim in d.get("claims", []):
        with st.container(border=True):
            st.text(claim["statement"])
            st.caption(plain(f"{claim['feature']}: {claim['direction']}"))
            st.caption(plain(f"Reason: {claim['reason']}"))
            st.caption("Verification: verified")
            for cite in claim.get("citations", []):
                if cite.get("text"):
                    st.text(clip(str(cite["text"])))
                    st.caption(f"From the call of {cite.get('call_date')}")
                else:
                    st.caption("Supported by the figures behind this feature.")
    st.info(d.get("disclaimer") or DISCLAIMER)


def fetch_explanation(client: api.ApiClient, ticker: str) -> None:
    prev = st.session_state.get("expl") or {}
    started = prev.get("started") or timing.now()
    st.session_state["expl"] = {"reply": client.explanation(ticker), "started": started}


def waiting(state: dict[str, Any]) -> bool:
    reply = state.get("reply")
    status = reply.data.get("data", {}).get("status") if reply and reply.ok and reply.data else None
    return status in ("pending", "running")


def explanation_panel() -> None:
    ticker = st.session_state.get("shown_ticker")
    state = st.session_state.get("expl")
    if not ticker or not state:
        return
    client = api.from_environment()
    within = timing.now() - state["started"] < POLL_LIMIT_SECONDS
    if waiting(state) and within:
        fetch_explanation(client, ticker)  # one check; the fragment repeats it each 3 seconds
        state = st.session_state["expl"]
    reply = state["reply"]
    st.subheader("Explanation")
    if reply.kind == "no_explanation":
        st.write("No explanation has been requested for this prediction yet.")
        if st.button("Explain this prediction", key="explain"):
            started = client.start_job(ticker)
            if started.ok:
                st.session_state["expl"] = {"reply": None, "started": timing.now()}
                fetch_explanation(client, ticker)
                st.rerun()
            st.error(started.message or api.UNAVAILABLE)
        return
    if not reply.ok or reply.data is None:
        st.error(reply.message or api.UNAVAILABLE)
        return
    explanation_view(reply.data["data"])
    if waiting(state) and not within:
        st.warning(SLOW)
        if st.button("Check now", key="check"):
            st.session_state["expl"] = {"reply": None, "started": timing.now()}
            fetch_explanation(client, ticker)
            st.rerun()


# ---- the history page (SCR-05) ------------------------------------------------------------------


def history_page(ticker: str) -> None:
    page = int(st.session_state.get("history_page", 1))
    reply = api.from_environment().history(ticker, page)
    if not reply.ok or reply.data is None:
        st.error(reply.message or api.UNAVAILABLE)
        return
    body = reply.data
    rows = body.get("data", [])
    for warning in body.get("warnings", []):
        st.warning(plain(warning))
    if not rows:
        st.write("No past predictions are stored for this ticker.")
        return
    frame = pd.DataFrame(
        {
            "Announced": [str(r["announcement_date"]) for r in rows],
            "Predicted class": [str(r["predicted_class"]) for r in rows],
            "Confidence": [percent(r["confidence"]) for r in rows],
            "Realised outcome": [
                "Pending." if r["realised_outcome"] == "Pending" else str(r["realised_outcome"])
                for r in rows
            ],
        }
    )
    st.table(frame)
    size = int(body.get("page_size") or 1)
    pages = max(1, -(-int(body.get("total") or 0) // size))
    st.caption(f"Page {body.get('page', page)} of {pages}, {body.get('total', 0)} predictions.")
    left, right = st.columns(2)
    if left.button("Previous page", disabled=page <= 1):
        st.session_state["history_page"] = page - 1
        st.rerun()
    if right.button("Next page", disabled=page >= pages):
        st.session_state["history_page"] = page + 1
        st.rerun()


# ---- the evaluation page (UX-07, SCR-06) --------------------------------------------------------

METRICS = ["accuracy", "weighted_f1", "auc_three_class", "auc_beat_against_miss", "brier",
           "precision_at_top_20"]  # fmt: skip
LOWER_IS_BETTER = {"brier"}
ROWS = [("majority", "Majority class"), ("previous", "Previous class"),
        ("consensus", "Consensus revision"), ("tabular", "Tabular features only"),
        ("full", "Full model (text and tabular)")]  # fmt: skip
POINT_NAMES = {"T0": "before the call", "T1": "after the call"}
POINT_TITLES = {  # FR-29: the T1 result is never presented as a forecast
    "T0": "Results before the call (pre-call forecast)",
    "T1": "Results after the call (post-call nowcast, not a forecast)",
}
NOT_SHOWN = (
    "Not shown because the stored report does not contain them: the calibration plot, the global "
    "SHAP table and the label definition text."
)


def interval(row: dict[str, Any]) -> str:
    if row.get("low") is None or row.get("high") is None:
        return f"{row['value']:.3f} (no interval stored)"  # TR-01: a missing interval is said
    return f"{row['value']:.3f} [{row['low']:.3f}, {row['high']:.3f}]"


def headline_statement(row: dict[str, Any]) -> str:
    """UX-07: the result in plain words, whichever way it goes."""
    metric = str(row["metric"]).split(":")[1] if ":" in str(row["metric"]) else str(row["metric"])
    low, high, value = row.get("low"), row.get("high"), float(row["value"])
    when = POINT_NAMES.get(str(row.get("prediction_point")), str(row.get("prediction_point")))
    name = metric.replace("_", " ")
    if low is None or high is None:
        return f"{name}, {when}: no interval is stored, so no conclusion is drawn."
    detail = f"difference {value:+.4f}, 95% interval {low:.4f} to {high:.4f}"
    lower = metric in LOWER_IS_BETTER
    worse = (low > 0) if lower else (high < 0)
    better = (high < 0) if lower else (low > 0)
    first = when.capitalize()
    if worse:
        return (
            f"{first}, the full model scored worse than the tabular-only model "
            f"on {name} ({detail})."
        )
    if better:
        return (
            f"{first}, the full model scored better than the tabular-only model "
            f"on {name} ({detail})."
        )
    return (
        f"{first}, there is no clear difference between the full and the tabular-only model on "
        f"{name} ({detail})."
    )


def evaluation_page() -> None:
    client = api.from_environment()
    replies = {m: client.evaluation(m) for m, _ in ROWS}
    if not any(r.ok for r in replies.values()):
        st.error(next(iter(replies.values())).message or api.UNAVAILABLE)
        return
    stored: dict[str, list[dict[str, Any]]] = {}
    warnings: list[str] = []
    for m, r in replies.items():
        body = r.data["data"] if r.ok and r.data else {}
        stored[m] = body.get("rows", []) if body.get("available") else []
        for w in (r.data or {}).get("warnings", []):
            if w not in warnings:
                warnings.append(w)
    for point in ("T0", "T1"):
        table: dict[str, list[str]] = {"Model": []}
        table.update({k.replace("_", " "): [] for k in METRICS})
        for m, label in ROWS:
            table["Model"].append(label)
            have = {r["metric"]: r for r in stored[m] if r["prediction_point"] == point}
            for k in METRICS:
                table[k.replace("_", " ")].append(interval(have[k]) if k in have else "unavailable")
        if any(stored[m] for m, _ in ROWS):
            st.subheader(POINT_TITLES[point])
            st.table(pd.DataFrame(table))
    st.caption("Each cell is the value and its 95% interval. Brier is better when lower.")
    for row in stored["full"]:
        if str(row["metric"]).startswith("headline:"):
            st.markdown("**In plain words**")
            st.text(headline_statement(row))
    routes = sorted(
        {r["label_route"] for rows in stored.values() for r in rows if r.get("label_route")}
    )
    if routes:
        st.caption(plain("Label route: " + ", ".join(routes)))
    for w in warnings:
        st.warning(plain(w))
    st.info(NOT_SHOWN)


# ---- the page -----------------------------------------------------------------------------------


def main() -> None:
    st.set_page_config(page_title="Earnings surprise predictor", layout="wide")
    st.title("Earnings surprise predictor")
    view = st.sidebar.radio("View", ["Prediction", "History", "Evaluation"])
    with st.sidebar.expander("Notice"):  # FR-28: reachable from every screen
        st.write(DISCLAIMER)
    if st.session_state.get("reply") is None and view == "Prediction":
        st.info(DISCLAIMER)  # FR-28: before the first prediction is shown
    if view == "Evaluation":
        evaluation_page()
        return
    with st.form("lookup"):
        ticker = st.text_input("Ticker", max_chars=10)
        go = st.form_submit_button("Show prediction")
    client = api.from_environment()
    if go:
        reply = client.prediction(ticker)
        st.session_state["reply"] = reply
        st.session_state["health"] = client.health() if reply.ok else None
        st.session_state["shown_ticker"] = ticker.strip().upper() if reply.ok else None
        st.session_state["history_page"] = 1
        st.session_state.pop("expl", None)
        if reply.ok:
            fetch_explanation(client, ticker)
    if view == "History":
        shown = st.session_state.get("shown_ticker")
        if shown:
            history_page(shown)
        elif go:
            show(st.session_state["reply"])
        return
    shown_reply = st.session_state.get("reply")
    if shown_reply is not None:
        show(shown_reply)
    state = st.session_state.get("expl")
    if state:
        active = waiting(state) and timing.now() - state["started"] < POLL_LIMIT_SECONDS
        panel = st.fragment(run_every=POLL_SECONDS if active else None)(explanation_panel)
        panel()


if __name__ == "__main__":  # Streamlit runs the script as __main__; an import does nothing
    main()
