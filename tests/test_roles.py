"""Speaker roles and the start of the questions, rule version 2 (Data TX-06; Ingestion IG-18;
Product FR-15; decision C-73). Every call here is SYNTHETIC.
"""

import json
from datetime import date

import pytest
from sqlalchemy import text

from earnings import finbert as fb
from earnings import roles
from earnings import transcripts as tr
from test_sentence_scores import CID, FakeScorer, split_on_stops

OP = "Operator"


def call(*pairs):
    return [{"speaker": s, "text": t} for s, t in pairs]


def of(turns, earlier=frozenset(), boundary="find"):
    b = tr.find_boundary(turns) if boundary == "find" else boundary
    return b, [(t["speaker"], t["role"]) for t in tr.label_turns(turns, b, earlier)]


@pytest.mark.req("IG-18")
@pytest.mark.code("src/earnings/transcripts.py")
def test_a_hand_over_to_a_caller_starts_the_questions_after_one_other_speaker():
    turns = call(("Ida Row", "Welcome."), (OP, "We go to the line of Ann Lee."),
                 ("Ann Lee", "Why?"))  # fmt: skip
    assert tr.find_boundary(turns) == 1
    assert tr.operator_question_boundary(turns) is None  # the rule used to check whose call it is
    for words in ("Our first question comes from Ann.", "The next caller comes from Ann.",
                  "Your question will be from Ann."):  # fmt: skip
        assert tr.find_boundary(call(("Ida", "Hello."), (OP, words), ("Ann Lee", "Why?"))) == 1
    # with nobody before it, it is the opening, not the start of the questions
    assert (
        tr.find_boundary(call((OP, "We go to the line of Ann Lee."), ("Ann Lee", "Why?"))) is None
    )
    plain = call(("A", "x"), ("B", "y"), (OP, "[Operator Instructions]"), ("C", "z?"))
    assert tr.find_boundary(plain) == 2


CALL = call(
    (OP, "Good day."),
    ("Ida Row", "Welcome."),
    ("Max Poe", "Revenue grew."),
    (OP, "First question from the line of Ann Lee."),
    ("Ann Lee", "Why?"),
    ("Max Poe", "Prices."),
    ("Sam Orr", "And volumes."),  # a manager who did not speak before
    (OP, "Next, Ben Fox."),
    ("Ben Fox", "And costs?"),
    ("Sam Orr", "Lower."),
    ("Max Poe", "Yes."),
    (OP, "Next, Cy Day."),
    ("Cy Day", "Outlook?"),
    ("Sam Orr", "Good."),
    (OP, "Next, Dee Kay."),
    ("Dee Kay", "Margins?"),
    ("Sam Orr", "Wider."),
    ("Eve Ray", "May I follow up?"),  # never named, speaks once, asks
)


@pytest.mark.req("TX-06", "FR-15")
@pytest.mark.code("src/earnings/roles.py")
def test_roles_come_from_the_operators_introductions_and_how_a_person_takes_part():
    b, got = of(CALL)
    assert b == 3
    role = dict(got)
    assert role["Max Poe"] == role["Ida Row"] == "management"  # spoke before the questions
    assert {role[n] for n in ("Ann Lee", "Ben Fox", "Cy Day", "Dee Kay")} == {"analyst"}
    assert role["Sam Orr"] == "management"  # in four of the five blocks, asks nothing
    assert role["Eve Ray"] == "analyst"  # nothing says otherwise
    assert role[OP] == "operator"
    # a person seen giving a prepared speech on an earlier call is management
    assert dict(of(CALL, earlier=frozenset({"eve ray"}))[1])["Eve Ray"] == "management"
    # an analyst the operator names stays an analyst whatever earlier calls say
    assert dict(of(CALL, earlier=frozenset({"ann lee"}))[1])["Ann Lee"] == "analyst"


@pytest.mark.req("TX-06")
@pytest.mark.code("src/earnings/roles.py")
def test_someone_who_never_asks_and_speaks_twice_is_management():
    turns = call(("Ida Row", "Welcome."), (OP, "We go to the line of Ann Lee."),
                 ("Ann Lee", "Why?"), ("Sam Orr", "Costs."),
                 ("Sam Orr", "And prices."))  # fmt: skip
    assert dict(of(turns)[1])["Sam Orr"] == "management"
    once = call(("Ida Row", "Welcome."), (OP, "We go to the line of Ann Lee."),
                ("Ann Lee", "Why?"), ("Sam Orr", "Costs."))  # fmt: skip
    assert dict(of(once)[1])["Sam Orr"] == "analyst"


