#!/usr/bin/env python3
"""V1 test 1 - universe-selection claim: PIT ACTIVE core AI universe EW 12m forward return minus all floored US names,
formation months 2016-01..2025-09 (developer: +11.0 pp/yr [7.9, 14.4], 8 of 10 years positive; 2017 -1.2, 2021 -3.4, 2025 +59.8).
Stresses: (a) cap-weighted (data/mcap_pit_us.parquet); (b) ex-2025 / ex-2020 / leave-one-year-out; (c) placebo keyword universes
(reusable non-AI FTS themes) + GICS-sector-matched null; (d) earlier-cycle universes 5g/ev/solar_2019 in their own window.
Writes validation/v1/out/t1_universe.json."""
import numpy as np, pandas as pd
from common import (ROOT, load_px, expand_spells, quarterly_flags_to_months, summarize, dump, boot_block,
                    annual_cohort_test, CLAIM_START, CLAIM_END, CORE_THEMES)

px = load_px(extra=["sector"])
win = (px.m >= CLAIM_START) & (px.m <= CLAIM_END) & px.fwd_ret.notna()
P = px[win].copy()
MK = P[P.floored]
mkt_ew = MK.groupby("m").fwd_ret.mean()
res = {"population": "US panel growth-model dataset_deep_v4a (survivor-only, today's listings); floored = exp(log_dv)>=1e7 & price>=5",
       "window": f"formation months {CLAIM_START}..{CLAIM_END} (12m fwd_ret matured)",
       "market_floored_names_per_month_median": int(MK.groupby("m").size().median())}

# ---- universe membership: developer's file, plus two independent rebuilds -------------------------------------------
act = pd.read_parquet(f"{ROOT}/data/theme_universe_core_union_active.parquet")
U = expand_spells(act[["symbol", "entry_month", "exit_month"]])
tu = pd.read_parquet(f"{ROOT}/data/theme_universe_pit.parquet")
fts = tu[(tu.source == "fts") & (tu.pit) & (tu.market == "US")]
U2 = expand_spells(fts[fts.theme.isin(CORE_THEMES)][["symbol", "entry_month", "exit_month"]])   # union of core-theme spells
q = pd.read_parquet(f"{ROOT}/data/theme_evidence_quarterly.parquet")
U3 = quarterly_flags_to_months(q, CORE_THEMES)                                                    # from quarterly member flags
def setof(d): return set(zip(d.symbol, d.m))
s1, s2, s3 = setof(U), setof(U2), setof(U3)
res["membership_rebuild"] = {"file_member_months": len(s1), "rebuild_from_spells": len(s2), "rebuild_from_quarterly_flags": len(s3),
                             "file_minus_spells": len(s1 - s2), "spells_minus_file": len(s2 - s1), "file_minus_flags": len(s1 - s3), "flags_minus_file": len(s3 - s1)}

def univ_series(members, frame=P, floored_only=True, bench=None, weight=None):
    d = frame.merge(members[["symbol", "m"]].drop_duplicates(), on=["symbol", "m"], how="inner")
    if floored_only: d = d[d.floored]
    if weight is None: u = d.groupby("m").fwd_ret.mean()
    else:
        d = d[d[weight].notna() & (d[weight] > 0)]
        u = d.groupby("m").apply(lambda g: np.average(g.fwd_ret, weights=g[weight]), include_groups=False)
    b = mkt_ew if bench is None else bench
    n = d.groupby("m").size()
    return (u - b).dropna(), u, n

D, Uew, Un = univ_series(U)
res["claim_replication"] = summarize(D, "active core AI universe (floored members) EW minus floored market EW")
res["claim_replication"]["members_floored_per_month_median_by_year"] = {int(y): int(v) for y, v in Un.groupby([p.year for p in Un.index]).median().items()}
res["claim_replication"]["annual_nonoverlap"] = annual_cohort_test(D)
Dall, _, _ = univ_series(U, floored_only=False)
res["claim_variant_unfloored_members"] = summarize(Dall, "all members (incl. below floor) EW minus floored market EW")
# universe vs NON-members (market minus the universe itself)
nonmem = MK.merge(U.assign(_u=1), on=["symbol", "m"], how="left"); nonmem = nonmem[nonmem._u.isna()]
D_nm = (Uew - nonmem.groupby("m").fwd_ret.mean()).dropna()
res["claim_variant_vs_nonmembers"] = summarize(D_nm, "floored members EW minus floored NON-members EW")

