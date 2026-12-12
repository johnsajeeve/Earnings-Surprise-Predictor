"""The threshold freeze and the refusal of the label stage before it (Data LB-06, VL-06; Product
SRS-07; Ingestion IG-19; decision C-73). Every row and value here is SYNTHETIC.
"""

from datetime import date, timedelta

import pytest
from sqlalchemy import text

from earnings import events as ev
from earnings import thresholds
from test_events import CO, ENDS, _eps, _fake_releases, _release, _transcript


@pytest.fixture
def engines(test_db):
    from earnings.db import get_engine

    return get_engine("worker"), get_engine("api")


def _training_events(worker, sues):
    """Events with these SUE values, one per day from March 2019, written directly."""
    with worker.begin() as conn:
        conn.execute(text("INSERT INTO company VALUES ('0000000009', 'Synthetic')"))
    for i, sue in enumerate(sues):
        day = date(2019, 3, 1) + timedelta(days=i)
        tid = _transcript(worker, "0000000009", 100 + i, day, f"t{i}")
        with worker.begin() as conn:
            conn.execute(
                text("INSERT INTO earnings_event (company_id, transcript_id, transcript_date, "
                     "information_date, announcement_date, release_accession, eps_basis, "
                     "label_route, sue, differences_used, splits_applied, incomplete, status) "
                     "VALUES ('0000000009', :t, :d, :d, :d, :a, 'diluted', 'time-series', :s, "
                     "8, 0, false, 'included')"),
                {"t": tid, "d": day, "a": f"t{i}", "s": sue},
            )  # fmt: skip


def _count(engine, table):
    with engine.connect() as conn:
        return conn.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()


@pytest.mark.req("IG-19-AC2")
@pytest.mark.code("src/earnings/events.py", "src/earnings/thresholds.py")
def test_ig_19_ac2_the_label_stage_run_without_a_freeze_record_fails(engines, monkeypatch):
    worker, _ = engines
    _eps(worker, CO, frozen=False)
    early = ENDS[3] + timedelta(days=25)  # 2021
    late = date(2022, 1, 3)  # SYNTHETIC: the first days of the validation year
    _transcript(worker, CO, 1, early, "rel-1")
    _transcript(worker, CO, 2, late, "rel-2")
    _fake_releases(monkeypatch, {CO: [_release(early, "rel-1"), _release(late, "rel-2")]})
    assert early.year <= 2021
    with pytest.raises(thresholds.NotFrozen, match="IG-19"):
        ev.build_events(worker)
    assert _count(worker, "earnings_event") == 0  # it failed before writing anything
    report = ev.build_events(worker, training_only=True)
    assert report["events"] == 1
    with worker.connect() as conn:
        assert (
            conn.execute(text("SELECT max(announcement_date) FROM earnings_event")).scalar()
            == early
        )
    _training_events(worker, [-1.0, 0.0, 1.0])
    thresholds.freeze(worker, -0.25, 0.25, "SYNTHETIC decision")
    assert ev.build_events(worker, [CO])["events"] == 2


@pytest.mark.req("IG-19-AC2")
@pytest.mark.code("src/earnings/events.py")
def test_a_call_in_2022_with_an_earlier_release_still_needs_the_freeze(engines, monkeypatch):
    worker, _ = engines
    _eps(worker, CO, frozen=False)
    _transcript(worker, CO, 1, date(2022, 1, 3), "rel-1")
    _fake_releases(monkeypatch, {CO: [_release(date(2021, 12, 31), "rel-1")]})
    with worker.begin() as conn:
        conn.execute(text("UPDATE transcript SET release_accepted_at = '2021-12-31 21:00+00'"))
    with pytest.raises(thresholds.NotFrozen):
        ev.build_events(worker)
    assert ev.build_events(worker, training_only=True)["events"] == 0


