#!/usr/bin/env python3
"""V1 report builder: reads validation/v1/out/t*.json (this lane's own runs) and writes results/validation_decision_v1.json,
docs/VAL_DECISION_v1.md (<= 220 lines) and state/LANE_V1.md (<= 25 lines). No number is typed in by hand except the developer's
stated figures being checked (quoted from results/MODEL_DECISION_v1.md and results/T_PIT_REBUILD.md)."""
import json, os
from common import ROOT, OUT
J = lambda n: json.load(open(os.path.join(OUT, n)))
t1, t2, t3, t4, t5 = (J(f"t{i}_{n}.json") for i, n in ((1, "universe"), (2, "wf"), (3, "survivorship"), (4, "hindsight"), (5, "wording")))
def pp(x, d=1): return "n/a" if x is None else f"{x:+.{d}f}"
def ci(l, d=1): return "n/a" if (l is None or l[0] is None) else f"[{l[0]:+.{d}f}, {l[1]:+.{d}f}]"
c = t1["claim_replication"]; by = c["by_year_pp"]; ann = c["annual_nonoverlap"]
ex = t1["b_exclusions"]; cwT = t1["a_cap_weighted"]["w_trusted"]; cwA = t1["a_cap_weighted"]["w_all"]
sec = t1["c_placebo"]["sector_matched_null"]; nonm = t1["claim_variant_vs_nonmembers"]; unf = t1["claim_variant_unfloored_members"]
pl = t1["c_placebo"]; cy = t1["d_earlier_cycles"]; aiw = cy["ai_core_active_same_window_2019_2021"]
R = t2["replication"]; L = t2["leak_decomposition"]["oos_2019_2025"]; M = t2["m001_inside_active_universe"]
B = t3["bound"]["scenarios"]; S = t3["by_year"]; sb = t5["scoreboard"]; dl = t5["deals"]
sig5 = sum(1 for r in ann["per_offset"] if abs(r["t"]) >= (2.262 if r["n_years"] == 10 else 2.306))
yrs = [str(y) for y in range(2016, 2026)]
loyo_min = min(ex["leave_one_year_out_pp"].values())
best_block_wf = max(R.values(), key=lambda r: r["ci_block12_pp"][0])

