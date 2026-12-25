"""The feature record: registry, prediction points, reasons, version and leakage (Feature
Engineering FE-23, FE-24, FE-26 to FE-28; Data SR-02; Product FR-24).

One SYNTHETIC company in which every feature has a value, so that a planted later record has
something to change. Sentences are split, scored and parsed by stand-ins.
"""

import dataclasses
from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text

from earnings import calendar as cal
from earnings import features as ft
from earnings import finbert as fb
from earnings import linguistic as lg
from test_events import CO, ENDS, _eps
from test_linguistic import WORDS, parse
from test_sentence_scores import FakeScorer, split_on_stops, turn
from test_tabular import sessions_ending_before

ANNOUNCED = ENDS[12] + timedelta(days=25)
while not cal.is_trading_day(ANNOUNCED):
    ANNOUNCED += timedelta(days=1)
ACCEPTED = datetime(ANNOUNCED.year, ANNOUNCED.month, ANNOUNCED.day, 21, tzinfo=UTC)
SESSION = cal.trading_day_for(ACCEPTED)  # after the close: the next session


def turns_of(n):
    """SYNTHETIC calls whose sentiment differs from call to call."""
    grew = " ".join(["Sales grew."] * (n % 4 + 1))
    fell = " ".join(["Costs fell."] * (n % 3 + 1))
    return [
        turn(
            "Max Poe", "management", "prepared", f"{grew} We may not stop next year. We met. {fell}"
        ),  # fmt: skip
        turn("Operator", "operator", "qa", "First question."),
        turn("Ann Lee", "analyst", "qa", "Could it be that sales fell?"),
        turn("Max Poe", "management", "qa", "It may be. Sales grew."),
    ]


def add_call(engine, day, ref, turns, call_at=None):
    sections = {k: "\n\n".join(f"{t['speaker']}: {t['text']}" for t in turns if t["section"] == k)
                for k in ("prepared", "qa")}  # fmt: skip
    import json

    with engine.begin() as conn:
        tid = conn.execute(
            text("INSERT INTO transcript (company_id, ticker, fiscal_year, fiscal_quarter, "
                 "call_date, call_at, source, source_ref, release_accession, "
                 "release_accepted_at, raw_text, raw_hash, cleaned_text, "
                 "cleaning_rules_version, turns, segmentation_status, boundary_turn) VALUES "
                 "(:c, 'SYN', 2020, 1, :d, :at, 's', :r, :r, now(), 'x', :h, :x, '1', "
                 "CAST(:t AS jsonb), 'ok', 1) RETURNING transcript_id"),
            {"c": CO, "d": day, "at": call_at, "r": ref, "h": "a" * 64,
             "x": "\n\n".join(sections.values()), "t": json.dumps(turns)},
        ).scalar_one()  # fmt: skip
        for kind, body in sections.items():
            conn.execute(
                text("INSERT INTO transcript_section (transcript_id, kind, text) "
                     "VALUES (:t, :k, :x)"), {"t": tid, "k": kind, "x": body},
            )  # fmt: skip
    fb.score_transcript(engine, tid, FakeScorer(), split_on_stops)
    lg.count_transcript(engine, tid, WORDS, parse)
    return tid


def add_event(engine, tid, announced, period, sue, ref, filed=None, accepted=None):
    with engine.begin() as conn:
        return conn.execute(
            text("INSERT INTO earnings_event (company_id, transcript_id, period_end, "
                 "announcement_date, announcement_time_utc, release_accession, eps_basis, "
                 "label_route, sue, incomplete, status, eps_filed_at) VALUES (:c, :t, :p, :d, "
                 ":at, :r, 'gaap-diluted', 'time-series', :s, true, 'included', :f) "
                 "RETURNING event_id"),
            {"c": CO, "t": tid, "p": period, "d": announced, "at": accepted, "r": ref, "s": sue,
             "f": filed or announced},
        ).scalar_one()  # fmt: skip


