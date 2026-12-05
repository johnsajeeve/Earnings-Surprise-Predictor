"""Selection and retrieval for the explanation agent (Wave 5.1): Explanation Agent AG-02 to AG-08;
Product FR-04, EX-01, EX-04; decisions C-11, C-17, C-20.

No language model is called here. The only input is one stored prediction (AG-02). The three
features with the largest absolute SHAP values are selected (AG-03) and each gets its evidence:
for a text feature, sentences of the call the feature was computed from, ranked by the rule of the
feature in RULES (AG-06); for a tabular feature, the figure and the dates behind it, recomputed
with the same as-of rules and refused if it does not equal the stored value (AG-04). Every query is
a fixed template with bound parameters (AG-05). A T0 prediction never gets a sentence from a call
dated on or after its cutoff day; a T1 prediction may use its own call, marked post-call (AG-07).
The number of sentences per feature has no default: it is pending D-37 (proposed 3).
"""

import json
import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Any

from sqlalchemy import Engine, text

from earnings import features as ft
from earnings import finbert as fb
from earnings import tabular as tb

TOP = 3  # Product FR-04
PREFIXES = {"T0": "prior_call_", "T1": "call_"}  # decision C-17: T0 reads the call before
NO_EVIDENCE = (
    "No supporting evidence was found for the features behind this prediction, so no "
    "explanation was generated."
)  # Product EX-04
MISSING = "missing value"
HAS_EVIDENCE = "evidence"
NONE_FOUND = "no evidence"

# ---- fixed query templates (AG-05): bound parameters only, nothing is built from a string ------

PREDICTION_SQL = """
SELECT p.prediction_id, p.event_id, p.prediction_point, p.top_features, p.input_as_of,
       e.company_id, e.period_end, e.transcript_id
FROM prediction p JOIN earnings_event e USING (event_id)
WHERE p.prediction_id = :prediction
"""

CALL_SQL = """
SELECT transcript_id, company_id, call_date FROM transcript WHERE transcript_id = :call
"""

# T0: the earlier call named in the prediction, of the same company, dated before the cutoff day
T0_SENTENCES_SQL = """
SELECT s.sentence_id, s.position, x.kind AS section, s.role, s.text, s.analytic,
       s.finbert_positive, s.finbert_negative, s.finbert_neutral, s.word_count, s.hedge_count,
       s.negation_count, s.forward_guidance, t.call_date
FROM transcript_sentence s
JOIN transcript_section x ON x.section_id = s.section_id
JOIN transcript t ON t.transcript_id = s.transcript_id
WHERE s.transcript_id = :call AND s.model_revision = :revision AND t.company_id = :company
  AND t.call_date < :cutoff_day
ORDER BY s.position
"""

# T1: the event's own call only
T1_SENTENCES_SQL = """
SELECT s.sentence_id, s.position, x.kind AS section, s.role, s.text, s.analytic,
       s.finbert_positive, s.finbert_negative, s.finbert_neutral, s.word_count, s.hedge_count,
       s.negation_count, s.forward_guidance, t.call_date
FROM transcript_sentence s
JOIN transcript_section x ON x.section_id = s.section_id
JOIN transcript t ON t.transcript_id = s.transcript_id
JOIN earnings_event e ON e.transcript_id = s.transcript_id
WHERE s.transcript_id = :call AND s.model_revision = :revision AND e.event_id = :event
ORDER BY s.position
"""


class EvidenceError(RuntimeError):
    """The prediction cannot be explained as stored: refused, never worked around."""


@dataclass(frozen=True)
class Sentence:
    sentence_id: int
    position: int
    section: str
    role: str
    text: str
    analytic: bool
    positive: float
    negative: float
    neutral: float
    words: int
    hedges: int
    negations: int
    forward_guidance: bool
    call_date: date

    @property
    def net(self) -> float:
        return self.positive - self.negative


@dataclass(frozen=True)
class Quote:
    sentence_id: int
    text: str
    call_date: date
    section: str
    role: str
    post_call: bool  # True only for a T1 prediction's own call (AG-07)


@dataclass(frozen=True)
class Item:
    feature: str
    shap: float
    value: float | None
    direction: str
    status: str  # HAS_EVIDENCE, MISSING or NONE_FOUND
    quotes: tuple[Quote, ...] = ()
    figures: dict[str, Any] | None = None
    note: str | None = None


@dataclass(frozen=True)
class Evidence:
    prediction_id: int
    prediction_point: str
    items: tuple[Item, ...]
    message: str | None = None  # NO_EVIDENCE when no selected feature has evidence (AG-08)


# ---- selection (AG-03) ---------------------------------------------------------------------------


