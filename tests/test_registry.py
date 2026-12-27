"""Registering a model version, the promotion gate and the model card (Product ML-03, ML-05,
ML-06, MR-01, MR-02). Every artefact, report and sign-off here is SYNTHETIC. The 'model file' is
a stand-in with the right shape: no XGBoost is needed to register it."""

import hashlib
import json

import pytest
from sqlalchemy import text

from earnings import registry, train


@pytest.fixture
def worker(test_db):
    from earnings.db import get_engine

    return get_engine("worker")


def run_folder(tmp_path, name="abc123", body=b'{"synthetic": true}'):
    folder = tmp_path / name
    folder.mkdir()
    (folder / train.MODEL_FILE).write_bytes(body)
    record = {
        "model_file": train.MODEL_FILE, "sha256": hashlib.sha256(body).hexdigest(),
        "feature_set_version": "fv1", "trained_on_from": "2015-01-05",
        "trained_on_to": "2021-12-20", "training_rows": 1768, "config": {"seed": 11},
    }  # fmt: skip
    (folder / train.RECORD_FILE).write_text(json.dumps(record), encoding="utf-8")
    return folder


def report(engine, version, value=0.5, point="T0", metric="accuracy", low=0.4, high=0.6):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO evaluation_report (model_version, prediction_point, metric, value, "
                 "low, high, label_route) VALUES (:m, :p, :n, :v, :l, :h, 'SYNTHETIC')"),
            {"m": version, "p": point, "n": metric, "v": value, "l": low, "h": high},
        )  # fmt: skip


CAL = {"T0": {"temperature": 1.3}}


@pytest.mark.req("ML-03", "MD-09")
@pytest.mark.code("src/earnings/registry.py")
def test_an_altered_or_foreign_artefact_is_not_registrable(tmp_path):
    good = run_folder(tmp_path)
    assert registry.verify_artefact(good)["feature_set_version"] == "fv1"
    (good / train.MODEL_FILE).write_bytes(b'{"synthetic": false}')
    with pytest.raises(registry.NotRegistrable, match="checksum mismatch"):
        registry.verify_artefact(good)
    other = run_folder(tmp_path, "def456", body=b"\x80\x04pickle-like")
    with pytest.raises(registry.NotRegistrable, match="native"):
        registry.verify_artefact(other)
    with pytest.raises(registry.NotRegistrable, match="no readable run"):
        registry.verify_artefact(tmp_path / "missing")


@pytest.mark.req("ML-05-AC1", "MD-08-AC1", "MD-11-AC1")
@pytest.mark.code("src/earnings/registry.py")
def test_registration_fails_without_the_stored_report_and_then_succeeds(worker, tmp_path):
    folder = run_folder(tmp_path)
    with pytest.raises(registry.NotRegistrable, match="report comes first"):
        registry.register(worker, folder, CAL, "John", "Predict the class")
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM model_version")).scalar() == 0
    report(worker, "abc123")
    assert registry.register(worker, folder, CAL, "John", "Predict the class") == "abc123"
    with worker.connect() as conn:
        row = conn.execute(
            text("SELECT feature_set_version, training_event_count, metrics, calibration, "
                 "checksum, seed, owner FROM model_version")
        ).one()  # fmt: skip
    assert row.feature_set_version == "fv1" and row.training_event_count == 1768
    assert row.metrics["T0"]["accuracy"]["value"] == 0.5  # copied from the stored report
    assert row.calibration == CAL and row.seed == 11 and row.owner == "John"
    assert row.checksum == hashlib.sha256(b'{"synthetic": true}').hexdigest()


@pytest.mark.req("ML-05", "MD-11")
@pytest.mark.code("src/earnings/registry.py")
def test_registration_is_repeatable_and_refuses_a_different_artefact_or_no_calibration(
    worker, tmp_path
):
    folder = run_folder(tmp_path)
    report(worker, "abc123")
    with pytest.raises(registry.NotRegistrable, match="calibration"):
        registry.register(worker, folder, {}, "John", "p")
    registry.register(worker, folder, CAL, "John", "p")
    assert registry.register(worker, folder, CAL, "John", "p") == "abc123"  # nothing added
    with worker.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM model_version")).scalar() == 1
    (folder / train.MODEL_FILE).write_bytes(b'{"other": 1}')
    record = json.loads((folder / train.RECORD_FILE).read_text("utf-8"))
    record["sha256"] = hashlib.sha256(b'{"other": 1}').hexdigest()  # a consistent but new artefact
    (folder / train.RECORD_FILE).write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(registry.RegistryError, match="different artefact"):
        registry.register(worker, folder, CAL, "John", "p")


def sign(engine, version, reviewer, kind="model version"):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO signoff (subject_kind, subject, reviewer, signed_on, record) "
                 "VALUES (:k, :s, :r, '2027-01-10', 'SYNTHETIC record')"),
            {"k": kind, "s": version, "r": reviewer},
        )  # fmt: skip


