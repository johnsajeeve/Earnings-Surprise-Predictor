"""Threshold figures and the feature report (Feature Engineering FE-31, FE-06; Data VL-06,
TH-07). Every row is SYNTHETIC.
"""

from datetime import date, timedelta

import pytest
from sqlalchemy import text

from earnings import eda
from earnings import features as ft
from requirement_support import repo_path
from test_features import ANNOUNCED, world  # noqa: F401  (a fixture)
from test_tabular import add_event, worker  # noqa: F401  (a fixture)


@pytest.mark.req("TH-07-AC1")
@pytest.mark.code("src/earnings/eda.py")
def test_the_smallest_class_share_per_year_is_ten_percent():
    assert eda.MIN_CLASS_SHARE == 0.10


@pytest.mark.req("VL-06", "LB-06", "TH-07-AC1")
@pytest.mark.code("src/earnings/eda.py")
def test_class_shares_are_listed_by_year_with_every_year_under_ten_percent():
    rows = [(2015, s) for s in (-2, -0.5, 0, 0.5, 2, 2, 2, 2, 2, 2)] + [
        (2016, s) for s in [0.0] * 19 + [3.0]
    ]
    got = eda.class_shares(rows, -1.0, 1.0)
    assert got["per_year"][2015] == {"events": 10, "miss": 0.1, "in-line": 0.3, "beat": 0.6}
    assert got["per_year"][2016]["beat"] == 0.05
    assert got["below_10_percent"] == [
        {"year": 2016, "class": "miss", "share": 0.0},
        {"year": 2016, "class": "beat", "share": 0.05},
    ]  # exactly 10% is not below 10%
    assert got["smallest_class_share_in_a_year"] == 0.0
    assert [eda.class_of(v, -1.0, 1.0) for v in (-1.0001, -1.0, 1.0, 1.0001)] == [
        "miss", "in-line", "in-line", "beat",
    ]  # fmt: skip
    with pytest.raises(ValueError):
        eda.class_shares(rows, 1.0, -1.0)
    lower, upper = eda.quantile_cutoffs([(2015, float(v)) for v in range(1, 10)])
    assert (lower, upper) == pytest.approx((3.6666667, 6.3333333))


@pytest.mark.req("FE-32", "LB-06", "VL-06")
@pytest.mark.code("src/earnings/eda.py")
def test_a_planted_later_row_changes_no_threshold_figure(worker):  # noqa: F811
    for n in range(30):
        day = date(2016, 1, 4) + timedelta(days=40 * n)
        add_event(worker, n, day, (n % 7) - 3, period=day - timedelta(days=30))
    before = eda.threshold_options(eda.training_surprises(worker))
    assert before["events"] == 30
    for n, day in ((90, date(2022, 1, 3)), (91, date(2023, 5, 1)), (92, date(2014, 12, 31))):
        add_event(worker, n, day, 500, period=day - timedelta(days=30))
    add_event(worker, 93, date(2020, 6, 1), 500, reason="left out", period=date(2020, 5, 2))
    assert eda.threshold_options(eda.training_surprises(worker)) == before
    assert len(before["options"]) == len(eda.SYMMETRIC_CUTOFFS) + 1


@pytest.mark.req("FE-31-AC1", "FE-06-AC2")
@pytest.mark.code("src/earnings/eda.py", "src/earnings/features.py")
def test_the_report_gives_the_unavailable_and_cut_shares_and_a_training_baseline(
    world,  # noqa: F811
):
    engine, event, own = world
    with pytest.raises(LookupError):
        eda.feature_report(engine)
    ft.store_event(engine, event, "r1")
    year = ANNOUNCED.year
    patch_window = (date(2015, 1, 1), date(year, 12, 31))  # the SYNTHETIC world is later
    original = (eda.FIRST_DAY, eda.LAST_DAY)
    eda.FIRST_DAY, eda.LAST_DAY = patch_window
    try:
        with engine.begin() as conn:  # one cut sentence, and one empty value with its reason
            conn.execute(text("UPDATE transcript_sentence SET truncated = true WHERE sentence_id "
                              "= (SELECT min(sentence_id) FROM transcript_sentence)"))  # fmt: skip
            conn.execute(
                text("UPDATE feature_vector SET features = jsonb_set(jsonb_set(features, "
                     "'{values,gross_margin}', 'null'), '{reasons,gross_margin}', "
                     "'\"no_gross_profit\"') WHERE prediction_point = 'T0'")
            )  # fmt: skip
        report = eda.feature_report(engine)
    finally:
        eda.FIRST_DAY, eda.LAST_DAY = original
    column = report["points"]["T0"]["columns"]["gross_margin"]
    assert column["training_window"]["unavailable_share"] == 1.0
    assert column["by_year"][year]["unavailable_share"] == 1.0
    assert column["reasons"] == {"no_gross_profit": 1}
    other = report["points"]["T1"]["columns"]["revenue_growth"]["training_window"]
    assert other["events"] == 1 and other["mean"] is not None
    assert report["truncated_sentences"] == 1 and 0 < report["truncated_share"] < 1
    assert set(report["points"]["T0"]["columns"]) == set(ft.columns("T0"))
    # outside the window nothing is read
    eda.FIRST_DAY, eda.LAST_DAY = date(2015, 1, 1), date(2016, 12, 31)
    try:
        with pytest.raises(LookupError):
            eda.feature_report(engine)
    finally:
        eda.FIRST_DAY, eda.LAST_DAY = original


@pytest.mark.req("LB-06-AC2", "FE-31-AC1")
@pytest.mark.code("audits/evidence/wave-2.5")
def test_the_class_shares_table_and_the_report_with_its_baseline_exist():
    import json

    def read(name):
        return json.loads(repo_path(f"audits/evidence/wave-2.5/{name}").read_text("utf-8"))

    options = read("threshold_options.json")
    assert options["window"] == ["2015-01-01", "2021-12-31"] and options["events"] > 1000
    for option in options["options"].values():
        assert sorted(option["per_year"]) == [str(y) for y in range(2015, 2022)]
    report = read("feature_report.json")
    assert report["window"] == options["window"] and report["truncated_share"] is not None
    for point in ("T0", "T1"):
        columns = report["points"][point]["columns"]
        assert list(columns) == ft.columns(point) or set(columns) == set(ft.columns(point))
        assert all(c["training_window"]["events"] > 1000 for c in columns.values())


@pytest.mark.req("LB-06-AC1", "VL-06-AC1")
@pytest.mark.code("audits/evidence/wave-2.5/freeze_record.json", "src/earnings/thresholds.py")
def test_the_frozen_record_of_the_real_data_exists_and_no_year_has_a_class_under_10_percent():
    """Reads the committed copy of the record and of the shares measured on the real data."""
    import json

    def read(name):
        return json.loads(repo_path(f"audits/evidence/wave-2.5/{name}").read_text("utf-8"))

    record = read("freeze_record.json")
    assert (record["low"], record["high"]) == (-0.25, 0.25) and "C-73" in record["record"]
    assert (record["window_from"], record["window_to"]) == ("2015-01-01", "2021-12-31")
    options = read("threshold_options.json")
    chosen = options["options"]["plus or minus 0.25"]
    assert record["events"] == options["events"]
    assert sorted(chosen["per_year"]) == [str(y) for y in range(2015, 2022)]
    assert chosen["below_10_percent"] == []
    for year in chosen["per_year"].values():
        assert min(year[c] for c in ("miss", "in-line", "beat")) >= 0.10
