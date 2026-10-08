# Problem statement v0 — which label, horizon and universe is worth a new model? (lane P, 2026-10-08)
Bottleneck Beneficiary Model · BRIEF.md §1, §2 (H0/H5/H6), §5 · local and data-only: no fetch, no model fitting. Every number is in
`results/problem_statement_v0.json`, produced by `code/lane_p_problem_statement.py` (24 s) and rendered by `code/lane_p_render.py`; source tags in §0.

**Verdict.** H5 holds. +150%/12m (like +100%, +200%/12m and +100%/6m) is a volatility label: 82% of US hits sit in the top volatility tercile (28% of names), the top-10 by volatility alone hits it at 6.9x base, and doubling its base rate is worth only +4.0 pp, far below the +17.2 pp the free 12m-momentum top-10 already earns. Cheap sorts do not forecast the broad labels (+30%, +50%, top-quintile excess). Inside the AI-theme universe they leave about +11 pp/yr of headroom. Recommended target: **top-quintile 12-month excess return within the PIT theme universe (Q5-12m)**, with +50%/12m as the owner-facing secondary label (§5).

## 0. Sources, populations, definitions
- **[P]** `growth-model/data/dataset_global_v5.parquet`: month-end cohorts. Labels are local-currency price returns over 252 / 126 sessions. Volatility rank = `f_rvol_12m`;
  momentum rank = `f_r_12m` (12-month return percentile within market-month). [P] has no 12-1 field, so this is the proxy. Both ranks are taken over all eligible names.
- **[U]** `sp500-dashboard/data/universe.csv` (theme industries, today's classification) · **[S]** `growth-model/results/scores_today_v5.csv` (M-001 on 2026-10-06).
- **[W1]** `growth-model/validation/wf_preds/deep_long_wf.parquet` (US 2017–19) · **[W2]** `…/wf_preds/deep_v4a_from2009_rf_a.parquet` (US 2020-01..2025-08, v4 champion) ·
  **[W3]** `…/global_preds/G_us_only.parquet` (non-US 2020–25, US-trained as served). Benchmark (c) uses these stored out-of-sample walk-forward M-001 scores, with no re-scoring.
- **Populations**: liquidity-floored rows only (US price ≥ $5 and 63d ADV ≥ $10M; other markets ADV ≥ $5M). **US** = 105 cohorts 2017-01..2025-09 (median 1,594 names). **Non-US** = the 11 markets with a median of ≥ 50 floored names (Australia, Canada, China, France, Germany, Hong Kong, India, Japan, Korea, Taiwan, UK; 1,144 market-months). Ten thin markets are excluded. 6-month labels run to 2025-12.
- **Weighting**: each market-month counts once, a month is the mean over its markets, and pooled is the mean over months. **Excess** = top-10 mean return minus the equal-weight (EW) mean of the same
  floored universe in that market-month. **CI** = moving-block bootstrap over months (block = horizon of 12 or 6 months, 2,000 draws). Random-10 = the mean of 200 draws.
- **Caveat on every absolute number**: [P] is survivor-built. 100% of floored rows are names in today's [U], and only 0.04% of matured US rows lack a return. Delisted losers are missing (v4 study: 3–5x over-represented in volatile top deciles,
  −70% mean in 2021–23; `growth-model/results/survivorship_v4.json`). Read volatility-sort results as **upper bounds**.

## 1. Label menu: base rates and how much a cheap sort already captures
**Table 1a — base rate by formation year, US floored, 12m labels 2017-01..2025-09, 6m labels ..2025-12 [P]** (market-months equal-weighted)
| Year | +30% 12m | +50% 12m | +100% 12m | +150% 12m | +200% 12m | +30% 6m | +50% 6m | +100% 6m |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2017 | 21.2% | 9.6% | 2.0% | 0.7% | 0.2% | 10.9% | 3.3% | 0.3% |
| 2018 | 17.0% | 6.4% | 1.2% | 0.3% | 0.1% | 8.2% | 2.6% | 0.3% |
| 2019 | 17.0% | 8.9% | 2.5% | 1.3% | 0.6% | 7.4% | 2.4% | 0.4% |
| 2020 | 56.5% | 38.1% | 13.8% | 5.8% | 3.1% | 37.2% | 19.7% | 4.7% |
| 2021 | 10.0% | 4.5% | 1.1% | 0.4% | 0.2% | 8.9% | 2.9% | 0.4% |
| 2022 | 16.1% | 7.7% | 1.4% | 0.7% | 0.3% | 9.4% | 3.2% | 0.5% |
| 2023 | 29.8% | 15.5% | 3.6% | 1.2% | 0.7% | 13.6% | 4.6% | 0.9% |
| 2024 | 20.7% | 11.4% | 3.5% | 1.6% | 0.8% | 12.5% | 4.6% | 0.8% |
| 2025 | 30.9% | 19.7% | 8.1% | 4.3% | 2.6% | 20.4% | 10.9% | 3.3% |
| **Pooled** | 24.2% | 13.4% | 4.0% | 1.7% | 0.9% | 14.3% | 6.0% | 1.3% |

