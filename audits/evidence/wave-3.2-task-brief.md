# Task brief: Wave 3.2, tuning, calibration and freezing (1 December 2026)

Part 1 and, after John's answers of 1 December (C-74), the search, calibration and freeze are built, on synthetic rows. D-42 (b) and (e) stay open (Wave 3.3). Nothing is run on real data: no model is fitted on real data until John has been told (C-73).

## Requirements and checks

MD-05 (tune on 2022 only; MD-05-AC1 to AC3), MD-08 (freeze before the test read), MD-10 and MD-11 (calibrated confidence), MD-19 (every fit is counted). Related: MD-04 (weighting is one variant), ML-02, TR-02, TR-05.

## Open decision

D-42 covers (a) three classes, (b) SHAP on the predicted class, (c) temperature scaling, (d) the search space and number of trials, (e) 1,000 bootstrap resamples, (f) the multiple-testing method. This wave needs (a), (c), (d) and (f).

## Part 1: does not depend on D-42 (built now, synthetic rows only)

| What | Requirement text it rests on |
|---|---|
| A loader that hands tuning the training and 2022 rows and nothing later | MD-05, ML-02 |
| One fit with early stopping on the 2022 log loss. The most rounds and the patience must be given; there is no default | MD-05: "Early stopping uses the 2022 log loss and counts as part of tuning" |
| A ledger with one line for every fit, written before the fit starts, so a failed fit counts too | MD-19: "Every model fit counts as a variant" |

Files: `src/earnings/tune.py`, `tests/test_tune.py`, `.github/workflows/ci.yml` (worker job). No new dependency, no table.

Tests: a 2023 row given to the loader's database or to the fit is refused or not read; log loss against a hand-calculated value; the stopped model has the rounds with the lowest 2022 loss; every fit, a failing one too, is in the ledger.

## Part 2: waits for D-42

The search itself, temperature scaling, the freeze of the chosen configuration, and the multiple-testing statement. Also then: feature records for 2022 are needed (records are made up to 2021 today), which is a one-line change to be shown with part 2.

## Proposal for D-42 (d), (c) and (f). Nothing here is approved

These are my recommendations from general practice. I have not tested any of them on this data, and I have not done a new literature search for them.

**Why small:** there are about 1,768 training events up to 2021, and one validation year. A large search would mostly fit the noise of 2022.

**Method:** random search over the values below, with a fixed seed, **50 trials** for each model compared. The same 50 draws are used for the tabular and the full model, at T0 and at T1: 200 fits in all.

| Setting | Values |
|---|---|
| max_depth | 2, 3, 4, 5 |
| learning_rate | 0.01, 0.03, 0.05, 0.1 |
| min_child_weight | 1, 5, 10, 20 |
| subsample | 0.6, 0.8, 1.0 |
| colsample_bytree | 0.6, 0.8, 1.0 |
| reg_lambda | 1, 5, 10 |
| reg_alpha | 0, 0.1, 1 |
| gamma | 0, 0.5, 1 |
| class weighting (MD-04) | on, off |
| rounds | up to 1,000, stopping after 50 rounds without a lower 2022 log loss |

**Choice of model:** the lowest 2022 log loss.

**Calibration:** one temperature for each chosen model, fitted on its 2022 predictions. Limit to state in the report: the same 2022 rows choose the model and fit the temperature, so the 2022 figures are optimistic. The test years are untouched by both.

**Multiple testing:** name one headline comparison before the test read (full against tabular at T0), and give its bootstrap interval. If more headline comparisons are named (for example T1), correct across the named ones with the Holm method. State the total number of fits from the ledger. The stricter alternative, a Bonferroni correction across all fits, would make almost any difference impossible to show with this amount of data.

## Out of scope

Training on real data, the test read, SHAP and the metrics report (Wave 3.3), the ModelVersion table (Wave 3.5).
