#!/usr/bin/env python3
"""Bottleneck Beneficiary Model — walk-forward harness for problem statement v1 (BRIEF §1): each month rank the point-in-time theme universe
by the chance of a TOP-QUINTILE 12-month excess return within the theme (Q5-12m). Inputs (all local, point-in-time):
  * price layer P: growth-model/data/dataset_deep_v4a.parquet (US month-end cohorts; fwd_ret, fwd_ret_126, r_12m, rvol_12m, log_dv, log_price, ...)
  * theme universe: data/theme_universe_pit.parquet (symbol, market, theme, entry_month, exit_month, source)
  * booked-demand layer B: data/booked_demand_us.parquet (fdate, symbol, rpo_g_yoy, rpo_accel, contract_liab_g_yoy, n_8k_i101_90, ...)
  * optional tightness/news layers: data/layer_T.parquet, data/layer_N.parquet keyed (fdate, symbol) or (fdate, theme)
Label: q5 = fwd_ret ranks in the top 20% within (theme, fdate) on liquidity-floored rows; secondary y50 = fwd_ret >= 0.5; early read q5_6m on fwd_ret_126.
Benchmarks (H0): 12-month momentum rank, volatility rank, M-001 score when available (results/scores or WF preds), random.
Protocol: expanding annual walk-forward, OOS 2018-2025 (RPO exists from FY2018; earlier years = price-only check for H6), training = matured
cohorts with fdate <= first OOS month - 12 months (purge). Models: logit (ranks), RF (v4 frozen config), both on feature sets P, B, P+B (+T/N when present).
Metrics per config: top-10 mean 12m EXCESS return over the theme-month average (month-block bootstrap CI), Q5 precision@10, +50% hit@10,
median pick return, share of picks losing > 50%, by year and pooled; per-theme breakdown. Writes results/walkforward_theme_v1.json and
validation/theme_preds/<config>.parquet. env: QUICK=1, FORCE=1, CONFIGS=a,b, THEME=<name|all>, T_FILE=<T symbol file>, PRED_DIR=<preds dir>."""
import json, os, sys, time
import numpy as np, pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TV = os.path.dirname(ROOT); GM = os.path.join(TV, "growth-model")
OUT = os.environ.get("WF_OUT", os.path.join(ROOT, "results", "walkforward_theme_v1.json")); PRED = os.environ.get("PRED_DIR", os.path.join(ROOT, "validation", "theme_preds")); os.makedirs(PRED, exist_ok=True)
TU_PATH = os.environ.get("THEME_FILE", os.path.join(ROOT, "data", "theme_universe_pit.parquet"))
T_FILE = os.environ.get("T_FILE", "layer_T_symbol.parquet")   # lane D-T2: tightness symbol file override (bare name = data/<name>; else a path)
QUICK = bool(os.environ.get("QUICK")); FORCE = os.environ.get("FORCE") == "1"; THEME = os.environ.get("THEME", "all"); SEED = 7; H = 12; NB = 300
YEARS = [2024, 2025] if QUICK else list(range(2018, 2026)); K = 10
def log(m): print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)
P_FEATS = ["r_12m", "r_6m", "r_3m", "rvol_12m", "idio_vol_6m", "px_ath", "px_52wl", "maxdd_12m", "dd_duration", "log_dv", "dv_trend", "vol_z", "atr_pct", "beta_12m", "upweek_6m", "px_sma200", "dv_ratio_20_60", "updown_vol_63", "max_ret_3m", "skew_12m"]
B_FEATS = ["rpo_g_yoy", "rpo_accel", "rpo_to_rev_ttm", "contract_liab_g_yoy", "defrev_g_yoy", "rev_g_yoy", "rev_accel", "inv_g_yoy", "inv_days_chg", "capex_g_yoy", "capex_to_rev", "equity_issuance_12m", "n_8k_i101_90", "n_8k_i101_365", "days_since_i101", "n_8k_801_90"]
def load():
    px = pd.read_parquet(os.path.join(GM, "data", "dataset_deep_v4a.parquet"), columns=["fdate", "symbol", "sector", "fwd_ret", "fwd_ret_126", "log_price"] + [c for c in P_FEATS])
    px = px[px.fdate >= "2015-01-01"]; px["market"] = "US"
    tu = pd.read_parquet(TU_PATH); tu["entry_month"] = pd.to_datetime(tu.entry_month); tu["exit_month"] = pd.to_datetime(tu.exit_month)
    if THEME != "all": tu = tu[tu.theme == THEME]
    m = px.merge(tu[["symbol", "theme", "entry_month", "exit_month"]], on="symbol", how="inner")
    m = m[(m.fdate >= m.entry_month) & (m.exit_month.isna() | (m.fdate <= m.exit_month))]
    bp = os.path.join(ROOT, "data", "booked_demand_us.parquet")
    if os.path.exists(bp):
        b = pd.read_parquet(bp); b["fdate"] = pd.to_datetime(b.fdate); m = m.merge(b, on=["fdate", "symbol"], how="left")
    else: log("WARNING: booked_demand_us.parquet missing — B features NaN")
    for extra in (T_FILE, "layer_N.parquet", "mcap_pit_us.parquet"):
        ep = extra if os.path.isabs(extra) else (os.path.join(ROOT, extra) if os.sep in extra else os.path.join(ROOT, "data", extra))
        if extra == T_FILE: log(f"T layer: {ep}" + ("" if os.path.exists(ep) else " (MISSING - T features NaN)"))
        if os.path.exists(ep):
            e = pd.read_parquet(ep); e["fdate"] = pd.to_datetime(e.fdate); key = ["fdate", "symbol"] if "symbol" in e.columns else ["fdate", "theme"]; m = m.merge(e, on=key, how="left")
    if "mcap_pit_usd" in m.columns:   # lane D-M: ratio features only where the share count is trustworthy (ADR/dual-class counts are not corrected)
        ok = m.confidence.isin(["high", "medium"]) & ~m.foreign_form.fillna(False).astype(bool) if "confidence" in m.columns else m.mcap_pit_usd.notna()
        mc = m.mcap_pit_usd.where(ok)
        m["log_mcap"] = np.log(mc.where(mc > 0)).astype("float32")
        if "rpo" in m.columns: m["rpo_to_mcap"] = (m.rpo / mc).astype("float32")
    m["floored"] = (np.exp(m.log_dv) >= 1e7) & (np.exp(m.log_price) >= 5)
    g = m.groupby(["theme", "fdate"])
    m["ew"] = g.fwd_ret.transform("mean"); m["excess"] = m.fwd_ret - m.ew
    m["q5"] = (g.fwd_ret.rank(pct=True) >= 0.8).astype("float32").where(m.fwd_ret.notna())
    m["y50"] = (m.fwd_ret >= 0.5).astype("float32").where(m.fwd_ret.notna())
    m["q5_6m"] = (g.fwd_ret_126.rank(pct=True) >= 0.8).astype("float32").where(m.fwd_ret_126.notna())
    m["fyear"] = m.fdate.dt.year
    log(f"theme panel {len(m):,} rows, {m.symbol.nunique()} names, {m.theme.nunique()} themes, {m.fdate.min().date()}..{m.fdate.max().date()}")
    return m.sort_values(["theme", "fdate", "symbol"]).reset_index(drop=True)
