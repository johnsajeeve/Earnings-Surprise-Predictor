# Three data fixes, shown before anything is changed (2 December 2026)

Your answer of 1 December (C-74): draft the disclaimer rule with samples; read the revenue and EPS cases and show a fix before stored data changes. **Nothing below is applied.** Each fix would change the feature-set version, so all records would be made again; do all three, or none, before the 2022 records are made.

Sentences of the transcripts are private and stay out of the repository: the samples are in `audits/evidence/disclaimer_rule_examples.md` (ignored by git, on your machine only). Counts below are for calls announced up to 31 December 2021 and prepared remarks only.

## 1. A wider disclaimer rule (DR-57)

**Today (rule version 4):** a prepared sentence is left out if it names forward-looking statements or a safe harbour, an "actual results ... differ" form, or "no obligation to update". The fourth audit found more disclaimer sentences still counted as analytic text.

**Proposed rule version 5**, added to version 4. A prepared sentence is also left out if it matches any of:
1. "factors that could cause";
2. "no" or "any" "obligation" or "duty" to "update", "revise" or "publicly" (version 4 has "obligation" only);
3. "subject to", up to two words, then "risks" or "uncertainties" (for example "our future results are subject to risks");
4. "risks and uncertainties" together with one of: statement, filing, SEC, differ, forward, press release, 10-K, 10-Q, annual report.

**Not added:** "materially different" alone. The 5 prepared sentences I drew with it were ordinary business text ("not materially different from a year ago"), and 57 more sit in the question-and-answer part, which the rule never touches. "Actual results" alone is not added either.

**Effect:** about 259 more sentences, one in each of 259 calls, would leave the analytic text, out of the 3,040 usable events. Question-and-answer sentences are untouched.

**Check on over-exclusion (my reading of 24 drawn sentences):** all drawn sentences for patterns 1 and 2 were boilerplate. For patterns 3 and 4, a first looser draft also caught two ordinary lines ("there are more risks and uncertainties inherent in any such program"; "significant risks and uncertainties remain ... temper growth"). Pattern 4 as written above needs a disclaimer word beside the phrase, which removes both. I have not re-read the final set of 259, only counted it.

**If you approve:** rule version 5 in `sentences.py`, tests with synthetic sentences for each pattern and for "materially different" staying in, the version bump, and the records made again.

## 2. American Express revenue (DR-58)

**Finding, from the SEC data already stored:** for the first quarter of 2019 the stored revenue is 6,697m, the "revenue from contracts with customers" tag. American Express reports total net revenue of 10,364m under `RevenuesNetOfInterestExpense`. Over its 31 quarters up to 2021, the stored figure is 0.65 of that on average (0.57 to 0.77). 12 of its quarters have no revenue stored at all.

**Does it affect others?** Six of the 100 companies carry that tag. Four (Ameriprise, JPMorgan, T. Rowe Price, Wells Fargo) already store a value within 2% of it, because they use `Revenues`. Northern Trust had no quarter in common to compare. So American Express is the one with a wrong figure.

**Proposed fix:** add `RevenuesNetOfInterestExpense` to the revenue tags, after `Revenues` and before the contract tags. Companies that report `Revenues` keep it. American Express gets its total, and its 12 empty quarters are filled. Tests with a synthetic payload for both orders.

**Not done:** I did not read the other low-revenue cases from C-73 (EQT, Devon, Targa, Williams and the 236 rows). They stay open, and the fix above does not touch them.

## 3. Conflicting EPS values (DR-60)

**What it is:** four derived fourth quarters, each the full-year figure minus nine months. The same 10-K gives both values for one key, but the nine-month figure was restated in a later filing, so the derived value changed:

| Company | Quarter ended | Earlier value (filed) | Later value (filed) | Stored now |
|---|---|---|---|---|
| Host Hotels | 2013-12-31 | 0.15 (2014-02-26) | 0.16 (2014-10-31) | 0.16 |
| Capri | 2013-03-30 | 0.50 (2013-05-29) | 0.49 (2014-02-06) | 0.49 |
| CRH | 2023-12-31 (a sealed year) | values not written here | values not written here | later one |
| Iron Mountain | 2021-12-31 | 0.21 (2022-02-24) | 0.21 (2022-11-03) | 0.21 |

**Correction to the fourth audit's finding:** it said stored data matches "first wins". It does not: the table keeps the later value, because the later row is inserted first, and the earlier one is dropped by the unique key. Between the two filing dates the quarter would show no derived value in an as-of read.

**Proposed fix:** keep the row with the earliest filing date for a key, as the first-filed rule (Data LB-01) says elsewhere. Four rows change: Host 0.16 to 0.15, Capri 0.49 to 0.50, CRH (the later value to the earlier, by about 0.03) and Iron Mountain (its date only). The later value is not lost: it is still in the stored SEC payload.

**Disclosure:** While reading this I displayed EPS values of one event after 2021 (CRH, quarter ended 31 December 2023) in my own output, and left them out of this file. It is an EPS figure, not a surprise label, but it is one more value of a sealed year seen outside the test read. Recorded in DR-65.

## 4. Follow-up, 3 December 2026: the other low-revenue cases (DR-58, still open)

Read from the stored SEC payloads; nothing fetched, nothing changed.

- **Devon Energy:** its stated `Revenues` ranges from 0.52 to 4.33 times its contract revenue over 12 quarters to 2021 (median 1.9). A difference that large in both directions looks like hedging gains and losses inside the stated total, but I could not match the difference to any of its derivative gain or loss tags for the same quarters, so the cause is **not established**.
- **Williams:** 0.66 to 1.01 (median 1.01): one or two quarters differ, the rest agree.
- **EQT and Targa:** my reading script stopped on a stored payload without the usual facts section, so they are **not read yet**.
- **The 236 rows under C-73:** not read.

**No fix is proposed yet.** For Devon the question is which figure the project calls revenue: the company's stated total (now stored), or contract revenue without hedging. That is a definition for John to choose, not a parsing error. My recommendation is to keep the stated total, as the code does now, and say in the report that energy revenue includes hedging results.