def add_filing(engine, end, revenue, filed):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO fundamentals_filing (company_id, period_start, period_end, revenue, "
                 "revenue_tag, gross_profit, operating_income, accession, filed_at) VALUES "
                 "(:c, :s, :e, :r, 'Revenues', :g, :o, :a, :f)"),
            {"c": CO, "s": end - timedelta(days=90), "e": end, "r": revenue, "g": revenue / 2,
             "o": revenue / 4, "a": f"{end}-{filed}", "f": filed},
        )  # fmt: skip


def add_price(engine, day, close):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO price_daily (company_id, ticker, price_date, close_raw, source, "
                 "source_version) VALUES (:c, 'SYN', :d, :v, 'synthetic', 'x')"),
            {"c": CO, "d": day, "v": close},
        )  # fmt: skip


@pytest.fixture
def world(test_db):
    from earnings.db import get_engine

    engine = get_engine("worker")
    _eps(engine, CO)  # 13 quarters, and a membership row
    for i, end in enumerate(ENDS[7:12]):
        add_filing(engine, end, 100 + 5 * i, end + timedelta(days=30))
    for k in range(5, 0, -1):  # five earlier calls, a quarter apart
        day = ANNOUNCED - timedelta(days=91 * k)
        tid = add_call(engine, day, f"call-{k}", turns_of(k))
        add_event(engine, tid, day, ENDS[12 - k], 6 - k, f"call-{k}")
    own = add_call(engine, ANNOUNCED, "own", turns_of(7), ACCEPTED + timedelta(hours=1))
    event = add_event(engine, own, ANNOUNCED, ENDS[12], 2.5, "own",
                      filed=ENDS[12] + timedelta(days=30), accepted=ACCEPTED)  # fmt: skip
    days = [d for d in sessions_ending_before(SESSION, 66)]
    for i, day in enumerate(days):
        add_price(engine, day, 100 + i)
    return engine, event, own


def both(engine, event):
    return {p: ft.build(engine, event, p, "r1") for p in ft.POINTS}


@pytest.mark.req("FE-27-AC1", "SR-02-AC1")
@pytest.mark.code("src/earnings/features.py", "src/earnings/feature_registry.csv")
def test_every_column_of_a_record_has_a_registry_entry_with_a_source(world):
    engine, event, _ = world
    entries = ft.registry()
    records = both(engine, event)
    seen = set()
    for point, record in records.items():
        assert list(record.values) == ft.columns(point)
        for name in record.values:
            assert entries[name].source and entries[name].as_of and entries[name].code
        seen |= set(record.values)
    assert seen == set(entries)  # no entry without a column either
    # the fixture gives every column a value, so the leakage test below can catch a change
    for point, record in records.items():
        assert record.reasons == {}, (point, record.reasons)


@pytest.mark.req("SR-02-AC2", "SR-02")
@pytest.mark.code("src/earnings/features.py")
def test_a_column_without_a_source_or_not_registered_fails(world, monkeypatch):
    rows = list(ft.registry().values())
    for change, word in (({"source": ""}, "source"), ({"source": "a-blog"}, "unknown source"),
                         ({"point": "T2"}, "prediction point"),
                         ({"as_of": " "}, "as_of")):  # fmt: skip
        with pytest.raises(ft.RegistryError, match=word):
            ft.check_registry([dataclasses.replace(rows[0], **change), *rows[1:]])
    with pytest.raises(ft.RegistryError, match="twice"):
        ft.check_registry([rows[0], rows[0]])
    engine, event, _ = world
    kept = ft.columns("T0")
    monkeypatch.setattr(ft, "columns", lambda point: kept[1:])  # one column not registered
    with pytest.raises(ft.RegistryError, match="differ"):
        ft.build(engine, event, "T0", "r1")


