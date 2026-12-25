# Task brief: SHAP, three tables and the one-read guard (2 December 2026)

Authority: decision C-75 (John, 2 December 2026): D-38 and D-42 (b), (e) approved. Built on SYNTHETIC rows. No model is fitted on real data, and the test read is NOT run (it needs John's written approval, Wave 3.4 step 3.4.2).

## Requirements and checks
MD-12-AC1, AC2, MD-13-AC1, MD-14-AC1 (SHAP); MD-08-AC2, ML-02 (one test read); MD-21 (report table, storage only); ML-06 (signoff table, storage only); DB-08, DB-17.

## Built
| What | Where |
|---|---|
| SHAP of the predicted class, base value, direction labels, global importance | `src/earnings/explain.py`, `tests/test_explain.py` (worker image) |
| Migration 0018: `evaluation_report`, `test_read_log` (one row only, by a unique index), `signoff`, all append-only; Product Section 11 updated in the same change | `src/earnings/migrations/versions/0018_*.py`, `schema.py` |
| `split.read_test_once`: the one read of 2023 to 2024, both points, logged in the same transaction; a second call refused | `src/earnings/split.py` |

## Readings of mine (John to confirm or change)
1. `test_read_log` holds one row for the whole project: both prediction points are read in the one job. If you want one read per point, say so.
2. The per-class table of MD-14 means: for each class, the mean absolute SHAP value of that class's score over the events the model predicted as that class.
3. A SHAP value of exactly 0 is labelled "no effect on <class>".
4. `model_version` in the new tables is plain text: the ModelVersion table is wave 3.5.

## Out of scope
Running the test read; the report job that fills `evaluation_report`; `model_version`, `prediction` and the prediction-point column; the explanation agent's sign check (Wave 5); the wording "pending D-42" in the requirement texts.
