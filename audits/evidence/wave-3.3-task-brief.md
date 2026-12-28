# Task brief: Wave 3.3, metrics, baselines and intervals (2 December 2026)

Part 1 is built on synthetic fixtures. SHAP and the bootstrap count wait for John. Nothing is run on real data: no model is fitted on real data and no test row is read (C-73, C-74).

## Requirements and checks

MD-10-AC1, MD-15-AC1, MD-16-AC1, MD-17-AC1, MD-18-AC1. Related: TR-01, TR-06, FR-06, MD-19 (the multiple-testing statement is Wave 3.4).

## Open decisions this wave cites

- D-42 (b): SHAP and direction on the predicted class (MD-12, MD-13, MD-14). Open. **Not built.** The MD-12 text already says predicted class, but D-42 lists it as pending, so it waits for John.
- D-42 (e): number of bootstrap resamples (MD-17, proposed 1,000). Open. The interval code takes the number as a required argument with no default, as train.py does for hyperparameters. No run states a number until John answers.

## Part 1: built now (new `src/earnings/metrics.py`, `tests/test_metrics.py`)

| What | Requirement |
|---|---|
| Predicted class and confidence (largest calibrated probability) | MD-10 |
| Accuracy, weighted F1, three-class one-against-rest macro AUC, beat-against-miss AUC from the same probabilities, Brier, precision at the top 20%, confusion matrix | MD-15 |
| Per-class precision and recall, class shares | MD-16 |
| Bootstrap interval by event, fixed seed, number of resamples required | MD-17, TR-01 |
| Majority-class baseline, previous-event-class baseline, the list of events with no previous event | MD-18, TR-06 |

Tests: every metric against a five-event table worked out by hand (in the test file); the bootstrap run twice gives the same bounds; it resamples whole events.

## Readings I made where the text leaves room (John to confirm or change)

1. **Brier** is the mean over events of the sum over the three classes of (probability minus 0/1)^2. It runs from 0 to 2. This follows MD-15 ("mean over events of the squared differences across the three class probabilities"). It is not the per-class average that divides by three.
2. **Weighted F1** weights each class's F1 by its number of true events. A class with no predictions and no true events counts F1 as 0.
3. **Ties.** The predicted class on equal probabilities is the lowest class index (miss, in-line, beat). In the top 20%, equal confidences are ordered by position in the input, and the count is the next whole number up (ceil of 0.2 times the events).
4. **Events with no previous event** (MD-18: "handled the same way for every model"): read as left out of the comparison rows for every model, and counted and listed. If you want them kept in the models and given no baseline, say so.
5. An undefined AUC (a class with no events, or all events of one class, in a resample) is skipped in a bootstrap draw. The interval reports how many draws were skipped.

## Out of scope

SHAP and global importance (D-42 b), the choice of resample count (D-42 e), training the full model on real data, the test read and report (Wave 3.4), the Holm step (no further comparison is named yet).
