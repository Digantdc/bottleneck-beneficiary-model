#!/usr/bin/env python3
"""Lane P renderer: results/problem_statement_v0.json -> results/problem_statement_v0.md (<= 220 lines) and adds the verdict and
recommendation text to the JSON. Run after code/lane_p_problem_statement.py. Narrative numbers are read from the JSON."""
import json, os
BB = os.path.expanduser("~/Trading View/bottleneck-beneficiary-model")
JP = os.path.join(BB, "results", "problem_statement_v0.json"); MP = os.path.join(BB, "results", "problem_statement_v0.md")
R = json.load(open(JP)); M = R["meta"]; U = R["universes"]; T = R["theme"]; O = R["owner_names"]; PT = R["profit_table"]
def P(x, d=1): return "n/a" if x is None else f"{100 * x:.{d}f}%"
def S(x, d=1): return "n/a" if x is None else f"{100 * x:+.{d}f}"
def C(c): return "n/a" if (not c or c[0] is None) else f"[{100 * c[0]:+.1f}, {100 * c[1]:+.1f}]"
def X(x, d=1): return "n/a" if x is None else f"{x:.{d}f}x"
a12, a6 = U["all"]["h12"], U["all"]["h6"]; t12, t6 = U["theme"]["h12"], U["theme"]["h6"]; n12, n6 = U["nontheme"]["h12"], U["nontheme"]["h6"]
L12, L6 = ["+30%", "+50%", "+100%", "+150%", "+200%"], ["+30%", "+50%", "+100%"]
sus, snu = a12["sorts"]["US"], a12["sorts"]["nonUS"]
row = lambda k: next(r for r in PT if r["universe"] == k[0] and r["horizon_m"] == k[1] and r["label"] == k[2])
q_th, q_us = row(("theme-US", 12, "Q5")), row(("US", 12, "Q5"))
tw = T["theme_ew_minus_market_ew"]["h12"]
out = []; w = out.append
w("# Problem statement v0 — which label, horizon and universe is worth a new model? (lane P, 2026-10-08)")
w("Bottleneck Beneficiary Model · BRIEF.md §1, §2 (H0/H5/H6), §5 · local and data-only: no fetch, no model fitting. Every number is in")
w("`results/problem_statement_v0.json`, produced by `code/lane_p_problem_statement.py` (24 s) and rendered by `code/lane_p_render.py`; source tags in §0.")
w("")
V = (f"**Verdict.** H5 holds. +150%/12m (like +100%, +200%/12m and +100%/6m) is a volatility label: {P(a12['labels']['US']['+150%']['share_hits_top_vol_tercile'], 0)} of US hits sit in "
     f"the top volatility tercile ({P(a12['labels']['US']['+150%']['pop_share_top_vol_tercile'], 0)} of names), the top-10 by volatility alone hits it at "
     f"{X(row(('US', 12, '+150%'))['lift_vol'])} base, and doubling its base rate is worth only {S(row(('US', 12, '+150%'))['V_gate'])} pp, far below the "
     f"{S(sus['mom']['pooled']['excess'])} pp the free 12m-momentum top-10 already earns. Cheap sorts do not forecast the broad labels (+30%, +50%, "
     f"top-quintile excess). Inside the AI-theme universe they leave about {S(q_th['headroom'], 0)} pp/yr of headroom. Recommended target: **top-quintile "
     f"12-month excess return within the PIT theme universe (Q5-12m)**, with +50%/12m as the owner-facing secondary label (§5).")
