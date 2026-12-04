#!/usr/bin/env python3
"""Lane P (Bottleneck Beneficiary Model) - which problem statement is worth solving?  BRIEF.md s1, s2 (H0/H5/H6), s5.
LOCAL, data-only: reads column subsets of existing panels; never fetches data, never fits a model.
  python3 code/lane_p_problem_statement.py   -> results/problem_statement_v0.json      (render: code/lane_p_render.py -> .md)
Sources (cited in the outputs by tag):
  [P]  growth-model/data/dataset_global_v5.parquet - month-end cohorts, 22 markets; labels = local-currency PRICE returns over 252/126
       sessions; f_* = percentile ranks within (market, month) over ALL eligible names (63d median ADV >= $2M, >= 200 bars in 252, US px >= $1)
  [U]  sp500-dashboard/data/universe.csv - industry strings for the provisional AI-theme universe (today's classification: NOT point-in-time)
  [S]  growth-model/results/scores_today_v5.csv - today's M-001 within-market rank
  [W1] growth-model/validation/wf_preds/deep_long_wf.parquet - M-001 v4 recipe, annual walk-forward OOS, US 2017-2019 (trained from 1999)
  [W2] growth-model/validation/wf_preds/deep_v4a_from2009_rf_a.parquet - the v4 production champion's OOS walk-forward, US 2020-01..2025-08
  [W3] growth-model/validation/global_preds/G_us_only.parquet - same recipe trained on US only (= how M-001 is served outside the US), OOS 2020-25
Conventions: floored = US price_usd >= 5 & ADV >= $10M; other markets ADV >= $5M. Every market-month (mm) counts once; a month's value is the
mean over its markets; pooled = mean over months; CI = moving-block bootstrap over months (block = horizon in months, 2,000 draws).
Excess = top-10 mean return minus the equal-weight mean of the same floored universe in the same mm. Picks are drawn from names with a
matured return (the panel is survivor-only at construction; within-panel attrition is reported in meta)."""
import json, os, time
import numpy as np, pandas as pd

T0 = time.time()
def log(m): print(f"[{time.time()-T0:6.1f}s] {m}", flush=True)

TV = os.path.expanduser("~/Trading View")
GM = os.path.join(TV, "growth-model"); BB = os.path.join(TV, "bottleneck-beneficiary-model")
SRC = {"P": os.path.join(GM, "data", "dataset_global_v5.parquet"),
       "U": os.path.join(TV, "sp500-dashboard", "data", "universe.csv"),
       "S": os.path.join(GM, "results", "scores_today_v5.csv"),
       "W1": os.path.join(GM, "validation", "wf_preds", "deep_long_wf.parquet"),
       "W2": os.path.join(GM, "validation", "wf_preds", "deep_v4a_from2009_rf_a.parquet"),
       "W3": os.path.join(GM, "validation", "global_preds", "G_us_only.parquet")}
OUT = os.path.join(BB, "results", "problem_statement_v0.json")
THR = {12: [0.30, 0.50, 1.00, 1.50, 2.00], 6: [0.30, 0.50, 1.00]}
RET = {12: "fwd_ret", 6: "fwd_ret_126"}
MIN_MKT_ALL, MIN_MKT_THEME = 50, 30          # median floored names per month for a market to enter the pooled non-US / theme top-10 cut
TOPT, K, NBOOT, SEED = 0.667, 10, 2000, 7
SORTS = {"vol": "f_rvol_12m", "mom": "f_r_12m", "m001": "m001"}
THEME = {
    "semiconductors": ["Semiconductors"],
    "semi_equipment_materials": ["Semiconductor Equipment & Materials", "Semiconductor Materials & Equipment", "Electronic Production Equipment"],
    "electronic_components": ["Electronic Components", "Electronic Manufacturing Services"],
    "computer_hardware_storage": ["Computer Processing Hardware", "Computer Peripherals", "Computer Hardware", "Technology Hardware, Storage & Peripherals"],
    "communication_equipment": ["Telecommunications Equipment", "Computer Communications", "Communications Equipment", "Communication Equipment"],
    "electrical_equipment": ["Electrical Products", "Electrical Equipment & Parts", "Electrical Components & Equipment", "Heavy Electrical Equipment"],
    "ipp_renewables": ["Alternative Power Generation", "Independent Power Producers & Energy Traders", "Utilities - Independent Power Producers",
                       "Utilities - Renewable", "Solar"],
    "data_centre_reits": ["Data Center REITs"],
    "it_infrastructure_software_hosting": ["Software - Infrastructure", "Systems Software", "Internet Services & Infrastructure", "Data Processing Services"],
}
OWNER = ["MU", "SNDK", "MRVL", "NBIS", "NVDA", "AMD", "IREN", "NOK", "SOFI"]

