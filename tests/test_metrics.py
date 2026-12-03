"""Metrics, baselines and bootstrap intervals (Modelling MD-10, MD-15 to MD-18; Product TR-01,
TR-06). Every row is SYNTHETIC: a five-event table whose values were worked out by hand.

Events (true class, probabilities miss / in-line / beat), predicted class and confidence:
  e0 beat    .1 .2 .7   -> beat    .7   right
  e1 miss    .6 .3 .1   -> miss    .6   right
  e2 in-line .2 .5 .3   -> in-line .5   right
  e3 beat    .5 .2 .3   -> miss    .5   wrong
  e4 miss    .2 .3 .5   -> beat    .5   wrong
"""

import pytest

from earnings import metrics as m

Y = [2, 0, 1, 2, 0]
P = [[.1, .2, .7], [.6, .3, .1], [.2, .5, .3], [.5, .2, .3], [.2, .3, .5]]  # fmt: skip


@pytest.mark.req("MD-10-AC1")
@pytest.mark.code("src/earnings/metrics.py")
def test_confidence_is_the_largest_probability_and_the_class_is_its_index():
    assert [m.confidence(p) for p in P] == [0.7, 0.6, 0.5, 0.5, 0.5]
    assert [m.predicted(p) for p in P] == [2, 0, 1, 0, 2]
    assert m.predicted([0.4, 0.4, 0.2]) == 0  # a tie goes to the lowest index


@pytest.mark.req("MD-15-AC1")
@pytest.mark.code("src/earnings/metrics.py")
def test_every_metric_matches_the_hand_calculated_value():
    got = m.all_metrics(Y, P)
    assert got["accuracy"] == pytest.approx(3 / 5)
    assert got["weighted_f1"] == pytest.approx(0.6)  # (.5 x 2 + 1 x 1 + .5 x 2) / 5
    assert got["brier"] == pytest.approx(0.508)  # (.14 + .26 + .38 + .78 + .98) / 5
    assert got["precision_at_top_20"] == pytest.approx(1.0)  # one event, e0, and it is right
    assert got["auc_beat_against_miss"] == pytest.approx(0.75)  # 3 of 4 beat/miss pairs
    assert got["auc_three_class"] == pytest.approx((0.75 + 1.0 + 0.75) / 3)
    assert set(got) == set(m.METRICS)
    assert m.confusion(Y, P) == [[1, 0, 1], [0, 1, 0], [1, 0, 1]]


@pytest.mark.req("MD-15")
@pytest.mark.code("src/earnings/metrics.py")
def test_precision_at_the_top_takes_the_next_whole_number_and_breaks_ties_by_position():
    assert m.precision_at_top(Y, P, 0.4) == 1.0  # e0, e1
    assert m.precision_at_top(Y, P, 0.6) == 1.0  # + e2 (first of the three at .5)
    assert m.precision_at_top(Y, P, 0.8) == pytest.approx(3 / 4)  # + e3, wrong
    assert m.precision_at_top(Y[:1], P[:1]) == 1.0  # 0.2 of one event is one event


@pytest.mark.req("MD-15")
@pytest.mark.code("src/earnings/metrics.py")
def test_an_undefined_metric_is_refused_and_not_returned_as_a_number():
    with pytest.raises(m.MetricUndefined):
        m.auc_one_against_rest(
            [0, 0], [[0.5, 0.3, 0.2], [0.6, 0.2, 0.2]]
        )  # no event of two classes
    with pytest.raises(m.MetricUndefined):
        m.auc_beat_against_miss([1, 1], [[0.2, 0.6, 0.2]] * 2)  # only in-line
    with pytest.raises(m.MetricUndefined):
        m.accuracy([], [])
    with pytest.raises(m.MetricUndefined):
        m.accuracy([0, 1], [[1, 0, 0]])
    with pytest.raises(m.MetricUndefined):
        m.accuracy([3], [[1, 0, 0]])


