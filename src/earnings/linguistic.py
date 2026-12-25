"""Linguistic features of a call (Feature Engineering FE-04, FE-08, FE-10, FE-12 to FE-18;
Product FR-17, FR-18).

Two steps. First each stored sentence gets four counts: words, hedge words, negations and whether it
speaks of a later period. Then the features of a call are computed from its sentences. Only
sentences that count for text features (FE-02) are used. A feature that cannot be computed is
unavailable with a reason, never zero.

The hedge words are the Loughran and McDonald uncertainty list (C-14). Its authors make it free for
academic research and say nothing about redistributing it, so the file stays in the data volume and
is never committed (decision C-69). The negation and forward-guidance lists are those of C-55, with
the year patterns John approved on 28 November 2026 (C-69).
"""

import csv
import hashlib
import io
import json
import logging
import math
import re
import statistics as st
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import Engine, text

from earnings import batches
from earnings import finbert as fb

log = logging.getLogger(__name__)

# ---- the lists ----------------------------------------------------------------------------------

LIST_PAGE = "https://sraf.nd.edu/loughranmcdonald-master-dictionary/"
LIST_URL = "https://drive.google.com/uc?export=download&id=1iq2RUf8qGFEAk1g8wQntP3habOnR3fXF"
LIST_FILE = "Loughran-McDonald_MasterDictionary_1993-2025.csv"
LIST_VERSION = "1993-2025"
LIST_RETRIEVED = "2026-11-28"
LIST_SHA256 = "e2d1328682bab7d2187684fb9f5420bb730401c9eefc00daf835edd203f4859d"
UNCERTAINTY_WORDS = 297

NEGATION_RULE_VERSION = "1"
NEGATION_WORDS = frozenset({"no", "none", "neither", "nor", "without", "cannot"})
GUIDANCE_RULE_VERSION = "2"  # apostrophe and two-digit years (decision C-71 b)
GUIDANCE_PHRASES = (
    "next quarter", "coming quarter", "upcoming quarter", "next fiscal year", "next year",
    "second half", "rest of the year", "remainder of the year",
)  # fmt: skip
_PHRASE = re.compile(
    r"\b(?:" + "|".join(p.replace(" ", r"\s+") for p in GUIDANCE_PHRASES) + r")\b", re.IGNORECASE
)
_ORDINAL = {"first": 1, "second": 2, "third": 3, "fourth": 4}
# a quarter with its year, optionally after "of": a four-digit year, alone or after "fiscal" or
# "FY"; or a two-digit year after "fiscal" or "FY", or written with an apostrophe
_QUARTER_REF = re.compile(
    r"\b(?:q([1-4])|(first|second|third|fourth)[\s-]+quarter)"
    r"(?:\s+of)?"
    r"(?:(?:\s+(?:fiscal(?:\s+year)?|fy))?\s*(?:(20\d\d)|'\s?(\d\d))"
    r"|\s+(?:fiscal(?:\s+year)?|fy)\s*(\d\d))"
    r"\b(?!\s*(?:%|percent)|[.,]\d)",
    re.IGNORECASE,
)
# "fiscal", "fiscal year" or "FY" with a two or four digit year, with or without an apostrophe,
# not a percentage or a decimal
_YEAR_REF = re.compile(
    r"\b(?:fiscal(?:\s+year)?|fy)\s*'?\s?(20\d\d|\d\d)\b(?!\s*(?:%|percent)|[.,]\d)",
    re.IGNORECASE,
)


def list_path() -> Path:
    from earnings.config import get_settings

    return Path(get_settings().data_dir) / "wordlists" / LIST_FILE


def uncertainty_words(content: bytes) -> frozenset[str]:
    """The words the dictionary marks as uncertainty words, lower case. A year in the column says
    when the word was added; a negative one would mean removed."""
    rows = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
    return frozenset(r["Word"].lower() for r in rows if int(r["Uncertainty"] or 0) > 0)