@pytest.mark.req("TX-06")
@pytest.mark.code("src/earnings/roles.py")
def test_the_sources_own_lists_decide_for_the_people_on_them():
    lists = call(("Executives", "Ida Row - Investors Max Q. Poe - Chief Eve Ray - Finance"),
                 ("Analysts", "Ann Lee - A Bank Sam Orr - B Bank"))  # fmt: skip
    _, got = of(lists + CALL)
    role = dict(got)
    assert role["Eve Ray"] == "management" and role["Sam Orr"] == "analyst"
    assert role["Max Poe"] == "management"  # a middle initial in the list
    # one list alone is not used, and a name on both is left to the rule
    one = of([lists[0], *CALL])[1]
    assert dict(one)["Eve Ray"] == "analyst"
    both = call(("Executives", "Eve Ray - x"), ("Analysts", "Eve Ray - y"))
    assert dict(of(both + CALL)[1])["Eve Ray"] == "analyst"
    assert roles.listed("Poe", " max poe ", " ann lee ") is None  # a surname alone is not enough
    assert roles.listed("Max Poe - Chief", " max poe ", " ann lee ") == "management"
    # without a start of the questions, only what the source states is known
    _, unknown = of(lists + CALL[:3], boundary=None)
    assert dict(unknown)["Max Poe"] == "management" and dict(unknown)["Ida Row"] == "management"
    _, bare = of(CALL[:3], boundary=None)
    assert {r for _, r in bare} == {"operator", "unknown"}


@pytest.mark.req("TX-06")
@pytest.mark.code("src/earnings/roles.py")
def test_only_long_statements_without_a_question_are_carried_to_later_calls():
    speech = "word " * roles.SPEECH_WORDS
    turns = call(("Ida Row", speech), ("Ann Lee", speech + "?"), ("Bob Hay", "short"),
                 (OP, speech), ("Max Poe", speech))  # fmt: skip
    assert roles.prepared_speakers(turns, 4) == {"ida row"}
    assert roles.prepared_speakers(turns, None) == set()
    assert roles.ROLE_RULE_VERSION == "2"


def _store(engine, turns, day, ref, found=True):
    """A stored call as an older rule might have left it: everyone after turn 3 an analyst, or,
    with `found` false, no start of the questions."""
    start = 3 if found else len(turns)
    old = [{**t, "section": "qa" if i >= start else "prepared",
            "role": "operator" if t["speaker"] == OP
            else "analyst" if i >= start else "management"}
           for i, t in enumerate(turns)]  # fmt: skip
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO company VALUES (:c, 'Northwind') ON CONFLICT DO NOTHING"), {"c": CID}
        )
        tid = conn.execute(
            text("INSERT INTO transcript (company_id, ticker, call_date, source, source_ref, "
                 "release_accession, release_accepted_at, raw_text, raw_hash, cleaned_text, "
                 "cleaning_rules_version, turns, segmentation_status, boundary_turn) VALUES "
                 "(:c, 'SYNW', :d, 's', :r, :r, now(), 'x', :h, :x, '1', CAST(:t AS jsonb), "
                 ":st, :b) RETURNING transcript_id"),
            {"c": CID, "d": day, "r": ref, "h": "a" * 64,
             "x": "\n\n".join(f"{t['speaker']}: {t['text']}" for t in turns),
             "st": "ok" if found else "failed", "b": 3 if found else None,
             "t": json.dumps(old)},
        ).scalar_one()  # fmt: skip
        for kind in ("prepared", "qa") if found else ("prepared",):
            conn.execute(
                text("INSERT INTO transcript_section (transcript_id, kind, text) "
                     "VALUES (:t, :k, :x)"),
                {"t": tid, "k": kind, "x": tr.section_text(old, kind)},
            )  # fmt: skip
    return tid


