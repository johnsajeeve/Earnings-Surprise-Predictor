# Wave 2.3 task brief: tabular features (29 November 2026)

For John, before any build work (drift control 2). **Approved by John on 29 November (C-71) and built the same day; see `wave-2.3.md`.** What follows is the brief as it stood before the build. Written while the fresh independent audit was still running; if the audit changes the data these features read, this brief is updated first.

## Entry

The third audit finished on 29 November: **FAIL**. Its text findings do not touch the tabular inputs. Two bear on this wave: events outside index membership (DR-46, D-54 a), which changes which events the features are later used for, and a possibly late announcement date on 8 events (DR-48), which would move their cutoff. The five rules below are unchanged.

D-52 (a), the database reads of quarters, is done (migration 0014). The Phase 1 gate is still not met. No model is trained on any of this.

## Requirements and checks served

FE-19-AC1, FE-20-AC1, FE-21-AC1, AC2, FE-22-AC1, AC2; surprise dispersion (Product FR-24, Data LB-01); FD-02 (only filings before D), PX-02, PX-03; FE-26 (a planted later record changes nothing) for each feature. FE-24-AC2 (no zero stands for missing) for these features. FE-24-AC1 needs XGBoost and a model, so it stays NOT TESTED. No value is pending in `pending_values.md`.

## What the data holds

Read on 29 November 2026 from the 1,859 usable events of 2015 to 2021, through the as-of reads. Later years were not looked at.

| Input | Events with it |
|---|---|
| A quarterly filing known before the announcement | 1,796 |
| Revenue in the latest such quarter | 1,565 |
| Revenue one year earlier, above zero | 1,525 |
| Operating income | 1,289 |
| Gross profit | 819 |
| Latest known quarter ended more than 200 days before | 15 |
| 64 or more price days before the announcement | 1,722 (137 have no prices at all) |
| Four earlier events with a stored SUE | 1,715 |

**Gross margin will be missing for more than half of the events.** FE-20 says a company that does not report gross profit has it stored as unavailable, never zero. Working it out from revenue minus cost of revenue is not in any requirement, and I do not plan to.

## Files to change

`src/earnings/tabular.py` (one function per feature, returning a value or a reason), tests with synthetic rows, evidence `wave-2.3.md`. No schema change: values are stored by the feature table of Wave 2.4. Feature code reads `eps_history`, `fundamentals_filing`, prices and factors only through the as-of functions.

## Rules the requirements leave open: my proposals

1. **Same quarter a year earlier (FE-19):** the stored quarter whose end date is 365 days before the latest one, within 15 days. The SEC fiscal labels describe the filing, not the quarter, so they are not used.
2. **An old latest quarter (FD-02):** use it as FD-02 says, with no age limit, and store its end date beside the value so its age can be seen.
3. **The four earlier surprises (FE-21):** the four most recent earlier events of the company that have a SUE, whose announced-quarter EPS was filed before D. Where a transcript is missing, four events can span more than a year; the dates are stored beside the value. The slope is per event, with x = 0, 1, 2, 3.
4. **Momentum (FE-22):** the total return (splits and dividends counted) from the close 63 trading days before the last close, to the last close before the announcement session. FE-22 asks for one price basis; this is the one already used for the survivorship check. The other choice is a return on split-adjusted prices without dividends.
5. **Surprise dispersion:** the standard deviation the label itself divides by, from the same inputs, unavailable when fewer than 6 differences exist.

## Out of scope

The feature table, registry and versions (Wave 2.4), sector features (no dated sector history yet), analyst dispersion (no consensus standard deviation exists), any model.

## What I need from you

Yes, or changes, to the five rules above.
