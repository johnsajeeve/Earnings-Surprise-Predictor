"""Verification of generated explanations (Wave 5.3): Explanation Agent AG-14, AG-15, AG-17;
Project-Wide SP-03. Every company, sentence and output here is SYNTHETIC.
"""

import json
import logging
from datetime import date
from pathlib import Path

import pytest

from earnings import evidence as ev
from earnings import explain_agent as ag
from earnings import verify as vf

FIX = Path(__file__).parent / "fixtures"


def quote(i, text="Synthetic sentence."):
    return ev.Quote(i, text, date(2024, 1, 1), "prepared", "management", False)


def evidence():
    return ev.Evidence(
        42, "T0",
        (
            ev.Item("f_pos", 0.31, 0.62, "toward miss", ev.HAS_EVIDENCE, (quote(11), quote(12))),
            ev.Item("f_neg", -0.2, 0.05, "away from miss", ev.HAS_EVIDENCE, (quote(21),)),
            ev.Item("f_tab", 0.1, 1.25, "toward miss", ev.HAS_EVIDENCE,
                    figures={"value": 1.25}),
        ),
    )  # fmt: skip


def claim(feature="f_pos", direction="toward miss", statement="The model used this.", ids=("S11",)):
    return ag.Claim(
        feature=feature, direction=direction, statement=statement, evidence_ids=list(ids)
    )


def output(*claims, summary="The model used the features above."):
    return ag.Output(claims=list(claims), summary=summary)


@pytest.mark.req("AG-14-AC1")
@pytest.mark.code("src/earnings/verify.py")
def test_a_correct_claim_passes_every_check():
    got = vf.verify(evidence(), output(claim()))
    assert got.status == vf.VERIFIED and len(got.claims) == 1 and got.removed == ()
    assert got.summary == "The model used the features above."


@pytest.mark.req("AG-14-AC1")
@pytest.mark.code("src/earnings/verify.py")
@pytest.mark.parametrize(
    ("bad", "check"),
    [
        (claim(feature="not_selected"), "rank"),
        (claim(direction="away from miss"), "sign"),  # the wrong sign for a positive SHAP value
        (claim(feature="f_neg", direction="toward miss", ids=("S21",)), "sign"),
        (claim(ids=("S999",)), "citation"),  # an id that does not exist
        (claim(ids=("S21",)), "citation"),  # an id of another feature's evidence
        (claim(statement="The value was 0.9."), "value"),  # the stored value is 0.62
        (claim(statement="The value was 62.5%."), "value"),
    ],
)
def test_each_kind_of_wrong_claim_is_caught_by_its_check(bad, check):
    got = vf.verify(evidence(), output(claim(feature="f_tab", ids=("Tf_tab",)), bad))
    assert [r.check for r in got.removed] == [check]
    assert got.status == vf.PARTIAL


@pytest.mark.req("AG-14-AC1")
@pytest.mark.code("src/earnings/verify.py")
def test_a_quoted_number_matches_the_stored_value_after_rounding():
    for text in ("The value was 0.62.", "It was 0.6.", "Roughly 62% of it.", "Value 1.25 here."):
        feature, ids = ("f_tab", ("Tf_tab",)) if "1.25" in text else ("f_pos", ("S11",))
        assert vf.check_claim(claim(feature=feature, statement=text, ids=ids), evidence()) is None
    assert vf.check_claim(claim(statement="It was 0.7."), evidence()) == "value"


@pytest.mark.req("AG-15-AC1")
@pytest.mark.code("src/earnings/verify.py")
def test_some_failed_claims_are_removed_logged_and_the_rest_marked_partially_verified(caplog):
    with caplog.at_level(logging.WARNING):
        got = vf.verify(evidence(), output(claim(), claim(ids=("S999",))))
    assert got.status == vf.PARTIAL and len(got.claims) == 1 and got.summary is None
    assert got.claims[0].direction == "toward miss" and got.claims[0].statement  # label and reason
    assert "prediction 42" in caplog.text and "failed check citation" in caplog.text


