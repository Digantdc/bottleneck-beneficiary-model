#!/usr/bin/env python3
"""V1 test 2 - replicate the strictly-active walk-forward numbers from validation/theme_preds_dt2/ (stored OOS predictions; nothing refit)
and the membership-leak decomposition; add the common-window comparison and M-001 (stored OOS scores) inside the same universe.
Metric = wf_theme.topk_metrics: per month, floored rows ranked by p (ties: file order = alphabetical), top-10 mean of
`excess` (fwd_ret minus the universe EW of ALL members that month). Writes validation/v1/out/t2_wf.json."""
import numpy as np, pandas as pd
from common import ROOT, GM, boot_iid, boot_block, dump

PD = f"{ROOT}/validation/theme_preds_dt2"
def topk(P, k=10, ties=False):
    F = P[P.floored].copy()
    if ties:
        kth = F.groupby(["theme", "fd"]).p.transform(lambda s: s.sort_values(ascending=False).iloc[min(k, len(s)) - 1])
        T = F[F.p >= kth]
    else:
        F["rk"] = F.groupby(["theme", "fd"]).p.rank(ascending=False, method="first"); T = F[F.rk <= k]
    pm = T.groupby("fd").excess.mean()
    pm.index = pd.PeriodIndex(pm.index, freq="M")
    return T, pm
def stats(T, pm, years=None):
    yrs = pd.Series(pm.values, index=[p.year for p in pm.index])
    by = yrs.groupby(level=0).mean()
    return {"n_months": int(len(pm)), "first": str(pm.index.min()), "last": str(pm.index.max()),
            "pooled_pick_mean_pp": round(float(T.excess.mean()) * 100, 2), "pooled_month_mean_pp": round(float(pm.mean()) * 100, 2),
            "ci_iid300_pp": [round(c * 100, 2) for c in boot_iid(pm.values, 300)], "ci_block12_pp": [round(c * 100, 2) for c in boot_block(pm.values)],
            "by_year_pp": {int(y): round(float(v) * 100, 1) for y, v in by.items()},
            "ex2025_month_ew_pp": round(float(pm[[p.year != 2025 for p in pm.index]].mean()) * 100, 2),
            "q5_precision": round(float(T.y.mean()), 3)}
res = {"population": "strictly active PIT core AI universe (data/theme_universe_core_union_active.parquet), US floored rows, stored OOS preds"}
runs = {"active": ("walkforward_theme_active_pitT", ["bench_mom", "bench_vol", "bench_rand", "logit_P", "logit_T", "logit_PT"]),
        "active_ew": ("walkforward_theme_active_pitT_ew", ["logit_T", "logit_PT"])}
rep = {}
for tag, (d, cfgs) in runs.items():
    for c in cfgs:
        P = pd.read_parquet(f"{PD}/{d}/{c}.parquet")
        T, pm = topk(P)
        r = stats(T, pm)
        w = pm[[p.year >= 2020 for p in pm.index]]; Tw = T[pd.to_datetime(T.fd).dt.year >= 2020]
        r["common_window_2020_2025"] = {"n_months": int(len(w)), "pooled_pp": round(float(Tw.excess.mean()) * 100, 2), "ci_block12_pp": [round(x * 100, 2) for x in boot_block(w.values)]}
        Tt, pmt = topk(P, ties=True)
        r["ties_expanded_pp"] = round(float(pmt.mean()) * 100, 2)
        r["ties_months_share"] = round(float((Tt.groupby("fd").size() > 10).mean()), 3)
        rep[f"{c}{'_EW' if tag == 'active_ew' else ''}"] = r
res["replication"] = rep

