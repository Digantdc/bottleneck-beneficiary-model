# Outputs v1: the two-layer table (Model Hub M-024, lane H)
Bottleneck Beneficiaries (AI build-out). Built by `code/build_outputs_v1.py` → `results/outputs_today_v1.csv` (one row per current
member of the point-in-time core AI universe) + `results/outputs_meta_v1.json` (as_of, counts, sources with dates). Offline: local files
only. The product is the one decided in `results/MODEL_DECISION_v1.md` §2: two layers, kept apart.

## How to read it
- **Quantitative layer (validated use).** Which names are in the universe (their own filings use a core AI theme's language, dated),
  listed by **company size** (market cap, largest first, exact ties by symbol): owner decision D-023, 2026-12-17. The universe is the
  measured object: +11.0 pp/yr [7.9, 14.4] vs all liquid US names, positive in 8 of 10 years 2016-25, survivor-only and with keyword sets
  chosen in hindsight (decision §1, §3). The order used to be M-001's older v4/v5 score; M-001 now serves v6.1, and the registered test of
  both versions inside this universe found no proven order (IC 0.108 v6.1 vs 0.029 v4/v5 over 116 monthly cohorts 2016-25, difference
  +0.079 [-0.079, +0.297]; the older order won 2019, 2020, 2024 and 2025: `results/m001_order_2026_12.json`, decision §6). Size is a
  reading order with no claim: the first names are the largest, not the best placed.
- **Context ranks (D-023).** `rank_moonshot_v5` (older v4/v5 score) and `rank_moonshot_live` (the version M-001 serves) are shown as grey
  context columns on the Hub, tooltip "context — neither Moonshot score is proven inside this group (D-023)". Neither moves the order.
- **Judgment layer (information, never a rank).** Constraint, status, deals, backlog, contract recency and the thesis. None of them moves
  the order; none passed the bar (decision §3: Q5 precision best 0.30 vs 0.37). Every judgment column's Hub label says JUDGMENT.
- **Context.** Liquidity, the raw Moonshot scores and the market-cap source: facts, not signals.
- **Hub.** Ranking column `mcap_b` (descending = largest first); screen `in_universe_floored` (members that pass the walk-forward liquidity floor, USD 10M/day and USD 5,
  the population the harness ranks); the first 10 screened names are the 10 largest members, NOT a validated
  basket (card `basket_k` 0). Every vintage is tracked at 252 sessions (`horizon_sessions`), so the Hub's forward reads monitor the universe claim (screen vs
  SPY and the EW US universe) and the order (basket vs screen). Status SHADOW until `docs/VAL_DECISION_v1.md` reports.

