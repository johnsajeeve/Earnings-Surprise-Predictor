"""Linguistic features (Feature Engineering FE-02, FE-04, FE-08, FE-10, FE-12 to FE-18, FE-26;
Product FR-17, FR-18).

Every sentence, word list and score here is SYNTHETIC, and the expected values are worked out by
hand in the comments. Tokens come from a stand-in, so this runs without spaCy;
tests/test_sentence_models.py counts with the real parser.
"""

import json
import math
import re
from dataclasses import dataclass, replace
from datetime import date, timedelta

import pytest
from sqlalchemy import text

from earnings import finbert as fb
from earnings import licensing as lic
from earnings import linguistic as lg
from earnings import sentences as sn
from test_sentence_scores import CID, HARBOUR, TURNS, FakeScorer, split_on_stops, store, turn

WORDS = frozenset({"may", "could", "uncertain", "believe"})  # a made-up stand-in for the list


@dataclass
class Token:
    lower_: str
    dep_: str = ""
    is_punct: bool = False
    is_space: bool = False


def tokens(sentence):
    """Stand-in parser: words and punctuation marks; "not" and "n't" get the label neg."""
    out = []
    for piece in re.findall(r"n't|\w+(?=n't)|\w+|[^\w\s]", sentence):
        low = piece.lower()
        out.append(Token(low, "neg" if low in ("not", "n't") else "",
                         not any(c.isalnum() for c in piece)))  # fmt: skip
    return out


def parse(texts):
    return [tokens(t) for t in texts]


def row(position, positive=0.5, negative=0.1, section="prepared", role="management",
        sentence="Text.", analytic=True, words=10, hedges=0, negations=0,
        guidance=False):  # fmt: skip
    return lg.Row(position, section, role, sentence, analytic, positive, negative, words, hedges,
                  negations, guidance)  # fmt: skip


def nets(*values, **kw):
    """Rows whose net sentiment is each value given."""
    return [row(i, 0.5 + v / 2, 0.5 - v / 2, **kw) for i, v in enumerate(values)]


@pytest.mark.req("FE-10-AC1")
@pytest.mark.code("src/earnings/linguistic.py")
def test_known_sentences_give_their_known_hedge_counts():
    for sentence, hedges in (
        ("We MAY grow, and we could not.", 2),
        ("Maybe the mayor will.", 0),  # whole tokens only
        ("It is uncertain, uncertain.", 2),
        ("We believe it.", 1),
    ):
        got = lg.count_sentence(tokens(sentence), sentence, WORDS, None)
        assert got.hedges == hedges, sentence


@pytest.mark.req("FE-10", "FE-11-AC1", "ET-03")
@pytest.mark.code(
    "src/earnings/linguistic.py", "src/earnings/third_party_register.csv", ".gitignore"
)
def test_the_word_list_is_registered_pinned_and_never_committed(tmp_path):
    entry = next(r for r in lic.third_party() if r["kind"] == "word-list")
    assert lg.LIST_VERSION in entry["version"] and entry["licence_class"] == "restricted"
    assert entry["evidence"] == lg.LIST_PAGE and lg.LIST_SHA256 in entry["note"]
    other = b"Word,Uncertainty\nMAY,2009\n"
    with pytest.raises(RuntimeError, match="differs from the pinned file"):
        lg.store_list(other, tmp_path / "x.csv")
    assert not (tmp_path / "x.csv").exists()
    (tmp_path / "y.csv").write_bytes(other)
    with pytest.raises(RuntimeError):
        lg.load_words(tmp_path / "y.csv")
    # only words with a year in the column, in lower case
    sample = b"Word,Uncertainty\nMAY,2009\nCOULD,2011\nTABLE,0\nGONE,-2020\n"
    assert lg.uncertainty_words(sample) == {"may", "could"}
    from requirement_support import ROOT

    if (ROOT / ".git").exists():
        assert not list(ROOT.rglob("Loughran*.csv"))


@pytest.mark.req("FE-12-AC1")
@pytest.mark.code("src/earnings/linguistic.py")
def test_a_known_sentence_gives_its_known_word_count():
    sentence = "Sales rose 4 percent , sharply !"  # 5 words: the two marks are not words
    got = lg.count_sentence([*tokens(sentence), Token(" ", is_space=True)], sentence, WORDS, None)
    assert got.words == 5


