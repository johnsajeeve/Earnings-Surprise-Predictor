"""Tabular features (Feature Engineering FE-19 to FE-22, FE-24, FE-26; Data FD-02, PX-02, LB-04;
rules approved in decision C-71).

Every row, price and filing here is SYNTHETIC. Expected values are worked out by hand in the
comments, except the dispersion check against the label, which compares two calculations.
"""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from sqlalchemy import text

from earnings import calendar as cal
from earnings import label, prices
from earnings import tabular as tb
from test_label import _announcement, _series, _versions

CID = "0000000001"
D = date(2020, 8, 3)  # a Monday


def quarter(end, revenue=100, gross=None, operating=None, tag="Revenues"):
    def number(v):
        return None if v is None else Decimal(str(v))

    return tb.Quarter(end, number(revenue), tag, number(gross), number(operating),
                      end + timedelta(days=30))  # fmt: skip


ENDS = [date(2019, 6, 30), date(2019, 9, 30), date(2019, 12, 31), date(2020, 3, 31),
        date(2020, 6, 30)]  # fmt: skip


def year_of(latest=110, earlier=100, **kw):
    return [quarter(ENDS[0], earlier), *(quarter(e, 999) for e in ENDS[1:4]),
            quarter(ENDS[4], latest, **kw)]  # fmt: skip


@pytest.mark.req("FE-19-AC1")
@pytest.mark.code("src/earnings/tabular.py")
def test_revenue_growth_is_against_the_same_quarter_a_year_earlier():
    got = tb.revenue_growth(year_of(110, 100))
    assert got.value == pytest.approx(0.10)  # (110 - 100) / 100
    assert got.detail == {"quarter_end": ENDS[4], "earlier_end": ENDS[0], "same_tag": True}
    assert tb.revenue_growth(year_of(80, 100, tag="Sales")).value == pytest.approx(-0.20)
    assert tb.revenue_growth(year_of(80, 100, tag="Sales")).detail["same_tag"] is False


@pytest.mark.req("FE-19", "FE-24")
@pytest.mark.code("src/earnings/tabular.py")
def test_revenue_growth_is_unavailable_without_a_positive_earlier_revenue():
    for earlier in (0, -5, None):
        got = tb.revenue_growth(year_of(110, earlier))
        assert got.value is None and "earlier revenue" in got.reason
    assert tb.revenue_growth(year_of(None)).reason == "no revenue in the latest quarter"
    assert tb.revenue_growth([]).reason == "no quarter filed before the day"
    latest = quarter(ENDS[4], 110)
    for days, found in ((380, True), (381, False), (350, True), (349, False)):
        got = tb.revenue_growth([quarter(ENDS[4] - timedelta(days=days), 100), latest])
        assert (got.value is not None) is found, days  # 365 days, within 15
    # an unchanged revenue is a real zero, not a missing value
    assert tb.revenue_growth(year_of(100, 100)).value == 0.0


@pytest.mark.req("FE-20-AC1", "FE-24")
@pytest.mark.code("src/earnings/tabular.py")
def test_a_company_without_gross_profit_has_no_gross_margin_not_a_zero():
    quarters = [quarter(ENDS[3], 200, gross=80, operating=20),
                quarter(ENDS[4], 200, operating=-30)]  # fmt: skip
    gross = tb.margin(quarters, "gross_profit")  # the latest quarter only: never an older one
    assert gross.value is None and gross.reason == "no gross profit in the latest quarter"
    assert tb.margin(quarters, "operating_income").value == pytest.approx(-0.15)
    assert tb.margin(quarters[:1], "gross_profit").value == pytest.approx(0.40)
    assert tb.margin([quarter(ENDS[4], 0, gross=1)], "gross_profit").value is None
    # a reported zero is a value, not a missing figure
    assert tb.margin([quarter(ENDS[4], 200, gross=0)], "gross_profit").value == 0.0
    with pytest.raises(ValueError):
        tb.margin(quarters, "revenue")


