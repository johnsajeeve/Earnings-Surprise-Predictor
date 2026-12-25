"""The FinBERT pretraining-cutoff check (Modelling MD-20; Product FR-25).

For each calendar quarter, the rank correlation between call-level net sentiment and the event's
SUE, with the pretraining cutoff marked. Pure functions on the values given. The cutoff date has no
default: it is decision D-22 and is still open. Which events are passed in is the caller's choice;
sealed-year labels are not read until the one test read (C-74).
"""

import math
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date

MIN_EVENTS = 3  # fewer events than this in a quarter give no correlation


@dataclass(frozen=True)
class Point:
    event_id: int
    announced: date
    sentiment: float
    sue: float


@dataclass(frozen=True)
class QuarterRow:
    quarter: str  # for example 2019Q3
    events: int
    spearman: float | None  # None when it is undefined, with the reason
    reason: str | None
    after_cutoff: bool  # the quarter starts on or after the cutoff date


@dataclass(frozen=True)
class CutoffReport:
    cutoff: date
    series: list[QuarterRow]
    labelled_before: int  # quarters before the cutoff with a defined correlation
    labelled_after: int
    can_show_jump: bool
    statement: str


def quarter_of(day: date) -> tuple[int, int]:
    return day.year, (day.month - 1) // 3 + 1


def _ranks(values: Sequence[float]) -> list[float]:
    """Ranks from 1, tied values sharing their average rank."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def spearman(a: Sequence[float], b: Sequence[float]) -> float:
    """Pearson correlation of the ranks. Raises ValueError when it is undefined."""
    if len(a) != len(b) or len(a) < MIN_EVENTS:
        raise ValueError(f"needs at least {MIN_EVENTS} paired values")
    ra, rb = _ranks(a), _ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb, strict=True))
    va, vb = sum((x - ma) ** 2 for x in ra), sum((y - mb) ** 2 for y in rb)
    if va == 0 or vb == 0:
        raise ValueError("all values in one series are equal")
    return cov / math.sqrt(va * vb)


def build(points: Sequence[Point], cutoff: date) -> CutoffReport:
    """The per-quarter series with the cutoff marked, and a statement either way. `cutoff` is
    required: D-22 is open."""
    grouped: dict[tuple[int, int], list[Point]] = defaultdict(list)
    for p in points:
        grouped[quarter_of(p.announced)].append(p)
    series: list[QuarterRow] = []
    for (year, q), found in sorted(grouped.items()):
        start = date(year, 3 * q - 2, 1)
        try:
            rho = spearman([p.sentiment for p in found], [p.sue for p in found])
            reason = None
        except ValueError as err:
            rho, reason = None, str(err)
        series.append(QuarterRow(f"{year}Q{q}", len(found), rho, reason, start >= cutoff))
    before = sum(r.spearman is not None and not r.after_cutoff for r in series)
    after = sum(r.spearman is not None and r.after_cutoff for r in series)
    can = before > 0 and after > 0
    if can:
        statement = (
            f"{before} quarters before {cutoff} and {after} on or after it have a defined "
            "correlation; compare the two parts of the series for a jump."
        )
    else:
        side = "before" if before == 0 else "on or after"
        statement = (
            f"The check cannot show a jump: no quarter {side} the cutoff {cutoff} has a labelled "
            "correlation."
        )
    return CutoffReport(cutoff, series, before, after, can, statement)