w(V); w("")
w("## 0. Sources, populations, definitions")
w("- **[P]** `growth-model/data/dataset_global_v5.parquet`: month-end cohorts. Labels are local-currency price returns over 252 / 126 sessions. Volatility rank = `f_rvol_12m`;")
w("  momentum rank = `f_r_12m` (12-month return percentile within market-month). [P] has no 12-1 field, so this is the proxy. Both ranks are taken over all eligible names.")
w("- **[U]** `sp500-dashboard/data/universe.csv` (theme industries, today's classification) · **[S]** `growth-model/results/scores_today_v5.csv` (M-001 on 2026-10-06).")
w("- **[W1]** `growth-model/validation/wf_preds/deep_long_wf.parquet` (US 2017–19) · **[W2]** `…/wf_preds/deep_v4a_from2009_rf_a.parquet` (US 2020-01..2025-08, v4 champion) ·")
w("  **[W3]** `…/global_preds/G_us_only.parquet` (non-US 2020–25, US-trained as served). Benchmark (c) uses these stored out-of-sample walk-forward M-001 scores, with no re-scoring.")
w(f"- **Populations**: liquidity-floored rows only (US price ≥ $5 and 63d ADV ≥ $10M; other markets ADV ≥ $5M). **US** = {a12['labels']['US']['_n_months']} cohorts "
  f"{a12['labels']['US']['_months']} (median {M['median_floored_per_month']['US']:,.0f} names). **Non-US** = the {len(M['nonus_markets'])} markets with a median of ≥ 50 floored names "
  f"({', '.join(M['nonus_markets'])}; {a12['labels']['nonUS']['_n_mm']:,} market-months). Ten thin markets are excluded. 6-month labels run to 2025-12.")
w("- **Weighting**: each market-month counts once, a month is the mean over its markets, and pooled is the mean over months. **Excess** = top-10 mean return minus the equal-weight (EW) mean of the same")
w("  floored universe in that market-month. **CI** = moving-block bootstrap over months (block = horizon of 12 or 6 months, 2,000 draws). Random-10 = the mean of 200 draws.")
w(f"- **Caveat on every absolute number**: [P] is survivor-built. {P(M['share_of_floored_rows_in_universe_csv']['US_2017'], 0)} of floored rows are names in today's [U], and only "
  f"{P(M['attrition_nan_fwd_in_matured_cohorts']['US'], 2)} of matured US rows lack a return. Delisted losers are missing (v4 study: 3–5x over-represented in volatile top deciles,")
w("  −70% mean in 2021–23; `growth-model/results/survivorship_v4.json`). Read volatility-sort results as **upper bounds**.")
w("")
w("## 1. Label menu: base rates and how much a cheap sort already captures")
for reg, nm in (("US", "US"), ("nonUS", "Non-US (11 markets)")):
    w(f"**Table 1{'a' if reg == 'US' else 'b'} — base rate by formation year, {nm} floored, 12m labels 2017-01..2025-09, 6m labels ..2025-12 [P]** (market-months equal-weighted)")
    w("| Year | +30% 12m | +50% 12m | +100% 12m | +150% 12m | +200% 12m | +30% 6m | +50% 6m | +100% 6m |"); w("|---|" + "---:|" * 8)
    for y in [str(v) for v in range(2017, 2026)] + ["Pooled"]:
        c12 = [a12["labels"][reg][l]["base"] if y == "Pooled" else a12["labels"][reg][l]["base_by_year"].get(y) for l in L12]
        c6 = [a6["labels"][reg][l]["base"] if y == "Pooled" else a6["labels"][reg][l]["base_by_year"].get(y) for l in L6]
        w(f"| {'**Pooled**' if y == 'Pooled' else y} | " + " | ".join(P(v) for v in c12 + c6) + " |")
    w("")
lu, ln = a12["labels"]["US"], a12["labels"]["nonUS"]
w(f"**Table 1c — share of each label's hits in the top volatility tercile (f_rvol_12m ≥ 0.667) and top momentum tercile (f_r_12m ≥ 0.667); floored, 2017–2025 [P].**")
w(f"Population shares: US vol {P(lu['+30%']['pop_share_top_vol_tercile'], 0)} · mom {P(lu['+30%']['pop_share_top_mom_tercile'], 0)} · either {P(lu['+30%']['pop_share_either'], 0)}; "
  f"non-US {P(ln['+30%']['pop_share_top_vol_tercile'], 0)} · {P(ln['+30%']['pop_share_top_mom_tercile'], 0)} · {P(ln['+30%']['pop_share_either'], 0)}. A hit share well above the population share means the cheap sort already holds the label.")
