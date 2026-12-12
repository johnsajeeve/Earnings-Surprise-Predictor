# Task brief: Wave 3.5 part 1, registration, promotion gate and model card (2 December 2026)

Authority: C-75 (D-38 approved). SYNTHETIC artefacts, reports and sign-offs only. Nothing is registered or promoted on real data, because no model is trained on real data (C-73).

Requirements and checks: ML-05-AC1 (registration fails without the stored report), ML-06-AC1 (promotion checks report, test read and sign-off), MR-01-AC1 (inventory entry for every registered version), MR-02-AC1 (model card), ML-03 and MD-09 (checksum), MD-11 (calibration in the record).

Built: migration 0019 `model_version` (append-only; Product Section 11 row updated), `src/earnings/registry.py` (`register`, `check_promotable`, `model_card`), `tests/test_registry.py`.

Readings of mine, for John:
1. The version name is the training run's folder name.
2. "The comparison report exists" means evaluation_report has at least one row for the version. It does not check that the two naive baselines are in it; that belongs to the report job.
3. "The sealed test set was read" means test_read_log holds a row naming this model version.
4. "A reviewer who did not build the model" is checked by comparing the sign-off name with the owner name, ignoring case and spaces. A person under two names would pass.
5. `metrics` in model_version is copied from the stored report; `retrained_at` is the time of registration.

Not built: the serving switch (Wave 4), the report job that fills evaluation_report, the Prediction table and scoring task, the rolling outcome table (MR-04, Should).
