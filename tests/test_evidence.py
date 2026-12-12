"""Selection and retrieval for the explanation agent (Wave 5.1): Explanation Agent AG-03 to AG-08;
Product FR-04, EX-01, EX-04. No language model is called anywhere here.

Every company, call, sentence, score, model and prediction is SYNTHETIC. The hand-made call has
sentences whose scores and counts are set by hand, so the expected order of each rule is known
before the code runs.
"""

import ast
import json
import random
from datetime import date, timedelta
from pathlib import Path

import pytest
from sqlalchemy import text

from earnings import evidence as ev
from earnings import features as ft
from test_api_predictions import seed_model
from test_features import ANNOUNCED, add_call, turns_of
from test_features import world as world  # noqa: F401  (the fixture)

HAND = "hand"  # the model revision of the hand-made sentences
# position, section, role, text, analytic, positive, negative, neutral, words, hedges, negations,
# forward guidance
SENTENCES = [
    (0, "prepared", "management", "Sales may grow.", True, 0.9, 0.05, 0.05, 3, 1, 0, True),
    (1, "prepared", "management", "Costs did not fall.", True, 0.1, 0.8, 0.1, 4, 0, 1, False),
    (2, "prepared", "management", "We might perhaps see risk.", True, 0.2, 0.6, 0.2, 5, 2, 0, True),
    (3, "prepared", "management", "Safe harbour text.", False, 0.0, 0.0, 1.0, 3, 1, 1, True),
    (4, "qa", "analyst", "Will margins rise?", True, 0.7, 0.1, 0.2, 3, 0, 0, False),
    (5, "qa", "management", "They may not rise.", True, 0.1, 0.7, 0.2, 4, 1, 1, False),
    (6, "qa", "analyst", "Is demand weak?", True, 0.1, 0.8, 0.1, 3, 0, 0, False),
    (7, "qa", "management", "Demand is strong.", True, 0.9, 0.05, 0.05, 3, 0, 0, False),
    (8, "qa", "analyst", "Thanks.", True, 0.3, 0.3, 0.4, 1, 0, 0, False),
]
# feature (without its prefix), value, expected positions in order (limit 3)
EXPECTED = [
    ("finbert_positive", 0.5, [0, 7, 4]),
    ("finbert_negative", 0.5, [1, 6, 5]),
    ("finbert_neutral", 0.5, [8, 2, 4]),
    ("uncertainty_score", 0.1, [2, 0, 5]),
    ("negation_frequency", 0.1, [1, 5]),
    ("question_count", 2.0, [4, 6]),
    ("forward_guidance_ratio", 0.2, [0, 2]),
    ("qa_net_sentiment", 0.1, [7, 4, 8]),
    ("qa_net_sentiment", -0.1, [6, 5, 8]),
    ("qa_hedge_rate", 0.1, [5]),
    ("sentiment_trajectory", 0.2, [7, 8, 5]),
    ("sentiment_surprise", -1.0, [1, 6, 5]),
    ("qa_sentiment_delta", 0.3, [4, 5, 6]),
]


def hand_call(engine, day, ref, rows=SENTENCES):
    """A SYNTHETIC call of the test company with the hand-made sentences under revision HAND."""
    tid = add_call(engine, day, ref, turns_of(1))
    with engine.begin() as conn:
        sections = dict(conn.execute(
            text("SELECT kind, section_id FROM transcript_section WHERE transcript_id = :t"),
            {"t": tid},
        ).all())  # fmt: skip
        for p, sec, role, body, analytic, pos, neg, neu, w, h, n, g in rows:
            conn.execute(
                text("INSERT INTO transcript_sentence (transcript_id, section_id, position, text, "
                     "speaker, role, analytic, truncated, finbert_positive, finbert_negative, "
                     "finbert_neutral, model_revision, word_count, hedge_count, negation_count, "
                     "forward_guidance, linguistic_version) VALUES (:t, :s, :p, :x, 'X', :r, :a, "
                     "false, :pos, :neg, :neu, :rev, :w, :h, :n, :g, 'v')"),
                {"t": tid, "s": sections[sec], "p": p, "x": body, "r": role, "a": analytic,
                 "pos": pos, "neg": neg, "neu": neu, "rev": HAND, "w": w, "h": h, "n": n, "g": g},
            )  # fmt: skip
        ids = dict(conn.execute(
            text("SELECT position, sentence_id FROM transcript_sentence WHERE transcript_id = :t "
                 "AND model_revision = :r"), {"t": tid, "r": HAND},
        ).all())  # fmt: skip
    return tid, ids