def download(target: Path) -> dict[str, Any]:
    """Fetch the pinned file into the data volume and refuse any other content."""
    import requests

    response = requests.get(LIST_URL, headers={"User-Agent": "research-client"}, timeout=120)
    response.raise_for_status()
    return store_list(response.content, target)


def store_list(content: bytes, target: Path) -> dict[str, Any]:
    check_list(content)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    return {"file": str(target), "version": LIST_VERSION, "sha256": LIST_SHA256}


def check_list(content: bytes) -> None:
    if hashlib.sha256(content).hexdigest() != LIST_SHA256:
        raise RuntimeError("the word list differs from the pinned file: it is not used")


def load_words(path: Path) -> frozenset[str]:
    content = path.read_bytes()
    check_list(content)
    return uncertainty_words(content)


def rule_version() -> str:
    """The rules and the word list a sentence's counts were made with (FE-13)."""
    return (f"negation {NEGATION_RULE_VERSION}; guidance {GUIDANCE_RULE_VERSION}; "
            f"LM {LIST_VERSION} {LIST_SHA256[:12]}")  # fmt: skip


# ---- counts per sentence ------------------------------------------------------------------------


@dataclass(frozen=True)
class Counts:
    words: int
    hedges: int
    negations: int
    forward_guidance: bool


def is_word(token: Any) -> bool:
    return not (token.is_punct or token.is_space)


def _full_year(year: str) -> int:
    return int(year) if len(year) == 4 else 2000 + int(year)


def speaks_of_a_later_period(sentence: str, period: tuple[int, int] | None) -> bool:
    """A listed forward-period phrase, or a quarter or fiscal year later than the call's own
    (fiscal year, quarter). A fiscal year counts only when it is a later year than the call's.
    Without the call's period, only the phrases can be judged."""
    if _PHRASE.search(sentence):
        return True
    if period is None:
        return False
    for number, ordinal, *years in _QUARTER_REF.findall(sentence):
        quarter = int(number) if number else _ORDINAL[ordinal.lower()]
        if (_full_year(next(y for y in years if y)), quarter) > period:
            return True
    return any(_full_year(y) > period[0] for y in _YEAR_REF.findall(sentence))


def count_sentence(
    tokens: Iterable[Any], sentence: str, words: frozenset[str], period: tuple[int, int] | None
) -> Counts:
    """Each token is counted at most once for each count. Hedge words match the lower-cased token,
    because the list holds the inflected forms (FE-10)."""
    real = [t for t in tokens if is_word(t)]
    return Counts(
        words=len(real),
        hedges=sum(t.lower_ in words for t in real),
        negations=sum(t.dep_ == "neg" or t.lower_ in NEGATION_WORDS for t in real),
        forward_guidance=speaks_of_a_later_period(sentence, period),
    )


# sentences -> one parsed sequence of tokens for each, in order
Parser = Callable[[list[str]], Iterable[Any]]


@lru_cache(maxsize=1)
def _pipeline() -> Any:
    import spacy

    from earnings.sentences import SPACY_MODEL

    # the dependency parser gives the "neg" label of the negation rule
    return spacy.load(SPACY_MODEL, disable=["tagger", "attribute_ruler", "lemmatizer", "ner"])


def spacy_parse(texts: list[str]) -> Iterable[Any]:
    return _pipeline().pipe(texts, batch_size=128)


