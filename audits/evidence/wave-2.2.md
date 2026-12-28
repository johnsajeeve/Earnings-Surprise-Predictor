# Wave 2.2: linguistic features (28 November 2026)

Status: **PARTIAL**. Built and tested. Counted on the calls scored so far; the rest are counted after the full scoring run ends. Started although the Phase 1 gate is not met (C-67). Not audited by a fresh agent. No model uses any of it.

## What was built

`src/earnings/linguistic.py` (counts per sentence, features per call, sentiment surprise at T0), migration 0013 (`hedge_count`, `negation_count`, `word_count`, `forward_guidance`), tests in `tests/test_linguistic.py` and `tests/test_sentence_models.py`. Approved as the task brief words it (C-69). Features are returned by functions; the feature table is Wave 2.4.

## Word list

Loughran and McDonald master dictionary 1993-2025, downloaded 28 November 2026 into the data volume (not committed; C-69, FE-10 reworded). SHA-256 `e2d1328682bab7d2187684fb9f5420bb730401c9eefc00daf835edd203f4859d`, pinned in the code. 297 uncertainty words. It holds inflected forms (`believe`, `believes`, `believed`), so matching is on the lower-cased token. `believe`, the proposal's example, is on it.

## Readings where the requirement words leave room

John confirmed 1 to 3 (C-70). **Reading 4 was not put to him** (corrected 29 November after the third audit; asked in D-54).

**Third audit, 29 November: FAIL** (`independent-audit-third-2026-11-29.md`). FE-04 and FE-15 to FE-17 are PARTIAL, whatever the table below says about their synthetic tests.

1. A fiscal year counts as later only if it is a later year than the call's. "Fiscal 2020" in a fiscal 2020 call is not counted. On scored calls up to 2021 (236,725 sentences that count): 3,795 flagged, 3,401 by a phrase, 394 only by a later quarter or year; 307 unflagged sentences name the call's own fiscal year.
2. "Analyst question sentences" (FE-17) are the analyst sentences ending in a question mark, the ones FE-15 counts. Other analyst sentences are not in the delta.
3. "Q&A-only sentiment" (FE-16) is net sentiment (positive minus negative), as the other sentiment features use.
4. A quarter written with a two-digit year ("Q3 FY20") is read by the year pattern, as the approved patterns word it, so it counts only if 2020 is a later year than the call's.

## On real calls

`python -m earnings.linguistic count`: 524 calls, 249,638 sentences, no failure; a second run wrote only the calls scored in the meantime. A separate recount of 3,758 sentences from 8 random calls, one sentence at a time with the full spaCy pipeline: no difference in words, hedges or negations. Over the counted sentences that count for features: hedge words 0.85% of words, negations 0.55%, forward guidance 1.59% of sentences; no count above its word count.

Features computed for all 524: unavailable for segmentation on 7 calls; delta unavailable for no analyst questions on 4 and no management answers on 1; one call with no counted sentence (the PepsiCo call with no speech). No value outside 0 to 1 where it is a share.

## Planted faults

29 faults in the new feature code, the two database functions, the speech rule and the label's filing fields. First run: 27 caught; two in the database functions passed (another company's filing, and a reported value joining two derived ones). After a test for both: 29 caught.

## Checks

| Check | Result |
|---|---|
| FE-08-AC1, AC2; FE-10-AC1; FE-11-AC1; FE-12-AC1; FE-14-AC1; FE-15-AC1; FE-16-AC1; FE-17-AC1, AC2; FE-18-AC1; FR-17-AC1, AC2; FR-18-AC1, AC2; FE-02-AC1; FE-04-AC1 | PASS on synthetic text |
| FE-13-AC1 | PASS with the real spaCy parser |
| FE-10-AC2 | NOT TESTED: the feature-set version is Wave 2.4 |
| FR-18-AC3 | NOT TESTED: the "Limited history" label belongs to predictions |

## Not met

- The T1 form of sentiment surprise (the event's own call against the four before it) has the calculation but no reader of its own yet.
- FE-26 planted-future tests exist for sentiment surprise, the only feature here that reads other calls.

## After C-70 (29 November 2026)

- Column `linguistic_version` (migration 0015) holds the negation rule, the guidance rule and the word list of each count. The database refuses a newly written count without it. FE-13 is met. Rows counted under other rules are counted again, and are never read as current.
- **Bug found and fixed (introduced by this wave):** when a changed transcript was scored again, its rows kept the counts of the old text. Scoring now clears the counts of an overwritten row. No real row was affected: no stored transcript had been rescored.
