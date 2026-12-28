# Wave 2.4 task brief: feature matrix, registry and versioning (29 November 2026)

For John. He asked on 29 November to start the wave and do what needs no input from him. Written before the build.

## Entry

Waves 2.1 to 2.3 are PARTIAL and the third audit stands at FAIL. Fixes (a), (b), (c) and (e) are applied; the speaker and Q&A fix (d) is drafted and not applied, so the Q&A features here will change. The version fingerprint is what keeps old and new values apart. No model is trained.

## Built now (no input needed)

| Requirement | What |
|---|---|
| FE-27, SR-02 | `src/earnings/feature_registry.csv`: every feature with its group, definition, unit, source, as-of rule, prediction-point tag, missing-value rule and code. A column that is not registered, or has no source, fails |
| FE-23 | Two prediction points. Features of an earlier call are tagged T0, features of the event's own call T1 only, tabular features both. A T0 record holds nothing from the event's own transcript, and stores the date of the earlier call it used |
| FE-24 (part) | Unavailable is NULL with a reason code, never zero |
| FE-28 | The feature-set version: a fingerprint of the registry, the source of every module that computes a value, the FinBERT revision, the spaCy model, the word list and the negation, guidance and safe-harbour rule versions |
| FE-18 | The T1 form of sentiment surprise (the event's own call against the four before it) |
| FE-26 | One planted-later-record test covering every registry entry, on a synthetic company where every feature has a value before anything is planted |

No value is pending in `pending_values.md` for these. No schema change.

## Not built: needs your yes

**Storing the feature records (FE-29, DB-05, DB-12, VL-02).** DB-05 asks for one record per event, feature-set version **and prediction point**. Product Section 11's FeatureVector has `event_id`, `feature_set_version`, `features`, `computed_at`: no place for the prediction point. **Proposal:** a table with those four fields plus `prediction_point`, unique on event, version and point, and Section 11 updated to match. Then storing, the rerun check and the 30-event replay can be built.

## Not buildable yet

FE-25 (no transformation learns anything from data yet), FE-30 (there is no test-read log until Wave 3.4), FE-24-AC1 (needs XGBoost), FE-31 and FE-32 (Wave 2.5).

## Limits that apply

Under D-54 (f), features are computed on real data only for events announced up to 2021: the surprise trend reads earlier labels.