@pytest.mark.req("FE-21-AC1")
@pytest.mark.code("src/earnings/tabular.py")
def test_rising_surprises_give_a_positive_slope():
    assert tb.slope([1.0, 2.0, 3.0, 4.0]) == pytest.approx(1.0)
    # x = 0..3, y = 0, 1, 1, 2: sum (x - 1.5)(y - 1) = 3, sum (x - 1.5)^2 = 5
    assert tb.slope([0.0, 1.0, 1.0, 2.0]) == pytest.approx(0.6)
    assert tb.slope([4.0, 3.0, 2.0, 1.0]) == pytest.approx(-1.0)


# ---- momentum -----------------------------------------------------------------------------------


def sessions_ending_before(day, count):
    out, cursor = [], day
    while len(out) < count:
        cursor -= timedelta(days=1)
        if cal.is_trading_day(cursor):
            out.append(cursor)
    return out[::-1]


def series(closes, session=D):
    days = sessions_ending_before(session, len(closes))
    points = tuple((d, Decimal(str(c))) for d, c in zip(days, closes, strict=True))
    return prices.Series(prices.RAW, "synthetic", points)


@pytest.mark.req("FE-22-AC1")
@pytest.mark.code("src/earnings/tabular.py", "src/earnings/prices.py")
def test_momentum_is_the_total_return_over_63_sessions():
    closes = [50] + [100] * 63 + [110]  # 65 closes: the first is outside the window
    got = tb.momentum(series(closes), {}, {}, D)
    assert got.value == pytest.approx(0.10)
    assert got.detail["first"] == series(closes).points[1][0]
    paid = {series(closes).points[30][0]: Decimal(1)}  # a dividend of 1 on a close of 100
    assert tb.momentum(series(closes), {}, paid, D).value == pytest.approx(1.01 * 1.10 - 1)
    halved = [100] * 30 + [50] * 33 + [55]  # a 2-for-1 split on the 31st close
    split = {series(halved).points[30][0]: Decimal(2)}
    assert tb.momentum(series(halved), split, {}, D).value == pytest.approx(0.10)


@pytest.mark.req("FE-22", "FE-24")
@pytest.mark.code("src/earnings/tabular.py")
def test_momentum_is_unavailable_when_the_window_is_short_or_has_a_hole():
    assert tb.momentum(series([100] * 63), {}, {}, D).value is None  # 62 returns only
    assert tb.momentum(series([100] * 64), {}, {}, D).value == 0.0  # 63 returns, a real zero
    full = series([100] * 70)
    hole = prices.Series(full.kind, full.source, full.points[:40] + full.points[41:])
    assert "missing inside the window" in tb.momentum(hole, {}, {}, D).reason
    stale = prices.Series(full.kind, full.source, full.points[:-1])
    assert "before the announcement session is missing" in tb.momentum(stale, {}, {}, D).reason
    adjusted = prices.Series(prices.TOTAL_RETURN, "synthetic", full.points)
    with pytest.raises(prices.MixedSeriesError):  # one price basis only (PX-03)
        tb.momentum(adjusted, {}, {}, D)


@pytest.mark.req("FE-22-AC2", "FE-26", "PX-02")
@pytest.mark.code("src/earnings/tabular.py")
def test_a_planted_price_or_factor_from_the_session_on_changes_nothing():
    raw = series([100] * 64 + [120])
    base = tb.momentum(raw, {}, {}, D)
    later = ((D, Decimal(9999)), (D + timedelta(days=1), Decimal(1)))
    planted = prices.Series(raw.kind, raw.source, (*raw.points, *later))
    assert tb.momentum(planted, {D: Decimal(7)}, {D + timedelta(days=1): Decimal(50)}, D) == base


# ---- surprise dispersion ------------------------------------------------------------------------


@pytest.mark.req("FR-24", "LB-01")
@pytest.mark.code("src/earnings/tabular.py", "src/earnings/label.py")
def test_the_dispersion_is_the_number_the_label_divides_by():
    c = _series()
    versions, announced = _versions(c), _announcement(c)
    result = label.compute_sue(versions, announced)
    got = tb.surprise_dispersion(versions, announced, result.period_end)
    # the label is (EPS(q) - EPS(q-4)) over the dispersion
    assert got.value == pytest.approx((c[0] - c[4]) / float(result.sue), rel=1e-5)
    assert got.detail["differences"] == result.differences == 8