## Columns
| column | layer | meaning | source |
|---|---|---|---|
| symbol, name, market, sector | id | Cockpit symbol; name/sector from M-001's file, else the Cockpit universe, else the SEC filer name | growth-model `results/scores_today_v5.csv`, `sp500-dashboard/data/universe.csv` |
| in_universe | quant | True on every row: a current member (open spell in the month of as_of) | `data/theme_universe_core_union_active.parquet` |
| member_since | quant | first month of the name's current merged spell (quarter-end month the rule first held) | same |
| themes | quant | core themes the name is a member of now, `\|`-joined: ai_buildout_core, power, memory, packaging_optics, cooling, capacity, pivot (pivot = HPC/AI-cloud language + bitcoin/mining) | `data/theme_universe_pit.parquet` (US, pit, spells covering the month) |
| rank_in_universe | quant | the order: 1 = largest market cap among members with one (exact ties, e.g. two share classes, broken by symbol); blank when no market cap. Sorting the file by mcap_b (desc) then symbol reproduces it | computed |
| mcap_b, mcap_src | quant (the order) | market cap, USD bn, written to 6 decimals so the Hub's re-sort matches. `tv` = the Cockpit's market cap carried in M-001's v5 score file (fundamentals feed, one source dated as_of; ADR ratios and dual classes handled there); `pit` = `data/mcap_pit_us.parquet` latest trusted row (high/medium confidence, not a 20-F/40-F/6-K filer, no turnover flag, <= 45 days old) only where `tv` is blank; blank = neither (then unranked). Until D-023 `pit` came first | growth-model, lane D-M |
| rank_moonshot_v5 | context (D-023) | rank inside the universe by M-001's older v4/v5 score (`s150_raw`, US rows = v4 model); 1 = highest, ties by symbol | growth-model `results/scores_today_v5.csv` |
| rank_moonshot_live | context (D-023) | rank inside the universe by the score M-001 serves (growth-model `MODEL_CARD.json` outputs.source, column `score`); blank, with the reason in meta `ranking.context_ranks`, when that file is dated other than as_of or cannot be read | growth-model live feed |
| floored | quant | dvol_m >= 10 and price >= USD 5 (the walk-forward floor, `code/wf_theme.py`) and a market cap (every screened name has its order value) | M-001 file |
| in_universe_floored | quant | the Hub screen: in_universe and floored | computed |
| segment_r1 | JUDGMENT | R1 segment (hand-built map) for US names in `research/R1_beneficiaries.csv`; blank = not in R1 | R1 |
| constraint, constraint_id | JUDGMENT | the section-R constraint (`research/R1_supply_chain_map.md` §R, rows 1-15) the name maps to: a ticker named in §R's beneficiaries keeps its segment's row when that row names it, else its first named row; otherwise the segment map below | §R + map below |
| constraint_ids_all | JUDGMENT | every §R row linked to the name (named rows + segment row) | same |
| constraint_basis | JUDGMENT | named in R1 section R / R1 segment map / segment has no section-R constraint / not in R1 map | same |
| constraint_status | JUDGMENT | confirmed / open / refuted / conflict / no data: the constraint's indicators in `data/tightness_indicators.csv` evaluated as of as_of with `code/update_tightness_indicators.py` (`status_asof`, point in time on publication_date). Confirmed = at least half of the indicators with a print confirm and none refutes; no data = no indicator or no print; unmapped names read no data | tightness CSV |
| constraint_detail | JUDGMENT | e.g. `2/3 confirmed, open 1; 2 stale` (stale = print older than its cadence allows) | same |
| deals_verified_n | JUDGMENT | rows in `research/R2_deals.csv` with this supplier ticker, verification VERIFIED-PRIMARY or VERIFIED-PRESS, announced on or before as_of | R2 |
| deals_value_usd_m | JUDGMENT | sum of their stated values (any value kind; blank if none stated) | R2 |
| deals_value_to_mcap | JUDGMENT | deals_value_usd_m ÷ (mcap_b × 1000): all verified deals to date against today's market cap, not at announcement | R2 + mcap |
| deals_last, deals_kinds | JUDGMENT | latest announcement date; the `v:` value kinds (firm, up-to, contingent, intent, equity, ...) | R2 `evidence` |
| rpo_accel | JUDGMENT | change in year-on-year RPO growth vs the prior fiscal quarter (fraction; 0.24 = +24 pp), latest grid date <= as_of | `data/booked_demand_us.parquet` |
| rpo_accel_flag | JUDGMENT | top decile of rpo_accel this month among floored US names with the feature (the H1 decile population); blank = no value | same |
| contract_event_recent | JUDGMENT | days since the name's latest customer/supply/capacity/power contract 8-K (lane D-N `N_days_since_contract`); blank when lane D-N has not built the file or the name has no event | `data/layer_N_us.parquet` |
| thesis | JUDGMENT (+ the size rank and both context ranks) | `<themes> (member since); constraint <constraint>: <status> <n/m>; booked demand: <RPO accel or 'no backlog tag'>; deals: <n verified, value ÷ mcap>; [contract 8-K Nd ago, when <= 365 d;] size rank <r> of <N> (mcap $X)[, below the liquidity floor]; Moonshot ranks (context, unproven in this group): older <a>, live <b>` | all of the above |
| dvol_m | context | USD millions/day (M-001 file) | growth-model |
| score_moonshot_v5, score_moonshot_live | context (D-023) | the raw scores behind the two context ranks, written exactly as M-001 gives them | growth-model |