# ---- (a) cap-weighted -------------------------------------------------------------------------------------------------
mc = pd.read_parquet(f"{ROOT}/data/mcap_pit_us.parquet", columns=["fdate", "symbol", "mcap_pit_usd", "confidence", "foreign_form"])
mc["m"] = mc.fdate.dt.to_period("M")
mc["trusted"] = mc.confidence.isin(["high", "medium"]) & ~mc.foreign_form.fillna(False).astype(bool)
PC = P.merge(mc[["symbol", "m", "mcap_pit_usd", "trusted"]], on=["symbol", "m"], how="left")
PC["w_trusted"] = PC.mcap_pit_usd.where(PC.trusted.fillna(False).astype(bool))
PC["w_all"] = PC.mcap_pit_usd
cw = {}
for wcol, lab in (("w_trusted", "trusted caps (confidence high|medium, not foreign_form)"), ("w_all", "all positive caps")):
    MKc = PC[PC.floored & PC[wcol].notna() & (PC[wcol] > 0)]
    mkt_cw = MKc.groupby("m").apply(lambda g: np.average(g.fwd_ret, weights=g[wcol]), include_groups=False)
    Dc, Ucw, Ucn = univ_series(U, frame=PC, bench=mkt_cw, weight=wcol)
    r = summarize(Dc, f"CW universe minus CW market, {lab}")
    r["cap_coverage_floored_rows"] = round(float(PC[PC.floored][wcol].notna().mean()), 3)
    mem = PC.merge(U, on=["symbol", "m"])
    mem = mem[mem.floored & mem[wcol].notna()]
    mem["wshare"] = mem[wcol] / mem.groupby("m")[wcol].transform("sum")
    top5 = mem.sort_values("wshare", ascending=False).groupby("m").head(5).groupby("m").wshare.sum()
    r["universe_top5_weight_share_median"] = round(float(top5.median()), 3)
    # contribution of the largest names to CW universe return (pooled)
    mem["contrib"] = mem.wshare * mem.fwd_ret
    cont = mem.groupby("symbol").contrib.sum() / mem.m.nunique()
    r["top_contributors_pp_per_month_avg"] = {k: round(float(v) * 100, 2) for k, v in cont.sort_values(ascending=False).head(6).items()}
    # EW-market comparison for the CW universe (mixed)
    r["cw_universe_minus_ew_market_pp"] = round(float((Ucw - mkt_ew).dropna().mean()) * 100, 2)
    r["cw_market_minus_ew_market_pp"] = round(float((mkt_cw - mkt_ew).dropna().mean()) * 100, 2)
    # CW without NVDA
    Dx, _, _ = univ_series(U[U.symbol != "NVDA"], frame=PC, bench=mkt_cw, weight=wcol)
    r["ex_NVDA_pooled_pp"] = round(float(Dx.mean()) * 100, 2)
    r["ex_NVDA_ci_block12_pp"] = [round(c * 100, 2) for c in boot_block(Dx.values)]
    for lab2, keep in (("ex2025", lambda y: y != 2025), ("only_2016_2022", lambda y: y <= 2022)):
        s2 = Dc[[keep(p.year) for p in Dc.index]]
        r[lab2] = {"n_months": int(len(s2)), "pooled_pp": round(float(s2.mean()) * 100, 2), "ci_block12_pp": [round(c * 100, 2) for c in boot_block(s2.values)]}
    cw[wcol] = r
res["a_cap_weighted"] = cw

# ---- (b) excluding years --------------------------------------------------------------------------------------------
def sub(series, keep):
    s = series[[keep(p.year) for p in series.index]]
    r = {"n_months": int(len(s)), "pooled_pp": round(float(s.mean()) * 100, 2), "ci_block12_pp": [round(c * 100, 2) for c in boot_block(s.values)]}
    return r
