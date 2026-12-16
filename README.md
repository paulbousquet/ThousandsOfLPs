# Figure 1 of Oyegoke and Willems (2026)

Python replication of Figure 1 in

> Oyegoke, Joseph, and Tim Willems (2026). "We just ran thousands of local projections: here is what we learned about monetary policy." Bank of England Staff Working Paper No. 1,218, December. [PDF](https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2026/ran-thousands-of-local-projections-what-we-learned-about-monetary-policy.pdf)

![](output/figure1.png)

```
pip install -r requirements.txt
python build_data.py   # writes data/monthly.csv
python figure1.py      # writes output/figure1.{pdf,png} and output/irf_bands.csv
```

`build_data.py` reads every series from its source URL (FRED, FRBSF, Wu–Xia, Federal Reserve Board, Yahoo). The exception is the S&P Global monthly GDP index, because spglobal.com refuses scripted downloads. Save [the file](https://www.spglobal.com/content/dam/spglobal/mi/en/documents/products/MI_0926_SEPT_US-Monthly-GDP-History-Data.xlsx) to `raw/` by hand.

## Differences from the paper

We compare our medians with the paper's plotted medians, read from the vector graphics in its PDF. The RMSE over h = 0–24 is:

- PCE: 0.039
- GDP: 0.037
- unemployment: 0.017
- fed funds rate: 0.006

Our responses are slightly stronger, mostly at long horizons:

- PCE is up to 0.07 pp lower from h = 14.
- GDP is up to 0.07 pp lower at h = 15–22, and up to 0.05 pp lower before that.
- Unemployment is up to 0.04 pp higher from h = 20.

Likely sources:

- Data vintage. Series were pulled in December 2026, and the S&P GDP file is the September 2026 release.
- S&P 500 is the Yahoo month-end close, not Refinitiv.
- Table 2 says only "deflated by CPI". We use NSA CPI-U (`CPIAUCNS`), which matches the figure better than the seasonally adjusted series.
