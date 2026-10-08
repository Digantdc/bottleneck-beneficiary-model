# LANE H: two-layer product build (2026-10-08). DONE, localhost only (nothing deployed or published)
Files: code/build_outputs_v1.py · results/outputs_today_v1.csv (447 rows) + results/outputs_meta_v1.json · MODEL_CARD.json (M-024) ·
docs/OUTPUTS_v1.md (column dictionary, layers, segment map) · tests/test_outputs_v1.py (21 pass). Shared edit: model-risk-platform/pipeline/
models_registry.json + M-024 (snapshot model-risk-platform/state/snapshots/models_registry.json.pre-M024-20261008-142655; md5 c8a0dea5 ->
e45d2e66; anchored insert after M-023; atomic replace).
Run: `python3 code/build_outputs_v1.py [--top 15]` (~1 s, offline), then `cd sp500-dashboard && python3 pipeline/engine_models.py`.
Result: as_of 2026-10-06 (M-001 US score date). Universe 447 current members (spells through 2026-09), 376 scored by M-001, 329 pass the
walk-forward floor (USD 10M/day, USD 5) = Hub screen; basket = first 10 by score (XNDU LWLG BW ALOY POET NVTS MXL AEHR FCEL NUAI), labelled
not validated. Judgment: 127 in R1; 122 mapped to a section-R constraint (102 confirmed; 20 no data = #10/#11/#14/#15); 25 names with
verified deals (49 rows); RPO top-decile flag 20 (threshold +18.8 pp, 387 floored reporters); 8-K contract <= 365 d: 23.
Engine (live; last run after the final CSV): M-024 [Model · Rule] tier 2 vv1 outputs=ok hist=1; feed 3.35 MiB; vintage 2026-10-06 persisted
(329 picks, entry_close on all); rating class NOT VALIDATED; perf_std ranker h=252 (early until ~2027-10).
Card: validate_card 0 errors, 1 warn (no validation date: true while V1 runs). Summary numbers all from MODEL_DECISION_v1.md (test-enforced).
Choices beyond the brief:
- Screen = in_universe_floored, not in_universe: the claim and walk-forward used floored rows, and the universe's top M-001 scores are mostly
  sub-USD 5 or illiquid (CSV ranks 1-9, 11-13). `in_universe` (all True) stays as a column.
- mcap: data/mcap_pit_us.parquet latest only when trusted (lane D-N rule); else TradingView's mcap from M-001's file (PIT ADR rows are
  2-20x off: TM, IMOS, CX). Source per row in mcap_src.
- Segment -> constraint is a written judgment table (SEG2CON = docs/OUTPUTS_v1.md); tickers named in section R override it.
- score written unrounded: M-001 has exact ties among its quantized low scores (ranks 318-376), broken by symbol.
Open: (1) card validation block waits for docs/VAL_DECISION_v1.md; (2) layer N is preliminary (D-N still running): rebuild after it lands;
(3) no scheduled monthly job yet; (4) feed entry 224 KB (329 rows with thesis); the hub-summary 40 KB budget warning predates M-024;
(5) 71 members are not scored by M-001 (BRK-B, LUMN, DBRG ...); (6) publish = main session.