_versions = iter(range(1, 10_000))


def predict(engine, event, point, top, as_of):
    """A SYNTHETIC stored prediction with the given top features and as-of record."""
    version = f"synth-{next(_versions)}"
    seed_model(engine, version)
    with engine.begin() as conn:
        return conn.execute(
            text("INSERT INTO prediction (event_id, prediction_point, model_version, "
                 "feature_set_version, predicted_class, probabilities, confidence, top_features, "
                 "input_as_of) VALUES (:e, :p, :m, 'fv1', 'beat', '{}', 0.5, CAST(:t AS jsonb), "
                 "CAST(:a AS jsonb)) RETURNING prediction_id"),
            {"e": event, "p": point, "m": version, "t": json.dumps(top), "a": json.dumps(as_of)},
        ).scalar_one()  # fmt: skip


def feat(name, shap, value, direction="toward beat"):
    return {"feature": name, "shap": shap, "value": value, "direction": direction}


@pytest.fixture
def t0(world):  # noqa: F811
    """The T0 record of the event, and a hand-made earlier call of the same company."""
    engine, event, _own = world
    record = ft.build(engine, event, "T0", "r1")
    tid, ids = hand_call(engine, ANNOUNCED - timedelta(days=20), "hand-earlier")
    as_of = {**record.as_of, "text_call": tid}
    return engine, event, record, as_of, ids


@pytest.mark.req("AG-06-AC1", "AG-06")
@pytest.mark.code("src/earnings/evidence.py")
@pytest.mark.parametrize(("name", "value", "positions"), EXPECTED)
def test_each_text_rule_returns_the_expected_sentences_in_order(t0, name, value, positions):
    engine, event, _, as_of, ids = t0
    pid = predict(engine, event, "T0", [feat("prior_call_" + name, 0.4, value)], as_of)
    found = ev.retrieve(engine, pid, 3, HAND)
    (item,) = found.items
    assert [q.sentence_id for q in item.quotes] == [ids[p] for p in positions]
    assert item.status == ev.HAS_EVIDENCE and found.message is None
    assert all(q.text == SENTENCES[p][3] for q, p in zip(item.quotes, positions, strict=True))


@pytest.mark.req("AG-06")
@pytest.mark.code("src/earnings/evidence.py")
def test_the_limit_caps_the_sentences_and_has_no_default(t0):
    engine, event, _, as_of, ids = t0
    pid = predict(engine, event, "T0", [feat("prior_call_finbert_positive", 0.4, 0.5)], as_of)
    assert [q.sentence_id for q in ev.retrieve(engine, pid, 1, HAND).items[0].quotes] == [ids[0]]
    for bad in (0, -1, 2.0, None):
        with pytest.raises(ValueError):
            ev.retrieve(engine, pid, bad, HAND)
    with pytest.raises(TypeError):
        ev.retrieve(engine, pid)  # type: ignore[call-arg]


@pytest.mark.req("AG-03-AC1", "FR-04")
@pytest.mark.code("src/earnings/evidence.py")
def test_tied_shap_values_give_the_same_three_every_time_broken_by_name():
    top = [feat("d", 0.5, 1.0), feat("b", -0.5, 1.0), feat("a", 0.5, 1.0), feat("c", 0.1, 1.0),
           feat("e", -0.5, 1.0)]  # fmt: skip
    rng = random.Random(7)
    for _ in range(20):
        rng.shuffle(top)
        assert [f["feature"] for f in ev.select(top)] == ["a", "b", "d"]


