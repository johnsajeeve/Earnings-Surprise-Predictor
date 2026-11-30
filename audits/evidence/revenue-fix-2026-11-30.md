# Revenue in the stored fundamentals: two defects fixed and the goods and services tags (30 November 2026)

By Claude. Not audited by a fresh agent. Neither independent audit had found either defect.

## Defect 1: a later filing could erase the first-filed revenue (FD-03)

Revenue facts were reduced to one per period across the four tags before the filings were kept apart, so a later filing using another tag removed the earlier filing's value for that period. **Fixed:** one fact per period and filing.

## Defect 2: one reported figure hid all derived figures (FD-01)

Where any figure of a quarter was reported directly, no figure of that quarter was derived: a reported revenue hid a derivable operating income. **Fixed:** each figure on its own.

Rebuild after the two fixes: 25,521 to 26,000 rows; no quarter figure lost; 428 gained (369 operating income, 43 revenue, 16 gross profit); no first filing later and 451 earlier. The first-filed value changed for 82 revenue and 4 operating-income figures, where a later restatement had stood in its place.

**A correction.** In the Wave 2.3 report I put the missing latest-quarter revenue of about 231 events down to gaps in the data and to tags. Of 225 such events later examined, 93 had the revenue under a listed tag and lost it to defect 1.

## The goods and services tags (C-73)

The rule: `SalesRevenueGoodsNet` or `SalesRevenueServicesNet` only where the filing has no other revenue figure, with the tag stored.

**My first version applied it too narrowly**, per period inside a filing. The comparison after loading showed 17 derived rows gone and part-figures taken as revenue: a 10-K that states the year in full and only the goods of its fourth quarter (for example, 945m of services stored where the total works out to about 1,279m). Nothing computed from it was stored: the table was loaded again before features or events were rebuilt.

As built:
- the filing gives none of the four total tags for any period;
- for the period it gives exactly one of the two tags, and no licence, royalty, other-sales, passenger, or cargo and freight revenue (`OTHER_REVENUE_KINDS`; **my reading of "no other revenue figure"**);
- only a quarter reported as such is taken, and these figures never enter the working out of another quarter.

Against the load before it: 26,000 rows before and after, none lost; 1,091 empty revenue values filled and no other value changed; 346 more quarters with revenue, none lost; no first filing later, 76 earlier. The first-filed value differs for 6 quarters of two companies, where the goods figure is the one filed first and the total came with a later restatement (two checked in the filings' figures: 8,927m against 9,421m, and 6,364m against 6,322m). A check that does not use the parser finds all 23,035 stored reported revenue values in the SEC's own data. A second load adds nothing. The EPS history, from which the labels come, is unchanged (33,257 rows, same checksum). All 3,394 events rebuilt with no field changed.

**What remains possible:** a company that states its total under its own tag cannot be seen, so a goods or services figure can still be a part of the whole. The tag is stored, so such rows can be found.
