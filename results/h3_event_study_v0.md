# H3/H4 event study v0 -- do suppliers re-rate after signing with a large player? (lane M-H3, 2026-10-08)
Code `code/h3_event_study.py` (+ `code/h3_event_study_report.py`); every number below is in `results/h3_event_study_v0.json`. Price returns, local currency, data to 2026-10-07 (SPY 2026-10-07).
Inputs: events `research/R2_deals.csv` (VERIFIED rows with a ticker only); prices `growth-model/data/ohlcv_deep.parquet` (US) and `sp500-dashboard/data/ohlcv.parquet` (BN.TO, NOKIA.HE, LUVE.MI, GOOGL); SPY `sp500-dashboard/data/benchmarks.parquet`; theme EW = daily equal weight of the 292 `data/theme_universe_provisional.parquet` names (leave-one-out; 37 priced from the cockpit panel; 5 bad prints masked); today's mcap `sp500-dashboard/web/data/fundamentals.json` (as_of 2026-10-07); pivots `research/R2_capex_backlog.md` (c) + `data/edgar_fts/pivot_*`; BTC-USD `sp500-dashboard/data/macro_series.parquet` (from 2024-07-31).
Method: day 0 = announcement date (next session if closed); window a..b = close(b)/close(a-1) - 1 in the stock's own trading days; excess = stock minus benchmark buy-and-hold over the same dates; [..] = 95% bootstrap CI over events (10000 draws), {..} = ticker-cluster bootstrap; NaN where a window has not matured.

## Verdict
- **The re-rating is real but instantaneous.** Excess vs the theme EW over days 0..+5 = +14.9% [+9, +22] (54 events, 72% positive; beta-adjusted +12.7% [+7, +19]; first event per ticker +21.1% [+12, +32]). Day 0 alone carries +9.0% and days 0..+1 +11.6%.
- **No second leg beyond the theme.** After day 5 the excess vs the theme EW is -1.7% [-11, +8] over +6..+63 (median -8.6%, 41% positive), +5.3% [-6, +17] over +64..+126 and +9.3% [-16, +39] over +127..+252 (median -16.7%, 26% of 23 positive). H3's 1-2 quarter re-rating is the announcement jump plus theme beta: vs SPY the same names add +30.1% [+13, +48] over +6..+126 while the theme EW itself rose +33.3% on those dates.
- **Size and bindingness shape the jump, not the drift.** Deals worth >1x the supplier's point-in-time market cap: +35.0% [+14, +58] over 0..+5 (n 7) vs +6.6% [-1, +15] for <0.1x (n 6) (price-scaled proxy: +39.0% [+21, +58], n 9); firm leases/contracts +19.2% [+8, +31] vs intent/LOI +6.7% [+1, +14]. Neither carries into +6..+63.
- **H4 holds for first movers, not for late pivots.** In 6 of 8 verified pivots (WULF, HUT, CORZ, APLD, NOKIA.HE, NBIS; HUT and Nokia to date) the 12 months after the first contract beat the 12 months before it vs the theme; IREN and CIFR had already re-rated before their first verified contract and lagged after it. The contract-day jump is large only when the market had not priced the pivot (section 7).
- **Feature verdict:** an announcement flag can describe the day-0 repricing; it cannot claim a tradable post-announcement drift. 54 events in one regime detect only drifts of ~16 pp a quarter; a validated drift feature needs ~470 clustered events across >=2 cycles (section 8).

