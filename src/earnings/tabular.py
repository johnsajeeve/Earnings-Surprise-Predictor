"""Tabular features of one company before one day (Feature Engineering FE-19 to FE-22, FE-24;
Data FD-02, PX-02, PX-03, LB-04, LB-05; Product FR-24; rules approved in decision C-71).

Every function is given the day from which nothing may be used, and reads facts filed or traded
strictly before it. A feature that cannot be computed is unavailable with a reason, never zero.
EPS, fundamentals, prices and factors are read only through their as-of functions (DB-09).
"""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from statistics import median, stdev
from typing import Any

from sqlalchemy import Engine, text

from earnings import calendar as cal
from earnings import financials as fin
from earnings import label, prices

YEAR_DAYS = 365
YEAR_TOLERANCE_DAYS = 15  # the quarter a year earlier ends this close to 365 days before (C-71)
QUARTER_DAYS = range(80, 121)
TREND_EVENTS = 4  # FE-21
MOMENTUM_SESSIONS = 63  # FE-22


@dataclass(frozen=True)
class Feature:
    value: float | None
    reason: str | None = None  # why it is unavailable
    detail: dict[str, Any] = field(default_factory=dict)  # the dates behind the value


def _unavailable(reason: str, **detail: Any) -> Feature:
    return Feature(None, reason, detail)


# ---- fundamentals (FE-19, FE-20; FD-02, FD-03) ---------------------------------------------------


@dataclass(frozen=True)
class Quarter:
    end: date
    revenue: Decimal | None
    revenue_tag: str | None
    gross_profit: Decimal | None
    operating_income: Decimal | None
    filed: date


def quarters_before(engine: Engine, company_id: str, before: date) -> list[Quarter]:
    """The first-filed quarters filed before the day, oldest first. A reported quarter is
    preferred; a derived one fills a metric the reported one lacks."""
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT * FROM fundamentals_filing_first_filed(:c, :d) "
                 "ORDER BY period_end, derived"),
            {"c": company_id, "d": before},
        ).all()  # fmt: skip
    found: dict[date, Quarter] = {}
    for r in rows:
        if (r.period_end - r.period_start).days not in QUARTER_DAYS:
            continue
        same = next((e for e in found if abs((e - r.period_end).days) <= 7), None)
        if same is None:
            found[r.period_end] = Quarter(
                r.period_end, r.revenue, r.revenue_tag, r.gross_profit, r.operating_income,
                r.filed_at,
            )  # fmt: skip
        elif r.derived:
            q = found[same]
            found[same] = Quarter(
                q.end,
                q.revenue if q.revenue is not None else r.revenue,
                q.revenue_tag if q.revenue is not None else r.revenue_tag,
                q.gross_profit if q.gross_profit is not None else r.gross_profit,
                q.operating_income if q.operating_income is not None else r.operating_income,
                q.filed,
            )
    return [found[e] for e in sorted(found)]


def revenue_growth(quarters: Sequence[Quarter]) -> Feature:
    """The latest quarter's revenue against the same quarter a year earlier, over the earlier one
    (FE-19). The latest quarter is used however old it is, and its end date is kept (C-71)."""
    if not quarters:
        return _unavailable("no quarter filed before the day")
    latest = quarters[-1]
    detail: dict[str, Any] = {"quarter_end": latest.end}
    if latest.revenue is None:
        return _unavailable("no revenue in the latest quarter", **detail)
    wanted = latest.end - timedelta(days=YEAR_DAYS)
    near = [q for q in quarters[:-1] if abs((q.end - wanted).days) <= YEAR_TOLERANCE_DAYS]
    if not near:
        return _unavailable("no quarter a year earlier", **detail)
    earlier = min(near, key=lambda q: abs((q.end - wanted).days))
    detail |= {"earlier_end": earlier.end, "same_tag": earlier.revenue_tag == latest.revenue_tag}
    if earlier.revenue is None or earlier.revenue <= 0:
        return _unavailable("the earlier revenue is missing or not positive", **detail)
    return Feature(float((latest.revenue - earlier.revenue) / earlier.revenue), detail=detail)


