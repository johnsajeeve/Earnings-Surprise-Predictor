# Wave 2.3: tabular features (29 November 2026)

Status: **PARTIAL**. Built to the five rules of the task brief (C-71). Not independently audited. Started with the Phase 1 gate not met and the third audit failed; John deferred its main problems (C-71). No model uses any of this.

## What was built

`src/earnings/tabular.py`: revenue growth, gross and operating margin (FE-19, FE-20), the slope of the four latest earlier surprises (FE-21), surprise dispersion (Product FR-24), 63-session total-return momentum (FE-22). Each returns a value or a reason, with the dates behind it. No schema change; values are stored by Wave 2.4. EPS, fundamentals, prices and factors are read through their as-of functions, and the module is in the list the DB-09 test scans. CI now reports line coverage and fails if a feature module falls under 80% (EQ-09; D-54 h).

**Does it depend on the deferred problems?** No input here comes from transcript text. Two of them will matter when these features are used: which events are used (index membership, DR-46), and the 8 possibly late announcement dates (DR-48), which would move those events' cutoff. The functions take the cutoff as an argument and need no change for either.

## One change from the brief while building

The brief's rule 5 says the dispersion comes from the label's own inputs. A first version found the coming quarter from stored history alone, and a test showed that when the previous quarter is missing, the one before it can pass for it. The function now takes the end date of the quarter being announced, which a company's fiscal calendar tells in advance. No value of that quarter is read.

## On real data: 1,859 usable events of 2015 to 2021 (no later label read)

| Feature | Available | Main reasons it is not |
|---|---|---|
| Revenue growth | 1,407 | no revenue in the latest quarter 231; earlier revenue missing or not positive 152; no filing 63 |
| Gross margin | **674** | no gross profit reported 977; revenue missing or not positive 145 |
| Operating margin | 1,086 | no operating income 507; revenue missing or not positive 203 |
| Surprise trend | 1,714 | limited history 137; rests on a scale error 8 |
| Surprise dispersion | 1,859 | none |
| Price momentum | 1,722 | no prices 137 |

- Impossible results: none not finite; no filing, price or earlier event dated on or after its cutoff.
- **Dispersion equals the number the label divides by on all 1,859 events.**
- A separate calculation from the tables, for 60 random events (57 had the inputs for each of the three): revenue growth, operating margin and momentum agree on every one.
- Latest known quarter: median age 118 days, over 200 days on 15.
- 81 of 1,407 growth values compare revenue filed under two different tags (mostly the 2018 change of revenue standard). Their median size is 0.081 against 0.077 for the rest, and 3 are over 50% against 78 of 1,326. No sign of a break, which is not proof of none.

Revenue is missing in a large share of events. I have not examined whether other tags hold it.

## Planted faults

27 faults. First run: 21 caught, 6 passed. One cannot change any result (the latest quarter can never be a year before itself). Five showed real gaps in the tests; after a case for each, all 26 that can matter are caught.

## Checks

| Check | Result |
|---|---|
| FE-19-AC1, FE-20-AC1, FE-21-AC1, AC2, FE-22-AC1, AC2 | PASS on synthetic rows |
| EQ-09-AC1 | the CI step exists; its result is that of the CI run |
| FE-24-AC1, AC2 | NOT TESTED: no model, and nothing is stored yet |
| FE-26-AC1 | NOT TESTED: one test per registry entry needs the registry (Wave 2.4). Each feature here has a planted-later-record test |

## Limits

- `surprise_trend` counts events, so gaps in transcripts can stretch four events beyond a year (their dates are kept).
- Splits come from the same function the label uses, which reads the latest stored factor list and keeps those effective before the day.
- The surprise trend reads stored labels. Under D-54 (f) it is not run for events of 2022 to 2024 until thresholds are frozen.