@pytest.mark.req("FE-23-AC1")
@pytest.mark.code("src/earnings/features.py")
def test_a_t0_record_holds_nothing_from_the_events_own_transcript(world):
    engine, event, own = world
    entries = ft.registry()
    t0 = ft.build(engine, event, "T0", "r1")
    t1 = ft.build(engine, event, "T1", "r1")
    assert [n for n in t0.values if entries[n].point == "T1"] == []
    assert [n for n in t1.values if entries[n].point == "T0"] == []
    # the T0 text comes from the latest earlier call, and its date is stored beside the values
    assert t0.as_of["text_call"] != own
    assert t0.as_of["text_call_date"] == (ANNOUNCED - timedelta(days=91)).isoformat()
    assert t1.as_of["text_call"] == own
    with engine.begin() as conn:  # change everything about the event's own transcript
        conn.execute(
            text("UPDATE transcript_sentence SET finbert_positive = 0.0, finbert_negative = 1.0, "
                 "finbert_neutral = 0.0, hedge_count = 3, negation_count = 3, "
                 "forward_guidance = true WHERE transcript_id = :t"), {"t": own},
        )  # fmt: skip
    assert ft.build(engine, event, "T0", "r1") == t0
    assert ft.build(engine, event, "T1", "r1") != t1


@pytest.mark.req("FE-26-AC1", "FE-26", "FE-23", "MD-03-AC2")
@pytest.mark.code("src/earnings/features.py", "src/earnings/tabular.py",
                  "src/earnings/linguistic.py")  # fmt: skip
def test_no_record_dated_on_or_after_the_cutoff_changes_any_column(world):
    engine, event, _ = world
    before = both(engine, event)
    assert all(v is not None for r in before.values() for v in r.values.values())
    later = ANNOUNCED + timedelta(days=60)
    # a call on the day (not the event's own) and a later one
    wild = [turn("Max Poe", "management", "prepared", "Sales fell. Costs grew. We may.")]
    for day, ref in ((ANNOUNCED, "on-the-day"), (later, "later")):
        tid = add_call(engine, day, ref, wild)
        add_event(engine, tid, day, ENDS[12] + timedelta(days=(day - ANNOUNCED).days + 1), -99,
                  ref)  # fmt: skip
    # an earlier call's event whose EPS was filed only on the day
    tid = add_call(engine, ANNOUNCED - timedelta(days=700), "old", wild)
    add_event(engine, tid, ANNOUNCED - timedelta(days=5), ENDS[3], 77, "old-late-eps",
              filed=ANNOUNCED)  # fmt: skip
    # filings dated on the day and later: a new quarter, and restatements of old ones
    add_filing(engine, ENDS[12], 9000, ANNOUNCED)
    add_filing(engine, ENDS[7], 1, ANNOUNCED)
    add_filing(engine, ENDS[11], 2, later)
    with engine.begin() as conn:
        for end, filed in ((ENDS[11], ANNOUNCED), (ENDS[6], later)):
            conn.execute(
                text("INSERT INTO eps_history (company_id, period_start, period_end, "
                     "period_kind, eps_diluted, accession, filed_at) VALUES "
                     "(:c, :s, :e, 'quarter', 99, :a, :f)"),
                {"c": CO, "s": end - timedelta(days=90), "e": end, "a": f"re-{filed}",
                 "f": filed},
            )  # fmt: skip
        conn.execute(
            text("INSERT INTO adjustment_factor (company_id, ex_date, kind, value, source, "
                 "source_version) VALUES (:c, :d, 'dividend', 50, 'synthetic', 'x')"),
            {"c": CO, "d": SESSION},
        )  # fmt: skip
    add_price(engine, SESSION, 9999)
    add_price(engine, SESSION + timedelta(days=1), 1)
    after = both(engine, event)
    for point in ft.POINTS:
        changed = {n: (before[point].values[n], v) for n, v in after[point].values.items()
                   if before[point].values[n] != v}  # fmt: skip
        assert changed == {}, point
    assert after == before