@pytest.mark.req("AG-03-AC2")
@pytest.mark.code("src/earnings/evidence.py")
def test_a_null_feature_is_reported_as_missing_and_gets_no_evidence(t0):
    engine, event, _, as_of, _ = t0
    top = [feat("prior_call_finbert_positive", 0.9, None),
           feat("prior_call_finbert_negative", 0.1, 0.5)]  # fmt: skip
    pid = predict(engine, event, "T0", top, as_of)
    found = ev.retrieve(engine, pid, 3, HAND)
    missing, other = found.items
    assert (missing.status, missing.quotes, missing.value) == (ev.MISSING, (), None)
    assert other.status == ev.HAS_EVIDENCE


@pytest.mark.req("AG-04-AC1", "AG-04")
@pytest.mark.code("src/earnings/evidence.py", "src/earnings/feature_registry.csv")
def test_every_registered_feature_has_an_evidence_entry():
    ev.check_map()
    names = ft.registry()
    assert all(n in ev.TABULAR or ev.text_rule(n) is not None for n in names)
    assert ev.TABULAR <= set(names)


@pytest.mark.req("AG-04-AC2")
@pytest.mark.code("src/earnings/evidence.py")
def test_a_feature_without_an_entry_is_refused_before_any_retrieval(t0, monkeypatch):
    engine, event, _, as_of, _ = t0
    with pytest.raises(ev.EvidenceError, match="new_signal"):
        ev.check_map({**ft.registry(), "new_signal": None})
    pid = predict(engine, event, "T0", [feat("prior_call_finbert_positive", 0.4, 0.5)], as_of)
    monkeypatch.setattr(ft, "registry", lambda: {"prior_call_finbert_positive": None,
                                                 "call_new_thing": None})  # fmt: skip
    with pytest.raises(ev.EvidenceError, match="call_new_thing"):
        ev.retrieve(engine, pid, 3, HAND)


def _queries_are_constants(path: Path) -> list[str]:
    tree = ast.parse(path.read_text("utf-8"))
    constants = {
        t.id: n.value.value
        for n in tree.body
        if isinstance(n, ast.Assign) and isinstance(n.value, ast.Constant)
        for t in n.targets
        if isinstance(t, ast.Name)
    }
    bad = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "text":
            arg = node.args[0]
            if not (isinstance(arg, ast.Name) and isinstance(constants.get(arg.id), str)):
                bad.append(ast.unparse(arg))
            elif "{" in constants[arg.id]:
                bad.append(arg.id)
    return bad


@pytest.mark.req("AG-05-AC1")
@pytest.mark.code("src/earnings/evidence.py")
def test_every_query_is_a_fixed_template_and_the_check_catches_a_built_one(tmp_path):
    source = Path(ev.__file__)
    assert _queries_are_constants(source) == []
    built = tmp_path / "built.py"
    built.write_text('Q = "SELECT 1"\nname = "x"\ntext(f"SELECT {name}")\ntext(Q + name)\n')
    assert len(_queries_are_constants(built)) == 2


@pytest.mark.req("AG-05-AC2")
@pytest.mark.code("src/earnings/evidence.py")
def test_a_feature_name_with_sql_characters_returns_nothing_and_raises_nothing(t0):
    engine, event, _, as_of, _ = t0
    name = "x'); DROP TABLE prediction; --"
    pid = predict(engine, event, "T0", [feat(name, 0.9, 1.0)], as_of)
    (item,) = ev.retrieve(engine, pid, 3, HAND).items
    assert (item.status, item.quotes, item.note) == (ev.NONE_FOUND, (), "not in the evidence map")
    with engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM prediction")).scalar() >= 1


