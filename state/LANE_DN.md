# LANE D-N - customer-contract 8-K event set (US) + layer N - 2026-10-08 - DONE (no model fitted)
## Files
- code/build_contract_events_us.py (plan|fetch|sweep|tail|classify|features|validate), code/contract_rules_n.py (rules, no ML), code/edgar_cache_n.py (<=5 req/s, SEC_CONTACT UA, gzip cache)
- data/contract_events_us.parquet (229 rows = 228 filings; brief columns + eff_date, direction, counterparty_group, large_counterparty, value_kind, rule, acc)
- data/contract_filings_classified_us.parquet (6,107 docs with label/rule/phrase hits), data/layer_N_us.parquet (378,956 rows, N_* float32) + layer_N_meta.json
- data/edgar_8k_text/ (82 MB cache: docs, FTS pages, submissions, plan/sweep/tail/fetch_status) | docs/FEATURES_N.md (generated) | results/contract_events_validation_v0.{md,json} | tests/test_layer_N.py
## Budget (~6,235 SEC requests, 0 errors, 3.4/s)
- Fetched: core-union Item 1.01 2015-01->2026-10-08 (5,188 + 62 R2-deal 8-Ks + 99 rule-check), 713 Item 7.01/8.01 announcements from an EDGAR full-text sweep (86 pages), 45 post-snapshot filings (36 submissions JSON).
- Skipped: 2,014 core 1.01+2.03 filings without 3.02/7.01/8.01 (item-code financing rule; 0/99 sampled were contracts); 10,216 Item 1.01 filings of 987 earlier-cycle-only CIKs (their N_ = NaN); earnings releases (2.02) and 6-K filers out of scope.
## Results
- Events (unique filings, all classes/confidences) by year 2015..2026: 12, 5, 10, 10, 8, 11, 12, 19, 19, 25, 44, 53 = 228 (capacity 45, supply 52, customer 35, power 18, other 78).
- Counted in N_ (customer/supply/capacity/power, confidence high|medium): 98 filings, 56 symbols; 71 in 2024-26; 44% large counterparty, 46% with value.
- Recall vs R2 verified deals: 23/42 with any 8-K (55%); 21/31 customer-contract deal types (68%); 21/24 when the 8-K was not only an earnings release (88%). Misses = equity/JV deals (by design), earnings-release-only (HUT, IREN, APLD, AMZN, GLW, CIFR-AWS, COHR), OKLO (5.02), MSFT-OpenAI, CRWV-OpenAI May-25 (10-Q).
- Precision (my review, ~150 dev filings + the 20 printed): seller-direction events ~70-80%; unknown direction ~50% -> 'low', kept in file, not counted.
- Layer N: 424 symbols covered from 2015-01; only 1.3% of covered rows have an event in the last 365d (5.2% in 2026) -> too sparse for a cross-sectional feature before 2024.
## Open
- 8-K text cannot supply the ~470 events H3 wants: next = parse earnings releases (2.02 EX-99.1, sweep already finds them) + 6-K for FPIs (NBIS, TSM); then fetch tier 6 (earlier cycles, ~50 min).
- Harness reads data/layer_N.parquet; this lane wrote data/layer_N_us.parquet per brief -> main session: rename/symlink or point wf_theme.py at it (not done: shared harness).
- Known errors: supply addenda where the filer buys (direction), some counterparties (HUT Jul-26 'AEP Texas'), WULF-Anthropic value from 8-K body ($150m).
## Reproduce: source ../sp500-dashboard/pipeline/env.sh; network stages cached (see docs/FEATURES_N.md); offline: classify && features && validate (~3 min); python3 -m pytest -q tests/test_layer_N.py -> 19 passed
