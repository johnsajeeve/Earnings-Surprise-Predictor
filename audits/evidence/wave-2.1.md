# Wave 2.1: sentences and FinBERT (27 November 2026)

Status: **PARTIAL**. Built and tested; scoring of the full set is a long run that had not finished when this was written. Started although the Phase 1 gate is not met (C-67); no model may be trained on this output until it is settled. Not audited by a fresh agent.

## What was built

`src/earnings/sentences.py`, `src/earnings/finbert.py`, migration 0012 (`transcript_sentence`), the task `earnings.score_transcript`, and a separate worker image (DP-03). The API image stayed at 857 MB; the worker image is 2.62 GB.

## Packages and model (C-67)

spaCy 3.8.18, en_core_web_sm 3.8.0 (installed from the release file, hash checked), torch 2.15.0+cpu from the PyTorch CPU index, transformers 5.24.1. A load test on a clean Python 3.12.16 image passed before they were pinned. Adding them changed no version in `requirements.lock`. `pip-audit` on the worker lock (torch checked as 2.15.0): no known vulnerabilities. ProsusAI/finbert revision `0bc2ac10dda6929bcb1f77ccc43c7ec5c424f031`, safetensors weights only, file hashes pinned in the code, kept in the data volume.

## Splitting all stored calls (no scoring), 3,394 kept transcripts

| Measure | Value |
|---|---|
| Sentences / counted for text features | 1,675,517 / 1,565,269 |
| Sentences not found in the cleaned text by exact match (FE-03) | 0 |
| Median sentences a call | 494 |
| Operator sentences left out | 100,430 |
| Safe-harbour sentences left out | 9,818 |
| Calls the rule matched / did not match | 2,957 / 437 |
| Unmatched calls that say "forward looking" without a hyphen | 30 |
| Calls matched in more than one turn | 28 |
| Sentences left out per matched call: 10th, 50th, 90th, 99th percentile, maximum | 1, 3, 5, 8, 141 |
| Participant-list sentences ("Executives", "Analysts" entries) still counted | 5,441 |

**Over-removal.** Four calls lose 141, 91, 76 and 52 sentences (AEP 2013-02-15, CAT 2015-04-23, CAT 2015-07-23, AEP 2016-11-01). One speaker gives the notice and then talks on in the same turn, and a later ordinary use of "forward-looking" or "actual results" stretches the passage. No other call loses more than 15. The approved rule was not changed (D-51).

The 20 examples John asked to see are in `audits/evidence/wave-2.1/safe_harbour_examples.md` (kept on this machine: transcript text). No verdicts yet.

## First scored calls (real data)

10 calls, 4,246 sentences, 116.0 s: **36.6 sentences a second**, splitting included (FE-09). Hardware: Intel Core Ultra 7 256V, 6 logical CPUs, 9.7 GB for WSL. Projection for the 100-company set (1,675,517 sentences): about 12.7 hours. A corpus of all index members would be about five times this set, about 64 hours (a scaling, not a measurement). The 10 are the oldest calls, so the rate over the whole run may differ.

A rerun of the same 10 calls with a scorer that raises if called: nothing scored, nothing updated, table hash unchanged (FE-29). Truncated sentences: 0 of 4,246. Rows not found in cleaned text: 0. Largest distance of the three scores from summing to 1: 1.3e-07.

## Checks

| Check | Status |
|---|---|
| FE-01-AC1, AC2; FE-03-AC1 | PASS on synthetic text with the real spaCy model; FE-03 also holds on all real calls above |
| FE-02 | PARTIAL: rule built as approved and tested. FE-02-AC1 compares hedge counts, which arrive in Wave 2.2. Over-removal above; examples not yet reviewed |
| FE-04 | PARTIAL: unknown roles are stored and means still computed. FE-04-AC1 also needs the Q&A delta (Wave 2.2) |
| FE-05-AC1, AC2 | PASS |
| FE-06-AC1 | PASS with the real tokenizer (local run; skipped in CI, which has no weights) |
| FE-06-AC2 | NOT TESTED: the feature report is FE-31, a later wave. The share is stored per row |
| FE-07-AC1; FR-16-AC1, AC2 | PASS on synthetic data |
| FE-29-AC1 | NOT TESTED (corrected 28 November): the requirement is about feature rows, which do not exist yet. Sentence rows are tested under FE-29 |
| FE-09-AC1 | PASS: the record above |

## Limits and differences from the brief

