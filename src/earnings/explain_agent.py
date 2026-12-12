"""Generation for the explanation agent (Wave 5.2): Explanation Agent AG-09 to AG-13, AG-16, AG-18
to AG-20, AG-22; Product EX-01, EX-02, FR-08, FR-19. One call to a hosted model per explanation.

What this module does not do: check the claims against SHAP or the stored sentences (AG-14, AG-15,
Wave 5.3), store an explanation or serve a job (Wave 5.4). A value that decision D-37 or D-27 left
to the owner is a parameter here, never a default; the approved values are in
`APPROVED` (decision C-82) so the caller names them.

The provider is the Gemini API over plain HTTPS (decision C-81). The key is sent in a header, is
read from the settings only, and is never logged or stored.
"""

import csv
import json
import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from earnings import evidence as ev

log = logging.getLogger(__name__)

PROMPT_FILE = Path(__file__).parent / "prompts" / "explanation_v1.md"
REGISTER = Path(__file__).parent / "third_party_register.csv"
ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DISCLAIMER = (
    "This is not investment advice. It describes what a statistical model used, not why a "
    "company's results or share price moved."
)  # Product FR-08
RETRIES = 3  # AG-22
BACKOFF_SECONDS = 1.0
BUDGET_REACHED = "budget reached"  # AG-20, Product FR-19
BANNED = re.compile(
    r"\b(buy|sell|hold|price target|target price|outperform|underperform|"
    r"you should (buy|sell|invest)|we recommend)\b|\bcaused (by|the)\b|\bbecause of\b|\bdue to\b",
    re.IGNORECASE,
)  # AG-12: advice, targets and causes. Matches are reported, never silently removed.


@dataclass(frozen=True)
class Settings:
    """AG-13: every setting is named by the caller and stored with the explanation."""

    model: str
    temperature: float
    max_output_tokens: int
    timeout_seconds: float
    seed: int | None
    evidence_limit: int  # sentences per feature (D-37), passed to evidence.retrieve


# Approved by John on 7 December 2026 (decision C-82). The seed was not set: none is sent.
APPROVED = Settings(
    model="gemini-3.5-flash-lite",
    temperature=0.0,
    max_output_tokens=1000,
    timeout_seconds=30.0,
    seed=None,
    evidence_limit=3,
)
# Paid-tier standard price of gemini-3.5-flash-lite in US dollars per million tokens, read from
# Google's price page on 8 December 2026: input 0.30, output 2.50 (output includes thinking tokens).
# The batch price is half. Prices change: read the page again before relying on this.
PRICE_PER_MILLION = (0.30, 2.50)
MONTHLY_CAP_USD = 10.0
ALERT_AT_USD = 8.0


class GenerationRefused(RuntimeError):
    """A rule stopped the call before anything was sent."""


def check_settings(s: Settings) -> None:
    """AG-13: an alias such as "latest" is refused, and so is a name with no exact version."""
    name = s.model.strip().lower()
    if not name or "latest" in name or not re.fullmatch(r"[a-z0-9][a-z0-9.\-]*", name):
        raise GenerationRefused(f"model {s.model!r} is not an exact identifier")
    if not re.search(r"\d", name):
        raise GenerationRefused(f"model {s.model!r} carries no version")
    if s.max_output_tokens < 1 or s.timeout_seconds <= 0 or s.evidence_limit < 1:
        raise GenerationRefused("limits must be positive")
    if not 0.0 <= s.temperature <= 2.0:
        raise GenerationRefused("temperature must be between 0 and 2")


def prompt() -> tuple[str, str]:
    """The prompt file: its version (AG-09) and its text."""
    head, _, body = PROMPT_FILE.read_text("utf-8").partition("\n---\n")
    m = re.fullmatch(r"prompt_version: (\S+)", head.strip())
    if not m or not body.strip():
        raise GenerationRefused("the prompt file has no version line")
    return m.group(1), body.strip()


# ---- the request (AG-09, AG-18) --------------------------------------------------------------


def _clean(text: str) -> str:
    """Data cannot close its own block: the marker words are neutralised."""
    return text.replace("<<<", "< < <").replace("\n", " ").strip()


def _block(name: str, lines: list[str]) -> str:
    return "\n".join([f"<<<DATA {name}", *lines, "<<<END"])


def _number(x: Any) -> str:
    return "missing" if x is None else f"{x:.6g}" if isinstance(x, (int, float)) else str(x)