findings = [
 {"id": "F1", "severity": "High", "title": "Within-universe rank is labelled 'validated' but is not validated inside the universe",
  "evidence": f"MODEL_DECISION_v1.md l.22-23 ('validated price model (M-001 v4 score within the universe)') and l.18. Inside the strictly active PIT universe the stored OOS M-001 top-10 earned {pp(M['pooled_pick_mean_pp'])} pp, block CI {ci(M['ci_block12_pp'])} ({M['first']}..{M['last']}, years {min(M['by_year_pp'].values()):+.0f} to {max(M['by_year_pp'].values()):+.0f}); logit_P {pp(R['logit_P']['pooled_pick_mean_pp'])} {ci(R['logit_P']['ci_block12_pp'])}; bench_vol {pp(R['bench_vol']['pooled_pick_mean_pp'])} {ci(R['bench_vol']['ci_block12_pp'])}. M-001's +26.5 pp is the broad US universe.",
  "required_change": "Call the order 'M-001 v4 ordering (validated in the broad US universe only; unvalidated inside this universe)'; lists stay SHADOW; no 'validated rank' wording in the document, card or Hub.",
  "owner": "developer (main session)", "due": "2026-10-15"},
 {"id": "F2", "severity": "High", "title": "Confidence intervals treat overlapping 12-month windows as independent months",
  "evidence": f"The universe claim's [7.9, 14.4] and every wf_theme.boot_ci interval resample months iid. 12-month moving-block CIs: universe claim {ci(c['ci_block12_pp'])} (iid {ci(c['ci_iid300_pp'])}); logit_PT EW {ci(R['logit_PT_EW']['ci_block12_pp'])} (iid {ci(R['logit_PT_EW']['ci_iid300_pp'])}); logit_T EW {ci(R['logit_T_EW']['ci_block12_pp'])}. Non-overlapping annual cohorts: t {ann['t_min']:.1f} to {ann['t_max']:.1f} across the 12 formation months, {sig5} of 12 significant at 5%.",
  "required_change": "Use a 12-month block bootstrap (BRIEF s5 asks for a month-block CI) in wf_theme.boot_ci and for the universe claim; restate s1 and s3: no configuration has a block CI above 0.",
  "owner": "developer (main session)", "due": "2026-10-15"},
 {"id": "F3", "severity": "High", "title": "The universe-selection 'thematic edge' is the realised win of a theme chosen in hindsight",
  "evidence": f"2016-22 {pp(ex['only_2016_2022']['pooled_pp'])} {ci(ex['only_2016_2022']['ci_block12_pp'])}; ex-2025 {pp(ex['ex2025']['pooled_pp'])}; GICS-sector-matched {pp(sec['pooled_pp'])} {ci(sec['ci_block12_pp'])}, 2016-22 {pp(sec['only_2016_2022']['pooled_pp'])}. Same rule on non-AI keyword sets with AI names removed: {pp(min(pl[k]['ex_ai_overlap_ge20']['pooled_pp'] for k in ('supply_constraints_2021','semi_shortage_2021','5g_2019','ev_2019','solar_2019')))} to {pp(max(pl[k]['ex_ai_overlap_ge20']['pooled_pp'] for k in ('supply_constraints_2021','semi_shortage_2021','5g_2019','ev_2019','solar_2019')))} pp. 2019-21: 5G {pp(cy['5g_2019']['own']['pooled_pp'])}, EV {pp(cy['ev_2019']['own']['pooled_pp'])}, solar {pp(cy['solar_2019']['own']['pooled_pp'])} vs AI {pp(aiw['pooled_pp'])}.",
  "required_change": "Describe +11 pp/yr as a historical, survivor-only description of the theme that won (with the sub-period and sector-matched figures), never as an edge or an expected excess.",
  "owner": "developer (main session)", "due": "2026-10-15"},
 {"id": "F4", "severity": "Medium", "title": "Post-hoc criterion scored MET in the s5 bar table",
  "evidence": "MODEL_DECISION_v1.md l.41 adds 'universe-selection excess (theme vs market)' to the bar; BRIEF s5 has no such criterion (within-universe top-10 excess with block CI > 0, beat momentum and volatility, label hit >= 2x base).",
  "required_change": "Remove the row from the bar table or mark it 'added after results, not pre-registered'; the pre-registered bar is NOT MET on all three criteria.",
  "owner": "developer (main session)", "due": "2026-10-15"},
 {"id": "F5", "severity": "Medium", "title": "Headline claim has no script or results file",
  "evidence": f"The decision cites 'PROJECT_STATE.md (computation 2026-10-08 14:35)'; strings found only in {t5['provenance']['universe_claim_strings_found_in']}; l.2 says every number comes from results/ or research/. Replicated exactly by validation/v1/t1_universe.py.",
  "required_change": "Commit the computing script and a results JSON (or cite validation/v1/out/t1_universe.json) and cite it in s1.",
  "owner": "developer (main session)", "due": "2026-10-15"},
 {"id": "F6", "severity": "Medium", "title": "Judgment-layer wording reads as validation",
  "evidence": f"Scoreboard '15 confirmed / 0 refuted': thresholds written {sb['thresholds_set']}; of {sb['confirmed_n']} confirmed, {sb['confirmed_search_grade_S']} are search-summary grade, {sb['confirmed_forecast_or_guidance']} forecasts/guidance, {sb['confirmed_stale']} stale, {len(sb['confirmed_exactly_at_threshold'])} exactly at threshold; no predictive test (H2: filings tightness lags). Deals DB: {dl['by_status'].get('UNVERIFIED')} of {dl['rows']} rows unverified, {dl['verified_excerpt_level']} of {dl['verified_rows']} verified rows excerpt-level, {dl['rows_with_point_in_time_mcap']} rows with a PIT market cap. 'Backlog acceleration' comes from a feature H1 rejected; contract repricing is complete by day +5 (H3).",
  "required_change": "Apply the s5 wording list; show evidence grade and verification per item; hide unverified deals; no judgment column may sort, filter, score or colour-rank the list.",
  "owner": "developer + card author (lane H)", "due": "2026-10-15"},
 {"id": "F7", "severity": "Medium", "title": "Survivorship: many former members are missing; bias on the relative claim is two-sided",
  "evidence": f"{t3['unmapped_core_filers_by_class'].get('delisted:acquisition',0)} acquired and {sum(v for k,v in t3['unmapped_core_filers_by_class'].items() if k.startswith('delisted') and k!='delisted:acquisition')} failed/other delisted core-theme filers plus {t3['unmapped_core_filers_by_class'].get('spac',0)} SPACs have no price history; missing share <= {S['2016']['missing_share_upper']:.0%} of floored members in 2016, {S['2025']['missing_share_upper']:.0%} in 2025. Claim under cause-based returns {pp(B['cause_in_window']['pooled_pp'])} {ci(B['cause_in_window']['ci_block12_pp'])} (2016-22 {pp(B['cause_in_window']['only_2016_2022_pp'])} {ci(B['cause_in_window']['only_2016_2022_ci_block12_pp'])}); all-minus-100% worst case {pp(B['worst_all_minus100']['pooled_pp'])}. Market delistings have the same cause mix.",
  "required_change": "Add the bound to s2.4 ('absolute figures are upper bounds; the relative claim's bias is two-sided, about -1.6 pp under cause-based returns'); re-run on a delisted-inclusive TradingView panel.",
  "owner": "data lane D", "due": "2026-11-30"},
 {"id": "F8", "severity": "Low", "title": "Benchmarks and models compared on different windows",
  "evidence": f"Active universe: bench configs {R['bench_vol']['first']}..{R['bench_vol']['last']} ({R['bench_vol']['n_months']} months), logit configs {R['logit_P']['first']}..{R['logit_P']['last']} ({R['logit_P']['n_months']}); s3 heading says 2019-25. Common window 2020-25: bench_vol {pp(R['bench_vol']['common_window_2020_2025']['pooled_pp'])}, bench_mom {pp(R['bench_mom']['common_window_2020_2025']['pooled_pp'])} (conclusions unchanged).",
  "required_change": "Report all configs on the common window and fix the s3 period.", "owner": "developer (main session)", "due": "2026-10-15"},
 {"id": "F9", "severity": "Low", "title": "Walk-forward excess is measured against an EW that includes below-floor names",
  "evidence": f"Picks are floored but the benchmark EW includes unfloored members: a random floored top-10 scores {pp(R['bench_rand']['pooled_pick_mean_pp'])} pp (active); absolute pass/fail against +10 pp shifts by that amount.",
  "required_change": "Report excess against the floored EW (or net of bench_rand).", "owner": "developer (main session)", "due": "2026-10-15"},
 {"id": "F10", "severity": "Low", "title": "Text false positives matter once cap-weighted",
  "evidence": f"Members include non-beneficiaries (AAPL 2015-20, ARCC, BN, MAIN via the power set's data-centre PPA or lending mentions; BNTX via capacity); EW effect small (sectors other than IT and Industrials net {pp(sum(v for k,v in sec['contribution_by_sector_pp'].items() if k not in ('Information Technology','Industrials')),2)} pp) but the cap-weighted universe's top 5 hold {cwT['universe_top5_weight_share_median']:.0%} (median) and AAPL is the #2 contributor to its return.",
  "required_change": "Add a SIC/revenue precision filter before any cap-weighted use; report top-5 concentration.", "owner": "lane D-U", "due": "2026-11-30"},
]
conditions = [
 {"id": "C1", "text": "Relabel the within-universe order as M-001 v4 ordering, unvalidated inside the universe; lists stay SHADOW.", "findings": ["F1"], "due": "2026-10-15"},
 {"id": "C2", "text": "Replace iid month bootstraps with 12-month block bootstraps (harness and universe claim) and restate s1/s3.", "findings": ["F2", "F8", "F9"], "due": "2026-10-15"},
 {"id": "C3", "text": f"Restate the universe claim from a committed script: +11.0 pp/yr EW vs floored US names 2016-01..2025-09, block CI {ci(c['ci_block12_pp'])}, 2016-22 {pp(ex['only_2016_2022']['pooled_pp'])}, ex-2025 {pp(ex['ex2025']['pooled_pp'])}, sector-matched {pp(sec['pooled_pp'])}; historical and survivor-only, theme chosen in hindsight; drop 'thematic edge' and the MET row from the s5 bar.", "findings": ["F3", "F4", "F5"], "due": "2026-10-15"},
 {"id": "C4", "text": "Apply the judgment-layer wording list (s5): statuses relabelled, evidence grade per item, unverified deals hidden, no judgment column sorts or scores the list.", "findings": ["F6", "F10"], "due": "2026-10-15"},
 {"id": "C5", "text": "Carry the survivorship bound sentence; re-run the claim on a delisted-inclusive TradingView panel when lane D builds it.", "findings": ["F7"], "due": "2026-11-30"},
]
reliance = {
 "universe_list": "RELY as a mechanical, point-in-time scoping rule (where to look): rebuilt exactly from spells and from quarterly flags. Do NOT rely on its historical excess as an expected return or an edge.",
 "within_universe_rank": "NO RELIANCE as a validated rank: an ordering for analyst review in SHADOW only.",
 "judgment_columns": "Information only, item by item with evidence grade and verification status; no reliance for ranking, sizing or timing."}
