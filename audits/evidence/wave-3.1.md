# Wave 3.1: split and baseline (30 November 2026)

Status: **PARTIAL**. Brief: `wave-3.1-task-brief.md`, written before the code. By Claude; not audited by a fresh agent. **Every row used is synthetic. No model has been trained on real data.**

## Built

| Requirement | What | Where |
|---|---|---|
| MD-03, FR-03 | Split by announcement date: 2015 to 2021, 2022, 2023 to 2024. A row outside its part fails the run and is named. The test years cannot be loaded. A usable event without a record stops the load | `split.py` |
| MD-01, MD-02, MD-04, MD-06 | Three classes in a fixed order; tabular-only and full columns; class weights from the training rows; missing stays missing | `train.py` |
| MD-07, ML-01 | One command from a configuration file in which no value has a default. Two runs give byte-identical models | `train.py` |
| MD-09, ML-03, SP-01 | XGBoost's native format with SHA-256, checked on load; a pickle file is refused before anything reads it, even with a matching checksum | `train.py` |

## Tests

`tests/test_split.py` (API image) and `tests/test_train.py` (worker image, added to the CI worker step). 18 planted faults across the two modules, all caught; one needed a new test first (a missing class in an unweighted run). Results of the full suite are in the logbook entry of 30 November.

## Not met, and why

- **MD-01:** the class order is stored in the run's record file. The ModelVersion table of Product Section 11 is not built (Wave 3.5).
- **MD-07-AC1, ML-01-AC1:** predictions are identical across runs; there are no metrics yet to compare (Wave 3.3).
- **MD-02-AC1:** no report of the three models.
- **MD-05:** no tuning; D-42 is not approved.
- **MD-08, ML-02:** the test years are sealed, but there is no final job and no log of test reads. The log is a new table (D-38).
- The whole command has not been run end to end against a database: the loading is tested in the API image with a stand-in for the fit, and the fit in the worker image on rows in memory.

## My readings, for John

1. Class weight = training rows / (3 x training rows of the class). MD-04 names no formula.
2. "The tabular-only model" takes the six columns of the registry's tabular group.
3. Every one of these eight hyperparameters must be stated: tree depth, learning rate, minimum child weight, row and column sampling, and the three penalties. XGBoost's other settings stay at their defaults in version 3.4.1.

## Before any model on real data

I tell John first (C-73). Open then: 617 disclaimer-like sentences still counted (DR-44), speaker accuracy on calls without lists not measured, no fresh independent audit, D-01 and D-42.
