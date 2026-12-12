# Third independent audit, commit 4bec424, 29 November 2026: **FAIL**

A fresh agent that did not build the project audited the data and feature work on its own clone and its own copy of the database. The sections after the line are its report as returned, unchanged (it could not write a file itself, so its final message is the report; its scripts stayed in a temporary folder). The two sections before the line are by Claude.

## What Claude checked afterwards, with separate queries (29 November)

| Finding | Claude's result |
|---|---|
| F1 managers stored as analysts | **Confirmed, size approximate.** By a different test (a person's usual role at the same company): 103 people who are usually management are stored as analysts in 173 calls |
| F2 questions stored as prepared remarks | **Confirmed.** 30 calls by a narrower search; separately, 171 people who are usually analysts are stored as management in 144 calls. Call 9844's first exchange is stored as prepared remarks |
| F3 disclaimer text counted | **Confirmed** with a narrower pattern: 153 sentences in 113 of 2,419 counted calls; worst inflation of the uncertainty score 474%, as the audit says |
| F4 forward years with apostrophes | **Confirmed.** On calls to 2021: 898 sentences in 191 calls, plus 35 later quarters with two-digit years |
| F5 events outside index membership | **Confirmed exactly:** 124 of 2,792 (20 companies); 107 of them in 2015 to 2021 |
| F6 no freeze gate | **Confirmed:** IG-19 asks for it and no code has it |
| F7 linked filing may not be the first release | **Partly.** For the 8 named events an earlier Item 2.02 filing exists inside the linking window; in one (ANSS 2020) the linked filing came after the call began. Which filing is the earnings release needs the filings to be read. Not established |
| F8 DB-09 test scans nothing | **Confirmed. Test fixed** on 29 November: it scans the listed feature modules, and a planted direct read fails it |
| F9 five planted faults survive | **Tests added** for all of them; each of the five is now caught |
| F11 surprise window | **Confirmed exactly:** 83 windows over 460 days, longest 2,100 |
| F12 to F15, other findings | Not re-checked, except by reading: F13's point that unknown roles occur only when segmentation fails is how the code works |
| FE-14 approval record | **Confirmed, my error.** Decision C-70 covers three questions. Reading 4 of `wave-2.2.md` (two-digit quarter years) was never put to John, and that file said all four were confirmed |

## What this changes

Where the independent result is lower than mine, the lower one now stands in `requirements_traceability.md` (implementation audit Section 4). In particular FE-04, FE-15, FE-16 and FE-17, which I had marked PASS, are PARTIAL, and FE-02 is FAIL. **No model may be trained on this data or these features.**

---

# Third independent audit: commit 4bec424 and the 29 November snapshot

**Delivery note:** `report.md` was NOT written. The Write tool refused it ("Subagents should return findings as text, not write report files"), and I did not work around that. This message is the full report. My scripts and logs are in `/tmp/claude-1000/-mnt-c-Users-johns-Earnings-Surprise-Predictor/57bd33fe-954b-44e6-aca4-172b36b178a3/scratchpad/audit3/work/`. A few of those logs and JSON files hold short transcript fragments, so keep them private.

## 1. Verdict: FAIL
Several mandatory requirements in scope are FAIL, PARTIAL or UNVERIFIED.

The core calculations held up where I recomputed them. The failures are in their inputs (speaker roles, Q&A start, boilerplate, forward-year patterns), in stated rules that are not built, and in tests that miss faults. I found no leak in how the stored labels are calculated. There are no stored feature vectors, so feature leakage could only be judged on the functions.

## 2. What I ran

| Command | Exit | Result |
|---|---|---|
| pytest, API image, as CI | 0 | 303 passed, 482 skipped, 4 xfail |
| pytest, whole repository, branch coverage | 0 | 329 passed, **455 skipped**, 5 xfail |
| Model tests, worker image, as CI | 0 | 3 passed, 3 skipped |
| Same, owner's data volume read-only | 0 | 6 passed |
| ruff check, format check, mypy | 0 | clean |
| check_pins, the document and reference checks, git diff on audits | 0 | all pass |

gitleaks and pip-audit were not run. My stack was `-p audit3`: db and redis with `up`, then migrate, then an API and a worker without `-B` through `run`. Data work used my own restore. I removed that stack with `down -v`; the audit3 images remain. I ran no docker compose or exec command against your project and wrote nothing to its volume.

**Snapshot:** 3,394 events, 3,228 labelled (3,167 also included), and 1,229,268 sentence rows for 2,482 calls. 912 calls were unscored and 63 uncounted. The scoring job was still running, so those gaps are not findings.

## 3. Verified correct
- **Labels** (`sue.py`, quarters paired by calendar, not the project's chain walk): 3,223 values match.
  - 5 labels only the project has are PepsiCo (63104, 63108, 63115, 63128, 63132), where my spacing fails on 12/16-week quarters. I inspected three quarter series; the year-apart pairing is right.
  - 11 that only I computed are its "share basis unknown" withholdings, a rule I did not reimplement.
  - No labelled event has an information date on or after the announcement.
- **EPS:** all 14,732 direct quarterly rows are in the raw SEC payloads, with 0 first-filed disagreements over 5,559 raw periods. Of 768 derived quarters checked, 5 differ from unadjusted year-minus-nine-months; I did not check those for splits. 22 could not be checked this way.
- **Reproducibility:** reparsing added 0 rows. Rebuilding events changed 0 events and gave the same hash. Transcripts, sentences and prices were not rebuilt.
- **Filings and calendar:** all linked accessions are that company's Item 2.02 8-Ks, with matching time and New York date. The calendar agrees with price sessions 2013-2024, and TX-02 exclusions agree with an independent session count.
- **Cleaning:** all 3,394 raw hashes and payloads match, and words are unchanged.
- **Sentences:** all rows are exact substrings, in order, with no turn text lost. Roles and sections equal the turns', and no operator or listed participant-list row counts. Stored marks equal my implementation of safe-harbour rule v2 (0 differences).
- **FinBERT:** 1,500 random plus the 40 longest sentences, scored one at a time: largest difference 1.1e-6 and truncation flags correct (longest 373 tokens). Model and word-list hashes match the pins.
- **Counts and features:** 31,161 sentences (60 calls) showed 0 count differences, and 532 feature values matched. 485 T0 surprise values matched. This used the same spaCy model, so it does not test parsing quality.
- **Own call:** none of 2,653 parsable welcome phrases named another company (7 flags were period titles or a renamed company). 652 openings had no parsable phrase, so this is not full proof. 93 calls lack my crude name token (mostly AT&T, ICE, AMD and HII short names). Source fiscal labels fit the linked quarter end for all but one event (transcript 12974).

## 4. Findings, most severe first

**F1. Company managers are stored as analysts** (TX-06, FR-15, FE-15, FE-17).
- **Test** (`roles2.py`): someone labelled analyst who, in another call of the same company, gives a 300+ word turn with no question mark before the second operator turn.
- **Evidence:** 652 speaker-calls in 545 calls, about 539k of about 5.98M "analyst" words. They include segment heads and CFOs at RCL, CFG, DHR, KEYS, A and TRGP, and PepsiCo's CFO in 8 calls.
- **Accuracy:** the count is approximate. At least one name (DLR, 23 speaker-calls) looks like an analyst who later joined the company, and the test misses managers who never give long opening remarks.
- **Cause:** the approved C-48 rule (anyone first speaking after the boundary is an analyst). Its error was not measured as far as I found.
- **Effect on 430 scored calls** (includes the DLR name): 21,375 answer sentences are on the analyst side. `question_count` changes in 139 calls (298 extra questions, up to 14 per call). `qa_sentiment_delta` moves by a median of 0.016, 0.057 at the 90th percentile and 0.44 at most; 63 of 429 move more than 0.05.

**F2. Q&A is stored as prepared remarks** (IG-18, FR-15, FE-15 to FE-17).
- **Evidence:** at least 38 calls (PEP 17, AEP 5, PKG 3, CAT 3, SLB 3, SBAC 2, others), 566 turns, 38,215 words. In each, an operator introduces a questioner inside "prepared" and a question follows.
- **Examples:**
  - 10808: the first analyst is stored as management in prepared remarks.
  - 9844: the whole first exchange is "prepared".
  - 9854: 68 turns.
  - 10930: about 6,000 words.
- **Cause:** the rule needs "question" or "[Operator Instructions]", so it passes over hand-overs that mention only the caller's line.
- **Effect:** these calls are not flagged, and Q&A features start late. This is a lower bound; the 95% target still needs the 50 hand labels.

**F3. Safe-harbour boilerplate counts in text features** (FE-02, FR-17).
- **Evidence** (disclaimer-wording search): 484 analytic prepared sentences in 352 of 2,482 calls. 304 calls had nothing excluded, and 154 of those contain such a sentence; 198 other calls leak despite an excluded passage. 22 calls have a leaked sentence writing "forward looking" without the hyphen the opening pattern needs.
- **Example sentence_ids:** 470317, 142505, 554698, 684465, 338626. I read only a sample, so a few matches may not be disclaimers.
- **Effect:** removing them changes `uncertainty_score` in 283 calls. In 102 it is inflated by more than 5%, at worst +474%.
- The stored marks follow rule v2 exactly; the rule does not meet FE-02. FE-02-AC1 tests one hand-made passage. Over-exclusion is negligible (1 of 6,933).

**F4. The forward-guidance flag misses common year forms** (FE-14, FR-24).
- **Apostrophe years:** 842 counted analytic sentences in 185 calls write a later year as `FY '20` or `fiscal '18` and are not flagged. PH 141 (against 679 flagged), FDX 136, ADBE 93, NTAP 91, A 68.
- **Two-digit quarter years:** about 80 more, possibly overlapping, name a later quarter this way (34 companies by my script's count).
- **Same-year later quarter:** `Q4 FY20` said in Q2 FY20 cannot match.
- **Examples:** 450867, 559130, 788093, 489702.
- **Effect:** the ratio depends on company house style.

**F5. Index membership is not applied** (GATE-3, SSOT Section 4). Of 2,792 labelled, included events from 2015-2024, **124 (20 companies) fall on dates when the company was not a member** according to the stored table. `earnings_event` has no membership flag. Training on these rows would include companies before they joined or after they left.

**F6. No threshold-freeze gate** (IG-19). The label stage must refuse validation and test years without a freeze record. No such check is in `src`. Labels are stored for 2022 (312), 2023 (313) and 2024 (310). IG-19-AC2 is a skipped placeholder. Nothing now stops test-period labels informing threshold choice.

**F7. Suspected lookahead: the linked 8-K may not be the first release** (FR-02, GATE-2, IG-14). The code takes the Item 2.02 filing nearest the call by filing date. 47 events have another within 4 days; in 11 the other is earlier or closer. All of these are included and labelled:
- **64431 (ANSS):** an earlier filing was accepted 2020-02-26 21:10 UTC. The linked one is 02-27 19:28, after the 13:30 call, so the announcement date is a day later and the cutoff is the call time.
- **62745 (IBM):** an earlier filing on 2016-01-19 21:10; linked 01-20 13:37.
- **62610 (EFX):** an earlier filing on 2021-02-10 22:09; linked one 4.4 hours later.

**Not established:** I did not read filing contents, so I do not know which earlier filings are the earnings release; some look like other matters. A person needs to check all 11. Seven calls also predate their linked filing (allowed by C-17); if a press release preceded the 8-K, those cutoffs are after the release.

**F8. The DB-09-AC2 test cannot catch the feature code** (`tests/test_storage_rules.py:150`).
- It scans only `src/earnings/features/`, which does not exist: zero files.
- I planted `SELECT * FROM eps_history` as a string in `linguistic.py`; the selected suite passed.
- It still carries the DB-09-AC2 marker.

**F9. Planted faults:** 31 faults on a copy, against 13 test files (baseline 153 passed, 57 skipped, 1 xfail). 26 were caught and **5 survived**:
1. **Own-call check disabled in `load_transcripts`** (`prepared = list(prepared)`). The DR-37 wrong-company fix has helper tests, but none shows the loader uses it.
2. **Counting ignores the call's fiscal period.** All quarter and year references would silently stop counting.
3. **T0 surprise mixes model revisions,** although FR-16 requires old scores to be kept.
4. T0 surprise ignores transcript status (no non-kept rows in the snapshot today).
5. The direct versioned-table read in F8.

Caught faults included cutoff-day calls, population standard deviation, non-analytic rows, trajectory split, label order, future filings and splits, release linking, and cutoff and snapshot day.

**F10. Leakage tests are incomplete** (IG-20, VL-02, FE-26). VL-02 replay does not exist and both its checks are skipped. FE-26-AC1 is skipped and there is no feature registry. Of the cross-call features, only surprise has a planted-later-record test.

**F11. "Trailing four quarters" is not enforced** (FR-18, FE-18). The function takes the latest five kept calls whatever their dates.
- 2,745 usable events have five or more earlier calls; **199 of them lack five consecutive recent quarters**.
- 83 windows exceed 460 days; the longest is 2,100 (event 62561).
- 43 "most recent" calls are over 135 days old.
- No flag is returned. Another 422 events have fewer than five calls (correctly unavailable).
- No T1 reader exists, and only tests call `surprise_before`.
- **Latent leak:** if a future caller passes the announcement date, 7 events use their own call (64167, 64754, 64757, 64758, 65053, 65054, 65077). `cutoff_day` avoids this, but nothing enforces its use.

**F12. EQ-09: CI has no coverage report,** and its check is skipped. My full-repository run: linguistic 81%, sentences 89%, finbert 96%, label 99%, events 85%, total 86%.

**F13. Feature storage and versioning are not built** (FE-28, FE-29, FE-01, FE-10-AC2).
- There are no per-event feature rows or feature-set version; this may be later-wave work.
- Splitter and safe-harbour versions are not stored with sentences.
- FE-04's "no speaker roles" reason and FE-15's "no roles" flag cannot arise from this pipeline. Unknown roles occur only when segmentation fails (29 scored calls), so there is no Q&A section. The tests build a state the pipeline cannot produce.

**F14. Minor: batch scoring misses changes** (FR-16). `pending()` picks only calls with no rows for the revision, so changed turns or a new splitter are not rescored by `score`. A transcript that now has fewer sentences cannot be updated at all.

**F15. Smaller points**
- `ingestion_run` has 4 `score-sentences` rows still "running" (the project's DR-41 covers this).
- DV-06: the project's own mapping function finds 6 of 93 real companies with two periods in one calendar quarter (CAT, CSX, Danaher, Copart, Waters with 23, FedEx). The AC test uses synthetic companies.
- DV-04: 36 extreme-label rows have no reviewer note, and 33 included events have |SUE| above 10.
- DV-02 measures only the three date fields. DV-01 checks only event rules.
- 298 of 360 consensus snapshots are on the "normalized" basis while the label is GAAP diluted. They are unused, and VL-07 has not run.
- The month "May" can count as a hedge (375 analytic sentences have "May <day>" and a nonzero hedge count). This follows FE-10's wording.
- The stored data card I read (`wave-1.8`, version c62) says 3,168 usable rows; the snapshot has 3,167.

## 5. Result per requirement
"Unit" means I relied on project tests.

| ID | Result and basis |
|---|---|
| IG-11 | UNVERIFIED (source not reloaded) |
| IG-14 | PARTIAL: F7, F9.1 |
| IG-17 | PASS |
| IG-18 | PARTIAL: F2; hand sample missing |
| IG-19 | FAIL: F6 |
| IG-20 | PARTIAL: F10 |
| IG-22 | PASS (unit; hand count is synthetic; no sector split) |
| TX-01, TX-02 | PASS (TX-02 subject to F7) |
| TX-03 | UNVERIFIED |
| TX-04, TH-01 | FAIL: 2,860/3,241 = 88.2%; departed companies 58.6% |
| TX-05 | PASS (unit) |
| TX-06 | FAIL: F1, F2; 20-call check not done |
| TX-07 | PARTIAL (no sector) |
| LB-01, LB-02, LB-04, TH-11 | PASS (zero variance unit-tested) |
| LB-03 | PARTIAL: flags checked; press-release sample not rechecked |
| LB-05 | PASS (unit and recompute; split source not externally checked) |
| CE-01, CE-02 | PASS (unit; no event uses a snapshot) |
| CE-03 | UNVERIFIED |
| CE-05 | PARTIAL (no training set) |
| AE-01, AE-04 | PASS |
| AE-02, TH-03 | UNVERIFIED by me (see Section 8) |
| AE-03 | PARTIAL |
| TH-08, VL-09 | UNVERIFIED (person) |
| TH-15 | PASS |
| FR-02 | PASS (subject to F7) |
| FR-14 | PASS (unit) |
| FR-15 | PARTIAL: F1, F2 (44 failed segmentations flagged) |
| FR-16 | PARTIAL: F14 |
| FR-17 | PARTIAL: F3 |
| FR-18 | PARTIAL: F11; "Limited history" label not built |
| SRS-14 | UNVERIFIED |
| DB-06 | PARTIAL (no prediction table) |
| DB-09 | PARTIAL: F8. On real data, no same-type near-date duplicates; 121 periods return both reported and derived rows |
| DB-15 | UNVERIFIED |
| DV-01, DV-02, DV-04, DV-06 | PARTIAL: F15 |
| DV-03, DV-07 | PASS |
| DV-05 | PASS on date order; price-window half unit only |
| DV-08 | PARTIAL (EPS and events reproduced) |
| VL-01 | PASS (unit) |
| VL-05, VL-07, VL-08 | UNVERIFIED |
| GS-01 | FAIL (no sign-off or reviewer) |
| GS-02 | PARTIAL (stale card) |
| GATE-1 | PASS on its definition (three dates, or marked incomplete: 166) |
| GATE-2 | PARTIAL: F7, F10, F11 |
| GATE-3 | FAIL: F5 |
| GATE-5 | FAIL (no sign-off) |
| PX-01 | PARTIAL: second-source check not done. My query found 3 jumps above 60% (CPRI, GEN, TRGP), not verified |
| PX-02 | PARTIAL: windows unit-tested; momentum not built |
| PX-03 | PASS (unit) |
| FE-01 | PARTIAL: F13 |
| FE-02 | FAIL: F3 |
| FE-03, FE-05, FE-08 | PASS |
| FE-04 | PARTIAL: F13 |
| FE-06 | PARTIAL (truncated share not in a report) |
| FE-07 | PASS (unit) |
| FE-09 | PASS on record existence only (speed not re-measured) |
| FE-10 | PARTIAL (AC2 missing) |
| FE-11, FE-12, FE-13 | PASS |
| FE-14 | PARTIAL: F4 |
| FE-15, FE-16, FE-17 | PARTIAL: arithmetic right, inputs affected by F1 and F2 |
| FE-18 | PARTIAL: F11 |
| FE-26 | FAIL: F10 |
| FE-29 | PARTIAL (no feature rows) |
| DP-03 | PASS: no torch, spaCy, transformers, XGBoost or SHAP in the API image; 857 MB equals the recorded size. The AC test is still skipped |
| EQ-09 | FAIL: F12 |

## 6. Lookahead summary
- **Labels:** no leak found; history is filed strictly before the announcement.
- **Risks:** possible late announcement dates (F7), membership not applied (F5), and test-year labels with no freeze gate (F6).
- **Features:** per-call functions read only their own call. Nothing builds or tags a T0 vector yet. T0 surprise excludes the cutoff day, but depends on the caller passing the right cutoff.

## 7. Not checked
- **No outside requests:** EPS against press releases, VL-08, the second price source and 8-K contents.
- **No hand checks:** the 50 boundary calls, the 20 role-label calls and the 100-event audit. My heuristics do not replace them.
- **Samples only:** 1,540 sentences rescored and 31,161 recounted.
- **Not re-run on real data:** transcript load, price load, sentence splitting, full scoring, survivorship and size reports.

## 8. Where project claims differ (read after my Sections 3-7 were drafted)
I drafted the findings before opening the evidence. Afterwards I changed DP-03 to PASS (the recorded size matches), FE-09 to PASS and GS-02 to PARTIAL. I read selected evidence, `assessments.py` and parts of the implementation audit, only the tail of the logbook (plus a keyword search), and not every evidence file.

- **FE-04, FE-15, FE-16, FE-17** are claimed PASS. I rate them PARTIAL (F1, F2, F13).
- **FE-02** is claimed PARTIAL; I rate it FAIL. Wave 2.1 recorded 437 unmatched calls on its earlier split, 30 without the hyphen. In what I read, this was not tied to disclaimers entering features.
- **FE-14 approval record:** `wave-2.2.md` lists four readings under "confirmed by John, C-70", but **C-70 records three yeses**: (a) fiscal year, (b) readings 2 and 3, (c) the version column. **I find no approval there for reading 4** (two-digit quarter years). Check this with John.
  - The approved brief says `FY` followed by a two- or four-digit year. Missing `FY '20` is arguably a code defect against that wording. The brief's quarter form requires four digits.
  - The brief also says the year-reference part was never measured.
- **DB-09:** the Wave 1.2 evidence says openly that the scan covers nothing, and traceability says UNVERIFIED. The test keeps its marker, and feature code now exists outside the scanned folder.
- **AE-02:** the project's Wave 1.7 text reports it not met. A later note gives 90 agree and 17 differ in the sample. I did not verify those figures.
- **DV-06:** Wave 1.7 says "PASS locally" with five real companies; the wider run finds 6 exceptions.
- **VL-05:** the project reports a 3.29-point gap, cause not established. I did not recompute it.
- **Planted faults:** I did not rerun the project's 17 and 29 faults, which it reports as all caught by the end. My different set had 5 survivors.
- **Agreement:** their FinBERT and recount checks agree with mine.
- **F1 and F2:** DR-23 records a different boundary error. My limited keyword search found no record of managers labelled as analysts.