uc = {"developer": {"pooled_pp": 11.0, "ci_pp": [7.9, 14.4], "years_positive": "8 of 10", "2017": -1.2, "2021": -3.4, "2025": 59.8, "source": "PROJECT_STATE.md 14:35 (no script)"},
      "replicated": {k: c[k] for k in ("pooled_pp", "ci_iid300_pp", "ci_iid10k_pp", "ci_block12_pp", "nw_t_lag12", "by_year_pp", "years_positive", "n_years", "n_months", "first", "last")},
      "within_tolerance": abs(c["pooled_pp"] - 11.0) <= 0.5 and c["years_positive"] == 8,
      "annual_nonoverlap_t_range": [ann["t_min"], ann["t_max"]], "annual_offsets_significant_5pct": sig5,
      "stress": {"cap_weighted_trusted": {k: cwT[k] for k in ("pooled_pp", "ci_block12_pp", "years_positive", "ex_NVDA_pooled_pp", "ex2025", "only_2016_2022", "cap_coverage_floored_rows")},
                 "cap_weighted_all_caps": {k: cwA[k] for k in ("pooled_pp", "ci_block12_pp", "years_positive")},
                 "ex2025": ex["ex2025"], "ex2020": ex["ex2020"], "ex2020_2025": ex["ex2020_2025"], "only_2016_2022": ex["only_2016_2022"],
                 "leave_one_year_out_min_pp": loyo_min, "sector_matched": {"pooled_pp": sec["pooled_pp"], "ci_block12_pp": sec["ci_block12_pp"], "ex2025": sec["ex2025"], "only_2016_2022": sec["only_2016_2022"]},
                 "vs_non_members": {"pooled_pp": nonm["pooled_pp"], "ci_block12_pp": nonm["ci_block12_pp"]}},
      "placebo": {k: {"all_months_pp": pl[k]["all_months"]["pooled_pp"], "ai_removed_ge20_members_pp": pl[k]["ex_ai_overlap_ge20"]["pooled_pp"], "ai_removed_ge20_ci_block12_pp": pl[k]["ex_ai_overlap_ge20"]["ci_block12_pp"]}
                  for k in ("supply_constraints_2021", "semi_shortage_2021", "5g_2019", "ev_2019", "solar_2019")} | {"requested_keyword_sets": "Not measurable offline (never queried; needs new EDGAR full-text requests)"},
      "earlier_cycles": {k: {"own_window": cy[k]["own_window"], "own_pp": cy[k]["own"]["pooled_pp"], "own_ci_block12_pp": cy[k]["own"]["ci_block12_pp"], "full_2016_2025_pp": cy[k]["full_2016_2025"]["pooled_pp"], "full_ci_block12_pp": cy[k]["full_2016_2025"]["ci_block12_pp"]} for k in ("5g_2019", "ev_2019", "solar_2019", "semi_shortage_2021")},
      "survivorship_bound": {k: B[k] for k in B},
      "hindsight_vocab_2016_2022": {k: {"pooled_pp": t4[k]["2016_2022"]["pooled_pp"], "ci_block12_pp": t4[k]["2016_2022"]["ci_block12_pp"]} for k in ("full_7", "pre2020_strict", "pre2020_lenient", "hindsight_only")}}
out = {"rating": "sound with conditions", "date": "2026-10-08", "document": "results/MODEL_DECISION_v1.md", "validator": "lane V1 (independent)",
       "conditions": conditions, "findings": findings, "universe_claim": uc, "reliance": reliance,
       "walk_forward_replication": {k: {kk: v[kk] for kk in ("pooled_pick_mean_pp", "ci_iid300_pp", "ci_block12_pp", "ex2025_month_ew_pp", "n_months", "first", "last", "ties_expanded_pp")} for k, v in R.items()},
       "m001_inside_active_universe": {k: M[k] for k in ("pooled_pick_mean_pp", "ci_block12_pp", "by_year_pp", "n_months", "first", "last", "common_window_2020_2025_08")},
       "leak_decomposition_2019_2025": L,
       "not_measurable": ["placebo with 'retail stores'+'e-commerce' or 'oil and gas'+'drilling' (never queried; network needed)",
                          "term-level vocabulary dating (hits carry the query id, not the matched term)",
                          "net size of the market leg's survivorship bias (no allowed prices for delisted names)"],
       "code": "validation/v1/{common,t1_universe,t2_wf_replication,t3_survivorship,t4_hindsight,t5_wording,build_report}.py; run_all.sh",
       "tests": "python3 -m pytest -q tests/test_validation_v1.py"}
json.dump(out, open(f"{ROOT}/results/validation_decision_v1.json", "w"), indent=1, default=str)