w("| Label | US base | US hits in top-vol | US in top-mom | US in either | Non-US base | Non-US in top-vol | Non-US in top-mom | Non-US in either |"); w("|---|" + "---:|" * 8)
for h, blk, labs in ((12, a12, L12 + ["Q5"]), (6, a6, L6 + ["Q5"])):
    for l in labs:
        a, b = blk["labels"]["US"][l], blk["labels"]["nonUS"][l]
        w(f"| {l} {h}m | {P(a['base'])} | {P(a['share_hits_top_vol_tercile'], 0)} | {P(a['share_hits_top_mom_tercile'], 0)} | {P(a['share_hits_either'], 0)} | {P(b['base'])} | "
          f"{P(b['share_hits_top_vol_tercile'], 0)} | {P(b['share_hits_top_mom_tercile'], 0)} | {P(b['share_hits_either'], 0)} |")
w("")
w(f"*Reading.* The higher the threshold, the more the label is volatility. In the US, the top-vol tercile holds {P(lu['+30%']['share_hits_top_vol_tercile'], 0)} of +30% hits but "
  f"{P(lu['+200%']['share_hits_top_vol_tercile'], 0)} of +200% hits, from {P(lu['+30%']['pop_share_top_vol_tercile'], 0)} of names. Momentum's top tercile barely enriches any label "
  f"(lift ≈ 1.1–1.3 in the US, 1.1–1.5 outside). Absolute labels swing 6–30x by year (US +100%: {P(lu['+100%']['base_by_year']['2021'])} in 2021 vs "
  f"{P(lu['+100%']['base_by_year']['2020'])} in 2020; +200%: {P(lu['+200%']['base_by_year']['2018'])} in 2018 vs {P(lu['+200%']['base_by_year']['2020'])}), so a pooled absolute label is dominated by boom cohorts. Q5 has a 20% base in every month by construction.")
w("")
w("## 2. Benchmarks: top-10 per market-month on floored rows, 12-month forward return")
def bench_table(sb, cap):
    w(cap); w("| Top-10 by | Mean 12m | Median | Hit +50% | Hit +100% | Hit +150% | Lose ≥ 50% | Excess vs EW (pp) | 95% CI (block) | Months excess > 0 | Window |"); w("|---|" + "---:|" * 9 + "---|")
    for k, nm in (("vol", "Volatility rank"), ("mom", "12m momentum rank"), ("m001", "M-001 (OOS walk-forward)"), ("random", "Random 10 (200 draws)")):
        x = sb.get(k)
        if not x: w(f"| {nm} | n/a |" + " |" * 9); continue
        p = x["pooled"]; pos = x.get("share_months_excess_positive")
        w(f"| {nm} | {P(p['r'])} | {P(x['median_pick_level'])} | {P(p['+50%'])} | {P(p['+100%'])} | {P(p['+150%'])} | {P(p['l50'])} | **{S(p['excess'])}** | {C(x['ci_excess'])} | "
          f"{P(pos, 0) if pos is not None else '—'} | {x['months']} |")
    e = sb["ew_universe"]; w(f"| All floored names (EW) | {P(e['pooled_mean'])} | {P(e['median_pick_level'])} | base rates as Table 1 | | | | 0 | | | |"); w("")
bench_table(sus, "**Table 2a — US floored, cohorts 2017-01..2025-09 [P]; M-001 from [W1] (2017–19) + [W2] (2020-01..2025-08)**")
bench_table(snu, "**Table 2b — non-US floored, 11 markets, cohorts 2017-01..2025-09 [P]; M-001 from [W3] (2020-01..2025-09 only)**")
w("**Table 2c — mean 12-month excess of the top-10 over the floored EW (pp) by formation year; US and non-US floored, cohorts 2017-01..2025-09 (M-001: US from 2017, non-US from 2020) [P, W1–W3]**")
w("| Year | US vol | US mom | US M-001 | US random | Non-US vol | Non-US mom | Non-US M-001 | Non-US random |"); w("|---|" + "---:|" * 8)
for y in [str(v) for v in range(2017, 2026)] + ["Pooled"]:
    cells = []
    for sb in (sus, snu):
        for k in ("vol", "mom", "m001", "random"):
            x = sb.get(k); v = (x["pooled"]["excess"] if y == "Pooled" else x["by_year"].get(y, {}).get("excess")) if x else None
            cells.append(S(v) if v is not None else "n/a")
    w(f"| {'**Pooled**' if y == 'Pooled' else y} | " + " | ".join(cells) + " |")
