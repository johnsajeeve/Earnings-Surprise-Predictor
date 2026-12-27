"""The temporal split and what the training command reads (Product FR-03; Modelling MD-03, MD-08;
ML-02). Every row is SYNTHETIC."""

import json
from datetime import date

import pytest
from sqlalchemy import text

from earnings import features as ft
from earnings import split, thresholds, train, tune
from requirement_support import repo_path
from test_events import _transcript, synthetic_freeze

CID = "0000000007"
DAYS = [date(2014, 12, 31), date(2015, 1, 1), date(2018, 6, 1), date(2021, 12, 31),
        date(2022, 1, 1), date(2022, 12, 31), date(2023, 1, 1), date(2024, 12, 31),
        date(2025, 1, 1)]  # fmt: skip


def _matrix(engine, version, without=()):
    """One usable event and its two records for each day of DAYS."""
    with engine.begin() as conn:
        conn.execute(text("INSERT INTO company VALUES (:c, 'Synthetic')"), {"c": CID})
    ids = {}
    for i, day in enumerate(DAYS):
        tid = _transcript(engine, CID, i, day, f"m{i}")
        with engine.begin() as conn:
            ids[day] = conn.execute(
                text("INSERT INTO earnings_event (company_id, transcript_id, transcript_date, "
                     "information_date, announcement_date, release_accession, eps_basis, "
                     "label_route, sue, differences_used, splits_applied, incomplete, status) "
                     "VALUES (:c, :t, :d, :d, :d, :a, 'diluted', 'time-series', :s, 8, 0, false, "
                     "'included') RETURNING event_id"),
                {"c": CID, "t": tid, "d": day, "a": f"m{i}", "s": i - 4},
            ).scalar_one()  # fmt: skip
            if day in without:
                continue
            for point in ft.POINTS:
                values = {name: float(i) for name in ft.columns(point)}
                conn.execute(
                    text("INSERT INTO feature_vector (event_id, prediction_point, "
                         "feature_set_version, features) VALUES (:e, :p, :v, CAST(:f AS jsonb))"),
                    {"e": ids[day], "p": point, "v": version,
                     "f": json.dumps({"values": values})},
                )  # fmt: skip
    return ids


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    return get_engine("worker")


@pytest.mark.req("FR-03-AC2", "MD-03-AC1")
@pytest.mark.code("src/earnings/split.py")
def test_the_split_boundaries_hold_against_the_feature_matrix(worker):
    ids = _matrix(worker, "v1")
    for point in ft.POINTS:
        train_rows = split.load(worker, "train", point, "v1")
        validation = split.load(worker, "validation", point, "v1")
        assert [r.announced for r in train_rows] == DAYS[1:4]  # in date order, nothing shuffled
        assert [r.announced for r in validation] == DAYS[4:6]
        assert [r.event_id for r in train_rows] == [ids[d] for d in DAYS[1:4]]
        assert set(train_rows[0].values) == set(ft.columns(point))
    assert [split.part_of(d) for d in DAYS] == [
        None, "train", "train", "train", "validation", "validation", "test", "test", None
    ]  # fmt: skip


@pytest.mark.req("FR-03-AC1")
@pytest.mark.code("src/earnings/split.py", "src/earnings/train.py")
def test_fr_03_ac1_a_training_row_dated_after_2021_fails_and_is_named(tmp_path):
    def row(i, day):
        return split.Row(i, day, 0.0, {})

    split.check_part([row(1, date(2015, 1, 1)), row(2, date(2021, 12, 31))], "train")
    planted = [row(1, date(2016, 1, 1)), row(77, date(2022, 1, 1))]
    with pytest.raises(split.SplitError, match="event 77 announced 2022-01-01"):
        split.check_part(planted, "train")
    config = {"model": "tabular", "prediction_point": "T0", "seed": 1, "class_weights": True,
              "rounds": 1, "params": {k: 1 for k in train.HYPERPARAMETERS}}  # fmt: skip
    freeze = thresholds.Freeze(-1, 1, -3, 3, date(2015, 1, 1), date(2021, 12, 31), 1, "s", "s")
    pytest.importorskip("numpy")
    try:
        import xgboost  # noqa: F401
    except ImportError:
        return  # the same refusal in the trainer is tested in the worker image
    with pytest.raises(split.SplitError, match="event 77"):
        train.train_rows(planted, config, freeze, "v1", tmp_path)


@pytest.mark.req("MD-08", "ML-02", "MD-05")
@pytest.mark.code("src/earnings/split.py")
def test_the_test_years_cannot_be_loaded(worker):
    _matrix(worker, "v1")
    with pytest.raises(split.TestSetSealed):
        split.load(worker, "test", "T0", "v1")