def rnd(x, k=4):
    if isinstance(x, dict): return {str(a): rnd(b, k) for a, b in x.items()}
    if isinstance(x, (list, tuple)): return [rnd(v, k) for v in x]
    if isinstance(x, (np.integer,)): return int(x)
    if isinstance(x, (np.bool_,)): return bool(x)
    if isinstance(x, (float, np.floating)):
        return None if (np.isnan(x) or np.isinf(x)) else round(float(x), k)
    if isinstance(x, (pd.Timestamp,)): return str(x.date())
    if isinstance(x, pd.Period): return str(x)
    return x

def block_ci(x, L, nb=NBOOT, seed=SEED):
    x = np.asarray(x, dtype="float64"); x = x[~np.isnan(x)]; n = len(x)
    if n < 8: return [None, None]
    L = max(1, min(L, n // 4)); rng = np.random.default_rng(seed); nblk = int(np.ceil(n / L))
    st = rng.integers(0, n - L + 1, size=(nb, nblk))
    idx = (st[:, :, None] + np.arange(L)[None, None, :]).reshape(nb, -1)[:, :n]
    m = x[idx].mean(axis=1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]

def agg_months(mm, cols):
    m = mm.assign(month=mm.fdate.dt.to_period("M"))
    return m.groupby("month")[cols].mean().sort_index()

def summ(s, cols):
    by = s.groupby(s.index.year)[cols].mean()
    return {"pooled": {c: float(s[c].mean()) for c in cols},
            "by_year": {int(y): {c: float(r[c]) for c in cols} for y, r in by.iterrows()},
            "n_months": int(len(s)), "months": f"{s.index.min()}..{s.index.max()}" if len(s) else None}

# ------------------------------------------------------------------ load
cols = ["fdate", "symbol", "market", "fwd_ret", "fwd_ret_126", "log_dv", "price_usd", "f_rvol_12m", "f_r_12m", "rvol_12m", "r_12m"]
d = pd.read_parquet(SRC["P"], columns=cols)
d["fyear"] = d.fdate.dt.year.astype("int16")
dv = np.exp(d.log_dv.astype("float64")).values
d["floored"] = np.where(d.market.values == "US", (d.price_usd.values >= 5) & (dv >= 1e7), dv >= 5e6)
log(f"[P] {len(d):,} rows, {d.market.nunique()} markets, {d.fdate.min().date()}..{d.fdate.max().date()}")
w1 = pd.read_parquet(SRC["W1"], columns=["fd", "symbol", "p"]); w1 = w1[w1.fd >= "2017-01-01"].assign(market="US", src="W1")
w2 = pd.read_parquet(SRC["W2"], columns=["fd", "symbol", "p"]).assign(market="US", src="W2")
w3 = pd.read_parquet(SRC["W3"], columns=["fd", "market", "symbol", "p"]); w3 = w3[w3.market != "US"].assign(src="W3")
W = pd.concat([w1, w2, w3], ignore_index=True).rename(columns={"fd": "fdate", "p": "m001"}).drop_duplicates(["market", "fdate", "symbol"])
d = d.merge(W[["market", "fdate", "symbol", "m001", "src"]], on=["market", "fdate", "symbol"], how="left")
u = pd.read_csv(SRC["U"], usecols=["symbol", "name", "industry", "region"]).drop_duplicates("symbol")
ind2grp = {s: g for g, ss in THEME.items() for s in ss}
u["theme_grp"] = u.industry.map(ind2grp)
missing_strings = [s for s in ind2grp if s not in set(u.industry)]
d = d.merge(u[["symbol", "industry", "theme_grp"]], on="symbol", how="left")
d["in_uni"] = d.symbol.isin(set(u.symbol)); d["theme"] = d.theme_grp.notna()
log(f"merged M-001 OOS preds ({len(W):,}) and [U] ({len(u):,} symbols); theme strings missing from [U]: {missing_strings}")

META = {"sources": SRC, "run": time.strftime("%Y-%m-%d %H:%M"), "pandas": pd.__version__,
        "floors": "US price_usd>=5 & ADV>=$10M; other markets ADV>=$5M (USD, 63d median close x volume) [P]",
        "labels": "local-currency price return over 252 sessions (fwd_ret) / 126 sessions (fwd_ret_126) [P]; Q5 = top quintile of the horizon return within the market-month and universe",
        "vol_rank": "f_rvol_12m (252d realised-vol percentile within market-month, all eligible names) [P]",
        "mom_rank": "f_r_12m (12-month price return percentile within market-month; proxy for 12-1 momentum) [P]",
        "m001": "OOS walk-forward score of the M-001 v4 recipe: [W1] US 2017-2019, [W2] US 2020-01..2025-08, [W3] non-US 2020-2025 (US-trained, as served)",
        "weighting": "each market-month once; month = mean over its markets; pooled = mean over months",
        "ci": f"moving-block bootstrap over months, block = horizon in months, {NBOOT} draws, 2.5-97.5 pct",
        "theme_missing_strings": missing_strings}

# ------------------------------------------------------------------ populations
A = d[d.floored & (d.fyear >= 2017) & (d.fyear <= 2025)].copy()
med_all = A[A.fwd_ret.notna()].groupby(["market", "fdate"]).size().groupby("market").median()
NONUS = sorted([m for m, v in med_all.items() if m != "US" and v >= MIN_MKT_ALL])
med_th = A[A.fwd_ret.notna() & A.theme].groupby(["market", "fdate"]).size().groupby("market").median()
THEME_MKTS = sorted([m for m, v in med_th.items() if v >= MIN_MKT_THEME])
META["nonus_markets"] = NONUS; META["nonus_excluded"] = {m: float(v) for m, v in med_all.items() if m != "US" and v < MIN_MKT_ALL}
META["theme_markets"] = THEME_MKTS; META["median_floored_per_month"] = {m: float(v) for m, v in med_all.items()}
log(f"non-US markets (median floored >= {MIN_MKT_ALL}): {NONUS}; theme markets (>= {MIN_MKT_THEME}): {THEME_MKTS}")
# attrition inside the panel (matured cohorts, floored): NaN 12m return although the cohort matured
mat = d[d.fwd_ret.notna()].groupby("market").fdate.max()
Am = A[A.fdate <= A.market.map(mat)]
att = {"US": float(Am[Am.market == "US"].fwd_ret.isna().mean()), "nonUS": float(Am[Am.market.isin(NONUS)].fwd_ret.isna().mean())}
vp = Am[(Am.market == "US") | Am.market.isin(NONUS)].dropna(subset=["f_rvol_12m"]).sort_values(["market", "fdate", "f_rvol_12m"], ascending=[True, True, False])
vp = vp.groupby(["market", "fdate"], sort=False).head(K)
att["vol_top10_US"] = float(vp[vp.market == "US"].fwd_ret.isna().mean()); att["vol_top10_nonUS"] = float(vp[vp.market != "US"].fwd_ret.isna().mean())
META["attrition_nan_fwd_in_matured_cohorts"] = att
cov = {}
for nm, msk in {"US_2017_2019": (A.market == "US") & (A.fyear <= 2019), "US_2020_2025": (A.market == "US") & (A.fyear >= 2020),
                "nonUS_2020_2025": A.market.isin(NONUS) & (A.fyear >= 2020)}.items():
    q = A[msk & A.fwd_ret.notna()]; cov[nm] = float(q.m001.notna().mean())
META["m001_coverage_of_matured_floored_rows"] = cov
yr_cov = A[(A.market == "US") | A.market.isin(NONUS)].assign(reg=lambda x: np.where(x.market == "US", "US", "nonUS")).groupby(["reg", "fyear"]).in_uni.mean()
META["share_of_floored_rows_in_universe_csv"] = {f"{a}_{b}": float(v) for (a, b), v in yr_cov.items()}
log(f"attrition {att}; M-001 coverage {cov}")

def prep(pop, h):
    p = pop[["market", "fdate", "fyear", "symbol", RET[h], "f_rvol_12m", "f_r_12m", "m001"]].rename(columns={RET[h]: "r"})
    p = p.sort_values(["market", "fdate", "symbol"]).reset_index(drop=True); p["r"] = p.r.astype("float64")
    g = p.groupby(["market", "fdate"], sort=False)
    p["n_mm"] = g.r.transform("size"); p["ew"] = g.r.transform("mean"); p["exc"] = p.r - p.ew; p["w"] = 1.0 / p.n_mm
    p["Q5"] = (g.r.rank(pct=True, method="average") > 0.8).astype("float64")
    p["region"] = np.where(p.market == "US", "US", "nonUS")
    labs = []
    for t in THR[h]:
        c = f"+{int(round(t * 100))}%"; p[c] = (p.r >= t).astype("float64"); labs.append(c)
    labs.append("Q5"); p["l50"] = (p.r <= -0.5).astype("float64")
    p["vtop"] = (p.f_rvol_12m >= TOPT).astype("float64"); p["mtop"] = (p.f_r_12m >= TOPT).astype("float64")
    p["vdec"] = (p.f_rvol_12m >= 0.9).astype("float64"); p["mdec"] = (p.f_r_12m >= 0.9).astype("float64")
    return p, labs

def universe(name, h):
    b = A[A[RET[h]].notna()]
    if name == "all": pop = b[(b.market == "US") | b.market.isin(NONUS)]
    elif name == "theme": pop = b[b.theme & b.market.isin(THEME_MKTS)]
    elif name == "nontheme": pop = b[b.in_uni & ~b.theme & b.market.isin(THEME_MKTS)]
    else: raise ValueError(name)
    return prep(pop, h)

def label_block(p, labs):
    for c in labs: p[c + "_e"] = p[c] * p.exc
    G = p.groupby(["market", "fdate"], sort=False)
    S = G[labs + [c + "_e" for c in labs]].sum(); n = G.size()
    mm = pd.DataFrame(index=S.index)
    for c in labs:
        sh, she = S[c], S[c + "_e"]; b = sh / n
        E1 = she / sh.replace(0, np.nan); E0 = -she / (n - sh).replace(0, np.nan)
        mm[f"b|{c}"] = b; mm[f"V|{c}"] = ((np.minimum(2 * b, 1) - b) * (E1 - E0)).fillna(0.0)
    mm = mm.reset_index(); mm["region"] = np.where(mm.market == "US", "US", "nonUS")
    out = {}
    for R in ("US", "nonUS"):
        sub = mm[mm.region == R]
        if not len(sub): continue
        s = agg_months(sub, [k for k in mm.columns if "|" in k]); q = p[p.region == R]; o = {}
        for c in labs:
            hw = q.w * q[c]; tot = hw.sum(); nw = q.w * (1 - q[c])
            o[c] = {"base": float(s[f"b|{c}"].mean()), "base_by_year": {int(y): float(v) for y, v in s[f"b|{c}"].groupby(s.index.year).mean().items()},
                    "V_gate": float(s[f"V|{c}"].mean()),
                    "share_hits_top_vol_tercile": float((hw * q.vtop).sum() / tot), "share_hits_top_mom_tercile": float((hw * q.mtop).sum() / tot),
                    "share_hits_either": float((hw * np.maximum(q.vtop, q.mtop)).sum() / tot), "share_hits_both": float((hw * q.vtop * q.mtop).sum() / tot),
                    "share_hits_top_vol_decile": float((hw * q.vdec).sum() / tot), "share_hits_top_mom_decile": float((hw * q.mdec).sum() / tot),
                    "pop_share_top_vol_tercile": float((q.w * q.vtop).sum() / q.w.sum()), "pop_share_top_mom_tercile": float((q.w * q.mtop).sum() / q.w.sum()),
                    "pop_share_either": float((q.w * np.maximum(q.vtop, q.mtop)).sum() / q.w.sum()),
                    "E1_mean_excess_hits": float((hw * q.exc).sum() / tot), "E0_mean_excess_nonhits": float((nw * q.exc).sum() / nw.sum()),
                    "row_pooled_base": float(q[c].mean()), "n_rows": int(len(q)), "n_hits": int(q[c].sum())}
        o["_months"] = f"{s.index.min()}..{s.index.max()}"; o["_n_months"] = int(len(s)); o["_n_mm"] = int(len(sub)); o["_n_markets"] = int(sub.market.nunique())
        out[R] = o
    return out

def picks_of(p, col):
    q = p[p[col].notna()]
    if col == "m001":
        g = p.groupby(["market", "fdate"]).m001; cv = (g.count() / g.size()).rename("cv").reset_index()
        q = q.merge(cv, on=["market", "fdate"]); q = q[q.cv >= 0.95]
    q = q.sort_values(["market", "fdate", col, "symbol"], ascending=[True, True, False, True])
    return q.groupby(["market", "fdate"], sort=False).head(K)

def mm_of(picks, labs):
    G = picks.groupby(["market", "fdate"], sort=False)
    mm = G[["r", "l50"] + labs].mean(); mm["n"] = G.size(); mm["ew"] = G.ew.first(); mm["excess"] = mm.r - mm.ew
    mm = mm.reset_index(); mm["region"] = np.where(mm.market == "US", "US", "nonUS"); return mm

def random_mm(p, labs, R, seed=SEED):
    rng = np.random.default_rng(seed); r = p.r.values; Hm = p[labs].values; L5 = p.l50.values
    rows, X, med0 = [], [], []
    for (mk, fd), ix in p.groupby(["market", "fdate"], sort=True).indices.items():
        n = len(ix); kk = min(K, n)
        sel = np.argpartition(rng.random((R, n)), kk - 1, axis=1)[:, :kk] if kk < n else np.tile(np.arange(n), (R, 1))
        rr = r[ix][sel]; m = rr.mean(1); ew = r[ix].mean(); hits = Hm[ix][sel].mean(1)
        rows.append({"market": mk, "fdate": fd, "r": m.mean(), "excess": m.mean() - ew, "l50": L5[ix][sel].mean(), "n": kk, "ew": ew,
                     **{c: hits[:, j].mean() for j, c in enumerate(labs)}})
        X.append(m - ew); med0.append(rr[0])
    mm = pd.DataFrame(rows); mm["region"] = np.where(mm.market == "US", "US", "nonUS")
    return mm, np.vstack(X), med0

def sort_block(p, labs, h, R_draws):
    out = {}; L = h
    allp = {k: picks_of(p, c) for k, c in SORTS.items()}
    mms = {k: mm_of(v, labs) for k, v in allp.items()}
    rmm, X, med0 = random_mm(p, labs, R_draws)
    mms["random"] = rmm
    cols = ["r", "excess", "l50"] + labs
    for R in ("US", "nonUS"):
        o = {}
        ew_mm = p[p.region == R].groupby(["market", "fdate"]).agg(ew=("ew", "first"), med=("r", "median")).reset_index()
        if not len(ew_mm): continue
        s_ew = agg_months(ew_mm, ["ew"])
        o["ew_universe"] = {"pooled_mean": float(s_ew.ew.mean()), "by_year_mean": {int(y): float(v) for y, v in s_ew.ew.groupby(s_ew.index.year).mean().items()},
                            "median_pick_level": float(p[p.region == R].r.median())}
        for k, mm in mms.items():
            sub = mm[mm.region == R]
            if not len(sub): o[k] = None; continue
            s = agg_months(sub, cols); res = summ(s, cols); res["ci_excess"] = block_ci(s.excess.values, L)
            res["ci_excess_iid_months"] = block_ci(s.excess.values, 1)
            if k == "random":
                msk = (rmm.region == R).values; Xr = pd.DataFrame(X[msk]); Xr["month"] = rmm.fdate[msk].dt.to_period("M").values
                per_draw = Xr.groupby("month").mean().mean(axis=0).values
                res["single_draw_pooled_excess_p5_p95"] = [float(np.percentile(per_draw, 5)), float(np.percentile(per_draw, 95))]
                pk = np.concatenate([med0[i] for i in np.where(msk)[0]]); res["median_pick_level"] = float(np.median(pk))
                res["median_by_year"] = None
            else:
                pk = allp[k][allp[k].region == R]
                res["median_pick_level"] = float(pk.r.median())
                res["median_by_year"] = {int(y): float(v) for y, v in pk.groupby("fyear").r.median().items()}
                res["mean_picks_per_mm"] = float(sub.n.mean())
                res["share_months_excess_positive"] = float((s.excess > 0).mean())
            res["n_mm"] = int(len(sub)); o[k] = res
        out[R] = o
    return out, allp

RES = {"meta": META, "universes": {}}
PICKS = {}
for name, R_draws in (("all", 200), ("theme", 100), ("nontheme", 100)):
    for h in (12, 6):
        p, labs = universe(name, h)
        lb = label_block(p, labs); sb, pk = sort_block(p, labs, h, R_draws)
        RES["universes"].setdefault(name, {})[f"h{h}"] = {"labels": lb, "sorts": sb, "label_names": labs,
            "n_rows": int(len(p)), "markets": sorted(p.market.unique().tolist())}
        if h == 12: PICKS[name] = pk
        log(f"universe {name} h{h}: {len(p):,} rows, {p.market.nunique()} markets")

# ------------------------------------------------------------------ theme: sizes, tailwind
th = {"industry_strings": THEME}
cnt_u = u[u.theme_grp.notna()].groupby("region").size().sort_values(ascending=False)
th["universe_csv_theme_names_by_region"] = {k: int(v) for k, v in cnt_u.items()}
th["universe_csv_theme_names_by_group"] = {k: int(v) for k, v in u[u.theme_grp.notna()].groupby("theme_grp").size().items()}
th["universe_csv_theme_names_by_group_US"] = {k: int(v) for k, v in u[u.theme_grp.notna() & (u.region == "US")].groupby("theme_grp").size().items()}
mf = A[A.fwd_ret.notna()]
th["median_floored_theme_names_per_month_2017_2025"] = {k: float(v) for k, v in mf[mf.theme].groupby(["market", "fdate"]).size().groupby("market").median().items()}
last = d[d.fdate == d.groupby("market").fdate.transform("max")]
th["latest_cohort_theme_names"] = {m: {"eligible": int(g.theme.sum()), "floored": int((g.theme & g.floored).sum()), "date": str(g.fdate.iloc[0].date())}
                                   for m, g in last.groupby("market") if g.theme.sum() > 0}
tw = {}
for h in (12, 6):
    pa, _ = universe("all", h); pt, _ = universe("theme", h)
    e_all = pa.groupby(["market", "fdate"]).ew.first(); e_th = pt.groupby(["market", "fdate"]).ew.first()
    j = pd.concat([e_th.rename("th"), e_all.rename("all")], axis=1, join="inner").reset_index(); j["diff"] = j.th - j["all"]
    j["region"] = np.where(j.market == "US", "US", "nonUS"); o = {}
    for R in ("US", "nonUS"):
        s = agg_months(j[j.region == R], ["diff", "th", "all"]); o[R] = summ(s, ["diff", "th", "all"]); o[R]["ci_diff"] = block_ci(s["diff"].values, h)
    tw[f"h{h}"] = o
th["theme_ew_minus_market_ew"] = tw
RES["theme"] = th
log("theme sizes and tailwind done")

# ------------------------------------------------------------------ owner's names (US cohort since 2024-01)
us = d[(d.market == "US") & (d.fdate >= "2024-01-01")].copy()
fl = us[us.floored]
us["n_fl"] = us.fdate.map(fl.groupby("fdate").size())
us["vol_rank_fl"] = fl.groupby("fdate").f_rvol_12m.rank(ascending=False, method="min")
us["mom_rank_fl"] = fl.groupby("fdate").f_r_12m.rank(ascending=False, method="min")
us["m001_rank_fl"] = fl.groupby("fdate").m001.rank(ascending=False, method="min")
sc = pd.read_csv(SRC["S"], usecols=["symbol", "market", "rank_mkt", "n_mkt", "rank_pct_mkt", "s150_raw", "fdate", "liq_ok"])
sc = sc[sc.market == "US"].set_index("symbol")
own = {}
for s in OWNER:
    x = us[us.symbol == s].sort_values("fdate")
    rec = {"in_universe_csv": bool(s in set(u.symbol)), "industry": (u.set_index("symbol").industry.get(s) if s in set(u.symbol) else None),
           "theme_group": (u.set_index("symbol").theme_grp.get(s) if s in set(u.symbol) else None)}
    if s in sc.index:
        r_ = sc.loc[s]; rec["m001_today"] = {"rank_mkt": int(r_.rank_mkt), "n_mkt": int(r_.n_mkt), "rank_pct_mkt": float(r_.rank_pct_mkt),
                                             "s150_raw": float(r_.s150_raw), "date": str(r_.fdate), "liq_ok": bool(r_.liq_ok)}
    if not len(x): rec["cohorts"] = []; own[s] = rec; continue
    rows = []
    for _, r_ in x.iterrows():
        rows.append({"fdate": str(r_.fdate.date()), "fwd_12m": r_.fwd_ret, "fwd_6m": r_.fwd_ret_126, "vol_pct": r_.f_rvol_12m, "mom_pct": r_.f_r_12m,
                     "rvol_12m": r_.rvol_12m, "r_12m": r_.r_12m, "floored": bool(r_.floored), "n_floored": r_.n_fl,
                     "vol_rank_floored": r_.vol_rank_fl, "mom_rank_floored": r_.mom_rank_fl, "m001_oos_rank_floored": r_.m001_rank_fl})
    rec["cohorts"] = rows
    m = x[x.fwd_ret.notna()]
    if len(m):
        hit = m[m.fwd_ret >= 1.0]; st = hit.iloc[0] if len(hit) else m.loc[m.fwd_ret.idxmax()]
        rec["run_start"] = {"rule": "first matured cohort since 2024-01 with 12m return >= +100%" if len(hit) else "no +100% cohort: best matured cohort",
                            "fdate": str(st.fdate.date()), "fwd_12m": st.fwd_ret, "vol_pct": st.f_rvol_12m, "mom_pct": st.f_r_12m, "rvol_12m": st.rvol_12m,
                            "vol_rank_floored": st.vol_rank_fl, "mom_rank_floored": st.mom_rank_fl, "m001_oos_rank_floored": st.m001_rank_fl, "n_floored": st.n_fl,
                            "floored": bool(st.floored)}
        rec["n_matured_cohorts"] = int(len(m)); rec["n_cohorts_ge_100pct"] = int((m.fwd_ret >= 1.0).sum()); rec["best_fwd_12m"] = float(m.fwd_ret.max())
    xf = x[x.floored]
    rec["months_since_2024_01"] = int(len(x)); rec["months_floored"] = int(len(xf))
    rec["months_top_vol_tercile"] = int((x.f_rvol_12m >= TOPT).sum()); rec["months_top_vol_decile"] = int((x.f_rvol_12m >= 0.9).sum())
    rec["months_top_mom_tercile"] = int((x.f_r_12m >= TOPT).sum()); rec["months_top_mom_decile"] = int((x.f_r_12m >= 0.9).sum())
    rec["months_top10_vol_floored"] = int((xf.vol_rank_fl <= K).sum()); rec["months_top10_mom_floored"] = int((xf.mom_rank_fl <= K).sum())
    rec["months_top10_m001_floored"] = int((xf.m001_rank_fl <= K).sum()); rec["months_m001_available"] = int(xf.m001_rank_fl.notna().sum())
    rec["median_vol_pct"] = float(x.f_rvol_12m.median()); rec["median_mom_pct"] = float(x.f_r_12m.median())
    rec["latest"] = {"fdate": str(x.fdate.iloc[-1].date()), "vol_pct": x.f_rvol_12m.iloc[-1], "mom_pct": x.f_r_12m.iloc[-1], "rvol_12m": x.rvol_12m.iloc[-1]}
    own[s] = rec
RES["owner_names"] = own
log("owner names done")

# ------------------------------------------------------------------ profit-ranked problem-statement table
rows = []
for uname, utag in (("all", ""), ("theme", "theme-")):
    for h in (12, 6):
        blk = RES["universes"][uname][f"h{h}"]
        for R in ("US", "nonUS"):
            if R not in blk["labels"] or R not in blk["sorts"]: continue
            lb, sb = blk["labels"][R], blk["sorts"][R]
            for c in blk["label_names"]:
                L = lb[c]; b = L["base"]
                cand = {k: sb[k] for k in ("vol", "mom") if sb.get(k)}
                best = max(cand, key=lambda k: cand[k]["pooled"]["excess"])
                xs = cand[best]["pooled"]["excess"]; prec = {k: cand[k]["pooled"][c] for k in cand}
                V = L["V_gate"]
                rows.append({"universe": f"{utag}{R}", "horizon_m": h, "label": c, "base": b,
                             "share_hits_top_vol_tercile": L["share_hits_top_vol_tercile"], "share_hits_top_mom_tercile": L["share_hits_top_mom_tercile"],
                             "share_hits_either": L["share_hits_either"],
                             "prec_vol": prec.get("vol"), "prec_mom": prec.get("mom"),
                             "lift_vol": prec["vol"] / b if (prec.get("vol") is not None and b) else None,
                             "lift_mom": prec["mom"] / b if (prec.get("mom") is not None and b) else None,
                             "best_cheap_sort": best, "best_cheap_excess": xs, "best_cheap_excess_ci": cand[best]["ci_excess"],
                             "m001_excess": (sb.get("m001") or {}).get("pooled", {}).get("excess"), "m001_months": (sb.get("m001") or {}).get("n_months"),
                             "E1_minus_E0": L["E1_mean_excess_hits"] - L["E0_mean_excess_nonhits"], "V_gate": V,
                             "lift_needed_to_match_best_cheap": (1 + xs / V) if (V and V > 0 and xs > 0) else (1.0 if xs <= 0 else None),
                             "headroom": V - xs, "headroom_ann": (V - xs) * 12 / h, "months": blk["labels"][R]["_months"]})
rows.sort(key=lambda r: -r["headroom_ann"])
RES["profit_table"] = rows
RES["profit_table_definitions"] = {
    "V_gate": "label value at the BRIEF s5 precision gate: expected top-10 excess if a list hits the label at 2x base (capped at 100%) with hits/non-hits paying "
              "their market-month average excess = mean over months of min(b,1-b)*(E1-E0); horizon pp",
    "best_cheap_excess": "realised top-10 excess of the better of the volatility and 12m-momentum sorts (same universe, horizon, months)",
    "headroom": "V_gate - best_cheap_excess (pp over the horizon); headroom_ann = x 12/h. Positive = solving the label at the gate beats the free sort",
    "lift_needed_to_match_best_cheap": "precision lift over base a label-forecaster needs for its implied excess to equal the best cheap sort's realised excess = 1 + x*/V_gate"}
json.dump(rnd(RES), open(OUT, "w"), indent=1, allow_nan=False)
log(f"wrote {OUT}")