@pytest.mark.req("FE-24-AC2", "FE-23")
@pytest.mark.code("src/earnings/features.py")
def test_an_unavailable_column_is_empty_with_a_reason_code_and_never_zero(world):
    engine, event, _ = world
    with engine.begin() as conn:  # SYNTHETIC: a company with a single call and no other history
        tid = conn.execute(text("SELECT transcript_id FROM earnings_event WHERE event_id = :e"),
                           {"e": event}).scalar_one()  # fmt: skip
        conn.execute(
            text("UPDATE transcript SET call_date = :d, call_at = NULL WHERE transcript_id = :t"),
            {"d": ANNOUNCED - timedelta(days=2000), "t": tid},
        )
        conn.execute(
            text("UPDATE earnings_event SET announcement_date = :d, announcement_time_utc = :a, "
                 "transcript_date = :d, period_end = NULL WHERE event_id = :e"),
            {"d": ANNOUNCED - timedelta(days=2000), "a": ACCEPTED - timedelta(days=2000),
             "e": event},
        )  # fmt: skip
    record = ft.build(engine, event, "T0", "r1")
    assert set(record.values.values()) == {None}
    assert set(record.reasons) == set(record.values)
    assert record.reasons["prior_call_uncertainty_score"] == "no_earlier_call"
    assert record.reasons["surprise_trend"] == "limited_history"
    assert all(code == ft.reason_code(code) and code for code in record.reasons.values())


@pytest.mark.req("FE-29", "FE-24")
@pytest.mark.code("src/earnings/features.py")
def test_a_call_that_is_not_scored_is_an_error_and_not_a_row_of_missing_values(world):
    engine, event, _ = world
    with pytest.raises(LookupError, match="not scored"):
        ft.build(engine, event, "T1", "a-revision-never-scored")


@pytest.mark.req("FE-28-AC1", "FE-10-AC2")
@pytest.mark.code("src/earnings/features.py")
def test_changing_any_part_gives_a_new_version(monkeypatch, tmp_path):
    parts = ft.version_parts()
    base = ft.version_of(parts)
    assert set(parts) >= {"registry", "code", "finbert_revision", "splitter", "word_list",
                          "negation_rule", "guidance_rule", "safe_harbour_rule",
                          "role_rule"}  # fmt: skip
    for name in parts:
        assert ft.version_of({**parts, name: parts[name] + "x"}) != base, name
    # and each part is read from the thing it stands for
    for module, attribute, name in (
        (fb, "REVISION", "finbert_revision"), (ft.sn, "PINNED_SPLITTER", "splitter"),
        (lg, "LIST_VERSION", "word_list"), (lg, "NEGATION_RULE_VERSION", "negation_rule"),
        (lg, "GUIDANCE_RULE_VERSION", "guidance_rule"),
        (ft.sn, "SAFE_HARBOUR_RULE_VERSION", "safe_harbour_rule"),
        (ft.roles, "ROLE_RULE_VERSION", "role_rule"),
    ):  # fmt: skip
        with monkeypatch.context() as patch:
            patch.setattr(module, attribute, getattr(module, attribute) + "9")
            assert ft.version_parts()[name] != parts[name], name
    changed = tmp_path / "registry.csv"
    changed.write_bytes(ft.REGISTRY.read_bytes() + b"\n")
    with monkeypatch.context() as patch:
        patch.setattr(ft, "REGISTRY", changed)
        assert ft.version_parts()["registry"] != parts["registry"]
    # the code part follows the source of each module that computes a value
    for name in ft.VALUE_MODULES:
        assert (ft.HERE / name).exists(), name
    with monkeypatch.context() as patch:
        patch.setattr(ft, "VALUE_MODULES", ft.VALUE_MODULES[:-1])
        assert ft.version_parts()["code"] != parts["code"]


