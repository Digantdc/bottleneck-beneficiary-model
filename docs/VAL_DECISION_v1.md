# Independent validation V1: Bottleneck Beneficiary Model, decision document v1 (2026-10-08)
Validator lane V1 (independent; nothing in code/ or other lanes' outputs was edited). Object: `results/MODEL_DECISION_v1.md`, checked against BRIEF.md s2 and s5 and the lane results. Code: `validation/v1/*.py` (offline, pandas/numpy; `bash validation/v1/run_all.sh`, about 30 s). Every number below comes from `validation/v1/out/*.json` (summary `results/validation_decision_v1.json`); the developer's figures appear only where they are being checked.
**Definitions.** US panel = growth-model `dataset_deep_v4a` month-end cohorts (survivor-only: today's listings). Floored = exp(log_dv) >= $10M and price >= $5. 12m return = 252-session forward close-to-close. Universe = strictly active PIT core AI union (`data/theme_universe_core_union_active.parquet`, member when entry <= month < exit). **Block CI** = 95% moving-block bootstrap over months with 12-month blocks (5,000 draws), the honest interval when monthly cohorts share 11 of 12 months. **iid CI** = the harness's month bootstrap (300 draws, seed 7).

## Verdict: SOUND WITH CONDITIONS
The decisions hold: +150% retired, filings tightness and XBRL RPO dropped, no fundamental or news feature in the rank until it beats price sorts out of sample, two layers kept apart. Every figure I re-ran reproduces (universe claim: point estimate and year values exact, interval within 0.2 pp; walk-forward and leak decomposition exact to 0.05 pp). What fails is the labelling of the two quantitative outputs: (1) the within-universe order is called 'validated', but no ranker, M-001 included, is validated inside this universe (M-001 +9.5 pp, block CI [-10.4, +32.5]); (2) the universe claim's interval treats overlapping windows as independent (block CI [+3.7, +20.9], not [7.9, 14.4]), it is scored against a bar criterion the brief never set, and most of it is the realised win of a theme chosen in hindsight (2016-22 +4.7; sector-matched 2016-22 +0.7).
Conditions (C1-C4 before any card, Hub output or list leaves SHADOW):
- **C1** (F1; due 2026-10-15): Relabel the within-universe order as M-001 v4 ordering, unvalidated inside the universe; lists stay SHADOW.
- **C2** (F2, F8, F9; due 2026-10-15): Replace iid month bootstraps with 12-month block bootstraps (harness and universe claim) and restate s1/s3.
- **C3** (F3, F4, F5; due 2026-10-15): Restate the universe claim from a committed script: +11.0 pp/yr EW vs floored US names 2016-01..2025-09, block CI [+3.7, +20.9], 2016-22 +4.7, ex-2025 +6.9, sector-matched +6.8; historical and survivor-only, theme chosen in hindsight; drop 'thematic edge' and the MET row from the s5 bar.
- **C4** (F6, F10; due 2026-10-15): Apply the judgment-layer wording list (s5): statuses relabelled, evidence grade per item, unverified deals hidden, no judgment column sorts or scores the list.
- **C5** (F7; due 2026-11-30): Carry the survivorship bound sentence; re-run the claim on a delisted-inclusive TradingView panel when lane D builds it.
Reliance:
- **universe list**: RELY as a mechanical, point-in-time scoping rule (where to look): rebuilt exactly from spells and from quarterly flags. Do NOT rely on its historical excess as an expected return or an edge.
- **within universe rank**: NO RELIANCE as a validated rank: an ordering for analyst review in SHADOW only.
- **judgment columns**: Information only, item by item with evidence grade and verification status; no reliance for ranking, sizing or timing.

## 1. Universe-selection claim (test 1)
Tolerance, stated before running: pooled mean within ±0.5 pp, CI bounds within ±1.0 pp, year means within ±1.0 pp, positive-year count exact.
**Table 1a. Replication. Population: floored members of the PIT active core AI universe, EW 12m return minus EW of all floored US names; formation 2016-01..2025-09 (117 months).**
| item | developer (MODEL_DECISION_v1 l.11/41) | validator |
| --- | --- | --- |
| pooled excess, pp/yr | +11.0 | +11.0 |
| 95% interval | [7.9, 14.4] (method not stated) | iid [+7.9, +14.2] (matches); **block [+3.7, +20.9]**; Newey-West t 2.37 |
| years positive | 8 of 10 | 8 of 10 |
| 2017 / 2021 / 2025 | -1.2 / -3.4 / +59.8 | -1.2 / -3.4 / +59.8 |
| non-overlapping annual cohorts (one formation month a year; 12 versions) | - | mean +7.6 to +15.8; t 1.4 to 2.6; 3 of 12 significant at 5% |
| membership rebuilt from spells and from quarterly flags | - | identical (20,850 member-months, 0 differences) |
Result: **replicated within tolerance.** The interval is too narrow by a factor of 2.7; the claim stays above 0 on the block CI and Newey-West, but only 3 of 12 independent annual versions are significant.

**Table 1b. By formation year 2016-2025 (2025 = Jan-Sep), pp/yr. Population: floored members of the PIT active core AI universe vs all floored US names; members = median floored members a month.**
| year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| floored members | 35 | 49 | 57 | 57 | 70 | 95 | 105 | 103 | 155 | 196 |
| EW vs floored market | +8.8 | -1.2 | +2.3 | +11.1 | +9.4 | -3.4 | +6.0 | +11.8 | +17.8 | +59.8 |
| sector-matched (vs own GICS sector EW) | +1.6 | -4.3 | -4.4 | +1.0 | +6.6 | +0.8 | +3.3 | +10.3 | +12.3 | +52.2 |
| cap-weighted vs cap-weighted market | +4.5 | +9.8 | +1.8 | +28.7 | +11.2 | -6.3 | +19.5 | +45.5 | +10.1 | +19.5 |

**Table 1c. Stresses (a) and (b). Population as Table 1a (US, floored), formation 2016-01..2025-09 unless stated; block CIs.**
| variant | pp/yr | block CI | note |
| --- | --- | --- | --- |
| EW, as claimed | +11.0 | [+3.7, +20.9] | median year +9.1 |
| (a) cap-weighted, trusted caps | +14.3 | [+6.6, +23.2] | 77% of floored rows; 9/10 years; top-5 weight 71%; ex-NVDA +8.7 [+3.0, +14.8]; ex-2025 +13.9; 2016-22 +9.9 |
| (a) cap-weighted, all caps | +17.6 | [+9.5, +26.9] | includes uncorrected ADR share counts; TSM and BNTX are its top contributors: not usable |
| (b) ex-2025 | +6.9 | [+2.5, +11.5] | 108 months |
| (b) ex-2020 | +11.2 | [+3.0, +22.5] | 105 months |
| (b) ex-2020 and ex-2025 | +6.6 | [+2.0, +11.9] | 96 months |
| ex-2024 and ex-2025 | +5.6 | [+1.6, +9.3] | 96 months |
| 2016-2022 only | +4.7 | [+0.6, +8.6] | 84 months |
| leave one year out, lowest | +6.9 | - | dropping 2025 |
| GICS-sector-matched (today's GICS) | +6.8 | [+0.3, +15.7] | ex-2025 +3.0 [-0.5, +7.0]; 2016-22 +0.7 [-2.2, +3.6]; members 56.9% IT vs market 15.4% |
| vs floored non-members | +11.9 | [+3.9, +22.9] |  |
| all members incl. below floor | +15.8 | [+7.2, +26.4] | the claim's floored version is the conservative one |
Of the EW +11.0, IT members contribute +9.65 pp and Industrials +1.98. The claim survives cap-weighting and dropping any single year; it does not survive removal of the sector tilt before 2023.

**Table 1d. (c) Placebo. Population: US floored members of non-AI keyword universes built with the same filing-text rule (>= 2 filings in 4 quarters, PIT) vs all floored US names; formation 2016-01..2025-09; pp/yr.**
The requested sets ('retail stores' + 'e-commerce', 'oil and gas' + 'drilling') are **Not measurable** offline: data/edgar_fts_hits.parquet holds only the 25 queries of docs/THEME_UNIVERSE.md s2 (document ids, no text), so a new keyword set needs new EDGAR full-text requests (network). The substitutes below reuse the non-AI sets already fetched with the same rule.
| keyword set | all months 2016-25 | months with >= 20 floored members | AI-core names removed, >= 20 members [block CI] | share of member-months also AI members |
| --- | --- | --- | --- | --- |
| "supply chain constraints" | +21.5 | +5.0 (61 months) | -0.5 [-2.8, +1.9] | 15% |
| "semiconductor/chip shortage" | +5.3 | -4.0 (30 months) | -3.2 [-7.7, +1.1] | 14% |
| "5G" | +4.1 | +5.9 (103 months) | +0.6 [-4.0, +5.7] | 31% |
| "electric vehicle(s)" | +1.4 | +1.5 (116 months) | +0.6 [-4.3, +5.1] | 17% |
| "solar" | +1.7 | +1.7 (117 months) | +0.2 [-2.8, +3.3] | 16% |
The large 'all months' figures for supply constraints come from 2016-20, when it had 2-13 floored members. With AI names removed and >= 20 members, every non-AI keyword universe earns about 0: the membership rule does not manufacture outperformance, so the +11 pp is specific to the theme that won.

**Table 1e. (d) Earlier-cycle universes. Population: US floored members of each PIT keyword universe vs all floored US names; own window as stated, full period 2016-01..2025-09; pp/yr.**
| universe | own window | own [block CI] | own, AI names removed | before window | after window | 2016-25 [block CI] | floored members |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 5g_2019 | 2019-01..2021-12 | +3.8 [-1.1, +10.2] | +1.3 | -8.1 | +14.0 | +4.1 [-3.4, +14.4] | 86 |
| ev_2019 | 2019-01..2021-12 | +4.0 [+1.9, +6.4] | +5.2 | -0.4 | +0.8 | +1.4 [-3.5, +6.7] | 78 |
| solar_2019 | 2019-01..2021-12 | +4.5 [+1.8, +7.0] | +4.4 | -1.8 | +2.2 | +1.7 [-2.1, +6.0] | 161 |
| semi_shortage_2021 | 2021-01..2022-12 | -3.2 [-7.3, +0.8] | -3.1 | n/a | +11.0 | +5.3 [-4.5, +17.3] | 66 |
| AI core (this claim) | 2019-01..2021-12 | +5.7 [-0.1, +10.2] | - | - | - | +11.0 [+3.7, +20.9] | 57-95 |
Reading: in 2019-21 the mention-universes of the then-hot themes (EV, solar, 5G) beat the market by about +4 pp a year, the same as AI (+5.7); the semiconductor-shortage mentions lost. Over 2016-25 only AI stands out, because AI is the theme that won in 2023-25. 'Filings mention = outperformance' is a weak in-cycle effect, not a mechanism that picks the winner in advance. (Crypto mining 2017-18 had 3 floored members: anecdote.)

## 2. Walk-forward replication (test 2)
Tolerance, stated before running: ±0.1 pp on the four pooled figures and on logit_PT EW ex-2025 (same stored predictions, same metric). Leak decomposition: ±0.1 pp.
**Table 2. Strictly active PIT universe; floored top-10 a month (ties: file order); 12m excess over the universe EW; stored OOS predictions `validation/theme_preds_dt2/`. M-001 = growth-model stored OOS scores, never refit.**
| config | developer | validator | iid CI | block CI | ex-2025 (month EW) | 2020-25 common window | months |
| --- | --- | --- | --- | --- | --- | --- | --- |
| bench_mom | - | +0.97 | [-5.5, +8.7] | [-12.7, +14.7] | +5.6 | +0.8 | 93 (2018-01..2025-09) |
| bench_vol | +0.8 | +0.79 | [-7.5, +9.1] | [-19.2, +22.8] | -0.7 | +0.5 | 93 (2018-01..2025-09) |
| bench_rand | - | -3.36 | [-8.1, +1.8] | [-7.6, +1.0] | -3.5 | -2.8 | 93 (2018-01..2025-09) |
| logit_P | +2.8 | +2.82 | [-7.0, +13.4] | [-18.0, +26.9] | -5.6 | +2.8 | 69 (2020-01..2025-09) |
| logit_T | +8.8 | +8.85 | [-3.2, +21.3] | [-13.2, +37.4] | -6.9 | +8.8 | 69 (2020-01..2025-09) |
| logit_PT | - | +3.78 | [-6.6, +14.1] | [-20.1, +32.6] | -8.6 | +3.8 | 69 (2020-01..2025-09) |
| logit_T EW | - | +12.78 | [+2.1, +24.6] | [-7.3, +39.4] | -1.1 | +12.8 | 69 (2020-01..2025-09) |
| logit_PT EW | +17.7 (ex-2025 +1.4) | +17.73 | [+5.2, +30.9] | [-8.9, +52.6] | +1.4 | +17.7 | 69 (2020-01..2025-09) |
| M-001 (stored OOS) | not tested | +9.49 | [+0.3, +19.6] | [-10.4, +32.5] | +8.4 | +13.4 | 92 (2018-01..2025-08) |
Result: **all replicated exactly.** Leak decomposition (core union, OOS 2019-25, floored, month-EW): rows with old T (R1 list) +11.3 [+6.8, +16.4] vs any floored -5.3 [-6.5, -4.2] (developer +11.3 / -5.3: **confirmed**); non-R1 symbols -19.5. On block CIs no configuration is above 0, M-001 included (years 2018 -12, 2019 +9, 2020 +49, 2021 -37, 2022 -11, 2023 +1, 2024 +60, 2025 +20).

## 3. Survivorship (test 3)
- Rows behind the claim whose symbol is in the panel on 2026-10-06: **98.3%**; the other 6 symbols (173 rows) left the panel between 2024-05-31 and 2026-09-30. The panel holds names that existed when it was built, so the history is survivor-only by construction (the expected ~100%). 2,363 of 15,468 member-months have no panel row at all (names outside the deep panel: a coverage gap, not survivorship).
- Core-theme filers with no current Cockpit symbol (`data/theme_universe_pit_unmapped.parquet`): 644 CIKs, classified with the SEC Form 25/15 delisting register (`growth-model/data/delist_register.csv`, EDGAR metadata, no prices): 128 acquired, 23 bankrupt, 19 delisted for non-compliance, 10 deregistered/voluntary, 23 SPACs, 296 with a ticker but no delisting (OTC, foreign, below the panel) and 145 never listed (utility subsidiaries, debt issuers).
**Table 3. Population: US SEC filers matching the 7 core AI keyword sets (rule as the universe), by year 2016-2025 (member in any month of the year); priced members vs filers with no Cockpit price history.**
| year | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 | 2025 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| floored, priced members (in the claim) | 56 | 69 | 78 | 81 | 97 | 132 | 139 | 149 | 207 | 260 |
| delisted former-listed members: acquired | 60 | 55 | 45 | 39 | 29 | 25 | 23 | 16 | 12 | 8 |
| delisted former-listed members: failed or other | 12 | 11 | 11 | 9 | 7 | 10 | 8 | 14 | 9 | 4 |
| SPAC / ticker, no delisting / no ticker | 0/19/28 | 1/21/32 | 2/21/34 | 1/31/33 | 0/31/28 | 2/50/25 | 3/56/20 | 4/66/32 | 8/81/55 | 7/117/72 |
| missing share, upper bound | 56% | 49% | 42% | 37% | 27% | 21% | 18% | 17% | 9% | 4% |
Bound (missing members added to the universe leg; market leg as observed; all missing assumed above the floor): returns as observed for the universe: +11.0; **cause-based** (bankruptcy/non-compliance -100%, other delistings -50% in the 12 months before delisting, acquisitions at the universe EW): +9.4 [+2.5, +19.0], 2016-22 +3.7 [+0.0, +7.3]; with a +25 pp takeover premium +10.9; extreme (every missing member-month -100%) -22.3.
Direction: absolute returns are overstated (the decision says so). For the relative claim the bias is two-sided: the universe leg loses about 1.6 pp under cause-based returns, while the market leg is survivor-only too and its delistings have the same mix (72% acquisitions in the register vs 71% for theme filers). Net size: **Not measurable** (no allowed prices for delisted names). Survivorship weakens the pre-2023 part most, where the missing share is largest.

## 4. Hindsight in the keyword design (test 4)
**Table 4a. Could a 2018 analyst have written each set? (judgment; filings per year = distinct theme-matching filings in `data/edgar_fts_hits.parquet`)**
| set | 2018-writable? | why | filings 2016 / 2019 / 2022 / 2025 |
| --- | --- | --- | --- |
| ai_buildout_core | yes | 'data center' + GPU / hyperscale / accelerated computing was the 2016-18 NVDA data-centre story | 113 / 236 / 401 / 1084 |
| memory | yes | DRAM / NAND / HBM (HBM2 shipping 2016; 2017-18 memory super-cycle) | 427 / 362 / 312 / 359 |
| packaging_optics | partly | 'advanced packaging', 'optical transceiver' pre-2020; 'CoWoS' bottleneck, 'ABF substrate' shortage, 'co-packaged optics' are 2020-23 vocabulary | 191 / 191 / 230 / 306 |
| capacity | partly | 'high-performance computing' generic; 'GPU cloud' 2017+; 'AI cloud' as neocloud language is 2023+ | 132 / 198 / 374 / 1184 |
| cooling | no (theme choice) | words existed; choosing cooling as an AI bottleneck is 2023-24 hindsight (liquid-cooled racks) | 12 / 8 / 84 / 262 |
| power | no (theme choice) | words existed; pairing 'data center' with nuclear / gas turbine / transformer is the 2023-24 power-bottleneck narrative | 337 / 354 / 651 / 1421 |
| pivot | no | bitcoin-miner -> HPC/AI-cloud pivots began 2021-24 (CIFR decks 2021, CORZ/IREN/WULF 2023-24) | 9 / 27 / 141 / 539 |
**Table 4b. Universe rebuilt from `data/theme_evidence_quarterly.parquet` with subsets of the sets (same rule; the full set reproduces the developer's file exactly); EW floored members minus floored market, formation 2016-01..2022-12 (pre-2020 vocabulary test) and 2016-25.**
| variant | sets | 2016-22 [block CI] | years + | 2016-25 [block CI] | floored members (median) |
| --- | --- | --- | --- | --- | --- |
| full_7 | all 7 (developer) | +4.7 [+0.6, +8.6] | 5/7 | +11.0 [+3.7, +20.9] | 59 |
| pre2020_strict | AI core + memory | +7.7 [+1.9, +13.7] | 6/7 | +18.9 [+6.8, +35.8] | 33 |
| pre2020_lenient | + packaging/optics + capacity | +7.1 [+1.9, +12.1] | 6/7 | +15.4 [+6.0, +28.8] | 41 |
| hindsight_only | power + cooling + pivot | +2.1 [-2.5, +6.4] | 4/7 | +6.8 [+0.3, +14.7] | 24 |
Term-level dating (for example dropping 'hyperscaler' but keeping 'GPU') is **Not measurable**: a hit records its query, not the matched term. Reading: the hindsight is not in the words. The 2018-writable sets alone give a higher 2016-22 excess (+7.7) than all seven (+4.7), and the hindsight-only sets add nothing (+2.1). It is in the theme: in 2018 the same rule could have been written for 5G, EV or solar, which earned +4.1, +1.4 and +1.7 pp/yr over 2016-25 (Table 1e). The decision's caveat should name the theme choice, not the keyword sets.

## 5. Judgment layer: could it be mistaken for a validated rank? (test 5)
No card or Hub output exists yet (`code/`, `results/`); the checks are the decision document, the scoreboard script output and the deals CSV. Required wording changes:
| MODEL_DECISION_v1 line | current wording | problem (measured) | required wording |
| --- | --- | --- | --- |
| 11 | SUPPORTED ... +11.0 pp/yr [7.9, 14.4] | iid CI; block [+3.7, +20.9]; 2016-22 +4.7 | DESCRIPTIVE: +11.0 pp/yr 2016-01..2025-09, block CI [+3.7, +20.9]; 2016-22 +4.7; sector-matched +6.8; survivor-only; theme chosen knowing it won |
| 18 | strongest within-universe rankers ... broad US M-001 +26.5 | broad-universe evidence used for a within-universe claim | No ranker is validated inside the PIT universe (M-001 +9.5 [-10.4, +32.5]; logit_P +2.8; volatility +0.8) |
| 22 | Quantitative layer (validated use) | nothing in it is validated as a forecast | Quantitative layer (mechanical, point-in-time; order unvalidated inside the universe; SHADOW) |
| 22-23 | ranked ... by the validated price model (M-001 v4 score within the universe) | F1 | ordered by M-001 v4 (validated in the broad US universe only) |
| 23 | the universe-selection claim ... as the thematic edge | F3 | the universe's history as context, not an edge |
| 24 | 13 confirming indicators (15 confirmed / 0 refuted / 3 open) | thresholds set after the prints; 9/15 search-grade, 5 forecasts, 3 stale, 2 at threshold | 13 tracked indicators: 15 prints at or past thresholds set 2026-10-08 (not pre-registered; no predictive test); grade and staleness shown per print |
| 25 | the verified deals database (65 of 119 ...) | 49 rows unverified; 27 of 65 excerpt-level | deals database (65 of 119 verified: 38 read, 27 excerpt); unverified rows not shown |
| 25 | backlog acceleration and contract-event flags | H1 rejected RPO; H3 repricing ends by day +5 | RPO acceleration (no out-of-sample value, H1); contract events (priced within 5 days, no drift, H3) |
| 26 | a written thesis per name | could be read as a score | a written thesis per name (judgment; never changes the order) |
| 31-32 | every absolute figure is an upper bound; keyword sets chosen in hindsight | F7, test 4 | add: relative bias two-sided (about -1.6 pp); the theme, not the keywords, was chosen in hindsight |
| 35-41 | Bar ... 2019-25; row 1 'met only by ... logit_PT EW'; row 4 MET | F2, F4, F8 | 2020-25 (models) / 2018-25 (benchmarks); row 1 NOT MET (no block CI above 0); row 4 removed or 'added after results, not pre-registered' |

## 6. Findings, rating and reliance
| id | severity | finding | evidence (this lane's runs) | owner | due |
| --- | --- | --- | --- | --- | --- |
| F1 | High | Within-universe rank is labelled 'validated' but is not validated inside the universe | MODEL_DECISION_v1.md l.22-23 ('validated price model (M-001 v4 score within the universe)') and l.18. Inside the strictly active PIT universe the stored OOS M-001 top-10 earned +9.5 pp, block CI [-10.4, +32.5] (2018-01..2025-08, years -37 to +60); logit_P +2.8 [-18.0, +26.9]; bench_vol +0.8 [-19.2, +22.8]. M-001's +26.5 pp is the broad US universe. | developer (main session) | 2026-10-15 |
| F2 | High | Confidence intervals treat overlapping 12-month windows as independent months | The universe claim's [7.9, 14.4] and every wf_theme.boot_ci interval resample months iid. 12-month moving-block CIs: universe claim [+3.7, +20.9] (iid [+7.9, +14.2]); logit_PT EW [-8.9, +52.6] (iid [+5.2, +30.9]); logit_T EW [-7.3, +39.4]. Non-overlapping annual cohorts: t 1.4 to 2.6 across the 12 formation months, 3 of 12 significant at 5%. | developer (main session) | 2026-10-15 |
| F3 | High | The universe-selection 'thematic edge' is the realised win of a theme chosen in hindsight | 2016-22 +4.7 [+0.6, +8.6]; ex-2025 +6.9; GICS-sector-matched +6.8 [+0.3, +15.7], 2016-22 +0.7. Same rule on non-AI keyword sets with AI names removed: -3.2 to +0.6 pp. 2019-21: 5G +3.8, EV +4.0, solar +4.5 vs AI +5.7. | developer (main session) | 2026-10-15 |
| F4 | Medium | Post-hoc criterion scored MET in the s5 bar table | MODEL_DECISION_v1.md l.41 adds 'universe-selection excess (theme vs market)' to the bar; BRIEF s5 has no such criterion (within-universe top-10 excess with block CI > 0, beat momentum and volatility, label hit >= 2x base). | developer (main session) | 2026-10-15 |
| F5 | Medium | Headline claim has no script or results file | The decision cites 'PROJECT_STATE.md (computation 2026-10-08 14:35)'; strings found only in ['validation_decision_v1.json', 'OUTPUTS_v1.md', 'VAL_DECISION_v1.md', 'PROJECT_STATE.md']; l.2 says every number comes from results/ or research/. Replicated exactly by validation/v1/t1_universe.py. | developer (main session) | 2026-10-15 |
| F6 | Medium | Judgment-layer wording reads as validation | Scoreboard '15 confirmed / 0 refuted': thresholds written 2026-10-08 (lane D-T/R1), after every counted print was published (latest publication 2026-09-24); of 15 confirmed, 9 are search-summary grade, 5 forecasts/guidance, 3 stale, 2 exactly at threshold; no predictive test (H2: filings tightness lags). Deals DB: 49 of 119 rows unverified, 27 of 65 verified rows excerpt-level, 2 rows with a PIT market cap. 'Backlog acceleration' comes from a feature H1 rejected; contract repricing is complete by day +5 (H3). | developer + card author (lane H) | 2026-10-15 |
| F7 | Medium | Survivorship: many former members are missing; bias on the relative claim is two-sided | 128 acquired and 52 failed/other delisted core-theme filers plus 23 SPACs have no price history; missing share <= 56% of floored members in 2016, 4% in 2025. Claim under cause-based returns +9.4 [+2.5, +19.0] (2016-22 +3.7 [+0.0, +7.3]); all-minus-100% worst case -22.3. Market delistings have the same cause mix. | data lane D | 2026-11-30 |
| F8 | Low | Benchmarks and models compared on different windows | Active universe: bench configs 2018-01..2025-09 (93 months), logit configs 2020-01..2025-09 (69); s3 heading says 2019-25. Common window 2020-25: bench_vol +0.5, bench_mom +0.8 (conclusions unchanged). | developer (main session) | 2026-10-15 |
| F9 | Low | Walk-forward excess is measured against an EW that includes below-floor names | Picks are floored but the benchmark EW includes unfloored members: a random floored top-10 scores -3.4 pp (active); absolute pass/fail against +10 pp shifts by that amount. | developer (main session) | 2026-10-15 |
| F10 | Low | Text false positives matter once cap-weighted | Members include non-beneficiaries (AAPL 2015-20, ARCC, BN, MAIN via the power set's data-centre PPA or lending mentions; BNTX via capacity); EW effect small (sectors other than IT and Industrials net -0.63 pp) but the cap-weighted universe's top 5 hold 71% (median) and AAPL is the #2 contributor to its return. | lane D-U | 2026-11-30 |
**Overall rating of the decision document: SOUND WITH CONDITIONS (C1-C5 above).** The choices are conservative and evidence-based; the conditions fix labels and intervals, not the decisions. If C1-C4 are not met, the rating for any published output becomes NOT SOUND.
Reliance: universe list: yes, as a point-in-time scoping rule only; within-universe rank: none as a validated rank (SHADOW ordering for review); judgment columns: information only, item by item with grade and status.

## 7. Reproduce
`bash validation/v1/run_all.sh` (offline, about 30 s; writes `validation/v1/out/t1..t5*.json`, this file, `results/validation_decision_v1.json`, `state/LANE_V1.md`). Tests: `python3 -m pytest -q tests/test_validation_v1.py` (helper semantics, the tolerances above, line limits; no network). Inputs, read-only: `data/theme_universe_core_union_active.parquet`, `theme_universe_pit.parquet`, `theme_evidence_quarterly.parquet`, `theme_universe_pit_unmapped.parquet`, `edgar_fts_hits.parquet`, `mcap_pit_us.parquet`, `layer_T_symbol.parquet`, `validation/theme_preds_dt2/`, growth-model `dataset_deep_v4a.parquet`, `wf_preds/*.parquet`, `delist_register.csv`.