**Table 1b — base rate by formation year, Non-US (11 markets) floored, 12m labels 2017-01..2025-09, 6m labels ..2025-12 [P]** (market-months equal-weighted)
| Year | +30% 12m | +50% 12m | +100% 12m | +150% 12m | +200% 12m | +30% 6m | +50% 6m | +100% 6m |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2017 | 14.7% | 7.7% | 1.7% | 0.6% | 0.2% | 11.9% | 4.6% | 0.8% |
| 2018 | 12.1% | 5.0% | 1.0% | 0.3% | 0.1% | 6.0% | 1.8% | 0.3% |
| 2019 | 17.0% | 9.7% | 3.2% | 1.3% | 0.5% | 8.0% | 3.0% | 0.6% |
| 2020 | 41.9% | 26.3% | 8.6% | 3.8% | 2.0% | 27.1% | 13.3% | 2.9% |
| 2021 | 11.5% | 5.7% | 1.6% | 0.7% | 0.3% | 10.6% | 4.6% | 1.0% |
| 2022 | 16.5% | 7.5% | 1.9% | 0.8% | 0.4% | 9.9% | 3.7% | 0.6% |
| 2023 | 23.9% | 12.9% | 3.9% | 1.7% | 0.9% | 12.7% | 5.5% | 1.3% |
| 2024 | 26.5% | 14.9% | 5.5% | 2.7% | 1.4% | 12.3% | 5.5% | 1.4% |
| 2025 | 32.6% | 21.3% | 9.7% | 5.6% | 3.6% | 22.3% | 12.6% | 4.4% |
| **Pooled** | 21.6% | 12.1% | 4.0% | 1.8% | 1.0% | 13.4% | 6.1% | 1.5% |

**Table 1c — share of each label's hits in the top volatility tercile (f_rvol_12m ≥ 0.667) and top momentum tercile (f_r_12m ≥ 0.667); floored, 2017–2025 [P].**
Population shares: US vol 28% · mom 35% · either 52%; non-US 32% · 34% · 52%. A hit share well above the population share means the cheap sort already holds the label.
| Label | US base | US hits in top-vol | US in top-mom | US in either | Non-US base | Non-US in top-vol | Non-US in top-mom | Non-US in either |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| +30% 12m | 24.2% | 38% | 38% | 61% | 21.6% | 39% | 38% | 59% |
| +50% 12m | 13.4% | 48% | 39% | 69% | 12.1% | 47% | 40% | 65% |
| +100% 12m | 4.0% | 70% | 41% | 83% | 4.0% | 58% | 45% | 72% |
| +150% 12m | 1.7% | 82% | 41% | 90% | 1.8% | 63% | 48% | 76% |
| +200% 12m | 0.9% | 86% | 42% | 93% | 1.0% | 65% | 48% | 77% |
| Q5 12m | 20.0% | 40% | 39% | 62% | 20.5% | 39% | 38% | 59% |
| +30% 6m | 14.3% | 47% | 39% | 68% | 13.4% | 48% | 41% | 65% |
| +50% 6m | 6.0% | 64% | 41% | 79% | 6.1% | 57% | 45% | 72% |
| +100% 6m | 1.3% | 84% | 45% | 92% | 1.5% | 68% | 53% | 81% |
| Q5 6m | 20.0% | 41% | 39% | 63% | 20.4% | 41% | 40% | 61% |

*Reading.* The higher the threshold, the more the label is volatility. In the US, the top-vol tercile holds 38% of +30% hits but 86% of +200% hits, from 28% of names. Momentum's top tercile barely enriches any label (lift ≈ 1.1–1.3 in the US, 1.1–1.5 outside). Absolute labels swing 6–30x by year (US +100%: 1.1% in 2021 vs 13.8% in 2020; +200%: 0.1% in 2018 vs 3.1%), so a pooled absolute label is dominated by boom cohorts. Q5 has a 20% base in every month by construction.

