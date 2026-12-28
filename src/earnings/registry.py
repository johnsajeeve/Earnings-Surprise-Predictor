"""Registering a model version, the promotion gate and the model card (Product ML-03, ML-05,
ML-06, MR-01, MR-02; Modelling MD-08, MD-09, MD-11, MD-21).

Registration needs the metrics report to be stored first and the artefact to match its checksum.
Promotion to serving needs, besides that, the one test read on record for this version and the
sign-off of a reviewer who is not the owner. Nothing here reads a row of the test years.
"""

import hashlib
import json
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, text

from earnings import train


class RegistryError(RuntimeError):
    pass


class NotRegistrable(RegistryError):
    """No stored report, or the artefact is not the one that was saved."""


class NotPromotable(RegistryError):
    """Something the promotion gate needs is missing; the message lists each."""


def verify_artefact(folder: Path) -> dict[str, Any]:
    """The run record, after checking that the model file is the saved native file (ML-03). Needs
    no XGBoost: it reads bytes."""
    try:
        record = json.loads((folder / train.RECORD_FILE).read_text("utf-8"))
        body = (folder / record["model_file"]).read_bytes()
    except (OSError, KeyError, ValueError) as err:
        raise NotRegistrable(f"no readable run in {folder}: {err}") from err
    if record["model_file"] != train.MODEL_FILE or not body.startswith(b"{"):
        raise NotRegistrable("not XGBoost's native model file")
    if hashlib.sha256(body).hexdigest() != record["sha256"]:
        raise NotRegistrable("checksum mismatch: the model file is not the one that was saved")
    return record


def stored_report(engine: Engine, model_version: str) -> dict[str, dict[str, dict[str, Any]]]:
    """The metrics of a version as stored: {point: {metric: {value, low, high}}}."""
    with engine.connect() as conn:
        found = conn.execute(
            text("SELECT prediction_point, metric, value, low, high FROM evaluation_report "
                 "WHERE model_version = :m ORDER BY report_id"),
            {"m": model_version},
        ).all()  # fmt: skip
    out: dict[str, dict[str, dict[str, Any]]] = {}
    for point, metric, value, low, high in found:
        out.setdefault(point, {})[metric] = {"value": value, "low": low, "high": high}
    return out


def register(
    engine: Engine, folder: Path, calibration: dict[str, Any], owner: str, purpose: str
) -> str:
    """Write the model version. Refused without a stored report (ML-05) or with an artefact that
    fails its checksum (ML-03). The version is the run's folder name. The same run registered
    again changes nothing; a different artefact under the same name is an error."""
    record = verify_artefact(folder)
    version = folder.name
    report = stored_report(engine, version)
    if not report:
        raise NotRegistrable(f"no stored metrics report for {version}: the report comes first")
    if not calibration:
        raise NotRegistrable("the calibration parameters are part of the record (MD-11)")
    with engine.begin() as conn:
        had = conn.execute(
            text("SELECT checksum FROM model_version WHERE model_version = :m"), {"m": version}
        ).scalar()
        if had is not None:
            if had != record["sha256"]:
                raise RegistryError(f"{version} is registered with a different artefact")
            return version
        conn.execute(
            text("INSERT INTO model_version (model_version, feature_set_version, trained_on_from, "
                 "trained_on_to, training_event_count, metrics, calibration, artefact_path, "
                 "checksum, seed, owner, purpose) VALUES (:m, :f, :a, :b, :n, CAST(:x AS jsonb), "
                 "CAST(:c AS jsonb), :p, :s, :seed, :o, :u)"),
            {"m": version, "f": record["feature_set_version"], "a": record["trained_on_from"],
             "b": record["trained_on_to"], "n": record["training_rows"],
             "x": json.dumps(report), "c": json.dumps(calibration), "p": str(folder),
             "s": record["sha256"], "seed": record["config"]["seed"], "o": owner, "u": purpose},
        )  # fmt: skip
    return version


def check_promotable(engine: Engine, model_version: str) -> None:
    """ML-06: the report, the one logged test read for this version, and the sign-off of a
    reviewer who is not the owner must all exist. Raises NotPromotable naming every gap."""
    gaps: list[str] = []
    with engine.connect() as conn:
        owner = conn.execute(
            text("SELECT owner FROM model_version WHERE model_version = :m"), {"m": model_version}
        ).scalar()
        if owner is None:
            gaps.append("the version is not registered")
        if not conn.execute(
            text("SELECT 1 FROM evaluation_report WHERE model_version = :m LIMIT 1"),
            {"m": model_version},
        ).first():
            gaps.append("no stored comparison report")
        if not conn.execute(
            # the one read names every model frozen together, separated by commas
            text("SELECT 1 FROM test_read_log WHERE :m = ANY(string_to_array(model_version, ','))"),
            {"m": model_version},
        ).first():
            gaps.append("no logged read of the test years for this version")
        reviewers = [
            r[0]
            for r in conn.execute(
                text("SELECT reviewer FROM signoff WHERE subject_kind = 'model version' "
                     "AND subject = :m"),
                {"m": model_version},
            )
        ]  # fmt: skip
    if not reviewers:
        gaps.append("no sign-off")
    elif owner is not None and all(r.strip().lower() == owner.strip().lower() for r in reviewers):
        gaps.append("the only sign-off is by the owner, who built the model")
    if gaps:
        raise NotPromotable(f"{model_version} cannot be served: " + "; ".join(gaps))