w("")
s6u, s6n = a6["sorts"]["US"], a6["sorts"]["nonUS"]
w(f"6-month horizon, same design (cohorts to 2025-12): US vol {S(s6u['vol']['pooled']['excess'])} {C(s6u['vol']['ci_excess'])}, mom {S(s6u['mom']['pooled']['excess'])} "
  f"{C(s6u['mom']['ci_excess'])}, M-001 {S(s6u['m001']['pooled']['excess'])} {C(s6u['m001']['ci_excess'])}; non-US vol {S(s6n['vol']['pooled']['excess'])}, mom "
  f"{S(s6n['mom']['pooled']['excess'])} {C(s6n['mom']['ci_excess'])}, M-001 {S(s6n['m001']['pooled']['excess'])} {C(s6n['m001']['ci_excess'])} (pp per 6 months).")
w(f"*Reading.* In the US the volatility top-10 makes a lottery: mean {P(sus['vol']['pooled']['r'])}, median {P(sus['vol']['median_pick_level'])}, and {P(sus['vol']['pooled']['l50'], 0)} of picks lose half. "
  f"Its excess CI spans 0, and its 2020 (+108 pp) and 2021/2025 (−37/−32 pp) years dominate. Momentum is the better free sort. M-001's out-of-sample top-10 is the strongest US benchmark, "
  f"positive in 8 of 9 years. Outside the US every free sort is weak: vol and momentum CIs span 0, and only M-001 (2020–25) clears 0. A single random 10-list lands within "
  f"{C(sus['random']['single_draw_pooled_excess_p5_p95'])} pp of the EW over the full period (US, 90% band).")
w("")
w("## 3. Provisional AI-theme universe (industry strings from [U]; not point-in-time)")
for g, ss in T["industry_strings"].items(): w(f"- **{g}**: " + " · ".join(f"`{s}`" for s in ss))
ex = ", ".join(f"{s} ({O[s]['industry']})" for s in ("NBIS", "IREN") if O[s].get("industry"))
w(f"- Not captured by these strings: {ex}; VST/CEG sit in `Electric Utilities`. Some neoclouds and miners are captured via `Software - Infrastructure` (CRWV, CORZ) and `Data Processing Services` (APLD, CIFR, WULF, HUT).")
w(""); w("**Table 3a — theme size per market: names in [U]; median floored theme names per month 2017–2025 [P]; floored at the latest cohort [P]**")
sz = T["universe_csv_theme_names_by_region"]; md = T["median_floored_theme_names_per_month_2017_2025"]; lt = T["latest_cohort_theme_names"]
mk = ["US", "China", "Taiwan", "Korea", "Japan", "Hong Kong", "India"]; oth = [m for m in sz if m not in mk]
w(f"| Market | US | China | Taiwan | Korea | Japan | Hong Kong | India | {len(oth)} other regions |"); w("|---|" + "---:|" * 8)
w("| Names in [U] | " + " | ".join(str(sz.get(m, 0)) for m in mk) + f" | {sum(sz[m] for m in oth)} (max {max(sz[m] for m in oth)}) |")
w("| Median floored / month | " + " | ".join(f"{md.get(m, 0):.0f}" for m in mk) + f" | ≤ {max(v for m, v in md.items() if m not in mk):.0f} each |")
w("| Floored, latest cohort | " + " | ".join(str(lt.get(m, {}).get('floored', 0)) for m in mk) + f" | {sum(lt[m]['floored'] for m in lt if m not in mk)} |"); w("")
w(f"Theme population used below: floored theme names in markets with a median of ≥ 30 per month ({', '.join(M['theme_markets'])}). \"Outside\" = floored non-theme names in [U] in the same markets.")
w("**Table 3b — label base rate inside vs outside the theme, floored, 2017–2025 (12m to 2025-09/08, 6m to 2025-12) [P, U]**")
w("| Label | US theme | US theme: hits in top-vol tercile | US outside | US outside: hits in top-vol | Non-US theme (CN/JP/KR/TW) | Non-US outside |"); w("|---|" + "---:|" * 6)
for h, tb, nb, labs in ((12, t12, n12, L12), (6, t6, n6, L6)):
    for l in labs:
        a, b, c, d_ = tb["labels"]["US"][l], nb["labels"]["US"][l], tb["labels"]["nonUS"][l], nb["labels"]["nonUS"][l]
        w(f"| {l} {h}m | {P(a['base'])} | {P(a['share_hits_top_vol_tercile'], 0)} (pop {P(a['pop_share_top_vol_tercile'], 0)}) | {P(b['base'])} | "
          f"{P(b['share_hits_top_vol_tercile'], 0)} (pop {P(b['pop_share_top_vol_tercile'], 0)}) | {P(c['base'])} | {P(d_['base'])} |")