## 2. Benchmarks: top-10 per market-month on floored rows, 12-month forward return
**Table 2a — US floored, cohorts 2017-01..2025-09 [P]; M-001 from [W1] (2017–19) + [W2] (2020-01..2025-08)**
| Top-10 by | Mean 12m | Median | Hit +50% | Hit +100% | Hit +150% | Lose ≥ 50% | Excess vs EW (pp) | 95% CI (block) | Months excess > 0 | Window |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Volatility rank | 26.4% | -11.6% | 24.9% | 16.1% | 12.0% | 24.2% | **+14.7** | [-4.0, +42.7] | 52% | 2017-01..2025-09 |
| 12m momentum rank | 28.9% | -0.2% | 27.1% | 16.2% | 10.0% | 18.3% | **+17.2** | [+0.6, +41.9] | 64% | 2017-01..2025-09 |
| M-001 (OOS walk-forward) | 38.2% | 4.4% | 32.7% | 19.3% | 11.9% | 20.3% | **+26.5** | [+13.1, +45.5] | 73% | 2017-01..2025-08 |
| Random 10 (200 draws) | 11.5% | 5.2% | 13.2% | 4.0% | 1.7% | 4.8% | **-0.2** | [-0.5, +0.1] | — | 2017-01..2025-09 |
| All floored names (EW) | 11.7% | 4.7% | base rates as Table 1 | | | | 0 | | | |

**Table 2b — non-US floored, 11 markets, cohorts 2017-01..2025-09 [P]; M-001 from [W3] (2020-01..2025-09 only)**
| Top-10 by | Mean 12m | Median | Hit +50% | Hit +100% | Hit +150% | Lose ≥ 50% | Excess vs EW (pp) | 95% CI (block) | Months excess > 0 | Window |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Volatility rank | 12.4% | -7.6% | 19.1% | 9.0% | 5.1% | 12.0% | **+2.3** | [-2.8, +6.9] | 53% | 2017-01..2025-09 |
| 12m momentum rank | 14.0% | 0.4% | 18.1% | 7.7% | 3.9% | 7.7% | **+3.9** | [-1.0, +8.4] | 60% | 2017-01..2025-09 |
| M-001 (OOS walk-forward) | 24.1% | -0.2% | 24.3% | 12.3% | 7.3% | 11.1% | **+9.3** | [+0.8, +14.5] | 78% | 2020-01..2025-09 |
| Random 10 (200 draws) | 10.1% | 1.9% | 12.1% | 4.0% | 1.8% | 3.3% | **-0.0** | [-0.0, +0.0] | — | 2017-01..2025-09 |
| All floored names (EW) | 10.1% | -0.3% | base rates as Table 1 | | | | 0 | | | |

**Table 2c — mean 12-month excess of the top-10 over the floored EW (pp) by formation year; US and non-US floored, cohorts 2017-01..2025-09 (M-001: US from 2017, non-US from 2020) [P, W1–W3]**
| Year | US vol | US mom | US M-001 | US random | Non-US vol | Non-US mom | Non-US M-001 | Non-US random |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 2017 | +17.8 | -7.0 | +12.2 | +0.1 | +3.9 | +7.3 | n/a | -0.1 |
| 2018 | -0.5 | +10.6 | +31.9 | +0.3 | -2.4 | -3.4 | n/a | -0.0 |
| 2019 | +4.0 | +77.4 | +17.0 | +0.4 | +0.3 | +15.1 | n/a | -0.0 |
| 2020 | +108.5 | +30.4 | +93.2 | -1.0 | +13.5 | -2.1 | +17.7 | +0.0 |
| 2021 | -36.5 | -35.0 | -27.7 | +0.1 | -6.6 | -2.1 | +1.3 | +0.1 |
| 2022 | +8.8 | +2.4 | +18.6 | -0.5 | -4.0 | -5.9 | -2.6 | -0.0 |
| 2023 | +55.5 | +39.2 | +28.3 | -0.2 | -1.8 | +7.2 | +4.6 | +0.0 |
| 2024 | -5.1 | +29.1 | +42.6 | -0.2 | +6.2 | +13.2 | +13.8 | +0.0 |
| 2025 | -32.3 | +4.9 | +20.5 | -1.5 | +14.7 | +6.9 | +24.4 | -0.1 |
| **Pooled** | +14.7 | +17.2 | +26.5 | -0.2 | +2.3 | +3.9 | +9.3 | -0.0 |