def margin(quarters: Sequence[Quarter], part: str) -> Feature:
    """Gross profit or operating income over revenue, for the latest quarter (FE-20). A company
    that does not report the figure has no margin; nothing is worked out in its place."""
    if part not in ("gross_profit", "operating_income"):
        raise ValueError(part)
    if not quarters:
        return _unavailable("no quarter filed before the day")
    latest = quarters[-1]
    detail: dict[str, Any] = {"quarter_end": latest.end}
    top = getattr(latest, part)
    if top is None:
        return _unavailable(f"no {part.replace('_', ' ')} in the latest quarter", **detail)
    if latest.revenue is None or latest.revenue <= 0:
        return _unavailable("revenue is missing or not positive", **detail)
    return Feature(float(top / latest.revenue), detail=detail)


# ---- the trend of earlier surprises (FE-21; LB-04) -----------------------------------------------


def slope(values: Sequence[float]) -> float:
    """The least-squares slope of the values against 0, 1, 2, ..."""
    n = len(values)
    mean_x, mean_y = (n - 1) / 2, sum(values) / n
    top = sum((x - mean_x) * (y - mean_y) for x, y in enumerate(values))
    return top / sum((x - mean_x) ** 2 for x in range(n))


def surprise_trend(engine: Engine, company_id: str, before: date) -> Feature:
    """The slope of the SUE of the four most recent earlier events, per event (FE-21, C-71). An
    event counts if it was announced and its quarter's EPS filed before the day. If one of the
    four has a SUE built on an EPS value with a scale error, the four are not all valid."""
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT period_end, announcement_date, sue, exclusion_reason "
                 "FROM earnings_event WHERE company_id = :c AND sue IS NOT NULL "
                 "AND announcement_date < :d AND eps_filed_at < :d "
                 "ORDER BY announcement_date DESC, event_id DESC"),
            {"c": company_id, "d": before},
        ).all()  # fmt: skip
    chosen: list[Any] = []
    for r in rows:
        if r.period_end not in {c.period_end for c in chosen}:  # one surprise for each quarter
            chosen.append(r)
        if len(chosen) == TREND_EVENTS:
            break
    if len(chosen) < TREND_EVENTS:
        return _unavailable("Limited history")  # Product FR-07
    chosen.reverse()
    detail = {"announced": [r.announcement_date for r in chosen]}
    if any("scale error" in (r.exclusion_reason or "") for r in chosen):
        return _unavailable("an earlier surprise rests on a scale error", **detail)
    return Feature(slope([float(r.sue) for r in chosen]), detail=detail)


# ---- surprise dispersion (Product FR-24; LB-01, LB-02, LB-05) ------------------------------------


def eps_before(engine: Engine, company_id: str, before: date) -> list[label.EpsVersion]:
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT period_start, period_end, eps_diluted, filed_at, derived, accession "
                 "FROM eps_history_first_filed(:c, :d) WHERE period_kind = 'quarter'"),
            {"c": company_id, "d": before},
        ).all()  # fmt: skip
    return [label.EpsVersion(*r) for r in rows]


def surprise_dispersion(
    versions: Sequence[label.EpsVersion],
    before: date,
    quarter_end: date | None,
    splits: Sequence[label.Split] = (),
) -> Feature:
    """The standard deviation the label divides by, for the quarter ending `quarter_end` that is
    about to be announced: the seasonal differences of the quarters before it (up to 8, at least 6).

    `quarter_end` says which quarter is coming, which the company's fiscal calendar tells in
    advance. No value of that quarter is read: every value used was filed before the day and
    belongs to an earlier quarter."""
    if quarter_end is None:
        return _unavailable("the quarter being announced is not known")
    history = {
        v.period_end: v
        for v in label.first_filed(
            [v for v in versions if v.filed < before
             and (v.period_end - v.period_start).days in label.QUARTER_LENGTH
             and (quarter_end - v.period_end).days > label.SAME_QUARTER_DAYS]
        ).values()
    }  # fmt: skip
    if not history:
        return _unavailable("no earlier quarterly EPS")
    previous = max(history)
    if (quarter_end - previous).days not in label.QUARTER_GAP:
        return _unavailable("the quarter before this one is not stored", latest_end=previous)
    chain = label._chain(history, previous)  # chain[0] is the quarter before the coming one
    known = [s for s in splits if s.effective < before]
    clear = [s for s in known if not s.ambiguous]
    diffs: list[Decimal] = []
    used: list[date] = []
    for k in range(label.MAX_DIFFERENCES):
        if k + 4 >= len(chain):
            break
        a, b = history[chain[k]], history[chain[k + 4]]
        diffs.append(label.adjusted_value(a, clear)[0] - label.adjusted_value(b, clear)[0])
        used += [chain[k], chain[k + 4]]
    detail: dict[str, Any] = {"differences": len(diffs), "latest_end": previous}
    if len(diffs) < label.MIN_DIFFERENCES:
        return _unavailable("fewer than 6 prior seasonal differences", **detail)
    oldest = min(history[e].filed for e in set(used))
    if any(s.ambiguous and s.effective > oldest for s in known):
        return _unavailable("the share basis in the window is unknown", **detail)
    typical = median(abs(v.value) for v in history.values())
    if max(abs(history[e].value) for e in used) > label.SCALE_LIMIT and (
        typical <= label.SCALE_TYPICAL
    ):
        return _unavailable("an input EPS value has a scale error", **detail)
    label.assert_inputs_before([history[e].filed for e in set(used)], before)
    return Feature(float(stdev(diffs)), detail=detail)