@pytest.mark.req("MD-15")
@pytest.mark.code("src/earnings/metrics.py")
def test_a_perfect_and_a_reversed_ranking_give_auc_one_and_zero_and_ties_one_half():
    assert m.auc([0.9, 0.8], [0.1, 0.2]) == 1.0
    assert m.auc([0.1, 0.2], [0.9, 0.8]) == 0.0
    assert m.auc([0.5], [0.5]) == 0.5


@pytest.mark.req("MD-16")
@pytest.mark.code("src/earnings/metrics.py")
def test_per_class_precision_recall_and_the_class_shares():
    rows = {r["class"]: r for r in m.per_class(Y, P)}
    assert (rows["miss"]["precision"], rows["miss"]["recall"]) == (0.5, 0.5)
    assert (rows["in-line"]["precision"], rows["in-line"]["recall"]) == (1.0, 1.0)
    assert (rows["beat"]["precision"], rows["beat"]["recall"], rows["beat"]["f1"]) == (
        0.5,
        0.5,
        0.5,
    )
    assert [rows[c]["share"] for c in ("miss", "in-line", "beat")] == [0.4, 0.2, 0.4]
    # a class that is never predicted has no precision, and F1 0
    never = {r["class"]: r for r in m.per_class([0, 1], [[0.9, 0.05, 0.05], [0.8, 0.1, 0.1]])}
    assert never["in-line"]["precision"] is None and never["in-line"]["f1"] == 0.0


def events():
    """SYNTHETIC history: company 1 has events 1, 3, 5; company 2 has 2 and 4."""
    return [m.Event(1, 1, "2021-01-10", 2), m.Event(2, 2, "2021-02-01", 0),
            m.Event(3, 1, "2021-04-10", 1), m.Event(4, 2, "2021-05-01", 2),
            m.Event(5, 1, "2021-07-10", 0)]  # fmt: skip


@pytest.mark.req("MD-18")
@pytest.mark.code("src/earnings/metrics.py")
def test_baselines_use_the_training_majority_and_the_same_companys_previous_class():
    assert m.majority_class([0, 2, 2, 1]) == 2
    assert m.majority_class([0, 1]) == 0  # a tie goes to the lowest index
    prior = m.previous_class(events(), [1, 2, 3, 4, 5])
    assert prior == {1: None, 2: None, 3: 2, 4: 0, 5: 1}
    # the order is by date, not by the order the events are given
    assert m.previous_class(list(reversed(events())), [5]) == {5: 1}


@pytest.mark.req("MD-18")
@pytest.mark.code("src/earnings/metrics.py")
def test_events_with_no_previous_event_are_listed_and_left_out_for_every_model():
    rows = m.comparison_rows(events(), [1, 2, 3, 4, 5], [0, 0, 2])
    assert rows.excluded == [1, 2]
    assert rows.event_ids == [3, 4, 5] and rows.y == [1, 2, 0]
    assert rows.majority == [[1.0, 0.0, 0.0]] * 3
    assert rows.previous == [[0, 0, 1.0], [1.0, 0, 0], [0, 1.0, 0]]
    assert m.accuracy(rows.y, rows.previous) == 0.0  # the baselines go through the same metrics
    assert m.accuracy(rows.y, rows.majority) == pytest.approx(1 / 3)


@pytest.mark.req("MD-17-AC1")
@pytest.mark.code("src/earnings/metrics.py")
def test_the_interval_run_twice_gives_identical_bounds_and_a_new_seed_changes_them():
    # the number of resamples is a test value here: the real number is pending (D-42 e)
    a = m.metric_interval("brier", Y * 8, P * 8, 200, 7)
    b = m.metric_interval("brier", Y * 8, P * 8, 200, 7)
    assert a == b
    assert a.low <= a.estimate <= a.high
    assert m.metric_interval("brier", Y * 8, P * 8, 200, 8) != a