@pytest.mark.req("FR-03", "MD-03")
@pytest.mark.code("src/earnings/split.py")
def test_an_event_without_a_record_stops_the_load_and_other_versions_do_not_count(worker):
    ids = _matrix(worker, "v1", without=(DAYS[2],))
    with pytest.raises(split.SplitError, match=str(ids[DAYS[2]])):
        split.load(worker, "train", "T0", "v1")
    with pytest.raises(split.SplitError, match="3 train events"):
        split.load(worker, "train", "T0", "another")
    assert len(split.load(worker, "validation", "T0", "v1")) == 2
    with worker.begin() as conn:
        conn.execute(
            text("UPDATE earnings_event SET status = 'excluded', exclusion_reason = 'x' "
                 "WHERE event_id = :e"), {"e": ids[DAYS[2]]}
        )  # fmt: skip
    assert len(split.load(worker, "train", "T0", "v1")) == 2


@pytest.mark.req("MD-07", "FR-03")
@pytest.mark.code("src/earnings/train.py")
def test_the_command_needs_a_freeze_and_hands_the_trainer_training_rows_only(
    worker, monkeypatch, tmp_path
):
    version = ft.feature_set_version()
    _matrix(worker, version)
    config = {"model": "full", "prediction_point": "T1", "seed": 3, "class_weights": False,
              "rounds": 2, "params": {k: 1 for k in train.HYPERPARAMETERS}}  # fmt: skip
    with pytest.raises(thresholds.NotFrozen):
        train.run(worker, config, tmp_path)
    synthetic_freeze(worker)
    seen, columns = {}, set()

    def stand_in(rows, config, freeze, version, out_root):
        seen.update(days=[r.announced for r in rows], version=version, low=freeze.low)
        columns.update(name for r in rows for name in r.values)
        return out_root

    monkeypatch.setattr(train, "train_rows", stand_in)
    train.run(worker, config, tmp_path)
    assert seen == {"days": DAYS[1:4], "version": version, "low": -1}
    assert columns == set(ft.columns(config["prediction_point"]))  # the configured point's records


@pytest.mark.req("MD-07", "MD-05")
@pytest.mark.code("src/earnings/train.py")
def test_no_value_of_a_configuration_has_a_default():
    config = {"model": "full", "prediction_point": "T0", "seed": 0, "class_weights": True,
              "rounds": 1, "params": {k: 1 for k in train.HYPERPARAMETERS}}  # fmt: skip
    assert train.check_config(config) == config
    for key in train.CONFIG_KEYS:
        with pytest.raises(train.ConfigError):
            train.check_config({k: v for k, v in config.items() if k != key})
    for name in train.HYPERPARAMETERS:
        short = {k: v for k, v in config["params"].items() if k != name}
        with pytest.raises(train.ConfigError, match=name):
            train.check_config({**config, "params": short})
    for wrong in ({"extra": 1}, {"model": "both"}, {"prediction_point": "T2"}, {"seed": -1},
                  {"rounds": 0}, {"class_weights": "yes"},
                  {"params": {**config["params"], "nthread": 8}},
                  {"params": {**config["params"], "max_depth": "6"}}):  # fmt: skip
        with pytest.raises(train.ConfigError):
            train.check_config({**config, **wrong})


@pytest.mark.req("MD-02", "MD-04")
@pytest.mark.code("src/earnings/train.py")
def test_the_columns_of_each_model_and_the_class_weights():
    tabular = train.columns_for("tabular", "T0")
    assert tabular == train.columns_for("tabular", "T1") and len(tabular) == 6
    for point in ft.POINTS:
        full = train.columns_for("full", point)
        assert full == ft.columns(point) and set(tabular) < set(full) and len(full) == 18
    assert not any(c.startswith("call_") for c in train.columns_for("full", "T0"))
    # two misses, one in-line, five beats: each class weighs 8/3 in total
    weights = train.class_weights([0, 0, 1, 2, 2, 2, 2, 2])
    assert weights == [pytest.approx(8 / 6), pytest.approx(8 / 3), pytest.approx(8 / 15)]
    with pytest.raises(split.SplitError, match="in-line"):
        train.class_weights([0, 2, 2])
    rows = [split.Row(1, date(2016, 1, 1), v, {}) for v in (-1.0, -0.25, 0.25, 0.2501, -0.2501)]
    assert train.labels(rows, -0.25, 0.25) == [0, 1, 1, 2, 0]
    assert train.CLASSES == ("miss", "in-line", "beat")