# ---- price momentum (FE-22; PX-02, PX-03) --------------------------------------------------------


def momentum(
    raw: prices.Series,
    splits: dict[date, Decimal],
    dividends: dict[date, Decimal],
    session: date,
) -> Feature:
    """The total return from the close 63 sessions before the last close to the last close before
    the announcement session (FE-22, C-71). `raw` holds raw closes; any close or factor dated on or
    after the session is ignored. A missing day makes it unavailable, never a shorter or longer
    window."""
    points = tuple(p for p in raw.points if p[0] < session)
    if len(points) <= MOMENTUM_SESSIONS:
        return _unavailable("fewer than 63 trading days of returns before the session")
    window = points[-(MOMENTUM_SESSIONS + 1) :]
    first, last = window[0][0], window[-1][0]
    if sessions_between(last, session) != 1:
        return _unavailable("the close before the announcement session is missing", last=last)
    if sessions_between(first, last) != MOMENTUM_SESSIONS:
        return _unavailable("price days are missing inside the window", first=first, last=last)
    past = {d: v for d, v in splits.items() if d < session}
    paid = {d: v for d, v in dividends.items() if d < session}
    levels = prices.total_return(prices.Series(raw.kind, raw.source, window), past, paid)
    return Feature(
        float(levels.points[-1][1] / levels.points[0][1] - 1),
        detail={"first": first, "last": last},
    )


def sessions_between(start: date, end: date) -> int:
    """Exchange sessions after `start` up to and including `end`."""
    days, cursor = 0, start
    while cursor < end:
        cursor += timedelta(days=1)
        days += cal.is_trading_day(cursor)
    return days


def price_momentum(engine: Engine, company_id: str, session: date) -> Feature:
    raw = prices.momentum_window(engine, company_id, session)
    if not raw.points:
        return _unavailable("no prices for this company")
    with engine.connect() as conn:
        factors = conn.execute(
            text("SELECT kind, ex_date, value FROM adjustment_factor_as_of(:c, :d)"),
            {"c": company_id, "d": session},
        ).all()
    splits = {d: v for k, d, v in factors if k == "split"}
    dividends = {d: v for k, d, v in factors if k == "dividend"}
    return momentum(raw, splits, dividends, session)


# ---- all of them ---------------------------------------------------------------------------------


def features(
    engine: Engine, company_id: str, day: date, session: date, quarter_end: date | None
) -> dict[str, Feature]:
    """The tabular features of a company: facts filed before `day`, prices before `session`. For an
    event these are `events.cutoff_day`, `prices.session_of_cutoff` (decision C-17) and the event's
    own `period_end`, which says which quarter is coming."""
    quarters = quarters_before(engine, company_id, day)
    splits = fin.company_splits(engine, company_id)
    return {
        "revenue_growth": revenue_growth(quarters),
        "gross_margin": margin(quarters, "gross_profit"),
        "operating_margin": margin(quarters, "operating_income"),
        "surprise_trend": surprise_trend(engine, company_id, day),
        "surprise_dispersion": surprise_dispersion(
            eps_before(engine, company_id, day), day, quarter_end, splits
        ),
        "price_momentum": price_momentum(engine, company_id, session),
    }
