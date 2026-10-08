# H2 tightness-lead test v0 - lane M-H2 (2026-10-08)
Question (BRIEF.md s2 H2): does component tightness LEAD the beneficiaries' returns by 1-3 quarters? Local files only; nothing is fitted for prediction.
Code `code/h2_tightness_lead.py`; every number is in `results/h2_tightness_lead_v0.json`. Sources: [T] `data/layer_T.parquet`, [TS] `data/layer_T_symbol.parquet`, [R1] `research/R1_beneficiaries.csv` (US rows), [U] `data/theme_universe_provisional.parquet` (292 names), [P] `growth-model/data/dataset_deep_v4a.parquet`.

## Verdict
- **LAGGING, not leading.** Pooled 3-month member excess returns rise with composite levels published 6-12 months LATER (lag -12 +7.9 (+2.6), lag -6 +6.2 (+2.3)) and with the composite's change published inside the same window (lag -3 change +4.9 (+3.4)); readings already published predict nothing positive: 14 of 15 tradeable pooled slopes (lags 0-12 x 3/6/12m) are negative, none with t > 2. Returns lead the published composite by ~6-12 months, ~3-9 months after allowing for the 91-day reporting lag.
- **High readings lean late-cycle (weak).** 12m excess per +0.5 composite at lag 0: -14.1 (-2.8) [-25, -5] (17 segments, 2011-09..2025-09); holds with returns clipped (-10.0 (-2.3)), members listed by 2018 (-10.2 (-2.7)) and 2012-18 alone (-10.3 (-3.9)); fades on liquid names (-2.5 (-0.6)) and on 34 segments with >= 2 members (-5.0 (-0.6)); negative in 8 of 8 variants, t < -2 in 4. The pull comes from revenue acceleration, gross-margin change and (2019+) RPO growth (feature-form table).
- **No stock-level value.** R1 US floored names, T_comp top-minus-bottom tercile: +0.1 pp 12m excess 2017-25 [-9, +7], positive in 4 of 9 years; within momentum terciles +0.3 pp; Fama-MacBeth T_comp -0.7 pp (t -0.1) beside momentum +7.3 pp (t +1.5); rank corr with r_12m 0.17. It neither adds to nor duplicates momentum.
- **Crossings add nothing.** After an up-cross of 0.7 the 12m excess is -2.9 pp vs all months [-9, +3] (-7.8 [-16, -1] in >= 3-member segments); after a down-cross of 0.3 -6.6 [-17, +1].
- **Pockets, not a mechanism.** Only hardware leans positive, at 3-12-month lags: grp:memory 12m lag 6 +69.9 (+2.7) [+6, +78] (cohorts to 2024-06 +36.1 (+3.0); one series, ~13 independent years, CI skewed by a few episodes), grp:equip lag 12 +38.7 (+2.4), 27 hardware segments pooled lag 9 +31.5 (+1.3); cooling is the mirror image (lag 3 -39.2 (-3.2) [-62, -12]). Power-equipment segments are positive at lag 0 (+47.5 (+2.3)) only through fuel cells (BE, FCEL): without them +8.4 (+0.7); 2012-18 -7.8 (-1.3).
- **Memory timeline: flagged mid-move, after Micron had doubled** - 2017-03 (MU's own composite; grp:memory peaked at 0.699) +176% off the 2016-03 trough, next 12m +78%; 2024-03 +104% off the 2023-02 trough, next 12m -25%; re-cross 2025-10 at $224 before the 2026 run to $1,154 (2026-06).
- **For lane M:** do not feed tight_comp as a positive 'about to be paid' signal, as a crossing, or as a monthly change; at most a sign-free late-cycle context feature (interacted with momentum) that must earn its place out of sample. A real lead needs data published BEFORE filings (part-2 indicators). Separately, R1 membership itself is look-ahead worth +13 pp/yr (median) inside [U] 2018-25 - see Test 4.

## Definitions
- Member return = equal-weight mean of the theme's R1 US members priced that month ([T] meta lists); excess = forward return minus the EW mean of all 292 [U] names that month. 3m = r_3m three month-ends later, 6m = fwd_ret_126, 12m = fwd_ret ([P]); fdate 2026-10-06 (part month) dropped.
- Lag L = composite published L months before the return window starts (L < 0: published after the window starts = timing diagnostic, not tradeable).
- Slope = pp of excess per +0.5 tight_comp (0.25 -> 0.75), segment fixed effects; (t) = Driscoll-Kraay, Bartlett, ceil(1.5h) lags (Newey-West for one series); [CI] = 95% month-block bootstrap (blocks of max(12, 2h) months move all segments together; 999 draws).
- Pooled population: segments with >= 3 R1 US members, >= 3 priced that month, >= 60 months in the 12m sample - 17 segments (months): compute-server 104, cooling 169, dc-builder 163, dc-reit 162, eda-ip 134, equip-subsystems 97, equip-test 103, equip-wfe 169, grid-powerconv 160, materials-copper 160, materials-water 169, miner-pivot 63, optics-module 148, power-btm-services 85, power-engine-btm 169, power-gas-supply 160, power-utility 160.

## Test 1 - lead regressions
### Pooled lag table (population above; slope per +0.5 (DK t) [block CI])
| lag L | 3m | 6m | 12m |
|---|---|---|---|
| 0 | -4.2 (-2.6) [-8, -1] | -8.4 (-2.0) [-19, -0] | -14.1 (-2.8) [-25, -5] |
| 3 | -0.9 (-0.4) [-5, +3] | +1.4 (+0.2) [-10, +18] | -3.0 (-0.4) [-19, +11] |
| 6 | -2.0 (-1.1) [-5, +2] | -9.2 (-2.7) [-18, -4] | -9.9 (-2.0) [-21, -3] |
| 9 | -5.1 (-2.9) [-9, -2] | -6.7 (-2.2) [-13, -1] | -9.8 (-2.0) [-18, -1] |
| 12 | -2.1 (-1.2) [-5, +1] | -6.8 (-1.5) [-16, +2] | -4.4 (-0.8) [-16, +6] |
N (segment-months, period): 3m 2,505, 2011-09..2026-06; 6m 2,477, 2011-09..2026-03; 12m 2,375, 2011-09..2025-09. Largest |effect|: 3m lag 9 (-5.1), 6m lag 6 (-9.2), 12m lag 0 (-14.1); highest slope: 3m lag 3 (-0.9 (-0.4)), 6m lag 3 (+1.4 (+0.2)), 12m lag 3 (-3.0 (-0.4)).
### Timing profile (same segments; composite level and its 3-month change at month k-L; L < 0 = published after the window starts)
| L | 3m level | 3m change | 12m level | 12m change |
|---|---|---|---|---|
| -12 | +7.9 (+2.6) | +2.6 (+2.0) | +27.9 (+2.5) | +13.8 (+2.0) |
| -9 | +5.1 (+1.9) | -1.1 (-0.8) | +12.9 (+1.8) | +6.5 (+1.6) |
| -6 | +6.2 (+2.3) | +4.1 (+1.8) | +5.5 (+1.2) | +10.7 (+2.3) |
| -3 | +1.6 (+1.0) | +4.9 (+3.4) | -6.6 (-1.4) | +6.7 (+2.6) |
| 0 | -3.8 (-2.6) | -2.6 (-1.3) | -14.0 (-2.7) | -9.8 (-1.4) |
| 3 | -0.9 (-0.4) | +1.3 (+0.8) | -2.9 (-0.3) | +6.5 (+1.3) |
| 6 | -2.4 (-1.3) | +3.3 (+1.9) | -10.2 (-2.0) | +0.1 (+0.0) |
| 9 | -6.2 (-3.7) | -2.6 (-1.9) | -10.3 (-2.0) | -4.9 (-1.0) |
| 12 | -3.2 (-1.7) | +0.7 (+0.3) | -4.6 (-0.8) | +6.2 (+1.0) |
N: 3m 2,319 and 12m 2,342 segment-months (2011-12..2025-09; the composite known 12 months either side). Composite AR(1) 0.81, AR(12) -0.21 within segment: the 12-month lags are close to independent of lag 0.
### Robustness (slope per +0.5 (t); 12m cohorts 2011-09..2025-09 and 3m ..2026-06 unless the row names a period)
| specification | themes | 12m rows | 12m L0 | L3 | L6 | L9 | L12 | 3m L0 | 3m L9 |
|---|---|---|---|---|---|---|---|---|---|
| main: >= 3 priced members, unfloored | 17 | 2375 | -14 (-2.8) | -3 (-0.4) | -10 (-2.0) | -10 (-2.0) | -4 (-0.8) | -4 (-2.6) | -5 (-2.9) |
| segment + month fixed effects | 17 | 2375 | -13 (-1.7) | -4 (-0.5) | -16 (-2.8) | -18 (-2.4) | -12 (-1.5) | -5 (-1.8) | -5 (-2.0) |
| floored members and benchmark | 17 | 1867 | -2 (-0.6) | -5 (-2.1) | -6 (-1.7) | -9 (-2.2) | -4 (-1.1) | -1 (-0.3) | -4 (-2.6) |
| returns clipped at +300% | 17 | 2375 | -10 (-2.3) | -8 (-1.5) | -9 (-2.0) | -8 (-1.7) | -2 (-0.5) | -4 (-2.6) | -5 (-2.8) |
| members listed by 2018 only | 16 | 2308 | -10 (-2.7) | -6 (-1.4) | -8 (-1.6) | -8 (-1.5) | +1 (+0.2) | -3 (-1.7) | -4 (-2.3) |
| cohorts 2012-2018 | 16 | 1025 | -10 (-3.9) | -8 (-3.1) | -9 (-2.6) | -7 (-1.6) | +3 (+0.9) | -1 (-0.7) | -6 (-3.3) |
| cohorts 2019-2025 | 17 | 1350 | -13 (-1.5) | +5 (+0.4) | -7 (-0.8) | -9 (-1.1) | -7 (-0.6) | -6 (-2.3) | -4 (-1.5) |
| >= 2 priced members | 34 | 4540 | -5 (-0.6) | +0 (+0.0) | +0 (+0.0) | +3 (+0.4) | +7 (+1.1) | -2 (-1.4) | -2 (-1.8) |
| grp: families pooled | 13 | 2017 | -1 (-0.1) | +11 (+0.7) | +8 (+0.6) | +12 (+0.8) | +8 (+0.6) | -1 (-0.4) | -0 (-0.2) |
| hardware segments, >= 1 member | 27 | 3925 | +8 (+0.5) | +20 (+1.0) | +28 (+1.2) | +31 (+1.3) | +27 (+1.4) | -1 (-0.5) | +3 (+0.9) |
| power-equipment segments, >= 1 member | 8 | 898 | +48 (+2.3) | +34 (+1.5) | +5 (+0.3) | +2 (+0.1) | +7 (+0.4) | +9 (+1.6) | +5 (+0.9) |
|   same without power-fuelcell | 7 | 785 | +8 (+0.7) | +13 (+1.1) | +5 (+0.3) | -7 (-0.6) | -9 (-0.9) | +2 (+0.8) | -2 (-0.6) |
|   same, cohorts 2012-2018 | 5 | 291 | -8 (-1.3) | +1 (+0.1) | -4 (-0.4) | -8 (-0.9) | -8 (-1.7) | +7 (+1.2) | -1 (-0.3) |
Leave-one-segment-out, main 12m lag 0: -16.8 (without optics-module) to -8.2 (without miner-pivot). Hardware = compute, memory, equip, optics, network, packaging, foundry, storage, pcb, eda segments; power equipment = grid-cable, grid-epc, grid-hardware, grid-powerconv, grid-switchgear, power-gasturbine, power-engine-btm, cooling-power, power-fuelcell.
### Families (one series each: members' EW excess on the family composite, >= 3 priced members; slope per +0.5 (NW t); to 2025-09 for 12m)
| family (members) | 12m rows (from) | 3m L0 | L3 | L6 | L9 | L12 | 12m L0 | L3 | L6 | L9 | L12 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| grp:memory (4) | 160 (2012-06) | +5 (+0.7) | +7 (+1.4) | +8 (+2.4) | +12 (+2.9) | +13 (+3.0) | +31 (+2.0) | +52 (+2.9) | +70 (+2.7) | +77 (+2.3) | +62 (+1.8) |
| grp:equip (19) | 169 (2011-09) | -4 (-1.0) | -2 (-0.5) | +1 (+0.2) | +4 (+0.9) | +7 (+1.9) | +2 (+0.1) | +18 (+1.0) | +29 (+1.6) | +35 (+1.9) | +39 (+2.4) |
| grp:optics (14) | 161 (2012-05) | +7 (+1.8) | +9 (+1.6) | +9 (+1.5) | +10 (+1.3) | +9 (+1.3) | +53 (+1.5) | +62 (+1.6) | +61 (+1.7) | +51 (+1.5) | +32 (+1.1) |
| grp:cooling (9) | 169 (2011-09) | -3 (-1.1) | -5 (-1.6) | -8 (-3.1) | -9 (-2.9) | -7 (-2.1) | -36 (-2.9) | -39 (-3.2) | -40 (-2.5) | -36 (-2.0) | -21 (-1.1) |
| grp:grid (14) | 160 (2012-06) | +3 (+1.3) | +6 (+1.7) | +1 (+0.2) | +1 (+0.4) | -3 (-0.8) | +16 (+1.0) | +11 (+0.7) | +2 (+0.1) | -3 (-0.3) | -9 (-1.0) |
| grp:power (39) | 169 (2011-09) | +2 (+0.5) | +0 (+0.2) | +0 (+0.1) | -6 (-2.0) | -7 (-1.5) | -5 (-0.6) | -16 (-1.8) | -22 (-1.9) | -30 (-2.2) | -23 (-1.4) |
| grp:memory to 2024-06 (4) | 145 (2012-06) | -3 (-1.0) | +2 (+0.7) | +5 (+1.8) | +7 (+1.9) | +7 (+1.7) | +15 (+1.0) | +32 (+2.3) | +36 (+3.0) | +33 (+2.7) | +20 (+1.5) |
- Each eligible theme alone (30: 17 segments + 13 families; the 2 cust: sets have no composite in [T]), 3m: L0 10/30 positive, 0 t>2, 0 t<-2; L3 15/30 positive, 0 t>2, 0 t<-2; L6 11/30 positive, 1 t>2, 4 t<-2; L9 10/30 positive, 2 t>2, 6 t<-2; L12 13/30 positive, 2 t>2, 6 t<-2.
- Each eligible theme alone (30: 17 segments + 13 families; the 2 cust: sets have no composite in [T]), 12m: L0 12/30 positive, 0 t>2, 5 t<-2; L3 16/30 positive, 1 t>2, 4 t<-2; L6 10/30 positive, 1 t>2, 5 t<-2; L9 10/30 positive, 1 t>2, 4 t<-2; L12 13/30 positive, 4 t>2, 3 t<-2.
### Feature form (same 17 segments; pp per 1 within-segment SD of the regressor, crossings per event (t); 6m to 2026-03, 12m to 2025-09)
| form | 6m L0 | 6m L3 | 12m L0 | 12m L3 | 12m rows (from) |
|---|---|---|---|---|---|
| level | -2.5 (-2.0) | +0.4 (+0.2) | -4.3 (-2.8) | -0.9 (-0.4) | 2375 (2011-09) |
| change 3m | -2.8 (-1.1) | +3.1 (+1.5) | -3.2 (-1.4) | +2.0 (+1.2) | 2375 (2011-09) |
| change 6m | +0.3 (+0.3) | +2.1 (+1.3) | -1.0 (-0.7) | +1.7 (+0.9) | 2375 (2011-09) |
| pct rev_accel | -2.5 (-2.6) | +0.8 (+0.6) | -2.9 (-2.3) | +1.3 (+0.5) | 2365 (2011-09) |
| pct gm_chg | -2.6 (-1.6) | -0.8 (-0.4) | -5.8 (-2.0) | -4.4 (-1.8) | 2129 (2011-09) |
| pct inv_decline | +2.3 (+1.7) | +0.5 (+0.4) | +2.0 (+0.8) | -1.0 (-0.4) | 1870 (2011-09) |
| pct cust_capex_accel | -1.8 (-1.4) | +0.1 (+0.1) | -1.4 (-0.8) | +2.2 (+1.2) | 2375 (2011-09) |
| rev_yoy (raw) | -2.9 (-1.5) | +3.1 (+0.6) | -3.5 (-1.4) | +1.0 (+0.3) | 2375 (2011-09) |
| rpo_yoy (raw) | -1.5 (-0.7) | -3.4 (-1.8) | -6.6 (-3.0) | -7.8 (-2.8) | 1056 (2019-02) |
| cust_capex_yoy (raw) | -1.5 (-1.5) | -1.2 (-1.4) | +0.0 (+0.0) | +0.5 (+0.3) | 2375 (2011-09) |
| capex_to_rev (raw) | -7.6 (-1.5) | -7.8 (-1.2) | -6.4 (-1.4) | -5.9 (-1.0) | 2287 (2011-09) |
| up-cross in 3m | -3.2 (-0.9) | +10.3 (+0.7) | -5.4 (-1.0) | +8.8 (+0.7) | 2375 (2011-09) |
| down-cross in 3m | -0.1 (-0.1) | +1.2 (+0.3) | -0.3 (-0.1) | +2.1 (+0.4) | 2375 (2011-09) |

## Test 2 - transition events (segments; up = tight_comp > 0.7 after 6 months < 0.7; down = < 0.3 after 6 months > 0.3)
Mean member excess, pp; [CI] = 95% bootstrap over calendar years; diff = rows minus all months of the same population; periods 2011-09..2026-06 (3m), ..2026-03 (6m), ..2025-09 (12m).
| population | rows | N 12m (years) | 3m mean (diff) | 6m mean (diff) | 12m mean [CI] | 12m diff [CI] |
|---|---|---|---|---|---|---|
| >= 1 member | up-cross 0.7 | 195 (15) | +2.6 (+1.4) | +6.7 (+3.7) | +3.7 [-4, +12] | -2.9 [-9, +3] |
| >= 1 member | down-cross 0.3 | 185 (14) | -1.8 (-3.1) | -1.3 (-4.3) | +0.0 [-10, +7] | -6.6 [-17, +1] |
| >= 1 member | month > 0.7 | 836 (15) | +1.6 (+0.4) | +5.4 (+2.4) | +7.0 [-4, +19] | +0.4 [-7, +8] |
| >= 1 member | month < 0.3 | 1070 (16) | +0.2 (-1.0) | +2.3 (-0.8) | +7.2 [-1, +15] | +0.6 [-8, +7] |
| >= 1 member | all months | 8067 (16) | +1.3 (+0.0) | +3.0 (+0.0) | +6.6 [+1, +14] | -  |
| >= 3 members | up-cross 0.7 | 68 (13) | -1.4 (-1.8) | -1.0 (-2.4) | -6.2 [-12, -1] | -7.8 [-16, -1] |
| >= 3 members | down-cross 0.3 | 65 (14) | -2.6 (-3.0) | -0.5 (-1.9) | -0.4 [-14, +13] | -1.9 [-14, +10] |
| >= 3 members | month > 0.7 | 248 (14) | -0.9 (-1.3) | -0.7 (-2.1) | -9.4 [-16, +2] | -11.0 [-19, +1] |
| >= 3 members | month < 0.3 | 345 (16) | +0.7 (+0.3) | +3.1 (+1.7) | +9.0 [-1, +19] | +7.5 [-0, +16] |
| >= 3 members | all months | 2704 (16) | +0.4 (+0.0) | +1.4 (+0.0) | +1.6 [-4, +8] | -  |
- Events per family (segment level; up/down; mean 12m excess after up | after down, pp): power 48/47 (+17 | -3); optics 34/26 (+7 | +5); equip 24/21 (-10 | +25); materials 21/12 (+2 | -7); storage 13/11 (-7 | -22); grid 12/11 (+9 | +2); dc 11/10 (-12 | -17); memory 11/7 (+33 | +6); compute 9/9 (-4 | +21); eda 9/8 (-7 | -5); cooling 8/6 (+29 | -1); network 8/9 (-8 | -2); miner 6/3 (-25 | -39); neocloud 6/7 (+4 | -12); packaging 6/2 (-5 | +20); foundry 3/5 (-83 | -22); pcb 1/1 (- | +14).
### Memory timeline (grp:memory = MU, RMBS, SIMO, SNDK; Sum/Sum is mostly Micron; MU own = memory-hbm; flags U/D grp:memory, u/d MU own)
- 2016-18: MU 2016-03 $10.5 -> 2018-05 $57.6. grp:memory never reached 0.7 (max 0.699, 2017-08); MU own first >= 0.7 2017-03 after +176%, then +99% to the peak; the 2016-07 down-cross came 4 months after the price trough (a contrarian buy, in hindsight).
- 2023-26: MU 2023-02 $57.8 -> 2026-06 $1,154. grp:memory first >= 0.7 2024-03 after +104%, next 12m -25%, then fell to 0.53 and re-crossed 2025-10; the 2026 move (MU, SNDK, WDC, STX and SIMO together in [P]) dominates any memory fit.
| month | grp:memory | MU own | flag | MU $ | MU 12m trailing | MU next 12m |
|---|---|---|---|---|---|---|
| 2015-12 | 0.37 | 0.36 |  | 14.2 | -60% | +55% |
| 2016-03 | 0.32 | 0.32 |  | 10.5 | -61% | +177% |
| 2016-07 | 0.30 | 0.27 | Dd | 13.7 | -31% | +105% |
| 2016-12 | 0.50 | 0.49 |  | 21.9 | +55% | +99% |
| 2017-03 | 0.69 | 0.70 | u | 28.9 | +162% | +78% |
| 2017-06 | 0.58 | 0.58 |  | 29.9 | +117% | +82% |
| 2017-09 | 0.66 | 0.67 |  | 39.3 | +124% | +15% |
| 2017-12 | 0.43 | 0.42 |  | 41.1 | +85% | -20% |
| 2018-05 | 0.64 | 0.65 |  | 57.6 | +87% | -43% |
| 2018-12 | 0.35 | 0.34 |  | 31.7 | -24% | +69% |
| 2023-02 | 0.15 | 0.14 |  | 57.8 | -36% | +57% |
| 2023-09 | 0.19 | 0.18 |  | 68.0 | +33% | +47% |
| 2023-12 | 0.53 | 0.53 |  | 85.3 | +74% | -1% |
| 2024-03 | 0.72 | 0.72 | Uu | 117.9 | +99% | -25% |
| 2024-06 | 0.85 | 0.85 |  | 131.5 | +96% | -7% |
| 2024-09 | 0.86 | 0.86 |  | 103.7 | +59% | +77% |
| 2024-12 | 0.70 | 0.69 |  | 84.2 | -1% | +271% |
| 2025-04 | 0.56 | 0.56 |  | 76.9 | -33% | +605% |
| 2025-06 | 0.64 | 0.66 |  | 123.2 | -13% | +738% |
| 2025-10 | 0.71 | 0.73 | Uu | 223.8 | +107% | - |
| 2026-03 | 0.88 | 0.88 |  | 337.8 | +282% | - |
| 2026-06 | 0.83 | 0.83 |  | 1154.3 | +825% | - |
| 2026-09 | 0.82 | 0.85 |  | 1065.1 | +550% | - |

## Test 3 - stock level (R1 US symbols in [TS]; floored rows exp(log_dv) >= 1e7 and price >= $5; 12m excess vs the [U] EW mean)
Monthly T_comp terciles (162 symbols; T_comp is a segment number, so terciles are groups of segments). Spread = top minus bottom tercile, pp. Year CI: bootstrap over SEGMENTS within the year; pooled CI: 12-month block bootstrap of the monthly spreads. 2025 = Jan-Sep cohorts.
| cohort year | months | N top / bottom | L0 spread [CI] | L0 within momentum | L3 spread [CI] | momentum spread |
|---|---|---|---|---|---|---|
| 2017 | 12 | 29 / 28 | -2.1 [-13, +6] | -1.5 | -3.8 [-16, +6] | +2.1 |
| 2018 | 12 | 30 / 30 | -10.0 [-19, -1] | -12.1 | -8.1 [-17, +2] | -4.8 |
| 2019 | 12 | 30 / 29 | -2.6 [-16, +11] | -8.9 | +0.2 [-20, +26] | +6.2 |
| 2020 | 12 | 34 / 32 | +18.3 [+1, +36] | +15.4 | +13.7 [-11, +46] | -5.1 |
| 2021 | 12 | 38 / 37 | -14.8 [-27, -4] | -9.8 | -8.1 [-20, +2] | -14.0 |
| 2022 | 12 | 39 / 38 | -20.9 [-34, -7] | -19.3 | -16.3 [-31, -1] | +5.6 |
| 2023 | 12 | 41 / 40 | +16.9 [-6, +41] | +12.2 | -3.3 [-20, +10] | +24.8 |
| 2024 | 12 | 47 / 46 | +8.6 [-13, +38] | +9.0 | +3.0 [-15, +23] | +9.5 |
| 2025 | 9 | 49 / 49 | +9.6 [-31, +65] | +23.3 | +19.5 [-26, +82] | +13.2 |
| 2017-2025 pooled | 105 | 11,537 rows | +0.1 [-9, +7] | +0.3 [-9, +7] | -0.9 [-10, +5] | +3.9 [-4, +11] |
| 2012-2016 pooled | 60 | 4,074 rows | -0.6 [-2, +3] | +0.3 [-1, +3] | -0.4 [-3, +4] | -1.4 [-4, +1] |
- Does tightness add to momentum? No: Fama-MacBeth on centred ranks (NW 12), 2017-25: T_comp -0.7 pp (t -0.1), r_12m +7.3 pp (t +1.5); lag 3 T_comp +0.4 pp (t +0.1). Mean monthly rank correlation T_comp vs r_12m 0.17 - it does not duplicate momentum either; it is noise here.
- Picks losing > 50% in 12 months (2017-25): top tercile 3.5%, bottom 2.8%, all 3.0% (2012-16: 1.0% / 2.5% / 2.2%).
- Without single-member segments (143 symbols): L0 spread -0.5 pp [-10, +8]; L3 -0.9 pp [-10, +6].

## Test 4 - honesty
- Membership look-ahead: R1 is today's list applied to all history. 40 of 175 R1 US names entered [P] in 2019 or later (17 since 2023); 5 never (BITF, HIVE, PSTG, SLNH, UUUU). Pooled members' mean 12m excess: 2012-16 -3.0%, 2017-21 -3.5%, 2022-25 +8.0% - the hindsight premium sits in the boom years. Segment fixed effects absorb level differences; the listed-by-2018 run keeps the lag-0 sign.
- The same look-ahead contaminates the theme walk-forward: inside [U] (floored, cohorts 2018-2025-09, 13,780 rows) the 87 R1 names earned +11.3% mean / -3.2% median 12m excess vs -15.1% / -16.1% for the other names. Every T_ feature is non-missing only for R1 names, so a model can learn 'has T data' = future winner: the provisional logit_T +8.9 pp (PROJECT_STATE) is suspect until rerun on lane D-U's PIT universe or with T features defined for every name.
- Single-member segments: 20 of 62 R1 US segments have one US member and 19 have two; their 'segment' composite is one company's own fundamentals. The pooled test needs >= 3 priced members; the >= 2-member run (34 segments) loses the lag-0 sign; Test 3 without single-member segments is unchanged.
- Acquisitions inflate Sum/Sum revenue growth (no organic adjustment is possible from the SEC extract): AMD+Xilinx (closed 2022-02) -> compute-gpu rev_yoy +28% at 2022-09 (composite 0.16), +42% a year later; AVGO+VMware (2023-11) -> compute-asic rev_yoy +36% at 2024-06 (composite 0.68), +24% a year later; MKSI+Atotech (2022-08) -> equip-subsystems rev_yoy +17% at 2023-03 (composite 0.38), -21% a year later; SNPS+Ansys (2025-07) -> eda-ip rev_yoy +37% at 2026-03 (composite 0.67); MU+Elpida (2013-07) -> grp:memory rev_yoy +118% at 2014-03 (composite 0.59), +13% a year later. Noise, and a false acceleration followed by a false deceleration when the deal laps.
- Publication lag: at month k the composite describes quarters that ended a median 91 days earlier (p10 61, p90 122; [T] age_days, eligible segments), so lag 0 is already a quarter behind the physical economy and the composite changes monthly only through percentile updates and new filings.
- Overlap and persistence: 12m windows overlap 11 months and 2011-25 holds ~14 independent years; Driscoll-Kraay t with 18 lags and 24-month blocks are the honest yardstick; single-family Newey-West t-stats (memory) overstate. [P] is survivor-heavy (both legs). Theme EW returns can be dominated by one penny name (miner-pivot, fuel cells): see the floored / clipped rows.

## Conclusion and the feature form for lane M
- Timing: LAGGING. Returns lead the published filings composite by ~6-12 months (~3-9 months in physical time); composite CHANGES are coincident (news priced on release; lag-0 change -> next 3m -2.6 (-1.3): no post-filing drift). H2's 'leads by 1-3 quarters' is rejected for layer T part 1.
- Confidence: high that there is no positive 1-3-quarter lead in this composite (pooled lags 0-12 in all 8 main-population variants, families pooled, stock level, events; single themes lean negative: 10-16 of 30 positive per 12m lag, t > 2 in 12 vs t < -2 in 37 theme-lag cells over 3m and 12m); moderate that high readings are mildly bearish (negative in 8 of 8 variants, t < -2 in 4); low for the hardware/memory long-lag exception (one family series, two cycles, both flagged after MU had doubled) and the fuel-cell-driven power-equipment result.
- Feature form: not level-as-positive, not crossing, not monthly change. If lane M keeps T at all: the level as a sign-free late-cycle context feature with a momentum interaction, lagged 0 and 6-12 months, family-specific (hardware incl. memory), scored only inside a PIT universe; drop it unless it beats the momentum benchmark out of sample. Before any of that, remove the 'has T data' membership leak (Test 4).
- Where a lead can still come from: indicators published ahead of filings - contract prices, lead times, sold-out statements, hyperscaler capex guidance (data/tightness_indicators.csv, part 2) - once they have PIT history; rerun Tests 1-2 on them with this script's harness.