@pytest.mark.req("FE-13")
@pytest.mark.code("src/earnings/linguistic.py")
def test_a_negation_is_the_parser_label_or_a_listed_word_counted_once():
    sentence = "No, we did not, and neither did they, without doubt."
    assert lg.count_sentence(tokens(sentence), sentence, WORDS, None).negations == 4
    both = [Token("no", "neg")]  # labelled and listed: still one
    assert lg.count_sentence(both, "no", WORDS, None).negations == 1
    assert lg.NEGATION_WORDS == {"no", "none", "neither", "nor", "without", "cannot"}


@pytest.mark.req("FE-14")
@pytest.mark.code("src/earnings/linguistic.py")
def test_a_listed_phrase_or_a_later_period_counts_as_forward_guidance():
    now = (2020, 2)  # the call is about fiscal 2020, quarter 2
    yes = [
        "We see it next quarter.", "In the SECOND   half we grow.", "For the rest of the year.",
        "Q3 2020 will be strong.", "The third quarter of 2020 is next.",
        "In the first quarter of fiscal 2021.", "Q1 FY 2021 outlook.", "Our fiscal 2021 plan.",
        "We guide FY21 higher.", "Fiscal year 2022 targets.",
    ]  # fmt: skip
    no = [
        "Q2 2020 was strong.", "In the first quarter of 2020.", "The third quarter was good.",
        "Fiscal 2020 is on track.", "FY19 was a record.", "A fiscal 25% tax effect.",
        "Fiscal 25 percent.", "We had a second-half skew in 2019.", "The nextyear brand sold.",
        "The third quarter, 2021 aside.",
    ]  # fmt: skip
    assert [s for s in yes if not lg.speaks_of_a_later_period(s, now)] == []
    assert [s for s in no if lg.speaks_of_a_later_period(s, now)] == []
    # without the call's own period only the phrases can be judged
    assert lg.speaks_of_a_later_period("Next year looks good.", None)
    assert not lg.speaks_of_a_later_period("Fiscal 2031 looks good.", None)
    assert len(lg.GUIDANCE_PHRASES) == 8
    # rule version 2: apostrophe years, and quarters with a two-digit year (decision C-71 b)
    later = [
        "We guide FY '21 higher.", "Our fiscal '21 plan.", "FY'21 looks good.",
        "Q4 FY20 will be strong.", "In the third quarter of fiscal '20.", "By Q1 '21.",
        "The fourth quarter FY 20 outlook.", "Q3 FY'20 is next.",
    ]  # fmt: skip
    not_later = [
        "Q1 FY20 was strong.", "In Q2 FY '20 we grew.", "The first quarter of fiscal '20.",
        "Q4 FY19 was a record.", "Fiscal '20 is on track.", "FY '19 was a record.",
        "Q4 21 stores opened.", "The '21 vintage sold.", "Q3 FY 25% growth.",
    ]  # fmt: skip
    assert [s for s in later if not lg.speaks_of_a_later_period(s, now)] == []
    assert [s for s in not_later if lg.speaks_of_a_later_period(s, now)] == []
    assert lg.GUIDANCE_RULE_VERSION == "2"


@pytest.mark.req("FE-14-AC1")
@pytest.mark.code("src/earnings/linguistic.py")
def test_four_flagged_of_twenty_sentences_give_a_fifth():
    rows = [row(i, guidance=i < 4) for i in range(20)]
    rows.append(row(20, guidance=True, analytic=False))  # does not count
    assert round(lg.call_features(rows)["forward_guidance_ratio"].value, 4) == 0.2000
    none = lg.call_features([row(0, analytic=False)])["forward_guidance_ratio"]
    assert none.value is None and none.reason


@pytest.mark.req("FR-17-AC1")
@pytest.mark.code("src/earnings/linguistic.py")
def test_the_uncertainty_score_is_hedge_words_over_words():
    rows = [row(0, words=7, hedges=2, negations=1), row(1, words=6, hedges=1),
            row(2, words=100, hedges=50, analytic=False)]  # fmt: skip
    features = lg.call_features(rows)
    assert round(features["uncertainty_score"].value, 4) == 0.2308  # 3 / 13
    assert round(features["negation_frequency"].value, 4) == 0.0769  # 1 / 13


