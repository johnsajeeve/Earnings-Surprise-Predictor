# Task brief: Wave 5.1, selection and retrieval (5 December 2026)

## Entry gate (departure recorded as DR-71)
The plan's P5 entry gate is not met: the P4 gate is not passed, D-27 is closed only for the provider (C-81), D-37 is not approved, and the explanation-agent document is a draft (D-40). This wave calls no language model and sends nothing anywhere, so none of those is used here. The one D-37 value it touches, the number of sentences per feature, has no default in the code: the caller passes it.

## Requirements served
| Requirement | Acceptance reference | What |
|---|---|---|
| AG-03, FR-04 | AG-03-AC1, AG-03-AC2 | Top 3 by absolute SHAP, ties by feature name; a NULL value is "missing value" and gets no evidence |
| AG-04 | AG-04-AC1, AG-04-AC2 | Every registered feature has an entry (12 text rules, each for the T0 and T1 forms, and 6 tabular features); a feature without one is refused at start-up |
| AG-05 | AG-05-AC1, AG-05-AC2 | Five fixed SQL templates with bound parameters; a static check fails on a built query; a feature name with SQL characters gets no evidence and no error |
| AG-06 | AG-06-AC1 | The ranking rule of each text feature, tested on a hand-made call whose expected order was written down first |
| AG-07 | AG-07-AC1, AG-07-AC2 | T0: only the earlier call named in the prediction, of the same company, dated before the cutoff day; a later call is refused. T1: only the event's own call, marked post-call. Each quote carries its call date |
| AG-08, EX-04 | EX-04-AC1 | A feature with no evidence is left out with a note; none with evidence gives the no-evidence message |
| AG-02 (part) | none | Retrieval reads one stored prediction and writes nothing (tested). The agent's own database role is Wave 5.4 and needs approval (change control) |

Files: `src/earnings/evidence.py` (new); `src/earnings/scoring.py` (ties at the top-three cut now broken by feature name, so the stored three are the three the agent would pick, AG-03). Tests: `tests/test_evidence.py` (28); ten placeholders removed. 11 planted faults; 1 survived the first round (the middle sentence of an odd count), test added, all caught.

## Readings of mine (to confirm or change)
1. **The evidence rules** (the proposal gives one example). Evidence comes from the sentences that count (FE-02) of the call the feature was computed from, ties by position:
   - FinBERT positive, negative, neutral: highest probability of that class.
   - Uncertainty score: highest hedge-word density, sentences with at least one hedge. The proposal's example names the Q&A section; the feature is computed over the whole call, so the rule uses the whole call. The Q&A hedge rate uses the Q&A only.
   - Negation frequency: highest negation density, at least one negation.
   - Question count: the analyst questions, in call order.
   - Forward guidance ratio: the forward-looking sentences, in call order.
   - Q&A net sentiment, sentiment surprise: most positive sentences if the value is positive or zero, most negative if it is negative.
   - Sentiment trajectory: the same, from the second half of the call only (the middle of an odd count is in the first half, as FE-08).
   - Q&A sentiment delta: the analyst questions most in the direction of the value and the management answers most against it, taken in turn.
2. **Tabular evidence** is the figure recomputed with the prediction's own as-of dates, with the dates behind it (quarter ends, filing dates, sessions). If it does not equal the stored value, the feature gets no evidence and a note, and is not narrated.
3. **The no-evidence message:** "No supporting evidence was found for the features behind this prediction, so no explanation was generated." EX-04 gives no wording.
4. A call that is not the right one (later than the cutoff, another company's, not the event's own for T1) stops the retrieval with an error. It is not skipped quietly.

## Not done
- AG-02-AC1 (the agent's role refused an UPDATE): the role is created in Wave 5.4 under change control.
- AG-08-AC1 says "makes no generation call": there is no generation yet (Wave 5.2). The message part is tested.
- Not run on real data: no real prediction is stored until a model is promoted (D-09).
