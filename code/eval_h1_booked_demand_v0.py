#!/usr/bin/env python3
"""eval_h1_booked_demand_v0.py - Lane D-B: univariate value of the US booked-demand layer (H1). No model is fit.
Inputs: [B] data/booked_demand_us.parquet (this lane) · [G] growth-model/data/dataset_deep_v4a.parquet (fwd_ret = 252-session
forward return, y100/y150, r_12m, r_12_1, log_dv, log_price) · [U] sp500-dashboard/data/universe.csv (industry, today's labels).
Sample: US month-end cohorts 2018-01 -> 2025-09 with a matured 12-month label; floor exp(log_dv) >= 1e7 and exp(log_price) >= 5.
Conventions: excess = fwd_ret - equal-weight mean fwd_ret of all floored names in the cohort; means and hit rates are averaged
over months (each cohort counts once); medians are pooled over rows; deciles are formed within each cohort among floored names
with the feature (cohorts with < 50 such names skipped); CIs = circular month-block bootstrap (block 12 months, 2,000 draws).
Outputs: results/h1_booked_demand_v0.json + .md.  Run: python3 code/eval_h1_booked_demand_v0.py
"""
import json
import os
import sys
import time

import numpy as np
import pandas as pd

ROOT = os.path.expanduser("~/Trading View/bottleneck-beneficiary-model")
SRC = {"B": f"{ROOT}/data/booked_demand_us.parquet",
       "G": os.path.expanduser("~/Trading View/growth-model/data/dataset_deep_v4a.parquet"),
       "U": os.path.expanduser("~/Trading View/sp500-dashboard/data/universe.csv")}
OUT_J = f"{ROOT}/results/h1_booked_demand_v0.json"
OUT_M = f"{ROOT}/results/h1_booked_demand_v0.md"
DONE = f"{ROOT}/state/lane_db_eval.done"
D0, D1 = pd.Timestamp("2018-01-01"), pd.Timestamp("2025-09-30")
MIN_N = 50
B_DRAWS, BLOCK = 2000, 12
FEATS = ["rpo_g_yoy", "rpo_accel", "contract_liab_g_yoy"]
CONTEXT = ["rpo_to_rev_ttm", "rpo_g_qoq", "bookings_proxy_g_yoy", "rev_g_yoy"]
THEME_PATTERNS = ["semiconductor", "electronic", "computer hardware", "computer processing hardware", "computer peripherals",
                  "storage", "communication equipment", "communications equipment", "telecommunications equipment",
                  "computer communications", "electrical", "independent power", "alternative power generation",
                  "data center", "software - infrastructure", "systems software", "internet services & infrastructure"]
THEME_EXCLUDE = {"Electronic Gaming & Multimedia", "Electronics/Appliance Stores", "Electronics/Appliances",
                 "Consumer Electronics", "Computer & Electronics Retail", "Self-Storage REITs",
                 "Oil & Gas Storage & Transportation"}
T0 = time.time()


def log(m):
    print(f"[{time.time() - T0:6.1f}s] {m}", flush=True)


def rnd(x, k=4):
    if isinstance(x, dict):
        return {str(a): rnd(b, k) for a, b in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v, k) for v in x]
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), k)
    return x