## 1. Sample
- 57 VERIFIED rows with a ticker (31 tickers) -> 56 events after merging same-day rows (WULF 2025-08-14 = R026+R027) -> **54 tradable events, 31 tickers**. Excluded: R011 CRWV 2025-03-10 (not listed at announcement, first close 2025-03-28); R117 AMZN 2026-02 (month-only date).
- Classes (from R2b `v:` flag + deal_type): firm 21, up-to 10, undisclosed 8, intent 5, equity 10. Matured: 0..+5 54, +6..+63 49, +64..+126 44, +127..+252 23.
- Overlap: CRWV 6 events, NBIS/HUT/AMD/INTC 3 each; 24 of 54 events fall in Aug-Nov 2025. Six were disclosed inside results releases (R013, R058, R061, R096, R104, R115; R104's date is an upper bound): without them 0..+5 = +14.4% [+8, +22], +6..+63 = +0.5% [-9, +11].

## 2. All events by window (excess return, %)
| window | n | vs SPY | vs theme EW {ticker-cluster} | median | %>0 (binom p) | beta-adj vs theme | theme EW itself |
|---|---|---|---|---|---|---|---|
| -60..-1 | 53 | +24.6 [+7, +45] | +9.9 [-6, +29] {-9, +34} | -5.3 | 43% (0.410) | +9.3 [-6, +28] | +21.0 |
| -5..-1 | 54 | +1.8 [-2, +5] | +1.0 [-2, +4] {-2, +4} | -0.3 | 46% (0.683) | +0.2 [-3, +4] | +1.1 |
| day 0 | 54 | +9.1 [+6, +13] | +9.0 [+5, +13] {+6, +13} | +6.0 | 81% (<0.001) | +9.3 [+5, +14] | +0.3 |
| 0..+1 | 54 | +12.0 [+8, +16] | +11.6 [+8, +16] {+9, +15} | +7.3 | 85% (<0.001) | +11.7 [+8, +16] | +0.6 |
| 0..+5 | 54 | +16.2 [+10, +23] | +14.9 [+9, +22] {+9, +21} | +6.9 | 72% (0.001) | +12.7 [+7, +19] | +2.2 |
| +6..+63 | 49 | +8.1 [-3, +20] | -1.7 [-11, +8] {-13, +9} | -8.6 | 41% (0.253) | -1.7 [-11, +8] | +13.5 |
| +64..+126 | 44 | +18.7 [+6, +32] | +5.3 [-6, +17] {-6, +18} | -1.9 | 48% (0.880) | +3.1 [-8, +15] | +16.9 |
| +127..+252 | 23 | +34.5 [+10, +64] | +9.3 [-16, +39] {-22, +46} | -16.7 | 26% (0.035) | +6.1 [-28, +43] | +37.5 |
| 0..+63 | 49 | +27.4 [+13, +43] | +15.8 [+3, +29] {+2, +31} | +8.2 | 55% (0.568) | +13.9 [+1, +27] | +16.3 |
| 0..+126 | 44 | +55.9 [+32, +81] | +28.0 [+4, +53] {+2, +58} | +12.0 | 57% (0.451) | +23.0 [-1, +48] | +36.1 |
| +6..+126 | 44 | +30.1 [+13, +48] | +4.2 [-14, +22] {-16, +25} | -9.5 | 43% (0.451) | +1.8 [-16, +20] | +33.3 |
First event per ticker (no within-ticker overlap, n 31): 0..+5 +21.1 [+12, +32], +6..+63 -2.0 [-9, +6], +64..+126 +8.5 [-6, +24], +127..+252 +8.7 [-20, +44] (vs theme EW).

## 3. By deal class (excess vs theme EW, %; n per cell)
| class | -60..-1 | day 0 | 0..+5 | +6..+63 | +64..+126 | +127..+252 |
|---|---|---|---|---|---|---|
| firm lease / take-or-pay / firm contract | +29.6 (21) | +11.5 | +19.2 [+8, +31] (21) | -8.2 [-21, +7] (17) | +13.6 [-9, +39] (14) | -7.6 (6) |
| up-to / contingent / backstop | +8.4 (9) | +6.9 | +13.8 [+2, +29] (10) | -12.7 [-31, +6] (10) | +8.0 [-13, +31] (8) | +23.8 (5) |
| definitive, value undisclosed | -9.9 (8) | +6.9 | +7.8 [+1, +15] (8) | +0.5 [-25, +37] (8) | -5.9 [-24, +16] (8) | -7.4 (3) |
| intent / LOI / MoU / press-only | +17.0 (5) | +0.9 | +6.7 [+1, +14] (5) | +16.4 [+2, +31] (5) | +15.5 [-11, +50] (5) | -10.3 (5) |
| equity investment / JV financing | -18.0 (10) | +11.5 | +16.5 [+2, +37] (10) | +11.0 [-9, +36] (9) | -5.5 [-29, +20] (9) | +53.7 (4) |
First event per ticker: firm +33.8 [+13, +56] (n 9) then -6.6 [-18, +5] over +6..+63; up-to +21.7 [+2, +46]; equity +20.3 [+1, +53]. Equity = stake purchases by the buyer (SoftBank/US government/Nvidia->INTC; Nvidia->NOKIA/SNPS/MRVL/CRWV; DoD->MP; JV financing OWL/WMB).

## 4. By size: deal value / market cap (commercial deals only; equity stakes excluded; excess vs theme EW, %)
4a. Proxies (no point-in-time data needed):
| value / mcap | crude: n | crude 0..+5 | crude +6..+63 | price-scaled: n | p-s 0..+5 | p-s +6..+63 | p-s +64..+126 |
|---|---|---|---|---|---|---|---|
| <0.1 | 11 | +9.5 [-2, +25] | -2.0 [-18, +13] | 8 | +4.8 [-1, +12] | -7.6 [-27, +12] | -22.7 [-30, -16] |
| 0.1-0.5 | 10 | +8.6 [+2, +16] | -13.8 [-37, +15] | 10 | +11.0 [-1, +27] | -18.3 [-36, +2] | +23.3 [-8, +60] |
| 0.5-1 | 9 | +36.4 [+18, +57] | -10.0 [-24, +4] | 5 | +4.7 [-1, +11] | +17.4 [-36, +75] | -1.9 [-20, +18] |
| >1 | 2 | +2.0 | -27.9 | 9 | +39.0 [+21, +58] | -8.9 [-21, +3] | +41.3 [+14, +68] |
| unknown | 12 | +9.5 [+4, +15] | +5.3 [-14, +31] | 12 | +9.5 [+4, +15] | +5.3 [-14, +31] | +5.6 [-14, +28] |
- Crude = value / today's mcap (as instructed). It embeds the post-deal re-rating (a stock that tripled looks 'small'), so it biases the size test toward zero. Price-scaled = today's mcap x close(t-1) / last close (constant shares) removes the price part; it still understates the ratio for diluters (miners, CRWV, IREN). Neither is point-in-time; 4b uses lane D-M's PIT caps.
- Rank correlation (price-scaled ratio): with 0..+5 +0.32 (n 42), with +6..+63 -0.14 (n 37). Values mix firm, up-to and warrant-cap amounts (AAOI, ALAB) and exclude undisclosed deals (unknown row).

4b. Point-in-time (lane D-M `data/mcap_pit_us.parquet`: previous month-end shares_adj x close on t-1; confidence high/medium, domestic filers; non-US names would keep the crude ratio, labelled -- none of them has a commercial value here):
| value / PIT mcap | n | 0..+5 | +6..+63 | +64..+126 | +127..+252 (n) |
|---|---|---|---|---|---|
| <0.1 | 6 | +6.6 [-1, +15] | -7.1 [-26, +13] | -25.9 [-34, -19] (6) | -32.9 (2) |
| 0.1-0.5 | 4 | +2.4 [-9, +13] | +21.5 [+18, +25] | +51.8 (2) | n/a (0) |
| 0.5-1 | 4 | +5.9 [-2, +13] | -11.4 | -1.2 (2) | -16.7 (1) |
| >1 | 7 | +35.0 [+14, +58] | -13.6 [-26, -1] | +53.2 [+25, +81] (4) | +55.8 (3) |
| unknown | 12 | +9.5 [+4, +15] | +5.3 [-14, +31] | +5.6 [-14, +28] (11) | -8.9 (6) |
| no qualifying PIT mcap (US) | 11 | +18.6 [+3, +36] | -14.7 [-35, +10] | +6.4 [-13, +34] (10) | -4.6 (7) |
- No qualifying PIT: CRWV x5, NBIS x3, CORZ x1, GOOGL x1, IREN x1 (CORZ before its first 2024-11 row, CRWV low confidence, NBIS foreign filer, IREN 2025-10 low/WASO, GOOGL absent). Rank corr(PIT ratio, 0..+5) +0.27 (n 29), (+6..+63) -0.07 (n 24), (+64..+126) +0.46 (n 21) -- the >1x group's +64..+126 rebound rests on 4 events and is a lead to retest, not a finding.
- Proxy check on the 21 commercial events with both: price-scaled ratio within 25% of PIT for 90% (median |log gap| 0.03, same bucket 100%); crude today's-mcap ratio within 25% for 48% (median gap -9%, same bucket 62%). The price-scaled proxy is usable where PIT is missing; the crude ratio is not.

## 5. By segment, buyer and prior momentum (excess vs theme EW, %)
| group | n | -60..-1 | 0..+5 | +6..+63 | +64..+126 | +127..+252 (n) |
|---|---|---|---|---|---|---|
| seg: compute_capacity | 26 | +15.0 | +17.6 [+8, +29] | -14.1 [-26, -1] | +6.2 [-11, +26] | -10.2 (10) |
| seg: chips_foundry | 8 | -7.5 | +9.7 [+1, +19] | +15.2 [-9, +47] | +0.4 [-8, +8] | +53.5 (5) |
| seg: power | 8 | +38.2 | +7.4 [+1, +13] | +4.1 [-18, +22] | +5.5 [-27, +42] | -22.0 (3) |
| seg: optics_networking | 6 | -2.9 | +9.1 [-1, +17] | +12.6 [-17, +50] | +36.4 [+8, +62] | +128.3 (2) |
| seg: other (n<3 each) | 6 | -13.5 | +25.4 [+5, +56] | +0.5 [-13, +16] | -27.7 [-48, -4] | -47.2 (3) |
| buyer: other (n<3 each) | 14 | +21.2 | +21.8 [+5, +41] | +5.9 [-9, +20] | +22.9 [+0, +47] | +3.0 (6) |
| buyer: Meta | 10 | -15.0 | +2.6 [-3, +10] | +4.0 [-26, +39] | -5.7 [-29, +27] | -20.1 (2) |
| buyer: Nvidia | 6 | -23.3 | +12.6 [+4, +22] | +2.9 [-26, +43] | +1.5 [-26, +34] | +57.0 (2) |
| buyer: OpenAI | 6 | -27.5 | +18.4 [+2, +42] | -23.5 [-36, -13] | -18.5 [-29, -9] | -19.2 (3) |
| buyer: Amazon | 5 | +40.7 | +7.6 [-4, +15] | -11.5 [-33, +11] | +12.8 [-18, +44] | +54.2 (3) |
| buyer: Unnamed hyperscaler | 4 | +1.2 | +17.0 [+9, +25] | -7.3 | n/a | n/a (0) |
| buyer: Apple | 3 | +21.5 | +10.5 [+3, +21] | +13.2 [-10, +30] | +10.4 [-43, +56] | -15.2 (3) |
| buyer: Fluidstack (Google-backstopped) | 3 | +59.4 | +35.4 [-6, +71] | +2.8 [-15, +13] | +29.9 [-20, +96] | -24.5 (2) |
| buyer: Microsoft | 3 | +67.1 | +13.5 [+2, +33] | -12.8 [-33, +2] | -0.6 [-11, +9] | +56.3 (2) |
| 12m mom: top tercile | 24 | +40.5 | +17.6 [+8, +29] | +4.0 [-12, +22] | +12.6 [-6, +33] | +0.2 (10) |
| 12m mom: not top tercile | 23 | -12.3 | +8.5 [+3, +14] | -0.3 [-13, +14] | +3.8 [-13, +22] | +32.6 (7) |
| 12m mom: n/a (<12m history) | 7 | -27.8 | +26.2 [+4, +51] | -22.7 [-40, -4] | -9.1 [-27, +11] | -2.7 (6) |
12m momentum = return over the 365 days to t-1, tercile within the theme universe on that date (n/a = under 12 months of history: CRWV before 2026-03, NBIS 2025-09, CORZ 2024-06). 24 of 47 events with history were already top tercile.

## 6. Second leg and anticipation
- Instantaneous: on events with a matured quarter, days 0..+5 carry 98% of the mean 0..+63 excess. Continuation test: rank corr(0..+5, +6..+63) = +0.01 (n 49), (0..+5, +6..+126) = +0.16 (n 44); after above-median jumps +6..+63 = -1.9% [-14, +11], after below-median -1.4% [-16, +15].
- Beta check: event stocks carry beta 1.26 [1.10, 1.41] to the theme EW (daily, -250..-61). Beta-adjusted drift: +6..+63 -1.7% [-11, +8], +64..+126 +3.1% [-8, +15], +127..+252 +6.1% [-28, +43] -- the same reading.
- Anticipation: -60..-1 excess is +9.9% [-6, +29] vs the theme (median -5.3%) but +24.6% [+7, +45] vs SPY -- the names were rising with the theme, not front-running the deal; -5..-1 = +1.0% [-2, +4] (no last-week leakage); rank corr(-60..-1, 0..+5) = +0.22. Top-tercile momentum names ran +40.5% [+9, +76] vs theme in -60..-1 yet still jumped +17.6% [+8, +29] on the deal.
- 'Second leg at first revenue recognition' is not testable here: no revenue-start dates (R2: lease -> revenue 6-12 months), and +127..+252, the closest window, has 23 matured events with a median of -16.7%.

## 7. H4 pivots: intent -> first contract vs the 12 months after (excess vs theme EW, %)
| ticker | intent date (source) | first contract | lag mo | intent->contract (ann.) | 12m before contract | contract 0..+5 | 12m after (to date) | after vs BTC |
|---|---|---|---|---|---|---|---|---|
| IREN | 2024-01-02 (doc (c)) | R057 2025-11-03 Microsoft | 22.0 | +633.8 (+169.8) | +389.8 | +2.2 | -79.5 (232d) | -10.1 |
| CIFR | 2021-03-05 (EDGAR 8-K) | R038 2025-09-25 Fluidstack | 54.7 | -75.0 (-10.6) | +308.7 | -6.0 | -38.8 | +44.8 |
| WULF | 2023-12-28 (EDGAR 8-K) | R026 2025-08-14 Fluidstack | 19.5 | +24.5 (+12.2) | -21.7 | +71.4 | +124.9 | +270.0 |
| WULF alt | same | R009 2024-12 Core42 UNVERIFIED (month only) | | | +498.7 | n/a | +26.5 | +96.9 |
| HUT | 2023-12-01 (EDGAR 8-K) | R068 2025-12-17 Fluidstack | 24.5 | +158.3 (+44.3) | -20.0 | +40.7 | +94.8 (201d) | +152.9 |
| CORZ | 2024-01-24 (EDGAR 8-K/A, clipped to listing) | R002 2024-06-03 CoreWeave | 4.3 | +28.8 (+120.6) | +28.8 (89d) | +72.7 | +122.5 | n/a |
| APLD | 2022-05-09 (EDGAR 8-K) | R014 2025-06-02 CoreWeave | 36.8 | +38.5 (+8.7) | +23.5 | +83.3 | +388.1 | +593.0 |
| NOKIA.HE | 2024-06-27 (doc (c)) | R055 2025-10-28 Nvidia | 16.0 | -46.0 (-29.8) | -63.5 | +14.2 | +27.6 (236d) | +100.0 |
| RIOT | 2021-04-08 (EDGAR 8-K) | R075 2026-01-16 AMD UNVERIFIED | 57.3 | -202.8 (-40.0) | -31.9 | -1.7 | -24.0 (181d) | +24.7 |
| NBIS | 2024-10-21 (relisting) | R033 2025-09-08 Microsoft | 10.6 | +177.8 (+234.6) | +177.8 (218d) | +32.9 | +191.9 | +296.3 |
- Intent dates: the doc gives only IREN ('early 2024', search summary) and Nokia (Infinera, 2024-06-27); for the rest the proxy is the first SEC filing in the local EDGAR full-text cache that uses the pivot vocabulary -- reproducible but early (SPAC decks, risk factors), so intent->contract windows are long and dominated by the 2022 crypto crash (no BTC series before 2024-07-31).
- Reading: the first movers (CORZ 2024-06, APLD 2025-06, WULF 2025-08) jumped +73/+83/+71% vs theme in the contract week; over the 12 months after they were +123/+388/+125% vs theme including that jump (+17/+95/-12% after day 5). IREN and CIFR had run +390% and +309% vs theme in the 12 months before their first verified contract (the sector re-rated on peers' deals; IREN also had smaller AI-cloud customers R2 could not retrieve) and lagged after it. WULF flips if its unverified Core42 lease (Dec-2024, section (c)) counts as the first contract. Nokia's 'contract' is an Nvidia equity stake, not an order. n = 8 verified: anecdote, not a test.

## 8. Limits, what an announcement feature can claim, minimum events
- 54 events, 31 tickers, 2024-26 only: one regime (AI-infra boom; theme EW +37% over a typical +127..+252 window). Survivorship-free (the deals happened) but selection-biased: R2 collected press-notable deals, so quiet and failed deals are missing. Overlap (CRWV x6, NBIS/HUT/AMD/INTC x3) is handled by the cluster bootstrap and the first-event subsample, not removed. Market caps are point-in-time only for 21 US commercial events (lane D-M); elsewhere proxies. Values are heterogeneous (firm vs up-to vs warrant caps vs stakes). Three non-US names are in local currency against USD benchmarks.
- The theme EW is a hindsight industry list (all members from 2015, no exits): it flatters the benchmark, so excess vs theme is conservative; excess vs SPY is inflated by theme beta. The deal effect beyond the theme lies between, nearer the theme reading.
- Can claim: a firm deal that is large relative to the supplier is repriced within 1-2 sessions (robust to benchmark, beta, first-event subsample and excluding results-day disclosures). Cannot claim: (i) a tradable drift after the announcement, (ii) a size effect beyond day 5 (or a causal one: PIT caps cover 21 events and values are heterogeneous), (iii) anything outside 2024-26, (iv) H4 as a rule.
- Use in the model: as a state/judgment input (signed firm contract >= x% of cap; supplier now 'contracted') and as an entry-timing guard (the move is gone by day +1), not as a return-forecasting feature yet.
- Minimum events (two-sided 5%, 80% power; SD from this sample; design effect from ticker clustering): +6..+63 drift of 5 pp needs 385 iid / ~473 clustered events (SD 35%); +6..+126 drift of 10 pp needs 296 / ~394 (SD 61%). Today's minimum detectable drift: 16 pp (+6..+63, n 49) and 30 pp (+6..+126, n 44). Hence ~470 events spread over >=2 cycles (H6) -- reachable only by mechanising the source (EDGAR 8-K Item 1.01 customer contracts, lane D-N), not by press curation.

## 9. Per event (excess vs theme EW, %; ratio = value / mcap: crude/price-scaled/PIT; mom = 12m-momentum percentile in the theme)
| R-id | ticker | day 0 | class | value $m | ratio | day-0 raw | 0..+5 | +6..+63 | +64..+126 | +127..+252 | -60..-1 | mom |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| R001 | BN.TO | 2024-05-01 | intent | n/a | n/a | +2.1 | +5.4 | +2.3 | +9.4 | -5.1 | +4.1 | 66 |
| R002 | CORZ | 2024-06-03 | firm | 3500 | 0.68/2.40/n/a | +2.5 | +72.7 | +18.0 | +45.7 | -32.1 | +21.8 | n/a |
| R008 | MRVL | 2024-12-02 | undisclosed | n/a | n/a | +4.5 | +12.7 | -25.6 | -22.7 | -2.2 | +8.6 | 78 |
| R007 | OKLO | 2024-12-18 | intent | n/a | n/a | -3.8 | +20.0 | +39.0 | +81.4 | -5.1 | +104.8 | 85 |
| R012 | AAOI | 2025-03-13 | up-to | 4000 | 0.38/2.89/5.13 | -8.3 | +17.9 | -34.9 | +35.9 | +220.7 | -39.3 | 74 |
| R013* | CRWV | 2025-05-14 | up-to | 4000 | 0.08/0.12/n/a | +6.6 | +72.9 | -32.8 | -38.6 | -28.1 | n/a | n/a |
| R014 | APLD | 2025-06-02 | firm | 7000 | 0.98/3.65/4.56 | +48.5 | +83.3 | -0.5 | +67.3 | -21.1 | -17.4 | 85 |
| R016 | TLN | 2025-06-11 | undisclosed | n/a | n/a | +7.7 | +14.1 | +13.6 | -31.3 | -55.9 | +7.7 | 91 |
| R018 | MP | 2025-07-10 | equity | 400 | 0.05/0.08/0.08 | +50.6 | +99.7 | -12.5 | -19.3 | -60.1 | -23.3 | 90 |
| R019 | MP | 2025-07-15 | firm | 500 | 0.06/0.06/0.06 | +20.0 | +21.1 | +30.2 | -42.7 | -60.9 | +49.1 | 95 |
| R025 | AMKR | 2025-08-06 | intent | n/a | n/a | +0.2 | +7.5 | +18.8 | +18.4 | -20.7 | -5.5 | 15 |
| R024 | COHR | 2025-08-06 | undisclosed | n/a | n/a | +1.5 | +2.9 | -9.6 | +55.5 | +35.8 | +21.0 | 82 |
| R026 | WULF | 2025-08-14 | firm | 3700 | 0.51/1.41/1.76 | +59.5 | +71.4 | +11.0 | +14.1 | -32.3 | +17.7 | 77 |
| R028 | INTC | 2025-08-18 | equity | 2000 | 0.00/0.02/0.02 | -3.7 | -3.1 | +29.2 | +8.0 | +73.1 | -5.9 | 52 |
| R029 | GOOGL | 2025-08-21 | intent | 10000 | 0.00/0.00/n/a | +0.2 | -1.4 | +29.8 | -16.7 | -15.8 | -3.4 | 56 |
| R030 | INTC | 2025-08-22 | equity | 8900 | 0.01/0.07/0.09 | +5.5 | -1.9 | +31.7 | +6.4 | +63.2 | -3.7 | 46 |
| R033 | NBIS | 2025-09-08 | firm | 17400 | 0.27/1.03/n/a | -2.2 | +32.9 | -7.4 | -10.7 | +117.6 | +5.1 | n/a |
| R040 | CRWV | 2025-09-15 | up-to | 6300 | 0.13/0.11/n/a | +7.6 | +9.6 | -48.2 | -5.0 | -24.6 | -60.6 | n/a |
| R036 | INTC | 2025-09-18 | equity | 5000 | 0.01/0.04/0.05 | +22.8 | +32.8 | +2.1 | +10.6 | +138.6 | -11.1 | 42 |
| R037 | NVDA | 2025-09-22 | intent | 100000 | 0.02/0.02/0.02 | +3.9 | +2.2 | -7.8 | -15.0 | -4.9 | -15.2 | 64 |
| R038 | CIFR | 2025-09-25 | firm | 3000 | 0.50/0.54/0.54 | -17.5 | -6.0 | +12.7 | -19.9 | -16.7 | +167.6 | 93 |
| R039 | CRWV | 2025-09-25 | up-to | 6500 | 0.13/0.09/n/a | -5.1 | -0.2 | -47.8 | -9.8 | -24.8 | -46.5 | n/a |
| R041 | CRWV | 2025-09-30 | up-to | 14200 | 0.29/0.22/n/a | +11.7 | -0.5 | -44.3 | -3.2 | -24.3 | -47.9 | n/a |
| R044 | AMD | 2025-10-06 | undisclosed | n/a | n/a | +23.7 | +29.0 | -8.6 | +0.3 | n/a | -12.8 | 27 |
| R046 | BE | 2025-10-13 | up-to | 5000 | 0.06/0.20/0.25 | +26.5 | +17.2 | +21.7 | +38.9 | n/a | +235.1 | 97 |
| R047 | AMD | 2025-10-14 | undisclosed | n/a | n/a | +0.8 | +8.1 | -13.8 | +8.2 | n/a | +9.7 | 53 |
| R051 | OWL | 2025-10-21 | equity | 27000 | 1.90/1.03/n/a | +2.2 | -1.3 | -14.9 | -58.6 | n/a | -47.7 | 6 |
| R056 | MSFT | 2025-10-28 | firm | 250000 | 0.06/0.06/0.06 | +2.0 | +1.9 | -29.7 | -29.7 | n/a | -37.7 | 42 |
| R055 | NOKIA.HE | 2025-10-28 | equity | 1000 | 0.02/0.03/n/a | +20.9 | +14.2 | -18.3 | +74.4 | n/a | +19.4 | 41 |
| R059 | AMZN | 2025-11-03 | firm | 38000 | 0.01/0.01/0.01 | +4.0 | +4.9 | -14.3 | -18.2 | n/a | -25.5 | 46 |
| R058* | CIFR | 2025-11-03 | firm | 5500 | 0.91/0.76/0.75 | +22.0 | +8.5 | -35.6 | +17.5 | n/a | +248.0 | 91 |
| R057 | IREN | 2025-11-03 | firm | 9700 | 0.64/0.43/n/a | +11.5 | +2.2 | -33.4 | -0.6 | n/a | +192.2 | 96 |
| R061* | NBIS | 2025-11-11 | firm | 3000 | 0.05/0.11/n/a | -7.0 | -8.4 | -23.2 | +106.6 | n/a | +26.4 | 96 |
| R063 | MSFT | 2025-11-18 | firm | 30000 | 0.01/0.01/0.01 | -2.7 | -8.5 | -38.2 | -30.9 | n/a | -12.6 | 50 |
| R065 | SNPS | 2025-12-01 | equity | 2000 | 0.02/0.03/0.03 | +4.9 | +6.3 | -18.4 | -36.1 | n/a | -48.6 | 15 |
| R068 | HUT | 2025-12-17 | firm | 7000 | 0.64/1.59/1.76 | +9.0 | +40.7 | -15.3 | +95.6 | n/a | -7.1 | 57 |
| R072 | OKLO | 2026-01-09 | undisclosed | n/a | n/a | +7.9 | -8.1 | -52.1 | -39.9 | n/a | -49.2 | 96 |
| R071 | VST | 2026-01-09 | undisclosed | n/a | n/a | +10.5 | +5.3 | -14.0 | -25.5 | n/a | -34.4 | 25 |
| R076 | CRWV | 2026-01-26 | equity | 2000 | 0.04/0.04/n/a | +5.7 | -4.0 | +3.6 | -42.3 | n/a | -38.7 | n/a |
| R077 | GLW | 2026-01-27 | up-to | 6000 | 0.04/0.08/0.07 | +15.6 | +18.3 | +17.0 | -18.9 | n/a | +2.9 | 73 |
| R081 | ALAB | 2026-02-05 | up-to | 6500 | 0.10/0.26/0.27 | -1.3 | -15.2 | +24.9 | +64.6 | n/a | -21.4 | 59 |
| R083 | AMD | 2026-02-24 | undisclosed | n/a | n/a | +8.8 | -1.9 | +114.2 | +7.9 | n/a | -29.9 | 70 |
| R086 | NBIS | 2026-03-16 | firm | 27000 | 0.42/0.93/n/a | +15.0 | -0.2 | +75.1 | -3.4 | n/a | +29.9 | 93 |
| R088 | MRVL | 2026-03-31 | equity | 2000 | 0.01/0.03/0.03 | +12.8 | +16.6 | +96.7 | +7.1 | n/a | +0.1 | 49 |
| R091 | CRWV | 2026-04-09 | firm | 21000 | 0.43/0.44/n/a | +3.5 | +24.6 | -47.7 | n/a | n/a | +3.2 | 55 |
| R094 | LUVE.MI | 2026-04-29 | up-to | n/a | n/a | +14.4 | +19.1 | -0.5 | n/a | n/a | -5.3 | 41 |
| R096* | HUT | 2026-05-06 | firm | 9800 | 0.89/1.02/1.10 | +35.3 | +27.8 | -14.1 | n/a | n/a | +23.6 | 92 |
| R116 | BE | 2026-06-30 | up-to | 25000 | 0.29/0.31/0.32 | +10.1 | -1.1 | +17.9 | n/a | n/a | +58.2 | 99 |
| R099 | WULF | 2026-07-06 | firm | 19000 | 2.64/1.87/1.81 | +4.9 | +2.0 | -27.9 | n/a | n/a | -12.1 | 91 |
| R119 | WMB | 2026-07-13 | equity | 5340 | 0.06/0.06/0.06 | -0.7 | +6.0 | n/a | n/a | n/a | -20.5 | 37 |
| R100 | HUT | 2026-07-20 | firm | 9800 | 0.89/0.90/0.95 | +10.4 | +15.3 | n/a | n/a | n/a | +9.9 | 94 |
| R101 | IREN | 2026-07-20 | firm | 2800 | 0.18/0.23/0.23 | +19.6 | +8.8 | n/a | n/a | n/a | -35.1 | 68 |
| R104* | APLD | 2026-07-27 | firm | 5200 | 0.73/0.68/0.67 | -3.0 | +5.8 | n/a | n/a | n/a | -23.7 | 80 |
| R115* | CORZ | 2026-07-28 | firm | 14000 | 2.73/2.20/2.12 | +0.0 | +2.0 | n/a | n/a | n/a | -1.6 | 52 |
`*` = disclosed with results or date is an upper bound. Merged: WULF 2025-08-14 = R026 lease + R027 Google backstop.
