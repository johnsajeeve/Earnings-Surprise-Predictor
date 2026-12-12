# Fixes of the third audit's main findings, 29 November 2026

John: "fix main problems whatever u can without needing input from me". By Claude. **Not independently audited.**

| Audit finding | State now |
|---|---|
| F5 events outside index membership (D-54 a) | **Fixed.** See below |
| F4 forward-guidance years (b) | **Fixed** in the approved forms |
| F3 disclaimers counted (c) | **Partly fixed.** The approved rule is applied; it misses a common wording. Needs John (D-55 a) |
| F11 surprise window (e) | **Fixed** |
| F1, F2 speaker roles and Q&A start (d) | **Drafted and measured. Nothing changed.** Needs John (D-55 b) |
| F6 no freeze gate (f) | Not built, as approved: it comes with Waves 2.5 and 3.2. No analysis read labels of 2022 to 2024 in this work (see the note on the event rebuild) |
| F7 possibly late announcement dates (g) | **Read.** Two dates are a day late. Any change needs John (D-55 c) |

A rebuild of the events recomputes every stored label, including 2022 to 2024. That is the pipeline's own step; no figure from those labels was used to decide anything.

## Later on 29 November (C-72)

- **Safe harbour, rule version 4** (approved): marks updated on all 3,394 calls, 119 sentences changed, nothing rescored. No prepared sentence holding an approved form counts. **Disclaimer-like wording searched widely still counts in 617 sentences of 458 calls**; some may be ordinary speech. F3 stays partly fixed.
- **Reviewed releases** (approved): `src/earnings/linked_releases.csv`, four events. 4 calls relinked, a second run changed none. After the events were rebuilt, only those four events changed: release number and time on all four, and the announcement date of IBM (to 19 January 2016) and ANSYS (to 26 February 2020). No label value changed. The three further close filings the audit listed were not read.
- **Speaker rule:** researched and measured again, with a held-out test: `speaker-rule/README.md`. Not applied.

## (a) Index membership

**The finding was partly wrong, and so was my confirmation of it.** Both read the same membership table. 16 of the 124 events were Gen Digital's, announced when it traded as Symantec, a member from March 2003. The membership file lists SYMC to 5 November 2019. The ticker was never joined to the company: two tickers ended and two began that day, so the rename rule would not guess. The SEC's record for the company lists the former names SYMANTEC CORP and NortonLifeLock Inc. A reviewed link, with that evidence, is now in `src/earnings/reviewed_links.csv`. The loader now adds only the part of a period that is not stored, so loading again changes nothing. For the other 19 companies, no ticker that ended on the day they joined is theirs.

Events were then rebuilt and compared field by field with the copy taken before (backup `~/earnings-backups/before_c71_events_2026-11-29.dump`). Only `status` and `exclusion_reason` changed: 135 events by status and 4 already excluded gained the reason (139 marked, 130 of them labelled). Usable labelled events: all years 3,167 to 3,040; 2015 to 2024 2,792 to 2,684, the 108 expected (124 less Gen Digital's 16); 2015 to 2021 1,859 to **1,768**. No included event now falls outside membership.

## (b) Forward guidance, rule version 2

Apostrophe years and quarters with two-digit years are read. All counts were made again (3,117 calls, 1,547,115 rows). On calls to 2021 the flagged sentences went from 18,312 to 19,436 (the counted sentences also changed a little).

## (c) Safe harbour, rule version 3

Marks updated on the 3,079 calls scored at the time, none rescored: 84 sentences changed, because the passage rule already left out most sentences with the approved phrases. No prepared sentence holding an approved phrase counts.

**What the approved wording misses.** "Factors that could cause actual results to differ" has no "may, might, could or will" after "actual results". Searched more widely on all scored calls, **681 prepared sentences in 487 calls** with disclaimer-like wording still count: "forward-looking" without "statement" 380, "SEC filings" 134, "actual results ... differ or vary" in other word orders 87, "forward looking" 37, "risk factors" 35, other 8. Some of these may be ordinary speech.

**20 examples** of what version 3 leaves out beyond the passage rule (drawn from 88 such sentences) are in `wave-2.4/safe_harbour_v3_examples.md` (this machine only). The proposed version 4 (D-55 a) would newly leave out 114 sentences in 114 calls, not all of the 681; 20 of them are in `wave-2.4/safe_harbour_v4_examples.md`. Neither sheet has verdicts.

## (e) Surprise window

Unavailable when the five calls span more than 460 days, at T0 and T1. Over the 1,768 usable events of 2015 to 2021 the T0 surprise is available for 1,595, has fewer than five calls for 115, and is too wide for 58.

## (d) Speaker roles and the Q&A start: draft only

Script: `speaker-rule-draft.py.txt` in `wave-2.4/`; sample changes in `wave-2.4/speaker_rule_examples.md` (this machine only). Draft: (1) the Q&A also starts at an operator turn that hands over to a named caller ("line of", "question comes from"), with one earlier speaker; (2) after the start, a caller the operator names is an analyst; someone not named is management if they spoke before the Q&A in this call or at length before it in an **earlier** call of the company; otherwise as today.

On the 2,433 calls to 2021. These are consistency checks, not accuracy: only hand labels measure accuracy.

| Measure | Today | Draft |
|---|---|---|
| Usual managers stored as analyst (speaker-calls) | 123 | 72 |
| Usual analysts stored as manager | 218 | 172 |
| People with no clear usual role | 107 | 84 |
| Calls with a caller introduced and a question left in prepared remarks | 22 | 11 |
| Calls with no Q&A start | 30 | 24 |

It moves the start earlier in 21 calls, finds one in 6, and changes roles in 180 calls. A first version, which called every caller the operator did not name management, was dropped: it raised analysts stored as managers to 255.

## (g) The eight filings (read from sec.gov, 29 November)

| Event | What the earlier filing is | Linked filing |
|---|---|---|
| 62648 EFX 2019 | a material agreement (with Item 2.02) | **correct** |
| 63070 PH 2013 | a release about a business group | **correct** |
| 63451 DHR 2014 | a business combination announcement | **correct** |
| 63679 T 2021 | a transaction announcement that names the results date | **correct** |
| 62610 EFX 2021 | the results release; the linked filing is a later copy the same evening | date right, time later |
| 63403 CSX 2015 | the results release; the linked filing is an 8-K/A the same evening | date right, time later |
| 62745 IBM 2016 | **the results release of 19 January**; the linked filing is the presentation remarks next morning | **date a day late** |
| 64431 ANSS 2020 | **the results release**, 26 February after the close; the linked filing is a copy the next afternoon, after the call began | **date a day late** |

For the two late ones, the momentum window is unaffected (it ends at the close before the release in both). Filings dated on the release day would be wrongly visible. The three further events the audit listed as "closer" filings were not read. A timing rule cannot fix this: four of the earlier filings are not releases. The IBM transcript's own date also looks a day late.

## Planted faults

17 faults in these fixes. 14 caught at first. One could not change any result, and the unnecessary line was removed; two showed weak tests, strengthened. All that can matter are caught.