- The worker role may not delete rows (DB-02), and I did not widen that. Changed sentences are scored again and overwritten. If a changed transcript has fewer sentences, scoring stops with an error and the old rows stay.
- The spaCy and rule versions are recorded in the run output and here, not per row. FE-01 places them in the feature-set version (FE-28, a later wave).
- The columns added to Product Section 11's TranscriptSentence were listed in the task brief, but my chat summary asked only about packages and the rule. Section 11 is not edited; John is asked to confirm the columns (D-51).

## After John's four approvals (C-68, 27 November 2026)

- Safe-harbour rule version 2 (a closing phrase counts within 12 sentences of the opening one). Lists of who is on the call no longer count. The table of splitting figures above was measured with version 1; the version 2 figures are in the audit section below.
- Calls already scored with version 1 were re-marked with `python -m earnings.finbert remark`: 92 calls, 358 marks updated, nothing rescored. Full scoring was restarted with version 2.
- The secret scan ignores the two false positives. Product Section 11 lists the confirmed columns.
- The 20 example calls were drawn with version 1. Of the rule's matches, version 2 changes only calls that lost more than 13 sentences.

## Wave gate and self-audit, 27 and 28 November 2026

By Claude. **Not an independent audit.** The gate is the 14 checks of `audits/implementation_audit.md` Section 2.

### Gate

| # | Check | Result |
|---|---|---|
| 1 | Stack from clean | PASS. A fresh clone of 1878329 with `.env.example`, as its own Compose project on other ports (so John's `.env` and data were not touched), built and became healthy. 27 Nov |
| 2 | Tests as CI runs them | On that clone: tests job 269 passed, 511 skipped, 4 expected failures, 0 failed; worker step 2 passed, 2 skipped (no weights); whole repository 293, 486, 5, 0. Skips are NOT TESTED. After the audit fixes (28 Nov, whole repository): 297 passed, 477 skipped, 5 expected failures, 0 failed |
| 3 | Regression | Compared test by test with 332f86a, the last commit before the wave (the first baseline kept no test names): of 278 tests that passed, one did not, the check that the test list is current, which passes after regeneration |
| 4 | ruff, format, mypy | PASS |
| 5 to 9 | Documents, generated files, matrix, references, commits, plan coverage | PASS; regeneration changed nothing on the clean clone |
| 10 | Requirement results | Table above, and `audits/requirements_traceability.md` |
| 11 | Coverage (EQ-09) | **First run FAILED the floor for finbert.py: 62%.** After new tests: finbert.py 98%, sentences.py 91%, all source 87%. CI makes no coverage report, so EQ-09 stays PARTIAL |
| 12 | Run twice | `earnings.score_transcript` by test; on real rows nothing was scored again and the rows were unchanged |
| 13 | Drift | Below |
| 14 | Hours and checks | Hours were not recorded. Ten acceptance checks went from placeholder to a real test (FE-01-AC1, AC2, FE-03-AC1, FE-05-AC1, AC2, FE-06-AC1, FE-07-AC1, FE-09-AC1, FR-16-AC1, AC2) |

### Checks of the stored data, independent of the scoring code (28 Nov)

On the 230 calls scored by then (109,872 sentences): no violation of positions, section, exact match in the cleaned text and its section, operator or name-list sentences counted, answers left out without a reason, safe-harbour runs over 13, scores summing to 1, or call means against a separate calculation. 25 calls split again: identical. 400 sentences scored one at a time with plain Transformers calls: largest difference 8.3e-07, no wrong cut flag, no sentence cut.

### Planted faults

17 faults in the two new modules. First run: 16 caught, one passed (a rescored sentence keeping its old positive score). After the test was strengthened: 17 caught.

### Found by this audit

1. finbert.py below the coverage floor, including no test of the download check. Fixed.
2. One planted fault passed. Fixed.
3. Ten placeholders said "not implemented" for checks that had real tests. Removed. FE-02-AC1, FE-04-AC1 and FE-06-AC2 keep theirs with the real reason.
4. A killed run stays `running` in `ingestion_run` (DR-41). Not fixed.
5. FE-02's text still says its rule is pending D-36, although the rule is now decided (C-67, C-68). Requirement text is not changed without John.
6. The full scoring run was stopped by a restart on 28 November (and had stood still for much of the night). It was started again and continued from the stored calls. Speed after the restart is about 20 sentences a second, against 36.6 in the trial, so about 20 hours remained at 14:25 UTC (estimate).

Not done: an independent audit of the wave; John's verdicts on the 20 examples; the Phase 2 gate.