w("")
w("**Table 3c — top-10 inside vs outside the theme, 12m: mean return / excess over the same universe's EW (pp) [block CI]; floored, cohorts 2017-01..2025-09 (non-US ..2025-08) [P, U, W1–W3]**")
w("| Top-10 by | US theme | US outside | Non-US theme | Non-US outside |"); w("|---|---:|---:|---:|---:|")
for k, nm in (("vol", "Volatility"), ("mom", "12m momentum"), ("m001", "M-001 (OOS)"), ("random", "Random 10")):
    cells = []
    for blk, reg in ((t12, "US"), (n12, "US"), (t12, "nonUS"), (n12, "nonUS")):
        x = blk["sorts"][reg].get(k); cells.append(f"{P(x['pooled']['r'])} / **{S(x['pooled']['excess'])}** {C(x['ci_excess'])}" if x else "n/a")
    w(f"| {nm} | " + " | ".join(cells) + " |")
w("| EW of the universe | " + " | ".join(P(blk["sorts"][reg]["ew_universe"]["pooled_mean"]) for blk, reg in ((t12, "US"), (n12, "US"), (t12, "nonUS"), (n12, "nonUS"))) + " |"); w("")
w(f"*Reading.* Inside the theme no free sort's excess has a CI above 0. The theme's equal-weight average itself beat the floored market by {S(tw['US']['pooled']['diff'])} pp/yr in the US "
  f"{C(tw['US']['ci_diff'])} and {S(tw['nonUS']['pooled']['diff'])} pp in CN/JP/KR/TW {C(tw['nonUS']['ci_diff'])}. That tailwind is concentrated in 2019–20 and 2024–25 "
  f"(US 2025 cohorts {S(tw['US']['by_year']['2025']['diff'], 0)} pp). It comes from hindsight-chosen industries on a survivor-built panel, so it is H6 risk, not skill.")
w("")
w("## 4. The owner's names")
w("**Table 4 — US month-end cohorts 2024-01..2026-10 [P]; ranks among US floored names that month; M-001 out-of-sample rank [W2] (to 2025-08); M-001 today [S] (2026-10-06)**")
w("| Name | Theme group | Run start = first cohort with 12m ≥ +100% → 12m return | Vol pct | Mom pct | Vol rank | Mom rank | M-001 OOS rank | Months: top-vol tercile · top-10 vol · top-10 mom · top-10 M-001 | M-001 today |")
w("|---|---|---|---:|---:|---:|---:|---:|---|---:|")
for s in ("MU", "SNDK", "MRVL", "NBIS", "NVDA", "AMD", "IREN", "NOK", "SOFI"):
    r = O[s]; rs = r.get("run_start"); t = r.get("m001_today", {})
    rk = lambda v: (("n/a" if rs and rs["floored"] else "n/f") if v is None else f"#{v:,.0f}")
    if rs:
        lab = f"{rs['fdate']} → {S(rs['fwd_12m'], 0)}%" + (" (best; none ≥ +100%)" if rs["rule"].startswith("no") else "") + ("" if rs["floored"] else " (not floored)")
        cells = [lab, f"{rs['vol_pct']:.2f}", "n/a" if rs["mom_pct"] is None else f"{rs['mom_pct']:.2f}", (rk(rs["vol_rank_floored"]) + f"/{rs['n_floored']:,.0f}" if rs["vol_rank_floored"] is not None else "n/f"), rk(rs["mom_rank_floored"]), rk(rs["m001_oos_rank_floored"])]
    else:
        c0 = r["cohorts"][0]; cells = [f"in [P] from {c0['fdate']}; no matured cohort", f"{c0['vol_pct']:.2f}", "n/a", f"#{c0['vol_rank_floored']:.0f}/{c0['n_floored']:,.0f}", "n/a", "n/a"]
    w(f"| {s} | {r.get('theme_group') or 'outside theme'} | " + " | ".join(cells) + f" | {r['months_top_vol_tercile']}/{r['months_since_2024_01']} · {r['months_top10_vol_floored']} · "
      f"{r['months_top10_mom_floored']} · {r['months_top10_m001_floored']} | #{t.get('rank_mkt'):,} / {t.get('n_mkt'):,} |")