def build_input(e: ev.Evidence) -> tuple[str, dict[str, Any]]:
    """The user turn, and the exact fields sent (AG-18): feature names, SHAP values, feature
    values and the selected sentences. No company, ticker, date, prediction id or user."""
    feats, sents, figs = [], [], []
    sent: dict[str, Any] = {"features": [], "sentences": [], "figures": []}
    for n, item in enumerate(e.items, 1):
        if item.status != ev.HAS_EVIDENCE:
            continue
        row = {"id": f"F{n}", "feature": item.feature, "value": item.value, "shap": item.shap,
               "direction": item.direction}  # fmt: skip
        sent["features"].append(row)
        feats.append(
            f"F{n} | {_clean(item.feature)} | value {_number(item.value)} | "
            f"shap {item.shap:+.6g} | {_clean(item.direction)}"
        )
        for q in item.quotes:
            sent["sentences"].append({"id": f"S{q.sentence_id}", "text": q.text})
            sents.append(f"S{q.sentence_id} | {_clean(q.text)}")
        if item.figures:
            fid = f"T{item.feature}"
            sent["figures"].append({"id": fid, "value": item.figures.get("value")})
            figs.append(f"{fid} | value {_number(item.figures.get('value'))}")
    blocks = [_block("FEATURES", feats)]
    if sents:
        blocks.append(_block("SENTENCES", list(dict.fromkeys(sents))))
    if figs:
        blocks.append(_block("FIGURES", figs))
    return "\n\n".join(blocks), sent


