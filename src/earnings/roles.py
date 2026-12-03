"""Who speaks in a call: management, analyst or operator (Data TX-06; Product FR-15;
Feature Engineering FE-04, FE-15, FE-17; decision C-73).

Where the transcript source lists a call's executives and analysts, a speaker on exactly one list
takes that role. Otherwise the role comes from how the person takes part in the call. On the half of
the listed calls the rule was not designed on (658 calls to 2021), the second part alone gave the
listed role to 98.66% of turns, against 94.84% for the rule before it
(`audits/evidence/speaker-rule/`). Its accuracy on calls without lists is not measured.
"""

import collections
import re
from typing import Any

ROLE_RULE_VERSION = "2"
EXECUTIVE_LISTS = frozenset(
    {"executives", "company representatives", "company participants", "corporate participants"}
)
ANALYST_LISTS = frozenset({"analysts"})
_NOT_NAMES = {"jr", "sr", "ii", "iii", "iv", "phd", "md", "dr", "mr", "ms"}
# a person whose own statements were a prepared speech: long, and without a question
SPEECH_WORDS = 100
MANY_BLOCKS = 4  # the share of blocks is read only in a call with at least this many


def plain(s: str) -> str:
    """Lower-case words with one space between them, and one at each end."""
    return " " + " ".join(re.sub(r"[^a-z0-9]+", " ", s.lower()).split()) + " "


def person(speaker: str) -> str:
    """The name part of a speaker label, without a title or firm after a dash."""
    return re.sub(r"\s+", " ", re.split(r"\s+[-–—]\s+", speaker)[0]).strip().lower()


def _name_parts(name: str) -> list[str]:
    return [w for w in plain(name).split() if w not in _NOT_NAMES]


def _surname(name: str) -> str | None:
    parts = _name_parts(name)
    return parts[-1] if parts and len(parts[-1]) > 2 else None


def _is_operator(speaker: str) -> bool:
    from earnings.transcripts import is_operator

    return is_operator(speaker)


def _is_list(speaker: str) -> bool:
    from earnings.transcripts import is_participant_list

    return is_participant_list(speaker)


# ---- the source's own lists ----------------------------------------------------------------------


def source_lists(turns: list[dict[str, str]]) -> tuple[str, str]:
    """(executive list text, analyst list text); empty where the call has none."""

    def joined(kinds: frozenset[str]) -> str:
        return " ".join(plain(t["text"]) for t in turns if t["speaker"].strip().lower() in kinds)

    return joined(EXECUTIVE_LISTS), joined(ANALYST_LISTS)


def listed(speaker: str, executives: str, analysts: str) -> str | None:
    """The role of the one list the speaker is on; None if on neither or both. The whole name
    must appear, or the surname just after a first name or initial."""
    parts = _name_parts(person(speaker))
    if len(parts) < 2:
        return None
    first, last = parts[0], parts[-1]

    def on(entries: str) -> bool:
        if f" {' '.join(parts)} " in entries:
            return True
        return re.search(rf" {first[0]}[a-z]* (?:[a-z]+ )?{last} ", entries) is not None

    a, b = on(executives), on(analysts)
    return "management" if a and not b else "analyst" if b and not a else None


# ---- how a person takes part ---------------------------------------------------------------------


def blocks_after(turns: list[dict[str, str]], boundary: int) -> list[list[int]]:
    """The runs of speaking turns between operator turns, from the start of the questions."""
    blocks: list[list[int]] = []
    current: list[int] = []
    for i in range(boundary, len(turns)):
        if _is_operator(turns[i]["speaker"]):
            if current:
                blocks.append(current)
            current = []
        elif not _is_list(turns[i]["speaker"]):
            current.append(i)
    return [*blocks, current] if current else blocks


def prepared_speakers(turns: list[dict[str, str]], boundary: int | None) -> set[str]:
    """The people who gave a prepared speech before the questions: carried to the company's later
    calls as a sign that they are management."""
    return {
        person(t["speaker"])
        for t in turns[: boundary or 0]
        if not _is_operator(t["speaker"]) and not _is_list(t["speaker"])
        and "?" not in t["text"] and len(t["text"].split()) >= SPEECH_WORDS
    }  # fmt: skip


def _by_participation(
    turns: list[dict[str, str]], boundary: int, earlier: frozenset[str]
) -> list[str]:
    before = {
        person(t["speaker"]) for t in turns[:boundary]
        if not _is_operator(t["speaker"]) and not _is_list(t["speaker"])
    }  # fmt: skip
    operator_said = " ".join(
        plain(t["text"]) for t in turns[boundary:] if _is_operator(t["speaker"])
    )
    blocks = blocks_after(turns, boundary)
    in_blocks: collections.Counter[str] = collections.Counter()
    opened: collections.Counter[str] = collections.Counter()
    asked: collections.Counter[str] = collections.Counter()
    said: collections.Counter[str] = collections.Counter()
    for block in blocks:
        seen: set[str] = set()
        for place, i in enumerate(block):
            name = person(turns[i]["speaker"])
            said[name] += 1
            asked[name] += "?" in turns[i]["text"]
            if name not in seen:
                in_blocks[name] += 1
                seen.add(name)
            if place == 0:
                opened[name] += 1

    def introduced(name: str) -> bool:
        surname = _surname(name)
        return bool(surname) and re.search(rf"\b{surname}\b", operator_said) is not None

    def decide(i: int, name: str) -> str:
        if i < boundary or name in before:
            return "management"
        if introduced(name):
            return "analyst"
        if len(blocks) >= MANY_BLOCKS:
            if in_blocks[name] >= max(3, 0.25 * len(blocks)):
                return "management"  # answers across the call
            if opened[name] >= 0.5 * in_blocks[name]:
                return "analyst"  # usually opens a block
        share = asked[name] / said[name] if said[name] else 1
        if share < 0.25 and said[name] >= 2:
            return "management"
        return "management" if name in earlier else "analyst"

    return [
        "operator" if _is_operator(t["speaker"]) else decide(i, person(t["speaker"]))
        for i, t in enumerate(turns)
    ]


def label_turns(
    turns: list[dict[str, str]], boundary: int | None, earlier: frozenset[str] = frozenset()
) -> list[dict[str, Any]]:
    """Each turn with its section and role. `earlier` holds the people who gave prepared speeches
    on the company's earlier calls (never later ones). Without a start of the questions, roles
    other than the operator's are unknown unless the source states them (TX-06)."""
    if boundary is None:
        roles = ["operator" if _is_operator(t["speaker"]) else "unknown" for t in turns]
    else:
        roles = _by_participation(turns, boundary, earlier)
    executives, analysts = source_lists(turns)
    both = bool(executives) and bool(analysts)
    out = []
    known: dict[str, str | None] = {}
    for i, (turn, role) in enumerate(zip(turns, roles, strict=True)):
        speaker = turn["speaker"]
        low = speaker.lower()
        if role != "operator":
            if "analyst" in low:
                role = "analyst"
            elif "executive" in low:
                role = "management"
            elif both and not _is_list(speaker):
                if speaker not in known:
                    known[speaker] = listed(speaker, executives, analysts)
                role = known[speaker] or role
        section = "qa" if boundary is not None and i >= boundary else "prepared"
        out.append({**turn, "section": section, "role": role})
    return out
