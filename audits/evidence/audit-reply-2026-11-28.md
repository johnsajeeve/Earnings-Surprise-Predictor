# Reply to the audit John pasted on 28 November 2026

The audit was run on commit 849f5ce. Each finding was checked against the code. By Claude.

| Finding | Verdict | What was done |
|---|---|---|
| `test_matrix.py verify` fails: TH-06-AC1 has no test | Correct for 849f5ce | Already fixed in 8401e3d. The cause was mine: I read only the last line of the check's output |
| `audits/evidence/wave-2.2/` is untracked | Correct then, harmless | It holds transcript sentences and is now ignored by Git; nothing in it is committed |
| Eight checks have a real test and also a placeholder or expected failure | Correct. All eight confirmed | See below |
| IG-07-AC1 is a placeholder while a test exercises IG-07 | The placeholder is right | The check also covers Alpha Vantage, for which no client exists. The placeholder now says so |
| `clients/public.py` has no test | Correct | Three tests added: payload as received, only its own hosts over HTTPS with no personal contact, a failed answer is an error |
| VL-12 and TH-10 read as not implemented although they do not apply | Partly | VL-12-AC1 now says it applies only if a vendor estimate source is adopted. The others are unchanged |
| Only 29 of 502 requirements assessed; waves 0.3 to 1.8 largely unverified | Correct for 849f5ce | Wave 2.2 requirements and AE-01 assessed now. Waves 0.3 to 1.8 are still to be done |
| Fixes after the two failed audits and Wave 2.1 are only self-audited | Correct | Unchanged. A fresh audit is needed |
| Yahoo pause (SR-10, VL-10), killed runs (DR-41), D-52 items | Correct | D-52 is now decided (C-69). The other two are open |
| "No hidden hallucinations found" | I would not rely on it | The checks it lists are mechanical. The same day I found that my own statement about 166 events was wrong, which none of those checks could show |

## The eight

| Check | What was wrong | Fix |
|---|---|---|
| LC-03-AC1, LC-11-AC1 | **Worse than reported:** a test that records the gap carried the check, so the matrix counted two unmet requirements as passing | Those tests now name the requirement only; the checks show as expected failures |
| TX-04-AC1, TX-07-AC1 | The real test checked only the 90% line, not the listing or the table | New test of the coverage report itself |
| FE-29-AC1 | Sentence rows are not the feature rows the requirement means | Sentence tests name FE-29 only; the placeholder stays |
| DB-15-AC1 | "Size report exists": the test checked the function only | The test now reads the stored report; placeholder removed |
| SR-10-AC2, VL-05-AC2 | Placeholder left behind | Removed |

A new test (`tests/test_matrix_guard.py`) fails if any check again has a real test beside a placeholder or an expected failure. On its first run it also caught the 18 Wave 2.2 placeholders that the new tests replaced.

The audit's line count (6,326) is correct for `src/earnings` without migrations at 849f5ce; with them it is 7,091.
