# Wave 2.4: feature registry, prediction points and versioning (29 November 2026)

Status: **PARTIAL**. Storage is not built. Not independently audited. Brief: `wave-2.4-task-brief.md`. Built the same session on John's instruction to do what needs no input.

## What was built

`src/earnings/feature_registry.csv` (30 columns: 6 tabular at both points, 12 text features of the earlier call at T0 and 12 of the event's own call at T1; 18 at each point), `src/earnings/features.py` (the check of the registry, the feature-set version, and one record per event and point), and the T1 reader of sentiment surprise. Nothing is stored. No schema change.

## Real data

All 1,768 usable events of 2015 to 2021 have their calls counted under the current rules. On 150 of them, drawn at random, both records built with no failure. A second build was identical every time; no T0 record used the event's own call; every T0 call was the same company's and dated before the cutoff day; every empty value had a reason code. Version `76c23b695b679db4`.

Available out of 150 at T0: surprise dispersion 150, revenue growth 113, operating margin 83, gross margin 54, surprise trend 142, momentum 142, the sentiment, uncertainty, negation and guidance features 148, the Q&A features 145, sentiment surprise 137.

**The Q&A features rest on speaker roles and a Q&A start that are known to be wrong in part** (DR-42, DR-43). A change to them gives a new version.

## Checks

| Check | Result |
|---|---|
| FE-23-AC1, FE-26-AC1, FE-27-AC1, FE-28-AC1, AC2, SR-02-AC1, AC2 | PASS on a synthetic company in which every column has a value |
| FE-24-AC2 | NOT TESTED as written (nothing is stored); the records hold no zero for a missing value (tested under FE-24) |
| FE-29-AC1, VL-02-AC1, AC2 | NOT BUILT: need stored records (D-55 d) |
| FE-24-AC1, FE-25-AC1, FE-30-AC1 | NOT BUILT: need a model, a fitted transformation, a test-read log |

FE-26-AC1 asks for one passing test per registry entry. It is one test that plants later records of every kind (calls on and after the day, an event whose EPS was filed on the day, filings and restatements, EPS, a price factor and prices from the session on) and checks all 30 columns, each of which has a value beforehand.

## Planted faults

12 leaks and faults planted in the record builder and its readers; all caught. A control change with no effect was correctly not caught.