@pytest.mark.req("FE-26", "LB-04", "FE-24")
@pytest.mark.code("src/earnings/tabular.py")
def test_the_dispersion_never_reads_the_coming_quarter_or_anything_filed_later():
    c = _series()
    versions, announced = _versions(c), _announcement(c)
    coming = versions[-1]
    end = coming.period_end
    base = tb.surprise_dispersion(versions, announced, end)
    assert base.value is not None and coming.filed >= announced
    early = label.EpsVersion(coming.period_start, end, Decimal(999),
                             announced - timedelta(days=3))  # public, still unread  # fmt: skip
    assert tb.surprise_dispersion([*versions[:-1], early], announced, end) == base
    assert tb.surprise_dispersion(versions[:-1], announced, end) == base  # not stored at all
    restated = label.EpsVersion(versions[3].period_start, versions[3].period_end, Decimal(50),
                                announced)  # filed on the day: not before it  # fmt: skip
    assert tb.surprise_dispersion([*versions, restated], announced, end) == base
    short = tb.surprise_dispersion(versions[-9:], announced, end)
    assert short.value is None and "fewer than 6" in short.reason
    # the quarter before the coming one is missing: the one before that never stands in
    gap = tb.surprise_dispersion(versions[:-2], announced, end)
    assert gap.value is None and "not stored" in gap.reason
    assert tb.surprise_dispersion([], announced, end).reason == "no earlier quarterly EPS"
    # the previous quarter filed only on the day itself is not yet known
    before_it = versions[-2]
    on_day = label.EpsVersion(before_it.period_start, before_it.period_end, before_it.value,
                              announced)  # fmt: skip
    got = tb.surprise_dispersion([*versions[:-2], on_day, coming], announced, end)
    assert got.value is None and "not stored" in got.reason
    # a split counts only from the day it is known: a later one changes nothing
    future = [label.Split(Decimal(2), announced)]
    assert tb.surprise_dispersion(versions, announced, end, future) == base
    known = [label.Split(Decimal(2), announced - timedelta(days=400))]
    assert tb.surprise_dispersion(versions, announced, end, known) != base
    assert "not known" in tb.surprise_dispersion(versions, announced, None).reason


# ---- with the database ------------------------------------------------------------------------


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    engine = get_engine("worker")
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO company VALUES (:c, 'Synthetic')"), {"c": CID})
    return engine


def add_quarter(engine, end, revenue, filed, gross=None, derived=False, tag="r"):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO fundamentals_filing (company_id, period_start, period_end, revenue, "
                 "revenue_tag, gross_profit, derived, accession, filed_at) VALUES "
                 "(:c, :s, :e, :r, :t, :g, :d, :a, :f)"),
            {"c": CID, "s": end - timedelta(days=90), "e": end, "r": revenue, "t": tag,
             "g": gross, "d": derived, "a": f"{end}-{filed}-{derived}", "f": filed},
        )  # fmt: skip


def add_event(engine, number, announced, sue, filed=None, reason=None, period=None):
    with engine.begin() as conn:
        tid = conn.execute(
            text("INSERT INTO transcript (company_id, ticker, call_date, source, source_ref, "
                 "release_accession, release_accepted_at, raw_text, raw_hash, cleaned_text, "
                 "cleaning_rules_version, turns, segmentation_status) VALUES (:c, 'SYN', :d, 's', "
                 ":r, :r, now(), 'x', :h, 'x', '1', '[]', 'failed') RETURNING transcript_id"),
            {"c": CID, "d": announced, "r": f"e{number}", "h": "a" * 64},
        ).scalar_one()  # fmt: skip
        conn.execute(
            text("INSERT INTO earnings_event (company_id, transcript_id, period_end, "
                 "announcement_date, release_accession, eps_basis, label_route, sue, incomplete, "
                 "status, exclusion_reason, eps_filed_at) VALUES (:c, :t, :pe, :ad, :r, "
                 "'gaap-diluted', 'time-series', :sue, true, :st, :ex, :f)"),
            {"c": CID, "t": tid, "pe": period or announced - timedelta(days=30), "ad": announced,
             "r": f"e{number}", "sue": sue, "st": "excluded" if reason else "included",
             "ex": reason, "f": filed or announced},
        )  # fmt: skip