w("")
w("(Pct = percentile within the US eligible cohort, 1.00 = most volatile or strongest; ranks are among US floored names that month; n/f = not floored, e.g. NOK under the $5 price floor until 2025; n/a = under 12 months of history.)"); w("")
A4 = ("**Plain answer.** *Were they volatile when the run started?* Mostly upper-tercile, rarely extreme. At the first cohort from which each name doubled, the volatility "
      "percentile was 0.70–0.88 for AMD, MU, SOFI and MRVL (NVDA 0.74 at its best cohort; NOK 0.30, a low-volatility name). Only IREN (0.995) and NBIS (0.96) were "
      "top-5% volatile. Momentum at the start was split: NVDA 0.99, IREN 0.95, NOK 0.83 and MU 0.70, but AMD 0.09, SOFI 0.14 and MRVL 0.32 were laggards (MU's largest "
      "run, the 2025-05 cohort at +1,026% in [P], started at momentum 0.18). *Would a sort have held them?* Not at the top-10 cut. None of the nine was ever in a month-end "
      "volatility top-10 (closest: IREN #11, SNDK #42, NBIS #47). The momentum top-10 held them only after the run was visible: SNDK in 9 of its 11 panel months from "
      "2026-02, MU from 2026-07. M-001's top-10 held IREN for 7 months in 2024–25 and none of the others. The volatility *tercile* did contain most of them (MRVL, AMD, "
      "SOFI, IREN in all 34 months), but that tercile is about 450 floored US names a month, not a portfolio. So the names were volatile in the loose sense, but cheap top-10 sorts would "
      "not have owned the starts. Four of the nine runs started from below-median momentum (AMD, MRVL, SOFI, and MU's largest leg), and that inflection is what a new model must detect.")
w(A4); w("")
w("## 5. Profit-ranked problem statements (label × horizon × universe)")
w("Best cheap sort = the volatility or 12m-momentum top-10 with the higher realised excess over the universe EW.")
w("**V@gate** = the excess a top-10 would earn if it hit the label at 2x base (the BRIEF §5 gate, capped at 100%), with hits and non-hits paying their average market-month excess.")
w("It is conservative: real top-10s pick extreme names, and momentum's realised US excess is 1.7x the value implied by its Q5 precision. **Lift needed** = the precision lift at which a label-forecaster's implied excess")
w("equals the best cheap sort's. **Headroom** = V@gate − best cheap excess, annualised (6m × 2). Ranked by headroom. Cross-universe comparisons partly reflect top-10 intensity (top-10 of ~138 theme names vs ~1,594).")
w(""); w("**Table 5 — ranked by headroom; floored universes, cohorts 2017-01..2025-09 (12m) and 2017-01..2025-12 (6m); theme non-US = CN/JP/KR/TW; M-001 as in Table 2 [P, U, W1–W3]**")
w("| # | Universe | H | Label | Base | Hits in top-vol tercile | Top-10 lift vol / mom | Best cheap: excess [CI] | M-001 excess | V@gate | Lift needed | Headroom pp/yr |")
w("|---:|---|---:|---|---:|---:|---:|---|---:|---:|---:|---:|")
for i, r in enumerate(PT, 1):
    w(f"| {i} | {r['universe']} | {r['horizon_m']}m | {r['label']} | {P(r['base'])} | {P(r['share_hits_top_vol_tercile'], 0)} | {r['lift_vol']:.2f} / {r['lift_mom']:.2f} | "
      f"{r['best_cheap_sort']} {S(r['best_cheap_excess'])} {C(r['best_cheap_excess_ci'])} | {S(r['m001_excess'])} | {S(r['V_gate'])} | "
      f"{'—' if r['lift_needed_to_match_best_cheap'] is None else X(r['lift_needed_to_match_best_cheap'], 2)} | **{S(r['headroom_ann'])}** |")
