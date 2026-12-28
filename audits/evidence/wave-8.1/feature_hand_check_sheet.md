# Feature hand-check sheet (FR-24-AC2)

For each event, work out the six values below by hand from the sources named, to at least 4 decimals, and write them after the arrow. Do not open `feature_values_key.csv` until you have finished: it holds what the code stored.

How each is defined (the registry, `src/earnings/feature_registry.csv`):
- revenue_growth: revenue of the latest quarter filed before the announcement day, divided by revenue of the same quarter a year earlier, minus 1 (10-Q or 10-K on EDGAR).
- gross_margin: gross profit over revenue, latest quarter filed before the day. operating_margin: operating income over revenue, same quarter.
- price_momentum: close of the last session before the announcement session divided by the close 63 sessions earlier, minus 1 (Yahoo Finance daily history; use split-adjusted closes and say if a split fell in the window).
- surprise_trend: the slope (per event, least squares) of the SUE of the four most recent earlier events, SUE = (EPS minus EPS a year earlier) divided by the standard deviation of the prior seasonal EPS differences. Needs the EPS history on EDGAR.
- surprise_dispersion: the sample standard deviation of the prior seasonal EPS differences (up to 8, at least 6), the denominator of the SUE.
If a value cannot be reproduced, write `cannot` and why.

## 1. Philip Morris International Inc. (PM), quarter ended 2018-09-30, announced 2018-10-18 (event 65201)
- Session used: 2018-10-18; filings known on 2018-10-18
- EDGAR filings: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=1413329&type=10-&dateb=&owner=include&count=40
- revenue_growth -> 
- gross_margin -> 
- operating_margin -> 
- price_momentum -> 
- surprise_trend -> 
- surprise_dispersion -> 

## 2. Gen Digital Inc. (GEN), quarter ended 2017-12-29, announced 2018-01-31 (event 64016)
- Session used: 2018-02-01; filings known on 2018-01-31
- EDGAR filings: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=849399&type=10-&dateb=&owner=include&count=40
- revenue_growth -> 
- gross_margin -> 
- operating_margin -> 
- price_momentum -> 
- surprise_trend -> 
- surprise_dispersion -> 

## 3. Cboe Global Markets, Inc. (CBOE), quarter ended 2018-06-30, announced 2018-08-03 (event 65020)
- Session used: 2018-08-03; filings known on 2018-08-03
- EDGAR filings: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=1374310&type=10-&dateb=&owner=include&count=40
- revenue_growth -> 
- gross_margin -> 
- operating_margin -> 
- price_momentum -> 
- surprise_trend -> 
- surprise_dispersion -> 

## 4. EBAY INC (EBAY), quarter ended 2015-12-31, announced 2016-01-27 (event 64629)
- Session used: 2016-01-28; filings known on 2016-01-27
- EDGAR filings: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=1065088&type=10-&dateb=&owner=include&count=40
- revenue_growth -> 
- gross_margin -> 
- operating_margin -> 
- price_momentum -> 
- surprise_trend -> 
- surprise_dispersion -> 

## 5. EBAY INC (EBAY), quarter ended 2016-09-30, announced 2016-10-19 (event 64626)
- Session used: 2016-10-20; filings known on 2016-10-19
- EDGAR filings: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=1065088&type=10-&dateb=&owner=include&count=40
- revenue_growth -> 
- gross_margin -> 
- operating_margin -> 
- price_momentum -> 
- surprise_trend -> 
- surprise_dispersion -> 

## 6. ADOBE INC. (ADBE), quarter ended 2018-11-30, announced 2018-12-13 (event 63832)
- Session used: 2018-12-14; filings known on 2018-12-13
- EDGAR filings: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=796343&type=10-&dateb=&owner=include&count=40
- revenue_growth -> 
- gross_margin -> 
- operating_margin -> 
- price_momentum -> 
- surprise_trend -> 
- surprise_dispersion -> 

## 7. PEPSICO INC (PEP), quarter ended 2017-12-30, announced 2018-02-13 (event 63132)
- Session used: 2018-02-13; filings known on 2018-02-13
- EDGAR filings: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=77476&type=10-&dateb=&owner=include&count=40
- revenue_growth -> 
- gross_margin -> 
- operating_margin -> 
- price_momentum -> 
- surprise_trend -> 
- surprise_dispersion -> 

## 8. SKYWORKS SOLUTIONS, INC. (SWKS), quarter ended 2016-09-30, announced 2016-11-03 (event 62250)
- Session used: 2016-11-04; filings known on 2016-11-03
- EDGAR filings: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=4127&type=10-&dateb=&owner=include&count=40
- revenue_growth -> 
- gross_margin -> 
- operating_margin -> 
- price_momentum -> 
- surprise_trend -> 
- surprise_dispersion -> 

## 9. FASTENAL CO (FAST), quarter ended 2020-12-31, announced 2021-01-20 (event 63844)
- Session used: 2021-01-20; filings known on 2021-01-20
- EDGAR filings: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=815556&type=10-&dateb=&owner=include&count=40
- revenue_growth -> 
- gross_margin -> 
- operating_margin -> 
- price_momentum -> 
- surprise_trend -> 
- surprise_dispersion -> 

## 10. COOPER COMPANIES, INC. (COO), quarter ended 2021-07-31, announced 2021-09-02 (event 63565)
- Session used: 2021-09-03; filings known on 2021-09-02
- EDGAR filings: https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=711404&type=10-&dateb=&owner=include&count=40
- revenue_growth -> 
- gross_margin -> 
- operating_margin -> 
- price_momentum -> 
- surprise_trend -> 
- surprise_dispersion -> 
