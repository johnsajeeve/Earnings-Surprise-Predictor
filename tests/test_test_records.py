"""Feature records for the test years, for the approved test read (decision C-79). Every value
here is SYNTHETIC; the record-making itself is tested in test_features."""

import json

import pytest

from earnings import test_records as tr
from earnings import tune


def frozen(tmp_path, version):
    (tmp_path / tune.FROZEN_FILE).write_text(json.dumps({"feature_set_version": version}), "utf-8")
    return tmp_path


@pytest.mark.req("FE-30", "MD-08")
@pytest.mark.code("src/earnings/test_records.py")
def test_records_are_made_only_under_the_frozen_version_and_with_a_decision(tmp_path, monkeypatch):
    monkeypatch.setattr(tr.ft, "feature_set_version", lambda: "now-version")
    monkeypatch.setattr(
        tr.ft, "store_many", lambda engine, ids: {"events": len(ids), "new": len(ids)}
    )
    monkeypatch.setattr(tr, "test_year_events", lambda engine: [7, 8])
    with pytest.raises(tr.RecordsError, match="not the frozen"):
        tr.make(None, frozen(tmp_path, "frozen-version"), "C-79")
    with pytest.raises(tr.RecordsError, match="decision"):
        tr.make(None, frozen(tmp_path, "now-version"), " ")
    got = tr.make(None, frozen(tmp_path, "now-version"), "C-79")
    assert got["events"] == 2 and got["feature_set_version"] == "now-version"


@pytest.mark.req("FE-30")
@pytest.mark.code("src/earnings/test_records.py")
def test_the_events_chosen_are_those_of_2023_and_2024_only(monkeypatch):
    years = {2022: [1, 2, 3], 2024: [1, 2, 3, 4, 5]}
    monkeypatch.setattr(tr.ft, "usable_events", lambda engine, last: years[last])
    assert tr.ft.LAST_YEAR_BEFORE_FREEZE == 2022
    assert tr.test_year_events(None) == [4, 5]
    assert "test_records.py" not in tr.ft.VALUE_MODULES  # choosing events changes no value
