# Bottleneck Beneficiary Model — decision document v1 (2026-10-08)
Every number below comes from a file in this repo (results/ and research/); nothing is typed in. Population and period are named per claim.

## 1. What was asked and what the evidence says
The owner asked for a model that is not a volatility forecaster: shortages, contracts, backlog, pivots, news, sector analysis; and whether +150% is the
right target. Eight lanes tested the pieces on point-in-time (PIT) data, free sources only.

| Hypothesis | Verdict | Evidence (file) |
|---|---|---|
| H5 +150%/12m is the wrong label | CONFIRMED. 82% of US hits sit in the top volatility tercile; a volatility top-10 hits it at 6.9x base. Label v1 = top-quintile 12m excess return within the theme (+50%/12m secondary). | results/problem_statement_v0.md |
| Theme membership from filings (where to look) | MEASURED, NOT A FORECAST (validator F3). The PIT core AI universe beat all liquid US names by +11.0 pp/yr; the honest 12-month BLOCK interval is [+3.7, +20.9] (Newey-West t 2.4), ex-2025 +6.9, 2016-22 only +4.7, and +0.7 [−2.2, +3.6] for 2016-22 against each member's own sector. It is the realised win of a theme chosen in hindsight; the filing-text rule itself does not manufacture outperformance (non-AI keyword sets −3.2 to +0.6 pp; 5G/EV/solar universes +3.8 to +4.5 in their own windows). Survivor-only (+9.4 [+2.5, +19.0] under a failure-loss assumption). | docs/VAL_DECISION_v1.md; validation/v1/ |
| H1 booked demand (XBRL backlog/RPO) | REJECTED as an instrument. RPO growth has no value; RPO acceleration shows +7 pp only in a 5-names-a-month slice; every walk-forward config with RPO features is ≤ 0. Reporters are software/industrials; hardware winners do not tag RPO. | results/h1_booked_demand_v0.md, results/walkforward_theme_v1.json |
| H2 tightness from filings leads returns | REJECTED. The composite lags returns by 6-12 months; memory up-cycles are flagged after Micron had already doubled. | results/h2_tightness_lead_v0.md |
| Tightness as a ranking feature | NOT VALIDATED. +15.3 pp on today's beneficiary list fell to +11.5 [2.8, 22.2] (level with the volatility sort) once membership was PIT; 81% of the margin was a membership leak; what remains is 2025 alone. Earlier cycles: EV +26.5 -> +5.3, solar +25.6 -> +2.6. | results/T_PIT_REBUILD.md |
| H3 contracts with large players | PARTLY. Real announcement repricing: +14.9% [+9, +22] in days 0..+5, +35% when the deal exceeds 1x market cap, +19% for firm contracts vs +7% for letters of intent; NO drift after day 5 (+6..+63: −1.7% [−11, +8]). Not a 6-12-month ranking signal with 54 events; a validated version needs ~470 mechanised events (lane D-N running). | results/h3_event_study_v0.md |
| H4 pivots re-rate on the contract, not the intent | SUPPORTED for first movers (CORZ, APLD, WULF +71-83% vs theme in the contract week); late pivots (IREN, CIFR) had already run +300-390% before their first verified contract. n = 8. | results/h3_event_study_v0.md |
| H6 one-boom risk | REAL. Every fundamental configuration's pooled result is carried by 2025; ex-2025 they average about 0. | results/T_PIT_REBUILD.md |
| Price-based ranking (M-001 / momentum / volatility) | The strongest within-universe rankers remain price-based: broad US M-001 +26.5 pp [13.1, 45.5]; inside the hindsight theme ~+12 with CIs that include 0; on the strictly active PIT universe the cheap sorts earn +1 to +3 pp. | results/problem_statement_v0.md, results/T_PIT_REBUILD.md |

## 2. Decision
1. The product is TWO LAYERS, kept apart (owner accepted 2026-10-08):
   * Quantitative layer (validated use): a point-in-time theme universe, rebuilt monthly from filings, ordered INSIDE the universe by the price model's score (M-001 v4) — an UNVALIDATED order inside this population (validator F1: M-001's
     out-of-sample top-10 inside the universe +9.5 pp, block interval [−10.4, +32.5]) -> SHADOW; the universe-selection figure above is context, not a claim of edge.
   * Judgment layer (information, never a rank): the supply-chain map and its 13 confirming indicators (scoreboard: 15 confirmed / 0 refuted /
     3 open today), the verified deals database (65 of 119 rows primary/press-verified), backlog acceleration and contract-event flags, and a
     written thesis per name (segment, constraint status, booked demand, what the market prices).