def count_transcript(
    engine: Engine, transcript_id: int, words: frozenset[str], parse: Parser = spacy_parse
) -> int:
    """Count every stored sentence of a call and write, in one transaction, the rows whose counts
    or rule version differ. Returns the number of rows written, which is 0 on a second run."""
    with engine.connect() as conn:
        year, quarter = conn.execute(
            text("SELECT fiscal_year, fiscal_quarter FROM transcript WHERE transcript_id = :t"),
            {"t": transcript_id},
        ).one()
        rows = conn.execute(
            text("SELECT sentence_id, text FROM transcript_sentence WHERE transcript_id = :t "
                 "ORDER BY sentence_id"),
            {"t": transcript_id},
        ).all()  # fmt: skip
    period = (year, quarter) if year and quarter else None
    version = rule_version()
    parsed = parse([r.text for r in rows])
    values = []
    for row, tokens in zip(rows, parsed, strict=True):
        c = count_sentence(tokens, row.text, words, period)
        values.append({"i": row.sentence_id, "w": c.words, "h": c.hedges, "n": c.negations,
                       "g": c.forward_guidance, "v": version})  # fmt: skip
    if not values:
        return 0
    with engine.begin() as conn:
        return int(conn.execute(
            text("UPDATE transcript_sentence SET word_count = :w, hedge_count = :h, "
                 "negation_count = :n, forward_guidance = :g, linguistic_version = :v "
                 "WHERE sentence_id = :i AND (word_count, hedge_count, negation_count, "
                 "forward_guidance, linguistic_version) IS DISTINCT FROM (:w, :h, :n, :g, :v)"),
            values,
        ).rowcount)  # fmt: skip


def uncounted(engine: Engine) -> list[int]:
    """Calls with a sentence not counted under the current rules."""
    with engine.connect() as conn:
        return list(
            conn.execute(
                text("SELECT DISTINCT transcript_id FROM transcript_sentence WHERE word_count "
                     "IS NULL OR linguistic_version IS DISTINCT FROM :v ORDER BY 1"),
                {"v": rule_version()},
            ).scalars()
        )  # fmt: skip


# ---- features of one call -----------------------------------------------------------------------

NO_ROLES = "no speaker roles"
NO_QA = "Segmentation failed"
NO_WORDS = "no words in the sentences that count"
NO_SENTENCES = "no sentence that counts"


@dataclass(frozen=True)
class Row:
    position: int
    section: str  # prepared or qa
    role: str
    text: str
    analytic: bool
    positive: float
    negative: float
    words: int
    hedges: int
    negations: int
    forward_guidance: bool


@dataclass(frozen=True)
class Value:
    value: float | None
    reason: str | None = None  # why it is unavailable
    flag: str | None = None  # a limit on a value that is available


def _ratio(top: int, bottom: int, reason: str) -> Value:
    return Value(top / bottom) if bottom else Value(None, reason)


def net_sentiment(rows: Sequence[Row]) -> float | None:
    """Positive minus negative probability, averaged over the sentences given."""
    return st.fmean(r.positive - r.negative for r in rows) if rows else None


def _or(value: float | None, reason: str) -> Value:
    return Value(value) if value is not None else Value(None, reason)


def _is_question(sentence: str) -> bool:
    return sentence.rstrip(" \"')]").endswith("?")


def trajectory(rows: Sequence[Row]) -> Value:
    """Net sentiment of the second half minus the first, by sentence position. The middle sentence
    of an odd count goes to the first half (FE-08)."""
    ordered = sorted(rows, key=lambda r: r.position)
    if len(ordered) < 4:
        return Value(None, "fewer than 4 sentences that count")
    cut = math.ceil(len(ordered) / 2)
    first, second = net_sentiment(ordered[:cut]), net_sentiment(ordered[cut:])
    assert first is not None and second is not None
    return Value(second - first)


