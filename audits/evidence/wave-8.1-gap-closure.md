# Gap closure, 25 December 2026 (decision C-91 and the follow-up request)

John asked for: the 148 NOT IMPLEMENTED checks implemented; the NEEDS MEASUREMENT checks given a recommended measurement and implemented; the NEEDS PERSON checks listed; the BLOCKED checks explained; the one environment check run against the repository. This file is the record. The numbers are those of the generated test matrix at the time of writing (`audits/test_matrix.md`).

Status after this pass (matrix, 25 December): NOT IMPLEMENTED 106 (was 148), NEEDS MEASUREMENT 53 (was 56), BLOCKED 4 (was 7), NEEDS PERSON 36, NEEDS ENVIRONMENT 11. Full suite 721 passed, 0 failed.

## 1. The 36 checks that need a person

Hand them back with the evidence named in the right-hand column and I record them. None can be done by me: each is a sign-off, a hand check, an approval or a setting on GitHub.

| Check | What it needs | Evidence to give me |
|---|---|---|
| EX-05-AC1 | A second person labels the explanation sample; agreement statistic computed | The labelled sheet (I draw the 150-prediction sample and compute the statistic) |
| SM-08-AC1, SM-08-AC2 | Usability study: all complete journey J1 unaided; time for J2 | Study notes, after ethics (ET-01) |
| DV-04-AC1 | A reviewer note on every flagged row, before dataset sign-off | Reviewer notes |
| GS-01-AC1 | Dataset sign-off before training | Dated sign-off |
| SR-05-AC1 | Written answer or dated refusal from the library or publisher, or a decision-log entry that no request was made | The email, or a decision |
| VL-09-AC1 | Hand check of segmentation, error at or below 2% | Hand-checked sheet (I draw a fresh one) |
| VL-12-AC1 | 28 of 30 consensus estimates agree within 1 cent or 1% | Hand-checked sheet |
| ASM-01-AC1 | Traceability matrix reviewed at submission | Your review |
| ASM-02-AC1 | Claim checklist complete before submission | Your review |
| ASM-03-AC1, ASM-03-AC2 | Novelty register entry for each claim; unverified planning-note claims marked | Your review |
| ASM-04-AC1 | Summary reviewed at SS-03 | Supervisor meeting record |
| ASM-05-AC1, ASM-05-AC2 | Change entry (SS-04) exists; methodology section cites it | Your writing |
| ASM-06-AC1, ASM-06-AC2 | Methodology and results tables name the label route; checklist has the column | Your writing |
| EQ-03-AC1 | Branch protection on in GitHub settings | Settings screenshot |
| ET-01-AC1 | Ethics approval reference | The reference (D-16) |
| ET-02-AC1, ET-02-AC2 | Documents on file; retention date recorded | The documents |
| ET-05-AC1 | Unit lead's written confirmation of the tier and declaration format | The email (D-17) |
| PD-01-AC1 | Capacity check recorded at each milestone | Your entry |
| PD-02-AC1, PD-06-AC1 | Drop-order list dated and approved at SS-03 | Supervisor meeting record |
| PD-03-AC1 | Milestone checklist signed off | Your sign-off |
| PD-04-AC1 | Decision-log entry for each slip | Your entry, if any slip |
| PD-05-AC1 | Dated review entries | Your entries |
| SC-03-AC1 | Review checklist includes the five items | Your review |
| SP-02-AC1 | Review checklist signed off before release | The independent reviewer (D-09) |
| SP-04-AC1 | Register entry for each provider (third-party terms read) | Your reading, and the $5 prepayment decision |
| SS-01-AC1, SS-02-AC1 | Action list for each supervisor meeting; each item closed or dated | The meeting notes |
| SS-02-AC2 | No requirement document holds its own open-decision list | Your read (I can check the text; the meaning is yours) |
| SS-04-AC1 | Change log complete | Your review |
| IG-18-AC1 | 50 hand-labelled calls, at least 95% of boundaries correct | A fresh sheet I draw; you or a helper label it |

## 2. The checks that were BLOCKED

| Check | Why it was blocked | State now and how to resolve |
|---|---|---|
| MD-11-AC1 | Waited for D-42, which C-75 closed | **Done.** Calibration parameters are stored in the ModelVersion record and the registration test now carries the check |
| SV-10-AC2 | Waited for D-43, closed by C-79 | **Done.** The Redis-down test (request passes, warning logged) now carries the check |
| DP-13-AC1 | Waited for D-18 | **Done.** The demo bundle check (Wave 7.4) lists each source and licence and fails a personal-use source |
| AG-24-AC1 | The protocol file needs the thresholds of D-06, still open | I can write the protocol with the sample (150, 50 per class, C-89) and the metrics now, leaving the D-06 numbers as named blanks. I did not: a protocol with blanks is not "fixed before the run". Close D-06 (supervisor), then I write and date it |
| SS-03-AC1 | Sign-off record of the document approvals (D-40, D-46) | Say "approved" for D-40 and D-46 and I record it in the decision log |
| DP-11-AC1, DP-12-AC1 | Wait for a cloud choice | D-44 chose local only, so no cloud resource exists and ADR 0003 and a budget alert are not applicable. They become live checks only if you choose a cloud host. Recommended: leave as they are |