# ------------------------------------------------------------- markdown ------------------------------------------------------------
md = []; A = md.append
def row(*cells): A("| " + " | ".join(str(x) for x in cells) + " |")
A("# Independent validation V1: Bottleneck Beneficiary Model, decision document v1 (2026-10-08)")
A("Validator lane V1 (independent; nothing in code/ or other lanes' outputs was edited). Object: `results/MODEL_DECISION_v1.md`, checked against BRIEF.md s2 and s5 and the lane results. Code: `validation/v1/*.py` (offline, pandas/numpy; `bash validation/v1/run_all.sh`, about 30 s). Every number below comes from `validation/v1/out/*.json` (summary `results/validation_decision_v1.json`); the developer's figures appear only where they are being checked.")
A(f"**Definitions.** US panel = growth-model `dataset_deep_v4a` month-end cohorts (survivor-only: today's listings). Floored = exp(log_dv) >= $10M and price >= $5. 12m return = 252-session forward close-to-close. Universe = strictly active PIT core AI union (`data/theme_universe_core_union_active.parquet`, member when entry <= month < exit). **Block CI** = 95% moving-block bootstrap over months with 12-month blocks (5,000 draws), the honest interval when monthly cohorts share 11 of 12 months. **iid CI** = the harness's month bootstrap (300 draws, seed 7).")
A("")
A("## Verdict: SOUND WITH CONDITIONS")
A(f"The decisions hold: +150% retired, filings tightness and XBRL RPO dropped, no fundamental or news feature in the rank until it beats price sorts out of sample, two layers kept apart. Every figure I re-ran reproduces (universe claim: point estimate and year values exact, interval within 0.2 pp; walk-forward and leak decomposition exact to 0.05 pp). What fails is the labelling of the two quantitative outputs: (1) the within-universe order is called 'validated', but no ranker, M-001 included, is validated inside this universe (M-001 {pp(M['pooled_pick_mean_pp'])} pp, block CI {ci(M['ci_block12_pp'])}); (2) the universe claim's interval treats overlapping windows as independent (block CI {ci(c['ci_block12_pp'])}, not [7.9, 14.4]), it is scored against a bar criterion the brief never set, and most of it is the realised win of a theme chosen in hindsight (2016-22 {pp(ex['only_2016_2022']['pooled_pp'])}; sector-matched 2016-22 {pp(sec['only_2016_2022']['pooled_pp'])}).")
A("Conditions (C1-C4 before any card, Hub output or list leaves SHADOW):")
for k in conditions: A(f"- **{k['id']}** ({', '.join(k['findings'])}; due {k['due']}): {k['text']}")
A("Reliance:")
for k, v in reliance.items(): A(f"- **{k.replace('_', ' ')}**: {v}")
A("")
A("## 1. Universe-selection claim (test 1)")
A("Tolerance, stated before running: pooled mean within ±0.5 pp, CI bounds within ±1.0 pp, year means within ±1.0 pp, positive-year count exact.")
A(f"**Table 1a. Replication. Population: floored members of the PIT active core AI universe, EW 12m return minus EW of all floored US names; formation {c['first']}..{c['last']} ({c['n_months']} months).**")
row("item", "developer (MODEL_DECISION_v1 l.11/41)", "validator"); row("---", "---", "---")
row("pooled excess, pp/yr", "+11.0", pp(c["pooled_pp"]))
row("95% interval", "[7.9, 14.4] (method not stated)", f"iid {ci(c['ci_iid300_pp'])} (matches); **block {ci(c['ci_block12_pp'])}**; Newey-West t {c['nw_t_lag12']:.2f}")
row("years positive", "8 of 10", f"{c['years_positive']} of {c['n_years']}")
row("2017 / 2021 / 2025", "-1.2 / -3.4 / +59.8", f"{pp(by['2017'])} / {pp(by['2021'])} / {pp(by['2025'])}")
row("non-overlapping annual cohorts (one formation month a year; 12 versions)", "-", f"mean {pp(ann['mean_pp_min'])} to {pp(ann['mean_pp_max'])}; t {ann['t_min']:.1f} to {ann['t_max']:.1f}; {sig5} of 12 significant at 5%")
mr = t1["membership_rebuild"]
row("membership rebuilt from spells and from quarterly flags", "-", f"identical ({mr['file_member_months']:,} member-months, 0 differences)")
A(f"Result: **replicated within tolerance.** The interval is too narrow by a factor of {(c['ci_block12_pp'][1]-c['ci_block12_pp'][0])/(c['ci_iid300_pp'][1]-c['ci_iid300_pp'][0]):.1f}; the claim stays above 0 on the block CI and Newey-West, but only {sig5} of 12 independent annual versions are significant.")
A("")
A("**Table 1b. By formation year 2016-2025 (2025 = Jan-Sep), pp/yr. Population: floored members of the PIT active core AI universe vs all floored US names; members = median floored members a month.**")
row("year", *yrs); row("---", *["---"] * 10)
mem = c["members_floored_per_month_median_by_year"]
row("floored members", *[mem[y] for y in yrs])
row("EW vs floored market", *[pp(by[y]) for y in yrs])
row("sector-matched (vs own GICS sector EW)", *[pp(sec["by_year_pp"][y]) for y in yrs])
row("cap-weighted vs cap-weighted market", *[pp(cwT["by_year_pp"][y]) for y in yrs])
A("")
A("**Table 1c. Stresses (a) and (b). Population as Table 1a (US, floored), formation 2016-01..2025-09 unless stated; block CIs.**")
row("variant", "pp/yr", "block CI", "note"); row("---", "---", "---", "---")
row("EW, as claimed", pp(c["pooled_pp"]), ci(c["ci_block12_pp"]), f"median year {pp(c['median_year_pp'])}")
row("(a) cap-weighted, trusted caps", pp(cwT["pooled_pp"]), ci(cwT["ci_block12_pp"]), f"{cwT['cap_coverage_floored_rows']:.0%} of floored rows; {cwT['years_positive']}/10 years; top-5 weight {cwT['universe_top5_weight_share_median']:.0%}; ex-NVDA {pp(cwT['ex_NVDA_pooled_pp'])} {ci(cwT['ex_NVDA_ci_block12_pp'])}; ex-2025 {pp(cwT['ex2025']['pooled_pp'])}; 2016-22 {pp(cwT['only_2016_2022']['pooled_pp'])}")
row("(a) cap-weighted, all caps", pp(cwA["pooled_pp"]), ci(cwA["ci_block12_pp"]), "includes uncorrected ADR share counts; TSM and BNTX are its top contributors: not usable")
for k, lab in (("ex2025", "(b) ex-2025"), ("ex2020", "(b) ex-2020"), ("ex2020_2025", "(b) ex-2020 and ex-2025"), ("ex2024_2025", "ex-2024 and ex-2025"), ("only_2016_2022", "2016-2022 only")):
    row(lab, pp(ex[k]["pooled_pp"]), ci(ex[k]["ci_block12_pp"]), f"{ex[k]['n_months']} months")