@pytest.mark.req("VL-06-AC2")
@pytest.mark.code("src/earnings/thresholds.py", "src/earnings/migrations/versions")
def test_vl_06_ac2_any_change_after_the_freeze_is_logged(engines):
    worker, api = engines
    values = [i / 10 for i in range(-100, 101)]  # 201 values: the percentiles are exact
    _training_events(worker, values)
    assert thresholds.current(worker) is None
    first, added = thresholds.freeze(worker, -0.25, 0.25, "SYNTHETIC decision one")
    assert added and (first.low, first.high, first.events) == (-0.25, 0.25, 201)
    assert (first.clip_low, first.clip_high) == (pytest.approx(-9.8), pytest.approx(9.8))
    assert (first.window_from, first.window_to) == (date(2015, 1, 1), date(2021, 12, 31))
    assert first.code_version == thresholds.code_version() and first.frozen_at is not None
    again, added = thresholds.freeze(worker, -0.25, 0.25, "SYNTHETIC decision one")
    assert not added and again == first
    with pytest.raises(ValueError, match="new record"):
        thresholds.freeze(worker, -0.5, 0.5, "SYNTHETIC decision one")
    with pytest.raises(ValueError, match="needs a record"):
        thresholds.freeze(worker, -0.5, 0.5, "  ")
    second, added = thresholds.freeze(worker, -0.5, 0.5, "SYNTHETIC: why it changed")
    assert added and thresholds.current(api) == second
    assert (second.low, second.high) == (-0.5, 0.5)  # the newest record is the one in force
    with worker.connect() as conn:
        kept = conn.execute(
            text("SELECT low, record FROM threshold_freeze ORDER BY freeze_id")
        ).all()
        runs = conn.execute(
            text("SELECT count(*) FROM ingestion_run WHERE job_name = 'freeze-thresholds' "
                 "AND status = 'succeeded'")
        ).scalar_one()  # fmt: skip
    assert [tuple(r) for r in kept] == [
        (-0.25, "SYNTHETIC decision one"),
        (-0.5, "SYNTHETIC: why it changed"),
    ]
    assert runs == 2


@pytest.mark.req("LB-06", "VL-06", "FE-25-AC1")
@pytest.mark.code("src/earnings/thresholds.py")
def test_only_the_training_window_enters_the_freeze(engines):
    worker, _ = engines
    with pytest.raises(LookupError):
        thresholds.freeze(worker, -0.25, 0.25, "SYNTHETIC")
    _training_events(worker, [float(i) for i in range(101)])
    with worker.begin() as conn:  # planted: later, earlier and excluded rows with extreme values
        for tid, day, status in ((100, "2022-01-03", "included"), (101, "2014-12-31", "included"),
                                 (102, "2019-05-01", "excluded")):  # fmt: skip
            conn.execute(
                text("UPDATE earnings_event SET announcement_date = :d, information_date = :d, "
                     "transcript_date = :d, sue = 1e9, status = :s, "
                     "exclusion_reason = CASE WHEN :s = 'excluded' THEN 'x' END WHERE "
                     "transcript_id IN (SELECT transcript_id FROM transcript "
                     "WHERE source_ref = :r)"),
                {"d": day, "s": status, "r": f"r{tid}"},
            )  # fmt: skip
    found, _ = thresholds.freeze(worker, -0.25, 0.25, "SYNTHETIC")
    assert found.events == 98 and found.clip_high < 101
    with worker.begin() as conn:  # changing 2023 data leaves every fitted value as it was
        conn.execute(
            text("UPDATE earnings_event SET announcement_date = '2023-06-01', information_date = "
                 "'2023-06-01', transcript_date = '2023-06-01', sue = -1e9 WHERE transcript_id IN "
                 "(SELECT transcript_id FROM transcript WHERE source_ref = 'r100')")
        )  # fmt: skip
    again, added = thresholds.freeze(worker, -0.25, 0.25, "SYNTHETIC")
    assert not added and (again.clip_low, again.clip_high) == (found.clip_low, found.clip_high)
    with pytest.raises(ValueError, match="above the upper"):
        thresholds.freeze(worker, 1.0, -1.0, "SYNTHETIC two")


@pytest.mark.req("IG-19-AC2")
@pytest.mark.code("src/earnings/events.py")
def test_a_release_in_2022_for_a_call_dated_2021_still_needs_the_freeze(engines, monkeypatch):
    worker, _ = engines
    _eps(worker, CO, frozen=False)
    _transcript(worker, CO, 1, date(2021, 12, 31), "rel-1")
    with worker.begin() as conn:
        conn.execute(text("UPDATE transcript SET release_accepted_at = '2022-01-03 21:00+00'"))
    _fake_releases(monkeypatch, {CO: [_release(date(2022, 1, 3), "rel-1")]})
    with pytest.raises(thresholds.NotFrozen):
        ev.build_events(worker)
    assert _count(worker, "earnings_event") == 0


@pytest.mark.req("VL-06-AC2")
@pytest.mark.code("src/earnings/migrations/versions")
def test_the_database_itself_refuses_a_freeze_without_a_record(engines):
    from sqlalchemy.exc import IntegrityError

    worker, _ = engines
    for blank in ("", "   "):
        with pytest.raises(IntegrityError), worker.begin() as conn:
            conn.execute(
                text("INSERT INTO threshold_freeze (low, high, clip_low, clip_high, window_from, "
                     "window_to, events, code_version, record) VALUES (-1, 1, -3, 3, "
                     "'2015-01-01', '2021-12-31', 1, 'synthetic', :r)"), {"r": blank},
            )  # fmt: skip
    assert _count(worker, "threshold_freeze") == 0