@pytest.mark.req("MD-17")
@pytest.mark.code("src/earnings/metrics.py")
def test_a_draw_is_whole_events_with_replacement_and_the_percentiles_are_interpolated():
    seen = []

    def stat(draw):
        seen.append(list(draw))
        return float(sum(draw))

    got = m.bootstrap(stat, 5, 50, 1)
    assert all(len(d) == 5 and all(0 <= i < 5 for i in d) for d in seen[:50])
    assert any(len(set(d)) < 5 for d in seen)  # with replacement
    assert got.resamples == 50 and got.skipped == 0
    assert m._percentile([1.0, 2.0, 3.0, 4.0, 5.0], 0.5) == 3.0
    assert m._percentile([0.0, 10.0], 0.025) == pytest.approx(0.25)
    # a metric that is the same on every draw has a zero-width interval
    flat = m.bootstrap(lambda d: 0.4, 5, 20, 1)
    assert (flat.low, flat.high, flat.estimate) == (0.4, 0.4, 0.4)


@pytest.mark.req("MD-17")
@pytest.mark.code("src/earnings/metrics.py")
def test_no_default_number_of_resamples_and_undefined_draws_are_counted():
    with pytest.raises(TypeError):
        m.bootstrap(lambda d: 1.0, 5, seed=1)  # type: ignore[call-arg]
    for bad in (0, 1.5, "100"):
        with pytest.raises(ValueError):
            m.bootstrap(lambda d: 1.0, 5, bad, 1)  # type: ignore[arg-type]
    state = {"n": 0}

    def sometimes(draw):
        state["n"] += 1
        if state["n"] % 2 == 0:
            raise m.MetricUndefined("x")
        return 1.0

    got = m.bootstrap(sometimes, 5, 10, 1)
    assert got.skipped == 5
    with pytest.raises(m.MetricUndefined):
        m.bootstrap(lambda d: (_ for _ in ()).throw(m.MetricUndefined("x")), 5, 10, 1)


@pytest.mark.req("MD-17")
@pytest.mark.code("src/earnings/metrics.py")
def test_the_difference_interval_scores_both_models_on_the_same_events_in_each_draw():
    better = [
        [0.05, 0.05, 0.9] if c == 2 else [0.9, 0.05, 0.05] if c == 0 else [0.05, 0.9, 0.05]
        for c in Y
    ]
    got = m.difference_interval("accuracy", Y * 6, better * 6, P * 6, 100, 3)
    assert got.estimate == pytest.approx(1.0 - 0.6)
    assert got.low > 0  # the first model is better in every draw of this table
    same = m.difference_interval("accuracy", Y * 6, P * 6, P * 6, 50, 3)
    assert (same.low, same.high, same.estimate) == (0.0, 0.0, 0.0)


@pytest.mark.req("MD-15")
@pytest.mark.code("src/earnings/metrics.py")
def test_the_top_20_percent_of_seven_events_is_two_events_not_one():
    # 0.2 x 7 = 1.4, which rounds up to 2. Confidences .9 (right) and .8 (wrong) lead
    probs = [[0.05, 0.05, 0.9], [0.8, 0.1, 0.1]] + [[0.4, 0.3, 0.3]] * 5
    y = [2, 2, 0, 0, 0, 0, 0]
    assert m.precision_at_top(y, probs) == 0.5


@pytest.mark.req("MD-15")
@pytest.mark.code("src/earnings/metrics.py")
def test_beat_against_miss_ranks_by_beat_over_beat_plus_miss_not_by_the_beat_probability():
    # the beat event has the lower beat probability (.2 against .3) but the higher ratio
    # (.2 / .3 = .67 against .3 / .9 = .33), so the ratio gives 1.0 and the raw value gives 0.0
    probs = [[0.1, 0.7, 0.2], [0.6, 0.1, 0.3]]
    assert m.auc_beat_against_miss([2, 0], probs) == 1.0


@pytest.mark.req("MD-15")
@pytest.mark.code("src/earnings/metrics.py")
def test_the_rank_auc_equals_the_pairwise_count_with_ties():
    import random

    rng = random.Random(4)
    for _ in range(200):
        pos = [rng.choice([0.1, 0.2, 0.3, 0.5, rng.random()]) for _ in range(rng.randint(1, 30))]
        neg = [rng.choice([0.1, 0.2, 0.3, 0.5, rng.random()]) for _ in range(rng.randint(1, 30))]
        pairwise = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))
        assert m.auc(pos, neg) == pytest.approx(pairwise, abs=1e-12)
