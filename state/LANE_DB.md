# LANE D-B - US booked demand + 8-K event layer (BRIEF s2 H1, s4 layer B) - 2026-10-08 - DONE (no model fitted, no web)
Inputs read-only: growth-model/data/{sec_facts_wide,edgar_8k_events,dataset_deep_v4a}.parquet, growth-model/data/edgar/submissions.zip, sp500-dashboard/data/universe.csv
## Done
- data/booked_demand_us.parquet: 378,956 rows keyed (fdate, symbol) on the dataset_deep_v4a grid 2010-01 -> 2026-10-06; 29 float32 features (RPO family, contract liabilities / deferred revenue, revenue, inventory/AR, capex, issuance, 8-K 1.01/8.01/1.02, staleness); md5 identical across two builds. Meta: data/booked_demand_us_meta.json.
- PIT: facts known filed+1d; latest period end, latest vintage; flows = direct 3M else YTD differences (Q4 = FY - 9M), TTM = FY or YTD + FY - prior YTD; 400-day carry cap; 8-K by acceptance time (ET, 16:00 cutoff). Hand check NVDA FY24 revenue 7,192/13,507/18,120/22,103 and MU FY24 capex 1,796/1,384/2,086/3,120 ($m) in docs/FEATURES_B_us.md and in the unit test.
- 8-K coverage raised from 55% to 98% of grid symbols by reading the local SEC bulk submissions.zip for the 1,207 symbols edgar_8k_events lacks (NVDA, SMCI, VRT, VST, PLTR...); zip equals the parquet on 60 overlap symbols (9,427 filings).
- results/h1_booked_demand_v0.md/.json: verdict, coverage, deciles, theme split, by year, block-bootstrap CIs, Item 1.01 buckets, RPO x momentum.
## Headline (results/h1_booked_demand_v0.md; US cohorts 2018-01..2025-09, floored; excess vs cohort EW)
- rpo_g_yoy has no value: top decile +1.5% (CI -3.9..+6.5), top-bottom +0.6% (CI -7.5..+8.1); inside the top momentum tercile it adds +1.6% (CI -4.8..+8.7).
- rpo_accel is the lead: top decile +7.3% (CI +3.8..+10.7), +4.4% vs all RPO reporters (CI +1.2..+8.2), positive in 7 of 7 years; inside the theme +16.9% vs theme EW (CI +3.4..+31.8) on 4.5 names/month.
- contract_liab_g_yoy top-bottom +6.3% (CI +0.2..+12.4), all from outside the theme; Item 1.01 0-30d vs none +1.3% (CI -1.4..+4.9), inside the theme +6.6% (CI -0.9..+16.7).
- Coverage: RPO 22-23% of floored names (35-37% of theme names) from 2019; contract liabilities ~48%; 8-K 98%.
## Open
- Market-cap scaled features not built: grid log_price is split-adjusted, filed share counts are not -> need TV market-cap history or a split register (blocks H1's value/market-cap test, with lane R2's deals db).
- equity_issuance_12m covers only 2-4% (tag mostly dimensioned); eq_proceeds_12m_to_assets (25-32%) is the usable issuance measure.
- Theme = today's universe.csv industry strings (misses VST, CEG, IREN, NBIS, miners) -> swap in lane R1's PIT membership. Facts/8-K snapshots end 2026-09-04: refresh before scoring live cohorts (8-K features NaN after 2026-09-10).
- Item 1.01 is not filtered by contract type; ~20 cuts reported, so single CIs clear of zero are leads for the lane M walk-forward, not findings.
## Reproduce (cd "~/Trading View/bottleneck-beneficiary-model")
python3 code/build_booked_demand_us.py > state/lane_db_build.log 2>&1   # ~45 s -> data/, docs/FEATURES_B_us.md, state/lane_db_build.done
python3 code/eval_h1_booked_demand_v0.py > state/lane_db_eval.log 2>&1  # ~3 s -> results/h1_booked_demand_v0.{md,json}, state/lane_db_eval.done
python3 -m pytest -q tests/test_booked_demand_us.py                     # 10 passed (synthetic PIT cases + NVDA/MU hand check), no network