def select(top_features: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """The three largest absolute SHAP values; ties broken by feature name, so it repeats."""
    return sorted(top_features, key=lambda f: (-abs(float(f["shap"])), str(f["feature"])))[:TOP]


# ---- the feature-to-evidence map (AG-04, AG-06) --------------------------------------------------


def _density(top: int, words: int) -> float:
    return top / words if words else 0.0


def _is_question(sentence: str) -> bool:  # the same rule as linguistic._is_question
    return sentence.rstrip(" \"')]").endswith("?")


def _sign(value: float) -> int:
    return 1 if value >= 0 else -1


Rule = Callable[[Sequence[Sentence], float], list[Sentence]]


def _ranked(pool: Sequence[Sentence], key: Callable[[Sentence], float]) -> list[Sentence]:
    return sorted(pool, key=lambda s: (key(s), s.position, s.sentence_id))


def _counted(rows: Sequence[Sentence]) -> list[Sentence]:
    return [r for r in rows if r.analytic]  # the sentences that count (FE-02)


def _qa(rows: Sequence[Sentence]) -> list[Sentence]:
    return [r for r in _counted(rows) if r.section == "qa"]


def _asking(rows: Sequence[Sentence]) -> list[Sentence]:
    has_roles = any(r.role in ("management", "analyst") for r in rows)
    qa = _qa(rows)
    return [r for r in qa if r.role == "analyst"] if has_roles else qa


def _second_half(rows: Sequence[Sentence]) -> list[Sentence]:
    ordered = sorted(_counted(rows), key=lambda r: r.position)
    return ordered[math.ceil(len(ordered) / 2) :]


def _delta(rows: Sequence[Sentence], value: float) -> list[Sentence]:
    """Analyst questions most in the direction of the value, management answers most against it,
    taken in turn, question first."""
    sign = _sign(value)
    questions = _ranked([r for r in _asking(rows) if _is_question(r.text)], lambda s: -sign * s.net)
    answers = _ranked([r for r in _qa(rows) if r.role == "management"], lambda s: sign * s.net)
    out: list[Sentence] = []
    for pair in zip(questions, answers, strict=False):
        out += list(pair)
    longer = questions if len(questions) > len(answers) else answers
    return out + longer[min(len(questions), len(answers)) :]


RULES: dict[str, Rule] = {
    "finbert_positive": lambda rows, v: _ranked(_counted(rows), lambda s: -s.positive),
    "finbert_negative": lambda rows, v: _ranked(_counted(rows), lambda s: -s.negative),
    "finbert_neutral": lambda rows, v: _ranked(_counted(rows), lambda s: -s.neutral),
    "sentiment_trajectory": lambda rows, v: _ranked(
        _second_half(rows), lambda s: -_sign(v) * s.net
    ),
    "uncertainty_score": lambda rows, v: _ranked(
        [r for r in _counted(rows) if r.hedges > 0], lambda s: -_density(s.hedges, s.words)
    ),
    "negation_frequency": lambda rows, v: _ranked(
        [r for r in _counted(rows) if r.negations > 0], lambda s: -_density(s.negations, s.words)
    ),
    "question_count": lambda rows, v: _ranked(
        [r for r in _asking(rows) if _is_question(r.text)], lambda s: 0.0
    ),
    "forward_guidance_ratio": lambda rows, v: _ranked(
        [r for r in _counted(rows) if r.forward_guidance], lambda s: 0.0
    ),
    "qa_net_sentiment": lambda rows, v: _ranked(_qa(rows), lambda s: -_sign(v) * s.net),
    "qa_hedge_rate": lambda rows, v: _ranked(
        [r for r in _qa(rows) if r.hedges > 0], lambda s: -_density(s.hedges, s.words)
    ),
    "qa_sentiment_delta": _delta,
    "sentiment_surprise": lambda rows, v: _ranked(_counted(rows), lambda s: -_sign(v) * s.net),
}
TABULAR = frozenset(
    {"revenue_growth", "gross_margin", "operating_margin", "surprise_trend",
     "surprise_dispersion", "price_momentum"}
)  # fmt: skip


def text_rule(feature: str) -> tuple[str, str] | None:
    """(point, rule name) of a registered text feature, or None."""
    for point, prefix in PREFIXES.items():
        if feature.startswith(prefix) and feature[len(prefix) :] in RULES:
            return point, feature[len(prefix) :]
    return None


def check_map(registry: dict[str, Any] | None = None) -> None:
    """Every registered feature has an evidence entry; one without is refused at start-up."""
    names = registry if registry is not None else ft.registry()
    missing = sorted(n for n in names if n not in TABULAR and text_rule(n) is None)
    if missing:
        raise EvidenceError(f"features with no evidence map entry: {missing}")


# ---- retrieval -----------------------------------------------------------------------------------


def _prediction(engine: Engine, prediction_id: int) -> Any:
    with engine.connect() as conn:
        row = conn.execute(text(PREDICTION_SQL), {"prediction": prediction_id}).mappings().first()
    if row is None:
        raise EvidenceError(f"no stored prediction {prediction_id}")
    return row


def _sentences(engine: Engine, p: Any, call: int, revision: str) -> list[Sentence]:
    as_of = p["input_as_of"]
    with engine.connect() as conn:
        found = conn.execute(text(CALL_SQL), {"call": call}).mappings().first()
        if found is None or found["company_id"] != p["company_id"]:
            raise EvidenceError(f"call {call} is not a call of the predicted company")
        if p["prediction_point"] == "T0":
            cutoff = date.fromisoformat(as_of["day"])
            if found["call_date"] >= cutoff:  # AG-07: never a call on or after the cutoff
                raise EvidenceError(f"call {call} is dated on or after the T0 cutoff {cutoff}")
            rows = conn.execute(
                text(T0_SENTENCES_SQL),
                {"call": call, "revision": revision, "company": p["company_id"],
                 "cutoff_day": cutoff},
            ).all()  # fmt: skip
        else:
            if call != p["transcript_id"]:
                raise EvidenceError(f"call {call} is not the event's own call")
            rows = conn.execute(
                text(T1_SENTENCES_SQL),
                {"call": call, "revision": revision, "event": p["event_id"]},
            ).all()
    return [Sentence(*tuple(r)) for r in rows]


def _figures(
    engine: Engine, p: Any, feature: str, stored: float
) -> tuple[dict[str, Any] | None, str]:
    """The tabular figure recomputed under the prediction's as-of dates, with the dates behind
    it. Refused unless it equals the stored value."""
    as_of = p["input_as_of"]
    found = tb.features(
        engine, p["company_id"], date.fromisoformat(as_of["day"]),
        date.fromisoformat(as_of["session"]), p["period_end"],
    )[feature]  # fmt: skip
    if found.value is None or not math.isclose(found.value, stored, rel_tol=1e-9, abs_tol=1e-12):
        return None, "the stored value could not be reproduced from the source rows"
    detail = json.loads(json.dumps(found.detail, default=str))  # dates as ISO text
    return {"value": found.value, "detail": detail}, ""


def retrieve(
    engine: Engine, prediction_id: int, limit: int, revision: str = fb.REVISION
) -> Evidence:
    """The evidence of one stored prediction. `limit` sentences per text feature at most; it has
    no default (pending D-37)."""
    if type(limit) is not int or limit < 1:
        raise ValueError("limit is a whole number of at least 1")
    check_map()
    p = _prediction(engine, prediction_id)
    point, as_of = p["prediction_point"], p["input_as_of"]
    cache: dict[int, list[Sentence]] = {}
    items: list[Item] = []
    for f in select(p["top_features"]):
        name, shap, value = str(f["feature"]), float(f["shap"]), f.get("value")
        base = Item(name, shap, value, str(f.get("direction", "")), NONE_FOUND)
        if value is None:
            items.append(Item(**{**base.__dict__, "status": MISSING}))
            continue
        if name in TABULAR:
            figures, note = _figures(engine, p, name, float(value))
            status = HAS_EVIDENCE if figures else NONE_FOUND
            items.append(Item(**{**base.__dict__, "status": status, "figures": figures,
                                 "note": note or None}))  # fmt: skip
            continue
        rule = text_rule(name)
        if rule is None:  # not in the map: never narrated (AG-04)
            items.append(Item(**{**base.__dict__, "note": "not in the evidence map"}))
            continue
        if rule[0] != point:
            raise EvidenceError(f"{name} is not a feature of a {point} prediction")
        call = as_of.get("text_call")
        if call is None:
            items.append(Item(**{**base.__dict__, "note": "no call behind this feature"}))
            continue
        if call not in cache:
            cache[call] = _sentences(engine, p, int(call), revision)
        chosen = RULES[rule[1]](cache[call], float(value))[:limit]
        quotes = tuple(
            Quote(s.sentence_id, s.text, s.call_date, s.section, s.role, point == "T1")
            for s in chosen
        )
        status = HAS_EVIDENCE if quotes else NONE_FOUND
        why = None if quotes else "no sentence matches the rule of this feature"
        items.append(Item(**{**base.__dict__, "status": status, "quotes": quotes, "note": why}))
    message = None if any(i.status == HAS_EVIDENCE for i in items) else NO_EVIDENCE
    return Evidence(prediction_id, point, tuple(items), message)
