# Model card: 52109dc6ee9baaba

## Objective
Full model (transcript and tabular features), post-call nowcast (T1): predicts the class of the next earnings surprise (miss, in-line, beat) for S&P 500 companies. Research only, not investment advice.

## Data
- Trained on 1768 events announced 2015-01-13 to 2021-12-22; feature-set version 7bf08536c7c497a3.
- Split by announcement date: 2015 to 2021 train, 2022 validate, 2023 and 2024 test.

## Assumptions
- Classes (miss, in-line, beat) come from the frozen cut-offs on the surprise measure.
- Calibration: {"fitted_on": "2022 validation predictions", "method": "temperature", "temperature": 1.053434499139534}.
- Owner: John. Seed 2026. Artefact checksum 37f3e7738d393f9aab3eaef1cd2cecf9d00dbe13a4f6302c43f5a9d5adb1e084.

## Limitations
- The same 2022 rows chose the settings and fitted the calibration, so the 2022 figures are optimistic. The test years were read once.
- Class weights shift the class shares, and one temperature cannot undo that (DR-66).
- A negative result against the baselines is a valid result and is shown as it is.
- Not investment advice. The model predicts a class of earnings surprise, not a price move.

## Tests (stored report; each number links to its row in evaluation_report)
- T1 accuracy: 0.5237 (95% interval 0.4829 to 0.5644)
- T1 weighted_f1: 0.5278 (95% interval 0.4884 to 0.5683)
- T1 auc_three_class: 0.7315 (95% interval 0.7013 to 0.7630)
- T1 auc_beat_against_miss: 0.8107 (95% interval 0.7695 to 0.8527)
- T1 brier: 0.5798 (95% interval 0.5583 to 0.6001)
- T1 precision_at_top_20: 0.7073 (95% interval 0.6260 to 0.7886)
- T1 log_loss: 0.9663
- T1 precision:miss: 0.5314
- T1 recall:miss: 0.5054
- T1 f1:miss: 0.5181
- T1 precision:in-line: 0.4138
- T1 recall:in-line: 0.6136
- T1 f1:in-line: 0.4943
- T1 precision:beat: 0.6780
- T1 recall:beat: 0.4743
- T1 f1:beat: 0.5581
- T1 brier_uncalibrated: 0.5788
- T1 log_loss_uncalibrated: 0.9643
- T1 n_full: 613.0000