# ---- membership-leak decomposition on the core union (v1_pitT run, all OOS rows in bench_rand preds) --------------------
P = pd.read_parquet(f"{PD}/walkforward_theme_v1_pitT/bench_rand.parquet")
oldT = pd.read_parquet(f"{ROOT}/data/layer_T_symbol.parquet", columns=["fdate", "symbol", "T_comp"])
r1 = set(oldT.symbol.unique())
oldT = oldT.rename(columns={"fdate": "fd"}); oldT["fd"] = pd.to_datetime(oldT.fd)
P = P.merge(oldT, on=["fd", "symbol"], how="left")
F = P[P.floored].copy(); F["r1"] = F.symbol.isin(r1); F["hasT"] = F.T_comp.notna()
leak = {}
for lab, yrs in (("oos_2019_2025", range(2019, 2026)), ("oos_2018_2025", range(2018, 2026))):
    G = F[F.year.isin(list(yrs))]
    def mm(x):
        s = x.groupby("fd").excess.mean(); return round(float(s.mean()) * 100, 2), [round(c * 100, 2) for c in boot_iid(s.values, 300)], [round(c * 100, 2) for c in boot_block(s.values)]
    leak[lab] = {"months": int(G.fd.nunique()), "any_floored": mm(G), "r1_symbols": mm(G[G.r1]), "non_r1": mm(G[~G.r1]), "rows_with_old_T": mm(G[G.hasT]),
                 "r1_share_of_rows": round(float(G.r1.mean()), 3)}
res["leak_decomposition"] = leak
res["leak_note"] = "R1 symbols = the 175 symbols of data/layer_T_symbol.parquet (lane D-T's hindsight list); each cell = (month-EW mean excess pp, iid CI, block-12 CI)"

# ---- M-001 stored OOS scores inside the strictly active universe ------------------------------------------------------
A = pd.read_parquet(f"{PD}/walkforward_theme_active_pitT/bench_rand.parquet")[["fd", "theme", "symbol", "y", "fwd", "excess", "floored", "year"]]
w1 = pd.read_parquet(f"{GM}/validation/wf_preds/deep_long_wf.parquet", columns=["fd", "symbol", "p"])
w2 = pd.read_parquet(f"{GM}/validation/wf_preds/deep_v4a_from2009_rf_a.parquet", columns=["fd", "symbol", "p"])
m1 = pd.concat([w1[(w1.fd >= "2017-01-01") & (w1.fd <= "2019-12-31")], w2], ignore_index=True)
A = A.merge(m1.rename(columns={"p": "p_m001"}), on=["fd", "symbol"], how="left")
A = A[A.fd <= m1.fd.max()]
cov = float(A[A.floored].p_m001.notna().mean())
A["p"] = A.p_m001.fillna(-1e9)
T, pm = topk(A.sort_values(["theme", "fd", "symbol"]))
m001 = stats(T, pm)
w = pm[[p.year >= 2020 for p in pm.index]]; Tw = T[pd.to_datetime(T.fd).dt.year >= 2020]
m001["common_window_2020_2025_08"] = {"n_months": int(len(w)), "pooled_pp": round(float(Tw.excess.mean()) * 100, 2), "ci_block12_pp": [round(x * 100, 2) for x in boot_block(w.values)]}
m001["score_coverage_floored_rows"] = round(cov, 3)
m001["source"] = "growth-model/validation/wf_preds: deep_long_wf (2017-19) + deep_v4a_from2009_rf_a (2020-01..2025-08), stored OOS M-001 scores"
res["m001_inside_active_universe"] = m001
p = dump("t2_wf.json", res)
for k, v in rep.items():
    print(f"{k:12s} pooled {v['pooled_pick_mean_pp']:6.2f} iid {v['ci_iid300_pp']} block {v['ci_block12_pp']} n {v['n_months']} ex25 {v['ex2025_month_ew_pp']} common20-25 {v['common_window_2020_2025']['pooled_pp']} ties {v['ties_expanded_pp']}")
print("leak", leak)
print("M-001", {k: m001[k] for k in ["pooled_pick_mean_pp", "ci_block12_pp", "n_months", "by_year_pp", "ex2025_month_ew_pp", "common_window_2020_2025_08", "score_coverage_floored_rows", "q5_precision"]})
print("wrote", p)
