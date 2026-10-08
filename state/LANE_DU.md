# LANE D-U - point-in-time theme universe (2026-10-08) - DONE
Brief: BRIEF.md s1/s3/H6 + problem_statement_v0 caveat (industry list missed NBIS, IREN, VST, CEG). Doc: docs/THEME_UNIVERSE.md. Files: code/build_theme_universe.py (builder: resumable, cached, detached; done marker state/du_build.done) - code/theme_universe_report.py (doc) -
  tests/test_build_theme_universe.py - data/theme_universe_pit.parquet (8,081 spells: 6,174 fts/PIT, 1,753 industry, 154 curated) -
  data/theme_evidence_quarterly.parquet (trailing counts) - data/edgar_fts_hits.parquet - data/theme_universe_pit_unmapped.parquet (5,906 spells,
  filers with no current symbol: survivorship) - data/edgar_fts/ (cache, ~2,200 gz JSON, 24 MB).
Run: source ../sp500-dashboard/pipeline/env.sh; nohup python3 code/build_theme_universe.py > state/du_build.log 2>&1 &  | --offline = from cache
  (0 requests, 26 s) | --end YYYY-MM-DD extends. Tests: python3 -m pytest -q tests/test_build_theme_universe.py -> 20 passed (no network).
Method: EDGAR full-text search 2015-01..2026-10-07, forms 10-K/10-Q/8-K plus 20-F/40-F/6-K (NBIS and, until FY25, IREN are foreign filers); 25 queries.
  Member = >= 2 filings (amendments excluded) in trailing 4 quarters; entry = first such quarter end; exit when the rule fails.
  FTS has no stemming and allows ONE OR group per query, so plurals/"hyperscale" are explicit and each "data center" spelling is its own query.
  Requests: estimate 2,095 (< 3,000, no coarsening); ~2,380 sent in all (plan, retries, probes) at <= 5/s; paging-drift gap 0.16% of documents.
CIK->symbol: growth-model sec_facts_wide, then SEC company_tickers.json; 11 predecessor CIKs linked (MRVL, AVGO, HUT manual-verified; 8 exact-name + succession).
Result (US symbols, Dec): AI-era CORE union 70 (2015) 81 (2017) 111 (2020) 161 (2023) 324 (2025) 447 (2026-09). The broad briefed AI rule
  ("artificial intelligence"/"generative AI" co-term) brings it to 774 by adding 327 AI adopters (software 67, biotech/pharma 28, banks).
  RECOMMEND AI_CORE_THEMES as the default universe; the broad union stays available.
Named check 17/19 as expected: NBIS cap 2024-03, IREN cap 2023-06, VST pwr 2024-09, CEG pwr 2022-03, MU mem 2015-03, SNDK mem 2025-03,
  MRVL AI 2019-09 (old CIK), NVDA 2015-03, AMD 2015-06, LITE pkg 2015-09, VRT 2020-03, BE 2018-09, OKLO 2024-06, CRWV 2025-06, APLD 2022-12,
  WULF 2024-03, CORZ 2024-03. COHR pkg LATER 2023-09 (filings rarely say "optical transceiver"; AI theme from 2018-12); CIFR cap EARLIER
  2021-06 (SPAC decks already pitched HPC). Recall checks: R1 US 127/171 in the core union (142 broad); owner watchlist 92/162 (103).
Non-US: universe.csv industry strings -> ai_buildout/power, entry = first Cockpit panel month (pit=False). merge_curated() already merged R1
  (154 rows: non-US at first panel month; US only where FTS has no AI-era spell, entering 2026-10). Rerun it when R1 changes.
Open: (1) lane M/P should re-cut the bar to beat on the core union (lane P used the provisional list). (2) Text times intent, not contracts
  (CIFR): pair it with lane D-B's 8-K/RPO events. (3) memory_pricing_2017 is thin (<= 8 names): use the memory theme for the 2017-18 H6 test.
  (4) 179 symbols have a CIK younger than their price history and no predecessor found (mostly IPO/SPAC/spin; listed in docs s7).
  (5) Non-US membership is still hindsight.
