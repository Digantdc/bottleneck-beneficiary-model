#!/usr/bin/env python3
"""Independent validation V1 (Bottleneck Beneficiary Model, decision v1) - shared helpers.
Offline, pandas/numpy only. Reads repo data read-only; writes only under validation/v1/out/.
Conventions (stated once, used everywhere):
  * month m = calendar month of the panel's month-end fdate (dataset_deep_v4a, last trading day of the month).
  * spell membership: entry_month <= m < exit_month (exit null = still a member); identical to wf_theme.py's
    `fdate >= entry_month & fdate <= exit_month(first day)` on month-end fdates.
  * floor (developer's rule): exp(log_dv) >= 1e7 and exp(log_price) >= 5; market = all floored US rows of the panel with fwd_ret.
  * fwd_ret = 252-trading-day forward close-to-close return (growth-model build_dataset.py line 137).
"""
import json, os
import numpy as np, pandas as pd

ROOT = os.path.expanduser("~/Trading View/bottleneck-beneficiary-model")
GM = os.path.expanduser("~/Trading View/growth-model")
PX = os.path.join(GM, "data", "dataset_deep_v4a.parquet")
OUT = os.path.join(ROOT, "validation", "v1", "out")
os.makedirs(OUT, exist_ok=True)
SEED = 7
CLAIM_START, CLAIM_END = pd.Period("2016-01", "M"), pd.Period("2025-09", "M")
PANEL_END = pd.Period("2026-10", "M")
CORE_THEMES = ["ai_buildout_core", "power", "memory", "packaging_optics", "cooling", "capacity", "pivot"]


def load_px(extra=()):
    cols = ["fdate", "symbol", "fwd_ret", "log_dv", "log_price"] + [c for c in extra if c not in ("fdate", "symbol", "fwd_ret", "log_dv", "log_price")]
    px = pd.read_parquet(PX, columns=cols)
    px = px[px.fdate >= "2015-01-01"].copy()
    px["m"] = px.fdate.dt.to_period("M")
    px["floored"] = (np.exp(px.log_dv.astype("float64")) >= 1e7) & (np.exp(px.log_price.astype("float64")) >= 5)
    return px


def expand_spells(sp, end=PANEL_END):
    """spells (symbol|cik, entry_month 'YYYY-MM', exit_month 'YYYY-MM'|None) -> DataFrame(key, m) of member months, [entry, exit)."""
    key = "symbol" if "symbol" in sp.columns else "cik"
    rows = []
    for k, en, ex in zip(sp[key].values, sp.entry_month.values, sp.exit_month.values):
        a = pd.Period(str(en), "M")
        b = (pd.Period(str(ex), "M") - 1) if (ex is not None and not (isinstance(ex, float) and np.isnan(ex)) and str(ex) not in ("None", "NaT", "nan")) else end
        if b < a:
            continue
        for p in pd.period_range(a, b, freq="M"):
            rows.append((k, p))
    out = pd.DataFrame(rows, columns=[key, "m"]).drop_duplicates()
    return out


def quarterly_flags_to_months(q, themes, end=PANEL_END):
    """theme_evidence_quarterly rows (theme, symbol, quarter_end 'YYYY-MM', member) for `themes` -> (symbol, m) member months.
    A quarter-end flag holds for that month and the next two (until the next quarter-end evaluation)."""
    s = q[q.theme.isin(themes) & q.member].copy()
    s["qe"] = pd.PeriodIndex(s.quarter_end, freq="M")
    rows = set()
    for sym, qe in zip(s.symbol.values, s.qe.values):
        for k in range(3):
            p = qe + k
            if p <= end:
                rows.add((sym, p))
    return pd.DataFrame(sorted(rows), columns=["symbol", "m"])