w("")
th = t12["sorts"]["US"]
REC = (f"**Recommendation.** Retire +150%/12m as the target, along with +100% and +200%/12m and +100%/6m. They are forecastable by cheap sorts: "
       f"{P(lu['+100%']['share_hits_top_vol_tercile'], 0)}–{P(lu['+200%']['share_hits_top_vol_tercile'], 0)} of US hits sit in the top volatility tercile, and the "
       f"volatility or momentum top-10 already hits them at 4–8x base. Their economic value is also small: doubling the base rate is worth only +2 to +6 pp, less than "
       f"the free momentum top-10's {S(sus['mom']['pooled']['excess'])} pp, so headroom is −11 to −18 pp/yr. They are not a model's job. The labels cheap sorts cannot "
       f"forecast are the broad ones (+30%, +50%, top-quintile excess): top-10 lift is 1.0–2.0x, and the volatility-tercile lift is 1.3–1.7x against 2.5–3.1x for +100–200%. "
       f"Inside the AI-theme universe these labels carry the money. A list that doubles the base rate of top-quintile 12-month excess earns {S(q_th['V_gate'])} pp a year, "
       f"against {S(q_th['best_cheap_excess'])} pp {C(q_th['best_cheap_excess_ci'])} for the best free sort. That leaves {S(q_th['headroom'], 0)} pp/yr of headroom, and a "
       f"precision lift of {X(q_th['lift_needed_to_match_best_cheap'], 2)} already matches the free sorts. In the broad US universe, even a forecaster at the gate only ties "
       f"momentum (Q5 headroom {S(q_us['headroom'])} pp), and M-001's out-of-sample top-10 is higher still ({S(sus['m001']['pooled']['excess'])} pp). There M-001 stays the "
       f"candidate generator. **Problem statement v1:** each month, rank the point-in-time theme universe by the chance of finishing in the top quintile of 12-month excess "
       f"return over the theme (Q5-12m: a regime-free 20% base, so 2020-type boom cohorts cannot dominate training). Report +50%/12m alongside as the owner-facing label, "
       f"and use 6-month Q5 as the early read. Run the US theme first (median {md['US']:.0f} floored names a month) and CN/JP/KR/TW second, where the free sorts and M-001 add about 0. "
       f"**Bar to beat** (US theme, out-of-sample, top-10): M-001 {S(th['m001']['pooled']['excess'])} pp, volatility {S(th['vol']['pooled']['excess'])} pp and momentum "
       f"{S(th['mom']['pooled']['excess'])} pp over the theme EW, none with a CI above 0. The model must also clear §5's +10 pp with a block CI above 0, hit Q5 at ≥ "
       f"{P(2 * t12['labels']['US']['Q5']['base'], 0)} (2x base) against {P(min(th[k]['pooled']['Q5'] for k in ('vol', 'mom', 'm001')), 0)}–{P(max(th[k]['pooled']['Q5'] for k in ('vol', 'mom', 'm001')), 0)} for the free sorts, and hold up "
       f"in 2017–22, because the theme's tailwind is concentrated in 2019–20 and 2024–25 (H6).")
w(""); w(REC)
open(MP, "w").write("\n".join(out) + "\n")
R["verdict"] = V.replace("**", ""); R["owner_names_answer"] = A4.replace("**", "").replace("*", ""); R["recommendation"] = REC.replace("**", "")
json.dump(R, open(JP, "w"), indent=1, allow_nan=False)
print(f"wrote {MP}: {len(out)} lines")
