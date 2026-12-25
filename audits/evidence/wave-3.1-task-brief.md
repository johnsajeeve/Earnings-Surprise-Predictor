# Wave 3.1 task brief: split and baseline (30 November 2026)

For John. Written before any code of the wave. John asked on 30 November to start the next wave. **Built and tested on synthetic rows only. No model is trained on real data without telling John first (C-73).**

## Entry

The class cut-offs are frozen by C-73; the supervisor's agreement to the label route (D-01) is still outstanding. The Phase 1 data gate is not met, the Phase 2 waves are PARTIAL, and all three independent audits ended in FAIL with no fresh one since. This wave builds machinery; its results do not rest on that data because none is used.

## Serves

MD-01-AC1, AC2 (the record is a file until the ModelVersion table is built), MD-03-AC1, MD-03-AC2 (by citing the planted-later-record tests of FE-26), MD-04-AC1, AC2, MD-06-AC1, MD-07-AC1, MD-09-AC1, AC2; FR-03-AC1, AC2; ML-01-AC1; ML-03-AC1; SP-01.

## Files

`src/earnings/split.py` (dates and the sealed test years), `src/earnings/train.py` (the command, in the worker image), tests, CI (the training tests run in the worker image). No schema change.

## How it works

- **Split:** by announcement date, 2015 to 2021 train, 2022 validation, 2023 and 2024 test. Nothing is shuffled. A training row dated after 2021 fails the run and is named (FR-03-AC1). **The test years cannot be loaded at all:** the one final read belongs to Wave 3.4.
- **Training reads training rows only.** The 2022 rows are first needed for tuning (Wave 3.2).
- **Labels:** from the stored SUE and the frozen cut-offs; without a freeze record the command stops. Class order: miss, in-line, beat.
- **Models:** the columns of the tabular-only model are the registry's tabular group; the full model has every column of its prediction point.
- **Class weights:** rows / (3 x rows of the class), from the training rows. This is my reading of MD-04, which names no formula. A class with no training row stops the run.
- **Stored with a run:** the configuration, a fingerprint of the exact training matrix, the feature-set version, the freeze record, the seed, the code version, one thread, the class order, every row's weight, and the model in XGBoost's native format with its SHA-256. In a git-ignored folder, never pickle.

## Open decisions: no default is filled in

D-42 is not approved. The configuration must state every hyperparameter, the number of rounds, the seed and whether rows are weighted; a missing one stops the run. No configuration for real data is committed. Three classes follow Product FR-01, which D-42 (a) also recommends.

## Out of scope

Tuning, early stopping, calibration (Wave 3.2); SHAP, metrics, the naive baselines (Wave 3.3); the ModelVersion table and registration (Wave 3.5); the test-read log (ML-02-AC1 stays NOT TESTED; its table needs D-38).