@pytest.mark.req("TX-06", "FR-16", "EQ-07")
@pytest.mark.code("src/earnings/transcripts.py", "src/earnings/finbert.py")
def test_reroling_stored_calls_changes_marks_once_and_rescores_nothing(test_db):
    from earnings.db import get_engine

    engine = get_engine("worker")
    speech = "Sales grew. " * 60
    later = call(("Ida Row", "Welcome."), (OP, "From the line of Ann Lee."), ("Ann Lee", "Why?"),
                 ("Zed Kim", "Costs fell."))  # fmt: skip
    first = _store(engine, [*CALL[:2], {"speaker": "Zed Kim", "text": speech}, *CALL[3:]],
                   date(2019, 1, 1), "first")  # fmt: skip
    second = _store(engine, later, date(2019, 4, 1), "second")
    for tid in (first, second):
        fb.score_transcript(engine, tid, FakeScorer(), split_on_stops)

    def snapshot():
        with engine.connect() as conn:
            scores = conn.execute(
                text("SELECT transcript_id, position, text, finbert_positive FROM "
                     "transcript_sentence ORDER BY 1, 2")
            ).all()  # fmt: skip
            speakers = dict(
                conn.execute(
                    text(
                        "SELECT t->>'speaker', t->>'role' FROM transcript, "
                        "jsonb_array_elements(turns) t WHERE transcript_id = :i"
                    ),
                    {"i": second},
                ).all()  # fmt: skip
            )
        return scores, speakers

    scores_before, _ = snapshot()
    done = tr.rerole(engine)
    assert done["changed"] == 2 and done["turns_with_new_role"] > 0 and done["start_moved"] == 1
    _, speakers = snapshot()
    assert speakers["Zed Kim"] == "management"  # a prepared speech on the earlier call
    assert tr.rerole(engine) == {"calls": 2, "changed": 0, "start_moved": 0,
                                 "turns_with_new_role": 0}  # fmt: skip
    result = fb.remark(engine, "r1", split_on_stops)
    assert result["failed"] == [] and result["marks_updated"] > 0
    assert snapshot()[0] == scores_before  # the same sentences with the same scores
    with engine.connect() as conn:  # each sentence now points at the section its turn is in
        wrong = conn.execute(
            text(
                "SELECT count(*) FROM transcript_sentence s JOIN transcript_section x "
                "USING (section_id) WHERE position(s.text in x.text) = 0"
            )
        ).scalar_one()
    assert wrong == 0


@pytest.mark.req("TX-06")
@pytest.mark.code("src/earnings/transcripts.py")
def test_loading_labels_a_call_from_earlier_calls_only():
    def prepared(company, day, ref, turns):
        labelled = tr.label_turns(turns, tr.find_boundary(turns))
        row = tr.SourceRow("S", 2019, 1, f"{day} 10:00:00", "x", turns)
        object.__setattr__(row, "stamp", f"{day} 10:00:00")
        p = tr.Prepared(row, company, "x", labelled, tr.find_boundary(turns), None, None)
        return p

    speech = "Sales grew. " * 60
    gave_speech = call(("Zed Kim", speech), ("Ida Row", "Thanks."), (OP, "A question from Ann."),
                       ("Ann Lee", "Why?"))  # fmt: skip
    asks_nothing = call(("Ida Row", "Welcome."), (OP, "From the line of Ann Lee."),
                        ("Ann Lee", "Why?"), ("Zed Kim", "Costs fell."))  # fmt: skip

    def zed(p):
        return next(t["role"] for t in p.turns if t["speaker"] == "Zed Kim")

    early = prepared("c1", "2019-01-01", "a", gave_speech)
    late = prepared("c1", "2019-04-01", "b", asks_nothing)
    tr._label_in_date_order([late, early])
    assert zed(late) == "management"
    # the speech comes later, or is on the same day, or belongs to another company: not used
    for company, day in (("c1", "2019-07-01"), ("c1", "2019-04-01"), ("c2", "2019-01-01")):
        other = prepared(company, day, "c", gave_speech)
        alone = prepared("c1", "2019-04-01", "b", asks_nothing)
        tr._label_in_date_order([other, alone])
        assert zed(alone) == "analyst", (company, day)