@pytest.mark.req("FR-17-AC2")
@pytest.mark.code("src/earnings/linguistic.py")
def test_a_call_with_no_words_has_no_score_and_nothing_is_divided():
    for rows in ([], [row(0, words=0)]):
        features = lg.call_features(rows)
        for name in ("uncertainty_score", "negation_frequency"):
            assert features[name] == lg.Value(None, lg.NO_WORDS)


QA = [
    row(0, 0.9, 0.0),  # prepared, net 0.9
    row(1, 0.1, 0.5, "qa", "analyst", "Why did it fall?"),  # question, net -0.4
    row(2, 0.9, 0.1, "qa", "analyst", "Thanks."),  # not a question
    row(3, 0.7, 0.1, "qa", "management", "It rose.", words=5, hedges=1),  # answer, net 0.6
    row(4, 0.5, 0.3, "qa", "management", "Really?", words=5),  # answer, net 0.2
    row(5, 0.0, 0.9, "qa", "operator", "Next question?", analytic=False),
]


@pytest.mark.req("FE-15-AC1")
@pytest.mark.code("src/earnings/linguistic.py")
def test_five_analyst_questions_are_counted_as_five():
    asked = [row(i, section="qa", role="analyst", sentence=f"Is it {i}?") for i in range(5)]
    others = [
        row(5, section="qa", role="analyst", sentence="Thank you."),
        row(6, section="qa", role="management", sentence="Is that so?"),
        row(7, role="analyst", sentence="Before the questions?"),  # not in the Q&A section
        row(8, section="qa", role="operator", sentence="Ready?", analytic=False),
    ]
    got = lg.call_features(asked + others)["question_count"]
    assert (got.value, got.flag) == (5, None)
    quoted = [row(0, section="qa", role="analyst", sentence='Did you say "no?"')]
    assert lg.call_features(quoted)["question_count"].value == 1
    # without speaker roles every question mark in the section counts, and the value says so
    unknown = [replace(r, role="unknown") for r in asked + others[:2]]
    got = lg.call_features(unknown)["question_count"]
    assert (got.value, got.flag) == (6, "no roles")


@pytest.mark.req("FE-16-AC1")
@pytest.mark.code("src/earnings/linguistic.py")
def test_question_and_answer_sentiment_and_hedge_rate_use_the_whole_section():
    features = lg.call_features(QA)
    # net: (-0.4 + 0.8 + 0.6 + 0.2) / 4 = 0.3; hedges 1 of 10 + 10 + 5 + 5 = 30 words
    assert round(features["qa_net_sentiment"].value, 4) == 0.3
    assert round(features["qa_hedge_rate"].value, 4) == 0.0333


@pytest.mark.req("FE-17-AC1")
@pytest.mark.code("src/earnings/linguistic.py")
def test_the_delta_is_analyst_questions_minus_management_answers():
    # questions: -0.4; answers: (0.6 + 0.2) / 2 = 0.4
    assert round(lg.call_features(QA)["qa_sentiment_delta"].value, 4) == -0.8


@pytest.mark.req("FE-17-AC2")
@pytest.mark.code("src/earnings/linguistic.py")
def test_a_section_with_no_analyst_turns_has_no_delta():
    rows = [r for r in QA if r.role != "analyst"]
    assert lg.call_features(rows)["qa_sentiment_delta"] == lg.Value(None, "no analyst questions")
    rows = [r for r in QA if r.role != "management" or r.section != "qa"]
    assert lg.call_features(rows)["qa_sentiment_delta"].reason == "no management answers"
    no_section = [r for r in QA if r.section == "prepared"]
    features = lg.call_features(no_section)
    for name in ("question_count", "qa_net_sentiment", "qa_hedge_rate", "qa_sentiment_delta"):
        assert features[name] == lg.Value(None, "Segmentation failed"), name


