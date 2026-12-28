"""Retries and run records of the jobs run by hand (Feature Engineering FE-29; Ingestion IG-02,
IG-03). Every row here is SYNTHETIC.
"""

import pytest
from sqlalchemy import text

from earnings import batches, tasking
from earnings import features as ft
from earnings import linguistic as lg
from earnings.runlog import run_record


@pytest.mark.req("FE-29", "IG-02")
@pytest.mark.code("src/earnings/batches.py")
def test_a_failed_item_is_tried_three_more_times_with_waits_between_the_passes():
    tries, waits, done = {1: 0, 2: 0, 3: 0}, [], []

    def work(item):
        tries[item] += 1
        if item == 2 or (item == 3 and tries[item] < 3):
            raise KeyError(item)
        return item * 10

    errors = batches.with_retries([1, 2, 3], work, lambda i, r: done.append((i, r)), waits.append)
    assert errors == {2: "KeyError"}
    assert tries == {1: 1, 2: 4, 3: 3} and done == [(1, 10), (3, 30)]
    limits = [tasking.BACKOFF_SECONDS, 2 * tasking.BACKOFF_SECONDS, 4 * tasking.BACKOFF_SECONDS]
    assert len(waits) == 3 and all(0 <= w <= top for w, top in zip(waits, limits, strict=True))
    assert all(batches.wait_before(20) <= tasking.BACKOFF_MAX_SECONDS for _ in range(50))
    assert batches.with_retries([1], lambda i: i, lambda *_: None, waits.append) == {}
    assert len(waits) == 3  # nothing failed: nothing to wait for


def _last_run(engine, job):
    with engine.connect() as conn:
        return conn.execute(
            text("SELECT run_id, status, rows_read, rows_written, error_class FROM ingestion_run "
                 "WHERE job_name = :j ORDER BY run_id DESC LIMIT 1"), {"j": job},
        ).one()  # fmt: skip


@pytest.mark.req("IG-03-AC2", "FE-29", "IG-02")
@pytest.mark.code("src/earnings/features.py", "src/earnings/batches.py", "src/earnings/runlog.py")
def test_a_feature_run_with_failed_events_is_recorded_as_failed_and_dead_lettered(
    test_db, monkeypatch, capsys
):
    from earnings.db import get_engine

    engine = get_engine("worker")
    monkeypatch.setattr(batches.time, "sleep", lambda _: None)
    monkeypatch.setattr(ft, "usable_events", lambda e: [11, 12])

    def broken(*_args):
        raise RuntimeError("injected")

    monkeypatch.setattr(ft, "store_event", broken)
    assert ft.main(["x", "store"]) == 1
    run = _last_run(engine, "store-features")
    assert (run.status, run.rows_read, run.rows_written) == ("failed", 2, 0)
    assert run.error_class == "2 items failed"
    with engine.connect() as conn:
        letters = conn.execute(
            text("SELECT task_name, error_class, attempt_count, args_hash FROM dead_letter "
                 "WHERE run_id = :r"), {"r": run.run_id},
        ).all()  # fmt: skip
    assert [tuple(r[:3]) for r in letters] == [("store-features", "RuntimeError", 4)] * 2
    assert len({r.args_hash for r in letters}) == 2
    monkeypatch.setattr(ft, "store_event", lambda *_: {"new": 2, "same": 0, "changed": 0})
    assert ft.main(["x", "store"]) == 0
    assert _last_run(engine, "store-features").status == "succeeded"


@pytest.mark.req("IG-03-AC2", "FE-29")
@pytest.mark.code("src/earnings/linguistic.py", "src/earnings/batches.py")
def test_a_count_run_with_a_failed_call_is_recorded_as_failed(test_db, monkeypatch, capsys):
    from earnings.db import get_engine

    engine = get_engine("worker")
    monkeypatch.setattr(batches.time, "sleep", lambda _: None)
    monkeypatch.setattr(lg, "load_words", lambda path: frozenset({"may"}))
    monkeypatch.setattr(lg, "uncounted", lambda e: [5])

    def broken(*_args):
        raise ValueError("injected")

    monkeypatch.setattr(lg, "count_transcript", broken)
    assert lg.main(["x", "count"]) == 1
    run = _last_run(engine, "count-sentences")
    assert (run.status, run.error_class) == ("failed", "1 items failed")


@pytest.mark.req("IG-03")
@pytest.mark.code("src/earnings/batches.py", "src/earnings/runlog.py")
def test_a_run_without_failures_gets_no_dead_letter(test_db):
    from earnings.db import get_engine

    engine = get_engine("worker")
    with run_record(engine, "synthetic-job", "derived") as run:
        batches.record_failures(engine, "synthetic-job", run, {})
    assert _last_run(engine, "synthetic-job").status == "succeeded"
