"""The feature record of an event: registry, prediction points and the feature-set version
(Feature Engineering FE-23, FE-24, FE-27, FE-28; Data SR-02; Product FR-24; decision C-17).

The registry file lists every column. A column that is computed and not registered, or registered
and not computed, is an error. Nothing is stored yet: storage needs a place for the prediction
point, which the data model does not have (see the Wave 2.4 task brief).
"""

import csv
import hashlib
import json
import re
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, text

from earnings import events as ev
from earnings import finbert as fb
from earnings import licensing, prices
from earnings import linguistic as lg
from earnings import sentences as sn
from earnings import tabular as tb

HERE = Path(__file__).parent
REGISTRY = HERE / "feature_registry.csv"
POINTS = ("T0", "T1")  # T0 before the release, the headline; T1 after the call (C-17)
# every module whose code can change a value; part of the version (FE-28)
VALUE_MODULES = (
    "features.py", "tabular.py", "linguistic.py", "sentences.py", "finbert.py", "label.py",
    "prices.py", "financials.py", "calendar.py", "events.py", "transcripts.py", "speaker.py",
)  # fmt: skip
CALL_FEATURES = (
    "finbert_positive", "finbert_negative", "finbert_neutral", "sentiment_trajectory",
    "uncertainty_score", "negation_frequency", "question_count", "forward_guidance_ratio",
    "qa_net_sentiment", "qa_hedge_rate", "qa_sentiment_delta", "sentiment_surprise",
)  # fmt: skip
NO_EARLIER_CALL = "no earlier call"


class RegistryError(ValueError):
    """The registry and the computed columns do not agree, or a column has no source (SR-02)."""


@dataclass(frozen=True)
class Entry:
    name: str
    group: str
    definition: str
    unit: str
    source: str
    as_of: str
    point: str  # T0, T1 or both
    missing: str
    code: str


def registry(path: Path = REGISTRY) -> dict[str, Entry]:
    with path.open(encoding="utf-8", newline="") as fh:
        rows = [Entry(**r) for r in csv.DictReader(fh)]
    return check_registry(rows)


def check_registry(rows: list[Entry]) -> dict[str, Entry]:
    out: dict[str, Entry] = {}
    for e in rows:
        empty = [k for k, v in vars(e).items() if not str(v).strip()]
        if empty:
            raise RegistryError(f"{e.name or 'a column'} has no {', '.join(empty)}")
        if e.source not in licensing.SOURCE_DATASETS:  # a source tag that is in the register
            raise RegistryError(f"{e.name} has an unknown source tag: {e.source}")
        if e.point not in (*POINTS, "both"):
            raise RegistryError(f"{e.name} has an unknown prediction point: {e.point}")
        if e.name in out:
            raise RegistryError(f"{e.name} is registered twice")
        out[e.name] = e
    return out


def columns(point: str) -> list[str]:
    """The columns of a record at one prediction point, in registry order."""
    if point not in POINTS:
        raise ValueError(point)
    return [n for n, e in registry().items() if e.point in (point, "both")]


def reason_code(reason: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", reason.lower()).strip("_")


# ---- the version (FE-28) -------------------------------------------------------------------------


def version_parts() -> dict[str, str]:
    code = hashlib.sha256()
    for name in VALUE_MODULES:
        source = (HERE / name).read_bytes().replace(b"\r\n", b"\n")
        code.update(name.encode() + b"\0" + source)
    return {
        "registry": hashlib.sha256(REGISTRY.read_bytes().replace(b"\r\n", b"\n")).hexdigest(),
        "code": code.hexdigest(),
        "finbert_revision": fb.REVISION,
        "splitter": sn.PINNED_SPLITTER,
        "word_list": f"{lg.LIST_VERSION} {lg.LIST_SHA256}",
        "negation_rule": lg.NEGATION_RULE_VERSION,
        "guidance_rule": lg.GUIDANCE_RULE_VERSION,
        "safe_harbour_rule": sn.SAFE_HARBOUR_RULE_VERSION,
        "imputation": "none",  # nothing is imputed at storage time (FE-24)
    }


def version_of(parts: dict[str, str]) -> str:
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()[:16]


@lru_cache(maxsize=1)
def feature_set_version() -> str:
    return version_of(version_parts())


# ---- one record ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Record:
    event_id: int
    prediction_point: str
    feature_set_version: str
    values: dict[str, float | None]
    reasons: dict[str, str]  # a reason code for every column that is None
    as_of: dict[str, Any]  # the days and calls the values were read from


def _call_values(
    engine: Engine, transcript_id: int, surprise: lg.Value, revision: str
) -> dict[str, lg.Value]:
    """The features of one call. A call that is not scored and counted is an error, never a row of
    missing values."""
    rows = lg.stored_rows(engine, transcript_id, revision)
    if not rows:
        raise LookupError(f"transcript {transcript_id} is not scored")
    out = lg.call_features(rows)
    means = fb.call_means(engine, transcript_id, revision)
    for name in ("positive", "negative", "neutral"):
        out[f"finbert_{name}"] = (
            lg.Value(None, lg.NO_SENTENCES) if means is None else lg.Value(means[name])
        )
    out["sentiment_surprise"] = surprise
    return {name: out[name] for name in CALL_FEATURES}


def build(engine: Engine, event_id: int, point: str, revision: str = fb.REVISION) -> Record:
    """The record of an event at a prediction point. Facts are read from before the cutoff of C-17:
    filings before `events.cutoff_day`, prices before the announcement session. T0 takes its text
    from the most recent earlier call; T1 from the event's own transcript."""
    wanted = columns(point)
    with engine.connect() as conn:
        event = conn.execute(
            text("SELECT company_id, period_end, transcript_id FROM earnings_event "
                 "WHERE event_id = :e"),
            {"e": event_id},
        ).one()  # fmt: skip
    day = ev.cutoff_day(engine, event_id)
    session = prices.session_of_cutoff(engine, event_id)
    found: dict[str, Any] = dict(
        tb.features(engine, event.company_id, day, session, event.period_end)
    )
    as_of: dict[str, Any] = {"day": day.isoformat(), "session": session.isoformat()}
    if point == "T0":
        surprise, source = lg.surprise_before(engine, event.company_id, day, revision)
        prefix, call = "prior_call_", source
    else:
        surprise = lg.surprise_for(engine, event.transcript_id, revision)
        prefix, call = "call_", event.transcript_id
    if call is None:
        found |= {prefix + n: lg.Value(None, NO_EARLIER_CALL) for n in CALL_FEATURES}
    else:
        with engine.connect() as conn:
            called: date = conn.execute(
                text("SELECT call_date FROM transcript WHERE transcript_id = :t"), {"t": call}
            ).scalar_one()
        as_of |= {"text_call": call, "text_call_date": called.isoformat()}
        found |= {prefix + n: v for n, v in _call_values(engine, call, surprise, revision).items()}
    if set(found) != set(wanted):
        raise RegistryError(
            f"computed and registered columns differ: {sorted(set(found) ^ set(wanted))}"
        )
    values: dict[str, float | None] = {}
    reasons: dict[str, str] = {}
    for name in wanted:
        value, reason = found[name].value, found[name].reason
        values[name] = value
        if value is None:
            if not reason:
                raise RegistryError(f"{name} is unavailable without a reason")
            reasons[name] = reason_code(reason)
    return Record(event_id, point, feature_set_version(), values, reasons, as_of)
