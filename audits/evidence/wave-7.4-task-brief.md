# Task brief: Wave 7.4, optional cloud (12 December 2026)

**Requirements:** Data SR-03 (SR-03-AC1, AC2); Licensing LC-04; Deployment DP-11 to DP-15; Project-Wide DO-02.
**Decisions:** D-15 is £0 and D-44 is Option A, local only plus a recorded demo (C-89). No cloud resource is created, so DP-11 to DP-20 ("if cloud is used") do not apply now. D-18 (transcript licence) is open.

## Build now (no open value)
1. `src/earnings/demo_bundle.json`: the ids of the datasets a public demo may carry. Only classes that may be deployed: EPS actuals, announcement times, fundamentals, company identifiers, index membership.
2. In `earnings/licensing.py`: list the bundle with each source and licence, and fail on any violation (`python -m earnings.licensing bundle`). The refusal rule exists already (LC-04).
3. Real tests for SR-03-AC1 and AC2 in place of the two placeholders.

## Waits for John (not built, not defaulted)
- **The recording.** The dashboard shows cited transcript sentences, and the transcript source has licence class "unclear" (D-18), so a public video of real explanations would publish them. Options: (a) record with SYNTHETIC data, clearly labelled (recommended); (b) record real predictions and show no transcript sentence; (c) keep the recording private for the examiners. There are no real predictions or explanations yet (D-09, SP-04), so (a) is also the only one possible today.

## Out of scope
Cloud accounts, ADR 0003 (DP-11 applies before a cloud resource), share-alike data in the bundle.

## Tests
`tests/test_licensing.py`: the committed bundle has a register row, source and licence for every id and no violation; a bundle with a restricted, unclear, share-alike or unregistered id fails, and the command exits 1.