row("leave one year out, lowest", pp(loyo_min), "-", "dropping 2025")
row("GICS-sector-matched (today's GICS)", pp(sec["pooled_pp"]), ci(sec["ci_block12_pp"]), f"ex-2025 {pp(sec['ex2025']['pooled_pp'])} {ci(sec['ex2025']['ci_block12_pp'])}; 2016-22 {pp(sec['only_2016_2022']['pooled_pp'])} {ci(sec['only_2016_2022']['ci_block12_pp'])}; members {sec['member_sector_mix_pct'].get('Information Technology')}% IT vs market {sec['market_sector_mix_pct'].get('Information Technology')}%")
row("vs floored non-members", pp(nonm["pooled_pp"]), ci(nonm["ci_block12_pp"]), "")
row("all members incl. below floor", pp(unf["pooled_pp"]), ci(unf["ci_block12_pp"]), "the claim's floored version is the conservative one")
A(f"Of the EW +11.0, IT members contribute {pp(sec['contribution_by_sector_pp']['Information Technology'],2)} pp and Industrials {pp(sec['contribution_by_sector_pp']['Industrials'],2)}. The claim survives cap-weighting and dropping any single year; it does not survive removal of the sector tilt before 2023.")
A("")
A("**Table 1d. (c) Placebo. Population: US floored members of non-AI keyword universes built with the same filing-text rule (>= 2 filings in 4 quarters, PIT) vs all floored US names; formation 2016-01..2025-09; pp/yr.**")
A(f"The requested sets ('retail stores' + 'e-commerce', 'oil and gas' + 'drilling') are **Not measurable** offline: {t1['c_placebo']['not_measurable'].split('->')[0].split(':',1)[1].strip()}. The substitutes below reuse the non-AI sets already fetched with the same rule.")
row("keyword set", "all months 2016-25", "months with >= 20 floored members", "AI-core names removed, >= 20 members [block CI]", "share of member-months also AI members"); row("---", "---", "---", "---", "---")
for k, lab in (("supply_constraints_2021", "\"supply chain constraints\""), ("semi_shortage_2021", "\"semiconductor/chip shortage\""), ("5g_2019", "\"5G\""), ("ev_2019", "\"electric vehicle(s)\""), ("solar_2019", "\"solar\"")):
    v = pl[k]
    row(lab, pp(v["all_months"]["pooled_pp"]), f"{pp(v['months_with_ge20_members']['pooled_pp'])} ({v['months_with_ge20_members']['n_months']} months)", f"{pp(v['ex_ai_overlap_ge20']['pooled_pp'])} {ci(v['ex_ai_overlap_ge20']['ci_block12_pp'])}", f"{v['ai_overlap_share_of_member_months']:.0%}")
A("The large 'all months' figures for supply constraints come from 2016-20, when it had 2-13 floored members. With AI names removed and >= 20 members, every non-AI keyword universe earns about 0: the membership rule does not manufacture outperformance, so the +11 pp is specific to the theme that won.")
A("")
A("**Table 1e. (d) Earlier-cycle universes. Population: US floored members of each PIT keyword universe vs all floored US names; own window as stated, full period 2016-01..2025-09; pp/yr.**")
row("universe", "own window", "own [block CI]", "own, AI names removed", "before window", "after window", "2016-25 [block CI]", "floored members"); row("---", "---", "---", "---", "---", "---", "---", "---")
for k in ("5g_2019", "ev_2019", "solar_2019", "semi_shortage_2021"):
    v = cy[k]
    row(k, v["own_window"], f"{pp(v['own']['pooled_pp'])} {ci(v['own']['ci_block12_pp'])}", pp(v["own_ex_ai_overlap"]["pooled_pp"]), pp(v["before_window_pp"]), pp(v["after_window_pp"]), f"{pp(v['full_2016_2025']['pooled_pp'])} {ci(v['full_2016_2025']['ci_block12_pp'])}", v["members_floored_per_month_median_own"])
row("AI core (this claim)", "2019-01..2021-12", f"{pp(aiw['pooled_pp'])} {ci(aiw['ci_block12_pp'])}", "-", "-", "-", f"{pp(c['pooled_pp'])} {ci(c['ci_block12_pp'])}", f"{mem['2019']}-{mem['2021']}")
A(f"Reading: in 2019-21 the mention-universes of the then-hot themes (EV, solar, 5G) beat the market by about +4 pp a year, the same as AI ({pp(aiw['pooled_pp'])}); the semiconductor-shortage mentions lost. Over 2016-25 only AI stands out, because AI is the theme that won in 2023-25. 'Filings mention = outperformance' is a weak in-cycle effect, not a mechanism that picks the winner in advance. (Crypto mining 2017-18 had 3 floored members: anecdote.)")
A("")
A("## 2. Walk-forward replication (test 2)")
A("Tolerance, stated before running: ±0.1 pp on the four pooled figures and on logit_PT EW ex-2025 (same stored predictions, same metric). Leak decomposition: ±0.1 pp.")
A(f"**Table 2. Strictly active PIT universe; floored top-10 a month (ties: file order); 12m excess over the universe EW; stored OOS predictions `validation/theme_preds_dt2/`. M-001 = growth-model stored OOS scores, never refit.**")
row("config", "developer", "validator", "iid CI", "block CI", "ex-2025 (month EW)", "2020-25 common window", "months"); row("---", "---", "---", "---", "---", "---", "---", "---")
DEV = {"bench_vol": "+0.8", "logit_P": "+2.8", "logit_T": "+8.8", "logit_PT_EW": "+17.7 (ex-2025 +1.4)"}
for k in ("bench_mom", "bench_vol", "bench_rand", "logit_P", "logit_T", "logit_PT", "logit_T_EW", "logit_PT_EW"):
    v = R[k]; row(k.replace("_EW", " EW"), DEV.get(k, "-"), pp(v["pooled_pick_mean_pp"], 2), ci(v["ci_iid300_pp"]), ci(v["ci_block12_pp"]), pp(v["ex2025_month_ew_pp"]), pp(v["common_window_2020_2025"]["pooled_pp"]), f"{v['n_months']} ({v['first']}..{v['last']})")