res["b_exclusions"] = {"ex2025": sub(D, lambda y: y != 2025), "ex2020": sub(D, lambda y: y != 2020), "ex2020_2025": sub(D, lambda y: y not in (2020, 2025)),
                       "ex2024_2025": sub(D, lambda y: y < 2024), "only_2016_2022": sub(D, lambda y: y <= 2022),
                       "leave_one_year_out_pp": {int(y): round(float(D[[p.year != y for p in D.index]].mean()) * 100, 2) for y in sorted({p.year for p in D.index})}}
yr = pd.Series(D.values, index=[p.year for p in D.index]).groupby(level=0).mean()
res["b_exclusions"]["median_of_year_means_pp"] = round(float(yr.median()) * 100, 2)
res["b_exclusions"]["trimmed_year_mean_drop_best_and_worst_pp"] = round(float(yr.sort_values().iloc[1:-1].mean()) * 100, 2)

# ---- (c) placebo universes + sector-matched null --------------------------------------------------------------------
AI_SET = U[["symbol", "m"]].assign(_ai=1)
def theme_members(th): return expand_spells(fts[fts.theme == th][["symbol", "entry_month", "exit_month"]])
def drop_ai(mm):
    x = mm.merge(AI_SET, on=["symbol", "m"], how="left"); return x[x._ai.isna()][["symbol", "m"]]
def keyword_universe(th, min_n=20):
    mm = theme_members(th)
    Dt, _, nt = univ_series(mm)
    Dx, _, nx = univ_series(drop_ai(mm))
    big = nt[nt >= min_n].index
    ov = mm.merge(P[P.floored][["symbol", "m"]], on=["symbol", "m"]).merge(AI_SET, on=["symbol", "m"], how="left")
    r = {"all_months": summarize(Dt, f"{th} universe EW minus floored market"),
         "months_with_ge20_members": summarize(Dt[Dt.index.isin(big)], f"{th}, months with >= {min_n} floored members"),
         "ex_ai_overlap": summarize(Dx, f"{th} minus AI-core members, EW minus floored market"),
         "ex_ai_overlap_ge20": summarize(Dx[Dx.index.isin(nx[nx >= min_n].index)], f"{th} minus AI-core members, months with >= {min_n} floored members"),
         "ex2025_all_months_pp": round(float(Dt[[p.year != 2025 for p in Dt.index]].mean()) * 100, 2),
         "ai_overlap_share_of_member_months": round(float(ov._ai.notna().mean()), 3),
         "members_floored_median_by_year": {int(y): int(v) for y, v in nt.groupby([p.year for p in nt.index]).median().items()}}
    return r
plac = {"not_measurable": ("'retail stores'+'e-commerce' and 'oil and gas'+'drilling' were never queried: data/edgar_fts_hits.parquet holds only the "
                           "25 queries of docs/THEME_UNIVERSE.md s2 (document ids, no text), so a new keyword set needs new EDGAR full-text requests "
                           "(network) -> Not measurable offline. Substitutes below reuse the non-AI keyword sets already fetched with the same rule.")}
for th in ["supply_constraints_2021", "semi_shortage_2021", "5g_2019", "ev_2019", "solar_2019", "crypto_mining_2017", "memory_pricing_2017"]:
    plac[th] = keyword_universe(th)
# sector-matched null: each floored member vs the floored EW of its GICS sector that month
sec_ew = MK.groupby(["m", "sector"]).fwd_ret.mean().rename("sec_ew").reset_index()
mem = P[P.floored].merge(U, on=["symbol", "m"]).merge(sec_ew, on=["m", "sector"], how="left")
Dsec = (mem.fwd_ret - mem.sec_ew).groupby(mem.m).mean()
r = summarize(Dsec, "active core AI members minus same-GICS-sector floored EW (sector tilt removed)")
r["ex2025"] = sub(Dsec, lambda y: y != 2025); r["only_2016_2022"] = sub(Dsec, lambda y: y <= 2022)
r["member_sector_mix_pct"] = {k: round(float(v) * 100, 1) for k, v in mem.sector.value_counts(normalize=True).head(6).items()}
mkmix = MK.sector.value_counts(normalize=True)
r["market_sector_mix_pct"] = {k: round(float(mkmix.get(k, 0)) * 100, 1) for k in mem.sector.value_counts(normalize=True).head(6).index}
mem2 = mem.merge(mkt_ew.rename("mk"), left_on="m", right_index=True)
mem2["c"] = (mem2.fwd_ret - mem2.mk) / mem2.groupby("m").symbol.transform("size")
r["contribution_by_sector_pp"] = {k: round(float(v) * 100, 2) for k, v in (mem2.groupby("sector").c.sum() / mem2.m.nunique()).sort_values(ascending=False).items()}
plac["sector_matched_null"] = r
it = mem[mem.sector == "Information Technology"]
plac["it_members_vs_it_sector"] = summarize((it.fwd_ret - it.sec_ew).groupby(it.m).mean(), "IT-sector members minus floored IT EW")
res["c_placebo"] = plac

