# Threshold freeze (30 November 2026)

By Claude. Decision C-73. Brief: `threshold-freeze-brief.md`. Not audited by a fresh agent.

| | |
|---|---|
| Cut-offs | miss below -0.25, beat above +0.25, in-line between and on them |
| SUE clip limits (SRS-07: 1st and 99th percentiles) | -10.247 and +6.638 |
| Window, events | 2015 to 2021, 1,768 usable events |
| Record | the newest row of `threshold_freeze`; copy in `wave-2.5/freeze_record.json` |

- **Append-only:** the worker may not change or delete a row. A different value is a new row with its own reason; the same values again add nothing (checked on the real database).
- **IG-19:** without a record a full label build fails before writing; a build limited to the training years runs. Tested on synthetic rows, with 10 planted faults, all caught after one test was strengthened (it compared a function with itself).
- **The labels of 2022 to 2024** were already stored before this block existed (DR-47). They were not read for any analysis. The rebuild after the freeze was compared with the table before it by program, field by field, for equality only: no field of any event differs.
- **Open:** the supervisor's agreement to the label route (D-01).