6-month horizon, same design (cohorts to 2025-12): US vol +6.3 [-4.0, +20.5], mom +10.8 [+1.6, +22.1], M-001 +10.4 [+0.8, +22.0]; non-US vol +1.8, mom +3.6 [+0.7, +6.1], M-001 +4.8 [+0.8, +8.4] (pp per 6 months).
*Reading.* In the US the volatility top-10 makes a lottery: mean 26.4%, median -11.6%, and 24% of picks lose half. Its excess CI spans 0, and its 2020 (+108 pp) and 2021/2025 (−37/−32 pp) years dominate. Momentum is the better free sort. M-001's out-of-sample top-10 is the strongest US benchmark, positive in 8 of 9 years. Outside the US every free sort is weak: vol and momentum CIs span 0, and only M-001 (2020–25) clears 0. A single random 10-list lands within [-2.2, +2.2] pp of the EW over the full period (US, 90% band).

## 3. Provisional AI-theme universe (industry strings from [U]; not point-in-time)
- **semiconductors**: `Semiconductors`
- **semi_equipment_materials**: `Semiconductor Equipment & Materials` · `Semiconductor Materials & Equipment` · `Electronic Production Equipment`
- **electronic_components**: `Electronic Components` · `Electronic Manufacturing Services`
- **computer_hardware_storage**: `Computer Processing Hardware` · `Computer Peripherals` · `Computer Hardware` · `Technology Hardware, Storage & Peripherals`
- **communication_equipment**: `Telecommunications Equipment` · `Computer Communications` · `Communications Equipment` · `Communication Equipment`
- **electrical_equipment**: `Electrical Products` · `Electrical Equipment & Parts` · `Electrical Components & Equipment` · `Heavy Electrical Equipment`
- **ipp_renewables**: `Alternative Power Generation` · `Independent Power Producers & Energy Traders` · `Utilities - Independent Power Producers` · `Utilities - Renewable` · `Solar`
- **data_centre_reits**: `Data Center REITs`
- **it_infrastructure_software_hosting**: `Software - Infrastructure` · `Systems Software` · `Internet Services & Infrastructure` · `Data Processing Services`
- Not captured by these strings: NBIS (Packaged Software), IREN (Capital Markets); VST/CEG sit in `Electric Utilities`. Some neoclouds and miners are captured via `Software - Infrastructure` (CRWV, CORZ) and `Data Processing Services` (APLD, CIFR, WULF, HUT).

**Table 3a — theme size per market: names in [U]; median floored theme names per month 2017–2025 [P]; floored at the latest cohort [P]**
| Market | US | China | Taiwan | Korea | Japan | Hong Kong | India | 16 other regions |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Names in [U] | 271 | 868 | 321 | 120 | 111 | 111 | 84 | 138 (max 21) |
| Median floored / month | 138 | 462 | 112 | 30 | 43 | 17 | 10 | ≤ 4 each |
| Floored, latest cohort | 190 | 803 | 206 | 72 | 66 | 30 | 33 | 45 |

Theme population used below: floored theme names in markets with a median of ≥ 30 per month (China, Japan, Korea, Taiwan, US). "Outside" = floored non-theme names in [U] in the same markets.
**Table 3b — label base rate inside vs outside the theme, floored, 2017–2025 (12m to 2025-09/08, 6m to 2025-12) [P, U]**
| Label | US theme | US theme: hits in top-vol tercile | US outside | US outside: hits in top-vol | Non-US theme (CN/JP/KR/TW) | Non-US outside |
|---|---:|---:|---:|---:|---:|---:|
| +30% 12m | 34.4% | 44% (pop 40%) | 23.2% | 37% (pop 27%) | 30.3% | 21.4% |
| +50% 12m | 22.6% | 50% (pop 40%) | 12.5% | 48% (pop 27%) | 20.5% | 12.9% |
| +100% 12m | 8.1% | 66% (pop 40%) | 3.7% | 70% (pop 27%) | 9.2% | 4.8% |
| +150% 12m | 4.3% | 79% (pop 40%) | 1.5% | 83% (pop 27%) | 5.1% | 2.3% |
| +200% 12m | 2.7% | 82% (pop 40%) | 0.8% | 88% (pop 27%) | 3.0% | 1.3% |
| +30% 6m | 21.8% | 50% (pop 41%) | 13.6% | 47% (pop 27%) | 22.1% | 14.4% |
| +50% 6m | 10.4% | 64% (pop 41%) | 5.6% | 64% (pop 27%) | 12.2% | 7.2% |
| +100% 6m | 3.0% | 82% (pop 41%) | 1.1% | 84% (pop 27%) | 3.8% | 2.1% |

