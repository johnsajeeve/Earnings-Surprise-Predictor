# Speaker roles and the Q&A start: research and a measured rule (29 November 2026)

For John (D-56 a). **Applied on 30 November (C-73), rule version 2, in `src/earnings/roles.py`: see "As applied" below.** The tables before it are the research as it stood on 29 November. By Claude.

## What others do

A web search on 29 November found no published accuracy figures for speaker-role labelling of earnings calls. The approaches described match each speaker to the call's participant list or to role tags, and otherwise treat speakers of the prepared part as company people and others as analysts, which is close to the project's rule today. Sources: an ACL 2019 paper (https://aclanthology.org/P19-1047.pdf) and an Ivey working paper (https://www.ivey.uwo.ca/media/txam5rt1/how-do-analysts-gather-information-about-the-firms-they-follow.pdf), as summarised by the search; I did not read them in full.

## A test set already in the data

1,331 calls to 2021 hold both an executive list and an analyst list supplied by the transcript source. A speaker named on exactly one list gives a label: 67,436 of 95,832 speaking turns. These are the source's labels matched by name, **not hand-checked**.

Half of those calls (even transcript numbers) were used to design the rule. The other half (658 calls) was scored once, after the rule was chosen.

| Held-out half | Today | First draft | Candidate | Candidate with a looser Q&A start |
|---|---|---|---|---|
| Turns with the right role | 94.84% | 96.21% | **98.66%** | 97.89% |
| Analyst turns right (16,739) | 97.56% | 98.27% | 98.26% | 99.46% |
| Management turns right (16,063) | 92.01% | 94.06% | **99.07%** | 96.26% |
| Q&A turns left inside the Q&A | 97.98% | 98.57% | 98.57% | 99.59% |
| Calls where the Q&A starts late | 31 | 27 | 27 | 15 |
| Calls where it starts early (by my count) | 106 | 109 | 109 | 198 |

Design half, for comparison: today 94.44%, candidate 98.53%.

## The candidate rule

1. Where a call has both lists, a speaker on exactly one list takes that role.
2. Otherwise: the Q&A starts at today's operator turn, or earlier at one that hands over to a named caller ("line of", "question comes from"). After it: a person the operator names is an analyst; a person who spoke before it is management; where there are four or more blocks between operator turns, someone present in at least three and a quarter of them is management, and someone who usually opens a block is an analyst; someone who asks a question in under a quarter of two or more turns is management; someone who was management on an earlier call of the company is management; anyone else is an analyst.

The figures above measure part 2 alone: the lists were not given to it.

## Limits

- **Most listed calls are 2013 to 2018. 1,102 calls to 2021 have no lists, 959 of them from 2019 to 2021, and the rule's accuracy on those is not measured.** On them it would change roles in 340 calls (2,685 analyst turns to management, 112 the other way) and move the Q&A start in 12. Speaker labels with a job title agree with both rules on all 37 turns that have one, too few to tell them apart.
- **The Q&A start improves little.** The looser version finds more late starts and creates many more early ones. DR-43 would stay partly open.
- Part 2 uses the whole call to judge a person, which is fine for a call that is over.
- The 50 boundary labels and a sample of roles checked by hand remain the real test (TH-02, TX-06).

Scripts: `common.py.txt`, `rules.py.txt`, `eval.py.txt` (design or held-out half), `more.py.txt`. Sample changes in calls without lists: `examples.md` (this machine only).

## As applied (30 November 2026)

**A flaw in the test set, found by a new test and fixed.** A name with a middle initial and a full stop ("Max Q. Poe") left two spaces after cleaning, so it never matched its list. The research script had the same flaw, so comparing the two could not show it. With it fixed, the lists label 94,826 turns of calls to 2021 in 1,332 calls (67,436 before), and every figure above that rests on the lists was measured on the smaller set.

| Measured again on the corrected test set | |
|---|---|
| Held-out half (658 calls, 46,511 turns): the old stored roles | 94.81% |
| Held-out half: the participation part alone | 98.82% |
| Held-out half: the same with the words "Analyst" and "Executive" in a label | 98.83% |
| All listed turns: the stored roles after the change (lists used) | 94,818 of 94,826 |

The built code finds the same start of the questions as the research script in all 2,433 calls to 2021, and its participation part gives the same role in all 196,908 turns.

**On the real data (all years; roles and text only, no label):** 1,024 of 3,394 calls changed, 9,733 speaking turns took another role, the start of the questions moved in 45 calls, and 8 calls without one now have one (36 still have none). A second run changed nothing. The words of every call and the text and FinBERT scores of 1,675,517 sentences are unchanged (checksums); re-marking updated 67,694 sentence rows with no failure.

**Not changed:** the check that rejects another company's call still uses the old start of the questions, with which it was tuned. **Still not shown:** accuracy on calls without lists (hand check, TH-02, TX-06).
