"""Evaluation metrics, baselines and bootstrap intervals, fixed in code (Modelling MD-10, MD-15
to MD-18; Product TR-01, TR-06).

Pure Python, no data access. Classes are the indexes of eda.CLASSES: 0 miss, 1 in-line, 2 beat.
A probability row is in that order. The number of bootstrap resamples has no default: it is
pending (D-42 e).
"""

import math
import random
from collections import Counter
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Any

from earnings import eda

CLASSES = eda.CLASSES
MISS, INLINE, BEAT = (CLASSES.index(n) for n in ("miss", "in-line", "beat"))
TOP_FRACTION = 0.2  # MD-15: precision at the top 20% most confident predictions
LEVEL = 0.95


class MetricUndefined(ValueError):
    """The metric has no value on these events, for instance a class that never occurs."""


def predicted(probs: Sequence[float]) -> int:
    """The class with the largest probability; on a tie the lowest index."""
    return max(range(len(probs)), key=lambda k: (probs[k], -k))


def confidence(probs: Sequence[float]) -> float:
    """MD-10: the probability of the predicted class (calibrated probabilities go in)."""
    return max(probs)


def _check(y: Sequence[int], probs: Sequence[Sequence[float]]) -> None:
    if not y or len(y) != len(probs):
        raise MetricUndefined("events and probability rows must be the same, and not empty")
    if any(len(p) != len(CLASSES) for p in probs) or any(not 0 <= c < len(CLASSES) for c in y):
        raise MetricUndefined("three probabilities and a class of 0, 1 or 2 for each event")


def accuracy(y: Sequence[int], probs: Sequence[Sequence[float]]) -> float:
    _check(y, probs)
    return sum(predicted(p) == c for c, p in zip(y, probs, strict=True)) / len(y)


def confusion(y: Sequence[int], probs: Sequence[Sequence[float]]) -> list[list[int]]:
    """Rows are the true class, columns the predicted class."""
    _check(y, probs)
    grid = [[0] * len(CLASSES) for _ in CLASSES]
    for c, p in zip(y, probs, strict=True):
        grid[c][predicted(p)] += 1
    return grid


def per_class(y: Sequence[int], probs: Sequence[Sequence[float]]) -> list[dict[str, Any]]:
    """MD-16: precision, recall and F1 of each class, with its support and its share of the
    events. Precision is None for a class never predicted, recall None for a class that never
    occurs; F1 is then 0."""
    grid = confusion(y, probs)
    out: list[dict[str, Any]] = []
    for k, name in enumerate(CLASSES):
        hit, said, real = grid[k][k], sum(r[k] for r in grid), sum(grid[k])
        prec = hit / said if said else None
        rec = hit / real if real else None
        f1 = 2 * prec * rec / (prec + rec) if prec and rec else 0.0
        out.append({"class": name, "precision": prec, "recall": rec, "f1": f1,
                    "support": real, "share": real / len(y)})  # fmt: skip
    return out


def weighted_f1(y: Sequence[int], probs: Sequence[Sequence[float]]) -> float:
    rows = per_class(y, probs)
    return sum(float(r["f1"]) * float(r["support"]) for r in rows) / len(y)


def brier(y: Sequence[int], probs: Sequence[Sequence[float]]) -> float:
    """The mean over events of the sum over the three classes of (probability - outcome)^2."""
    _check(y, probs)
    total = 0.0
    for c, p in zip(y, probs, strict=True):
        total += sum((p[k] - (1.0 if k == c else 0.0)) ** 2 for k in range(len(CLASSES)))
    return total / len(y)


def precision_at_top(
    y: Sequence[int], probs: Sequence[Sequence[float]], fraction: float = TOP_FRACTION
) -> float:
    """Among the ceil(fraction x events) most confident predictions (ties in input order), the
    share whose predicted class is the true class."""
    _check(y, probs)
    take = math.ceil(fraction * len(y) - 1e-9)
    order = sorted(range(len(y)), key=lambda i: (-confidence(probs[i]), i))[:take]
    return sum(predicted(probs[i]) == y[i] for i in order) / take


def auc(positive: Sequence[float], negative: Sequence[float]) -> float:
    """The chance a positive scores above a negative; equal scores count one half. Worked out from
    the ranks (Mann-Whitney), so it takes n log n time; the result equals the pairwise count."""
    if not positive or not negative:
        raise MetricUndefined("AUC needs at least one event of each side")
    scores = sorted([(v, 1) for v in positive] + [(v, 0) for v in negative])
    rank_sum, i = 0.0, 0
    while i < len(scores):
        j = i
        while j + 1 < len(scores) and scores[j + 1][0] == scores[i][0]:
            j += 1
        average = (i + j) / 2 + 1  # tied scores share their average rank
        rank_sum += average * sum(flag for _, flag in scores[i : j + 1])
        i = j + 1
    n_pos, n_neg = len(positive), len(negative)
    return (rank_sum - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)


def auc_one_against_rest(y: Sequence[int], probs: Sequence[Sequence[float]]) -> float:
    """MD-15: three-class AUC, each class against the others, averaged over the classes."""
    _check(y, probs)
    each = []
    for k in range(len(CLASSES)):
        pos = [p[k] for c, p in zip(y, probs, strict=True) if c == k]
        neg = [p[k] for c, p in zip(y, probs, strict=True) if c != k]
        each.append(auc(pos, neg))
    return sum(each) / len(each)


