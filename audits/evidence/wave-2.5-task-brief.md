# Wave 2.5 task brief: EDA, class thresholds and feature report (29 November 2026)

For John. **Process miss:** the threshold figures and the feature report (`src/earnings/eda.py` and its tests) were written before this brief, against drift control 2. They freeze nothing and change no stored data.

## Entry

Waves 2.1 to 2.4 are PARTIAL and the third audit stands at FAIL. The speaker and Q&A rule is not yet applied; the thresholds do not depend on it, the Q&A rows of the feature report do and will change.

## Requirements

FE-31 (feature report and drift baseline), FE-06-AC2 (share of cut sentences in it), FE-32 (EDA notebook), LB-06 and VL-06 (class thresholds set on 2015 to 2021, frozen), TH-07 (10% a class a year), IG-19 (the label stage refuses validation and test years without a freeze record).

## Done without input

Class shares per year for six symmetric cut-offs and for thirds, and the feature report from the stored records. Every query is limited to 2015 to 2021, and a test plants later rows.

## Needed from you

1. **The class thresholds.** A pending value: nothing is frozen until you choose (`wave-2.5.md` has the figures and my recommendation). The label route also still needs your supervisor's agreement (D-01).
2. **A ThresholdFreeze table.** The database document lists it among tables not yet approved: thresholds, clip limits, window, frozen time, code version, append only. With it comes the refusal of IG-19.
3. **A notebook runner** for FE-32 (a new development dependency). I will check names, versions and licences before proposing the pins.