@pytest.mark.req("FE-19", "FE-26", "FD-02", "FD-03")
@pytest.mark.code("src/earnings/tabular.py")
def test_only_filings_before_the_day_are_read_and_the_first_filed_value_is_kept(worker):
    add_quarter(worker, ENDS[0], 100, date(2019, 7, 30))
    add_quarter(worker, ENDS[3], 150, date(2020, 4, 30))
    add_quarter(worker, ENDS[4], 110, D - timedelta(days=1))
    got = tb.revenue_growth(tb.quarters_before(worker, CID, D))
    assert got.value == pytest.approx(0.10)
    add_quarter(worker, ENDS[0], 55, date(2020, 7, 1))  # a restatement: the first value stays
    add_quarter(worker, date(2020, 9, 30), 999, D)  # filed on the day: not before it
    add_quarter(worker, ENDS[4], 888, D + timedelta(days=1))
    assert tb.revenue_growth(tb.quarters_before(worker, CID, D)) == got
    # a derived row fills what the reported one lacks, and nothing it has
    add_quarter(worker, ENDS[4], 777, D - timedelta(days=1), gross=22, derived=True)
    latest = tb.quarters_before(worker, CID, D)[-1]
    assert (latest.revenue, latest.gross_profit) == (110, 22)


@pytest.mark.req("FE-21-AC2", "ER-06-AC2", "FR-07-AC3")
@pytest.mark.code("src/earnings/tabular.py")
def test_three_earlier_surprises_are_limited_history(worker):
    for n, sue in enumerate((1, 2, 3)):
        add_event(worker, n, date(2019, 2 + 3 * n, 1), sue)
    got = tb.surprise_trend(worker, CID, D)
    assert got == tb.Feature(None, "Limited history", {})


@pytest.mark.req("FE-21", "FE-26", "LB-04")
@pytest.mark.code("src/earnings/tabular.py")
def test_the_trend_uses_the_four_latest_surprises_known_before_the_day(worker):
    days = [date(2019, 2, 1), date(2019, 5, 1), date(2019, 8, 1), date(2019, 11, 1),
            date(2020, 2, 1)]  # fmt: skip
    for n, (day, sue) in enumerate(zip(days, (9, 1, 2, 3, 4), strict=True)):
        add_event(worker, n, day, sue)
    got = tb.surprise_trend(worker, CID, D)
    assert got.value == pytest.approx(1.0) and got.detail["announced"] == days[1:]
    add_event(worker, 10, D, 100)  # announced on the day
    add_event(worker, 11, D - timedelta(days=5), 100, filed=D)  # its EPS was not yet filed
    # announced on the day although its EPS was filed the day before: the event is not earlier
    add_event(worker, 15, D, -50, filed=D - timedelta(days=1), period=date(2020, 7, 1))
    add_event(worker, 12, D + timedelta(days=90), -100)
    assert tb.surprise_trend(worker, CID, D) == got
    # a second event for a quarter already counted adds nothing: one surprise for each quarter
    add_event(worker, 16, days[-1] + timedelta(days=2), 4, period=days[-1] - timedelta(days=30))
    assert tb.surprise_trend(worker, CID, D).value == pytest.approx(1.0)
    # an event left out for another reason still has its surprise; a scale error does not count
    add_event(worker, 13, date(2020, 5, 1), 5, reason="transcript dated late")
    assert tb.surprise_trend(worker, CID, D).value == pytest.approx(1.0)
    add_event(worker, 14, date(2020, 6, 1), 6, reason="an input EPS value has a scale error")
    bad = tb.surprise_trend(worker, CID, D)
    assert bad.value is None and "scale error" in bad.reason