2. No fundamental or news feature enters the ranking until it beats the price sorts out of sample on the strictly active PIT universe across more
   than one year. Candidates to re-test as 2026 cohorts mature: equal-weight tightness as context next to price (logit_PT EW +17.7 on the active
   universe, +1.4 ex-2025), mechanised 8-K contract events (lane D-N), pre-filing indicators once they have point-in-time history.
3. Retired: +150%/+100%/+200% labels; XBRL RPO as a booked-demand feature; filings tightness as a lead indicator; press-collected deals as a feature.
4. Conditions: survivor-only history (every absolute figure is an upper bound); keyword sets chosen in hindsight (the universe rule is mechanical
   and dated, but its design knew the AI theme won); US only until the non-US universe has a filings-based or equivalent PIT source; the 2025 cohort
   dominates every fundamental result.

## 3. Bar (BRIEF §5) scored honestly, strictly active PIT universe, top-10 per month, 2019-25
| criterion | result |
|---|---|
| > +10 pp excess with CI above 0 | NOT MET. With 12-month block intervals (validator F2) no configuration clears zero (logit_PT EW +17.7, block interval [−8.9, +52.6]); the harness's month-resampled intervals were too narrow and are superseded |
| beat both benchmarks (momentum, volatility) | met on point estimates by tightness configs; CIs overlap; leak-prone -> NOT MET |
| Q5 precision ≥ 2x base (0.37) | best 0.30 -> NOT MET |
| universe-selection excess (theme vs market) | not a bar criterion (validator F4); measured +11.0 pp/yr, block interval [+3.7, +20.9], ~0 before 2023 after sector tilt -> reported as context only |

## 4. Next increment (pre-registered intent, not applied now)
R-N: contract-event recency/value-to-mcap from mechanised 8-Ks (D-N) at 1-3-month horizons; R-T: EW tightness context re-test when 2026 cohorts
mature (2027-10); R-U: non-US PIT universe from exchange filings (Japan TDnet, Korea DART, Taiwan MOPS — free, machine-readable); R-I: pre-filing
indicators with PIT history (memory contract prices, lead times, auction results) if a licensed history is approved.

## 5. Independent review (docs/VAL_DECISION_v1.md, 2026-10-08): SOUND WITH CONDITIONS
Replications exact. Corrections applied above: F1 within-universe order unvalidated (SHADOW); F2 block intervals supersede month-resampled ones;
F3/F4/F5 the universe figure is context (hindsight theme, no bar criterion; script validation/v1/); F6 judgment-layer wording must never read as
validation — scoreboard thresholds were set after the prints, 9 of 15 "confirmed" indicators rest on search summaries, 5 are forecasts, 49 of 119
deals unverified. Conditions C1-C4 due 2026-10-15, C5 2026-11-30 (see the review).

## 6. Addendum 2026-12-17: owner decision D-023, the order inside the universe
Section 2 kept the within-universe order on M-001's price score. M-001 moved from the v4/v5 score to v6.1 on 2026-12-11, and the two
versions order this universe almost oppositely (utilities first against bitcoin miners first). The registered test of both inside the
universe (docs/PREREG_M-024_ORDER_2026-12-16.md -> results/m001_order_2026_12.json; 116 monthly cohorts 2016-01 to 2025-08, stored
out-of-sample scores) found NO PROVEN ORDER: rank IC 0.108 for v6.1 against 0.029 for v4/v5, difference +0.079 with block interval
[-0.079, +0.297], and the older order won 2019, 2020, 2024 and 2025. Neither score is proven inside this group, so neither decides what is
read first. Owner decision D-023 (2026-12-17, option 1): the list is ordered by company size (market cap, largest first, exact ties by
symbol; code/build_outputs_v1.py, card v1.1) and both Moonshot ranks inside the universe are shown as grey context columns
(rank_moonshot_v5, rank_moonshot_live). The universe, the screen and the judgment layer are unchanged; size is a reading order with no
claim. Research orders stay available (M024_ORDER=v5|serving) and write side files, never the published list.
