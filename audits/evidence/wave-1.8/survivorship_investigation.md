# Wave 1.8: investigation of the survivorship gap (VL-05, TH-06), 28 November 2026

TH-06 (C-57): the gap is the equal-weighted universe's yearly total return minus that of the equal-weighted index fund `RSP`, averaged over 2013 to 2024; above 2.0 points it is investigated. It is **3.29 points**, so it is exceeded. Made from the stored prices only. No outside call. No second price source was used.

| Question | Result |
|---|---|
| Yearly gaps, points, 2013 to 2024 | -0.9, 3.7, -0.1, 5.9, 6.0, -4.4, 8.1, 3.9, 4.1, -2.8, 8.9, 7.1 |
| Mean, median, standard deviation, standard error | 3.29, 4.04, 4.35, 1.26. Above zero in 8 of 12 years. Mean over standard error 2.6, which treats the years as independent |
| Without the largest year | 2.79 |
| One company? Leave each one out | 2.92 to 3.64. Largest single effect 0.37 (AMD). No one company explains it |
| A gross price or split error? | Company-years above +150% or below -70%: AMD 2016 +295%, Devon 2021 +196%, Meta 2023 +194%, Royal Caribbean 2023 +162%, Skyworks 2014 +156%, Targa 2015 -73%. They are not checked against a second source, and removing any one company does not close the gap |
| Companies still in the index (62.8 names a year on average) | gap +3.98 |
| Companies since removed that have prices (7 companies, 4.1 names a year) | gap -8.22 |
| Sample noise: 100 random halves of the 83 priced companies | mean gap 0.72 (lowest), 1.93 (10th percentile), 3.16 (median), 4.82 (90th), 5.99 (highest) |
| Companies in the universe since removed / without prices | 23 / 16 |

## Why the 16 without prices left (membership source's wording)

Acquired or taken private: Activision Blizzard, Ansys, FLIR, Hospira, Keurig Green Mountain, Pall, People's United, St Jude Medical, Walgreens Boots Alliance, Whole Foods. Market value: HollyFrontier, Nordstrom. Failure: SVB Financial. No usable reason in the source: Dun & Bradstreet, Precision Castparts, QEP Resources. Several left in 2025, after the target years.

## What can and cannot be said

- **Consistent with survivorship, not shown to be it.** The removed companies that have prices did much worse than the fund, so leaving removed companies out can raise the universe's return.
- **The direction of the missing 16 is unknown.** Most were acquired, and their returns before leaving may differ from those of the priced removed companies, which mostly left for market value. Their effect is not estimated, because any figure would be a guess.
- **Chance is also large here.** Random halves of the sample range over about five points. The 100 companies are also not the index: the fund holds about 500.
- **The cause is not established.** It cannot be settled with the stored data. It would need prices for the missing companies (for example CRSP, D-50) or the whole index.

## What it affects

Price momentum and any outcome return are computed on a set that is missing removed companies and ran about 3 points a year ahead of the fund. The label is built from EPS and uses prices only through split factors. Reports must say that price-based results cover the priced companies only (C-50, FE-24).
