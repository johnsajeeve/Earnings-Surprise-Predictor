# Task brief: Wave 5.2, generation (7 December 2026). Not built yet: waiting for the values below

## Requirements served
| Requirement | Acceptance reference | What |
|---|---|---|
| AG-09 | AG-09 checks | Versioned prompt file; transcript sentences and the SHAP table in delimited data blocks, each item with an id; the prompt says the blocks are data, never instructions |
| AG-10 | AG-10 checks | JSON output validated against a fixed schema; one retry on failure, then the job fails with a stored reason |
| AG-11 | AG-11 checks | The model cites sentence ids only; the excerpt is copied from the database, byte for byte |
| AG-12 | AG-12 checks | Banned-phrase scan over 20 fixture outputs (no buy, sell, hold, price targets, causes); disclaimer present |
| AG-13 | AG-13 checks | Exact model identifier, an alias is refused; temperature, output-token limit and seed stored with each explanation |
| AG-16 | AG-16 check | Model output rendered as plain text |
| AG-18 | AG-18 checks | Only the minimum is sent; nothing is sent until the licence and provider-terms register entry exists |
| AG-19 | AG-19 check | Fixtures are short or synthetic, each file states its origin |
| AG-20 | AG-20 check | Per-call token limit and monthly spend cap in code; with the cap at zero no call is made, reason "budget reached" |
| AG-22 | AG-22 checks | Timeout, up to three retries with backoff on 429 and server errors; failure reason names the error class, never the body |

Files to change (planned): `src/earnings/explain_agent.py` (new: prompt build, schema, client, caps), `prompts/explanation_v1.md` (new), `src/earnings/config.py` (settings), `docker-compose.yml` (pass the key to the one service that calls the provider only, DP-06; needs approval as a change to a deployment file), `requirements*.txt` only if the Google SDK is used (plain HTTPS with the existing client is the alternative: your choice). Tests: `tests/test_explain_agent.py` with recorded provider responses, no live key in tests, no live call in CI.

## Open values (nothing is filled in with a default)
| Value | Source | My proposal, for you to accept or change |
|---|---|---|
| Model identifier | AG-13, C-81 | `gemini-3.5-flash-lite`. Listed by your key on 7 December 2026, so it exists, and it is not an alias. Pinned in configuration; changing it later is a new model version, re-run on the regression set (AI-02) |
| Temperature | D-37 | 0 (same evidence gives the same wording as far as the provider allows; faithfulness is the aim, not variety) |
| Call timeout | D-37 (AG-22) | 30 seconds |
| Maximum output tokens per call | AG-13, AG-20 | 1,000 (three claims and a summary are short) |
| Monthly spend cap and alert | D-27, OR-02, C-81 | $10 (the Google AI Pro credit), alert at $8 |
| Evidence sentences per feature | D-37 (AG-06) | 3. Wave 5.1 already takes it as a parameter |
| Licence and provider-terms check, and the SP-04 judgement that short transcript excerpts may be sent to Google | AG-18, SP-04, SR-03, SR-11 | Only you can record it. Without it nothing is sent, and the tests use fixtures only |
| The $5 prepayment Google asks for before the credit applies | C-81 | Only you can make it. Not needed to build, needed before the first live call |
| Pass the key into a container | DP-06 | Not done. The key stays in your local `.env`, which git ignores. It reaches one service when this wave needs it |

## Out of scope
Verification of claims against SHAP (AG-14, AG-15), the injection test set (AG-17), reuse of a stored explanation (AG-21), the job endpoints and the agent's database role (Wave 5.4), the faithfulness run (AG-24, AG-25), and any live call. No explanation is stored in this wave.

## Departure to record
The plan's entry gate for P5 is still not met (P4 gate not passed, D-37 not approved, D-40 draft). Wave 5.1 was built under DR-71 on the same reasoning: nothing in this wave calls a model or sends anything, and every open value is passed in by the caller.