def block_ci(x, seed=0):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 2 * BLOCK:
        return [np.nan, np.nan]
    rng = np.random.default_rng(seed)
    nb = int(np.ceil(n / BLOCK))
    st = rng.integers(0, n, size=(B_DRAWS, nb))
    idx = ((st[:, :, None] + np.arange(BLOCK)) % n).reshape(B_DRAWS, -1)[:, :n]
    m = x[idx].mean(axis=1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def monthly(df, by):
    """Per-cohort means for groups `by`, then averaged over cohorts; pooled medians; N rows."""
    agg = df.groupby(["fdate"] + by, observed=True).agg(ret=("fwd_ret", "mean"), ex=("ex", "mean"), h50=("h50", "mean"),
                                                         h100=("h100", "mean"), h150=("h150", "mean"), n=("fwd_ret", "size"))
    out = agg.groupby(by, observed=True).agg(mean_ret=("ret", "mean"), mean_ex=("ex", "mean"), hit50=("h50", "mean"),
                                             hit100=("h100", "mean"), hit150=("h150", "mean"), months=("n", "size"),
                                             N=("n", "sum"), names_per_month=("n", "mean"))
    med = df.groupby(by, observed=True).agg(median_ret=("fwd_ret", "median"), median_ex=("ex", "median"))
    return out.join(med), agg


def add_decile(df, feat):
    x = df[df[feat].notna()].copy()
    cnt = x.groupby("fdate")[feat].transform("size")
    x = x[cnt >= MIN_N]
    r = x.groupby("fdate")[feat].rank(method="first", pct=True)
    x["dec"] = np.ceil(r * 10).clip(1, 10).astype(int)
    return x


def table_rows(t, keyname):
    rows = []
    for k, r in t.iterrows():
        rows.append({keyname: k if not isinstance(k, tuple) else list(k), **{c: r[c] for c in t.columns}})
    return rows


def md_table(t, keyname, cols=("N", "months", "names_per_month", "mean_ret", "median_ret", "mean_ex", "median_ex", "hit50", "hit100", "hit150")):
    head = f"| {keyname} | " + " | ".join(cols) + " |\n|---" + "|---" * len(cols) + "|"
    lines = [head]
    for k, r in t.iterrows():
        cells = []
        for c in cols:
            v = r[c]
            if c in ("N", "months"):
                cells.append(f"{int(v):,}")
            elif c == "names_per_month":
                cells.append(f"{v:.1f}")
            else:
                cells.append(f"{100 * v:+.1f}%" if c in ("mean_ret", "median_ret", "mean_ex", "median_ex") else f"{100 * v:.1f}%")
        kk = k if not isinstance(k, tuple) else " / ".join(str(z) for z in k)
        lines.append(f"| {kk} | " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    G = pd.read_parquet(SRC["G"], columns=["fdate", "symbol", "fwd_ret", "y100", "y150", "log_dv", "log_price", "r_12m", "r_12_1"])
    G = G[(G.fdate >= D0) & (G.fdate <= D1) & G.fwd_ret.notna()]
    G = G[(np.exp(G.log_dv.astype(float)) >= 1e7) & (np.exp(G.log_price.astype(float)) >= 5)].copy()
    Bf = pd.read_parquet(SRC["B"])
    d = G.merge(Bf, on=["fdate", "symbol"], how="left")
    d["ex"] = d.fwd_ret - d.groupby("fdate").fwd_ret.transform("mean")
    d["h50"] = (d.fwd_ret >= 0.5).astype(float)
    d["h100"] = d.y100.astype(float)
    d["h150"] = d.y150.astype(float)
    u = pd.read_csv(SRC["U"], usecols=["symbol", "industry", "region"]).drop_duplicates("symbol")
    inds = sorted(u.industry.dropna().unique())
    theme_strings = [s for s in inds if any(p in s.lower() for p in THEME_PATTERNS) and s not in THEME_EXCLUDE]
    excluded_strings = [s for s in inds if any(p in s.lower() for p in THEME_PATTERNS) and s in THEME_EXCLUDE]
    d = d.merge(u[["symbol", "industry"]], on="symbol", how="left")
    d["theme"] = np.where(d.industry.isna(), "unknown", np.where(d.industry.isin(theme_strings), "inside", "outside"))
    th_mean = d[d.theme == "inside"].groupby("fdate").fwd_ret.mean()
    d["ex_theme"] = d.fwd_ret - d.fdate.map(th_mean)
    log(f"sample: {len(d):,} floored rows, {d.fdate.nunique()} cohorts, {d.symbol.nunique():,} symbols; theme rows {int((d.theme == 'inside').sum()):,}")
    R = {"sources": SRC, "sample": {"cohorts": [str(D0.date()), str(D1.date())], "rows": int(len(d)), "months": int(d.fdate.nunique()),
                                    "symbols": int(d.symbol.nunique()), "floor": "exp(log_dv) >= 1e7 and exp(log_price) >= 5 (split-adjusted price)"},
         "theme": {"patterns": THEME_PATTERNS, "strings_used": theme_strings, "strings_excluded": excluded_strings,
                   "us_names_by_string": {s: int(((u.industry == s) & (u.region == "US")).sum()) for s in theme_strings},
                   "rows_by_membership": d.theme.value_counts().to_dict()}}
    base, _ = monthly(d.assign(all="all"), ["all"])
    R["base_rates_all_floored"] = table_rows(base, "all")

    # ---- coverage by year
    yr = d.fdate.dt.year
    cov = pd.DataFrame({"floored_names_per_month": d.groupby([yr, "fdate"]).size().groupby(level=0).mean()})
    for c in ["rpo", "rpo_g_yoy", "rpo_accel", "contract_liab_g_yoy", "defrev_g_yoy", "bookings_proxy_g_yoy", "cov_8k"]:
        cov["share_" + c] = d[c].notna().groupby(yr).mean()
    cov["share_any_i101_365_of_covered"] = (d.n_8k_i101_365 > 0)[d.cov_8k == 1].groupby(yr[d.cov_8k == 1]).mean()
    th = d.theme == "inside"
    cov["theme_names_per_month"] = d[th].groupby([yr[th], "fdate"]).size().groupby(level=0).mean()
    cov["theme_share_rpo"] = d.loc[th, "rpo"].notna().groupby(yr[th]).mean()
    R["coverage_by_year"] = {int(k): {c: rnd(v) for c, v in r.items()} for k, r in cov.iterrows()}
    log("coverage done")

    # ---- deciles
    R["deciles"], R["deciles_theme"], R["by_year"], R["boot"] = {}, {}, {}, {}
    DEC = {}
    for feat in FEATS + CONTEXT:
        x = add_decile(d, feat)
        DEC[feat] = x
        t, agg = monthly(x, ["dec"])
        R["deciles"][feat] = table_rows(t, "decile")
        tt, _ = monthly(x[x.theme != "unknown"], ["theme", "dec"])
        R["deciles_theme"][feat] = table_rows(tt, "theme_decile")
        top = agg.xs(10, level="dec").ex
        bot = agg.xs(1, level="dec").ex
        spread = (top - bot).dropna()
        R["boot"][feat] = {"top_mean_ex": float(top.mean()), "top_ci": block_ci(top.values), "bottom_mean_ex": float(bot.mean()),
                           "spread_mean": float(spread.mean()), "spread_ci": block_ci(spread.values, seed=1), "months": int(len(top))}
        allm = x.groupby("fdate").ex.mean()
        tmr = (top - allm.reindex(top.index)).dropna()
        R["boot"][feat]["top_minus_reporters_mean"] = float(tmr.mean())
        R["boot"][feat]["top_minus_reporters_ci"] = block_ci(tmr.values, seed=11)
        xt = x[(x.theme == "inside") & (x.dec == 10)]
        tn = xt.groupby("symbol").agg(months=("fwd_ret", "size"), mean_ret=("fwd_ret", "mean")).sort_values("months", ascending=False).head(12)
        R["boot"][feat]["inside_top_decile_most_frequent"] = [[i, int(r.months), float(r.mean_ret)] for i, r in tn.iterrows()]
        for part in ("inside", "outside"):
            xa = x[x.theme == part]
            ag = xa.groupby(["fdate", "dec"]).ex.mean().unstack()
            if 10 in ag and 1 in ag:
                R["boot"][feat][f"top_ci_{part}"] = block_ci(ag[10].values, seed=2)
                R["boot"][feat][f"spread_ci_{part}"] = block_ci((ag[10] - ag[1]).values, seed=3)
                R["boot"][feat][f"top_mean_ex_{part}"] = float(ag[10].mean())
                R["boot"][feat][f"spread_mean_{part}"] = float((ag[10] - ag[1]).mean())
        x["year"] = x.fdate.dt.year
        ty, _ = monthly(x[x.dec.isin([1, 10])], ["year", "dec"])
        R["by_year"][feat] = table_rows(ty, "year_decile")
        log(f"deciles {feat}: {len(x):,} rows, {x.fdate.nunique()} cohorts")
    # top-decile excess measured against the theme EW (the brief's success metric), inside the theme only
    R["theme_relative_top_decile"] = {}
    for feat in FEATS:
        x = DEC[feat]
        xi = x[x.theme == "inside"]
        ag = xi.groupby(["fdate", "dec"]).ex_theme.mean().unstack()
        if 10 in ag:
            R["theme_relative_top_decile"][feat] = {"mean_ex_vs_theme_ew": float(ag[10].mean()), "ci": block_ci(ag[10].values, seed=4),
                                                    "months": int(ag[10].notna().sum()), "names_per_month": float(xi[xi.dec == 10].groupby("fdate").size().mean())}

    # ---- Item 1.01 recency buckets (only rows with 8-K coverage)
    k = d[d.cov_8k == 1].copy()
    ds = k.days_since_i101
    k["i101"] = np.select([ds <= 30, ds <= 90, ds <= 365], ["0-30", "31-90", "91-365"], default="none")
    k["i101"] = pd.Categorical(k.i101, ["0-30", "31-90", "91-365", "none"], ordered=True)
    t, agg = monthly(k, ["i101"])
    R["i101"] = table_rows(t, "bucket")
    tt, _ = monthly(k[k.theme != "unknown"], ["theme", "i101"])
    R["i101_theme"] = table_rows(tt, "theme_bucket")
    k["year"] = k.fdate.dt.year
    ty, _ = monthly(k, ["year", "i101"])
    R["i101_by_year"] = table_rows(ty, "year_bucket")
    exm = agg.ex.unstack()
    R["boot"]["i101"] = {"0-30_minus_none_mean": float((exm["0-30"] - exm["none"]).mean()),
                         "0-30_minus_none_ci": block_ci((exm["0-30"] - exm["none"]).values, seed=5),
                         "0-30_ci": block_ci(exm["0-30"].values, seed=6), "31-90_ci": block_ci(exm["31-90"].values, seed=7)}
    for part in ("inside", "outside"):
        e2 = k[k.theme == part].groupby(["fdate", "i101"], observed=True).ex.mean().unstack()
        R["boot"]["i101"][f"0-30_minus_none_ci_{part}"] = block_ci((e2["0-30"] - e2["none"]).values, seed=8)
        R["boot"]["i101"][f"0-30_minus_none_mean_{part}"] = float((e2["0-30"] - e2["none"]).mean())
    log("i101 buckets done")

    # ---- two-way: top-decile RPO growth x top-tercile 12-month momentum
    R["twoway"] = {}
    for mom in ("r_12m", "r_12_1"):
        mt = d.groupby("fdate")[mom].rank(pct=True)
        d["mom_top"] = np.where(mt > 2 / 3, "mom_top3", np.where(mt.notna(), "mom_rest", None))
        x = DEC["rpo_g_yoy"].merge(d[["fdate", "symbol", "mom_top"]], on=["fdate", "symbol"])
        x = x[x.mom_top.notna()]
        x["rpo_top"] = np.where(x.dec == 10, "rpo_top10", "rpo_rest")
        t, agg = monthly(x, ["rpo_top", "mom_top"])
        e = agg.ex.unstack(["rpo_top", "mom_top"])
        diff_top = (e[("rpo_top10", "mom_top3")] - e[("rpo_rest", "mom_top3")])
        diff_rest = (e[("rpo_top10", "mom_rest")] - e[("rpo_rest", "mom_rest")])
        ov = x.groupby("rpo_top").apply(lambda z: (z.mom_top == "mom_top3").mean(), include_groups=False)
        R["twoway"][mom] = {"cells": table_rows(t, "cell"),
                            "rpo_top_minus_rest_within_mom_top3": {"mean": float(diff_top.mean()), "ci": block_ci(diff_top.values, seed=9)},
                            "rpo_top_minus_rest_within_mom_rest": {"mean": float(diff_rest.mean()), "ci": block_ci(diff_rest.values, seed=10)},
                            "share_in_mom_top3": {"rpo_top10": float(ov.get("rpo_top10")), "rpo_rest": float(ov.get("rpo_rest"))},
                            "rank_corr_rpo_g_yoy_vs_mom": float(x.groupby("fdate").apply(lambda z: z.rpo_g_yoy.rank().corr(z[mom].rank()), include_groups=False).mean())}
        R["twoway"][mom]["_md"] = md_table(t, "RPO cell / momentum cell")
    log("two-way done")

    with open(OUT_J + ".tmp", "w") as fh:
        json.dump(rnd({k: v for k, v in R.items()}), fh, indent=1, default=str)
    os.replace(OUT_J + ".tmp", OUT_J)
    write_md(R, d, DEC, k)
    with open(DONE, "w") as fh:
        fh.write(time.strftime("%Y-%m-%d %H:%M:%S") + " ok\n")
    summary(R)


def summary(R):
    """<= 15 lines: top vs bottom decile excess for rpo_g_yoy and the Item 1.01 buckets, inside and outside the theme."""
    def dl(feat, part):
        rows = {tuple(r["theme_decile"]): r for r in R["deciles_theme"][feat]}
        t, b = rows.get((part, 10)), rows.get((part, 1))
        return f"{feat:10s} {part:7s} top-dec ex {100 * t['mean_ex']:+6.1f}% (n/mo {t['names_per_month']:.0f}) | bottom-dec ex {100 * b['mean_ex']:+6.1f}% (n/mo {b['names_per_month']:.0f})"
    print("H1 summary [results/h1_booked_demand_v0.json; excess = 12m fwd return minus cohort EW, month-averaged, 2018-01..2025-09]")
    for part in ("inside", "outside"):
        print(dl("rpo_g_yoy", part))
    bt = R["boot"]["rpo_g_yoy"]
    print(f"rpo_g_yoy all     top-dec ex {100 * bt['top_mean_ex']:+.1f}% CI [{100 * bt['top_ci'][0]:+.1f}, {100 * bt['top_ci'][1]:+.1f}]; top-bottom {100 * bt['spread_mean']:+.1f}% CI [{100 * bt['spread_ci'][0]:+.1f}, {100 * bt['spread_ci'][1]:+.1f}]")
    for part in ("inside", "outside"):
        rows = {tuple(r["theme_bucket"]): r for r in R["i101_theme"]}
        print(f"i101 {part:7s} " + " | ".join(f"{b}: {100 * rows[(part, b)]['mean_ex']:+.1f}% (n/mo {rows[(part, b)]['names_per_month']:.0f})" for b in ["0-30", "31-90", "91-365", "none"]))
    bi = R["boot"]["i101"]
    print(f"i101 all 0-30 minus none {100 * bi['0-30_minus_none_mean']:+.1f}% CI [{100 * bi['0-30_minus_none_ci'][0]:+.1f}, {100 * bi['0-30_minus_none_ci'][1]:+.1f}]")


def verdict(R):
    """Plain-English verdict; every number is read from R (same run), so it cannot drift from the tables."""
    def p(x):
        return f"{100 * x:+.1f}%"

    def ci(c):
        return f"CI {100 * c[0]:+.1f} to {100 * c[1]:+.1f}"
    b = R["boot"]; g = b["rpo_g_yoy"]; a = b["rpo_accel"]; c = b["contract_liab_g_yoy"]; i = b["i101"]; rr = b["rpo_to_rev_ttm"]
    dec = {r["decile"]: r for r in R["deciles"]["rpo_g_yoy"]}
    th = R["theme_relative_top_decile"]
    tw = R["twoway"]["r_12m"]
    it = {tuple(r["theme_bucket"]): r for r in R["i101_theme"]}
    ib = {r["bucket"]: r for r in R["i101"]}
    cov = R["coverage_by_year"]
    ya = [r for r in R["by_year"]["rpo_accel"] if r["year_decile"][1] == 10]
    lines = [
        "## Verdict (read this first)\n",
        f"1. **RPO growth on its own does not rank US stocks.** Top-decile rpo_g_yoy 12-month excess {p(g['top_mean_ex'])} ({ci(g['top_ci'])}); "
        f"top minus bottom {p(g['spread_mean'])} ({ci(g['spread_ci'])}); the fastest-growing decile is not the best (D9 {p(dec[9]['mean_ex'])}, "
        f"D10 {p(dec[10]['mean_ex'])}). H1 in its plain form is not supported univariately.",
        f"2. **Acceleration is the lead, not yet proof.** rpo_accel top decile {p(a['top_mean_ex'])} ({ci(a['top_ci'])}), positive in "
        f"{sum(r['mean_ex'] > 0 for r in ya)} of {len(ya)} cohort years, but only {p(a['top_minus_reporters_mean'])} above all RPO reporters "
        f"({ci(a['top_minus_reporters_ci'])}) and top minus bottom {p(a['spread_mean'])} ({ci(a['spread_ci'])}). Inside the provisional theme its top "
        f"decile beat the theme equal-weight by {p(th['rpo_accel']['mean_ex_vs_theme_ew'])} ({ci(th['rpo_accel']['ci'])}) on only "
        f"{th['rpo_accel']['names_per_month']:.1f} names a month: suggestive only, since about 20 cuts are reported here and one CI clear of zero is expected by chance.",
        f"3. **Contract-liability growth** (about twice RPO's coverage) has a small positive spread: top minus bottom {p(c['spread_mean'])} "
        f"({ci(c['spread_ci'])}), carried by names outside the theme ({p(c['spread_mean_outside'])}, {ci(c['spread_ci_outside'])}); inside the theme "
        f"the sign flips ({p(c['spread_mean_inside'])}). The level of booked coverage (rpo_to_rev_ttm, quarters of revenue already booked) has the "
        f"clearest spread of the RPO family, top minus bottom {p(rr['spread_mean'])} ({ci(rr['spread_ci'])}), likely partly a subscription-business effect.",
        f"4. **Item 1.01 recency is monotone but small:** excess {p(ib['0-30']['mean_ex'])} with a filing in the last 30 days vs {p(ib['none']['mean_ex'])} "
        f"with none in a year (difference {p(i['0-30_minus_none_mean'])}, {ci(i['0-30_minus_none_ci'])}); inside the theme {p(i['0-30_minus_none_mean_inside'])} "
        f"({ci(i['0-30_minus_none_ci_inside'])}), +100% hit rate {100 * it[('inside', '0-30')]['hit100']:.1f}% vs {100 * it[('inside', 'none')]['hit100']:.1f}%. "
        f"Most 1.01 filings are credit agreements; the customer-contract test (value / market cap, counterparty) needs lane R2's deals database.",
        f"5. **No evidence it adds to momentum:** {100 * tw['share_in_mom_top3']['rpo_top10']:.0f}% of RPO-top-decile names sit in the top 12-month-momentum "
        f"tercile (vs {100 * tw['share_in_mom_top3']['rpo_rest']:.0f}% of other reporters; rank correlation {tw['rank_corr_rpo_g_yoy_vs_mom']:+.2f}); inside that "
        f"tercile the RPO top decile adds {p(tw['rpo_top_minus_rest_within_mom_top3']['mean'])} ({ci(tw['rpo_top_minus_rest_within_mom_top3']['ci'])}).",
        f"6. **Coverage limits any RPO screen:** about {100 * cov[2024]['share_rpo']:.0f}% of floored US names and {100 * cov[2024]['theme_share_rpo']:.0f}% of "
        f"theme names report RPO, and rpo_g_yoy starts in 2019. Carry rpo_accel, contract_liab_g_yoy, rpo_to_rev_ttm and the 1.01 recency buckets into "
        f"the walk-forward (lane M) as candidate features beside momentum; do not rank on RPO growth alone.\n",
    ]
    return "\n".join(lines)


def write_md(R, d, DEC, k):
    L = []
    s = R["sample"]
    L.append("# H1 booked demand v0 - univariate value of the US booked-demand + 8-K layer\n")
    L.append("<!-- VERDICT -->\n")
    L.append(f"Sources: [B] `data/booked_demand_us.parquet` (built by `code/build_booked_demand_us.py`, dictionary `docs/FEATURES_B_us.md`); "
             f"[G] `growth-model/data/dataset_deep_v4a.parquet` (fwd_ret = 252-session forward price return, y100/y150, r_12m, r_12_1, log_dv, log_price); "
             f"[U] `sp500-dashboard/data/universe.csv` (industry; today's labels, not point-in-time). Generated by `code/eval_h1_booked_demand_v0.py`; "
             f"every number below is from [B]x[G]x[U] and is repeated in `results/h1_booked_demand_v0.json`.\n")
    L.append(f"Sample: US month-end cohorts {s['cohorts'][0]} -> {s['cohorts'][1]} ({s['months']} cohorts, {s['rows']:,} floored rows, {s['symbols']:,} symbols), "
             f"floor {s['floor']}. Excess = 12-month forward return minus the equal-weight mean of all floored names in the cohort. Means and hit "
             f"rates average the cohorts (each month counts once); medians pool rows; deciles are formed inside each cohort among floored names with "
             f"the feature (cohorts with < {MIN_N} such names skipped). CIs: circular month-block bootstrap, 12-month blocks, {B_DRAWS} draws. No model fitted.\n")
    b = R["base_rates_all_floored"][0]
    L.append(f"Base rates, all floored names [G]: mean 12m return {100 * b['mean_ret']:+.1f}%, median {100 * b['median_ret']:+.1f}%, "
             f"hit +50% {100 * b['hit50']:.1f}%, +100% {100 * b['hit100']:.1f}%, +150% {100 * b['hit150']:.1f}%.\n")
    L.append("## 1. Coverage (honest denominators) [B]x[G]\n")
    cols = ["floored_names_per_month", "share_rpo", "share_rpo_g_yoy", "share_rpo_accel", "share_contract_liab_g_yoy", "share_defrev_g_yoy",
            "share_cov_8k", "share_any_i101_365_of_covered", "theme_names_per_month", "theme_share_rpo"]
    L.append("| year | " + " | ".join(c.replace("share_", "% ") for c in cols) + " |\n|---" + "|---" * len(cols) + "|")
    for y, r in R["coverage_by_year"].items():
        L.append(f"| {y} | " + " | ".join((f"{r[c]:.0f}" if "per_month" in c else f"{100 * r[c]:.0f}") if r.get(c) is not None else "-" for c in cols) + " |")
    th = R["theme"]
    L.append(f"\nRPO is reported by roughly one floored US name in five (mostly software, services and contract manufacturers); rpo_g_yoy needs two "
             f"years of ASC 606 disclosure so it starts in 2019. Item 1.01 is common: about half of covered names file one in any 12 months, most "
             f"of them financing agreements, so it is a noisy proxy for customer contracts.\n")
    L.append("## 2. Provisional theme universe [U]\n")
    L.append("Industry strings used (substring match on: " + ", ".join(f"'{p}'" for p in THEME_PATTERNS) + "):\n")
    L.append("; ".join(f"{k} ({v} US)" for k, v in th["us_names_by_string"].items()) + ".\n")
    L.append("Matched but excluded (consumer/retail/storage-REIT, not the bottleneck chain): " + "; ".join(th["strings_excluded"]) + ".\n")
    L.append("Known misses of a string rule: VST and CEG are 'Electric Utilities', IREN 'Capital Markets', NBIS 'Packaged Software', miners/hosts "
             "'Data Processing Services' (with payroll/payment processors); membership is today's label, not point-in-time.\n")
    L.append("## 3. Deciles of booked-demand growth (all floored names with the feature) [B]x[G]\n")
    for feat in FEATS + CONTEXT:
        t = pd.DataFrame(R["deciles"][feat]).set_index("decile")
        bt = R["boot"][feat]
        L.append(f"### {feat}{' (context)' if feat in CONTEXT else ''}\n")
        L.append(f"Top-decile mean excess {100 * bt['top_mean_ex']:+.1f}% (95% CI {100 * bt['top_ci'][0]:+.1f} to {100 * bt['top_ci'][1]:+.1f}); "
                 f"top minus bottom {100 * bt['spread_mean']:+.1f}% (CI {100 * bt['spread_ci'][0]:+.1f} to {100 * bt['spread_ci'][1]:+.1f}); "
                 f"top minus all names with the feature {100 * bt['top_minus_reporters_mean']:+.1f}% (CI {100 * bt['top_minus_reporters_ci'][0]:+.1f} to "
                 f"{100 * bt['top_minus_reporters_ci'][1]:+.1f}); {bt['months']} cohorts.\n")
        if feat in FEATS:
            L.append(md_table(t, "decile") + "\n")
    L.append("## 4. Inside vs outside the theme universe (global deciles split by membership) [B]x[G]x[U]\n")
    for feat in FEATS:
        t = pd.DataFrame(R["deciles_theme"][feat])
        t["theme"] = t.theme_decile.str[0]; t["dec"] = t.theme_decile.str[1]
        t = t[t.dec.isin([1, 2, 9, 10])].set_index(["theme", "dec"]).drop(columns="theme_decile").sort_index()
        bt = R["boot"][feat]
        L.append(f"### {feat}\n")
        L.append(f"Inside: top-decile excess {100 * bt.get('top_mean_ex_inside', np.nan):+.1f}% (CI {100 * bt.get('top_ci_inside', [np.nan] * 2)[0]:+.1f} to "
                 f"{100 * bt.get('top_ci_inside', [np.nan] * 2)[1]:+.1f}), top minus bottom {100 * bt.get('spread_mean_inside', np.nan):+.1f}% "
                 f"(CI {100 * bt.get('spread_ci_inside', [np.nan] * 2)[0]:+.1f} to {100 * bt.get('spread_ci_inside', [np.nan] * 2)[1]:+.1f}). "
                 f"Outside: top-decile excess {100 * bt.get('top_mean_ex_outside', np.nan):+.1f}% (CI {100 * bt.get('top_ci_outside', [np.nan] * 2)[0]:+.1f} to "
                 f"{100 * bt.get('top_ci_outside', [np.nan] * 2)[1]:+.1f}), top minus bottom {100 * bt.get('spread_mean_outside', np.nan):+.1f}% "
                 f"(CI {100 * bt.get('spread_ci_outside', [np.nan] * 2)[0]:+.1f} to {100 * bt.get('spread_ci_outside', [np.nan] * 2)[1]:+.1f}).")
        tr = R["theme_relative_top_decile"].get(feat)
        if tr:
            L.append(f" Inside-theme top decile vs the theme EW (the brief's s5 yardstick): {100 * tr['mean_ex_vs_theme_ew']:+.1f}% "
                     f"(CI {100 * tr['ci'][0]:+.1f} to {100 * tr['ci'][1]:+.1f}; {tr['names_per_month']:.1f} names/month).\n")
        L.append("Most frequent inside-theme top-decile names (months in D10, mean 12m return): " +
                 ", ".join(f"{a} ({m}, {100 * r:+.0f}%)" for a, m, r in bt["inside_top_decile_most_frequent"]) + ".\n")
        L.append(md_table(t, "theme / decile") + "\n")
    L.append("## 5. Item 1.01 (material definitive agreement) recency buckets, names with 8-K coverage [B]x[G]\n")
    t = pd.DataFrame(R["i101"]).set_index("bucket")
    bi = R["boot"]["i101"]
    L.append(f"0-30 days minus none: {100 * bi['0-30_minus_none_mean']:+.1f}% (CI {100 * bi['0-30_minus_none_ci'][0]:+.1f} to {100 * bi['0-30_minus_none_ci'][1]:+.1f}); "
             f"inside theme {100 * bi['0-30_minus_none_mean_inside']:+.1f}% (CI {100 * bi['0-30_minus_none_ci_inside'][0]:+.1f} to {100 * bi['0-30_minus_none_ci_inside'][1]:+.1f}); "
             f"outside {100 * bi['0-30_minus_none_mean_outside']:+.1f}% (CI {100 * bi['0-30_minus_none_ci_outside'][0]:+.1f} to {100 * bi['0-30_minus_none_ci_outside'][1]:+.1f}).\n")
    L.append(md_table(t, "bucket") + "\n")
    t = pd.DataFrame(R["i101_theme"])
    t["theme"] = t.theme_bucket.str[0]; t["b"] = t.theme_bucket.str[1]
    L.append(md_table(t.set_index(["theme", "b"]).drop(columns="theme_bucket"), "theme / bucket") + "\n")
    L.append("## 6. By cohort year [B]x[G]\n")
    L.append("Mean excess of the top (D10) and bottom (D1) deciles, and the Item 1.01 0-30-day and none buckets, per cohort year (names per month in brackets).\n")
    yrs = sorted({r["year_decile"][0] for r in R["by_year"]["rpo_g_yoy"]} | {r["year_bucket"][0] for r in R["i101_by_year"]})
    hdr = "| year | " + " | ".join(f"{f} D10 | {f} D1" for f in FEATS) + " | i101 0-30 | i101 none |"
    L.append(hdr + "\n|---" + "|---" * (2 * len(FEATS) + 2) + "|")
    for y in yrs:
        cells = []
        for f in FEATS:
            rr = {tuple(r["year_decile"]): r for r in R["by_year"][f]}
            for dd in (10, 1):
                r = rr.get((y, dd))
                cells.append(f"{100 * r['mean_ex']:+.0f}% ({r['names_per_month']:.0f})" if r else "-")
        ri = {tuple(r["year_bucket"]): r for r in R["i101_by_year"]}
        for bb in ("0-30", "none"):
            r = ri.get((y, bb))
            cells.append(f"{100 * r['mean_ex']:+.0f}% ({r['names_per_month']:.0f})" if r else "-")
        L.append(f"| {y} | " + " | ".join(cells) + " |")
    L.append("\n## 7. Does booked demand add to momentum? top-decile rpo_g_yoy x top-tercile 12-month momentum [B]x[G]\n")
    for mom in ("r_12m", "r_12_1"):
        tw = R["twoway"][mom]
        L.append(f"### momentum = {mom} (tercile within the cohort's floored names)\n")
        L.append(f"Share of RPO-top-decile names in the top momentum tercile {100 * tw['share_in_mom_top3']['rpo_top10']:.0f}% vs "
                 f"{100 * tw['share_in_mom_top3']['rpo_rest']:.0f}% for the other RPO reporters; mean monthly rank correlation of rpo_g_yoy with {mom} "
                 f"{tw['rank_corr_rpo_g_yoy_vs_mom']:+.2f}. Within the top momentum tercile, RPO top decile minus the rest: "
                 f"{100 * tw['rpo_top_minus_rest_within_mom_top3']['mean']:+.1f}% (CI {100 * tw['rpo_top_minus_rest_within_mom_top3']['ci'][0]:+.1f} to "
                 f"{100 * tw['rpo_top_minus_rest_within_mom_top3']['ci'][1]:+.1f}); within the rest: {100 * tw['rpo_top_minus_rest_within_mom_rest']['mean']:+.1f}% "
                 f"(CI {100 * tw['rpo_top_minus_rest_within_mom_rest']['ci'][0]:+.1f} to {100 * tw['rpo_top_minus_rest_within_mom_rest']['ci'][1]:+.1f}).\n")
        L.append(tw["_md"] + "\n")
    L.append("## 8. Caveats\n")
    L.append("- [G] is the growth-model current-listing panel (few delisted names), so absolute returns are survivor-inflated; decile and bucket "
             "differences are less affected. Labels are price returns (no dividends).\n"
             "- Overlapping 12-month labels on monthly cohorts: only the block-bootstrap CIs are meaningful, not row counts.\n"
             "- The price floor uses the split-adjusted price in [G] (later splits push early prices down, so a few early rows of later-split names fall below $5).\n"
             "- Theme membership is today's industry label; RPO coverage is about one name in five and tilted to software/services, so the theme "
             "results rest on few names per month.\n"
             "- Item 1.01 is not filtered for contract type (credit agreements dominate); the deal-size and counterparty test of H1 needs lane R2's deals database.\n")
    txt = "\n".join(L).replace("<!-- VERDICT -->", verdict(R))
    with open(OUT_M + ".tmp", "w") as fh:
        fh.write(txt)
    os.replace(OUT_M + ".tmp", OUT_M)


if __name__ == "__main__":
    try:
        if os.path.exists(DONE):
            os.remove(DONE)
        main()
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