# ---- (d) earlier-cycle universes -------------------------------------------------------------------------------------
cyc = {}
OWN = {"5g_2019": ("2019-01", "2021-12"), "ev_2019": ("2019-01", "2021-12"), "solar_2019": ("2019-01", "2021-12"),
       "semi_shortage_2021": ("2021-01", "2022-12"), "crypto_mining_2017": ("2017-01", "2018-12")}
for th, (a, b) in OWN.items():
    mm = theme_members(th)
    Dt, _, nt = univ_series(mm)
    Dx, _, _ = univ_series(drop_ai(mm))
    a, b = pd.Period(a, "M"), pd.Period(b, "M")
    inw = lambda s: s[(s.index >= a) & (s.index <= b)]
    r = {"own_window": f"{a}..{b}", "own": summarize(inw(Dt), f"{th} own window"), "own_ex_ai_overlap": summarize(inw(Dx), f"{th} own window, AI-core members removed"),
         "full_2016_2025": summarize(Dt, f"{th} 2016-01..2025-09"),
         "members_floored_per_month_median_own": int(inw(nt).median()) if len(nt) else 0}
    post = Dt[Dt.index > b]; pre = Dt[Dt.index < a]
    r["after_window_pp"] = round(float(post.mean()) * 100, 2) if len(post) else None
    r["before_window_pp"] = round(float(pre.mean()) * 100, 2) if len(pre) else None
    cyc[th] = r
own_ai = D[(D.index >= pd.Period("2019-01", "M")) & (D.index <= pd.Period("2021-12", "M"))]
cyc["ai_core_active_same_window_2019_2021"] = summarize(own_ai, "AI core active, 2019-01..2021-12")
res["d_earlier_cycles"] = cyc
p = dump("t1_universe.json", res)
c = res["claim_replication"]
print(f"claim: {c['pooled_pp']} pp iid300 {c['ci_iid300_pp']} block12 {c['ci_block12_pp']} NW t {c['nw_t_lag12']} years+ {c['years_positive']}/{c['n_years']} by year {c['by_year_pp']}")
print("unfloored members:", res["claim_variant_unfloored_members"]["pooled_pp"], res["claim_variant_unfloored_members"]["by_year_pp"])
print("rebuild:", res["membership_rebuild"])
print("CW:", {k: (v["pooled_pp"], v["ci_block12_pp"], v["years_positive"], v["ex_NVDA_pooled_pp"]) for k, v in cw.items()})
print("excl:", {k: v for k, v in res["b_exclusions"].items() if k != "leave_one_year_out_pp"})
print("LOYO:", res["b_exclusions"]["leave_one_year_out_pp"])
print("placebo:", {k: ((v["all_months"]["pooled_pp"], v["months_with_ge20_members"]["pooled_pp"], v["ex_ai_overlap"]["pooled_pp"], v["ex_ai_overlap"]["ci_block12_pp"]) if "all_months" in v else (v["pooled_pp"], v["ci_block12_pp"])) for k, v in plac.items() if isinstance(v, dict)})
print("cycles:", {k: (v["own"]["pooled_pp"], v["own"]["ci_block12_pp"], v["own_ex_ai_overlap"]["pooled_pp"], v["full_2016_2025"]["pooled_pp"], v["after_window_pp"]) for k, v in cyc.items() if "own" in v})
print("wrote", p)