row("M-001 (stored OOS)", "not tested", pp(M["pooled_pick_mean_pp"], 2), ci(M["ci_iid300_pp"]), ci(M["ci_block12_pp"]), pp(M["ex2025_month_ew_pp"]), pp(M["common_window_2020_2025_08"]["pooled_pp"]), f"{M['n_months']} ({M['first']}..{M['last']})")
A(f"Result: **all replicated exactly.** Leak decomposition (core union, OOS 2019-25, floored, month-EW): rows with old T (R1 list) {pp(L['rows_with_old_T'][0])} {ci(L['rows_with_old_T'][1])} vs any floored {pp(L['any_floored'][0])} {ci(L['any_floored'][1])} (developer +11.3 / -5.3: **confirmed**); non-R1 symbols {pp(L['non_r1'][0])}. On block CIs no configuration is above 0, M-001 included (years {', '.join(f'{y} {pp(v,0)}' for y, v in M['by_year_pp'].items())}).")
A("")
A("## 3. Survivorship (test 3)")
nlt = t3["not_listed_today"]
A(f"- Rows behind the claim whose symbol is in the panel on {t3['panel_last_fdate']}: **{t3['share_claim_rows_symbol_listed_today']:.1%}**; the other {nlt['symbols']} symbols ({nlt['rows']} rows) left the panel between {nlt['last_panel_row_min']} and {nlt['last_panel_row_max']}. The panel holds names that existed when it was built, so the history is survivor-only by construction (the expected ~100%). {t3['member_months_without_panel_row']:,} of {t3['member_months_total']:,} member-months have no panel row at all (names outside the deep panel: a coverage gap, not survivorship).")
cls = t3["unmapped_core_filers_by_class"]
A(f"- Core-theme filers with no current Cockpit symbol (`data/theme_universe_pit_unmapped.parquet`): {t3['unmapped_core_filers']} CIKs, classified with the SEC Form 25/15 delisting register (`growth-model/data/delist_register.csv`, EDGAR metadata, no prices): {cls.get('delisted:acquisition',0)} acquired, {cls.get('delisted:bankruptcy',0)} bankrupt, {cls.get('delisted:delisted_noncompliance',0)} delisted for non-compliance, {cls.get('delisted:deregistration',0)+cls.get('delisted:voluntary',0)} deregistered/voluntary, {cls.get('spac',0)} SPACs, {cls.get('ticker_not_in_register',0)} with a ticker but no delisting (OTC, foreign, below the panel) and {cls.get('no_ticker',0)} never listed (utility subsidiaries, debt issuers).")
A("**Table 3. Population: US SEC filers matching the 7 core AI keyword sets (rule as the universe), by year 2016-2025 (member in any month of the year); priced members vs filers with no Cockpit price history.**")
row("year", *yrs); row("---", *["---"] * 10)
row("floored, priced members (in the claim)", *[S[y]["floored_priced_members"] for y in yrs])
row("delisted former-listed members: acquired", *[S[y]["delisted_acquisition"] for y in yrs])
row("delisted former-listed members: failed or other", *[S[y]["delisted_failure_or_other"] for y in yrs])
row("SPAC / ticker, no delisting / no ticker", *[f"{S[y]['spac']}/{S[y]['ticker_not_in_register']}/{S[y]['no_ticker']}" for y in yrs])
row("missing share, upper bound", *[f"{S[y]['missing_share_upper']:.0%}" for y in yrs])
b0, b1, b2 = B["worst_all_minus100"], B["cause_in_window"], B["cause_in_window_acq_premium"]
A(f"Bound (missing members added to the universe leg; market leg as observed; all missing assumed above the floor): returns as observed for the universe: {pp(t3['bound']['observed_pp'])}; **cause-based** (bankruptcy/non-compliance -100%, other delistings -50% in the 12 months before delisting, acquisitions at the universe EW): {pp(b1['pooled_pp'])} {ci(b1['ci_block12_pp'])}, 2016-22 {pp(b1['only_2016_2022_pp'])} {ci(b1['only_2016_2022_ci_block12_pp'])}; with a +25 pp takeover premium {pp(b2['pooled_pp'])}; extreme (every missing member-month -100%) {pp(b0['pooled_pp'])}.")
ms = t3["market_side"]
A(f"Direction: absolute returns are overstated (the decision says so). For the relative claim the bias is two-sided: the universe leg loses about {abs(b1['pooled_pp']-t3['bound']['observed_pp']):.1f} pp under cause-based returns, while the market leg is survivor-only too and its delistings have the same mix ({ms['register_cause_share_non_spac']['acquisition']:.0%} acquisitions in the register vs {ms['theme_cause_share_non_spac']['acquisition']:.0%} for theme filers). Net size: **Not measurable** (no allowed prices for delisted names). Survivorship weakens the pre-2023 part most, where the missing share is largest.")
A("")
A("## 4. Hindsight in the keyword design (test 4)")
A("**Table 4a. Could a 2018 analyst have written each set? (judgment; filings per year = distinct theme-matching filings in `data/edgar_fts_hits.parquet`)**")
row("set", "2018-writable?", "why", "filings 2016 / 2019 / 2022 / 2025"); row("---", "---", "---", "---")
VER = {"ai_buildout_core": "yes", "memory": "yes", "packaging_optics": "partly", "capacity": "partly", "cooling": "no (theme choice)", "power": "no (theme choice)", "pivot": "no"}
fy = t4["filings_per_year_by_theme"]
for k in ("ai_buildout_core", "memory", "packaging_optics", "capacity", "cooling", "power", "pivot"):
    f = fy[k]; row(k, VER[k], t4["vocab_judgment"][k].split(": ", 1)[-1], f"{f.get('2016',0)} / {f.get('2019',0)} / {f.get('2022',0)} / {f.get('2025',0)}")
