# Fourth independent audit, commit 95b1ea0, 1 December 2026: **not a PASS**

A fresh agent that did not build the project audited waves 0.1 to 3.1 on its own clone and its own copy of the database. The part after the line is its report as returned (copied from the session record by a script, with only the two-space indent the tool added removed). The two sections before the line are by Claude.

## What Claude checked and fixed afterwards (1 December)

| Finding | Claude's check | What was done |
|---|---|---|
| F1 guards without a test | **Confirmed** by planting all ten faults again | **Fixed:** tests added; each of the ten is now caught. The three called equivalent were not re-checked |
| F2 failed runs recorded as succeeded, no retries | **Confirmed** by reading `features.py`, `finbert.py` and `linguistic.py` | **Fixed:** the approved rule of queued tasks (three more tries with jittered waits, then a dead-letter row) now applies to the three stages, with the waits between passes over the batch. A run with an item that never worked is marked failed |
| F3 the data gates read sealed labels | **Confirmed** by reading the code. **It is wider than reported:** the hand-check sheet code (`audit_sheet`) has no year filter either, and the sheet committed on 27 November (`wave-1.7/hand_audit_sheet.md`, public repository) shows the label of 36 events announced in 2022 or later. Counted by a script that printed no values. `quarantine` was not queried by year | **Not changed. Needs John.** The daily job still runs as before |
| F4 disclaimer text counted | **Confirmed:** on calls before 2022, 258 analytic prepared sentences in 242 calls match the audit's wording (its 343 covers all years). Over-exclusion not re-checked | Needs John (rule change) |
| F5 part revenue | **Confirmed for American Express:** on filings before 2022, the chosen tag has a median of 0.65 of `RevenuesNetOfInterestExpense`. The only other company under 0.9 in this comparison is Philip Morris (excise). EQT, Devon, Targa, Williams and the 236 rows under C-73 not re-checked | Needs John (tag choice) |
| F6 weak and stale tests | Read each test named | **Fixed in part:** DB-12-AC1, FE-10-AC2, FE-24-AC1 and AC2 and FE-25-AC1 now point at real tests; TH-07-AC1 and FR-14-AC1 have tests that run the code (FR-14 through the capture itself). Skips that need another image or a download are now labelled NEEDS ENVIRONMENT. VL-04-AC1 stays a placeholder: the test years cannot be loaded. TH-06-AC1, VL-05-AC2, LB-06-AC1 and VL-06-AC1 are checks of a record and were left |
| F7 freshness partly built | Not re-checked | Needs John (build now or in wave 4.2) |
| F8 lineage | **Confirmed** by reading `train.py` | **Fixed in part:** each run now stores its training rows with a checksum and can be retrained from them. The `ModelVersion` table stays with wave 3.5 |
| F9 stale replay evidence | **Confirmed** | **Fixed:** records stored again (version `f511b2b854754a2d`, because the retry change edits three feature modules; all 3,536 records have the same content as under `b9e76e8f66fb5032`). Replay on a fresh copy, 30 events, 60 records, 0 differences |
| F10 README | **Confirmed** by reading | **Fixed in part:** the load commands are written out. Only the code was read for them; they were not run on an empty database, because they call outside services. `eda thresholds` still stops with a raw error on an empty database (`eda.py` is part of the frozen record's code version, so it was left) |
| F11 conflicting EPS rows | **Confirmed:** the same four companies, one key each | Needs John (which value to take). The stored values are unchanged |

Not re-checked: the audit's label, feature and rescoring comparisons, its per-requirement table, and F7.

## What this changes

Where this audit's status for a requirement is lower than the one in `audits/assessments.py`, the lower one now stands, including where a fix has been made that no independent agent has checked. Its own disclosure: it ran the data gates on its copy, whose counts include labels of 2022 to 2024; it saw no values and used nothing from them.

---

# Independent audit of commit 95b1ea0, waves 0.1 to 3.1

## 1. Verdict

**Overall: not PASS (Deterministic_audit.md Section 8).** Of 175 requirement IDs in scope: 119 PASS, 28 PARTIAL, 4 FAIL, 1 BLOCKED, 21 UNVERIFIED, 2 not applicable.

**What is built works.** Every CI job I ran locally passes. On the restored data, the labels, feature values and reruns I checked reproduced exactly, and I found no lookahead.

**Not all requirements up to this wave are implemented.**

**Tests do not always reach the code that does the work.** 10 planted faults that change behaviour or remove a guard survive the whole suite. Several guard sealed years, first-filed values or the model fit.

**Disclosure of a slip (sealed data).** I ran the project's `validation.run_checks` on my working copy. It counts extreme-size and scale-error SUE labels with no date filter, so its output held pooled counts that include 2022-24 labels. I saw no values, split by year or class information. I used nothing from those counts and do not repeat them. See F3.

## 2. Commands run and results

All runs used my clone and my `audit4` stack, with no published ports, no beat scheduler and `SEC_USER_AGENT` unset.

| Check | Result |
|---|---|
| `up --build --wait` | all services healthy |
| CI tests job, API image, tests only | 372 passed, 450 skipped, 4 xfailed |
| CI whole-repository job with coverage | 404 passed, 417 skipped, 5 xfailed. Coverage 87% |
| Module floors (80%) | sentences 93, finbert 98, linguistic 83, tabular 98, features 87, roles 99, split 100 |
| CI worker job (3 files) | 11 passed, 3 skipped |
| Extra: whole suite in worker image, FinBERT weights and word list mounted `:ro` | 418 passed, 409 skipped, 5 xfailed. Coverage 88% |
| ruff, format check, mypy | pass (190 files formatted, 69 source files typed) |
| check_pins, check_requirements | pass |
| generate_traceability, test_matrix build, `git diff --exit-code audits/` | pass, no diff |
| check_requirement_refs, test_matrix verify, check_plan_coverage, check_commit_refs | pass (813 tests; 502 IDs mapped; 48 commits) |
| gitleaks over history; pip-audit on both locks | no leaks, no known vulnerabilities |

**Skips by category (NOT IMPLEMENTED / BLOCKED / NEEDS PERSON / NEEDS MEASUREMENT / NEEDS REPO):**
- API job: 283 / 28 / 37 / 66 / 34, plus 2 whole modules skipped for missing xgboost.
- Repository job: 283 / 28 / 37 / 66 / 1, plus the same 2 modules.
- Extended worker run: 278 / 28 / 37 / 65 / 1 (git not installed).
- XFAIL (5): two licensing deployment tests (D-49), SR-06, DB-02 and SC-06.

**Skip notes:**
- Some environment skips (spaCy or PyTorch absent) are labelled NOT IMPLEMENTED.
- CI never runs the two FinBERT-weight tests or the word-list test. All pass in my extended run. The `ci.yml` comment says two tests are skipped; the worker job skips three.

## 3. Findings, ranked

"Confirmed" means I ran something. "Reading" means code or documents only.

### F1. High: leakage, sealed-year and training guards have no effective test
- **IDs:** MD-04, MD-07, MD-02, FE-28, LB-04/FD-03 (feature side), IG-19, TX-06.
- **Evidence:** the survivors in Section 6. Confirmed.
- **Most serious:**
  - Records can be built for 2022-24 and no test fails (m51).
  - Class weights can be dropped from the fit (m48).
  - The configured prediction point can be ignored (m50).
  - Surprise dispersion can read restated EPS (m60). On real data this would change **97 of 442** sampled training-window records.
- **Current behaviour:** the unmodified code is correct on all of these as far as I checked or read.
- **Fix:** add tests. This is a plain defect.

### F2. High: failed batch runs are recorded as succeeded, and feature failures are not retried
- **IDs:** IG-03, FE-29.
- **Confirmed:** I made `build` raise for all 3 events on my copy and ran `features.main(['x','store'])`. It exited 1, but `ingestion_run` showed `('store-features','succeeded', rows_read 3, rows_written 0, error NULL)`.
- **Cause:** `features.py` (`main`) never calls `run.fail()`. By reading, `finbert.py` `score` and `linguistic.py` `count` have the same pattern. `backfill.py:69` and `prices.py:171` do call it.
- **Effect:** `late_jobs` counts such a run as a success.
- **Retry:** FE-29 says failed events are "retried and logged like ingestion jobs". `store_many` only logs them: no retry and no dead letter (reading).
- **Fix:** calling `run.fail` is a plain defect. How to do retries for a hand-run batch may need the owner.

### F3. High, owner decision: the scheduled data gates read labels from the sealed years
- **IDs:** GATE-4, VL-06, MD-08 and ML-02 (later waves), IG-05.
- **Evidence (reading, plus the run in my slip):**
  - `validation.run_checks` runs daily through the `data-gates` job.
  - `extreme_events`, `scale_suspect_events` and `schema_failures` have no announcement-date filter.
  - They compare 2022-24 SUE with thresholds, add per-event "extreme label" rows to `quarantine`, and print pooled counts.
- I did not query quarantine by year.
- **Fix:** the owner decides whether data-quality checks may read sealed labels. If not, filter to 2021 or earlier, or suppress label-based reasons until the single test read. Record the decision and any exposure so far.

### F4. Medium: safe-harbour wording still counts as analytic text, and some ordinary text is excluded
- **IDs:** FE-02, and through it FR-17 and the FinBERT means.
- **Confirmed by query:** **343 analytic prepared sentences in 328 of 3,394 calls** match "materially different / factors that could cause / risks and uncertainties / no obligation or duty to update". The 15 I read were all disclaimer boilerplate, for example about being subject to risks and uncertainties, or no duty to update.
- **Over-exclusion:** rows in my sample show "safe harbor" used for a share repurchase programme or a tax-credit action, and these are excluded. A crude filter found 18 excluded sentences that look like results; not all of them are wrong.
- This follows the approved version 4 rule, but not the plain FE-02 text.
- **Fix:** a rule change needs the owner's approval, then re-marking, recounting and a new feature version.

### F5. Medium: revenue for some companies is only part of the total, and the C-73 wording is wider than the code
- **IDs:** FD-01, FE-19, FE-20.
- **American Express (confirmed on stored raw payloads, filings before 2022):** the chosen `RevenueFromContractWithCustomerExcludingAssessedTax` has a median of **0.65** of `RevenuesNetOfInterestExpense` for the same filing and period (22 rows). The cause is the Wave 1.4 tag order.
- **To check by hand (cause not established):** EQT, Devon, Targa and Williams have `Revenues` at 0.66-0.89 of the contract-revenue tag. Philip Morris differs only by excise, where the chosen net figure looks right.
- **C-73:**
  - Zero goods or services rows sit in a filing that has any of the four total tags.
  - 236 of 1,091 such rows do have some other revenue-like tag (100 for the same period, 136 elsewhere in the filing), mostly related-party, segment or discontinued-operation tags. Some are airline revenue-kind tags elsewhere in the filing.
  - The code excludes only a five-tag list for the same period, which is narrower than "no other revenue figure".
  - Where a total tag for the same period exists in another filing, the figures agree, except one Coca-Cola row at 0.948.
- **Fix:** changing tags or wording needs the owner's approval.

### F6. Medium: some passing checks do not exercise what they claim, and others are stale placeholders
Details are in Section 5. Tests are a plain fix; any change to check wording needs approval.

### F7. Medium: freshness is only partly built
- **IDs:** NFR-03.
- **Confirmed:** `/health` returns only postgres, redis, worker and `sec_user_agent_set`. It has no latest transcript date per ticker and no deferrals.
- **Reading:** `check_new_transcripts` only compares dataset revisions and stores no transcript. The passing NFR-03-AC1 test checks only the schedule.
- `/health` ticker dates belong to PL-03 in wave 4.2, but NFR-03 is in wave 1.5.
- **Fix:** the owner should decide whether to defer or build.

### F8. Medium: model lineage is incomplete
- **IDs:** ML-01, MD-01, MD-09 (reading).
- ML-01 requires retraining from a **stored** data snapshot. `train.py` stores only a hash and event weights. `feature_vector` is upserted and events can be rebuilt, so the rows cannot be recovered from the run.
- There is no `ModelVersion` table, although MD-01 and MD-09 name it. The same facts are in `record.json`.
- **Fix:** a schema or storage change needs approval.

### F9. Low: the committed VL-02 replay evidence is stale
- `audits/evidence/wave-2.4/replay_30_events.json` is for version `90c4e907d62f52ef`. The current version is `b9e76e8f66fb5032`, and 1,754 of 3,536 record pairs differ between the two.
- **Confirmed:** my own replay on the current version (seed 98765, 30 events, 60 records) gave **0 mismatches**.
- **Fix:** regenerate the file. Plain defect.

### F10. Low: the README cannot take a fresh database to usable data
- **Confirmed:** there is no command for the universe build, SEC backfill, loading financials, transcript download or load, or prices.
- On the empty database:
  - `events build` (both forms), `features store`, `rerole` and `remark` run.
  - `thresholds freeze` and `eda report` raise LookupError, as expected with no data.
  - `eda thresholds` crashes with a raw `StatisticsError: no median for empty data`.
  - `linguistic count` fails without the word list, because I did not run the download.
- The matrix "measured results" commands need tools installed on the host, with no container form given.
- **Fix:** plain defect.

### F11. Low: one EPS parse emits 4 conflicting rows for the same unique key
- **Confirmed:** `eps_rows` yields 4 duplicate keys (company, start, end, derived, accession) with different value or filed date.
- `ON CONFLICT DO NOTHING` keeps whichever comes first in the list. Stored data matches "first wins" with 0 differences.
- The companies are CRH, Iron Mountain, Host and Capri.
- **Fix:** choose explicitly. The choice rule may need approval.

### Observations
- `tabular.surprise_dispersion` takes `period_end` from the event row. `label.compute_sue` derives that from the announced quarter's own filing, sometimes filed after D. No value of that quarter is read, but live scoring (wave 3.4) will need another source (reading).
- Known shortfalls, confirmed:
  - Transcript coverage is **88.2%** against 90% (companies that left the index: 61.6%).
  - Consensus capture covers 5 distinct days, last on 27 Nov (paused by C-61).
  - Gross margin is missing in 55.7% of training-window records.
  - Five companies with usable events had no fundamentals filed before at least one of those announcements.

## 4. Status of every in-scope ID

`*` means I checked it myself on real data or the running stack. Other PASS rows rest on passing tests plus my reading, often on synthetic rows; I did not deeply review every one of those tests.

| Status | IDs | Reason |
|---|---|---|
| PASS* | DB-07, DB-08, SR-04, PL-06, IG-17 | schema, privileges, 0 payload and transcript hash mismatches; cleaned text rebuilt identically |
| PASS* | AE-04, FD-02, FD-03, DB-11 | stored EPS and fundamentals equal the current parse (see F11) |
| PASS* | LB-01, LB-02, LB-04, LB-05, TH-11, TH-15, AE-01, DV-03, DV-05, GATE-1, GATE-2, GATE-3 | own SUE matches, date and membership queries, project gate output (GATE-2 on training window and as-of records) |
| PASS* | FR-16, FE-01, FE-03, FE-05, FE-07, FR-17, FE-08, FE-10, FE-12 to FE-18 | own recomputation, resplit, recount, rescore |
| PASS* | FE-19 to FE-23, FE-24, FE-26, FE-27, FE-28, SR-02, VL-02, DB-12 | own recomputation, as-of checks, replay, version match (FE-19/20 see F5; VL-02 see F9; FE-28 gap m54; DB-12 and FE-24 AC tests are stale placeholders) |
| PASS* | LB-06, VL-06, TH-07, FE-31, FE-32, FE-25 | freeze record equals my SQL; every training year's smallest class share is at least 12.1%; report matches sampled columns; notebook runs. Supervisor agreement (D-01) still outstanding. FE-25 rests on the clip limits plus tests |
| PASS* | IG-19, EQ-09, TX-05, PL-05, DB-01, DB-03 | reruns identical; coverage floors met; no duplicate kept calls; migrations at 0017; role time-outs |
| PASS | SR-01, SR-09, TH-14, IG-16, DB-16, SR-08 | register, document or test checks |
| PASS | PL-01, PL-02, EQ-07, IG-01, IG-02, IG-05, IG-08, DB-09, DB-10 | tests, including a real SIGKILL for IG-01 |
| PASS | IM-01, IM-03, TH-05, IG-13, IG-21, DB-04, IG-15, PX-02*, PX-03 | tests (momentum recomputed: 300 of 300 match) |
| PASS | FR-13, FR-15, TX-01, TX-02, IG-11, IG-12, IG-14, FR-02, FR-14, PL-04, IG-06, IG-20, DB-13, DB-15 | tests plus structural queries (FR-15 accuracy is under TX-03; FR-14 AC1 test is weak) |
| PASS | TX-07, CE-01, CE-02, LB-03, FD-04, DV-01, DV-06, DV-07, DV-08, VL-01, GS-02, TH-06 | tests (TH-06 test is only a constant-versus-log check) |
| PASS | FE-04, FE-06, FE-09, FE-11, SP-01, ML-03, FR-03, MD-03, MD-06 | tests. FE-09 rests on a recorded benchmark I did not open |
| PARTIAL | DB-02 | agent role not created yet (XFAIL, later wave) |
| PARTIAL | IG-03, FE-29 | F2 |
| PARTIAL | IG-07, IG-10 | no Alpha Vantage client |
| PARTIAL | IG-09 | bulk files not used, though the check asks for them |
| PARTIAL | IM-02 | no last trading date; some removal reasons missing |
| PARTIAL | FD-01 | 20-value hand check not done; F5 |
| PARTIAL | NFR-03 | F7 |
| PARTIAL | ER-07 | unavailability stored; no user message yet |
| PARTIAL | IG-22 | report is a separate manual command, not produced by a load; 5-company hand count not verified |
| PARTIAL | CE-05, AE-03, DV-02, DB-06 | some checks are placeholders; no basis test VL-07, field null limits or probability table |
| PARTIAL | SC-07 | no supervisor agreement (the ADR says so) |
| PARTIAL | SRS-14 | no sector column, but the version does not record the switch-off and no card exists |
| PARTIAL | GATE-5 | no dataset sign-off |
| PARTIAL | ET-03 | every package in both locks is in the register; the acceptance test is a placeholder |
| PARTIAL | FE-02 | F4 |
| PARTIAL | FR-18, FR-24 | no prediction to carry "Limited history"; FR-24 AC checks untested (my recomputation of the built text and fundamentals features and momentum samples matched) |
| PARTIAL | ML-01, MD-01, MD-09 | F8 |
| PARTIAL | MD-02, MD-07 | synthetic only: no trained models or report; AC checks for metrics unmet |
| PARTIAL | MD-04 | code passes weights, but no test shows they affect the fit (m48) |
| FAIL | SR-06 | no fallback for announcement times (XFAIL) |
| FAIL | SR-10 | capture stopped 27 Nov; the gap cannot be backfilled (owner decision) |
| FAIL | TX-04, TH-01 | 88.2% against 90% (reporting of the miss is built) |
| BLOCKED | PX-01 | second price source needs a key (C-50) |
| UNVERIFIED | SR-05, GS-01, DV-04, VL-07, VL-08, VL-09, TH-08, AE-02, TH-03, TH-12, CE-03, VL-05 | needs a person or measurement |
| UNVERIFIED | TX-03, IG-18, TH-02, TX-06 | hand labels outstanding; role and boundary accuracy unknown |
| UNVERIFIED | IG-04, NFR-09, DB-14 | measurements or plans not shown |
| UNVERIFIED | FE-30, VL-04 | no test-read log or count check yet (no test model run exists) |
| N/A | VL-12, TH-10 | apply only if a vendor estimate source is adopted |

## 5. Test-to-code reach

I joined the extended worker JUnit file with per-test coverage contexts. In scope there are 231 checks: **181 pass, 48 not tested, 2 expected failures**. GATE-1, -2, -3 and -5 have no acceptance check.

**Checks with no passing test:**
SR-05-AC1; SR-06-AC1 (XFAIL); DB-02-AC1 (XFAIL); SR-10-AC1; TH-10-AC1; VL-12-AC1, AC2; IG-04-AC1; IG-07-AC1; IM-02-AC2; FD-01-AC2; IG-09-AC1; PX-01-AC1; ER-07-AC1; IG-18-AC1; TH-02-AC1; TX-03-AC1; TX-06-AC1; CE-05-AC1; DB-06-AC1; NFR-09-AC1; AE-02-AC1; AE-03-AC2; CE-03-AC1; DB-14-AC1; DV-02-AC2; DV-04-AC1; GS-01-AC1; SRS-14-AC1; TH-03-AC1; TH-08-AC1; TH-12-AC1; VL-05-AC1; VL-07-AC1; VL-08-AC1; VL-09-AC1; ET-03-AC1; FE-10-AC2; FR-18-AC3; DB-12-AC1; FE-24-AC1, AC2; FE-25-AC1; FE-30-AC1; FR-24-AC1, AC2; MD-02-AC1; MD-07-AC1; ML-01-AC1; VL-04-AC1.

**Stale placeholders** (behaviour is exercised under other IDs): DB-12-AC1 (`test_a_record_needs_a_version...`, which killed m96), FE-24-AC1 (the MD-06-AC1 training test), FE-24-AC2, FE-10-AC2 (version tests). FE-25-AC1 and VL-04-AC1 look testable now. Several are labelled "not built yet" although the code exists.

**23 checks pass with no `src/earnings` execution in the test body:**
IG-16-AC1, SR-01-AC1, SR-09-AC1, TH-14-AC1, DB-01-AC1, DB-01-AC2, DB-07-AC1, DB-16-AC1, EQ-07-AC1, DB-09-AC2, IG-13-AC2, IM-02-AC1, IG-12-AC1, IG-12-AC2, FR-14-AC1, SC-07-AC1, TH-06-AC1, VL-05-AC2, EQ-09-AC1, LB-06-AC1, TH-07-AC1, VL-06-AC1, MD-09-AC2.

Many are legitimate static, schema or document checks. Migration code runs in the session fixture, so no single test is credited with it. **The weak ones:**
- **LB-06-AC1, VL-06-AC1:** read only committed `freeze_record.json` and `threshold_options.json`. I opened both; they match the database.
- **TH-07-AC1:** only asserts `MIN_CLASS_SHARE == 0.10`.
- **TH-06-AC1, VL-05-AC2:** compare a code constant with text in the decision log. No investigation of a gap is exercised.
- **FR-14-AC1:** the test inserts two rows with its own SQL and checks the first is unchanged. No application writer runs. DB-08 tests do cover the missing UPDATE privilege.
- **LB-06-AC2:** reads committed evidence only. FE-31-AC1 also has a real test.

**`@pytest.mark.code` declared but not executed** (about 40 passing tests; many are import-time or constant reads). Notable cases:
- The mocked-clock IG-07 test declares `clients/edgar.py` but runs only `limits.py`.
- The SR-08 rejection test declares `consensus.py` but never runs it.
- `test_an_unknown_share_basis...` declares `financials.py` but runs only `label.py`.
- The SR-10 catch-up and schedule tests declare `tasks.py` but do not run it.

**Code without an effective test:** see Section 6.

## 6. Planted faults

94 valid faults: **81 killed, 13 survived.** Each was run against its covering tests, then against the test files naming the module. I then applied all 13 survivors together and ran the full suite: **416 passed**. The other 2 failed only because my database name did not exist; after creating it, those two files passed with the faults still applied. I reran m91, m93, m94 and m97 by hand because my harness first gave invalid kills; the first three are real kills and m97 survives.

**10 real gaps:**

| ID | Exact change |
|---|---|
| m15 | `transcripts.rerole`: `if r.status == "kept": held.append(...)` becomes `if True:` (duplicate calls feed later role labels) |
| m19 | `roles.py`: `share < 0.25 and said[name] >= 2` becomes `share < 0.75 ...` |
| m32 | `events._later_calls`: `"(call_date >= :d OR release_accepted_at >= :t)"` becomes `"(call_date >= :d)"` (IG-19 misses a 2021 call with a 2022 release) |
| m48 | `train.py` DMatrix: remove `weight=weights,` |
| m50 | `train.run`: `split.load(engine, "train", config["prediction_point"], ...)` becomes `..."T0"...`. The existing test uses a stand-in trainer |
| m51 | `features.py`: `LAST_YEAR_BEFORE_FREEZE = 2021` becomes `2024` |
| m54 | `features.VALUE_MODULES`: remove `"roles.py"`. The test truncates the list's last element, so it does not pin membership |
| m60 | `tabular.eps_before`: `eps_history_first_filed` becomes `eps_history_as_of` |
| m67 | `tabular.quarters_before`: the `not in QUARTER_DAYS: continue` filter becomes `if False:` |
| m97 | migration 0017: `record text NOT NULL CONSTRAINT threshold_freeze_record CHECK (btrim(record) <> ''),` becomes `record text NOT NULL,` (only the Python guard is tested) |

**3 equivalent or redundant:**
- **m04:** `revenue_facts_of`, dropped `f.kind == "quarter" and`. Annual partial facts are never used downstream.
- **m40:** `split.load`, removed `check_part(rows, part)`. The SQL date filter already enforces it.
- **m63:** `tabular.momentum`, `past = dict(splits)`. Future-dated factors match no price point.

**Killed, by area:** revenue rules, first-filed selection, split basis, announcement date and T0 cutoff, question start and role rules, clip percentiles, newest freeze record, the freeze refusal, membership, test-set seal, missing-as-zero, seed, thread count, checksum, T0/T1 text leakage, planted filings, prices and splits, linguistic rules, safe-harbour rules, label gates, route mixing, append-only privilege, as-of strictness, near-date merging, unique keys.

## 7. Verified as correct

- **Labels (announcements before 2022):** my own SUE code matched **2,113 of 2,113** labels it compared, with 0 differences in period or information date and 0 history inputs dated on or after D. It reads stored `eps_history`, which I checked separately against raw. 180 labels of unpriced companies were skipped.
- **Raw SEC data:** my own first-filed parser found 0 value or date differences on overlapping raw quarterly EPS keys. The project's re-parse of loaded companies gives 26,000 of 26,000 fundamentals rows identical, and 33,257 EPS rows identical under first-wins.
- **Events:** over all events (date and structure checks only), there are no information dates on or after the announcement, included non-members, duplicate keys or release mismatches.
- **Threshold freeze:** 1,768 events. My SQL p1 and p99 equal the stored clip limits to rounding. The window is 2015-2021, and the code hash matches the record.
- **T0 and T1 records (1,768 each, none after 2021):**
  - No as-of day is after the event.
  - T0 always uses the most recent earlier kept call of the same company, never its own call. No T0 call is within 30 days or for the same quarter.
  - No missing value lacks a reason, and no present value carries one.
- **Feature recomputation:** my own code showed 0 differences on 3,564 text cells, 900 revenue-growth and margin cells, and 300 momentum values. Surprise trend and dispersion were not independently reimplemented; they rebuild and replay identically.
- **Sentences:** all 1,675,517 are exact substrings of cleaned text. No operator sentence is analytic and none is uncounted. In a 150-call sample (72,575 sentences), splits, marks and counts matched. This used project functions.
- **FinBERT:** 2,392 sentences rescored with a largest difference of 0.0.
- **Transcripts:** all 3,394 rows rebuild from raw payloads with the same cleaned text, release, call time, boundary and turn words. `rerole` changed 0.
- **Reruns on a copy:** `rerole`, `relink`, `load_financials` (0 rows added), `events build`, and re-freezing left table hashes identical. `features store` gave 3,536 same, 0 changed. The code's version equals the stored current version.
- **Stack:** `/health` returned 200, `/docs` loaded, the only API path is `/health`, and an unknown path returned 404.
- **Notebook:** runs with the README command on the restored copy.

I removed my stack with `down -v`. The owner's four containers are still healthy, and the repository was left at 95b1ea0 with a clean status. The owner's data volume was only mounted read-only. My real `SEC_USER_AGENT` was not passed to containers, I did not read the owner's `.env`, and I called no outside data service. Package installs, the image builds and pip-audit did use the network. I read none of the barred builder documents. I opened the Wave 2.4 and 2.5 artefacts to check them, and tests read some other evidence files. Scratch clones remain under `/tmp/claude-1000/-mnt-c-Users-johns-Earnings-Surprise-Predictor/57bd33fe-954b-44e6-aca4-172b36b178a3/scratchpad/audit4/work`; I deleted my transcript-excerpt file.

## 8. Not checked (UNVERIFIED)

- Live ingestion and clients against outside services.
- Reloading from the transcript parquet file, so row selection, rejection and speaker-ownership filtering were not reproduced from the source. The universe build and price load were not rerun.
- A full resplit or rescore of all sentences.
- Accuracy of speaker roles, Q&A start, press-release EPS, prices against a second source, and the published index counts.
- SUE for unpriced companies by independent code.
- Any statistic of SUE or classes from 2022 on, and any training on real data, both barred by the audit rules.
- The GitHub CI run itself, branch protection, and timing or throughput claims.
- Earlier-wave artefacts such as the IG-16 spike data and the FE-09 benchmark.
- Whether 2022-24 labels were looked at by a person before the freeze.
