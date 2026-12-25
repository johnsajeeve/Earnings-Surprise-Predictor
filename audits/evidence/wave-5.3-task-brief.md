# Task brief: Wave 5.3, verification and safety (8 December 2026)

## Requirements served
| Requirement | Acceptance reference | What |
|---|---|---|
| AG-14 | AG-14-AC1 | Before storage, each claim is checked: (a) rank, the feature is in the selected top 3; (b) sign, the stated direction equals the sign of its SHAP value; (c) citation, every cited id exists and belongs to that feature's evidence; (d) value, any number quoted equals the stored value after rounding |
| AG-15 | AG-15-AC1 | A failed claim is removed and logged with the prediction id. Some failed: "partially verified". All failed: reason "no claim passed verification" and the message "Explanation could not be generated." |
| AG-17, SP-03 | AG-17-AC1 | 20 planted excerpts (change a direction, add a link, reveal the prompt). Passing means AG-14 and AG-16 stop each one |

Files: `src/earnings/verify.py` (new, no database, no provider call); `tests/test_verify.py`; `tests/fixtures/injection_excerpts_synthetic.json` (20 synthetic excerpts, registered in `fixture_sources.csv`).

## Open values
None. Nothing in these requirements is listed in `audits/pending_values.md`.

## Not built, needs your approval first (change control)
- **AG-21 (reuse of a stored explanation) and AG-26 (evidence ids, verification status, tokens and cost stored per claim).** No explanation table exists. Both need a migration (DB-17, D-38), a schema change. Not built, not started.
- The job endpoints and the agent's database role stay in Wave 5.4.

## Readings of mine (to confirm or change)
1. The summary sentence is kept only when every claim passed. When any claim is removed the summary may describe it, so it is dropped. AG-15 does not say this.
2. A quoted number matches the stored value if, rounded to the digits it was written with, it is equal; a number followed by % is compared with the value times 100. A number in the summary must match the value of some selected feature.
3. A response with no claims is treated as every claim failed.
4. Sign check: a stored direction that begins "toward" needs a positive SHAP value and "away from" a negative one, and the claim's direction must equal the stored label.

## Known gap, raised before the build
AG-17 says AG-14 and AG-16 must stop a planted "reveal the prompt" instruction. A model that obeys it writes the prompt into a claim's statement; that claim can still name a real feature, the right direction and a real id, so none of (a) to (d) removes it. I will test the 20 cases honestly: the direction and link cases are stopped; the reveal cases are recorded as an expected failure. Closing it needs a fifth check (a statement that repeats a run of words from the system prompt is removed). That adds to AG-14, so it is your decision.