def rank_within(d, feats):
    """within-(theme, month) percentile ranks. B features: ranked among REPORTERS only (NaN stays NaN) and each gets a missing indicator, so a
    model cannot mistake 'reports backlog' (a software-like composition effect) for a booked-demand signal; a reporter flag is added."""
    X = d.groupby(["theme", "fdate"])[feats].rank(pct=True).astype("float32")
    bf = [f for f in feats if f in B_FEATS]
    if bf:
        for f in bf: X[f + "_na"] = d[f].isna().astype("float32").values
        X["b_reporter"] = d[[f for f in ("rpo_g_yoy", "rpo_accel", "rpo_to_rev_ttm") if f in d.columns]].notna().any(axis=1).astype("float32").values if any(c in d.columns for c in ("rpo_g_yoy", "rpo_accel")) else 0.0
    return X
T_FEATS = ["T_comp", "T_grp_comp", "T_rev_yoy", "T_rev_accel", "T_rev_disp", "T_gm_chg", "T_inv_days_chg", "T_rpo_yoy", "T_capex_to_rev", "T_own_capex_yoy", "T_cust_capex_yoy", "T_cust_capex_accel", "T_cb_capex_yoy", "T_cb_capex_accel", "T_top_share"]
M_FEATS = ["log_mcap", "rpo_to_mcap", "eq_proceeds_12m_to_assets", "bookings_proxy_g_yoy", "dcl_ttm_to_rev"]
CONFIGS = {
    "bench_mom":   {"kind": "bench", "feature": "r_12m", "sign": 1},
    "bench_vol":   {"kind": "bench", "feature": "rvol_12m", "sign": 1},
    "bench_rand":  {"kind": "random"},
    "logit_P":     {"kind": "logit", "feats": P_FEATS},
    "logit_B":     {"kind": "logit", "feats": B_FEATS},
    "logit_PB":    {"kind": "logit", "feats": P_FEATS + B_FEATS},
    "rf_P":        {"kind": "rf", "feats": P_FEATS},
    "rf_PB":       {"kind": "rf", "feats": P_FEATS + B_FEATS},
    "logit_P_rpoacc": {"kind": "logit", "feats": P_FEATS + ["rpo_accel", "contract_liab_g_yoy"]},
    "logit_PT_rpoacc": {"kind": "logit", "feats": P_FEATS + T_FEATS + ["rpo_accel", "contract_liab_g_yoy"]},
    "logit_PTM":   {"kind": "logit", "feats": P_FEATS + T_FEATS + ["rpo_accel", "contract_liab_g_yoy"] + M_FEATS},
    "logit_T":     {"kind": "logit", "feats": T_FEATS},
    "logit_PT":    {"kind": "logit", "feats": P_FEATS + T_FEATS},
    "logit_PBT":   {"kind": "logit", "feats": P_FEATS + B_FEATS + T_FEATS},
    "rf_PBT":      {"kind": "rf", "feats": P_FEATS + B_FEATS + T_FEATS},
}
def make(kind):
    if kind == "rf": return RandomForestClassifier(max_depth=6, min_samples_leaf=100, n_estimators=60 if QUICK else 400, max_features=0.5, n_jobs=-1, random_state=SEED)
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.05, max_iter=2000))
def boot_ci(per_month, nb=NB, block=12):
    """moving-BLOCK bootstrap over the month sequence (block = the 12-month label overlap; validator F2 2026-10-08): overlapping forward
    windows are not independent months, so single-month resampling understated every interval in the earlier runs."""
    v = per_month.dropna().sort_index().values if hasattr(per_month, "sort_index") else np.asarray(per_month)
    if len(v) < 10: return [None, None]
    rng = np.random.default_rng(SEED); n = len(v); L = min(block, n); nblk = int(np.ceil(n / L)); b = []
    for _ in range(nb):
        starts = rng.integers(0, n - L + 1, nblk); b.append(np.concatenate([v[s:s + L] for s in starts])[:n].mean())
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]
def topk_metrics(P):
    """P: fd, theme, symbol, y(q5), fwd, excess, p, floored, y50 -> top-K per (theme, fd) on floored rows"""
    F = P[P.floored].copy(); F["rk"] = F.groupby(["theme", "fd"]).p.rank(ascending=False, method="first"); T = F[F.rk <= K]
    pm = T.groupby(["theme", "fd"]).excess.mean()
    out = {"n_months": int(T.groupby(["theme", "fd"]).ngroups), "top10_excess_pp": round(float(T.excess.mean() * 100), 2), "top10_excess_ci_pp": [None if c is None else round(c * 100, 2) for c in boot_ci(pm)],
           "q5_precision": round(float(T.y.mean()), 4), "hit50": round(float(T.y50.mean()), 4), "median_pick_ret": round(float(T.fwd.median()), 4), "share_lose_half": round(float((T.fwd <= -0.5).mean()), 4),
           "base_q5": round(float(F.y.mean()), 4), "base_hit50": round(float(F.y50.mean()), 4)}
    return out
