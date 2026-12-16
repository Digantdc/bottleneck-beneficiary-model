#!/usr/bin/env python3
"""Which M-001 version orders the AI build-out universe better? Rule: docs/PREREG_M-024_ORDER_2026-12-16.md. Stored out-of-sample scores only."""
import os, json, glob
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); GM = os.path.join(os.path.dirname(ROOT), "growth-model")
u = pd.read_parquet(os.path.join(ROOT, "data", "theme_universe_core_union_active.parquet"))
new = pd.read_parquet(os.path.join(GM, "validation", "wf_preds_v6", "multi_price_2004_v61.parquet"), columns=["fd", "symbol", "fwd", "log_dv", "s_elog"])
new["fd"] = pd.to_datetime(new.fd); new["m"] = new.fd.dt.strftime("%Y-%m")
olds = []
for f in ("deep_long_wf.parquet", "deep_v4a_from2009_rf_a.parquet"):
    o = pd.read_parquet(os.path.join(GM, "validation", "wf_preds", f)); print(f, o.columns.tolist()[:20], len(o))
    dc = next(c for c in ("fd", "fdate", "date") if c in o); sc = next(c for c in ("s150_raw", "score", "pred", "p", "s150", "s") if c in o)
    if "market" in o: o = o[o.market == "US"]
    olds.append(pd.DataFrame({"m": pd.to_datetime(o[dc]).dt.strftime("%Y-%m"), "symbol": o.symbol, "s_old": o[sc], "src": f}))
old = pd.concat(olds).drop_duplicates(["m", "symbol"], keep="last")
d = new.merge(old, on=["m", "symbol"]).dropna(subset=["fwd", "s_elog", "s_old"])
iv = [(r.symbol, r.entry_month, r.exit_month if isinstance(r.exit_month, str) else "9999-12") for r in u.itertuples()]
sp = pd.DataFrame(iv, columns=["symbol", "a", "b"]); j = d.merge(sp, on="symbol"); j = j[(j.m >= j.a) & (j.m < j.b)].drop_duplicates(["m", "symbol"])
n = j.groupby("m").size(); j = j[j.m.isin(n[n >= 30].index)]
rows = []
for m, g in j.groupby("m"):
    fl = g[g.log_dv >= np.log(1e7)]
    t = lambda c: fl.sort_values(c, ascending=False).head(10).fwd
    rows.append({"m": m, "n": len(g), "nf": len(fl), "ic_new": g.s_elog.corr(g.fwd, method="spearman"), "ic_old": g.s_old.corr(g.fwd, method="spearman"), "corr": g.s_elog.corr(g.s_old, method="spearman"),
                 "new_mean": t("s_elog").mean(), "old_mean": t("s_old").mean(), "new_med": t("s_elog").median(), "old_med": t("s_old").median(), "uni_mean": fl.fwd.mean(), "uni_med": fl.fwd.median()})
r = pd.DataFrame(rows).set_index("m"); r["d_ic"] = r.ic_new - r.ic_old; r["d_mean"] = r.new_mean - r.old_mean; r["d_new_uni"] = r.new_mean - r.uni_mean
rng = np.random.default_rng(20261216)
def ci(x, L=12, B=2000):
    x = x.dropna().values; k = int(np.ceil(len(x) / L)); st = rng.integers(0, len(x) - L + 1, (B, k)); z = x[(st[:, :, None] + np.arange(L)).reshape(B, -1)[:, :len(x)]].mean(1)
    return [round(float(x.mean()), 4), *[round(float(q), 4) for q in np.percentile(z, [2.5, 97.5])]]
out = {"cohorts": len(r), "first": r.index[0], "last": r.index[-1], "names_median": int(r.n.median()), "order_corr_mean": round(float(r["corr"].mean()), 3), **{c: ci(r[c]) for c in ("ic_new", "ic_old", "d_ic", "new_mean", "old_mean", "uni_mean", "d_mean", "d_new_uni")},
       "medians": {c: round(float(r[c].mean()), 4) for c in ("new_med", "old_med", "uni_med")}, "by_year": r.groupby(r.index.str[:4])[["ic_new", "ic_old", "new_mean", "old_mean", "uni_mean"]].mean().round(3).to_dict("index")}
lo, hi = out["d_ic"][1:]; out["verdict"] = "SWITCH" if lo > 0 else "KEEP" if hi < 0 else "NO PROVEN ORDER"
json.dump(out, open(os.path.join(ROOT, "results", "m001_order_2026_12.json"), "w"), indent=1); print(json.dumps(out, indent=1))