@pytest.mark.req("FE-24", "DB-09")
@pytest.mark.code("src/earnings/tabular.py")
def test_a_company_with_nothing_has_every_feature_unavailable_and_none_is_zero(worker):
    got = tb.features(worker, CID, D, D, date(2020, 6, 30))
    assert set(got) == {"revenue_growth", "gross_margin", "operating_margin", "surprise_trend",
                        "surprise_dispersion", "price_momentum"}  # fmt: skip
    assert all(f.value is None and f.reason for f in got.values()), got


@pytest.mark.req("FE-22", "FE-26", "PX-02", "DB-09")
@pytest.mark.code("src/earnings/tabular.py", "src/earnings/migrations/versions")
def test_momentum_read_from_the_database_ignores_later_rows(worker):
    raw = series([100] * 64 + [130])
    insert = ("INSERT INTO price_daily (company_id, ticker, price_date, close_raw, source, "
              "source_version) VALUES (:c, 'SYN', :d, :v, 'synthetic', 'x')")  # fmt: skip
    with worker.begin() as conn:
        for day, close in raw.points:
            conn.execute(text(insert), {"c": CID, "d": day, "v": close})
    base = tb.price_momentum(worker, CID, D)
    assert base.value == pytest.approx(0.30)
    with worker.begin() as conn:
        conn.execute(text(insert), {"c": CID, "d": D, "v": 5000})
        conn.execute(
            text("INSERT INTO adjustment_factor (company_id, ex_date, kind, value, source, "
                 "source_version) VALUES (:c, :d, 'dividend', 40, 'synthetic', 'x')"),
            {"c": CID, "d": D},
        )  # fmt: skip
    assert tb.price_momentum(worker, CID, D) == base


@pytest.mark.req("EQ-09-AC1")
@pytest.mark.code(".github/workflows/ci.yml", "src/earnings/schema.py")
def test_ci_reports_coverage_and_holds_each_feature_module_to_the_floor():
    from earnings.schema import FEATURE_MODULES
    from requirement_support import repo_path

    ci = repo_path(".github/workflows/ci.yml").read_text("utf-8")
    assert "coverage run -m pytest" in ci and "--fail-under=80" in ci
    for module in FEATURE_MODULES:
        assert module.removesuffix(".py") in ci, module


@pytest.mark.req("FE-19")
@pytest.mark.code("src/earnings/tabular.py")
def test_a_row_that_covers_a_year_is_not_read_as_a_quarter(worker):
    add_quarter(worker, ENDS[3], 150, date(2020, 4, 30))
    with worker.begin() as conn:
        conn.execute(
            text("INSERT INTO fundamentals_filing (company_id, period_start, period_end, revenue, "
                 "revenue_tag, derived, accession, filed_at) VALUES (:c, :s, :e, 600, 'Revenues', "
                 "false, 'year', :f)"),
            {"c": CID, "s": ENDS[4] - timedelta(days=364), "e": ENDS[4], "f": date(2020, 7, 30)},
        )  # fmt: skip
    assert [q.revenue for q in tb.quarters_before(worker, CID, D)] == [150]


@pytest.mark.req("FE-26", "LB-04", "FD-03")
@pytest.mark.code("src/earnings/tabular.py", "src/earnings/migrations/versions")
def test_the_dispersion_reads_the_first_filed_eps_and_never_a_restatement(worker):
    def eps(value, filed, tag):
        with worker.begin() as conn:
            conn.execute(
                text("INSERT INTO eps_history (company_id, period_start, period_end, period_kind, "
                     "eps_diluted, accession, filed_at) VALUES (:c, :s, :e, 'quarter', :v, :a, "
                     ":f)"),
                {"c": CID, "s": ENDS[0] - timedelta(days=90), "e": ENDS[0], "v": value, "a": tag,
                 "f": filed},
            )  # fmt: skip

    eps(1.0, date(2019, 7, 30), "first")
    eps(9.0, date(2020, 1, 15), "restated")  # before the day, and still not the one to read
    eps(5.0, D, "on-the-day")
    got = tb.eps_before(worker, CID, D)
    assert [(float(v.value), v.filed) for v in got] == [(1.0, date(2019, 7, 30))]