@pytest.mark.req("FE-04-AC1")
@pytest.mark.code("src/earnings/linguistic.py")
def test_without_speaker_roles_there_is_no_delta_and_mean_sentiment_is_still_there():
    unknown = [replace(r, role="unknown") for r in QA if r.role != "operator"]
    features = lg.call_features(unknown)
    assert features["qa_sentiment_delta"] == lg.Value(None, "no speaker roles")
    assert features["net_sentiment"].value is not None
    assert features["qa_net_sentiment"].value is not None


@pytest.mark.req("FE-08-AC1")
@pytest.mark.code("src/earnings/linguistic.py")
def test_the_trajectory_is_the_second_half_minus_the_first():
    # five sentences: the middle one goes to the first half.
    # first (0.2 + 0.4 + 0.6) / 3 = 0.4, second (-0.2 + 0.0) / 2 = -0.1
    rows = nets(0.2, 0.4, 0.6, -0.2, 0.0)
    assert round(lg.trajectory(list(reversed(rows))).value, 4) == -0.5  # ordered by position
    assert round(lg.trajectory(nets(0.0, 0.2, 0.4, 0.8)).value, 4) == 0.5


@pytest.mark.req("FE-08-AC2")
@pytest.mark.code("src/earnings/linguistic.py")
def test_three_sentences_have_no_trajectory():
    got = lg.trajectory(nets(0.1, 0.2, 0.3))
    assert got.value is None and "4" in got.reason


@pytest.mark.req("FR-18-AC1", "FE-18-AC1")
@pytest.mark.code("src/earnings/linguistic.py")
def test_the_surprise_is_the_distance_from_the_four_earlier_calls_in_their_standard_deviation():
    # earlier 0.1, 0.2, 0.3, 0.4: mean 0.25, sample standard deviation sqrt(0.05 / 3)
    expected = (0.5 - 0.25) / math.sqrt(0.05 / 3)
    got = lg.surprise(0.5, [9.0, 0.1, 0.2, 0.3, 0.4])  # only the latest four count
    assert round(got.value, 4) == round(expected, 4) == 1.9365


@pytest.mark.req("FR-18-AC2")
@pytest.mark.code("src/earnings/linguistic.py")
def test_four_equal_earlier_calls_make_the_surprise_unavailable_not_infinite():
    got = lg.surprise(0.5, [0.2, 0.2, 0.2, 0.2])
    assert got.value is None and "zero" in got.reason
    assert lg.surprise(0.5, [0.1, 0.2, 0.3]) == lg.Value(None, lg.LIMITED)


# ---- with the database ------------------------------------------------------------------------


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    return get_engine("worker")


def call_on(engine, day, sentence, ref):
    tid = store(engine, [turn("Max Poe", "management", "prepared", sentence)], ref)
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE transcript SET call_date = :d WHERE transcript_id = :t"),
            {"d": day, "t": tid},
        )
    fb.score_transcript(engine, tid, FakeScorer(), split_on_stops)
    return tid


@pytest.mark.req("FE-18", "FE-26", "FR-07-AC3", "FR-18-AC3")
@pytest.mark.code("src/earnings/linguistic.py")
def test_a_later_call_planted_after_the_cutoff_changes_nothing(worker):
    sentences = ["Sales grew.", "Sales fell.", "We met.", "Sales grew.", "Sales fell."]
    ids = [call_on(worker, date(2019, m, 1), s, f"c{m}")
           for m, s in zip((1, 3, 5, 7, 9), sentences, strict=True)]  # fmt: skip
    cutoff = date(2019, 12, 1)
    value, source = lg.surprise_before(worker, CID, cutoff, "r1")
    assert value.value is not None and source == ids[-1]
    call_on(worker, cutoff, "Sales grew.", "on-the-day")  # on the cutoff day: not before it
    call_on(worker, date(2020, 3, 1), "Sales fell.", "later")
    assert lg.surprise_before(worker, CID, cutoff, "r1") == (value, source)
    early = lg.surprise_before(worker, CID, date(2019, 9, 1), "r1")
    assert early == (lg.Value(None, lg.LIMITED), ids[-2])
    # a call with no sentiment is not skipped over in favour of an older one
    with worker.begin() as conn:
        conn.execute(
            text("UPDATE transcript_sentence SET analytic = false WHERE transcript_id = :t"),
            {"t": ids[2]},
        )
    gone = lg.surprise_before(worker, CID, cutoff, "r1")[0]
    assert gone.value is None and "no sentiment" in gone.reason