def auc_beat_against_miss(y: Sequence[int], probs: Sequence[Sequence[float]]) -> float:
    """MD-15: events that are not in-line, scored by beat / (beat + miss) from the same model."""
    _check(y, probs)
    pos: list[float] = []
    neg: list[float] = []
    for c, p in zip(y, probs, strict=True):
        if c == INLINE:
            continue
        both = p[BEAT] + p[MISS]
        if both <= 0:
            raise MetricUndefined("beat and miss probabilities are both zero")
        (pos if c == BEAT else neg).append(p[BEAT] / both)
    return auc(pos, neg)


METRICS: dict[str, Callable[[Sequence[int], Sequence[Sequence[float]]], float]] = {
    "accuracy": accuracy,
    "weighted_f1": weighted_f1,
    "auc_three_class": auc_one_against_rest,
    "auc_beat_against_miss": auc_beat_against_miss,
    "brier": brier,
    "precision_at_top_20": precision_at_top,
}


def all_metrics(y: Sequence[int], probs: Sequence[Sequence[float]]) -> dict[str, float]:
    return {name: fn(y, probs) for name, fn in METRICS.items()}


# the two naive baselines (MD-18, TR-06)


def majority_class(train_classes: Sequence[int]) -> int:
    """The most common class of the training window; on a tie the lowest index."""
    if not train_classes:
        raise MetricUndefined("no training events")
    count = Counter(train_classes)
    return max(range(len(CLASSES)), key=lambda k: (count[k], -k))


@dataclass(frozen=True)
class Event:
    event_id: int
    company_id: int
    announced: str  # an ISO date, so that order is the text order
    cls: int


def previous_class(events: Sequence[Event], wanted: Sequence[int]) -> dict[int, int | None]:
    """For each wanted event, the class of the same company's previous event by announcement
    date, or None when there is none. `events` holds every event up to the last wanted one."""
    ordered = sorted(events, key=lambda e: (e.announced, e.event_id))
    last: dict[int, int] = {}
    found: dict[int, int | None] = {}
    for e in ordered:
        found[e.event_id] = last.get(e.company_id)
        last[e.company_id] = e.cls
    return {i: found[i] for i in wanted}


def one_hot(k: int) -> list[float]:
    return [1.0 if i == k else 0.0 for i in range(len(CLASSES))]


@dataclass(frozen=True)
class Comparison:
    """The rows every model and baseline is scored on, and the events left out (MD-18)."""

    event_ids: list[int]
    y: list[int]
    excluded: list[int]  # events with no previous event, left out for every model
    majority: list[list[float]]
    previous: list[list[float]]


def comparison_rows(
    events: Sequence[Event], wanted: Sequence[int], train_classes: Sequence[int]
) -> Comparison:
    """The events to score, without those that have no previous event. Both baselines are given
    as one-hot probabilities so the same metric code scores them."""
    by_id = {e.event_id: e for e in events}
    prior = previous_class(events, wanted)
    keep = [i for i in wanted if prior[i] is not None]
    major = majority_class(train_classes)
    return Comparison(
        event_ids=keep,
        y=[by_id[i].cls for i in keep],
        excluded=[i for i in wanted if prior[i] is None],
        majority=[one_hot(major) for _ in keep],
        previous=[one_hot(prior[i]) for i in keep],  # type: ignore[arg-type]
    )


# bootstrap by event (MD-17, TR-01)


@dataclass(frozen=True)
class Interval:
    estimate: float
    low: float
    high: float
    resamples: int
    skipped: int  # draws where the metric was undefined
    seed: int


def _percentile(sorted_values: Sequence[float], q: float) -> float:
    at = q * (len(sorted_values) - 1)
    lo = math.floor(at)
    hi = min(lo + 1, len(sorted_values) - 1)
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (at - lo)


def bootstrap(
    stat: Callable[[Sequence[int]], float], events: int, resamples: int, seed: int
) -> Interval:
    """95% percentile interval of `stat`, which takes the positions of the events drawn (with
    replacement, whole events). `resamples` has no default (D-42 e)."""
    if type(resamples) is not int or resamples < 1 or events < 1:
        raise ValueError("resamples and events are whole numbers of at least 1")
    rng = random.Random(seed)
    values: list[float] = []
    skipped = 0
    for _ in range(resamples):
        draw = [rng.randrange(events) for _ in range(events)]
        try:
            values.append(stat(draw))
        except MetricUndefined:
            skipped += 1
    if not values:
        raise MetricUndefined("the metric was undefined in every resample")
    values.sort()
    tail = (1 - LEVEL) / 2
    return Interval(stat(list(range(events))), _percentile(values, tail),
                    _percentile(values, 1 - tail), resamples, skipped, seed)  # fmt: skip


def metric_interval(
    name: str, y: Sequence[int], probs: Sequence[Sequence[float]], resamples: int, seed: int
) -> Interval:
    fn = METRICS[name]
    return bootstrap(
        lambda d: fn([y[i] for i in d], [probs[i] for i in d]), len(y), resamples, seed
    )


def difference_interval(
    name: str,
    y: Sequence[int],
    probs_a: Sequence[Sequence[float]],
    probs_b: Sequence[Sequence[float]],
    resamples: int,
    seed: int,
) -> Interval:
    """A minus B on the same events in every draw (the headline comparison, C-74 f)."""
    fn = METRICS[name]

    def stat(d: Sequence[int]) -> float:
        yy = [y[i] for i in d]
        return fn(yy, [probs_a[i] for i in d]) - fn(yy, [probs_b[i] for i in d])

    return bootstrap(stat, len(y), resamples, seed)
