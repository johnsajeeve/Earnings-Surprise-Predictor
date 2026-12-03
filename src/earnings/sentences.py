"""Sentences of a transcript, and which of them count for text features
(Feature Engineering FE-01 to FE-04).

A sentence is a slice of one speaker turn of the cleaned transcript, so it can be found again in the
cleaned text by exact match. Operator turns, lists of who is on the call and the safe-harbour
passage are marked non-analytic. They are stored and scored, and left out of every text feature.
"""

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from functools import lru_cache
from importlib.metadata import version
from typing import Any

from earnings.transcripts import is_participant_list

SPACY_MODEL = "en_core_web_sm"
# the versions the worker image pins; part of the feature-set version (FE-01, FE-28)
PINNED_SPLITTER = "spacy 3.8.18; en_core_web_sm 3.8.0"
# approved by John: the passage rule on 27 November 2026 (decision C-67), its reach limit (C-68),
# single disclaimer sentences on 29 November (C-71 c), two more forms (C-72) and, on 2 December,
# four more (version 5, the proposal in audits/evidence/data-fix-proposals-2026-12-02.md)
SAFE_HARBOUR_RULE_VERSION = "5"
SAFE_HARBOUR_REACH = 12  # a closing phrase counts only this many sentences after the opening one
_HARBOUR_START = re.compile(r"forward-looking statement|safe harbor|safe harbour", re.IGNORECASE)
_HARBOUR_END = re.compile(
    r"forward-looking|safe harbor|actual results|risk factors|SEC filings|"
    r"securities and exchange commission|no obligation to update",
    re.IGNORECASE,
)

# a prepared sentence holding one of these is disclaimer wording wherever it stands
_DISCLAIMER = re.compile(
    r"forward[\s-]looking statement|safe harbor|safe harbour|"
    r"actual results\s+(?:\w+\s+){0,2}?(?:may|might|could|will)\s+(?:\w+\s+){0,2}?(?:differ|vary)|"
    r"(?:no obligation to update|undertakes? no obligation)",
    re.IGNORECASE,
)
# version 4 adds two forms: "actual results ... to differ" (or "to vary") within one sentence,
# and "forward-looking" beside a word for risk, uncertainty or difference
_ACTUAL_TO_DIFFER = re.compile(
    r"actual results\b.*?\bto (?:differ|vary)\b", re.IGNORECASE | re.DOTALL
)
_FORWARD_LOOKING = re.compile(r"forward[\s-]looking", re.IGNORECASE)
_BESIDE_IT = re.compile(r"risk|uncertaint|differ", re.IGNORECASE)
# version 5 adds four forms. "materially different" and "actual results" alone are NOT added: they
# are ordinary business wording
_FACTORS = re.compile(r"factors that could cause", re.IGNORECASE)
_NO_DUTY = re.compile(
    r"\b(?:no|any) (?:obligation|duty) to (?:update|revise|publicly)", re.IGNORECASE
)
_SUBJECT_TO_RISKS = re.compile(r"subject to (?:\w+ ){0,2}?(?:risks|uncertainties)", re.IGNORECASE)
_RISKS_AND_UNCERTAINTIES = re.compile(r"risks and uncertainties", re.IGNORECASE)
_DISCLAIMER_WORD = re.compile(
    r"statement|filing|\bSEC\b|differ|forward|press release|10-K|10-Q|annual report",
    re.IGNORECASE,
)


def is_disclaimer(sentence: str) -> bool:
    """Whether a prepared sentence is disclaimer wording wherever it stands."""
    return bool(
        _DISCLAIMER.search(sentence)
        or _ACTUAL_TO_DIFFER.search(sentence)
        or (_FORWARD_LOOKING.search(sentence) and _BESIDE_IT.search(sentence))
        or _FACTORS.search(sentence)
        or _NO_DUTY.search(sentence)
        or _SUBJECT_TO_RISKS.search(sentence)
        or (_RISKS_AND_UNCERTAINTIES.search(sentence) and _DISCLAIMER_WORD.search(sentence))
    )


# text of one turn -> its sentences, in order, each a slice of that text
Splitter = Callable[[list[str]], Iterable[list[str]]]


@dataclass(frozen=True)
class Sentence:
    position: int  # 0-based, over the whole call
    turn: int
    section: str  # prepared or qa
    speaker: str
    role: str  # management, analyst, operator or unknown (FE-04, TX-06)
    text: str
    analytic: bool


@lru_cache(maxsize=1)
def _pipeline() -> Any:
    import spacy

    # the dependency parser sets the sentence boundaries; the other parts are not needed here
    return spacy.load(SPACY_MODEL, disable=["tagger", "attribute_ruler", "lemmatizer", "ner"])


def spacy_split(texts: list[str]) -> Iterable[list[str]]:
    for doc in _pipeline().pipe(texts, batch_size=64):
        yield [s for s in (span.text.strip() for span in doc.sents) if s]


def splitter_version() -> str:
    """The spaCy package and model versions, recorded with every run (FE-01)."""
    return f"spacy {version('spacy')}; {SPACY_MODEL} {version(SPACY_MODEL)}"


def safe_harbour_span(texts: list[str]) -> range:
    """Rule version 2, applied to the sentences of one prepared-remarks turn: from the first that
    names forward-looking statements or a safe harbour, through the last in the same turn that uses
    one of the closing phrases within SAFE_HARBOUR_REACH sentences of the opening one. Empty when
    the turn has no opening phrase."""
    start = next((i for i, t in enumerate(texts) if _HARBOUR_START.search(t)), None)
    if start is None:
        return range(0)
    reach = min(len(texts), start + SAFE_HARBOUR_REACH + 1)
    ends = [i for i in range(start, reach) if _HARBOUR_END.search(texts[i])]
    return range(start, (ends[-1] if ends else start) + 1)


def sentences(turns: list[dict[str, Any]], split: Splitter = spacy_split) -> list[Sentence]:
    """The sentences of a stored transcript, from its turns (speaker, role, section, text)."""
    out: list[Sentence] = []
    for index, (turn, texts) in enumerate(zip(turns, split([t["text"] for t in turns]),
                                              strict=True)):  # fmt: skip
        found = [
            Sentence(len(out) + i, index, turn["section"], turn["speaker"], turn["role"], text,
                     turn["role"] != "operator" and not is_participant_list(turn["speaker"]))
            for i, text in enumerate(texts)
        ]  # fmt: skip
        if turn["section"] == "prepared" and turn["role"] != "operator":
            left_out = {*safe_harbour_span(texts),
                        *(i for i, t in enumerate(texts) if is_disclaimer(t))}  # fmt: skip
            for i in sorted(left_out):
                found[i] = replace(found[i], analytic=False)
        out.extend(found)
    return out