def call_features(rows: Sequence[Row]) -> dict[str, Value]:
    """The text features of one call from its stored sentences."""
    counted = [r for r in rows if r.analytic]
    has_qa = any(r.section == "qa" for r in rows)
    has_roles = any(r.role in ("management", "analyst") for r in rows)
    qa = [r for r in counted if r.section == "qa"]
    words = sum(r.words for r in counted)
    out = {
        "uncertainty_score": _ratio(sum(r.hedges for r in counted), words, NO_WORDS),
        "negation_frequency": _ratio(sum(r.negations for r in counted), words, NO_WORDS),
        "forward_guidance_ratio": _ratio(
            sum(r.forward_guidance for r in counted), len(counted), NO_SENTENCES
        ),
        "sentiment_trajectory": trajectory(counted),
        "net_sentiment": _or(net_sentiment(counted), NO_SENTENCES),
    }
    if not has_qa:
        for name in ("question_count", "qa_net_sentiment", "qa_hedge_rate", "qa_sentiment_delta"):
            out[name] = Value(None, NO_QA)
        return out
    asking = [r for r in qa if r.role == "analyst"] if has_roles else qa
    out["question_count"] = Value(
        float(sum(_is_question(r.text) for r in asking)), flag=None if has_roles else "no roles"
    )
    out["qa_net_sentiment"] = _or(net_sentiment(qa), NO_SENTENCES)
    out["qa_hedge_rate"] = _ratio(sum(r.hedges for r in qa), sum(r.words for r in qa), NO_WORDS)
    if not has_roles:
        out["qa_sentiment_delta"] = Value(None, NO_ROLES)
        return out
    questions = net_sentiment([r for r in asking if _is_question(r.text)])
    answers = net_sentiment([r for r in qa if r.role == "management"])
    if questions is None or answers is None:
        side = "analyst questions" if questions is None else "management answers"
        out["qa_sentiment_delta"] = Value(None, f"no {side}")
    else:
        out["qa_sentiment_delta"] = Value(questions - answers)
    return out


def stored_rows(engine: Engine, transcript_id: int, revision: str = fb.REVISION) -> list[Row]:
    """A call's sentences with scores and counts. Raises if any is not counted under the current
    rules, so a missing or out-of-date count is never read as data."""
    with engine.connect() as conn:
        found = conn.execute(
            text("SELECT s.position, x.kind, s.role, s.text, s.analytic, s.finbert_positive, "
                 "s.finbert_negative, s.word_count, s.hedge_count, s.negation_count, "
                 "s.forward_guidance, s.linguistic_version "
                 "FROM transcript_sentence s JOIN transcript_section x "
                 "USING (section_id) WHERE s.transcript_id = :t AND s.model_revision = :r "
                 "ORDER BY s.position"),
            {"t": transcript_id, "r": revision},
        ).all()  # fmt: skip
    version = rule_version()
    if any(None in tuple(r) or r.linguistic_version != version for r in found):
        raise LookupError(
            f"transcript {transcript_id} has sentences that are not counted under {version}"
        )
    return [Row(*tuple(r)[:-1]) for r in found]


# ---- sentiment surprise against earlier calls ---------------------------------------------------

PRIOR_CALLS = 4  # Product FR-18
LIMITED = "fewer than four earlier calls"
# the five calls of a surprise may span at most this long (decision C-71 e): "the trailing four
# quarters" of FR-18 does not stretch over missing calls
MAX_SURPRISE_SPAN_DAYS = 460
TOO_WIDE = "the five calls span more than 460 days"


def surprise(current: float, earlier: Sequence[float]) -> Value:
    """(current minus the mean of the four earlier calls) over their sample standard deviation."""
    if len(earlier) < PRIOR_CALLS:
        return Value(None, LIMITED)
    four = earlier[-PRIOR_CALLS:]
    sd = st.stdev(four)
    if sd == 0:
        return Value(None, "the standard deviation of the earlier calls is zero")
    return Value((current - st.fmean(four)) / sd)


def _net_of_call(engine: Engine, transcript_id: int, revision: str) -> float | None:
    with engine.connect() as conn:
        value = conn.execute(
            text("SELECT avg(finbert_positive - finbert_negative) FROM transcript_sentence "
                 "WHERE transcript_id = :t AND model_revision = :r AND analytic"),
            {"t": transcript_id, "r": revision},
        ).scalar()  # fmt: skip
    return None if value is None else float(value)


