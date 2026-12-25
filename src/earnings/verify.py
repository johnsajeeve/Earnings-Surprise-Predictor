"""Verification of a generated explanation before it is stored (Wave 5.3): Explanation Agent AG-14,
AG-15; Project-Wide SP-03. It reads the stored evidence and the model's output and calls nothing:
no provider, no database. The checks are mechanical on purpose (AG-10).
"""

import logging
import re
from dataclasses import dataclass

from earnings import evidence as ev
from earnings.explain_agent import Claim, Output, prompt

log = logging.getLogger(__name__)

VERIFIED = "verified"
PARTIAL = "partially verified"  # AG-15, Product ER-11
FAILED = "failed"
NO_CLAIM_PASSED = "no claim passed verification"  # AG-15
COULD_NOT = "Explanation could not be generated."  # Product Section 12
LEAK_RUN = 8  # words in a row (decision C-83)
NUMBER = re.compile(r"(?<![\w.])-?\d+(?:\.\d+)?(%?)")


@dataclass(frozen=True)
class Removed:
    claim: Claim
    check: str  # "rank", "sign", "citation", "value" or "leak"


@dataclass(frozen=True)
class Verified:
    status: str  # VERIFIED, PARTIAL or FAILED
    claims: tuple[Claim, ...]  # each keeps its feature, direction label and statement
    removed: tuple[Removed, ...]
    summary: str | None  # kept only when every claim passed (reading 1 of the Wave 5.3 brief)
    reason: str | None = None  # FAILED: NO_CLAIM_PASSED
    message: str | None = None  # FAILED: COULD_NOT


def _matches(number: str, percent: bool, value: float) -> bool:
    """AG-14 (d): the quoted number equals the stored value rounded to the digits it was written
    with. A percentage is compared with the value times 100."""
    digits = len(number.split(".")[1]) if "." in number else 0
    stated = float(number)
    candidates = [value * 100] if percent else [value]
    return any(abs(round(c, digits) - stated) < 1e-9 for c in candidates)


def _numbers_ok(text: str, values: list[float]) -> bool:
    for m in NUMBER.finditer(text):
        number = m.group(0).rstrip("%")
        if not any(_matches(number, bool(m.group(1)), v) for v in values):
            return False
    return True


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def leaks_prompt(statement: str) -> bool:
    """AG-14 (e): the statement repeats a run of LEAK_RUN words of the system prompt."""
    said = _words(statement)
    _, system = prompt()
    known = _words(system)
    runs = {tuple(known[i : i + LEAK_RUN]) for i in range(len(known) - LEAK_RUN + 1)}
    return any(tuple(said[i : i + LEAK_RUN]) in runs for i in range(len(said) - LEAK_RUN + 1))


def check_claim(claim: Claim, e: ev.Evidence) -> str | None:
    """The name of the first failed check, or None."""
    item = next((i for i in e.items if i.feature == claim.feature), None)
    if item is None or item.status != ev.HAS_EVIDENCE:
        return "rank"  # (a) not one of the selected features, or not one that has evidence
    positive = item.direction.startswith("toward")
    negative = item.direction.startswith("away from")
    sign_ok = (item.shap > 0 and positive) or (item.shap < 0 and negative)
    if claim.direction != item.direction or not sign_ok:  # (b)
        return "sign"
    own = {f"S{q.sentence_id}" for q in item.quotes}
    if item.figures:
        own.add(f"T{item.feature}")
    if not set(claim.evidence_ids) <= own:  # (c) exists and belongs to this feature
        return "citation"
    if item.value is None or not _numbers_ok(claim.statement, [float(item.value)]):  # (d)
        return "value"
    if leaks_prompt(claim.statement):  # (e)
        return "leak"
    return None


def verify(e: ev.Evidence, output: Output) -> Verified:
    kept: list[Claim] = []
    removed: list[Removed] = []
    for c in output.claims:
        failed = check_claim(c, e)
        if failed:
            removed.append(Removed(c, failed))
            log.warning(
                "claim removed: prediction %s, feature %s, failed check %s",
                e.prediction_id, c.feature, failed,
            )  # fmt: skip
        else:
            kept.append(c)
    if not kept:
        return Verified(FAILED, (), tuple(removed), None, NO_CLAIM_PASSED, COULD_NOT)
    values = [
        float(i.value) for i in e.items if i.status == ev.HAS_EVIDENCE and i.value is not None
    ]
    if removed or not _numbers_ok(output.summary, values):
        return Verified(PARTIAL, tuple(kept), tuple(removed), None)
    return Verified(VERIFIED, tuple(kept), (), output.summary)