@pytest.mark.req("FE-29", "FE-13")
@pytest.mark.code("src/earnings/linguistic.py")
def test_counting_twice_writes_nothing_and_an_uncounted_sentence_is_never_read_as_zero(worker):
    tid = store(worker, TURNS)
    fb.score_transcript(worker, tid, FakeScorer(), split_on_stops)
    assert lg.uncounted(worker) == [tid]
    with pytest.raises(LookupError, match="not counted under"):
        lg.stored_rows(worker, tid, "r1")
    written = lg.count_transcript(worker, tid, WORDS, parse)
    rows = lg.stored_rows(worker, tid, "r1")
    assert written == len(rows) > 0 and lg.uncounted(worker) == []
    assert lg.count_transcript(worker, tid, WORDS, parse) == 0
    assert sum(r.words for r in rows) > 0


@pytest.mark.req("FE-02-AC1")
@pytest.mark.code("src/earnings/linguistic.py", "src/earnings/sentences.py")
def test_the_hedge_count_is_the_same_with_and_without_the_safe_harbour_passage(worker):
    assert "may" in HARBOUR.lower() or "could" in HARBOUR.lower()  # it holds hedge words
    without = [dict(t, text=t["text"].replace(HARBOUR + " ", "")) for t in TURNS]
    totals = []
    for n, turns in enumerate((TURNS, without)):
        tid = store(worker, turns, f"harbour-{n}")
        fb.score_transcript(worker, tid, FakeScorer(), split_on_stops)
        lg.count_transcript(worker, tid, WORDS, parse)
        rows = lg.stored_rows(worker, tid, "r1")
        totals.append(sum(r.hedges for r in rows if r.analytic))
    assert totals[0] == totals[1]
    # the passage's own hedge words are there in the rows, only left out of the feature
    assert sum(lg.count_sentence(tokens(s.text), s.text, WORDS, None).hedges
               for s in sn.sentences(TURNS, split_on_stops) if not s.analytic) > 0  # fmt: skip


@pytest.mark.req("FE-13")
@pytest.mark.code("src/earnings/linguistic.py", "src/earnings/migrations/versions")
def test_each_count_is_stored_with_the_rules_that_made_it_and_old_rules_are_counted_again(
    worker, monkeypatch
):
    from sqlalchemy.exc import IntegrityError

    tid = store(worker, TURNS)
    fb.score_transcript(worker, tid, FakeScorer(), split_on_stops)
    lg.count_transcript(worker, tid, WORDS, parse)
    version = lg.rule_version()
    assert "negation 1" in version and "guidance 2" in version and lg.LIST_SHA256[:12] in version

    def versions():
        with worker.connect() as conn:
            return set(conn.execute(text("SELECT linguistic_version FROM transcript_sentence"))
                       .scalars())  # fmt: skip

    assert versions() == {version}
    with pytest.raises(IntegrityError):  # the database refuses counts that do not say how
        with worker.begin() as conn:
            conn.execute(text("UPDATE transcript_sentence SET linguistic_version = NULL"))
    monkeypatch.setattr(lg, "NEGATION_RULE_VERSION", "2")  # SYNTHETIC: a changed rule
    assert lg.uncounted(worker) == [tid]
    with pytest.raises(LookupError):
        lg.stored_rows(worker, tid, "r1")
    assert lg.count_transcript(worker, tid, WORDS, parse) > 0 and versions() == {lg.rule_version()}
    assert lg.uncounted(worker) == []


