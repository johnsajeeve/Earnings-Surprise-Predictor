# Fifth independent audit (2 December 2026): not a pass

Audited by a separate agent (told nothing of the author's claims) on commit b92e03a, waves 0.x to 3.2. It worked from a `git archive` copy, edited nothing in the repository, read no label, trained nothing and contacted no outside service. It could not install pytest (no outside access), so it ran the repository's own test functions with a stand-in runner; ruff, mypy, the coverage floor and pip-audit were not run by it (BLOCKED).

## Results the agent reported

- Test files run under its stand-in: test_tune 14/14, test_train 8/8, test_split 11/11 and 14 other files all pass. Failures were only xfail(strict) tests that state NOT MET (LC-03, LC-11) and three harness artefacts (no capsys, no pytest in a subprocess, one unexplained, UNVERIFIED).
- All generated files regenerate with no difference; the matrix, requirement, reference, commit-reference, pin and plan-coverage checks pass.
- 24 planted faults in a copy, every one killed by a test. Thin spots: the `cutoff_day` fault is caught by one test file only, and the IG-19 guard by `test_thresholds` only.
- 34 requirements classified: no HIGH defect. No lookahead into features, no hardcoded outputs, no swallowed errors in the paths read.
- Classes it gave that differ from the repository's: MD-10 UNVERIFIED (before wave 3.3 part 1 was committed), FE-26 PASS where the repository says PARTIAL; the rest PASS on synthetic data or PARTIAL. The lower of the two stands where they differ.

## Defects it listed

| # | Severity | Finding | My check and response |
|---|---|---|---|
| D1 | Medium | Wave 3.2 has no evidence file, checks UNVERIFIED | Confirmed. Recorded as DR-67 |
| D2 | Medium | tune.run never run end to end on real data | Known and disclosed. DR-67 |
| D3 | Medium | Committed files hold EPS of 2022 to 2024 events; some checks still test label presence | Confirmed for `ae02_sample.csv` (64 rows from 2022 on) and `lb03_sample.csv`. DR-65, John to decide |
| D4 | Medium | Thin coverage of `cutoff_day` and IG-19 | To add tests in the next fix round |
| D5 | Medium | Weighted fits calibrated on unweighted 2022 | DR-66 |
| D6 | Low | DB-09 guard is a source-text pattern over 5 files | Noted, no bypass found |
| D7 | Low | Label and exclusion use all stored quarters, including later ones; effect can only make a value missing | Noted |
| D8 | Low | SUE clip limits stored but not used in `src` | Confirmed: only `train.retrain` copies them. The three-class model uses thresholds, so no effect now; SRS-07 clipping matters where SUE itself is shown or regressed |
| D9 | Low | `backfill.main` fails the run only when every company fails | Noted |
| D10 | Low | ModelVersion table not built | Known, wave 3.5 |

## Not verified by the agent

ruff, mypy, pytest itself, coverage, pip-audit; FinBERT, spaCy and word-list tests; other DB uniqueness rules; DB-13 fault injection; scheduling; the class shares of real labels; any real-data end-to-end run.

## Harness note

The agent's runner recreated the shared test database while the author's own full suite was running. That caused 33 failures and 109 errors in the author's first full run of 2 December. Rerun on its own, the suite gave 435 passed, 406 skipped, 5 xfailed, 0 failed.