## Segment → section-R constraint (judgment; R1 §1-§14, `data/tightness_indicators.csv` segment lists)
| §R row | segments |
|---|---|
| 1 firm power + grid interconnection (US) | power-ipp, power-utility, power-engine-btm, power-fuelcell, power-battery, power-btm-services, power-gas-supply, power-nuclear-fuel, power-nuclear-components, power-smr, power-campus, grid-hardware |
| 2 DRAM/HBM supply | memory-hbm, memory-dram, memory-interface, memory-nor, hbm-equipment, substrate-memory |
| 3 gas turbines, transformers, switchgear | power-gasturbine, grid-transformer, grid-switchgear |
| 4 InP lasers (optics) | optics-laser, -substrate, -epi, -module, -cpo, -sipho, -dsp, -fiber, -test; foundry-specialty (silicon photonics) |
| 5 substrates (T-glass/ABF) | substrate-abf, substrate-tglass, substrate-materials, substrate-glass, pcb-materials |
| 6 leading-edge logic + CoWoS | compute-gpu, -asic, -server, -china; foundry-packaging, foundry-china, packaging-osat, wafer-materials, materials-chemicals, equip-wfe, -metrology, -inspection, -photomasks, -subsystems |
| 7 powered DC shells | dc-reit, miner-pivot |
| 8 rack power + cooling | cooling, cooling-power, grid-powerconv |
| 9 nearline storage | memory-nand, storage-hdd, storage-systems, storage-components |
| 10 back-end test + bonding | equip-test, equip-bonding, test-handler, test-consumable, test-services |
| 11 electrical labour/EPC | dc-builder, grid-epc, power-epc |
| 12 copper + cable | materials-copper, grid-cable |
| 13 rare-earth/Ga/Ge cliff | materials-ree |
| 14 financing/credit (demand risk) | neocloud |
| 15 EDA/IP (not binding) | eda-ip, eda-test, compute-ip |
| none | network-switch, network-cable, network-fabric (R1 §5: balanced), materials-gases, materials-water, pcb-server (no 2026 evidence) |

Rows 10, 11, 14 and 15 have no indicator with a print, so their names read `no data`. The map is a judgment call written down; change it
in `SEG2CON` (code) and here together.

## Refresh
`python3 code/build_outputs_v1.py [--top 15]` (seconds; no network) after M-001's nightly scores; then, in the cockpit,
`python3 pipeline/engine_models.py` to persist the vintage. Upstream refreshes: universe (lane D-U, quarter ends), tightness CSV (hand-kept,
append-only), R2 deals, booked demand (lane D-B), layer N (lane D-N). `as_of` = M-001's US score date; judgment inputs are filtered to
as_of where they carry dates.

## Caveats
Survivor-only history (absolute figures are upper bounds); hindsight keyword design; US only; 2025 dominates every fundamental result;
R1 and R2 were assembled in 2026 (not point in time); 54 verified contract events are too few for a ranking signal; layer N is
preliminary while lane D-N runs; 71 members today carry no M-001 score (share classes it dedupes, names outside its scored set).

## Research orders (M024_ORDER)
`M024_ORDER=size` (or unset) builds the published list. `M024_ORDER=v5` (older Moonshot score) or `M024_ORDER=serving` (live Moonshot
score), or `--order v5|serving`, rebuild the same table in that order and write `results/outputs_today_v1_order_<order>.csv` +
`..._meta.json`, never the published files, so a research run cannot change what the Hub shows. meta `ranking` records the order, its
column, the market-cap field and date, both context ranks with their sources and dates, and the registered order test.