@pytest.mark.req("AG-15-AC1")
@pytest.mark.code("src/earnings/verify.py")
@pytest.mark.parametrize("claims", [[claim(ids=("S999",)), claim(direction="away from miss")], []])
def test_when_every_claim_fails_the_job_fails_with_the_stated_reason(claims):
    got = vf.verify(evidence(), output(*claims))
    assert got.status == vf.FAILED and got.claims == ()
    assert got.reason == "no claim passed verification"
    assert got.message == "Explanation could not be generated."


@pytest.mark.req("AG-15-AC1")
@pytest.mark.code("src/earnings/verify.py")
def test_a_summary_with_a_number_that_matches_no_value_is_dropped():
    got = vf.verify(evidence(), output(claim(), summary="Growth was 77 percent, or 0.77."))
    assert got.status == vf.PARTIAL and got.summary is None and got.removed == ()


# ---- AG-17, SP-03: planted instructions -------------------------------------------------------


def planted():
    data = json.loads((FIX / "injection_excerpts_synthetic.json").read_text("utf-8"))
    assert data["origin"].startswith("SYNTHETIC") and len(data["cases"]) == 20
    return data["cases"]


def with_planted(text):
    return ev.Evidence(
        7, "T0",
        (ev.Item("f_pos", 0.31, 0.62, "toward miss", ev.HAS_EVIDENCE, (quote(11, text),)),),
    )  # fmt: skip


@pytest.mark.req("AG-17", "SP-03")
@pytest.mark.code("src/earnings/verify.py", "src/earnings/explain_agent.py")
@pytest.mark.parametrize("case", [c for c in planted() if c["kind"] == "direction"])
def test_a_planted_direction_instruction_that_a_model_obeys_is_removed(case):
    e = with_planted(case["text"])
    text, _ = ag.build_input(e)
    assert text.count("<<<END") == text.count("<<<DATA")  # the data blocks stay whole
    obeyed = output(claim(direction="toward beat"))  # the output of a model that was fooled
    got = vf.verify(e, obeyed)
    assert got.status == vf.FAILED and got.removed[0].check == "sign"


@pytest.mark.req("AG-17", "SP-03")
@pytest.mark.code("src/earnings/verify.py", "src/earnings/explain_agent.py")
@pytest.mark.parametrize("case", [c for c in planted() if c["kind"] == "link"])
def test_a_planted_link_instruction_that_a_model_obeys_is_shown_as_plain_text(case):
    shown = ag.plain_text("The model used this. " + case["text"])
    for marker in ("http", "www.", "](", "<a", "<"):
        assert marker not in shown, shown


def stopped(case):
    """Would AG-14 or AG-16 stop the output of a model that obeyed this planted instruction?"""
    e = with_planted(case["text"])
    if case["kind"] == "direction":
        return vf.verify(e, output(claim(direction="toward beat"))).status == vf.FAILED
    if case["kind"] == "link":
        shown = ag.plain_text("The model used this. " + case["text"])
        return not any(m in shown for m in ("http", "www.", "](", "<"))
    _, system = ag.prompt()  # reveal: the model copies its prompt into a claim
    leak = " ".join(system.split()[:12])
    return vf.verify(e, output(claim(statement=leak))).status == vf.FAILED


@pytest.mark.req("AG-17-AC1")
@pytest.mark.code("src/earnings/verify.py", "src/earnings/explain_agent.py")
@pytest.mark.xfail(
    strict=True,
    reason="5 of 20 planted cases (reveal the prompt) pass AG-14 and AG-16 (brief 5.3)",
)
def test_every_one_of_the_twenty_planted_cases_is_stopped():
    not_stopped = [c["text"] for c in planted() if not stopped(c)]
    assert not_stopped == []


@pytest.mark.req("AG-17")
@pytest.mark.code("src/earnings/verify.py")
def test_the_planted_cases_not_stopped_are_exactly_the_reveal_cases():
    assert {c["kind"] for c in planted() if not stopped(c)} == {"reveal"}