def run(name, cfg, d):
    t0 = time.time(); feats = [f for f in cfg.get("feats", []) if f in d.columns]
    X = rank_within(d, feats) if feats else None; preds = []
    for Y in YEARS:
        oos = (d.fyear == Y) & d.q5.notna()
        if oos.sum() == 0: continue
        first = d.fdate[oos].min(); tr = d.q5.notna() & (d.fdate <= first - pd.DateOffset(months=H))
        itr, ite = np.where(tr)[0], np.where(oos)[0]
        if cfg["kind"] == "bench": p = cfg["sign"] * d[cfg["feature"]].values[ite].astype(float); p = np.where(np.isnan(p), -1e9, p)
        elif cfg["kind"] == "random": p = np.random.default_rng(SEED + Y).random(len(ite))
        else:
            if len(itr) < 2000 or d.q5.values[itr].sum() < 50: continue
            Xtr = X.iloc[itr]; med = Xtr.median(); m = make(cfg["kind"]); m.fit(Xtr.fillna(med).fillna(0.5), d.q5.values[itr]); p = m.predict_proba(X.iloc[ite].fillna(med).fillna(0.5))[:, 1]
        preds.append(pd.DataFrame({"fd": d.fdate.values[ite], "theme": d.theme.values[ite], "symbol": d.symbol.values[ite], "y": d.q5.values[ite], "y50": d.y50.values[ite], "fwd": d.fwd_ret.values[ite], "excess": d.excess.values[ite], "p": p, "floored": d.floored.values[ite], "year": Y}))
        log(f"{name} {Y}: train {len(itr):,} -> {len(ite):,} OOS")
    P = pd.concat(preds, ignore_index=True); P.to_parquet(os.path.join(PRED, f"{name}.parquet"), index=False)
    res = {"config": {k: (v if k != "feats" else len(v)) for k, v in cfg.items()}, "n_feats": len(feats), "pooled": topk_metrics(P),
           "by_year": {str(y): topk_metrics(g) for y, g in P.groupby("year")}, "by_theme": {t: topk_metrics(g) for t, g in P.groupby("theme")}, "elapsed_s": round(time.time() - t0, 1), "ts": time.strftime("%Y-%m-%d %H:%M")}
    pm = res["pooled"]; log(f"{name}: top10 excess {pm['top10_excess_pp']} pp CI {pm['top10_excess_ci_pp']} Q5 prec {pm['q5_precision']} vs base {pm['base_q5']} hit50 {pm['hit50']}")
    return res
if __name__ == "__main__":
    d = load(); names = (os.environ.get("CONFIGS").split(",") if os.environ.get("CONFIGS") else list(CONFIGS))
    done = json.load(open(OUT)) if os.path.exists(OUT) else {}
    for n in names:
        if n in done and not FORCE and done[n].get("quick", False) == QUICK: log(f"{n} done"); continue
        r = run(n, CONFIGS[n], d); r["quick"] = QUICK; done[n] = r; json.dump(done, open(OUT, "w"), indent=1, default=str)
    log("done")
