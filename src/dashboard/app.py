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

DISCLAIMER = (
    "This is not investment advice. It describes what a statistical model used, not why a "
    "company's results or share price moved."
)  # Product FR-08, shown in the same view as the prediction
LABELS = {"T0": "Pre-call forecast", "T1": "Post-call nowcast"}  # decision C-17, UX-06
T1_NOTE = "This uses the event's own transcript. It is not a forecast."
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


def evidence_base(base: dict[str, Any]) -> None:
    """UX-12: what the result rests on."""
    st.markdown("**What this result rests on**")
    st.text(
        f"The model was trained on {base.get('training_events', 'an unknown number of')} events "
        f"from {base.get('training_window_from')} to {base.get('training_window_to')}, "
        f"last retrained {base.get('last_retrained') or 'not recorded'}. "
        f"Test window: {base.get('test_window_from')} to {base.get('test_window_to')}."
    )


def show(reply: api.Reply) -> None:
    if not reply.ok or reply.data is None:
        st.error(reply.message or api.UNAVAILABLE)
        if reply.retry_after:
            st.caption(f"Try again in {reply.retry_after} seconds.")
        return
    body = reply.data
    data = body.get("data", {})
    st.info(DISCLAIMER)
    st.header(plain(f"{data.get('ticker', '')}: {data.get('company', '')}"))
    event = data.get("event") or {}
    st.text(f"Period ending {event.get('period_end')}, announced {event.get('announcement_date')}")
    for warning in body.get("warnings", []):  # UX-05: every warning, none collapsed
        st.warning(plain(warning))
    for p in sorted(data.get("predictions", []), key=lambda x: x.get("prediction_point", "")):
        with st.container(border=True):
            prediction_card(p)
    evidence_base(data.get("evidence_base") or {})
    link = os.environ.get("REPORT_LINK", "")
    if re.match(r"^https?://", link):  # UX-13: the owner sets it; no link until then
        st.link_button("Report a wrong or disputed output", link)


def main() -> None:
    st.set_page_config(page_title="Earnings surprise predictor", layout="wide")
    st.title("Earnings surprise predictor")
    with st.form("lookup"):
        ticker = st.text_input("Ticker", max_chars=10)
        go = st.form_submit_button("Show prediction")
    if go:
        st.session_state["reply"] = api.from_environment().prediction(ticker)
    reply = st.session_state.get("reply")
    if reply is not None:
        show(reply)


main()
