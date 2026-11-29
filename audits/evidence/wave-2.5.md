# Wave 2.5: threshold figures and feature report (29 November 2026)

Status: **PARTIAL**. Nothing is frozen. Brief: `wave-2.5-task-brief.md` (written after the code; see there). Not audited by a fresh agent. All figures use usable events announced 2015 to 2021; no label of a later year was read.

## Class thresholds (1768 events)

SUE: median +0.190, quartiles -0.293 and +0.978. It leans positive.

| Cut-offs | Lower / upper | Miss / in-line / beat, all years | Smallest class in any year | Years and classes under 10% |
|---|---|---|---|---|
| plus or minus 0.25 | -0.250 / +0.250 | 26.0% / 26.3% / 47.7% | 12.1% | none |
| plus or minus 0.5 | -0.500 / +0.500 | 20.0% / 42.3% / 37.7% | 8.7% | 2017 miss 8.7% |
| plus or minus 0.75 | -0.750 / +0.750 | 15.9% / 53.6% / 30.5% | 6.5% | 2017 miss 6.5%, 2021 miss 8.5% |
| plus or minus 1.0 | -1.000 / +1.000 | 13.2% / 62.4% / 24.4% | 6.5% | 2017 miss 6.5%, 2021 miss 7.1% |
| plus or minus 1.25 | -1.250 / +1.250 | 11.5% / 68.0% / 20.5% | 6.1% | 2017 miss 6.1%, 2019 miss 9.6%, 2021 miss 6.4% |
| plus or minus 1.5 | -1.500 / +1.500 | 10.0% / 73.5% / 16.6% | 4.8% | 2017 miss 4.8%, 2019 miss 7.8%, 2020 beat 7.7%, 2021 miss 5.3% |
| thirds of the training window | -0.073 / +0.631 | 33.3% / 33.4% / 33.3% | 19.0% | none |

- Plus or minus 1, the example in the SSOT, leaves misses under 10% in 2017 and 2021.
- Only plus or minus 0.25 and thirds keep every class at 10% or more in every year.
- **Recommendation: plus or minus 0.25.** It is a fixed, symmetric threshold, as the SSOT words it, and it meets TH-07 in every year. Its cost: misses and in-line are about a quarter each and beats nearly half, and "in-line" is a narrow band. Thirds balance the classes exactly but call a surprise below -0.07 a miss while one up to +0.63 is in-line, which is hard to explain. LB-06 also allows plus or minus 0.5 with 2017 listed.
- No model was fitted, so nothing here shows which choice predicts better.

## Feature report (version `90c4e907d62f52ef`)

`wave-2.5/feature_report.json`: for both points and all columns, by year: events, unavailable share, mean, standard deviation and reasons; the 2015 to 2021 figures are the drift baseline. 1,203,091 sentences of calls to 2021, 0 cut for the model (FE-06). Largest unavailable shares at T0: gross margin 63.8%, operating margin 41.5%, revenue growth 25.0%, sentiment surprise 9.8%, momentum 7.7%. Not by sector: no dated sector history. The Q&A columns rest on the speaker rule that is to be changed.

## Not done

The EDA notebook (FE-32), the frozen record (LB-06-AC1), the log of changes after a freeze (VL-06-AC2) and the refusal of IG-19.