def boot_iid(v, nb=300, seed=SEED):
    """harness-style CI: months resampled independently (wf_theme.boot_ci)."""
    v = np.asarray(pd.Series(v).dropna().values, float)
    rng = np.random.default_rng(seed)
    b = [v[rng.choice(len(v), len(v))].mean() for _ in range(nb)]
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def boot_block(v, block=12, nb=5000, seed=SEED):
    """moving-block bootstrap over months (circular), block = label horizon (12) so overlapping 12m windows stay together."""
    v = np.asarray(pd.Series(v).dropna().values, float)
    n = len(v)
    rng = np.random.default_rng(seed)
    nblk = int(np.ceil(n / block))
    vv = np.concatenate([v, v[:block]])
    starts = rng.integers(0, n, size=(nb, nblk))
    idx = (starts[:, :, None] + np.arange(block)[None, None, :]).reshape(nb, -1)[:, :n]
    means = vv[idx].mean(axis=1)
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def nw_t(v, lags=12):
    """Newey-West (Bartlett) t-stat of the mean of a monthly series."""
    v = np.asarray(pd.Series(v).dropna().values, float)
    n = len(v); e = v - v.mean()
    g0 = (e * e).sum() / n
    s = g0
    for L in range(1, lags + 1):
        w = 1 - L / (lags + 1)
        s += 2 * w * (e[L:] * e[:-L]).sum() / n
    se = np.sqrt(s / n)
    return float(v.mean() / se) if se > 0 else float("nan")


def annual_cohort_test(monthly: pd.Series):
    """Non-overlapping test: for each calendar-month offset, take one formation month per year (independent 12m windows),
    mean and t (n-1 df) across years. Returns per-offset list and summary."""
    s = monthly.dropna()
    res = []
    for mo in range(1, 13):
        x = s[[p.month == mo for p in s.index]]
        if len(x) < 5:
            continue
        mu = x.mean(); sd = x.std(ddof=1); t = mu / (sd / np.sqrt(len(x))) if sd > 0 else float("nan")
        res.append({"month": mo, "n_years": int(len(x)), "mean_pp": round(float(mu) * 100, 2), "t": round(float(t), 2), "share_pos": round(float((x > 0).mean()), 2)})
    ts = [r["t"] for r in res]
    return {"per_offset": res, "t_min": min(ts), "t_median": float(np.median(ts)), "t_max": max(ts),
            "mean_pp_min": min(r["mean_pp"] for r in res), "mean_pp_max": max(r["mean_pp"] for r in res)}


def summarize(monthly: pd.Series, label=""):
    """monthly: Series indexed by Period('M') of a difference in decimal returns -> dict in pp."""
    s = monthly.dropna().sort_index()
    if len(s) < 12:
        return {"label": label, "n_months": int(len(s)), "pooled_pp": (round(float(s.mean()) * 100, 2) if len(s) else None),
                "note": "fewer than 12 months - not summarised", "ci_block12_pp": [None, None], "ci_iid300_pp": [None, None], "by_year_pp": {}}
    yrs = pd.Series(s.values, index=[p.year for p in s.index])
    by_year = yrs.groupby(level=0).mean()
    out = {"label": label, "n_months": int(len(s)), "first": str(s.index.min()), "last": str(s.index.max()),
           "pooled_pp": round(float(s.mean()) * 100, 2),
           "ci_iid300_pp": [round(c * 100, 2) for c in boot_iid(s.values, 300)],
           "ci_iid10k_pp": [round(c * 100, 2) for c in boot_iid(s.values, 10000)],
           "ci_block12_pp": [round(c * 100, 2) for c in boot_block(s.values, 12, 5000)],
           "nw_t_lag12": round(nw_t(s.values, 12), 2),
           "by_year_pp": {int(y): round(float(v) * 100, 1) for y, v in by_year.items()},
           "years_positive": int((by_year > 0).sum()), "n_years": int(len(by_year)),
           "median_year_pp": round(float(by_year.median()) * 100, 1)}
    return out


def dump(name, obj):
    p = os.path.join(OUT, name)
    with open(p, "w") as f:
        json.dump(obj, f, indent=1, default=str)
    return p
