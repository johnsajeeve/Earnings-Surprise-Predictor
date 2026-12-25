"""The pretraining-cutoff check (Modelling MD-20; Product FR-25). Every value is SYNTHETIC."""

from datetime import date

import pytest

from earnings import cutoff_check as cc


def pts(day, pairs, first=1):
    return [cc.Point(first + i, day, s, u) for i, (s, u) in enumerate(pairs)]


@pytest.mark.req("MD-20")
@pytest.mark.code("src/earnings/cutoff_check.py")
def test_spearman_matches_hand_values_with_ties():
    assert cc.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == pytest.approx(1.0)
    assert cc.spearman([1, 2, 3, 4], [40, 30, 20, 10]) == pytest.approx(-1.0)
    # ranks a: 1 2 3 4, b: 1.5 1.5 3 4 -> r = 0.948683 (worked out by hand)
    assert cc.spearman([1, 2, 3, 4], [5, 5, 7, 9]) == pytest.approx(0.9486833, abs=1e-6)
    assert cc._ranks([3, 1, 3, 2]) == [3.5, 1.0, 3.5, 2.0]
    with pytest.raises(ValueError):
        cc.spearman([1, 2], [1, 2])
    with pytest.raises(ValueError):
        cc.spearman([1, 1, 1], [1, 2, 3])
    with pytest.raises(ValueError):
        cc.spearman([1, 2, 3], [4, 4, 4])  # either series being constant is undefined


@pytest.mark.req("MD-20-AC1")
@pytest.mark.code("src/earnings/cutoff_check.py")
def test_the_series_has_one_row_per_quarter_with_the_cutoff_marked():
    up = [(1, 1), (2, 2), (3, 3)]
    down = [(1, 3), (2, 2), (3, 1)]
    points = pts(date(2019, 2, 5), up) + pts(date(2019, 8, 5), down, 10)
    rep = cc.build(points, date(2019, 4, 1))
    assert [r.quarter for r in rep.series] == ["2019Q1", "2019Q3"]
    assert [r.after_cutoff for r in rep.series] == [False, True]
    assert [round(r.spearman, 6) for r in rep.series] == [1.0, -1.0]
    assert rep.can_show_jump and (rep.labelled_before, rep.labelled_after) == (1, 1)


@pytest.mark.req("MD-20-AC2")
@pytest.mark.code("src/earnings/cutoff_check.py")
def test_with_no_labelled_quarter_before_the_cutoff_the_report_says_it_cannot_show_a_jump():
    up = [(1, 1), (2, 2), (3, 3)]
    rep = cc.build(pts(date(2022, 5, 5), up), date(2019, 1, 1))
    assert not rep.can_show_jump
    assert "cannot show a jump" in rep.statement and "before" in rep.statement
    # a quarter that is too small is listed with its reason, and does not count
    small = cc.build(pts(date(2018, 5, 5), up[:2]) + pts(date(2022, 5, 5), up, 9), date(2019, 1, 1))
    assert small.series[0].spearman is None and small.series[0].reason
    assert not small.can_show_jump
    # none after the cutoff
    none_after = cc.build(pts(date(2018, 5, 5), up), date(2019, 1, 1))
    assert not none_after.can_show_jump and "on or after" in none_after.statement


@pytest.mark.req("MD-20")
@pytest.mark.code("src/earnings/cutoff_check.py")
def test_the_cutoff_has_no_default_and_a_quarter_starting_on_it_is_after_it():
    with pytest.raises(TypeError):
        cc.build([])  # type: ignore[call-arg]
    rep = cc.build(pts(date(2019, 4, 20), [(1, 1), (2, 2), (3, 3)]), date(2019, 4, 1))
    assert rep.series[0].after_cutoff
    assert cc.quarter_of(date(2019, 12, 31)) == (2019, 4)