@pytest.mark.req("TX-06", "EQ-07")
@pytest.mark.code("src/earnings/transcripts.py")
def test_reroling_adds_a_new_section_and_never_deletes_one(test_db):
    from earnings.db import get_engine

    engine = get_engine("worker")
    tid = _store(engine, CALL, date(2019, 1, 1), "only")

    def kinds():
        with engine.connect() as conn:
            return sorted(
                conn.execute(
                    text("SELECT kind FROM transcript_section WHERE transcript_id = :t"), {"t": tid}
                ).scalars()
            )

    unsplit = [{**t, "section": "prepared", "role": "unknown"} for t in CALL]
    with pytest.raises(RuntimeError, match="would lose"):
        tr._write_roles(engine, tid, unsplit, None)
    assert kinds() == ["prepared", "qa"]
    # a call whose start of the questions the old rule did not find has no questions section
    short = call(("Ida Row", "Welcome."), (OP, "From the line of Ann Lee."), ("Ann Lee", "Why?"))
    new = _store(engine, short, date(2019, 7, 1), "new", found=False)

    def kinds_of(i):
        with engine.connect() as conn:
            return sorted(
                conn.execute(
                    text("SELECT kind FROM transcript_section WHERE transcript_id = :t"), {"t": i}
                ).scalars()
            )

    assert kinds_of(new) == ["prepared"]
    assert tr.rerole(engine)["start_moved"] >= 1
    assert kinds_of(new) == ["prepared", "qa"]
    with engine.connect() as conn:
        status, start = conn.execute(
            text("SELECT segmentation_status, boundary_turn FROM transcript WHERE "
                 "transcript_id = :t"), {"t": new}
        ).one()  # fmt: skip
    assert (status, start) == ("ok", 1)


@pytest.mark.req("TX-06")
@pytest.mark.code("src/earnings/roles.py")
def test_the_introduction_and_the_presence_across_blocks_decide_where_nothing_else_does():
    # named by the operator, speaks twice and asks nothing: still the caller
    named = call(("Ida Row", "Welcome."), (OP, "We go to the line of Ann Lee."),
                 ("Ann Lee", "A comment."), ("Ann Lee", "Another."))  # fmt: skip
    assert dict(of(named)[1])["Ann Lee"] == "analyst"
    # in four of five blocks but often ends an answer with a question: still management
    asking = [{**t, "text": "Does that help?"} if t["speaker"] == "Sam Orr" else t for t in CALL]
    assert dict(of(asking)[1])["Sam Orr"] == "management"
    assert dict(of(asking[:8])[1])["Sam Orr"] == "analyst"  # too few blocks to read the share


@pytest.mark.req("TX-06")
@pytest.mark.code("src/earnings/roles.py")
def test_someone_who_asks_in_half_of_what_they_say_stays_a_caller():
    turns = call(("Ida Row", "Welcome."), (OP, "We go to the line of Ann Lee."),
                 ("Ann Lee", "Why?"), ("Sam Orr", "Costs."),
                 ("Sam Orr", "And prices?"))  # fmt: skip
    assert dict(of(turns)[1])["Sam Orr"] == "analyst"


@pytest.mark.req("TX-06")
@pytest.mark.code("src/earnings/transcripts.py")
def test_a_speech_on_a_copy_that_was_not_kept_is_not_carried_to_later_calls(test_db):
    from earnings.db import get_engine

    engine = get_engine("worker")
    speech = "Sales grew. " * 60
    gave_speech = [*CALL[:2], {"speaker": "Zed Kim", "text": speech}, *CALL[3:]]
    asks_nothing = call(("Ida Row", "Welcome."), (OP, "From the line of Ann Lee."),
                        ("Ann Lee", "Why?"), ("Zed Kim", "Costs fell."))  # fmt: skip
    copy = _store(engine, gave_speech, date(2019, 1, 1), "copy")
    later = _store(engine, asks_nothing, date(2019, 4, 1), "later")
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE transcript SET status = 'duplicate' WHERE transcript_id = :t"), {"t": copy}
        )
    tr.rerole(engine)
    with engine.connect() as conn:
        turns = conn.execute(
            text("SELECT turns FROM transcript WHERE transcript_id = :t"), {"t": later}
        ).scalar_one()
    assert next(t["role"] for t in turns if t["speaker"] == "Zed Kim") == "analyst"
