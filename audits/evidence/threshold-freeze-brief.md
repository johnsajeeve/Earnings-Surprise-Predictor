# Threshold freeze task brief (30 November 2026)

Written before the build. By Claude. Approved in outline by John on 30 November (C-73, D-56 b and c).

- **Serves:** IG-19-AC1, IG-19-AC2; Data LB-06, VL-06 (AC2: any change is logged); the clip limits of Product SRS-07; the `ThresholdFreeze` row of the Database document Section 9 and DB-17 (Product Section 11 updated in the same change); DB-08.
- **Files:** `src/earnings/thresholds.py` (new), migration 0017, `events.py`, `schema.py`, Product Section 11, tests.
- **Values:** cut-offs -0.25 and +0.25 on the window 2015 to 2021 (miss below, beat above, in-line between and on them). Clip limits: the 1st and 99th percentiles of the same window (SRS-07). No other value is chosen.
- **The refusal:** without a freeze record a full label build fails before it writes anything. A build limited to the training years runs, so that a new database can reach the freeze.
- **Open:** supervisor agreement to the label route (D-01). A later change is a new row with its reason; no row is edited.
- **Out of scope:** the class `label` column, sector features, any analysis of 2022 to 2024 labels.
