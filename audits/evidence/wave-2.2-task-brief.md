# Wave 2.2 task brief: linguistic features (28 November 2026)

For John, before any build work (drift control 2). **Nothing in this wave is built.**

## Entry

Wave 2.1 is PARTIAL: scoring of all calls was still running on 28 November. The code here can be built and tested on synthetic text before it ends; the real-data figures need the finished run. The Phase 1 gate is still not met (see the Wave 2.1 brief). No model is trained on any of this.

## Requirements and checks served

FE-08-AC1, AC2; FE-10-AC1, AC2; FE-11-AC1; FE-12-AC1; FE-13-AC1; FE-14-AC1; FE-15-AC1; FE-16-AC1; FE-17-AC1, AC2; FE-18-AC1; FR-17-AC1, AC2; FR-18-AC1 to AC3; and the two left from Wave 2.1, FE-02-AC1 and FE-04-AC1. FE-26 (a planted later call changes nothing) for each feature. No value of these is pending in `pending_values.md`. FE-10-AC2 and FR-18-AC3 need things from later steps (the feature-set version, the prediction label) and will be PARTIAL.

## The lists approved for you under delegation (C-55), shown now (C-66)

**Negation (FE-13).** A token counts once if spaCy's dependency parser labels it `neg`, or if it is one of: `no`, `none`, `neither`, `nor`, `without`, `cannot`. Call frequency is the count divided by the word count.

**Forward guidance (FE-14).** A sentence is flagged if it contains one of: `next quarter`, `coming quarter`, `upcoming quarter`, `next fiscal year`, `next year`, `second half`, `rest of the year`, `remainder of the year`; or a quarter or fiscal-year reference later than the call's own fiscal period.

**What counts as such a reference (new: D-34 asked for the exact list before code).** Matched without regard to case: `Q1` to `Q4`, or `first` to `fourth quarter`, each followed (optionally after `of`, `fiscal` or `FY`) by a four-digit year; and `fiscal`, `fiscal year` or `FY` followed by a two-digit or four-digit year. A reference without a year (for example "the third quarter") is not counted, because whether it is later cannot be told from the words. The call's own period is the fiscal year and quarter of its event.

**Hedge words (FE-10).** The Loughran and McDonald uncertainty list (C-14). Not downloaded yet.

## What the lists do on real calls

150 calls drawn at random (seed 34) from calls up to 31 December 2021, so the later years inform nothing; 68,597 sentences that count. Measured with a throwaway script, not with feature code.

| Phrase | Sentences |
|---|---|
| second half | 498 |
| next year | 368 |
| next quarter | 62 |
| rest of the year | 57 |
| remainder of the year | 50 |
| next fiscal year | 5 |
| upcoming quarter | 2 |
| coming quarter | 1 |
| any of the eight | 1,030 (1.50%) |

The year-reference part was not measured. 20 or so examples are in `audits/evidence/wave-2.2/d34_examples.md` (this machine only). Seen in a first look:
- **It counts things that are not guidance:** farewells ("we'll talk to you again next quarter") and analysts' questions that name next year.
- **"second half" can be past.** 45 of the 498 name "last year" or a year; I have not sorted past from future.
- **It misses guidance** said in other words ("we expect", "our outlook"). The requirement and the proposal define the ratio by mention of future periods, not by tone.
- **`cannot` in the negation list does nothing:** spaCy splits it into "can" and "not", and "not" is already counted through its label. Harmless. The parser also labels a few odd words `neg` (about 5 of 6,860 hits).

**My recommendation:** keep both lists as approved, and state these limits wherever the feature is reported. Changing them after seeing examples, with no labelled set to measure a change, would be tuning by eye.

## A conflict to settle: the word list (FE-10 against FE-11 and the licence)

FE-10 says the list file is **stored in the repository**. The authors' page (read 28 November 2026, https://sraf.nd.edu/loughranmcdonald-master-dictionary/) says "The dictionary/sentiment lists are free for use in academic research" and to contact them for commercial licences. It says **nothing about redistributing** the file, and this repository is public. **Recommendation:** keep the file in the data volume, never committed; commit its source, version, retrieval date and SHA-256; and reword that sentence of FE-10 to match (your approval needed). The page offers the file through Google Drive; the version shown covers 1993 to 2025. Whether the list holds inflected forms, which decides token or lemma matching (FE-10), and whether "believe" is on it, are checked after download.

## Files to change

Migration 0013 adding `hedge_count`, `negation_count`, `word_count` (in Product Section 11) and `forward_guidance` to `transcript_sentence` (**a schema change: needs your yes**; the last column is the one Section 11 says is added when D-34 settles); `src/earnings/linguistic.py` (counts per sentence, call features); a loader for the word list; the register row; synthetic tests; evidence `wave-2.2.md`. Counting reads each stored sentence and updates its row; nothing is scored again. Splitting all calls took about 17 minutes, and counting should be of that order (estimate).

## Out of scope

The feature table, registry and versions (Wave 2.4), tabular features (Wave 2.3), any model, and any change to the lists above.

## What I need from you

1. The lists as above, including the year-reference patterns: yes, or changes.
2. The word list: download it to the data volume only, and reword FE-10: yes or no.
3. The four new columns: yes or no.
4. Before Wave 2.3, D-52 (a).