## 3. NEEDS MEASUREMENT (56): recommended measurements

Grouped by what the measurement needs. "Now" means I can run it without anyone.

| Group | Checks | Recommended measurement | Can run |
|---|---|---|---|
| Already measured, now carried by the real test | SV-09-AC1, OR-01-AC1, DP-14-AC1 | The load-test, restore and rollback records of Wave 7.3 | Done |
| Hand-check samples | AE-02-AC1, FD-01-AC2, PX-01-AC1, TX-03-AC1, TX-06-AC1, VL-08-AC1, VL-11-AC1, VL-12-AC2 | A seeded random draw with the sample size in the check, written to a sheet; someone compares with the filing or a second source; I score it | Draw: now. Compare: a person |
| Reports needing the one sealed read of 2023 to 2024 | SM-01 to SM-07 (all), FR-25-AC1, FR-26-AC1, FR-26-AC2, FR-27-AC1 to AC4, EX-03-AC1, SRS-13-AC1, AG-25-AC1, AI-02-AC1, AI-03-AC1 | Run `python -m earnings.report` once, after the reviewer (D-09) is in place and you approve the read in writing (ML-02). Report T0 and T1 separately with intervals | Blocked on D-09 and your approval |
| Operational | NFR-02-AC1 (explanation p95 under 10 s), NFR-09-AC1 (backfill within 24 h), IG-04-AC1 (longest task inside the redelivery timeout) | The full 100-company run in progress records task times; the explanation latency needs 20 paid Gemini calls | Full run: running. Latency: needs the prepayment |
| People | NFR-08-AC1 (375 px), NFR-13-AC1 (first prediction in five minutes), UI-05-AC1 (keyboard walkthrough), SM-08 | One person, a phone-width browser window, a timer | A person |
| Data quality | LB-08-AC1, VL-05-AC1, VL-07-AC1, VL-10-AC1 to AC5, SR-10-AC1 | LB-08: compute the three label measures on the stored events. SR-10: read the daily-run log from `ingestion_run`. VL-10: needs the paid or free consensus source tests (VL-10 says only a test can tell) | LB-08, SR-10: now (next tranche) |

## 4. NOT IMPLEMENTED: what was done and what is left

Done in this pass (each now has a real test): see the commit message and `audits/test_matrix.md`. Left, with the reason:

| Group | Checks | Reason |
|---|---|---|
| Sector scoring | EP-02, ER-08, ER-10-AC2, FR-12, SCR-07, SRS-01 to SRS-13, SEC-01, SEC-02, UI-04, TR-04 (sector part) | Switched off by C-29: no dated sector history exists. Building it needs a source (for example Compustat via WRDS) or your reversal of C-29. SRS-14 and ER-09-AC2 (the off state) are done |
| Cloud | DP-15 to DP-19, OR-02-AC2 | Not applicable while D-44 is local only |
| Need a decision before code | AG-02-AC1 (a separate database role for the agent, which the worker role now cannot be), DP-08-AC1 (what the "commit" field holds and how the build learns it), TR-02-AC1 (the wording of the multiple-testing method), MR-04 to MR-06 (new monitoring tables), TH-xx (D-06 values) | Change control or an open value |
| Need GitHub or a clean machine | EQ-01-AC1, EQ-04-AC1, DP-08-AC2, DP-06-AC1, SV-16-AC1 | Branch protection, a fresh clone, pushed tags, and the CI secret scan |
| End of project | DO-02-AC1, DO-03-AC1, ET-03-AC1, SC-01-AC2, SC-04-AC1 | They are checked at submission |
| Buildable, not yet built | ER-04, ER-06-AC2, FR-07-AC1 to AC3, FR-10, FR-11-AC1, FR-18-AC3, FR-21-AC1, FR-23-AC1, FR-24, FR-28, CE-03 to CE-06, LB-07, UI-01 to UI-03, UX-02, IG-07 (Alpha Vantage half), IG-09, MD-02, MD-21, MD-24 to MD-27, DB-14, VL-03, VL-04, AE-03-AC2, DV-02-AC2 | Next tranche |