@pytest.mark.req("AG-07-AC1", "AG-07")
@pytest.mark.code("src/earnings/evidence.py")
def test_a_call_dated_on_or_after_the_t0_cutoff_never_gives_a_sentence(t0):
    engine, event, record, as_of, _ = t0
    cutoff = date.fromisoformat(record.as_of["day"])
    for k, day in enumerate((cutoff, cutoff + timedelta(days=30))):
        later, _ = hand_call(engine, day, f"hand-later-{k}")
        pid = predict(engine, event, "T0", [feat("prior_call_finbert_positive", 0.4, 0.5)],
                      {**as_of, "text_call": later})  # fmt: skip
        with pytest.raises(ev.EvidenceError, match="on or after the T0 cutoff"):
            ev.retrieve(engine, pid, 3, HAND)


@pytest.mark.req("AG-07")
@pytest.mark.code("src/earnings/evidence.py")
def test_a_call_of_another_company_or_a_t1_call_that_is_not_its_own_is_refused(t0):
    engine, event, record, as_of, _ = t0
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO company VALUES ('0000009999', 'Synthetic Other')"))
        conn.execute(text("UPDATE transcript SET company_id = '0000009999' "
                          "WHERE transcript_id = :t"), {"t": as_of["text_call"]})  # fmt: skip
    pid = predict(engine, event, "T0", [feat("prior_call_finbert_positive", 0.4, 0.5)], as_of)
    with pytest.raises(ev.EvidenceError, match="not a call of the predicted company"):
        ev.retrieve(engine, pid, 3, HAND)
    earlier = record.as_of["text_call"]  # a real earlier call of the company
    pid = predict(engine, event, "T1", [feat("call_finbert_positive", 0.4, 0.5)],
                  {**as_of, "text_call": earlier})  # fmt: skip
    with pytest.raises(ev.EvidenceError, match="not the event's own call"):
        ev.retrieve(engine, pid, 3, "r1")


@pytest.mark.req("AG-07-AC2", "AG-07")
@pytest.mark.code("src/earnings/evidence.py")
def test_each_quote_has_its_call_date_and_only_a_t1_own_call_is_marked_post_call(world):  # noqa: F811
    engine, event, own = world
    t0 = ft.build(engine, event, "T0", "r1")
    t1 = ft.build(engine, event, "T1", "r1")
    with engine.connect() as conn:
        dates = dict(conn.execute(text("SELECT transcript_id, call_date FROM transcript")).all())
    pid0 = predict(engine, event, "T0", [feat("prior_call_finbert_positive", 0.4, 0.5)], t0.as_of)
    pid1 = predict(engine, event, "T1", [feat("call_finbert_positive", 0.4, 0.5)], t1.as_of)
    (q0,) = ev.retrieve(engine, pid0, 3, "r1").items
    (q1,) = ev.retrieve(engine, pid1, 3, "r1").items
    assert q0.quotes and q1.quotes
    assert all(q.call_date == dates[t0.as_of["text_call"]] and not q.post_call for q in q0.quotes)
    assert all(q.call_date == dates[own] and q.post_call for q in q1.quotes)
    assert dates[t0.as_of["text_call"]] < dates[own]
    with pytest.raises(ev.EvidenceError, match="not a feature of a T0"):
        ev.retrieve(engine, predict(engine, event, "T0", [feat("call_finbert_positive", 0.4, 0.5)],
                                    t0.as_of), 3, "r1")  # fmt: skip


@pytest.mark.req("AG-04", "EX-01")
@pytest.mark.code("src/earnings/evidence.py", "src/earnings/tabular.py")
def test_a_tabular_feature_gets_its_figure_and_dates_and_a_changed_value_gets_none(t0):
    engine, event, record, as_of, _ = t0
    value = record.values["revenue_growth"]
    assert value is not None
    pid = predict(engine, event, "T0", [feat("revenue_growth", 0.4, value)], as_of)
    (item,) = ev.retrieve(engine, pid, 3, HAND).items
    assert item.status == ev.HAS_EVIDENCE and item.figures is not None
    assert item.figures["value"] == pytest.approx(value) and item.figures["detail"]
    pid = predict(engine, event, "T0", [feat("revenue_growth", 0.4, value + 0.01)], as_of)
    (item,) = ev.retrieve(engine, pid, 3, HAND).items
    assert (item.status, item.figures) == (ev.NONE_FOUND, None)
    assert "could not be reproduced" in (item.note or "")


