"""One period reported with shifted dates is one period in the database reads (Database DB-09;
Data LB-04, FD-03; decision C-69). Every row here is SYNTHETIC.
"""

from datetime import date

import pytest
from sqlalchemy import text

CID = "0000000001"
FAR = date(2030, 1, 1)


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    engine = get_engine("worker")
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO company VALUES (:c, 'Synthetic')"), {"c": CID})
    return engine


def add(engine, table, start, end, value, filed, derived=False):
    column, extra, more = (
        ("eps_diluted", "period_kind, ", "'quarter', ")
        if table == "eps_history"
        else ("revenue", "", "")
    )
    with engine.begin() as conn:
        conn.execute(
            text(f"INSERT INTO {table} (company_id, period_start, period_end, {extra}{column}, "
                 f"derived, accession, filed_at) VALUES (:c, :s, :e, {more}:v, :d, :a, :f)"),
            {"c": CID, "s": start, "e": end, "v": value, "d": derived,
             "a": f"a-{value}", "f": filed},
        )  # fmt: skip


def read(engine, table, function, as_of=FAR):
    column = "eps_diluted" if table == "eps_history" else "revenue"
    with engine.connect() as conn:
        return [
            float(v)
            for v in conn.execute(
                text(f"SELECT {column} FROM {table}_{function}(:c, :d)"), {"c": CID, "d": as_of}
            ).scalars()
        ]


@pytest.mark.req("DB-09", "LB-04", "FD-03")
@pytest.mark.code("src/earnings/migrations/versions/0014_one_quarter_in_the_as_of_reads.py")
@pytest.mark.parametrize("table", ["eps_history", "fundamentals_filing"])
def test_a_quarter_refiled_with_shifted_dates_is_returned_once(worker, table):
    add(worker, table, date(2020, 1, 1), date(2020, 3, 31), 1, date(2020, 5, 1))
    # refiled with both dates shifted by exactly seven days: the same quarter
    add(worker, table, date(2020, 1, 8), date(2020, 4, 7), 2, date(2021, 5, 1))
    assert read(worker, table, "first_filed") == [1]
    assert read(worker, table, "as_of") == [2]  # the latest version known on the day
    assert read(worker, table, "as_of", date(2021, 5, 1)) == [1]  # filed that day: not yet known
    # eight days off is another period, and so is a longer period that ends the same day
    add(worker, table, date(2020, 1, 9), date(2020, 4, 8), 3, date(2021, 6, 1))
    assert len(read(worker, table, "first_filed")) == 2
    add(worker, table, date(2019, 4, 1), date(2020, 3, 31), 4, date(2020, 5, 2))
    assert 4 in read(worker, table, "first_filed") and 1 in read(worker, table, "first_filed")
    # a derived value is kept beside the reported one
    add(worker, table, date(2020, 1, 1), date(2020, 3, 31), 5, date(2020, 5, 3), derived=True)
    assert {1, 5} <= set(read(worker, table, "first_filed"))


@pytest.mark.req("DB-09", "LB-04")
@pytest.mark.code("src/earnings/migrations/versions/0014_one_quarter_in_the_as_of_reads.py")
def test_a_later_filing_cannot_change_how_earlier_ones_are_grouped(worker):
    # two periods eight days apart, then a later version between them, close to both
    add(worker, "eps_history", date(2020, 1, 1), date(2020, 3, 31), 1, date(2020, 5, 1))
    add(worker, "eps_history", date(2020, 1, 9), date(2020, 4, 8), 2, date(2020, 5, 2))
    before = read(worker, "eps_history", "as_of", date(2020, 6, 1))
    add(worker, "eps_history", date(2020, 1, 5), date(2020, 4, 4), 3, date(2021, 1, 1))
    assert read(worker, "eps_history", "as_of", date(2020, 6, 1)) == before == [1, 2]
    assert read(worker, "eps_history", "first_filed") == [1, 2]  # it joins the earlier one
    assert read(worker, "eps_history", "as_of") == [3, 2]


@pytest.mark.req("DB-09", "LB-04")
@pytest.mark.code("src/earnings/migrations/versions/0014_one_quarter_in_the_as_of_reads.py")
def test_another_company_and_the_other_kind_of_value_never_join_two_periods(worker):
    other = "0000000002"
    with worker.begin() as conn:
        conn.execute(text("INSERT INTO company VALUES (:c, 'Other synthetic')"), {"c": other})
        # filed first, dated between our two periods and within seven days of both
        conn.execute(
            text("INSERT INTO eps_history (company_id, period_start, period_end, period_kind, "
                 "eps_diluted, accession, filed_at) VALUES (:c, '2020-01-05', '2020-04-04', "
                 "'quarter', 9, 'other', '2019-01-01')"), {"c": other},
        )  # fmt: skip
    add(worker, "eps_history", date(2020, 1, 1), date(2020, 3, 31), 1, date(2020, 5, 1))
    add(worker, "eps_history", date(2020, 1, 9), date(2020, 4, 8), 2, date(2020, 5, 2))
    assert read(worker, "eps_history", "first_filed") == [1, 2]
    # a reported value between two derived ones that are ten days apart does not join them
    add(worker, "eps_history", date(2021, 1, 6), date(2021, 4, 5), 3, date(2021, 5, 1))
    add(worker, "eps_history", date(2021, 1, 1), date(2021, 3, 31), 4, date(2021, 5, 2), True)
    add(worker, "eps_history", date(2021, 1, 11), date(2021, 4, 10), 5, date(2021, 5, 3), True)
    assert sorted(read(worker, "eps_history", "first_filed")) == [1, 2, 3, 4, 5]
