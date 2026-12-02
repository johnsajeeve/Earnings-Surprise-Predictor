# Wave 3.2 evidence: tuning, calibration, freezing (2 December 2026)

Status: PARTIAL. Built and tested on SYNTHETIC rows only. Nothing has run on real data: the 2022 feature records do not exist (records are made up to 2021), and no model is fitted on real data without telling John first (C-73).

| Requirement | What exists | Verification | Class |
|---|---|---|---|
| MD-05 tune on 2022 only, plan dated before the run | `src/earnings/tune.py`, `tuning_plan.json` (C-74, 1 Dec 2026), `split.rows_for_tuning` | `tests/test_tune.py`, `tests/test_split.py`; the fifth audit killed 6 planted faults in this path | PASS on synthetic rows |
| MD-08 freeze before the test read | `tune.run` writes `frozen.json` once and refuses a second run | test_tune; the final evaluation job and the registration check are not built (Wave 3.4, 3.5) | PARTIAL |
| MD-11 temperature scaling on 2022 | `tune.fit_temperature`, `with_temperature` | test_tune; two planted faults killed | PASS on synthetic rows; ModelVersion record not built |
| MD-19 every fit counted | ledger written before each fit, a failing fit counts | test_tune; the report that states the count is Wave 3.4 | PARTIAL |

Not done: a run on real data; the multiple-testing statement in a report; the ModelVersion table.

Limits stated by the code and not hidden: the same 2022 rows choose the model and fit the temperature, so 2022 figures are optimistic (DR-66 also records that weighted fits are calibrated on unweighted 2022).

Independent view: `audits/evidence/independent-audit-fifth-2026-12-02.md` (D1, D2).