def read_log(engine, version):
    with engine.begin() as conn:
        conn.execute(
            text("INSERT INTO test_read_log (job, model_version, feature_set_version, row_count) "
                 "VALUES ('SYNTHETIC', :m, 'fv1', 10)"),
            {"m": version},
        )  # fmt: skip


@pytest.mark.req("ML-06-AC1")
@pytest.mark.code("src/earnings/registry.py")
def test_promotion_needs_the_report_the_test_read_and_a_signoff_by_another_person(worker, tmp_path):
    with pytest.raises(registry.NotPromotable) as err:
        registry.check_promotable(worker, "abc123")
    for gap in ("not registered", "no stored comparison report", "no logged read", "no sign-off"):
        assert gap in str(err.value)
    folder = run_folder(tmp_path)
    report(worker, "abc123")
    registry.register(worker, folder, CAL, "John", "p")
    with pytest.raises(registry.NotPromotable) as err:
        registry.check_promotable(worker, "abc123")
    assert "no logged read" in str(err.value) and "no sign-off" in str(err.value)
    assert "not registered" not in str(err.value) and "no stored comparison" not in str(err.value)
    read_log(worker, "abc123")
    sign(worker, "abc123", " john ")  # the owner, in other letters and spaces
    with pytest.raises(registry.NotPromotable, match="only sign-off is by the owner"):
        registry.check_promotable(worker, "abc123")
    sign(worker, "abc123", "Reviewer Two", kind="dataset version")  # the wrong kind of subject
    with pytest.raises(registry.NotPromotable, match="only sign-off is by the owner"):
        registry.check_promotable(worker, "abc123")
    sign(worker, "abc123", "Reviewer Two")
    registry.check_promotable(worker, "abc123")  # nothing raised


@pytest.mark.req("ML-06")
@pytest.mark.code("src/earnings/registry.py")
def test_a_test_read_logged_for_another_version_does_not_count(worker, tmp_path):
    folder = run_folder(tmp_path)
    report(worker, "abc123")
    registry.register(worker, folder, CAL, "John", "p")
    read_log(worker, "some-other-version,abc1234")  # names others, and one that only starts alike
    sign(worker, "abc123", "Reviewer Two")
    with pytest.raises(registry.NotPromotable, match="no logged read"):
        registry.check_promotable(worker, "abc123")


@pytest.mark.req("ML-06", "ML-02")
@pytest.mark.code("src/earnings/registry.py")
def test_the_one_read_names_every_model_frozen_together_and_each_one_counts(worker, tmp_path):
    folder = run_folder(tmp_path)
    report(worker, "abc123")
    registry.register(worker, folder, CAL, "John", "p")
    read_log(worker, "zzz999,abc123,def456")  # the real log row lists the four runs like this
    sign(worker, "abc123", "Reviewer Two")
    registry.check_promotable(worker, "abc123")


@pytest.mark.req("MR-01-AC1", "MR-02-AC1")
@pytest.mark.code("src/earnings/registry.py")
def test_every_registered_version_has_an_inventory_entry_and_a_model_card(worker, tmp_path):
    folder = run_folder(tmp_path)
    report(worker, "abc123")
    report(worker, "abc123", value=0.31, metric="brier", low=0.2, high=0.4, point="T1")
    registry.register(worker, folder, CAL, "John", "Predict the earnings surprise class")
    with worker.connect() as conn:
        entry = conn.execute(text("SELECT owner, purpose FROM model_version")).one()
    assert tuple(entry) == ("John", "Predict the earnings surprise class")
    card = registry.model_card(worker, "abc123")
    for heading in ("## Objective", "## Data", "## Assumptions", "## Limitations", "## Tests"):
        assert heading in card
    assert "Predict the earnings surprise class" in card
    assert "1768 events announced 2015-01-05 to 2021-12-20" in card
    assert "T0 accuracy: 0.5000 (95% interval 0.4000 to 0.6000)" in card
    assert "T1 brier: 0.3100" in card
    assert "optimistic" in card and "Not investment advice" in card
    with pytest.raises(registry.RegistryError, match="not registered"):
        registry.model_card(worker, "nope")


@pytest.mark.req("MD-24-AC1", "MD-27-AC1")
@pytest.mark.code("src/earnings/registry.py")
def test_the_card_has_direct_use_out_of_scope_use_limitations_with_advice_and_what_was_not_measured(
    worker, tmp_path
):
    report(worker, "abc123")
    registry.register(worker, run_folder(tmp_path), CAL, "John", "Predict the class")
    card = registry.model_card(worker, "abc123")
    sections = {}
    current = None
    for line in card.splitlines():
        if line.startswith("## "):
            current = sections.setdefault(line[3:], [])
        elif current is not None and line.startswith("- "):
            current.append(line)
    for name in ("Direct use", "Out-of-scope use", "Limitations", "Not measured"):
        assert sections[name], name
    for name in ("Direct use", "Out-of-scope use"):
        assert all("Recommendation:" in line for line in sections[name]), name
    assert all("Recommendation:" in line for line in sections["Limitations"])
    not_measured = " ".join(sections["Not measured"]).lower()
    assert "survivorship" in not_measured and "coverage" in not_measured
