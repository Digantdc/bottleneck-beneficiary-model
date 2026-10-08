# LANE D-T2 - layer T rebuilt with point-in-time theme membership (DONE 2026-10-08, offline, no model kept)
New files: code/build_layer_T_pit.py · code/run_t_pit_rebuild.sh · code/t_pit_rebuild_eval.py · tests/test_layer_T_pit.py · docs/FEATURES_T_pit.md (generated)
  data/layer_T_pit.parquet (fdate, theme; 12 PIT themes + 2 customer levels x 202 fdates) · data/layer_T_symbol_pit.parquet (fdate, symbol; harness T_ names)
  + _nocust / _strict / _ew / _cycles / _cycles_nocust variants · data/layer_T_pit_meta.json · data/theme_universe_core_union_active.parquet
  results/T_PIT_REBUILD.md (117 lines) + .json · results/walkforward_theme_v1_pitT{,_nocust,_strict,_ew}.json · walkforward_theme_active_pitT{,_ew}.json
  walkforward_cycle_{5g,ev,solar}_2019_pitT{,_nocust}.json · walkforward_theme_v1_oldT_repro.json · preds validation/theme_preds_dt2/ · logs state/dt2_*.log, state/lane_dt2_build.log
Shared edit: code/wf_theme.py + env T_FILE and PRED_DIR (defaults unchanged); snapshot state/snapshots/wf_theme.py.20261008-134545.bak; md5 8819f981 -> c846059d.
Run: python3 code/build_layer_T_pit.py > state/lane_dt2_build.log 2>&1 (12 s, md5-stable); bash code/run_t_pit_rebuild.sh (~60 s, ends with the report).
Tests: python3 -m pytest -q tests/test_layer_T_pit.py -> 15 passed (incl. core-union coverage >= 95% for R1 and non-R1 names, truncation PIT test); D-T 15 + H2 10 still pass.
Design: segments = D-U PIT themes (core 7; cycle pool +5); Sum/Sum only while entry <= m < exit; 2015-03 spells give a flagged pre-2015 percentile baseline;
  max composite per name (T_theme); gap months carry the last theme (T_active = 0). T_comp covers 99.9% of core-union member-months (old 43%: R1 96%, others 0%).
RESULTS (core union, OOS 2019-25, old -> new; benchmarks reproduce exactly):
- logit_T +15.3 [7.6, 23.8] -> +11.5 [2.8, 22.2]; Q5 0.291 -> 0.241; hit50 0.36 -> 0.29; level with bench_vol +12.4 and logit_P +12.8.
- All PIT variants stay positive pooled (no-cust +11.6, strict +12.9, EW member-median +13.9, logit_PT EW +19.3) but 2025 alone is +105..+133 (packaging/optics
  picks); 2019-24 averages -1.0 (Sum/Sum) / +1.9 (EW) pp a year vs +8.7 for the old layer. Ties at the top-10 cut in 50/81 months (ties-expanded +8.6).
- Leak: R1 names alone +11.3 vs any floored name -5.3 -> 16.6 pp = 81% of old logit_T's margin; 99% of old picks were R1 names.
- Customer capex pulse adds nothing (+11.5 with, +11.6 without). Cycles: EV +26.5 -> +5.3, solar +25.6 -> +2.6 (CIs include 0); 5G +12.8 -> +16.1 < logit_P +28.1.
- Stock-level terciles: +12.8 [+0.3, +17.1] (old +0.1) but single-theme names +3.8; theme-level IC +0.10, positive only 2017/2020/2023-25 (breadth + boom).
- Universe look-ahead (new): the core union keeps names in gap months because they re-enter later (26% of floored OOS rows); bench_vol gap picks +43 pp vs +5.
  Strictly active universe: bench_vol +0.8, logit_P +2.8, logit_T +8.8, logit_T EW +12.8, logit_PT EW +17.7 (ex-2025 +1.4 vs logit_P -5.6).
VERDICT: drop "tightness +15 pp". T survives only as a theme-level context feature (EW form) next to P, unproven outside 2025.
OPEN: (1) main session: move the walk-forward universe to theme_universe_core_union_active.parquet (bar of +12 pp was inflated); (2) PIT themes' Sum/Sum is led by
  mega-caps / text false positives (memory AAPL 51%, pivot NVDA 91%) - prefer _ew; cleaner PIT segments untested; (3) wf_theme top-K tie-break is alphabetical;
  (4) validation/theme_preds/ already had mixed provenance from the concurrent 10:38 runs - D-T2 preds are in theme_preds_dt2/; (5) T_cb_* still R1's buyer list.
