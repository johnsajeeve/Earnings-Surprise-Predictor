# The one test read and the final report (3 December 2026)

Approved by John (decision C-79). Run by Claude. **Not rounded up or reworded after the read** (P3 quality gate): every number below is copied from `evaluation_report`, produced by `python -m earnings.report /data/tuning-2026-12-02 C-79 brier 1000 2026`.

## The read
- `test_read_log` row 1: read at 2026-12-03 20:32:30 UTC, job `report (C-79)`, the four frozen models, feature-set version `7bf08536c7c497a3`, **617 events** (2023 and 2024). The database allows no second row.
- Feature records for the 617 test-year events were made first, by the unchanged feature code under the frozen version (`earnings.test_records`, 1,234 records, none failed).
- 155 report rows written. Models scored on the 613 events that have a previous event for the same company; 4 left out for every model and baseline (MD-18).
- Fits counted before the read (MD-19): 208. Headline comparison named before the read (C-74 f, C-79): full minus tabular at T0, multiclass Brier score (lower is better), 1,000 resamples by event, seed 2026.

## Headline result

| Comparison | Estimate | 95% interval |
|---|---|---|
| Brier score, full model minus tabular-only model, T0 | **+0.0150** | 0.0024 to 0.0276 |

**The full model is worse than the tabular-only model** on the headline metric, and the interval does not include zero. Adding the transcript features did not improve the pre-call forecast on these test years; it made the probabilities slightly worse. A negative result is a valid result (Proposal 7, Product ML-06).

## Test-year results, T0 (pre-call forecast)

| Model | Accuracy | Weighted F1 | Three-class AUC | Beat vs miss AUC | Brier | Precision, top 20% |
|---|---|---|---|---|---|---|
| Tabular only | 0.519 (0.481 to 0.558) | 0.524 (0.486 to 0.564) | 0.719 (0.687 to 0.751) | 0.791 (0.747 to 0.834) | 0.588 (0.566 to 0.609) | 0.724 (0.642 to 0.805) |
| Full | 0.483 (0.444 to 0.524) | 0.487 (0.447 to 0.528) | 0.693 (0.661 to 0.728) | 0.782 (0.737 to 0.827) | 0.603 (0.580 to 0.624) | 0.642 (0.553 to 0.732) |
| Majority class | 0.413 (0.374 to 0.452) | 0.241 (0.203 to 0.281) | 0.500 | 0.500 | 1.175 (1.096 to 1.253) | 0.317 |
| Previous event's class | 0.498 (0.457 to 0.537) | 0.498 (0.457 to 0.538) | 0.616 (0.586 to 0.644) | not defined | 1.005 (0.927 to 1.087) | 0.488 (0.407 to 0.585) |

The baselines give one class with probability 1, so their Brier scores are not comparable in scale with a model's, and the beat-against-miss AUC of the previous-class baseline is not defined (an in-line prediction gives beat and miss both zero).

## T1 (post-call nowcast, never a forecast, C-17)

| Model | Accuracy | Three-class AUC | Brier |
|---|---|---|---|
| Full, T1 | 0.524 (0.483 to 0.564) | 0.732 (0.701 to 0.763) | 0.580 (0.558 to 0.600) |
| Tabular only (same model as T0) | 0.519 | 0.719 | 0.588 |

## Per class, T0 (MD-16)

| Model | Precision miss / in-line / beat | Recall miss / in-line / beat |
|---|---|---|
| Tabular only | 0.503 / 0.408 / 0.689 | 0.500 / 0.580 / 0.490 |
| Full | 0.475 / 0.385 / 0.611 | 0.467 / 0.523 / 0.466 |

Class shares of the test years: 2023 miss 0.315, in-line 0.276, beat 0.409; 2024 miss 0.285, in-line 0.298, beat 0.418.

## What this shows, and what it does not
- Both models beat the majority-class baseline on every metric. The tabular model's accuracy is 2 points above repeating the previous quarter's class, with overlapping intervals; its three-class AUC is clearly higher (0.719 against 0.616).
- The transcript features, as built (FinBERT tone, hedging, negation, forward guidance, of the earlier call at T0), did not add to the tabular features on this test.
- One test period (2023 and 2024), 100 companies, one label route (time-series SUE). Energy revenue includes hedging results (C-79). The FinBERT pretraining-cutoff check (MD-20) is not run: its date (D-22) is not known.
- The 2022 figures that chose the models were optimistic (all four models scored a 2022 log loss about 0.08 under a one-third guess); the test figures are the ones to report.

## After the read
- The four models are registered (`model_version`, ML-05: the report came first). Model cards: `audits/evidence/model-cards/`.
- **None is promoted**: the promotion gate (ML-06) needs a sign-off by a reviewer who did not build the models (D-09). Until then no real prediction is stored or served: the scoring task now refuses a model that has not passed the gate.
- The rows of the read are saved beside the frozen models on the data volume (`test_read_rows.json`), private, never committed.