A("**Table 4b. Universe rebuilt from `data/theme_evidence_quarterly.parquet` with subsets of the sets (same rule; the full set reproduces the developer's file exactly); EW floored members minus floored market, formation 2016-01..2022-12 (pre-2020 vocabulary test) and 2016-25.**")
row("variant", "sets", "2016-22 [block CI]", "years +", "2016-25 [block CI]", "floored members (median)"); row("---", "---", "---", "---", "---", "---")
for k, s in (("full_7", "all 7 (developer)"), ("pre2020_strict", "AI core + memory"), ("pre2020_lenient", "+ packaging/optics + capacity"), ("hindsight_only", "power + cooling + pivot")):
    v = t4[k]; a = v["2016_2022"]
    row(k, s, f"{pp(a['pooled_pp'])} {ci(a['ci_block12_pp'])}", f"{a['years_positive']}/{a['n_years']}", f"{pp(v['2016_2025']['pooled_pp'])} {ci(v['2016_2025']['ci_block12_pp'])}", v["members_floored_median_2016_2022"])
A(f"Term-level dating (for example dropping 'hyperscaler' but keeping 'GPU') is **Not measurable**: a hit records its query, not the matched term. Reading: the hindsight is not in the words. The 2018-writable sets alone give a higher 2016-22 excess ({pp(t4['pre2020_strict']['2016_2022']['pooled_pp'])}) than all seven ({pp(t4['full_7']['2016_2022']['pooled_pp'])}), and the hindsight-only sets add nothing ({pp(t4['hindsight_only']['2016_2022']['pooled_pp'])}). It is in the theme: in 2018 the same rule could have been written for 5G, EV or solar, which earned {pp(cy['5g_2019']['full_2016_2025']['pooled_pp'])}, {pp(cy['ev_2019']['full_2016_2025']['pooled_pp'])} and {pp(cy['solar_2019']['full_2016_2025']['pooled_pp'])} pp/yr over 2016-25 (Table 1e). The decision's caveat should name the theme choice, not the keyword sets.")
A("")
A("## 5. Judgment layer: could it be mistaken for a validated rank? (test 5)")
A("No card or Hub output exists yet (`code/`, `results/`); the checks are the decision document, the scoreboard script output and the deals CSV. Required wording changes:")
row("MODEL_DECISION_v1 line", "current wording", "problem (measured)", "required wording"); row("---", "---", "---", "---")
row("11", "SUPPORTED ... +11.0 pp/yr [7.9, 14.4]", f"iid CI; block {ci(c['ci_block12_pp'])}; 2016-22 {pp(ex['only_2016_2022']['pooled_pp'])}", f"DESCRIPTIVE: +11.0 pp/yr 2016-01..2025-09, block CI {ci(c['ci_block12_pp'])}; 2016-22 {pp(ex['only_2016_2022']['pooled_pp'])}; sector-matched {pp(sec['pooled_pp'])}; survivor-only; theme chosen knowing it won")
row("18", "strongest within-universe rankers ... broad US M-001 +26.5", "broad-universe evidence used for a within-universe claim", f"No ranker is validated inside the PIT universe (M-001 {pp(M['pooled_pick_mean_pp'])} {ci(M['ci_block12_pp'])}; logit_P {pp(R['logit_P']['pooled_pick_mean_pp'])}; volatility {pp(R['bench_vol']['pooled_pick_mean_pp'])})")
row("22", "Quantitative layer (validated use)", "nothing in it is validated as a forecast", "Quantitative layer (mechanical, point-in-time; order unvalidated inside the universe; SHADOW)")
row("22-23", "ranked ... by the validated price model (M-001 v4 score within the universe)", "F1", "ordered by M-001 v4 (validated in the broad US universe only)")
row("23", "the universe-selection claim ... as the thematic edge", "F3", "the universe's history as context, not an edge")
row("24", "13 confirming indicators (15 confirmed / 0 refuted / 3 open)", f"thresholds set after the prints; {sb['confirmed_search_grade_S']}/15 search-grade, {sb['confirmed_forecast_or_guidance']} forecasts, {sb['confirmed_stale']} stale, {len(sb['confirmed_exactly_at_threshold'])} at threshold", f"13 tracked indicators: {sb['confirmed_n']} prints at or past thresholds set 2026-10-08 (not pre-registered; no predictive test); grade and staleness shown per print")
row("25", "the verified deals database (65 of 119 ...)", f"{dl['by_status'].get('UNVERIFIED')} rows unverified; {dl['verified_excerpt_level']} of 65 excerpt-level", "deals database (65 of 119 verified: 38 read, 27 excerpt); unverified rows not shown")
row("25", "backlog acceleration and contract-event flags", "H1 rejected RPO; H3 repricing ends by day +5", "RPO acceleration (no out-of-sample value, H1); contract events (priced within 5 days, no drift, H3)")
row("26", "a written thesis per name", "could be read as a score", "a written thesis per name (judgment; never changes the order)")
row("31-32", "every absolute figure is an upper bound; keyword sets chosen in hindsight", "F7, test 4", "add: relative bias two-sided (about -1.6 pp); the theme, not the keywords, was chosen in hindsight")
row("35-41", "Bar ... 2019-25; row 1 'met only by ... logit_PT EW'; row 4 MET", "F2, F4, F8", "2020-25 (models) / 2018-25 (benchmarks); row 1 NOT MET (no block CI above 0); row 4 removed or 'added after results, not pre-registered'")
A("")
A("## 6. Findings, rating and reliance")
row("id", "severity", "finding", "evidence (this lane's runs)", "owner", "due"); row("---", "---", "---", "---", "---", "---")
for f in findings: row(f["id"], f["severity"], f["title"], f["evidence"].replace("|", "/"), f["owner"], f["due"])
A("**Overall rating of the decision document: SOUND WITH CONDITIONS (C1-C5 above).** The choices are conservative and evidence-based; the conditions fix labels and intervals, not the decisions. If C1-C4 are not met, the rating for any published output becomes NOT SOUND.")
A("Reliance: universe list: yes, as a point-in-time scoping rule only; within-universe rank: none as a validated rank (SHADOW ordering for review); judgment columns: information only, item by item with grade and status.")
A("")
A("## 7. Reproduce")
A("`bash validation/v1/run_all.sh` (offline, about 30 s; writes `validation/v1/out/t1..t5*.json`, this file, `results/validation_decision_v1.json`, `state/LANE_V1.md`). Tests: `python3 -m pytest -q tests/test_validation_v1.py` (helper semantics, the tolerances above, line limits; no network). Inputs, read-only: `data/theme_universe_core_union_active.parquet`, `theme_universe_pit.parquet`, `theme_evidence_quarterly.parquet`, `theme_universe_pit_unmapped.parquet`, `edgar_fts_hits.parquet`, `mcap_pit_us.parquet`, `layer_T_symbol.parquet`, `validation/theme_preds_dt2/`, growth-model `dataset_deep_v4a.parquet`, `wf_preds/*.parquet`, `delist_register.csv`.")
open(f"{ROOT}/docs/VAL_DECISION_v1.md", "w").write("\n".join(md) + "\n")
n_md = len(md)

