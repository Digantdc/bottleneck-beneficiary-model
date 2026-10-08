# LANE D-M - US split register + point-in-time market cap (unblocks D-B value/mcap features) - 2026-10-08 - DONE (local files only)
Inputs read-only: growth-model/data/{sec_facts_wide,ohlcv_deep,dataset_deep_v4a}.parquet; sp500-dashboard/web/data/fundamentals.json (validation only)
## Files
- code/build_split_register_us.py (~55 s; `--doc-only` rewrites the doc) -> data/split_register_us.parquet (616 applied splits, 471 symbols), data/split_candidates_us.parquet (2,925 candidates + verdicts), data/mcap_pit_us.parquet (378,956 rows = D-B grid, 2010-01..2026-10-06), results/mcap_pit_validation.json, docs/MCAP_PIT.md
- tests/test_split_register.py: 15 passed (synthetic locator + filing helpers + hand list + share continuity + known caps); D-B/P tests still pass. Outputs md5-identical across 3 builds.
## Method (docs/MCAP_PIT.md)
- Candidates: consecutive cover-page counts (>=1.8x / <=0.56x within 10% of a common factor) + restated CSO/WASO comparatives (exact n or 1/n within 1%).
- Ex-date from the panel's own decimals: raw prices sit on the cent grid and raw volumes are whole, so adjusted values carry m(t); per-day log-likelihood (pre vs post scale), change point = argmax. Known splits score 40-730 nats, split-free windows 0-7. A refutation (pre-window days on the no-split grid) means the panel holds no such split, so nothing is undone.
- shares_adj = latest count known at fdate (filed+1, <=400 d) x splits after its unit date (cover: as-of date; CSO/WASO: filing date); mcap_pit = shares_adj x adjusted close. x1,000 unit errors rescaled; turnover outside [1e-5, 0.5]/day nulled (984 rows).
## Results (results/mcap_pit_validation.json)
- Hand list (12 forward incl. AAPL 2014 and GOOG for GOOGL + 8 reverse: GE, C, AMC, LCID, NVAX, SPCE, FCEL x2): recall 20/20, exact ex-date 17/20 (WMT -2 trading days; GE, AMC dated by filing window because their prices carry spin-off/APE adjustments), precision 21/21 on those symbols since 2009-07 (FCEL 2015 1:12 also found).
- Latest cohort 2026-10-06 vs TradingView mcap (n=2,755): median log ratio +0.010; within 10% 91% (domestic 95%, high-confidence 98%); off >2x 3.8% (domestic 1.4%, high 0.3%).
- 20 worst: 17 ADR ratios (VEON, PAM, JOYY, EC, AMX ~20 ...), ONC/ZLAB ADS ratios at 10-K filers (13, 10), MIR stale pre-IPO CSO count.
- Month-to-month share jumps >1.8x: 750 with raw counts -> 390 after the register.
## Open
- ADR / Up-C / dual-class counts are not corrected (flagged foreign_form / low confidence); use confidence high|medium and ~foreign_form for value/mcap features.
- Live-edge splits (method price_tail, 9 rows) are provisional until the next 10-Q; 2:1 dates can be off by days (MNST: located 08-21, volumes say 08-11).
- Price panel is survivor-only: delisted names (lane D-U's PIT universe) have no mcap_pit. Facts snapshot ends 2026-09-04: refresh before live scoring.