@pytest.mark.req("FE-13", "FR-16")
@pytest.mark.code("src/earnings/finbert.py", "src/earnings/linguistic.py")
def test_a_rescored_sentence_loses_the_counts_of_its_old_text(worker):
    turns = [turn("Max Poe", "management", "prepared", "We may grow. Sales fell.")]
    tid = store(worker, turns)
    fb.score_transcript(worker, tid, FakeScorer(), split_on_stops)
    lg.count_transcript(worker, tid, WORDS, parse)
    with worker.begin() as conn:
        conn.execute(
            text("UPDATE transcript SET turns = CAST(:j AS jsonb) WHERE transcript_id = :t"),
            {"t": tid, "j": json.dumps([dict(turns[0], text="We grew. Sales fell.")])},
        )
    fb.score_transcript(worker, tid, FakeScorer(), split_on_stops)
    assert lg.uncounted(worker) == [tid]
    with pytest.raises(LookupError):
        lg.stored_rows(worker, tid, "r1")
    lg.count_transcript(worker, tid, WORDS, parse)
    assert [r.hedges for r in lg.stored_rows(worker, tid, "r1")] == [0, 0]  # "may" is gone


@pytest.mark.req("FE-14")
@pytest.mark.code("src/earnings/linguistic.py")
def test_counting_judges_later_periods_against_the_calls_own_fiscal_period(worker):
    turns = [turn("Max Poe", "management", "prepared", "We guide fiscal 2021. We saw fiscal 2019.")]
    tid = store(worker, turns)
    with worker.begin() as conn:
        conn.execute(
            text("UPDATE transcript SET fiscal_year = 2020, fiscal_quarter = 2 "
                 "WHERE transcript_id = :t"), {"t": tid},
        )  # fmt: skip
    fb.score_transcript(worker, tid, FakeScorer(), split_on_stops)
    lg.count_transcript(worker, tid, WORDS, parse)
    assert [r.forward_guidance for r in lg.stored_rows(worker, tid, "r1")] == [True, False]


@pytest.mark.req("FE-18", "FR-16")
@pytest.mark.code("src/earnings/linguistic.py")
def test_the_surprise_reads_one_model_revision_and_only_kept_calls(worker):
    sentences = ["Sales grew.", "Sales fell.", "We met.", "Sales grew.", "Sales fell."]
    ids = [call_on(worker, date(2019, m, 1), s, f"k{m}")
           for m, s in zip((1, 3, 5, 7, 9), sentences, strict=True)]  # fmt: skip
    cutoff = date(2019, 12, 1)
    expected = lg.surprise_before(worker, CID, cutoff, "r1")

    class Other(FakeScorer):  # SYNTHETIC second revision with other scores
        def score(self, texts):
            return [fb.Score(0.05, 0.9, 0.05, False) for _ in texts]

    fb.score_transcript(worker, ids[-1], Other("r2"), split_on_stops)
    assert lg.surprise_before(worker, CID, cutoff, "r1") == expected
    duplicate = call_on(worker, date(2019, 10, 1), "Sales grew.", "a-duplicate")
    assert lg.surprise_before(worker, CID, cutoff, "r1") != expected  # while it is kept
    with worker.begin() as conn:
        conn.execute(
            text("UPDATE transcript SET status = 'duplicate' WHERE transcript_id = :t"),
            {"t": duplicate},
        )
    assert lg.surprise_before(worker, CID, cutoff, "r1") == expected


@pytest.mark.req("FE-18", "FR-18")
@pytest.mark.code("src/earnings/linguistic.py")
def test_five_calls_that_span_more_than_460_days_give_no_surprise(worker):
    sentences = ["Sales grew.", "Sales fell.", "We met.", "Sales grew.", "Sales fell."]
    first = date(2019, 1, 1)
    days = [first, date(2019, 4, 1), date(2019, 7, 1), date(2019, 10, 1),
            first + timedelta(days=460)]  # fmt: skip
    ids = [call_on(worker, d, s, f"w{n}")
           for n, (d, s) in enumerate(zip(days, sentences, strict=True))]  # fmt: skip
    value, source = lg.surprise_before(worker, CID, date(2021, 1, 1), "r1")
    assert value.value is not None and source == ids[-1]  # exactly 460 days
    with worker.begin() as conn:
        conn.execute(
            text("UPDATE transcript SET call_date = call_date - 1 WHERE transcript_id = :t"),
            {"t": ids[0]},
        )
    value, source = lg.surprise_before(worker, CID, date(2021, 1, 1), "r1")
    assert value == lg.Value(None, lg.TOO_WIDE) and source == ids[-1]