@pytest.mark.req("FE-28-AC2")
@pytest.mark.code("src/earnings/features.py")
def test_two_runs_give_the_same_version_and_the_same_values(world):
    engine, event, _ = world
    first, second = both(engine, event), both(engine, event)
    assert first == second
    assert (
        ft.version_of(ft.version_parts())
        == ft.feature_set_version()
        == (first["T0"].feature_set_version)
    )


def owner_engine(test_db):
    """The test database through its owner, which replay needs in order to delete."""
    import os

    from sqlalchemy import create_engine
    from sqlalchemy.pool import NullPool

    from earnings.db import get_engine

    url = get_engine("worker").url.set(
        username=os.environ["POSTGRES_USER"], password=os.environ["POSTGRES_PASSWORD"]
    )
    assert url.database == test_db
    return create_engine(url, poolclass=NullPool)


def count_records(engine):
    with engine.connect() as conn:
        return conn.execute(text("SELECT count(*) FROM feature_vector")).scalar_one()


@pytest.mark.req("FE-29-AC1", "DB-13")
@pytest.mark.code("src/earnings/features.py", "src/earnings/migrations/versions")
def test_storing_twice_leaves_the_same_rows(world):
    engine, event, _ = world
    assert ft.store_event(engine, event, "r1") == {"new": 2, "same": 0, "changed": 0}
    with engine.connect() as conn:
        first = conn.execute(text("SELECT * FROM feature_vector ORDER BY 1, 2, 3")).all()
    assert ft.store_event(engine, event, "r1") == {"new": 0, "same": 2, "changed": 0}
    again = ft.store_many(engine, [event], "r1", sleep=lambda _: None)
    assert (again["same"], again["failed"]) == (2, [])
    with engine.connect() as conn:
        assert conn.execute(text("SELECT * FROM feature_vector ORDER BY 1, 2, 3")).all() == first
    assert count_records(engine) == 2
    assert {r.prediction_point for r in first} == {"T0", "T1"}
    assert all(r.feature_set_version == ft.feature_set_version() for r in first)


@pytest.mark.req("DB-13", "FE-29")
@pytest.mark.code("src/earnings/features.py")
def test_a_failure_leaves_no_half_event_and_the_others_are_still_stored(world, monkeypatch):
    engine, event, _ = world
    real = ft.store
    seen = []

    def failing(conn, record):
        seen.append(record.prediction_point)
        if record.prediction_point == "T1":
            raise RuntimeError("injected failure after the first record")
        return real(conn, record)

    monkeypatch.setattr(ft, "store", failing)
    assert ft.store_many(engine, [event, -1], "r1", lambda _: None)["failed"] == [event, -1]
    assert seen == ["T0", "T1"] * 4 and count_records(engine) == 0  # the first try and three more


@pytest.mark.req("DB-12-AC1", "DB-05")
@pytest.mark.code("src/earnings/migrations/versions")
def test_a_record_needs_a_version_a_known_point_and_a_free_key(world):
    from sqlalchemy.exc import IntegrityError

    engine, event, _ = world
    insert = ("INSERT INTO feature_vector (event_id, prediction_point, feature_set_version, "
              "features) VALUES (:e, :p, :v, '{}')")  # fmt: skip
    for point, version in (("T0", None), ("T0", ""), ("T2", "v1")):
        with pytest.raises(IntegrityError):
            with engine.begin() as conn:
                conn.execute(text(insert), {"e": event, "p": point, "v": version})
    with engine.begin() as conn:
        conn.execute(text(insert), {"e": event, "p": "T0", "v": "v1"})
        conn.execute(text(insert), {"e": event, "p": "T1", "v": "v1"})  # the other point
        conn.execute(text(insert), {"e": event, "p": "T0", "v": "v2"})  # another version
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(text(insert), {"e": event, "p": "T0", "v": "v1"})


