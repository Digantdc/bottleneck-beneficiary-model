# T_PIT_REBUILD - does the tightness edge survive point-in-time membership? (lane D-T2, 2026-10-08)
Code: `code/build_layer_T_pit.py` (layer), `code/run_t_pit_rebuild.sh` (walk-forward reruns), `code/t_pit_rebuild_eval.py` (this report; numbers in `results/T_PIT_REBUILD.json`). Layer doc: `docs/FEATURES_T_pit.md`. Old = `results/walkforward_theme_v1.json` (T from R1's hindsight list, lane D-T); new = `results/walkforward_theme_v1_pitT.json` (T from lane D-U's PIT themes). Same universe (`data/theme_universe_core_union.parquet`), same harness, same seeds: every benchmark reproduces to the digit.

## Verdict
**No: the tightness edge does not survive point-in-time membership as a consistent signal.** With T defined for 99.9% of core-union member-months (old 43%, R1 names only), logit_T drops from +15.2 [+7.6, +23.8] to +11.5 [+2.8, +22.2]; Q5 precision 0.291 -> 0.241, hit50 0.36 -> 0.29, level with bench_vol (+12.4) and logit_P (+12.8). Every PIT variant keeps a positive pooled figure (no-cust +11.6, strict +12.9, equal-weight member-median composite +13.9, its logit_PT +19.3), but that figure is one year: in 2025 the T models rotated into packaging/optics names and earned +105 to +133 pp, while 2019-24 averaged -1.0 (Sum/Sum) and +1.9 (EW) pp a year, against +8.7 for the leaky old layer. The leak was most of the old result: today's R1 names alone out-earned a random floored name by 16.6 pp, 81% of old logit_T's 20.5 pp margin (99% of its picks were R1 names; the T values added ~3.9 pp). The hyperscaler capex pulse carries nothing (logit_T with / without it +11.5 / +11.6; it is the same number for every name in a month). The earlier-cycle wins were leak too: EV +26.5 -> +5.3 [-2.2, +13.4], solar +25.6 -> +2.6 [-4.5, +9.6]; 5G +12.8 -> +16.1, below logit_P (+28.1). The stock-level T_comp tercile sort on PIT members is +12.8 pp [+0.3, +17.1] (old list +0.1), but single-theme names give +3.8 and the theme-level rank IC (+0.10) is positive only in 2017, 2020, 2023, 2024, 2025: theme breadth under the max rule plus the 2023-25 boom. Separately, the walk-forward universe leaks: the core union keeps names in gap months because they re-enter later (bench_vol's gap picks +43 pp vs +5); on strictly active months bench_vol is +0.8 and logit_P +2.8, so the benchmark bar of +12 pp was itself inflated. Drop the 'tightness +15 pp' claim. The only thread worth carrying is the equal-weight T as context next to P (active months: logit_PT EW +17.7, ex-2025 +1.4 vs logit_P -5.6), to be re-tested on the active universe as 2026 cohorts mature.

## 1. What was rebuilt
- Segments = D-U's EDGAR full-text themes (US, `pit` = True): core pool ai_buildout_core, power, memory, packaging_optics, cooling, capacity, pivot; cycle pool adds 5g_2019, ev_2019, solar_2019, semi_shortage_2021, crypto_mining_2017. A name enters a theme's Sum/Sum only in months entry_month <= m < exit_month; theme composites and features otherwise follow lane D-T exactly (D-B fact engine, matched Sum/Sum, expanding percentiles of strictly earlier months). Spells starting 2015-03 (first evaluable FTS quarter) also form the 2010-15 percentile baseline (theme rows flagged `baseline`; no symbol row before its own entry).
- Symbol files (keyed fdate, symbol; T_ names as the harness): several themes -> max composite (`T_theme`, `T_themes`); `T_grp_comp` = mean composite over the name's themes. Gap months inside the core union carry the last active theme set (`T_active` = 0) so missingness says nothing; `_strict` drops them; `_nocust` removes the hyperscaler capex component and T_cust_*/T_cb_*; `_cycles` uses the cycle pool (the core-pool file leaves 5G/EV/solar members outside AI themes without T, i.e. the shortcut again).
- Harness: `code/wf_theme.py` gained env overrides `T_FILE` (default `layer_T_symbol.parquet`, unchanged) and `PRED_DIR` (so reruns do not overwrite `validation/theme_preds/`); snapshot `state/snapshots/wf_theme.py.20261008-134545.bak`.

## 2. Coverage: share of walk-forward member-months with T_comp
| universe (rows) | old D-T: all / R1 names / others | new main | new strict | new no-cust | new cycle pool |
|---|---|---|---|---|---|
| core_union (22,348) | 0.43 / 0.96 / 0.00 | 0.999 | 0.79 | 0.996 | 1.000 |
| core_active (17,766) | 0.45 / 0.96 / 0.00 | 1.000 | 1.00 | 0.996 | 1.000 |
| 5g_2019 (13,028) | 0.30 / 0.97 / 0.00 | 0.417 | 0.31 | 0.417 | 1.000 |
| ev_2019 (19,457) | 0.14 / 0.98 / 0.00 | 0.245 | 0.18 | 0.244 | 1.000 |
| solar_2019 (35,314) | 0.15 / 0.96 / 0.00 | 0.225 | 0.16 | 0.224 | 1.000 |
Old T existed for 96% of R1 names' member-months and 0% of the others: inside the union 'has T' = 'is on today's R1 list'. New main: 99.9% (tested >= 95% overall and for both groups in `tests/test_layer_T_pit.py`).

## 3. Walk-forward, AI-era core union (OOS 2019-25, floored top-10 per month, 12m excess vs the union EW)
| config | old excess pp [CI] | new excess pp [CI] | Q5 prec old / new (base 0.183) | hit50 old / new | median pick old / new | lose>50% old / new |
|---|---|---|---|---|---|---|
| bench_mom | +7.0 [-0.5, +16.3] | +7.0 [-0.5, +16.3] | 0.258 / 0.258 | 0.290 / 0.290 | +10% / +10% | 11.1% / 11.1% |
| bench_vol | +12.4 [+0.6, +22.7] | +12.4 [+0.6, +22.7] | 0.293 / 0.293 | 0.312 / 0.312 | +3% / +3% | 19.5% / 19.5% |
| bench_rand | -7.7 [-11.3, -4.0] | -7.7 [-11.3, -4.0] | 0.182 / 0.182 | 0.200 / 0.200 | +9% / +9% | 4.5% / 4.5% |
| logit_P | +12.8 [+1.9, +24.4] | +12.8 [+1.9, +24.4] | 0.290 / 0.290 | 0.319 / 0.319 | +9% / +9% | 19.5% / 19.5% |
| logit_T | +15.2 [+7.6, +23.8] | +11.5 [+2.8, +22.2] | 0.291 / 0.241 | 0.360 / 0.288 | +29% / +16% | 6.4% / 4.8% |
| logit_PT | +12.4 [+2.8, +23.1] | +13.7 [+1.7, +26.8] | 0.297 / 0.267 | 0.340 / 0.306 | +12% / +11% | 17.4% / 14.8% |
| logit_T no-cust | | +11.6 [+2.9, +21.8] | - / 0.243 | - / 0.294 | - / +16% | - / 4.8% |
| logit_PT no-cust | | +12.2 [+1.5, +23.8] | - / 0.270 | - / 0.312 | - / +12% | - / 14.8% |
| logit_T strict (NaN in gaps) | | +12.9 [+2.8, +25.0] | - / 0.243 | - / 0.290 | - / +16% | - / 5.7% |
| logit_PT strict (NaN in gaps) | | +10.8 [-0.8, +22.7] | - / 0.263 | - / 0.307 | - / +9% | - / 17.0% |
| logit_T EW member-median composite | | +13.9 [+5.0, +24.8] | - / 0.268 | - / 0.336 | - / +19% | - / 4.7% |
| logit_PT EW member-median composite | | +19.3 [+9.4, +31.0] | - / 0.297 | - / 0.343 | - / +13% | - / 14.8% |

By year, top-10 excess pp (old / new; T rows identical in a theme, so 'ties' = top-10 with every name tied at the cut-off included):
| config | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | ex-2025 (month-EW) |
|---|---|---|---|---|---|---|---|---|
| logit_T old / new | +20 / +5 | -14 / -7 | -9 / +0 | +25 / +1 | +20 / +21 | +11 / -26 | +68 / +112 | +8.7 / -1.0 |
| logit_PT old / new | +29 / +30 | +43 / +36 | -23 / -15 | -13 / -27 | -15 / -11 | +17 / -3 | +62 / +110 | +6.3 / +1.7 |
| logit_T ties old / new | +5 / -3 | -16 / -4 | -10 / +1 | +24 / -11 | +16 / +17 | +13 / -26 | +66 / +110 | pooled +13.6 / +8.6 |
| logit_T EW new | +5 | -8 | -5 | +24 | +3 | -8 | +110 | +1.9 |
| logit_PT EW new | +24 | +48 | -13 | -21 | -3 | +13 | +110 | +8.0 |
| bench_vol | +38 | +88 | -38 | -21 | -29 | +45 | +21 | +11.5 |
| logit_P | +32 | +68 | -22 | -20 | -34 | +14 | +63 | +6.5 |
New logit_T picks by theme (count of top-10 slots): 2019 power 93, memory 17; 2020 packaging_optics 57, capacity 30; 2021 power 66, ai_buildout_core 22; 2022 power 92, memory 17; 2023 ai_buildout_core 62, capacity 20; 2024 cooling 43, capacity 41; 2025 packaging_optics 54, capacity 26.

## 4. How much was the membership leak (core union, OOS months, floored names, month-EW 12m excess pp)
- Any floored name: -5.3 [-6.5, -4.2]. Names WITH old T (R1 list): +11.3 [+6.8, +16.4]. Names without: -19.3 [-23.0, -15.9]. A random pick from the R1 names alone beats a random floored pick by +16.6 pp.
- Old logit_T +15.3 = -5.3 (random floored) + 16.6 (membership) + 3.9 (T values within the R1 list): the leak is 81% of its margin over a random floored pick. 99.3% of old logit_T picks were R1 names (base 48%).
- New logit_T: 63% R1 names (PIT theme membership, e.g. power names in 2019-22), 78% multi-theme names (base 24%: the max rule lifts them), 13% gap-month rows (base 26%). Ties at the cut-off in 50 of 81 months; ties expanded +8.6 [-0.4, +19.2] vs +13.6 [+5.5, +22.1] old.

## 5. The walk-forward universe leaks too: core-union gap months
`theme_universe_core_union.parquet` keeps a name from its first core entry to its final exit, so months between spells (26% of floored OOS rows) are in the universe only because the name re-enters a core theme LATER. On average gap rows earn -10.9 [-14.1, -7.7] vs active -3.9 [-5.1, -2.6], but the volatile ones are later re-entrants in their boom years: bench_vol's gap picks (19% of its picks; ENPH 26, FCEL 24, AEHR 23, LITE 18) earned +43.1 pp vs +5.3 for its active picks; logit_P +14.1 vs +12.4; new logit_T -16.8 vs +15.8. Rerun on strictly active months (`data/theme_universe_core_union_active.parquet` = merged core spells; `results/walkforward_theme_active_pitT.json`; first OOS year 2020, too few training rows for 2019):
| config | union (main session) | active-only (PIT) | Q5 prec union / active |
|---|---|---|---|
| bench_mom | +7.0 [-0.5, +16.3] | +1.0 [-5.5, +8.7] | 0.258 / 0.226 |
| bench_vol | +12.4 [+0.6, +22.7] | +0.8 [-7.5, +9.1] | 0.293 / 0.232 |
| bench_rand | -7.7 [-11.3, -4.0] | -3.4 [-8.1, +1.8] | 0.182 / 0.183 |
| logit_P | +12.8 [+1.9, +24.4] | +2.8 [-7.0, +13.4] | 0.290 / 0.232 |
| logit_T | +11.5 [+2.8, +22.2] | +8.8 [-3.2, +21.3] | 0.241 / 0.213 |
| logit_PT | +13.7 [+1.7, +26.8] | +3.8 [-6.6, +14.1] | 0.267 / 0.229 |
| logit_T EW | +13.9 [+5.0, +24.8] | +12.8 [+2.1, +24.6] | 0.268 / 0.257 |
| logit_PT EW | +19.3 [+9.4, +31.0] | +17.7 [+5.2, +30.9] | 0.297 / 0.287 |

Active-only universe by year (top-10 excess pp; ex-2025 and ties-expanded are month-EW):
| config | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | ex-2025 | ties expanded |
|---|---|---|---|---|---|---|---|---|
| bench_vol | +49 | -33 | -29 | -32 | +37 | +14 | -0.7 | +0.8 |
| logit_P | +28 | -16 | -21 | -28 | +8 | +59 | -5.6 | +2.8 |
| logit_T | -14 | -6 | -2 | +9 | -22 | +114 | -6.9 | +6.9 |
| logit_T EW | +0 | -6 | +18 | -7 | -10 | +105 | -1.1 | +10.7 |
| logit_PT | +16 | -8 | -28 | -26 | +2 | +86 | -8.6 | +3.8 |
| logit_PT EW | +20 | -7 | -11 | -9 | +13 | +127 | +1.4 | +17.7 |

## 6. Earlier cycles (H6), PIT universe per theme, T from the cycle pool (`results/walkforward_cycle_<theme>_pitT.json`)
| theme | config | old (R1 T) | new PIT T | new no-cust | Q5 prec old / new |
|---|---|---|---|---|---|
| 5g_2019 | bench_mom | +15.4 | +15.4 [+9.9, +21.4] | | 0.300 / 0.300 |
| 5g_2019 | bench_vol | +15.4 | +15.4 [+6.9, +24.2] | | 0.320 / 0.320 |
| 5g_2019 | bench_rand | - | -2.7 [-6.0, +0.2] | | - / 0.223 |
| 5g_2019 | logit_P | +28.1 | +28.1 [+10.3, +50.8] | | 0.296 / 0.296 |
| 5g_2019 | logit_T | +12.8 [+7.5, +18.2] | +16.1 [+7.6, +26.2] | +16.4 [+7.9, +26.6] | 0.298 / 0.254 |
| 5g_2019 | logit_PT | +15.2 [+5.0, +28.9] | +27.5 [+11.6, +47.5] | +26.8 [+11.3, +46.3] | 0.309 / 0.270 |
| ev_2019 | bench_mom | +2.6 | +2.6 [-3.6, +8.4] | | 0.245 / 0.245 |
| ev_2019 | bench_vol | +6.9 | +6.9 [-1.0, +15.0] | | 0.258 / 0.258 |
| ev_2019 | bench_rand | - | -6.5 [-9.5, -3.1] | | - / 0.171 |
| ev_2019 | logit_P | -11.6 | -11.6 [-17.8, -4.9] | | 0.195 / 0.195 |
| ev_2019 | logit_T | +26.5 [+19.7, +33.8] | +5.3 [-2.2, +13.4] | +5.1 [-2.7, +12.7] | 0.402 / 0.221 |
| ev_2019 | logit_PT | +20.3 [+10.6, +30.8] | -3.7 [-11.4, +4.1] | -3.9 [-11.4, +3.3] | 0.367 / 0.225 |
| solar_2019 | bench_mom | +20.6 | +20.6 [+10.8, +30.4] | | 0.359 / 0.359 |
| solar_2019 | bench_vol | +34.8 | +34.8 [+17.6, +52.5] | | 0.353 / 0.353 |
| solar_2019 | bench_rand | - | -4.0 [-7.5, -0.4] | | - / 0.180 |
| solar_2019 | logit_P | +28.4 | +28.4 [+13.6, +43.5] | | 0.317 / 0.317 |
| solar_2019 | logit_T | +25.6 [+17.6, +34.2] | +2.6 [-4.5, +9.6] | +3.8 [-3.7, +11.2] | 0.393 / 0.225 |
| solar_2019 | logit_PT | +20.9 [+9.9, +32.1] | +16.2 [+3.8, +29.5] | +16.4 [+2.0, +30.3] | 0.354 / 0.281 |

## 7. Stock level (M-H2 test 3): top-minus-bottom T_comp tercile, 12m excess pp, floored, lag 0
Old = R1 US names with D-T's T (`results/h2_tightness_lead_v0.json`); new = PIT core-theme members in their active months (353 symbols) with T from `data/layer_T_symbol_pit.parquet`, run through `h2_tightness_lead.stock_level` unchanged (CI resamples segments/themes; only 7 themes now, so CIs are coarse).
| year | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2017-25 [CI] | within momentum | FM slope (t) | lose>50% top / bottom |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| old | -2 | -10 | -3 | +18 | -15 | -21 | +17 | +9 | +10 | +0.1 [-9.2, +7.2] | +0.3 | -0.7 (-0.1) | 3.5% / 2.8% |
| new | +12 | +2 | +13 | +9 | -4 | -12 | +24 | +12 | +75 | +12.8 [+0.3, +17.1] | +11.4 | +18.9 (+2.0) | 4.3% / 4.5% |
Ex-2025 (2017-24 mean): old -0.8, new +7.0. Where the new spread comes from (same sort, 12m excess pp):
| variant | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 | 2017-25 | ex-2025 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| single-theme names only | +9 | -1 | +2 | +13 | +0 | -18 | +17 | +11 | +1 | +3.8 | +4.1 |
| multi-theme names only | +4 | +8 | +18 | +5 | -1 | +10 | +28 | +29 | +135 | +23.1 | +12.7 |
| theme level: EW members, top third minus bottom third of themes | +8 | -1 | +4 | -2 | -7 | +15 | +30 | +10 | +32 | +9.3 | +7.1 |
Theme-level rank IC of tight_comp vs next-12m member excess: mean +0.10; by year 2017 +0.12, 2018 -0.07, 2019 -0.02, 2020 +0.06, 2021 -0.15, 2022 -0.10, 2023 +0.46, 2024 +0.33, 2025 +0.35. The max-composite rule ranks multi-theme names (in several AI theme vocabularies at once) above single-theme names, so the pooled sort mixes tightness with theme breadth.

## 8. Files, runs, open issues
- Data: `data/layer_T_pit.parquet` (fdate, theme), `data/layer_T_symbol_pit.parquet` (+ `_nocust`, `_strict`, `_ew`, `_cycles`, `_cycles_nocust`), `data/layer_T_pit_meta.json`, `data/theme_universe_core_union_active.parquet`. Results: `results/walkforward_theme_v1_pitT*.json`, `results/walkforward_theme_active_pitT[_ew].json`, `results/walkforward_cycle_{5g,ev,solar}_2019_pitT[_nocust].json`, `results/walkforward_theme_v1_oldT_repro.json` (old run reproduced for the pick diagnostics). Predictions: `validation/theme_preds_dt2/`.
- Run: `python3 code/build_layer_T_pit.py > state/lane_dt2_build.log 2>&1` (12 s) then `bash code/run_t_pit_rebuild.sh` (~40 s, logs `state/dt2_wf_*.log`, ends with this report). Tests: `python3 -m pytest -q tests/test_layer_T_pit.py`.
- Open: (1) PIT themes are broad and their Sum/Sum is led by mega-caps and text false positives (largest member's share of theme revenue at the last fdate: memory AAPL 51%, power BRK-A 19%, pivot NVDA 91%, solar_2019 BAC 7%; docs/FEATURES_T_pit.md), so T is a coarse theme-rotation signal; the equal-weight variant removes the weighting (`_ew`), a cleaner PIT segment set (SIC- or revenue-filtered membership) is untested. (2) The core union's gap months are a look-ahead (section 5) - the main session should switch the walk-forward universe to `theme_universe_core_union_active.parquet` or document why not. (3) The harness's within-month tie-break is alphabetical; theme-level features tie often, so report ties-expanded numbers for T configs. (4) T_cb_* still use R1's compute-buyer list (market-level, rank-inert).