LIMITS = (
    "The same 2022 rows chose the settings and fitted the calibration, so the 2022 figures are "
    "optimistic. The test years were read once.",
    "Class weights shift the class shares, and one temperature cannot undo that (DR-66).",
    "A negative result against the baselines is a valid result and is shown as it is.",
    "Not investment advice. The model predicts a class of earnings surprise, not a price move.",
)


RECOMMENDATIONS = (  # one for each limitation above, in the same order (MD-24)
    "read the 2022 figures as an upper bound, and rely on the test-year figures.",
    "compare the class shares of the predictions with those of the labels before trusting a class.",
    "report the result as it is, and do not tune the model to the test years.",
    "use the output only to study what the model used.",
)
DIRECT_USE = (
    "Predict the class (miss, in-line, beat) of the earnings surprise of a company in the 100 "
    "company universe. T0 uses what was known before the call; T1 uses the call itself and is a "
    "nowcast, not a forecast. Recommendation: read the class with its three probabilities, its "
    "interval and the baselines beside it.",
)
OUT_OF_SCOPE = (
    "Trading or investment decisions, and price targets. Recommendation: do not use the output "
    "as a signal; it says what a model used, not what the price will do.",
    "Companies outside the universe, and quarters outside 2015 to 2024. Recommendation: treat "
    "any answer for them as unsupported.",
    "Using the T1 result as a forecast. Recommendation: use only the T0 result before the call.",
)
NOT_MEASURED = (
    "Transcript coverage differs between companies still in the index and companies that left "
    "it, so removed companies may be under-represented (survivorship). The gap is reported "
    "in the coverage report, not corrected.",
    "Coverage: events with no transcript get no prediction, and the share of events with one is "
    "not the share of all announcements.",
    "Performance by sector: sector scoring is switched off (decision C-29), so no sector result "
    "exists.",
    "Behaviour on data after 2024 or on a change of the transcript source.",
)


def model_card(engine: Engine, model_version: str) -> str:
    """MR-02: objective, data, assumptions, limitations and tests, written from the stored
    record and the stored report only."""
    with engine.connect() as conn:
        row = conn.execute(
            text("SELECT feature_set_version, trained_on_from, trained_on_to, "
                 "training_event_count, calibration, checksum, seed, owner, purpose, retrained_at "
                 "FROM model_version WHERE model_version = :m"),
            {"m": model_version},
        ).first()  # fmt: skip
    if row is None:
        raise RegistryError(f"{model_version} is not registered")
    lines = [
        f"# Model card: {model_version}",
        "",
        "## Objective",
        row.purpose,
        "",
        "## Data",
        f"- Trained on {row.training_event_count} events announced {row.trained_on_from} to "
        f"{row.trained_on_to}; feature-set version {row.feature_set_version}.",
        "- Split by announcement date: 2015 to 2021 train, 2022 validate, 2023 and 2024 test.",
        "",
        "## Assumptions",
        "- Classes (miss, in-line, beat) come from the frozen cut-offs on the surprise measure.",
        f"- Calibration: {json.dumps(row.calibration, sort_keys=True)}.",
        f"- Owner: {row.owner}. Seed {row.seed}. Artefact checksum {row.checksum}.",
        "",
        "## Direct use",
        *[f"- {t}" for t in DIRECT_USE],
        "",
        "## Out-of-scope use",
        *[f"- {t}" for t in OUT_OF_SCOPE],
        "",
        "## Limitations",
        *[f"- {t} Recommendation: {r}" for t, r in zip(LIMITS, RECOMMENDATIONS, strict=True)],
        "",
        "## Not measured",
        *[f"- {t}" for t in NOT_MEASURED],
        "",
        "## Tests (stored report; each number links to its row in evaluation_report)",
    ]
    for point, metrics in sorted(stored_report(engine, model_version).items()):
        for name, m in metrics.items():
            band = "" if m["low"] is None else f" (95% interval {m['low']:.4f} to {m['high']:.4f})"
            lines.append(f"- {point} {name}: {m['value']:.4f}{band}")
    return "\n".join(lines) + "\n"