**Table 3c — top-10 inside vs outside the theme, 12m: mean return / excess over the same universe's EW (pp) [block CI]; floored, cohorts 2017-01..2025-09 (non-US ..2025-08) [P, U, W1–W3]**
| Top-10 by | US theme | US outside | Non-US theme | Non-US outside |
|---|---:|---:|---:|---:|
| Volatility | 36.3% / **+10.4** [-10.0, +44.0] | 23.3% / **+12.9** [-3.0, +32.8] | 19.9% / **-2.8** [-6.0, +3.1] | 8.2% / **-2.7** [-11.7, +3.4] |
| 12m momentum | 34.6% / **+8.7** [-1.7, +29.6] | 25.8% / **+15.3** [+1.8, +32.6] | 26.2% / **+3.5** [-1.7, +8.6] | 13.2% / **+2.3** [-2.4, +6.8] |
| M-001 (OOS) | 37.7% / **+12.1** [-6.4, +42.3] | 35.5% / **+25.1** [+12.7, +43.3] | 30.1% / **+0.1** [-5.9, +6.2] | 28.1% / **+11.7** [-1.9, +25.7] |
| Random 10 | 25.9% / **-0.0** [-0.4, +0.3] | 10.6% / **+0.2** [-0.1, +0.5] | 22.9% / **+0.1** [-0.0, +0.2] | 10.9% / **+0.1** [-0.1, +0.2] |
| EW of the universe | 25.9% | 10.4% | 22.7% | 10.9% |

*Reading.* Inside the theme no free sort's excess has a CI above 0. The theme's equal-weight average itself beat the floored market by +14.2 pp/yr in the US [+2.8, +22.7] and +8.5 pp in CN/JP/KR/TW [+1.9, +11.8]. That tailwind is concentrated in 2019–20 and 2024–25 (US 2025 cohorts +80 pp). It comes from hindsight-chosen industries on a survivor-built panel, so it is H6 risk, not skill.

## 4. The owner's names
**Table 4 — US month-end cohorts 2024-01..2026-10 [P]; ranks among US floored names that month; M-001 out-of-sample rank [W2] (to 2025-08); M-001 today [S] (2026-10-06)**
| Name | Theme group | Run start = first cohort with 12m ≥ +100% → 12m return | Vol pct | Mom pct | Vol rank | Mom rank | M-001 OOS rank | Months: top-vol tercile · top-10 vol · top-10 mom · top-10 M-001 | M-001 today |
|---|---|---|---:|---:|---:|---:|---:|---|---:|
| MU | semiconductors | 2024-10-31 → +119% | 0.74 | 0.70 | #362/1,779 | #573 | #330 | 26/34 · 0 · 4 · 0 | #290 / 2,937 |
| SNDK | computer_hardware_storage | in [P] from 2025-12-31; no matured cohort | 0.93 | n/a | #121/2,103 | n/a | n/a | 11/11 · 0 · 9 · 0 | #166 / 2,937 |
| MRVL | semiconductors | 2025-04-30 → +183% | 0.88 | 0.32 | #167/1,929 | #1,357 | #220 | 34/34 · 0 · 0 · 0 | #283 / 2,937 |
| NBIS | outside theme | 2025-08-29 → +192% | 0.96 | n/a | #64/2,014 | n/a | #124 | 15/15 · 0 · 0 · 0 | #112 / 2,937 |
| NVDA | semiconductors | 2024-01-31 → +90% (best; none ≥ +100%) | 0.74 | 0.99 | #346/1,692 | #12 | #451 | 20/34 · 0 · 0 · 0 | #1,622 / 2,937 |
| AMD | semiconductors | 2025-01-31 → +109% | 0.70 | 0.09 | #462/1,910 | #1,763 | #637 | 34/34 · 0 · 0 · 0 | #330 / 2,937 |
| IREN | outside theme | 2024-01-31 → +172% (not floored) | 0.99 | 0.95 | n/f | n/f | n/f | 34/34 · 0 · 0 · 7 | #156 / 2,937 |
| NOK | communication_equipment | 2025-04-30 → +167% (not floored) | 0.30 | 0.83 | n/f | n/f | n/f | 5/34 · 0 · 0 · 0 | #421 / 2,937 |
| SOFI | outside theme | 2024-06-28 → +174% | 0.87 | 0.14 | #141/1,761 | #1,578 | #106 | 34/34 · 0 · 0 · 0 | #881 / 2,937 |