@pytest.mark.req("MD-09-AC2")
@pytest.mark.code(".gitignore", "src/earnings/train.py")
def test_md_09_ac2_the_repository_contains_no_artefact():
    root = repo_path(".gitignore").parent
    assert "models/" in repo_path(".gitignore").read_text("utf-8").splitlines()
    suffixes = {".ubj", ".pkl", ".pickle", ".joblib", ".pt", ".onnx", ".safetensors", ".model"}
    skipped = {".git", "data", "models", ".venv", "venv", "node_modules"}
    found = [
        str(p.relative_to(root))
        for p in root.rglob("*")
        if not skipped & set(p.relative_to(root).parts)
        and (p.suffix.lower() in suffixes or p.name in (train.MODEL_FILE, "model.json"))
    ]
    assert found == []


@pytest.mark.req("FE-31", "MD-03")
@pytest.mark.code("src/earnings/features.py")
def test_records_are_made_for_2015_to_2022_and_never_for_the_test_years(worker):
    ids = _matrix(worker, "v1")
    assert ft.LAST_YEAR_BEFORE_FREEZE == 2022
    assert ft.usable_events(worker) == sorted(ids[day] for day in DAYS[1:6])  # to 31 Dec 2022


@pytest.mark.req("MD-05", "ML-02")
@pytest.mark.code("src/earnings/tune.py", "src/earnings/split.py")
def test_tuning_is_handed_the_training_years_and_2022_and_nothing_later(worker):
    _matrix(worker, "v1")  # one event on each side of every boundary, up to 2025
    training, validation = tune.rows_for_tuning(worker, "T0", "v1")
    assert [r.announced for r in training] == DAYS[1:4]
    assert [r.announced for r in validation] == DAYS[4:6]
    assert max(r.announced for r in training + validation) == date(2022, 12, 31)


@pytest.mark.req("MD-05")
@pytest.mark.code("src/earnings/tune.py")
def test_tuning_without_2022_rows_stops(worker):
    _matrix(worker, "v1", without=DAYS[4:6])
    with pytest.raises(split.SplitError):
        tune.rows_for_tuning(worker, "T0", "v1")


@pytest.mark.req("MD-08-AC2", "ML-02", "ML-02-AC1")
@pytest.mark.code("src/earnings/split.py", "src/earnings/migrations/versions")
def test_the_test_years_are_read_once_and_the_log_shows_that_one_read(worker):
    ids = _matrix(worker, "v1")
    got = split.read_test_once(worker, "v1", "SYNTHETIC-model", "synthetic-job")
    assert set(got) == {"T0", "T1"}
    for point in ("T0", "T1"):
        assert [r.event_id for r in got[point]] == [ids[DAYS[6]], ids[DAYS[7]]]  # 2023 and 2024
        assert all(date(2023, 1, 1) <= r.announced <= date(2024, 12, 31) for r in got[point])
    with worker.connect() as conn:
        log = conn.execute(
            text("SELECT job, model_version, feature_set_version, row_count FROM test_read_log")
        ).all()
    assert [tuple(r) for r in log] == [("synthetic-job", "SYNTHETIC-model", "v1", 2)]
    with pytest.raises(split.AlreadyRead):
        split.read_test_once(worker, "v1", "SYNTHETIC-model", "second-job")
    # the database itself allows one row, so a second insert by any other route fails too
    with pytest.raises(Exception, match="test_read_log_once"):
        with worker.begin() as conn:
            conn.execute(
                text("INSERT INTO test_read_log (job, model_version, feature_set_version, "
                     "row_count) VALUES ('x', 'x', 'x', 1)")
            )  # fmt: skip
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM test_read_log")).scalar() == 1


@pytest.mark.req("ML-02")
@pytest.mark.code("src/earnings/split.py")
def test_a_read_that_fails_leaves_no_log_row_and_returns_nothing(worker):
    _matrix(worker, "v1", without=(DAYS[7],))  # one test event has no record
    with pytest.raises(split.SplitError):
        split.read_test_once(worker, "v1", "m", "j")
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM test_read_log")).scalar() == 0


@pytest.mark.req("ML-02")
@pytest.mark.code("src/earnings/split.py")
def test_a_database_with_no_test_event_gives_no_read_and_no_log_row(worker):
    with pytest.raises(split.SplitError, match="no test event"):
        split.read_test_once(worker, "v1", "m", "j")
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM test_read_log")).scalar() == 0


@pytest.mark.req("CE-05-AC1")
@pytest.mark.code("src/earnings/split.py")
def test_events_of_two_label_routes_are_never_loaded_as_one_set(worker):
    ids = _matrix(worker, "v1")
    assert len(split.load(worker, "train", "T0", "v1")) == 3  # one route: loads
    with worker.begin() as conn:
        conn.execute(text("UPDATE earnings_event SET label_route = 'consensus' "
                          "WHERE event_id = :e"), {"e": ids[DAYS[2]]})  # fmt: skip
    with pytest.raises(split.SplitError, match="more than one label route"):
        split.load(worker, "train", "T0", "v1")