def payload(version_text: str, user: str, s: Settings) -> dict[str, Any]:
    config: dict[str, Any] = {
        "temperature": s.temperature,
        "maxOutputTokens": s.max_output_tokens,
        "responseMimeType": "application/json",
    }
    if s.seed is not None:
        config["seed"] = s.seed
    return {
        "systemInstruction": {"parts": [{"text": version_text}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": config,
    }


# ---- the output (AG-10, AG-11, AG-12) --------------------------------------------------------


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    feature: str = Field(min_length=1)
    direction: str = Field(min_length=1)
    statement: str = Field(min_length=1, max_length=300)
    evidence_ids: list[str] = Field(min_length=1)


class Output(BaseModel):
    model_config = ConfigDict(extra="forbid")
    claims: list[Claim] = Field(max_length=3)
    summary: str = Field(min_length=1, max_length=400)


class Invalid(ValueError):
    """The output broke the schema or a mechanical rule; the message is the stored reason."""


def parse(raw: str, sent: dict[str, Any]) -> Output:
    """AG-10 and AG-11: strict JSON that validates, whose features, directions and ids are all
    among those sent. Text outside the JSON object is refused."""
    try:
        out = Output.model_validate(json.loads(raw))
    except json.JSONDecodeError:
        raise Invalid("invalid output: not a single JSON object") from None
    except ValidationError as exc:  # names the fields, never the content
        fields = sorted(
            {".".join(str(p) for p in err["loc"]) + ":" + err["type"] for err in exc.errors()}
        )
        raise Invalid("invalid output: " + ", ".join(fields)) from None
    features = {f["feature"]: f["direction"] for f in sent["features"]}
    ids = {s["id"] for s in sent["sentences"]} | {f["id"] for f in sent["figures"]}
    for c in out.claims:
        if c.feature not in features:
            raise Invalid("invalid output: claim names a feature that was not sent")
        if c.direction != features[c.feature]:
            raise Invalid("invalid output: direction differs from the one sent")
        missing = [i for i in c.evidence_ids if i not in ids]
        if missing:
            raise Invalid("invalid output: cited id not sent")  # AG-11: no such sentence
    hits = wording(" ".join([out.summary, *(c.statement for c in out.claims)]))
    if hits:
        raise Invalid("invalid output: wording rule " + ", ".join(sorted(hits)))
    return out


def wording(text: str) -> set[str]:
    """AG-12: banned phrases found in the text (lower case)."""
    return {m.group(0).lower() for m in BANNED.finditer(text)}


def excerpts(e: ev.Evidence, ids: list[str]) -> list[str]:
    """AG-11: the text shown for a citation is copied from the stored sentence, never from the
    model. A figure id returns its stored value."""
    by_id = {f"S{q.sentence_id}": q.text for it in e.items for q in it.quotes}
    by_id.update({f"T{it.feature}": f"{it.figures}" for it in e.items if it.figures})
    return [by_id[i] for i in ids]


def plain_text(text: str) -> str:
    """AG-16: model text is shown as plain text. Tags, images, Markdown links and web addresses are
    removed; nothing is ever rendered or followed."""
    t = re.sub(r"<[^>]*>", "", text)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"(?:https?://|www\.)\S+", "", t)
    return re.sub(r"[ \t]+", " ", t).strip()


# ---- budget (AG-20) ---------------------------------------------------------------------------


@dataclass
class Budget:
    """The monthly ceiling. `spent_usd` is what this month already cost, from the stored
    explanations (Wave 5.4). Prices are per million tokens and are set by the caller from the
    provider's price page: none is built in."""

    cap_usd: float
    spent_usd: float
    input_per_million: float
    output_per_million: float
    alert_usd: float | None = None

    def worst_case(self, input_tokens: int, output_tokens: int) -> float:
        return (
            input_tokens * self.input_per_million + output_tokens * self.output_per_million
        ) / 1e6

    def allows(self, input_tokens: int, output_tokens: int) -> bool:
        if self.cap_usd <= 0:
            return False
        return self.spent_usd + self.worst_case(input_tokens, output_tokens) <= self.cap_usd

    def alerting(self) -> bool:
        return self.alert_usd is not None and self.spent_usd >= self.alert_usd


def estimate_tokens(text: str) -> int:
    """A deliberate over-estimate (one token per three bytes), for the budget check only."""
    return len(text.encode("utf-8")) // 3 + 1


# ---- the call (AG-22) -------------------------------------------------------------------------

Transport = Callable[[str, dict[str, str], dict[str, Any], float], tuple[int, dict[str, Any]]]


class ProviderError(RuntimeError):
    """The message is the error class only, never the response body (AG-22)."""


def https_transport(
    url: str, headers: dict[str, str], body: dict[str, Any], timeout: float
) -> tuple[int, dict[str, Any]]:
    import requests

    try:
        r = requests.post(url, headers=headers, json=body, timeout=timeout)
    except requests.Timeout:
        raise ProviderError("Timeout") from None
    except requests.RequestException as exc:
        raise ProviderError(type(exc).__name__) from None
    try:
        data = r.json()
    except ValueError:
        data = {}
    return r.status_code, data


def _call(
    transport: Transport,
    key: str,
    s: Settings,
    body: dict[str, Any],
    sleep: Callable[[float], None],
) -> dict[str, Any]:
    url = ENDPOINT.format(model=s.model)
    headers = {"x-goog-api-key": key, "content-type": "application/json"}
    reason = "unknown"
    for attempt in range(RETRIES + 1):
        try:
            code, data = transport(url, headers, body, s.timeout_seconds)
        except ProviderError as exc:
            code, data, reason = 0, {}, str(exc)
        else:
            reason = f"HTTP {code}"
        if code == 200:
            return data
        if code not in (0, 429) and code < 500:
            raise ProviderError(reason)  # a rejected request is not retried
        if attempt < RETRIES:
            sleep(BACKOFF_SECONDS * 2**attempt)
    raise ProviderError(reason)


def _text_and_usage(data: dict[str, Any]) -> tuple[str, int, int]:
    try:
        cand = data["candidates"][0]
        text = "".join(p.get("text", "") for p in cand["content"]["parts"])
    except (KeyError, IndexError, TypeError):
        raise Invalid("invalid output: no text in the response") from None
    if cand.get("finishReason") not in (None, "STOP"):
        raise Invalid(f"invalid output: finish reason {cand.get('finishReason')}")
    u = data.get("usageMetadata", {})
    out = int(u.get("candidatesTokenCount", 0)) + int(u.get("thoughtsTokenCount", 0))
    return text, int(u.get("promptTokenCount", 0)), out


# ---- the register gate (AG-18) -----------------------------------------------------------------


def provider_recorded(register: Path = REGISTER, component: str = "gemini-api") -> bool:
    """AG-18: nothing is sent until the licence and provider-terms check is a register entry."""
    if not register.exists():
        return False
    with register.open(encoding="utf-8", newline="") as fh:
        return any(
            r.get("component") == component and r.get("used") == "yes" for r in csv.DictReader(fh)
        )


# ---- generate ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class Result:
    status: str  # "ok", "no_evidence" or "failed"
    reason: str | None = None
    output: Output | None = None
    message: str | None = None
    prompt_version: str | None = None
    settings: Settings | None = None
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    calls: int = 0
    sent: dict[str, Any] | None = None
    disclaimer: str = DISCLAIMER


@dataclass
class _Tally:
    calls: int = 0
    tin: int = 0
    tout: int = 0
    extra: dict[str, Any] = field(default_factory=dict)


def generate(
    e: ev.Evidence,
    s: Settings,
    budget: Budget,
    *,
    api_key: str,
    register: Path = REGISTER,
    transport: Transport = https_transport,
    sleep: Callable[[float], None] = time.sleep,
) -> Result:
    """One explanation. Never raises for a provider or output fault: the failure is the result."""
    check_settings(s)
    if e.message is not None:  # AG-08: no evidence, no call
        return Result("no_evidence", message=e.message, settings=s)
    if not provider_recorded(register):
        raise GenerationRefused("no register entry for the provider: nothing is sent (AG-18)")
    if not api_key:
        raise GenerationRefused("no provider key is set")
    version, system = prompt()
    user, sent = build_input(e)
    body = payload(system, user, s)
    est_in = estimate_tokens(system + user)
    t = _Tally()

    def result(status: str, reason: str | None = None, out: Output | None = None) -> Result:
        cost = (t.tin * budget.input_per_million + t.tout * budget.output_per_million) / 1e6
        return Result(status, reason, out, None, version, s, t.tin, t.tout, cost, t.calls, sent)

    for _ in range(2):  # AG-10: the output is retried once
        if not budget.allows(est_in, s.max_output_tokens):
            return result("failed", BUDGET_REACHED)  # AG-20: no call is made
        try:
            t.calls += 1
            data = _call(transport, api_key, s, body, sleep)
            raw, tin, tout = _text_and_usage(data)
            t.tin, t.tout = t.tin + tin, t.tout + tout
            budget.spent_usd += (
                tin * budget.input_per_million + tout * budget.output_per_million
            ) / 1e6
            return result("ok", None, parse(raw, sent))
        except ProviderError as exc:
            return result("failed", f"provider error: {exc}")
        except Invalid as exc:
            last = str(exc)
    return result("failed", last)