@pytest.mark.req("EX-04-AC1", "AG-08")
@pytest.mark.code("src/earnings/evidence.py")
def test_with_no_matching_sentence_the_no_evidence_message_is_returned(t0):
    engine, event, _, as_of, _ = t0
    no_hedges = [r for r in SENTENCES if r[1] == "prepared"]  # no Q&A sentence at all
    quiet, _ = hand_call(engine, ANNOUNCED - timedelta(days=40), "hand-quiet", no_hedges)
    pid = predict(engine, event, "T0", [feat("prior_call_qa_hedge_rate", 0.5, 0.1),
                                        feat("prior_call_question_count", 0.2, 1.0)],
                  {**as_of, "text_call": quiet})  # fmt: skip
    found = ev.retrieve(engine, pid, 3, HAND)
    assert found.message == ev.NO_EVIDENCE
    assert all(i.status == ev.NONE_FOUND and i.note for i in found.items)


@pytest.mark.req("AG-08")
@pytest.mark.code("src/earnings/evidence.py")
def test_a_feature_without_evidence_is_left_out_with_a_note_and_the_rest_stand(t0):
    engine, event, _, as_of, _ = t0
    pid = predict(engine, event, "T0", [feat("prior_call_finbert_positive", 0.5, 0.5),
                                        feat("prior_call_qa_hedge_rate", 0.4, 0.1)],
                  as_of)  # fmt: skip
    found = ev.retrieve(engine, pid, 3, HAND)
    assert found.message is None
    assert [i.status for i in found.items] == [ev.HAS_EVIDENCE, ev.HAS_EVIDENCE]
    pid = predict(engine, event, "T0", [feat("prior_call_finbert_positive", 0.5, 0.5),
                                        feat("price_momentum", 0.4, 123.0)], as_of)  # fmt: skip
    first, second = ev.retrieve(engine, pid, 3, HAND).items
    assert first.status == ev.HAS_EVIDENCE and second.status == ev.NONE_FOUND and second.note


@pytest.mark.req("AG-02")
@pytest.mark.code("src/earnings/evidence.py")
def test_retrieval_writes_nothing(t0):
    engine, event, _, as_of, _ = t0
    pid = predict(engine, event, "T0", [feat("prior_call_finbert_positive", 0.5, 0.5)], as_of)
    tables = ("prediction", "feature_vector", "transcript_sentence")
    with engine.connect() as conn:
        before = [conn.execute(text(f"SELECT count(*) FROM {t}")).scalar() for t in tables]
    ev.retrieve(engine, pid, 3, HAND)
    with engine.connect() as conn:
        assert [conn.execute(text(f"SELECT count(*) FROM {t}")).scalar() for t in tables] == before


@pytest.mark.req("AG-06-AC1", "AG-06")
@pytest.mark.code("src/earnings/evidence.py")
def test_the_trajectory_rule_puts_the_middle_of_an_odd_count_in_the_first_half(t0):
    """As FE-08: the middle sentence of an odd count belongs to the first half, so it is never
    evidence of the second half."""
    engine, event, _, as_of, _ = t0
    seven = [r for r in SENTENCES if r[0] != 8]  # 7 sentences that count; the middle is 4
    odd, ids = hand_call(engine, ANNOUNCED - timedelta(days=50), "hand-odd", seven)
    pid = predict(engine, event, "T0", [feat("prior_call_sentiment_trajectory", 0.4, 0.2)],
                  {**as_of, "text_call": odd})  # fmt: skip
    (item,) = ev.retrieve(engine, pid, 3, HAND).items
    assert [q.sentence_id for q in item.quotes] == [ids[7], ids[5], ids[6]]
