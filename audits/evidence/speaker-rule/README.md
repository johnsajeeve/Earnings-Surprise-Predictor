# Speaker roles and the Q&A start: research and a measured rule (29 November 2026)

For John (D-56 a). **Not applied.** By Claude.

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