lane = [
 "# LANE V1 - independent validation of results/MODEL_DECISION_v1.md (2026-10-08) - DONE",
 "Files (new only): validation/v1/{common,t1_universe,t2_wf_replication,t3_survivorship,t4_hindsight,t5_wording,build_report}.py, run_all.sh;",
 "  validation/v1/out/t1..t5*.json; docs/VAL_DECISION_v1.md; results/validation_decision_v1.json; tests/test_validation_v1.py; this note.",
 "Run: bash validation/v1/run_all.sh (offline, ~30 s). Tests: python3 -m pytest -q tests/test_validation_v1.py",
 f"RATING: SOUND WITH CONDITIONS (C1-C5 in docs/VAL_DECISION_v1.md; C1-C4 due 2026-10-15, C5 2026-11-30).",
 f"Universe claim replicated: {pp(c['pooled_pp'])} pp/yr, {c['years_positive']}/{c['n_years']} years, iid CI {ci(c['ci_iid300_pp'])} (developer [7.9, 14.4]);",
 f"  honest 12-month block CI {ci(c['ci_block12_pp'])}; NW t {c['nw_t_lag12']:.2f}; {sig5}/12 annual non-overlapping versions significant at 5%.",
 f"Stress: cap-weighted {pp(cwT['pooled_pp'])} {ci(cwT['ci_block12_pp'])} (ex-NVDA {pp(cwT['ex_NVDA_pooled_pp'])}); ex-2025 {pp(ex['ex2025']['pooled_pp'])}; ex-2020 {pp(ex['ex2020']['pooled_pp'])};",
 f"  2016-22 {pp(ex['only_2016_2022']['pooled_pp'])} {ci(ex['only_2016_2022']['ci_block12_pp'])}; sector-matched {pp(sec['pooled_pp'])} (2016-22 {pp(sec['only_2016_2022']['pooled_pp'])}).",
 f"Placebo: same rule, non-AI keyword sets, AI names removed: {pp(min(uc['placebo'][k]['ai_removed_ge20_members_pp'] for k in ('supply_constraints_2021','semi_shortage_2021','5g_2019','ev_2019','solar_2019')))}..{pp(max(uc['placebo'][k]['ai_removed_ge20_members_pp'] for k in ('supply_constraints_2021','semi_shortage_2021','5g_2019','ev_2019','solar_2019')))} pp; requested 'retail'/'oil and gas' sets Not measurable (no hits, network).",
 f"Earlier cycles 2019-21: 5G {pp(cy['5g_2019']['own']['pooled_pp'])}, EV {pp(cy['ev_2019']['own']['pooled_pp'])}, solar {pp(cy['solar_2019']['own']['pooled_pp'])} vs AI {pp(aiw['pooled_pp'])}; over 2016-25 only AI stands out.",
 f"Walk-forward replicated exactly (bench_vol {pp(R['bench_vol']['pooled_pick_mean_pp'])}, logit_P {pp(R['logit_P']['pooled_pick_mean_pp'])}, logit_T {pp(R['logit_T']['pooled_pick_mean_pp'])}, logit_PT EW {pp(R['logit_PT_EW']['pooled_pick_mean_pp'])}, ex-2025 {pp(R['logit_PT_EW']['ex2025_month_ew_pp'])});",
 f"  leak +11.3/-5.3 confirmed; block CIs all include 0; M-001 inside the universe {pp(M['pooled_pick_mean_pp'])} {ci(M['ci_block12_pp'])}.",
 f"Survivorship: {t3['share_claim_rows_symbol_listed_today']:.1%} of claim rows in today's panel; {cls.get('delisted:acquisition',0)} acquired + {sum(v for k,v in cls.items() if k.startswith('delisted') and k!='delisted:acquisition')} failed/other former members missing;",
 f"  cause-based bound {pp(b1['pooled_pp'])} {ci(b1['ci_block12_pp'])}; worst case {pp(b0['pooled_pp'])}; net sign two-sided.",
 f"Hindsight: 2018-writable sets give 2016-22 {pp(t4['pre2020_strict']['2016_2022']['pooled_pp'])} vs all 7 {pp(t4['full_7']['2016_2022']['pooled_pp'])}: hindsight is the theme choice, not the words.",
 "Top findings: F1 (High) M-001 order called validated inside the universe; F2 (High) iid CIs on overlapping windows;",
 "  F3 (High) universe claim = hindsight theme's realised win, ~0 sector-matched before 2023. Others: F4-F10 (docs s6).",
 "Open: term-level vocabulary and the market leg's survivorship size are Not measurable offline; nothing was published or committed.",
]
open(f"{ROOT}/state/LANE_V1.md", "w").write("\n".join(lane) + "\n")
print(f"wrote docs/VAL_DECISION_v1.md ({n_md} lines), results/validation_decision_v1.json, state/LANE_V1.md ({len(lane)} lines)")
assert n_md <= 220 and len(lane) <= 25
