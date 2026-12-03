# Task brief: the evaluation report job, on synthetic data (2 December 2026)

Authority: C-75, C-77, C-78. Built and tested on SYNTHETIC events and probabilities. **Not run on real data.** The job reads the test years once, so it is not run until John gives written approval of that specific read; it refuses without a decision id (`approval`), and refuses synthetic input.

Requirements and checks: MD-15-AC1, MD-16-AC1, MD-17, MD-18-AC1 (both baselines and the exclusion count in the table), MD-11-AC2 (both Brier scores), MD-19-AC1 (count of fits and the headline comparison), MD-08-AC2 and ML-02 (one read), MD-21 (stored report), TR-01, TR-06, FR-06, SC-04.

Built: `src/earnings/report.py` (`build`, `predict_all`, `write_rows`, `run`, command `python -m earnings.report FROZEN_DIR APPROVAL_DECISION HEADLINE_METRIC RESAMPLES SEED`), `tests/test_report.py` (api image), `tests/test_report_models.py` (worker image). 11 planted faults, one survived the first round (sign of the headline difference), test added, all caught.

What the job writes, for T0 and T1: the six metrics with 95% bootstrap intervals and the log loss for each of the four chosen models and for both baselines on the same events; per-class precision, recall and F1; class shares by year; Brier score and log loss before calibration; the number of events scored and left out; the number of fits (208) and resamples; and, at T0, the full-minus-tabular difference in the headline metric with its interval.

**Open: the headline metric.** The decision (C-74 f) names the comparison (full against tabular at T0) but not the metric. The job takes it as a required argument. I suggest the multiclass Brier score, because it uses all three probabilities and has no tie or threshold choice, but that is John's decision, to be made before the test read.

Readings of mine: the models are scored on the events that have a previous event (the 3.3 reading, now confirmed); the previous-event class for a test event can come from a training, validation or earlier test event; the per-class table gives point values without intervals; one resample count and seed for every interval (1,000 and a fixed seed are the approved values, the seed is not yet chosen: C-75 gave 1,000 only).

Not built: the cutoff check inputs (needs D-22), the Prediction table and scoring task, the evidence page that reads the stored report (Wave 4.3).

## Added 3 December 2026: the scoring task (MD-22), on synthetic data

`src/earnings/scoring.py` and the task `earnings.score_predictions`: a registered model with a stored temperature scores every event that has a feature record at its version and point and no prediction from that model, and stores the class, calibrated probabilities, confidence, the three largest SHAP values of the predicted class, the versions and the as-of times. A second run adds none. A T0 record with any input dated on or after the cutoff day stops the run before anything is stored (FR-22). Tests: `tests/test_scoring.py` (api image, the model step replaced), `tests/test_scoring_models.py` (worker image, a synthetic model). 9 planted faults, 3 survived the first round (the per-model filter, the conflict guard, the order check), tests added, all caught. Not run on real data: no model is registered, because the report must come first (ML-05).