(Pct = percentile within the US eligible cohort, 1.00 = most volatile or strongest; ranks are among US floored names that month; n/f = not floored, e.g. NOK under the $5 price floor until 2025; n/a = under 12 months of history.)

**Plain answer.** *Were they volatile when the run started?* Mostly upper-tercile, rarely extreme. At the first cohort from which each name doubled, the volatility percentile was 0.70–0.88 for AMD, MU, SOFI and MRVL (NVDA 0.74 at its best cohort; NOK 0.30, a low-volatility name). Only IREN (0.995) and NBIS (0.96) were top-5% volatile. Momentum at the start was split: NVDA 0.99, IREN 0.95, NOK 0.83 and MU 0.70, but AMD 0.09, SOFI 0.14 and MRVL 0.32 were laggards (MU's largest run, the 2025-05 cohort at +1,026% in [P], started at momentum 0.18). *Would a sort have held them?* Not at the top-10 cut. None of the nine was ever in a month-end volatility top-10 (closest: IREN #11, SNDK #42, NBIS #47). The momentum top-10 held them only after the run was visible: SNDK in 9 of its 11 panel months from 2026-02, MU from 2026-07. M-001's top-10 held IREN for 7 months in 2024–25 and none of the others. The volatility *tercile* did contain most of them (MRVL, AMD, SOFI, IREN in all 34 months), but that tercile is about 450 floored US names a month, not a portfolio. So the names were volatile in the loose sense, but cheap top-10 sorts would not have owned the starts. Four of the nine runs started from below-median momentum (AMD, MRVL, SOFI, and MU's largest leg), and that inflection is what a new model must detect.

## 5. Profit-ranked problem statements (label × horizon × universe)
Best cheap sort = the volatility or 12m-momentum top-10 with the higher realised excess over the universe EW.
**V@gate** = the excess a top-10 would earn if it hit the label at 2x base (the BRIEF §5 gate, capped at 100%), with hits and non-hits paying their average market-month excess.
It is conservative: real top-10s pick extreme names, and momentum's realised US excess is 1.7x the value implied by its Q5 precision. **Lift needed** = the precision lift at which a label-forecaster's implied excess
equals the best cheap sort's. **Headroom** = V@gate − best cheap excess, annualised (6m × 2). Ranked by headroom. Cross-universe comparisons partly reflect top-10 intensity (top-10 of ~138 theme names vs ~1,594).

**Table 5 — ranked by headroom; floored universes, cohorts 2017-01..2025-09 (12m) and 2017-01..2025-12 (6m); theme non-US = CN/JP/KR/TW; M-001 as in Table 2 [P, U, W1–W3]**
| # | Universe | H | Label | Base | Hits in top-vol tercile | Top-10 lift vol / mom | Best cheap: excess [CI] | M-001 excess | V@gate | Lift needed | Headroom pp/yr |
|---:|---|---:|---|---:|---:|---:|---|---:|---:|---:|---:|
| 1 | theme-nonUS | 6m | +30% | 22.1% | 60% | 1.12 / 1.21 | mom +2.8 [-0.1, +5.9] | +1.4 | +13.4 | 1.21x | **+21.4** |
| 2 | theme-nonUS | 6m | Q5 | 21.0% | 58% | 1.16 / 1.21 | mom +2.8 [-0.1, +5.9] | +1.4 | +13.4 | 1.21x | **+21.3** |
| 3 | theme-nonUS | 12m | +30% | 30.3% | 56% | 0.96 / 1.07 | mom +3.5 [-1.7, +8.6] | +0.1 | +23.7 | 1.15x | **+20.2** |
| 4 | theme-nonUS | 12m | Q5 | 21.0% | 57% | 1.03 / 1.14 | mom +3.5 [-1.7, +8.6] | +0.1 | +22.2 | 1.16x | **+18.7** |
| 5 | theme-nonUS | 12m | +50% | 20.5% | 59% | 1.05 / 1.16 | mom +3.5 [-1.7, +8.6] | +0.1 | +21.9 | 1.16x | **+18.4** |
| 6 | theme-nonUS | 6m | +50% | 12.2% | 64% | 1.30 / 1.36 | mom +2.8 [-0.1, +5.9] | +1.4 | +10.5 | 1.26x | **+15.5** |
| 7 | theme-US | 12m | +30% | 34.4% | 44% | 1.03 / 1.09 | vol +10.4 [-10.0, +44.0] | +12.1 | +24.1 | 1.43x | **+13.8** |
| 8 | theme-nonUS | 12m | +100% | 9.2% | 65% | 1.23 / 1.31 | mom +3.5 [-1.7, +8.6] | +0.1 | +16.0 | 1.22x | **+12.5** |
| 9 | nonUS | 6m | Q5 | 20.4% | 41% | 1.35 / 1.40 | mom +3.6 [+0.7, +6.1] | +4.8 | +9.8 | 1.37x | **+12.2** |
| 10 | nonUS | 12m | +30% | 21.6% | 39% | 1.23 / 1.28 | mom +3.9 [-1.0, +8.4] | +9.3 | +15.7 | 1.25x | **+11.7** |
| 11 | theme-US | 12m | +50% | 22.6% | 50% | 1.33 / 1.29 | vol +10.4 [-10.0, +44.0] | +12.1 | +21.8 | 1.48x | **+11.4** |
| 12 | nonUS | 12m | Q5 | 20.5% | 39% | 1.24 / 1.34 | mom +3.9 [-1.0, +8.4] | +9.3 | +15.2 | 1.26x | **+11.2** |
| 13 | theme-US | 12m | Q5 | 20.3% | 50% | 1.42 / 1.34 | vol +10.4 [-10.0, +44.0] | +12.1 | +21.5 | 1.48x | **+11.1** |
| 14 | nonUS | 6m | +30% | 13.4% | 48% | 1.63 / 1.57 | mom +3.6 [+0.7, +6.1] | +4.8 | +8.0 | 1.46x | **+8.7** |
| 15 | theme-nonUS | 12m | +150% | 5.1% | 65% | 1.31 / 1.39 | mom +3.5 [-1.7, +8.6] | +0.1 | +11.8 | 1.30x | **+8.3** |
| 16 | nonUS | 12m | +50% | 12.1% | 47% | 1.58 / 1.50 | mom +3.9 [-1.0, +8.4] | +9.3 | +11.9 | 1.33x | **+8.0** |
| 17 | theme-US | 6m | +30% | 21.8% | 50% | 1.31 / 1.42 | mom +9.4 [+0.9, +19.2] | +7.1 | +12.5 | 1.75x | **+6.2** |
| 18 | theme-US | 6m | Q5 | 20.3% | 51% | 1.38 / 1.52 | mom +9.4 [+0.9, +19.2] | +7.1 | +12.5 | 1.76x | **+6.0** |
| 19 | theme-nonUS | 6m | +100% | 3.8% | 70% | 1.38 / 1.52 | mom +2.8 [-0.1, +5.9] | +1.4 | +5.6 | 1.49x | **+5.7** |
| 20 | theme-nonUS | 12m | +200% | 3.0% | 65% | 1.31 / 1.42 | mom +3.5 [-1.7, +8.6] | +0.1 | +8.8 | 1.40x | **+5.3** |
| 21 | theme-US | 12m | +100% | 8.1% | 66% | 2.25 / 1.96 | vol +10.4 [-10.0, +44.0] | +12.1 | +14.8 | 1.70x | **+4.5** |
| 22 | nonUS | 6m | +50% | 6.1% | 57% | 2.24 / 1.97 | mom +3.6 [+0.7, +6.1] | +4.8 | +5.1 | 1.71x | **+2.9** |
| 23 | nonUS | 12m | +100% | 4.0% | 58% | 2.27 / 1.95 | mom +3.9 [-1.0, +8.4] | +9.3 | +6.6 | 1.60x | **+2.7** |
| 24 | theme-US | 12m | +150% | 4.3% | 79% | 2.88 / 2.46 | vol +10.4 [-10.0, +44.0] | +12.1 | +10.9 | 1.95x | **+0.5** |
| 25 | nonUS | 12m | +150% | 1.8% | 63% | 2.76 / 2.13 | mom +3.9 [-1.0, +8.4] | +9.3 | +4.2 | 1.93x | **+0.3** |
| 26 | theme-US | 6m | +50% | 10.4% | 64% | 1.84 / 1.93 | mom +9.4 [+0.9, +19.2] | +7.1 | +9.2 | 2.02x | **-0.4** |
| 27 | US | 12m | +30% | 24.2% | 38% | 1.23 / 1.45 | mom +17.2 [+0.6, +41.9] | +26.5 | +16.4 | 2.05x | **-0.8** |
| 28 | nonUS | 12m | +200% | 1.0% | 65% | 3.04 / 2.06 | mom +3.9 [-1.0, +8.4] | +9.3 | +2.9 | 2.35x | **-1.0** |
| 29 | US | 12m | Q5 | 20.0% | 40% | 1.40 / 1.65 | mom +17.2 [+0.6, +41.9] | +26.5 | +15.7 | 2.10x | **-1.5** |
| 30 | US | 6m | Q5 | 20.0% | 41% | 1.42 / 1.69 | mom +10.8 [+1.6, +22.1] | +10.4 | +9.9 | 2.09x | **-1.9** |
| 31 | theme-US | 12m | +200% | 2.7% | 82% | 3.05 / 2.41 | vol +10.4 [-10.0, +44.0] | +12.1 | +8.5 | 2.22x | **-1.9** |
| 32 | nonUS | 6m | +100% | 1.5% | 68% | 3.14 / 2.47 | mom +3.6 [+0.7, +6.1] | +4.8 | +2.2 | 2.65x | **-2.9** |
| 33 | US | 12m | +50% | 13.4% | 48% | 1.86 / 2.03 | mom +17.2 [+0.6, +41.9] | +26.5 | +12.4 | 2.39x | **-4.8** |
| 34 | US | 6m | +30% | 14.3% | 47% | 1.73 / 1.97 | mom +10.8 [+1.6, +22.1] | +10.4 | +8.1 | 2.34x | **-5.5** |
| 35 | theme-US | 6m | +100% | 3.0% | 82% | 2.63 / 2.88 | mom +9.4 [+0.9, +19.2] | +7.1 | +4.7 | 3.00x | **-9.4** |
| 36 | US | 12m | +100% | 4.0% | 70% | 3.99 / 4.01 | mom +17.2 [+0.6, +41.9] | +26.5 | +6.4 | 3.69x | **-10.8** |
| 37 | US | 6m | +50% | 6.0% | 64% | 3.07 / 3.30 | mom +10.8 [+1.6, +22.1] | +10.4 | +4.9 | 3.22x | **-11.9** |
| 38 | US | 12m | +150% | 1.7% | 82% | 6.93 / 5.77 | mom +17.2 [+0.6, +41.9] | +26.5 | +4.0 | 5.34x | **-13.3** |
| 39 | US | 12m | +200% | 0.9% | 86% | 7.94 / 7.21 | mom +17.2 [+0.6, +41.9] | +26.5 | +2.7 | 7.36x | **-14.5** |
| 40 | US | 6m | +100% | 1.3% | 84% | 6.64 / 6.93 | mom +10.8 [+1.6, +22.1] | +10.4 | +1.9 | 6.63x | **-17.8** |


**Recommendation.** Retire +150%/12m as the target, along with +100% and +200%/12m and +100%/6m. They are forecastable by cheap sorts: 70%–86% of US hits sit in the top volatility tercile, and the volatility or momentum top-10 already hits them at 4–8x base. Their economic value is also small: doubling the base rate is worth only +2 to +6 pp, less than the free momentum top-10's +17.2 pp, so headroom is −11 to −18 pp/yr. They are not a model's job. The labels cheap sorts cannot forecast are the broad ones (+30%, +50%, top-quintile excess): top-10 lift is 1.0–2.0x, and the volatility-tercile lift is 1.3–1.7x against 2.5–3.1x for +100–200%. Inside the AI-theme universe these labels carry the money. A list that doubles the base rate of top-quintile 12-month excess earns +21.5 pp a year, against +10.4 pp [-10.0, +44.0] for the best free sort. That leaves +11 pp/yr of headroom, and a precision lift of 1.48x already matches the free sorts. In the broad US universe, even a forecaster at the gate only ties momentum (Q5 headroom -1.5 pp), and M-001's out-of-sample top-10 is higher still (+26.5 pp). There M-001 stays the candidate generator. **Problem statement v1:** each month, rank the point-in-time theme universe by the chance of finishing in the top quintile of 12-month excess return over the theme (Q5-12m: a regime-free 20% base, so 2020-type boom cohorts cannot dominate training). Report +50%/12m alongside as the owner-facing label, and use 6-month Q5 as the early read. Run the US theme first (median 138 floored names a month) and CN/JP/KR/TW second, where the free sorts and M-001 add about 0. **Bar to beat** (US theme, out-of-sample, top-10): M-001 +12.1 pp, volatility +10.4 pp and momentum +8.7 pp over the theme EW, none with a CI above 0. The model must also clear §5's +10 pp with a block CI above 0, hit Q5 at ≥ 41% (2x base) against 27%–29% for the free sorts, and hold up in 2017–22, because the theme's tailwind is concentrated in 2019–20 and 2024–25 (H6).
