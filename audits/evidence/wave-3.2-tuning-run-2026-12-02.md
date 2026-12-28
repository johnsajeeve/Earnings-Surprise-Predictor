# Tuning run on real data, 2 December 2026 (C-73, C-74, C-77)

Run by Claude with John's go-ahead ("go ahead and run the tuning"). Command: `python -m earnings.tune /data/tuning-2026-12-02` in the worker image. Output stays on the data volume and is not committed: `frozen.json`, `variants.jsonl`, the four chosen models.

## What it read
Training rows (announced 2015 to 2021, 1,768 events) and the validation year (2022, 299 events), at feature-set version `7bf08536c7c497a3`, thresholds -0.25 / +0.25 frozen on 30 November. No row of 2023 or 2024 was read. The test set is untouched and the one test read has not happened.

## What it did
- The approved plan (`src/earnings/tuning_plan.json`, written 1 December, seed 2026, SHA-256 `811a0675...a4b`): 50 shared random draws, up to 1,000 rounds, stopping after 50 rounds without a lower 2022 log loss; for the tabular and full models at T0 and T1.
- Ledger (MD-19): **208 fits counted**: 200 tuning fits, 4 refits of the chosen models and 4 temperature fits. Ledger SHA-256 `88bb8102...b20`. (The ledger holds its own fit counts only. Earlier fits on synthetic rows are not part of it.)
- Frozen at 20:12 UTC; a second run into that folder is refused.

## What was chosen, and how it scored on 2022
2022 log loss, which is also the data the choice was made on, so these figures are optimistic (the code's own stated limit). A model that gave every class one third would score 1.0986.

| Model | Point | Trial | Rounds | 2022 log loss | after temperature | Temperature |
|---|---|---|---|---|---|---|
| Tabular only | T0 | 8 | 68 | 1.0235 | 1.0235 | 1.005 |
| Full | T0 | 5 | 84 | 1.0088 | 1.0088 | 1.027 |
| Tabular only | T1 | 8 | 68 | 1.0235 | 1.0235 | 1.005 |
| Full | T1 | 26 | 379 | 1.0134 | 1.0131 | 1.053 |

The tabular model has no transcript feature, so its T0 and T1 results are the same model (same file hash). All four chosen configurations use class weights.

## What this does and does not show
- The temperatures are all close to 1: the fitted models were already about as confident as 2022 supports, so calibration changed almost nothing.
- All four 2022 losses sit about 0.08 to 0.09 under the one-third baseline. The full model at T0 is 0.015 under the tabular model. That is a 2022 comparison on data both models were tuned on; it says nothing yet about the test years. The headline comparison (full against tabular at T0, with its bootstrap interval) is made only at the test read.
- DR-66 applies: all four chosen fits are class-weighted, and each temperature is fitted on unweighted 2022 rows.

## Not done
No model was registered (the report comes first, ML-05), no SHAP was run on real data, no test row was read.