def surprise_before(
    engine: Engine, company_id: str, cutoff: date, revision: str = fb.REVISION
) -> tuple[Value, int | None]:
    """The T0 value: the most recent call dated before the cutoff against the four before it
    (FE-18, FE-23). Returns the value and the call it is taken from. A call among the five that has
    no sentiment makes the value unavailable: an older call never stands in for it."""
    with engine.connect() as conn:
        found = conn.execute(
            text("SELECT transcript_id, call_date FROM transcript WHERE company_id = :c AND "
                 "status = 'kept' AND call_date < :d "
                 "ORDER BY call_date DESC, transcript_id DESC LIMIT :n"),
            {"c": company_id, "d": cutoff, "n": PRIOR_CALLS + 1},
        ).all()  # fmt: skip
    ids = [r.transcript_id for r in found]
    if len(ids) < PRIOR_CALLS + 1:
        return Value(None, LIMITED), ids[0] if ids else None
    if (found[0].call_date - found[-1].call_date).days > MAX_SURPRISE_SPAN_DAYS:
        return Value(None, TOO_WIDE), ids[0]
    nets = [_net_of_call(engine, i, revision) for i in reversed(ids)]
    if any(n is None for n in nets):
        return Value(None, "a call among the five has no sentiment"), ids[0]
    known = [n for n in nets if n is not None]
    return surprise(known[-1], known[:-1]), ids[0]


def surprise_for(engine: Engine, transcript_id: int, revision: str = fb.REVISION) -> Value:
    """The T1 value: the call itself against the four calls of the company dated before it
    (FE-18). The same window rule as at T0 applies."""
    with engine.connect() as conn:
        found = conn.execute(
            text("SELECT t.transcript_id, t.call_date FROM transcript t JOIN transcript own "
                 "ON own.transcript_id = :t AND t.company_id = own.company_id "
                 "WHERE t.status = 'kept' AND t.call_date < own.call_date "
                 "ORDER BY t.call_date DESC, t.transcript_id DESC LIMIT :n"),
            {"t": transcript_id, "n": PRIOR_CALLS},
        ).all()  # fmt: skip
        called = conn.execute(
            text("SELECT call_date FROM transcript WHERE transcript_id = :t"), {"t": transcript_id}
        ).scalar_one()
    if len(found) < PRIOR_CALLS:
        return Value(None, LIMITED)
    if (called - found[-1].call_date).days > MAX_SURPRISE_SPAN_DAYS:
        return Value(None, TOO_WIDE)
    current = _net_of_call(engine, transcript_id, revision)
    earlier = [_net_of_call(engine, r.transcript_id, revision) for r in reversed(found)]
    known = [n for n in earlier if n is not None]
    if current is None or len(known) < len(earlier):
        return Value(None, "a call among the five has no sentiment")
    return surprise(current, known)


def count_many(
    engine: Engine, ids: list[int], words: frozenset[str], parse: Parser = spacy_parse,
    sleep: Callable[[float], None] | None = None,
) -> tuple[int, dict[int, str]]:  # fmt: skip
    """Count call by call. A call that fails is tried again; the others go on (FE-29)."""
    written, number = 0, 0

    def add(_: int, n: int) -> None:
        nonlocal written, number
        written += n
        number += 1
        if number % 100 == 0:
            log.info("%d of %d calls, %d sentences", number, len(ids), written)

    errors = batches.with_retries(
        ids, lambda t: count_transcript(engine, t, words, parse), add, sleep
    )
    return written, errors


def main(argv: list[str]) -> int:
    from earnings.db import get_engine
    from earnings.runlog import run_record

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    command = argv[1] if len(argv) > 1 else ""
    if command == "download":
        print(json.dumps(download(list_path()), indent=1))
        return 0
    if command == "count":
        engine = get_engine("worker")
        words = load_words(list_path())
        ids = uncounted(engine)
        with run_record(engine, "count-sentences", "derived") as run:
            written, errors = count_many(engine, ids, words)
            run.rows_read, run.rows_written = len(ids), written
            batches.record_failures(engine, "count-sentences", run, errors)
        failed = list(errors)
        print(json.dumps({"calls": len(ids), "sentences_written": written, "failed": failed,
                          "rule_version": rule_version(),
                          "word_list_sha256": LIST_SHA256}, indent=1))  # fmt: skip
        return 1 if failed else 0
    print("python -m earnings.linguistic download | count")
    return 2


if __name__ == "__main__":
    import sys

    raise SystemExit(main(sys.argv))