@pytest.mark.req("VL-02-AC1")
@pytest.mark.code("src/earnings/replay.py")
def test_records_rebuilt_without_anything_from_the_cutoff_on_match_the_stored_ones(world, test_db):
    from earnings import replay

    engine, event, _ = world
    later = ANNOUNCED + timedelta(days=60)
    tid = add_call(engine, later, "later", turns_of(2))
    add_event(engine, tid, later, ENDS[12] + timedelta(days=91), -50, "later")
    add_filing(engine, ENDS[12], 9000, later)
    add_price(engine, SESSION, 5000)
    ft.store_event(engine, event, "r1")
    result = replay.replay(owner_engine(test_db), engine, [event], "r1")
    assert (result.events, result.records, result.mismatches) == (1, 2, [])
    # the rows from the cutoff on are really gone: the replay did not read a full copy
    with engine.connect() as conn:
        left = conn.execute(
            text("SELECT (SELECT count(*) FROM price_daily WHERE price_date >= :s), "
                 "(SELECT count(*) FROM earnings_event WHERE event_id <> :e AND "
                 "announcement_date >= :d), (SELECT count(*) FROM fundamentals_filing "
                 "WHERE filed_at >= :d)"), {"s": SESSION, "d": ANNOUNCED, "e": event},
        ).one()  # fmt: skip
    assert tuple(left) == (0, 0, 0)


@pytest.mark.req("VL-02-AC2")
@pytest.mark.code("src/earnings/replay.py", "src/earnings/features.py")
def test_a_record_built_from_a_later_price_is_reported_as_a_leak(world, test_db, monkeypatch):
    from earnings import replay

    engine, event, _ = world
    add_price(engine, SESSION, 5000)
    real = ft.prices.session_of_cutoff
    with monkeypatch.context() as patch:  # SYNTHETIC leak: prices read one session too far
        patch.setattr(ft.prices, "session_of_cutoff",
                      lambda e, i: real(e, i) + timedelta(days=1))  # fmt: skip
        ft.store_event(engine, event, "r1")
    result = replay.replay(owner_engine(test_db), engine, [event], "r1")
    assert result.mismatches and all(
        "values.price_momentum" in m["differs"] for m in result.mismatches
    )


@pytest.mark.req("VL-02")
@pytest.mark.code("src/earnings/replay.py")
def test_replay_refuses_a_database_that_is_not_a_copy(monkeypatch, test_db):
    from earnings import replay

    monkeypatch.setattr(replay, "ALLOWED_SUFFIXES", ("_replay",))  # now the test one is not
    with pytest.raises(replay.NotACopy):
        replay.require_copy(owner_engine(test_db))
    with pytest.raises(replay.NotACopy):
        replay.remove_from_the_cutoff(owner_engine(test_db), 1, "c", ANNOUNCED, SESSION, None)


@pytest.mark.req("FE-01", "FE-28")
@pytest.mark.code("src/earnings/sentences.py")
def test_the_pinned_splitter_is_the_one_the_worker_image_installs():
    from requirement_support import repo_path

    lock = repo_path("requirements-worker.lock").read_text("utf-8")
    docker = repo_path("Dockerfile").read_text("utf-8")
    assert "spacy==3.8.18" in lock and "en_core_web_sm-3.8.0" in docker
    assert ft.sn.PINNED_SPLITTER == "spacy 3.8.18; en_core_web_sm 3.8.0"


@pytest.mark.req("FE-28")
@pytest.mark.code("src/earnings/features.py")
def test_the_version_covers_every_module_that_computes_a_value():
    assert set(ft.VALUE_MODULES) == {
        "features.py", "tabular.py", "linguistic.py", "sentences.py", "finbert.py", "label.py",
        "prices.py", "financials.py", "calendar.py", "events.py", "transcripts.py", "speaker.py",
        "roles.py",
    }  # fmt: skip
    assert len(ft.VALUE_MODULES) == len(set(ft.VALUE_MODULES))
