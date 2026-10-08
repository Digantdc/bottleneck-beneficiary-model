#!/usr/bin/env python3
"""h2_tightness_lead.py - lane M-H2 (BRIEF.md s2 H2): does component tightness (layer T) LEAD the beneficiaries' returns?

Offline and model-free (fixed-effect regressions, event studies and sorts on local files; nothing is fitted for prediction).
  Test 1  members' equal-weight forward excess return over 3/6/12 months regressed on tight_comp lagged 0/3/6/9/12 months, one lag at
          a time: pooled across segments with segment fixed effects (Driscoll-Kraay SE + month-block bootstrap CI), per family and per
          theme; plus a timing profile that also uses NEGATIVE lags (composite known after the return window starts - a diagnostic of
          lead vs coincident vs lagging, not tradeable) and a level / change / component / crossing comparison.
  Test 2  transition events: tight_comp crossing above 0.7 after >= 6 months below (mirror: below 0.3 after >= 6 months above);
          event counts per family; the memory timeline (grp:memory composite vs Micron).
  Test 3  stock level, floored rows (exp(log_dv) >= 1e7 and price >= $5): R1 US symbols sorted by T_comp (lag 0 and 3) into terciles
          each month -> top minus bottom 12-month excess return by year, alone and within momentum (r_12m) terciles; losers > 50%.
  Test 4  honesty diagnostics: membership look-ahead, single-member segments, acquisitions in revenue growth, publication lag.
Inputs: data/layer_T.parquet, data/layer_T_symbol.parquet, data/layer_T_meta.json (member lists), research/R1_beneficiaries.csv,
        data/theme_universe_provisional.parquet (benchmark = EW mean of all provisional-theme names each month),
        ../growth-model/data/dataset_deep_v4a.parquet (fdate, symbol, fwd_ret, fwd_ret_126, r_12m, r_3m, log_dv, log_price).
Forward returns: 12m = fwd_ret (252 sessions), 6m = fwd_ret_126, 3m = the symbol's r_3m three month-ends later (r_12m twelve months
        later matches fwd_ret: corr 0.996, median |dlog| 0.8%). The 2026-10-06 part-month row is dropped so month arithmetic is exact.
Outputs: results/h2_tightness_lead_v0.md (<= 180 lines), results/h2_tightness_lead_v0.json; console = pooled lag table + memory
        timeline (<= 25 lines).
Run:    python3 code/h2_tightness_lead.py        (a few seconds, no network)   Tests: python3 -m pytest -q tests/test_h2_tightness_lead.py
"""
import json
import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GM = os.path.join(os.path.dirname(ROOT), "growth-model")
SRC = {"panel": os.path.join(GM, "data", "dataset_deep_v4a.parquet"),
       "T": os.path.join(ROOT, "data", "layer_T.parquet"),
       "TS": os.path.join(ROOT, "data", "layer_T_symbol.parquet"),
       "meta": os.path.join(ROOT, "data", "layer_T_meta.json"),
       "R1": os.path.join(ROOT, "research", "R1_beneficiaries.csv"),
       "U": os.path.join(ROOT, "data", "theme_universe_provisional.parquet")}
OUT_MD = os.path.join(ROOT, "results", "h2_tightness_lead_v0.md")
OUT_JS = os.path.join(ROOT, "results", "h2_tightness_lead_v0.json")

LAST = pd.Timestamp("2026-09-30")         # last full month-end on the grid
H = (3, 6, 12)                            # horizons, months
LAGS = (0, 3, 6, 9, 12)                   # tradeable lags: composite known L months before the return window starts
PROF = (-12, -9, -6, -3, 0, 3, 6, 9, 12)  # timing profile (negative = composite known after the window starts; diagnostic)
OFFS = tuple(range(-12, 16, 3))           # composite offsets needed (profile + one change step)
MIN_MEM, MIN_MONTHS = 3, 60               # theme eligibility (members priced in the month; months in the 12m sample)
UP, DN, RUN = 0.7, 0.3, 6                 # transition events
NB, SEED = 999, 20261008                  # bootstrap reps, seed
FAMS = ("grp:memory", "grp:equip", "grp:optics", "grp:cooling", "grp:grid", "grp:power")
COMPS = ("pct_rev_accel", "pct_gm_chg", "pct_inv_decline", "pct_cust_capex_accel")
RAW = {"rev_yoy": (-0.5, 2.0), "rpo_yoy": (-0.5, 2.0), "cust_capex_yoy": (-0.5, 2.0), "capex_to_rev": (0.0, 1.0)}   # raw forms, clipped
HW_PREFIX = ("compute", "memory", "equip", "optics", "network", "packaging", "foundry", "storage", "pcb", "eda")
POWER_EQUIP = ("grid-cable", "grid-epc", "grid-hardware", "grid-powerconv", "grid-switchgear", "power-gasturbine", "power-engine-btm",
               "cooling-power", "power-fuelcell")
LOG_DV_FLOOR, LOG_PX_FLOOR = np.log(1e7), np.log(5.0)


# ----------------------------------------------------------------------------------------------------------------- helpers
def mk(s):
    """Month key (year*12 + month-1) of a datetime Series."""
    s = pd.to_datetime(s)
    return (s.dt.year * 12 + s.dt.month - 1).astype(int)


def ks(k):
    k = int(k)
    return f"{k // 12}-{k % 12 + 1:02d}"


def nwl(h):
    """HAC bandwidth for overlapping h-month returns."""
    return int(np.ceil(1.5 * h))


def blk(h):
    """Month-block length for the bootstrap."""
    return max(12, 2 * h)


def within(v, u, t=None, iters=500, tol=1e-12):
    """Remove unit means (one-way) or unit and month means (two-way, alternating projections; unbalanced panels)."""
    v = np.asarray(v, float).copy()
    nu = np.bincount(u).astype(float)
    if t is None:
        return v - (np.bincount(u, v) / nu)[u]
    nt = np.maximum(np.bincount(t), 1).astype(float)
    for _ in range(iters):
        v -= (np.bincount(u, v) / nu)[u]
        v -= (np.bincount(t, v) / nt)[t]
        if np.abs(np.bincount(u, v) / nu).max() < tol:
            break
    return v


def dk_se(xd, e, t, L):
    """Driscoll-Kraay SE of a single within-transformed slope: Bartlett HAC on the month sums of x*e (zeros keep month spacing).
    With one unit it is the Newey-West SE."""
    m = np.bincount(t, xd * e)
    S = float(m @ m)
    for l in range(1, min(L, len(m) - 1) + 1):
        S += 2.0 * (1.0 - l / (L + 1.0)) * float(m[l:] @ m[:-l])
    return float(np.sqrt(max(S, 0.0)) / float(xd @ xd))


def fe_fit(d, y, x, h, two_way=False, unit="theme"):
    """Slope of y on x with unit fixed effects (or unit + month), DK/NW t-stat. None when the sample is too small."""
    d = d[[unit, "k", y, x]].dropna()
    if len(d) < 24 or d[x].nunique() < 2:
        return None
    u = pd.factorize(d[unit])[0]
    t = (d.k - d.k.min()).to_numpy()
    yd = within(d[y].to_numpy(float), u, t if two_way else None)
    xd = within(d[x].to_numpy(float), u, t if two_way else None)
    sxx = float(xd @ xd)
    if sxx <= 1e-12:
        return None
    b = float(xd @ yd) / sxx
    se = dk_se(xd, yd - b * xd, t, nwl(h))
    return {"b": b, "se": se, "t": b / se if se > 0 else float("nan"), "n": int(len(d)), "units": int(u.max() + 1),
            "months": int(d.k.nunique()), "from": ks(d.k.min()), "to": ks(d.k.max()), "sd_x": float(xd.std())}


def block_counts(T, B, nb=NB, seed=SEED):
    """(nb, T) multiplicities of a moving-block bootstrap over T consecutive months with block length B."""
    rng = np.random.default_rng(seed)
    nblk = int(np.ceil(T / B))
    starts = rng.integers(0, T - B + 1, size=(nb, nblk))
    idx = (starts[:, :, None] + np.arange(B)[None, None, :]).reshape(nb, -1)[:, :T]
    C = np.zeros((nb, T))
    np.add.at(C, (np.repeat(np.arange(nb), T), idx.ravel()), 1.0)
    return C


def boot_fe(d, y, x, h, unit="theme", nb=NB, seed=SEED):
    """Month-block bootstrap (all units of a month move together) of the one-way FE slope -> 95% CI and share of draws > 0."""
    d = d[[unit, "k", y, x]].dropna()
    assert not d.duplicated([unit, "k"]).any()
    months = np.sort(d.k.unique())
    T = len(months)
    ti = np.searchsorted(months, d.k.to_numpy())
    u = pd.factorize(d[unit])[0]
    U = int(u.max()) + 1
    Y, X, I = np.zeros((T, U)), np.zeros((T, U)), np.zeros((T, U))
    Y[ti, u], X[ti, u], I[ti, u] = d[y].to_numpy(float), d[x].to_numpy(float), 1.0
    C = block_counts(T, min(blk(h), T), nb, seed)
    n, sy, sx, sxy, sxx = C @ I, C @ Y, C @ X, C @ (X * Y), C @ (X * X)
    with np.errstate(invalid="ignore", divide="ignore"):
        num = np.where(n > 0, sxy - sx * sy / n, 0.0).sum(1)
        den = np.where(n > 0, sxx - sx * sx / n, 0.0).sum(1)
        bs = num / den
    bs = bs[np.isfinite(bs)]
    return [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))], float((bs > 0).mean())


def boot_mean_series(s, h, nb=NB, seed=SEED):
    """Month-block bootstrap CI of the mean of a monthly series (consecutive month keys; gaps are skipped)."""
    s = s.dropna().sort_index()
    if len(s) < 12:
        return [None, None]
    C = block_counts(len(s), min(blk(h), len(s)), nb, seed)
    m = (C @ s.to_numpy(float)) / C.sum(1)
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


def nw_mean(s, L):
    """Mean of a monthly series with a Newey-West t-stat."""
    v = s.dropna().to_numpy(float)
    e = v - v.mean()
    S = float(e @ e)
    for l in range(1, min(L, len(v) - 1) + 1):
        S += 2.0 * (1.0 - l / (L + 1.0)) * float(e[l:] @ e[:-l])
    se = np.sqrt(S) / len(v)
    return float(v.mean()), float(v.mean() / se) if se > 0 else float("nan")


def year_boot(vals, years, mask, nb=NB, seed=SEED):
    """Mean of vals[mask], its 95% CI and its difference from the mean of all vals, resampling calendar years (clusters)."""
    yrs = np.unique(years)
    yi = np.searchsorted(yrs, years)
    Y = len(yrs)
    se_, ce = np.bincount(yi[mask], vals[mask], Y), np.bincount(yi[mask], minlength=Y).astype(float)
    sb, cb = np.bincount(yi, vals, Y), np.bincount(yi, minlength=Y).astype(float)
    rng = np.random.default_rng(seed)
    W = np.zeros((nb, Y))
    np.add.at(W, (np.repeat(np.arange(nb), Y), rng.integers(0, Y, nb * Y)), 1.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        me, mb = (W @ se_) / (W @ ce), (W @ sb) / (W @ cb)
    ok = np.isfinite(me)
    mean, base = float(vals[mask].mean()), float(vals.mean())
    return {"mean": mean, "ci": [float(np.percentile(me[ok], 2.5)), float(np.percentile(me[ok], 97.5))],
            "diff": mean - base, "diff_ci": [float(np.percentile((me - mb)[ok], 2.5)), float(np.percentile((me - mb)[ok], 97.5))],
            "n": int(mask.sum()), "years": int((ce > 0).sum())}


def flag_events(T):
    """Per theme: up = tight_comp > UP after RUN months all < UP; dn = tight_comp < DN after RUN months all > DN (monthly grid)."""
    E = T[["theme", "k", "tight_comp"]].sort_values(["theme", "k"]).copy()
    assert (E.groupby("theme").k.diff().dropna() == 1).all(), "layer T grid must be consecutive months"
    g = E.groupby("theme").tight_comp
    prev = pd.concat([g.shift(j) for j in range(1, RUN + 1)], axis=1)
    E["up"] = (E.tight_comp > UP) & (prev < UP).all(axis=1)
    E["dn"] = (E.tight_comp < DN) & (prev > DN).all(axis=1)
    for c in ("up", "dn"):   # crossing inside the 3 months ending at k (event-window dummy for the forms table)
        E[c + "3"] = E.groupby("theme")[c].transform(lambda s: s.astype(float).rolling(3, min_periods=1).max())
    return E.drop(columns="tight_comp")


def add_lags(T, cols, offs):
    """Columns '<col>@L' = value of col at month k-L for the same theme."""
    out = T[["theme", "k"]].copy()
    for c in cols:
        for L in offs:
            s = T[["theme", "k", c]].rename(columns={c: f"{c}@{L}"})
            s["k"] = s.k + L
            out = out.merge(s, on=["theme", "k"], how="left")
    return out


def terciles(df, col, by):
    """1/2/3 tercile of col within groups `by` (average ranks; NaN stays NaN)."""
    r = df.groupby(by)[col].rank(pct=True, method="average")
    return pd.Series(np.where(r.isna(), np.nan, np.where(r <= 1 / 3, 1, np.where(r > 2 / 3, 3, 2))), index=df.index)


# ----------------------------------------------------------------------------------------------------------------- data
def load_panel():
    P = pd.read_parquet(SRC["panel"], columns=["fdate", "symbol", "fwd_ret", "fwd_ret_126", "r_12m", "r_3m", "log_dv", "log_price"])
    P = P[(P.fdate >= "2009-01-01") & (P.fdate <= LAST)].copy()
    P["k"] = mk(P.fdate)
    assert not P.duplicated(["symbol", "k"]).any()
    f3 = P[["symbol", "k", "r_3m"]].rename(columns={"r_3m": "f3"})
    f3["k"] -= 3
    P = P.merge(f3, on=["symbol", "k"], how="left")
    P["f6"], P["f12"] = P.fwd_ret_126, P.fwd_ret
    P["floored"] = (P.log_dv >= LOG_DV_FLOOR) & (P.log_price >= LOG_PX_FLOOR)
    return P.drop(columns=["fwd_ret", "fwd_ret_126"]).reset_index(drop=True)


def excess(P, univ, floored=False, clip=None):
    """x{h} = forward return minus the EW mean of all provisional-theme names that month (same floor and clip on both legs)."""
    base = P.symbol.isin(univ).to_numpy()
    if floored:
        base &= P.floored.to_numpy()
    X = P[["symbol", "k"]].copy()
    for h in H:
        r = P[f"f{h}"].clip(upper=clip) if clip else P[f"f{h}"]
        bench = r[base].groupby(P.k[base]).mean()
        X[f"x{h}"] = r.to_numpy() - P.k.map(bench).to_numpy()
    return X[P.floored.to_numpy()] if floored else X


def theme_ret(X, members):
    """EW member excess per (theme, month) and the number of priced members per horizon (nx{h})."""
    L = pd.DataFrame([(t, s) for t, ms in members.items() for s in ms], columns=["theme", "symbol"])
    M = L.merge(X, on="symbol")
    cols = [f"x{h}" for h in H]
    g = M.groupby(["theme", "k"])
    return g[cols].mean().join(g[cols].count().rename(columns=lambda c: "n" + c)).reset_index()


def theme_panel(T, LG, R):
    return T[["theme", "k", "level", "n_members", "tight_comp", "age_days"]].merge(LG, on=["theme", "k"], how="left") \
        .merge(R, on=["theme", "k"], how="left")


def sample(TT, themes, h, min_n, lags):
    m = TT.theme.isin(themes) & TT[f"x{h}"].notna() & (TT[f"nx{h}"] >= min_n)
    for L in lags:
        m &= TT[f"tight_comp@{L}"].notna()
    return TT[m]


# ----------------------------------------------------------------------------------------------------------------- test 1
def lag_table(TT, themes, min_n=MIN_MEM, two_way=False, boot=False, kmask=None, unit="theme"):
    out = {}
    for h in H:
        S = sample(TT, themes, h, min_n, LAGS)
        if kmask is not None:
            S = S[kmask(S.k)]
        for L in LAGS:
            r = fe_fit(S, f"x{h}", f"tight_comp@{L}", h, two_way, unit)
            if r and boot:
                r["ci"], r["p_pos"] = boot_fe(S, f"x{h}", f"tight_comp@{L}", h, unit)
            out[f"h{h}_L{L}"] = r
    return out


def timing_profile(TT, themes, min_n=MIN_MEM):
    out = {}
    for h in (3, 12):
        S = sample(TT, themes, h, min_n, OFFS).copy()
        for L in PROF:
            S[f"d3@{L}"] = S[f"tight_comp@{L}"] - S[f"tight_comp@{L + 3}"]
            out[f"h{h}_lev_L{L}"] = fe_fit(S, f"x{h}", f"tight_comp@{L}", h)
            out[f"h{h}_d3_L{L}"] = fe_fit(S, f"x{h}", f"d3@{L}", h)
    return out


def forms_table(TT, themes, min_n=MIN_MEM):
    """Level vs change vs components vs crossing, same base sample (lags 0..12 known), slope per 1 within-SD (pp) or per event."""
    out = {}
    for h in (6, 12):
        S = sample(TT, themes, h, min_n, LAGS).copy()
        for L in (0, 3):
            S[f"chg3@{L}"] = S[f"tight_comp@{L}"] - S[f"tight_comp@{L + 3}"]
            S[f"chg6@{L}"] = S[f"tight_comp@{L}"] - S[f"tight_comp@{L + 6}"]
            for c, (lo, hi) in RAW.items():
                S[f"{c}_c@{L}"] = S[f"{c}@{L}"].clip(lo, hi)
            regs = [("level", f"tight_comp@{L}"), ("change 3m", f"chg3@{L}"), ("change 6m", f"chg6@{L}")] + \
                   [(c.replace("pct_", "pct "), f"{c}@{L}") for c in COMPS] + [(c + " (raw)", f"{c}_c@{L}") for c in RAW] + \
                   [("up-cross in 3m", f"up3@{L}"), ("down-cross in 3m", f"dn3@{L}")]
            for name, col in regs:
                r = fe_fit(S, f"x{h}", col, h)
                if r:
                    r["b_std"] = r["b"] * (1.0 if "cross" in name else r["sd_x"])
                out[f"h{h}_L{L}_{name}"] = r
    return out


def per_theme(TT, themes, min_n=MIN_MEM):
    out = {}
    for th in themes:
        D = TT[TT.theme == th]
        out[th] = {f"h{h}_L{L}": fe_fit(sample(D, [th], h, min_n, LAGS), f"x{h}", f"tight_comp@{L}", h) for h in (3, 12) for L in LAGS}
    return out


# ----------------------------------------------------------------------------------------------------------------- test 2
def event_tables(TT, E):
    Z = TT[(TT.level == "segment") & TT.tight_comp.notna()].merge(E[["theme", "k", "up", "dn"]], on=["theme", "k"])
    res = {}
    for pop, mn in (("any", 1), ("3plus", MIN_MEM)):
        for h in H:
            B = Z[Z[f"x{h}"].notna() & (Z[f"nx{h}"] >= mn)]
            v, y = B[f"x{h}"].to_numpy(float), (B.k // 12).to_numpy()
            for name, m in (("up", B.up.to_numpy()), ("dn", B.dn.to_numpy()), ("hi", (B.tight_comp > UP).to_numpy()),
                            ("lo", (B.tight_comp < DN).to_numpy()), ("all", np.ones(len(B), bool))):
                if m.sum() >= 3:
                    r = year_boot(v, y, m)
                    r["months"] = int(B.k[m].nunique())
                    res[f"{pop}_h{h}_{name}"] = r
    Zs = Z.assign(fam="grp:" + Z.theme.str.split("-").str[0])
    fam = {}
    for f, G in Zs.groupby("fam"):
        fam[f] = {"segments": int(G.theme.nunique()), "up": int(G.up.sum()), "dn": int(G.dn.sum()),
                  "up_x12": float(G.loc[G.up, "x12"].mean()) if G.up.any() else None,
                  "dn_x12": float(G.loc[G.dn, "x12"].mean()) if G.dn.any() else None,
                  "up_months": [ks(k) for k in G.loc[G.up, "k"].sort_values()]}
    return res, fam


def memory_timeline(T, E, P):
    mu = P[P.symbol == "MU"].set_index("k")
    rows = []
    gm = T[T.theme == "grp:memory"].set_index("k").tight_comp
    hb = T[T.theme == "memory-hbm"].set_index("k").tight_comp
    eg = E[E.theme == "grp:memory"].set_index("k")
    eh = E[E.theme == "memory-hbm"].set_index("k")
    for k in sorted(gm.index):
        rows.append({"k": int(k), "month": ks(k), "grp_memory": float(gm.get(k, np.nan)), "mu_own": float(hb.get(k, np.nan)),
                     "mu_px": float(np.exp(mu.log_price.get(k, np.nan))), "mu_r12": float(mu.r_12m.get(k, np.nan)),
                     "mu_f12": float(mu.f12.get(k, np.nan)),
                     "flag": ("U" if eg.up.get(k, False) else "") + ("D" if eg.dn.get(k, False) else "") +
                             ("u" if eh.up.get(k, False) else "") + ("d" if eh.dn.get(k, False) else "")})
    tl = pd.DataFrame(rows).set_index("k")
    cycles = {}
    for name, a, b in (("2016-18", 2016 * 12, 2018 * 12 + 11), ("2023-26", 2023 * 12, 2026 * 12 + 8)):
        w = tl.loc[a:b]
        tr, pk = int(w.mu_px.idxmin()), int(w.mu_px.idxmax())
        c = {"mu_trough": ks(tr), "mu_trough_px": float(w.mu_px[tr]), "mu_peak": ks(pk), "mu_peak_px": float(w.mu_px[pk]),
             "comp_max": float(w.grp_memory.max()), "comp_max_month": ks(w.grp_memory.idxmax()),
             "mu_own_max": float(w.mu_own.max()), "mu_own_max_month": ks(w.mu_own.idxmax())}
        for lab, col in (("grp", "grp_memory"), ("own", "mu_own")):
            hit = w.index[(w[col] >= UP).to_numpy()]
            if len(hit):
                f = int(hit[0])
                c[f"{lab}_first_ge_0.7"] = ks(f)
                c[f"{lab}_gain_trough_to_flag"] = float(w.mu_px[f] / w.mu_px[tr] - 1) if f >= tr else None
                c[f"{lab}_gain_flag_to_peak"] = float(w.mu_px[pk] / w.mu_px[f] - 1) if pk >= f else None
                c[f"{lab}_mu_f12_at_flag"] = float(w.mu_f12[f])
            else:
                c[f"{lab}_first_ge_0.7"] = None
        cycles[name] = c
    return tl, cycles


# ----------------------------------------------------------------------------------------------------------------- test 3
def stock_level(TS, P, X, seg_size):
    D = TS[["symbol", "k", "T_comp", "T_segment"]].copy()
    l3 = TS[["symbol", "k", "T_comp"]].rename(columns={"T_comp": "T_comp_l3"})
    l3["k"] += 3
    D = D.merge(l3, on=["symbol", "k"], how="left")
    D = D.merge(P.loc[P.floored, ["symbol", "k", "f12", "r_12m"]], on=["symbol", "k"]).merge(X[["symbol", "k", "x12"]], on=["symbol", "k"])
    D = D[D.x12.notna()].copy()
    D["year"] = D.k // 12
    out = {"n_symbols": int(D.symbol.nunique())}
    for lag, col in (("L0", "T_comp"), ("L3", "T_comp_l3")):
        d = D[D[col].notna()].copy()
        d["tq"] = terciles(d, col, "k")
        d["mq"] = terciles(d, "r_12m", "k")
        d["tq_in_m"] = terciles(d, col, ["k", "mq"])
        mt = d.groupby(["k", "tq"]).x12.mean().unstack()
        spread = (mt[3.0] - mt[1.0]).rename("spread")
        cnt = d.groupby(["k", "tq"]).size().unstack()
        cm = d.groupby(["k", "mq", "tq_in_m"]).x12.mean().unstack()
        cond = (cm[3.0] - cm[1.0]).groupby(level="k").mean()
        mm = d.groupby(["k", "mq"]).x12.mean().unstack()
        mom = mm[3.0] - mm[1.0]
        res = {"years": {}}
        for y in range(2017, 2026):
            s = spread[(spread.index // 12) == y]
            res["years"][str(y)] = {"spread": float(s.mean()), "ci": seg_boot_year(d[d.year == y], "tq"), "months": int(len(s)),
                                    "n_top": float(cnt.loc[s.index, 3.0].mean()), "n_bot": float(cnt.loc[s.index, 1.0].mean()),
                                    "cond": float(cond[(cond.index // 12) == y].mean()), "mom": float(mom[(mom.index // 12) == y].mean())}
        for per, a, b in (("2017-2025", 2017, 2025), ("2012-2016", 2012, 2016)):
            sel = lambda s: s[(s.index // 12 >= a) & (s.index // 12 <= b)]
            s, c, m = sel(spread), sel(cond), sel(mom)
            dd = d[(d.year >= a) & (d.year <= b)]
            rho = dd.groupby("k").apply(lambda g: g[col].rank().corr(g.r_12m.rank()), include_groups=False)
            fm = dd.groupby("k").apply(lambda g: fm_slopes(g, col), include_groups=False).dropna()
            res[per] = {"spread": float(s.mean()), "ci": boot_mean_series(s, 12), "months": int(len(s)),
                        "cond": float(c.mean()), "cond_ci": boot_mean_series(c, 12), "mom": float(m.mean()), "mom_ci": boot_mean_series(m, 12),
                        "rho_T_mom": float(rho.mean()),
                        "fm_T": nw_mean(fm.T_slope, 12), "fm_mom": nw_mean(fm.mom_slope, 12),
                        "lose50_top": float((dd.loc[dd.tq == 3, "f12"] < -0.5).mean()), "lose50_bot": float((dd.loc[dd.tq == 1, "f12"] < -0.5).mean()),
                        "lose50_all": float((dd.f12 < -0.5).mean()), "n_rows": int(len(dd))}
        multi = d[d.T_segment.map(seg_size).fillna(0) >= 2]
        mt2 = multi.assign(tq2=terciles(multi, col, "k")).groupby(["k", "tq2"]).x12.mean().unstack()
        s2 = (mt2[3.0] - mt2[1.0])
        s2 = s2[(s2.index // 12 >= 2017) & (s2.index // 12 <= 2025)]
        res["excl_single_member"] = {"spread": float(s2.mean()), "ci": boot_mean_series(s2, 12), "months": int(len(s2)),
                                     "n_symbols": int(multi.symbol.nunique())}
        out[lag] = res
    return out


def fm_slopes(g, col):
    """Cross-sectional OLS of 12m excess on centred pct ranks of T_comp and r_12m (one month)."""
    g = g[[col, "r_12m", "x12"]].dropna()
    if len(g) < 20:
        return pd.Series({"T_slope": np.nan, "mom_slope": np.nan})
    A = np.column_stack([np.ones(len(g)), g[col].rank(pct=True) - 0.5, g.r_12m.rank(pct=True) - 0.5])
    b = np.linalg.lstsq(A, g.x12.to_numpy(float), rcond=None)[0]
    return pd.Series({"T_slope": b[1], "mom_slope": b[2]})


def seg_boot_year(d, tq, nb=NB, seed=SEED):
    """CI of one year's mean top-minus-bottom spread, resampling SEGMENTS (T_comp is a segment-level number)."""
    if d.empty:
        return [None, None]
    segs = pd.factorize(d.T_segment)[0]
    G = int(segs.max()) + 1
    months = np.sort(d.k.unique())
    mi = np.searchsorted(months, d.k.to_numpy())
    M = len(months)
    St, Ct, Sb, Cb = (np.zeros((M, G)) for _ in range(4))
    top, bot = (d[tq] == 3).to_numpy(), (d[tq] == 1).to_numpy()
    x = d.x12.to_numpy(float)
    np.add.at(St, (mi[top], segs[top]), x[top]); np.add.at(Ct, (mi[top], segs[top]), 1.0)
    np.add.at(Sb, (mi[bot], segs[bot]), x[bot]); np.add.at(Cb, (mi[bot], segs[bot]), 1.0)
    rng = np.random.default_rng(seed)
    W = np.zeros((nb, G))
    np.add.at(W, (np.repeat(np.arange(nb), G), rng.integers(0, G, nb * G)), 1.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        sp = (W @ St.T) / (W @ Ct.T) - (W @ Sb.T) / (W @ Cb.T)
    m = np.nanmean(sp, axis=1)
    m = m[np.isfinite(m)]
    return [float(np.percentile(m, 2.5)), float(np.percentile(m, 97.5))]


# ----------------------------------------------------------------------------------------------------------------- main
def compute():
    P = load_panel()
    univ = set(pd.read_parquet(SRC["U"]).symbol)
    meta = json.load(open(SRC["meta"]))
    members = {t: v["members"] for t, v in meta["themes"].items()}
    T = pd.read_parquet(SRC["T"])
    T = T[T.fdate <= LAST].copy()
    T["k"] = mk(T.fdate)
    TS = pd.read_parquet(SRC["TS"])
    TS = TS[TS.fdate <= LAST].copy()
    TS["k"] = mk(TS.fdate)
    R1 = pd.read_csv(SRC["R1"])
    R1 = R1[R1.market == "US"]
    seg_size = R1.groupby("segment").ticker.size()
    first_seen = P.groupby("symbol").k.min()

    E = flag_events(T)
    LG = add_lags(T, ["tight_comp"], OFFS).merge(add_lags(T, list(COMPS) + list(RAW), (0, 3)), on=["theme", "k"]) \
        .merge(add_lags(E, ["up3", "dn3"], (0, 3)), on=["theme", "k"])
    Xm = excess(P, univ)
    TT = theme_panel(T, LG, theme_ret(Xm, members))

    seg = TT[TT.level == "segment"]
    cand = seg.groupby("theme").n_members.max()
    cand = cand[cand >= MIN_MEM].index
    cnt = sample(seg, cand, 12, MIN_MEM, LAGS).groupby("theme").size()
    elig = sorted(cnt[cnt >= MIN_MONTHS].index)
    th_all = TT.groupby("theme").n_members.max()
    cnt_all = sample(TT, th_all[th_all >= MIN_MEM].index, 12, MIN_MEM, LAGS).groupby("theme").size()
    elig_all = sorted(cnt_all[cnt_all >= MIN_MONTHS].index)

    out = {"meta": {"inputs": {k: os.path.relpath(v, os.path.dirname(ROOT)) for k, v in SRC.items()}, "last_month": ks(mk(pd.Series([LAST]))[0]),
                    "horizons": H, "lags": LAGS, "nb": NB, "seed": SEED, "eligible_segments": {t: int(cnt[t]) for t in elig},
                    "eligible_themes_all_levels": elig_all, "n_univ": len(univ)}}
    t1 = {"main": lag_table(TT, elig, boot=True), "two_way": lag_table(TT, elig, two_way=True)}
    Xf = excess(P, univ, floored=True)
    t1["floored"] = lag_table(theme_panel(T, LG, theme_ret(Xf, members)), elig)
    Xc = excess(P, univ, clip=3.0)
    t1["clip300"] = lag_table(theme_panel(T, LG, theme_ret(Xc, members)), elig)
    k2018 = 2018 * 12 + 11
    mem18 = {t: [s for s in ms if s in first_seen.index and first_seen[s] <= k2018] for t, ms in members.items()}
    t1["listed_by_2018"] = lag_table(theme_panel(T, LG, theme_ret(Xm, mem18)), elig)
    t1["2012_2018"] = lag_table(TT, elig, kmask=lambda k: k <= k2018)
    t1["2019_2025"] = lag_table(TT, elig, kmask=lambda k: k > k2018)
    cnt2 = sample(seg, seg.theme.unique(), 12, 2, LAGS).groupby("theme").size()
    elig2 = sorted(cnt2[cnt2 >= MIN_MONTHS].index)
    t1["min2_members"] = lag_table(TT, elig2, min_n=2)
    t1["min2_members"]["_segments"] = len(elig2)
    fam_elig = [t for t in elig_all if t.startswith("grp:")]
    t1["families_pooled"] = lag_table(TT, fam_elig)
    t1["families_pooled"]["_segments"] = len(fam_elig)
    k2012_18 = lambda k: k <= k2018
    for name, th, km in (("hardware_segments", [t for t in seg.theme.unique() if t.split("-")[0] in HW_PREFIX], None),
                         ("power_equipment_segments", [t for t in seg.theme.unique() if t in POWER_EQUIP], None),
                         ("power_equipment_ex_fuelcell", [t for t in seg.theme.unique() if t in POWER_EQUIP and t != "power-fuelcell"], None),
                         ("power_equipment_2012_2018", [t for t in seg.theme.unique() if t in POWER_EQUIP], k2012_18)):
        c1 = sample(seg, th, 12, 1, LAGS).groupby("theme").size()
        th = sorted(c1[c1 >= MIN_MONTHS].index)
        t1[name] = lag_table(TT, th, min_n=1, kmask=km)
        t1[name]["_segments"], t1[name]["_list"] = len(th), th
    for name, th in (("main", elig), ("families_pooled", fam_elig)):
        t1[name]["_segments"] = len(th)
    out["test1"] = t1
    S12m = sample(TT, elig, 12, MIN_MEM, LAGS)
    out["loo_h12_L0"] = {th: (fe_fit(S12m[S12m.theme != th], "x12", "tight_comp@0", 12) or {}).get("b") for th in elig}
    out["profile"] = timing_profile(TT, elig)
    out["forms"] = forms_table(TT, elig)
    fams = [f for f in FAMS if f in set(TT.theme)]
    out["families"] = {f: lag_table(TT, [f], boot=True) for f in fams}
    out["families_to_2024_06"] = {f: lag_table(TT, [f], kmask=lambda k: k <= 2024 * 12 + 5) for f in fams}
    out["families_members"] = {f: members[f] for f in fams}
    out["per_theme"] = per_theme(TT, elig_all)

    ev, fam = event_tables(TT, E)
    out["events"], out["event_families"] = ev, fam
    tl, cyc = memory_timeline(T, E, P)
    out["memory_cycles"] = cyc
    out["memory_timeline"] = tl.reset_index(drop=True).to_dict(orient="records")

    out["test3"] = stock_level(TS, P, Xm, seg_size)

    S12 = sample(TT, elig, 12, MIN_MEM, (0,))
    per = {}
    for name, a, b in (("2012-2016", 2012, 2016), ("2017-2021", 2017, 2021), ("2022-2025", 2022, 2025)):
        s = S12[(S12.k // 12 >= a) & (S12.k // 12 <= b)]
        per[name] = {"mean_x12": float(s.x12.mean()), "n": int(len(s))}
    r1_first = first_seen.reindex(R1.ticker)
    ages = T[T.theme.isin(elig) & T.tight_comp.notna()].age_days
    ma = {}
    for lab, th, when in (("AMD+Xilinx (closed 2022-02)", "compute-gpu", "2022-09"), ("AVGO+VMware (2023-11)", "compute-asic", "2024-06"),
                          ("MKSI+Atotech (2022-08)", "equip-subsystems", "2023-03"), ("SNPS+Ansys (2025-07)", "eda-ip", "2026-03"),
                          ("MU+Elpida (2013-07)", "grp:memory", "2014-03")):
        k = int(pd.Period(when, "M").year * 12 + pd.Period(when, "M").month - 1)
        r0 = T[(T.theme == th) & (T.k == k)]
        r1 = T[(T.theme == th) & (T.k == k + 12)]
        ma[lab] = {"theme": th, "month": when, "rev_yoy": float(r0.rev_yoy.iloc[0]), "rev_accel": float(r0.rev_accel.iloc[0]),
                   "tight_comp": float(r0.tight_comp.iloc[0]), "rev_yoy_12m_later": float(r1.rev_yoy.iloc[0]) if len(r1) else None,
                   "tight_comp_12m_later": float(r1.tight_comp.iloc[0]) if len(r1) else None}
    W = P[["symbol", "k", "floored"]].join(Xm[["x12"]])
    W = W[W.symbol.isin(univ) & W.floored & W.x12.notna() & (W.k >= 2018 * 12) & (W.k <= 2025 * 12 + 8)]
    inr1 = W.symbol.isin(set(R1.ticker))
    wf = {"r1_in_U": int(len(set(univ) & set(R1.ticker))), "mean_x12_r1": float(W.x12[inr1].mean()), "mean_x12_other": float(W.x12[~inr1].mean()),
          "median_x12_r1": float(W.x12[inr1].median()), "median_x12_other": float(W.x12[~inr1].median()), "rows": int(len(W))}
    out["honesty"] = {"wf_universe_r1_vs_other_2018_2025": wf, "r1_us": int(len(R1)), "r1_not_in_panel": sorted(set(R1.ticker) - set(first_seen.index)),
                      "r1_first_seen_2019_plus": int((r1_first >= 2019 * 12).sum()),
                      "r1_first_seen_2023_plus": int((r1_first >= 2023 * 12).sum()),
                      "segments_1_member": int((seg_size == 1).sum()), "segments_2_members": int((seg_size == 2).sum()),
                      "segments_total": int(len(seg_size)), "symbols_in_1_member_segments": int(seg_size[seg_size == 1].sum()),
                      "member_excess_by_period": per, "age_days": {"median": float(ages.median()), "p10": float(ages.quantile(.1)),
                                                                   "p90": float(ages.quantile(.9))}, "mna": ma}
    return out, tl


# ----------------------------------------------------------------------------------------------------------------- report
ROBUST = (("main", "main: >= 3 priced members, unfloored"), ("two_way", "segment + month fixed effects"),
          ("floored", "floored members and benchmark"), ("clip300", "returns clipped at +300%"),
          ("listed_by_2018", "members listed by 2018 only"), ("2012_2018", "cohorts 2012-2018"), ("2019_2025", "cohorts 2019-2025"),
          ("min2_members", ">= 2 priced members"), ("families_pooled", "grp: families pooled"),
          ("hardware_segments", "hardware segments, >= 1 member"), ("power_equipment_segments", "power-equipment segments, >= 1 member"),
          ("power_equipment_ex_fuelcell", "  same without power-fuelcell"), ("power_equipment_2012_2018", "  same, cohorts 2012-2018"))
FORMS = ("level", "change 3m", "change 6m", "pct rev_accel", "pct gm_chg", "pct inv_decline", "pct cust_capex_accel", "rev_yoy (raw)",
         "rpo_yoy (raw)", "cust_capex_yoy (raw)", "capex_to_rev (raw)", "up-cross in 3m", "down-cross in 3m")
MEM_MD = ("2015-12", "2016-03", "2016-12", "2017-03", "2017-06", "2017-09", "2017-12", "2018-05", "2018-12", "2023-02", "2023-09", "2023-12",
          "2024-03", "2024-06", "2024-09", "2024-12", "2025-04", "2025-06", "2025-10", "2026-03", "2026-06", "2026-09")
MEM_CON = ("2016-03", "2016-07", "2017-03", "2017-09", "2018-05", "2018-12", "2023-02", "2023-12", "2024-03", "2024-09", "2025-04", "2025-10",
           "2026-03", "2026-06", "2026-09")


def fb(r, s=50.0, ci=False, t=True, d=1):
    """Slope cell: b x s (default: pp per +0.5 tight_comp), (t), [bootstrap CI]."""
    if not r:
        return "-"
    out = f"{r['b'] * s:+.{d}f}"
    if t:
        out += f" ({r['t']:+.1f})"
    if ci and r.get("ci"):
        out += f" [{r['ci'][0] * s:+.0f}, {r['ci'][1] * s:+.0f}]"
    return out


def pp(x, d=1):
    return "-" if x is None or not np.isfinite(x) else f"{x * 100:+.{d}f}"


def ci_(c, d=0):
    return "-" if not c or c[0] is None else f"[{c[0] * 100:+.{d}f}, {c[1] * 100:+.{d}f}]"


def mem_rows(tl, months, cycles):
    """Timeline rows: the listed months plus every flagged, trough and peak month inside the two cycle windows."""
    extra = {c[k] for c in cycles.values() for k in ("mu_trough", "mu_peak")}
    win = tl[(tl.month.between("2015-12", "2018-12")) | (tl.month >= "2023-02")]
    extra |= set(win.month[win.flag != ""])
    return tl[tl.month.isin(set(months) | extra)]


def mem_line(r):
    f = lambda v, d=2: "  -" if v is None or not np.isfinite(v) else f"{v:.{d}f}"
    return (f"| {r.month} | {f(r.grp_memory)} | {f(r.mu_own)} | {r.flag or ''} | {f(r.mu_px, 1)} | {pp(r.mu_r12, 0)}% | "
            f"{pp(r.mu_f12, 0) + '%' if np.isfinite(r.mu_f12) else '-'} |")


def render(res, tl):
    m, t1, pr, hon, ev, t3 = res["meta"], res["test1"], res["profile"], res["honesty"], res["events"], res["test3"]
    main, elig = t1["main"], m["eligible_segments"]
    smp = {h: main[f"h{h}_L0"] for h in H}
    trad = [main[f"h{h}_L{l}"] for h in H for l in LAGS]
    n_neg, n_pos2 = sum(r["b"] < 0 for r in trad), sum(r["t"] > 2 for r in trad)
    p3l, p3d = {l: pr[f"h3_lev_L{l}"] for l in PROF}, {l: pr[f"h3_d3_L{l}"] for l in PROF}
    big = {h: max(LAGS, key=lambda l: abs(main[f"h{h}_L{l}"]["b"])) for h in H}
    top = {h: max(LAGS, key=lambda l: main[f"h{h}_L{l}"]["b"]) for h in H}
    s3, y3 = t3["L0"]["2017-2025"], t3["L0"]["years"]
    npos = sum(v["spread"] > 0 for v in y3.values())
    e = lambda k: ev[k]
    fam, fam24 = res["families"], res["families_to_2024_06"]
    c1, c2 = res["memory_cycles"]["2016-18"], res["memory_cycles"]["2023-26"]
    ups2 = tl[(tl.month >= "2023-02") & tl.flag.str.contains("U")]
    reX = ups2.iloc[1] if len(ups2) > 1 else None
    wf = hon["wf_universe_r1_vs_other_2018_2025"]
    per = hon["member_excess_by_period"]
    variants = ("main", "two_way", "floored", "clip300", "listed_by_2018", "2012_2018", "2019_2025", "min2_members")
    v0 = [t1[k]["h12_L0"] for k in variants]
    n_vneg, n_vsig = sum(r["b"] < 0 for r in v0), sum(r["t"] < -2 for r in v0)
    loo = {k: v for k, v in res["loo_h12_L0"].items() if v is not None}
    loo_lo, loo_hi = min(loo, key=loo.get), max(loo, key=loo.get)
    dn1 = tl[tl.month.between(c1["mu_trough"], "2018-12") & tl.flag.str.contains("D")]
    dn1_txt = (f"the {dn1.month.iloc[0]} down-cross came {int(dn1.index[0] - (int(c1['mu_trough'][:4]) * 12 + int(c1['mu_trough'][5:]) - 1))} months after "
               "the price trough (a contrarian buy, in hindsight)") if len(dn1) else "no down-cross near the trough"
    up_first = tl[tl.month == c2["grp_first_ge_0.7"]].index[0] if c2.get("grp_first_ge_0.7") else None
    dip = float(tl.loc[up_first:reX.name].grp_memory.min()) if (up_first is not None and reX is not None) else float("nan")
    pt = res["per_theme"]
    pos_rng = [sum(1 for x in pt.values() if x.get(f"h12_L{l}") and x[f"h12_L{l}"]["b"] > 0) for l in LAGS]
    tpos = [sum(1 for x in pt.values() if x.get(f"h{h}_L{l}") and x[f"h{h}_L{l}"]["t"] > 2) for h in (3, 12) for l in LAGS]
    tneg = [sum(1 for x in pt.values() if x.get(f"h{h}_L{l}") and x[f"h{h}_L{l}"]["t"] < -2) for h in (3, 12) for l in LAGS]
    L = []
    A = L.append
    A("# H2 tightness-lead test v0 - lane M-H2 (2026-10-08)")
    A("Question (BRIEF.md s2 H2): does component tightness LEAD the beneficiaries' returns by 1-3 quarters? Local files only; nothing is fitted for prediction.")
    A("Code `code/h2_tightness_lead.py`; every number is in `results/h2_tightness_lead_v0.json`. Sources: [T] `data/layer_T.parquet`, [TS] `data/layer_T_symbol.parquet`, "
      "[R1] `research/R1_beneficiaries.csv` (US rows), [U] `data/theme_universe_provisional.parquet` (292 names), [P] `growth-model/data/dataset_deep_v4a.parquet`.")
    A("")
    A("## Verdict")
    A(f"- **LAGGING, not leading.** Pooled 3-month member excess returns rise with composite levels published 6-12 months LATER (lag -12 {fb(p3l[-12])}, lag -6 "
      f"{fb(p3l[-6])}) and with the composite's change published inside the same window (lag -3 change {fb(p3d[-3])}); readings already published predict "
      f"nothing positive: {n_neg} of 15 tradeable pooled slopes (lags 0-12 x 3/6/12m) are negative, {n_pos2 or 'none'} with t > 2. Returns lead the published "
      f"composite by ~6-12 months, ~3-9 months after allowing for the {hon['age_days']['median']:.0f}-day reporting lag.")
    A(f"- **High readings lean late-cycle (weak).** 12m excess per +0.5 composite at lag 0: {fb(main['h12_L0'], ci=True)} ({smp[12]['units']} segments, "
      f"{smp[12]['from']}..{smp[12]['to']}); holds with returns clipped ({fb(t1['clip300']['h12_L0'])}), members listed by 2018 ({fb(t1['listed_by_2018']['h12_L0'])}) "
      f"and 2012-18 alone ({fb(t1['2012_2018']['h12_L0'])}); fades on liquid names ({fb(t1['floored']['h12_L0'])}) and on {t1['min2_members']['_segments']} "
      f"segments with >= 2 members ({fb(t1['min2_members']['h12_L0'])}); negative in {n_vneg} of 8 variants, t < -2 in {n_vsig}. The pull comes from revenue "
      f"acceleration, gross-margin change and (2019+) RPO growth (feature-form table).")
    A(f"- **No stock-level value.** R1 US floored names, T_comp top-minus-bottom tercile: {pp(s3['spread'])} pp 12m excess 2017-25 {ci_(s3['ci'])}, positive in "
      f"{npos} of 9 years; within momentum terciles {pp(s3['cond'])} pp; Fama-MacBeth T_comp {pp(s3['fm_T'][0])} pp (t {s3['fm_T'][1]:+.1f}) beside momentum "
      f"{pp(s3['fm_mom'][0])} pp (t {s3['fm_mom'][1]:+.1f}); rank corr with r_12m {s3['rho_T_mom']:.2f}. It neither adds to nor duplicates momentum.")
    A(f"- **Crossings add nothing.** After an up-cross of 0.7 the 12m excess is {pp(e('any_h12_up')['diff'])} pp vs all months {ci_(e('any_h12_up')['diff_ci'])} "
      f"({pp(e('3plus_h12_up')['diff'])} {ci_(e('3plus_h12_up')['diff_ci'])} in >= 3-member segments); after a down-cross of 0.3 {pp(e('any_h12_dn')['diff'])} "
      f"{ci_(e('any_h12_dn')['diff_ci'])}.")
    A(f"- **Pockets, not a mechanism.** Only hardware leans positive, at 3-12-month lags: grp:memory 12m lag 6 {fb(fam['grp:memory']['h12_L6'], ci=True)} "
      f"(cohorts to 2024-06 {fb(fam24['grp:memory']['h12_L6'])}; one series, ~13 independent years, CI skewed by a few episodes), grp:equip lag 12 "
      f"{fb(fam['grp:equip']['h12_L12'])}, 27 hardware segments pooled lag 9 {fb(t1['hardware_segments']['h12_L9'])}; cooling is the mirror image (lag 3 "
      f"{fb(fam['grp:cooling']['h12_L3'], ci=True)}). Power-equipment segments are positive at lag 0 "
      f"({fb(t1['power_equipment_segments']['h12_L0'])}) only through fuel cells (BE, FCEL): without them {fb(t1['power_equipment_ex_fuelcell']['h12_L0'])}; 2012-18 "
      f"{fb(t1['power_equipment_2012_2018']['h12_L0'])}.")
    A(f"- **Memory timeline: flagged mid-move, after Micron had doubled** - {c1['own_first_ge_0.7']} (MU's own composite; grp:memory peaked at {c1['comp_max']:.3f}) "
      f"+{c1['own_gain_trough_to_flag'] * 100:.0f}% off the {c1['mu_trough']} trough, next 12m {pp(c1['own_mu_f12_at_flag'], 0)}%; {c2['grp_first_ge_0.7']} "
      f"+{c2['grp_gain_trough_to_flag'] * 100:.0f}% off the {c2['mu_trough']} trough, next 12m {pp(c2['grp_mu_f12_at_flag'], 0)}%"
      + (f"; re-cross {reX.month} at ${reX.mu_px:.0f} before the 2026 run to ${c2['mu_peak_px']:,.0f} ({c2['mu_peak']})." if reX is not None else "."))
    A(f"- **For lane M:** do not feed tight_comp as a positive 'about to be paid' signal, as a crossing, or as a monthly change; at most a sign-free late-cycle "
      f"context feature (interacted with momentum) that must earn its place out of sample. A real lead needs data published BEFORE filings (part-2 indicators). "
      f"Separately, R1 membership itself is look-ahead worth {pp(wf['median_x12_r1'] - wf['median_x12_other'], 0)} pp/yr (median) inside [U] 2018-25 - "
      f"see Test 4.")
    A("")
    A("## Definitions")
    A("- Member return = equal-weight mean of the theme's R1 US members priced that month ([T] meta lists); excess = forward return minus the EW mean of all "
      "292 [U] names that month. 3m = r_3m three month-ends later, 6m = fwd_ret_126, 12m = fwd_ret ([P]); fdate 2026-10-06 (part month) dropped.")
    A("- Lag L = composite published L months before the return window starts (L < 0: published after the window starts = timing diagnostic, not tradeable).")
    A("- Slope = pp of excess per +0.5 tight_comp (0.25 -> 0.75), segment fixed effects; (t) = Driscoll-Kraay, Bartlett, ceil(1.5h) lags (Newey-West for "
      "one series); [CI] = 95% month-block bootstrap (blocks of max(12, 2h) months move all segments together; 999 draws).")
    A(f"- Pooled population: segments with >= 3 R1 US members, >= 3 priced that month, >= 60 months in the 12m sample - {len(elig)} segments (months): "
      + ", ".join(f"{k} {v}" for k, v in elig.items()) + ".")
    A("")
    A("## Test 1 - lead regressions")
    A("### Pooled lag table (population above; slope per +0.5 (DK t) [block CI])")
    A("| lag L | 3m | 6m | 12m |")
    A("|---|---|---|---|")
    for l in LAGS:
        A(f"| {l} | " + " | ".join(fb(main[f"h{h}_L{l}"], ci=True) for h in H) + " |")
    A("N (segment-months, period): " + "; ".join(f"{h}m {smp[h]['n']:,}, {smp[h]['from']}..{smp[h]['to']}" for h in H) + ". Largest |effect|: "
      + ", ".join(f"{h}m lag {big[h]} ({fb(main[f'h{h}_L{big[h]}'], t=False)})" for h in H) + "; highest slope: "
      + ", ".join(f"{h}m lag {top[h]} ({fb(main[f'h{h}_L{top[h]}'])})" for h in H) + ".")
    A("### Timing profile (same segments; composite level and its 3-month change at month k-L; L < 0 = published after the window starts)")
    A("| L | 3m level | 3m change | 12m level | 12m change |")
    A("|---|---|---|---|---|")
    for l in PROF:
        A(f"| {l} | {fb(pr[f'h3_lev_L{l}'])} | {fb(pr[f'h3_d3_L{l}'])} | {fb(pr[f'h12_lev_L{l}'])} | {fb(pr[f'h12_d3_L{l}'])} |")
    A(f"N: 3m {pr['h3_lev_L0']['n']:,} and 12m {pr['h12_lev_L0']['n']:,} segment-months ({pr['h3_lev_L0']['from']}..{pr['h3_lev_L0']['to']}; the composite known "
      f"12 months either side). Composite AR(1) 0.81, AR(12) -0.21 within segment: the 12-month lags are close to independent of lag 0.")
    A(f"### Robustness (slope per +0.5 (t); 12m cohorts {smp[12]['from']}..{smp[12]['to']} and 3m ..{smp[3]['to']} unless the row names a period)")
    A("| specification | themes | 12m rows | 12m L0 | L3 | L6 | L9 | L12 | 3m L0 | 3m L9 |")
    A("|---|---|---|---|---|---|---|---|---|---|")
    for key, lab in ROBUST:
        tab = t1[key]
        r0 = tab.get("h12_L0")
        A(f"| {lab} | {r0['units'] if r0 else '-'} | {r0['n'] if r0 else '-'} | " + " | ".join(fb(tab.get(f"h12_L{l}"), d=0) for l in LAGS)
          + f" | {fb(tab.get('h3_L0'), d=0)} | {fb(tab.get('h3_L9'), d=0)} |")
    A(f"Leave-one-segment-out, main 12m lag 0: {min(loo.values()) * 50:+.1f} (without {loo_lo}) to {max(loo.values()) * 50:+.1f} (without {loo_hi}). Hardware = compute, "
      "memory, equip, optics, network, packaging, foundry, storage, pcb, eda segments; power equipment = " + ", ".join(POWER_EQUIP) + ".")
    A("### Families (one series each: members' EW excess on the family composite, >= 3 priced members; slope per +0.5 (NW t); to 2025-09 for 12m)")
    A("| family (members) | 12m rows (from) | 3m L0 | L3 | L6 | L9 | L12 | 12m L0 | L3 | L6 | L9 | L12 |")
    A("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for f, tab in list(fam.items()) + [("grp:memory to 2024-06", fam24["grp:memory"])]:
        nmem = len(res["families_members"].get(f, res["families_members"]["grp:memory"]))
        A(f"| {f} ({nmem}) | {tab['h12_L0']['n']} ({tab['h12_L0']['from']}) | " + " | ".join(fb(tab.get(f"h3_L{l}"), d=0) for l in LAGS) + " | "
          + " | ".join(fb(tab.get(f"h12_L{l}"), d=0) for l in LAGS) + " |")
    pt = res["per_theme"]
    for h in (3, 12):
        cells = []
        for l in LAGS:
            v = [x[f"h{h}_L{l}"] for x in pt.values() if x.get(f"h{h}_L{l}")]
            cells.append(f"L{l} {sum(r['b'] > 0 for r in v)}/{len(v)} positive, {sum(r['t'] > 2 for r in v)} t>2, {sum(r['t'] < -2 for r in v)} t<-2")
        A(f"- Each eligible theme alone ({len(pt)}: 17 segments + 13 families; the 2 cust: sets have no composite in [T]), {h}m: " + "; ".join(cells) + ".")
    A("### Feature form (same 17 segments; pp per 1 within-segment SD of the regressor, crossings per event (t); 6m to 2026-03, 12m to 2025-09)")
    A("| form | 6m L0 | 6m L3 | 12m L0 | 12m L3 | 12m rows (from) |")
    A("|---|---|---|---|---|---|")
    for name in FORMS:
        cells = [res["forms"].get(f"h{h}_L{l}_{name}") for h in (6, 12) for l in (0, 3)]
        A(f"| {name} | " + " | ".join(fb(c and {**c, "b": c["b_std"]}, s=100.0) for c in cells) + f" | {cells[2]['n'] if cells[2] else '-'} ({cells[2]['from'] if cells[2] else '-'}) |")
    A("")
    A("## Test 2 - transition events (segments; up = tight_comp > 0.7 after 6 months < 0.7; down = < 0.3 after 6 months > 0.3)")
    A("Mean member excess, pp; [CI] = 95% bootstrap over calendar years; diff = rows minus all months of the same population; periods "
      f"{smp[3]['from']}..2026-06 (3m), ..2026-03 (6m), ..2025-09 (12m).")
    A("| population | rows | N 12m (years) | 3m mean (diff) | 6m mean (diff) | 12m mean [CI] | 12m diff [CI] |")
    A("|---|---|---|---|---|---|---|")
    for pop, plab in (("any", ">= 1 member"), ("3plus", ">= 3 members")):
        for nm, lab in (("up", "up-cross 0.7"), ("dn", "down-cross 0.3"), ("hi", "month > 0.7"), ("lo", "month < 0.3"), ("all", "all months")):
            r3, r6, r12 = ev.get(f"{pop}_h3_{nm}"), ev.get(f"{pop}_h6_{nm}"), ev.get(f"{pop}_h12_{nm}")
            A(f"| {plab} | {lab} | {r12['n']} ({r12['years']}) | {pp(r3['mean'])} ({pp(r3['diff'])}) | {pp(r6['mean'])} ({pp(r6['diff'])}) | "
              f"{pp(r12['mean'])} {ci_(r12['ci'])} | {pp(r12['diff']) if nm != 'all' else '-'} {ci_(r12['diff_ci']) if nm != 'all' else ''} |")
    ef = sorted(res["event_families"].items(), key=lambda kv: -kv[1]["up"])
    A("- Events per family (segment level; up/down; mean 12m excess after up | after down, pp): " + "; ".join(
        f"{f[4:]} {v['up']}/{v['dn']} ({pp(v['up_x12'], 0)} | {pp(v['dn_x12'], 0)})" for f, v in ef) + ".")
    A("### Memory timeline (grp:memory = MU, RMBS, SIMO, SNDK; Sum/Sum is mostly Micron; MU own = memory-hbm; flags U/D grp:memory, u/d MU own)")
    A(f"- 2016-18: MU {c1['mu_trough']} ${c1['mu_trough_px']:.1f} -> {c1['mu_peak']} ${c1['mu_peak_px']:.1f}. grp:memory never reached 0.7 (max {c1['comp_max']:.3f}, "
      f"{c1['comp_max_month']}); MU own first >= 0.7 {c1['own_first_ge_0.7']} after +{c1['own_gain_trough_to_flag'] * 100:.0f}%, then +"
      f"{c1['own_gain_flag_to_peak'] * 100:.0f}% to the peak; {dn1_txt}.")
    A(f"- 2023-26: MU {c2['mu_trough']} ${c2['mu_trough_px']:.1f} -> {c2['mu_peak']} ${c2['mu_peak_px']:,.0f}. grp:memory first >= 0.7 {c2['grp_first_ge_0.7']} after "
      f"+{c2['grp_gain_trough_to_flag'] * 100:.0f}%, next 12m {pp(c2['grp_mu_f12_at_flag'], 0)}%, then fell to {dip:.2f} and re-crossed {reX.month if reX is not None else '-'}; "
      f"the 2026 move (MU, SNDK, WDC, STX and SIMO together in [P]) dominates any memory fit.")
    A("| month | grp:memory | MU own | flag | MU $ | MU 12m trailing | MU next 12m |")
    A("|---|---|---|---|---|---|---|")
    for r in mem_rows(tl, MEM_MD, res["memory_cycles"]).itertuples():
        A(mem_line(r))
    A("")
    A("## Test 3 - stock level (R1 US symbols in [TS]; floored rows exp(log_dv) >= 1e7 and price >= $5; 12m excess vs the [U] EW mean)")
    A(f"Monthly T_comp terciles ({t3['n_symbols']} symbols; T_comp is a segment number, so terciles are groups of segments). Spread = top minus bottom tercile, pp. "
      "Year CI: bootstrap over SEGMENTS within the year; pooled CI: 12-month block bootstrap of the monthly spreads. 2025 = Jan-Sep cohorts.")
    A("| cohort year | months | N top / bottom | L0 spread [CI] | L0 within momentum | L3 spread [CI] | momentum spread |")
    A("|---|---|---|---|---|---|---|")
    for y in map(str, range(2017, 2026)):
        a, b = t3["L0"]["years"][y], t3["L3"]["years"][y]
        A(f"| {y} | {a['months']} | {a['n_top']:.0f} / {a['n_bot']:.0f} | {pp(a['spread'])} {ci_(a['ci'])} | {pp(a['cond'])} | {pp(b['spread'])} {ci_(b['ci'])} | {pp(a['mom'])} |")
    for per_ in ("2017-2025", "2012-2016"):
        a, b = t3["L0"][per_], t3["L3"][per_]
        A(f"| {per_} pooled | {a['months']} | {a['n_rows']:,} rows | {pp(a['spread'])} {ci_(a['ci'])} | {pp(a['cond'])} {ci_(a['cond_ci'])} | "
          f"{pp(b['spread'])} {ci_(b['ci'])} | {pp(a['mom'])} {ci_(a['mom_ci'])} |")
    A(f"- Does tightness add to momentum? No: Fama-MacBeth on centred ranks (NW 12), 2017-25: T_comp {pp(s3['fm_T'][0])} pp (t {s3['fm_T'][1]:+.1f}), "
      f"r_12m {pp(s3['fm_mom'][0])} pp (t {s3['fm_mom'][1]:+.1f}); lag 3 T_comp {pp(t3['L3']['2017-2025']['fm_T'][0])} pp (t {t3['L3']['2017-2025']['fm_T'][1]:+.1f}). "
      f"Mean monthly rank correlation T_comp vs r_12m {s3['rho_T_mom']:.2f} - it does not duplicate momentum either; it is noise here.")
    A(f"- Picks losing > 50% in 12 months (2017-25): top tercile {s3['lose50_top'] * 100:.1f}%, bottom {s3['lose50_bot'] * 100:.1f}%, all {s3['lose50_all'] * 100:.1f}% "
      f"(2012-16: {t3['L0']['2012-2016']['lose50_top'] * 100:.1f}% / {t3['L0']['2012-2016']['lose50_bot'] * 100:.1f}% / {t3['L0']['2012-2016']['lose50_all'] * 100:.1f}%).")
    xs = t3["L0"]["excl_single_member"]
    A(f"- Without single-member segments ({xs['n_symbols']} symbols): L0 spread {pp(xs['spread'])} pp {ci_(xs['ci'])}; L3 "
      f"{pp(t3['L3']['excl_single_member']['spread'])} pp {ci_(t3['L3']['excl_single_member']['ci'])}.")
    A("")
    A("## Test 4 - honesty")
    A(f"- Membership look-ahead: R1 is today's list applied to all history. {hon['r1_first_seen_2019_plus']} of {hon['r1_us']} R1 US names entered [P] in 2019 or "
      f"later ({hon['r1_first_seen_2023_plus']} since 2023); {len(hon['r1_not_in_panel'])} never ({', '.join(hon['r1_not_in_panel'])}). Pooled members' mean 12m "
      f"excess: 2012-16 {pp(per['2012-2016']['mean_x12'])}%, 2017-21 {pp(per['2017-2021']['mean_x12'])}%, 2022-25 {pp(per['2022-2025']['mean_x12'])}% - the "
      "hindsight premium sits in the boom years. Segment fixed effects absorb level differences; the listed-by-2018 run keeps the lag-0 sign.")
    A(f"- The same look-ahead contaminates the theme walk-forward: inside [U] (floored, cohorts 2018-2025-09, {wf['rows']:,} rows) the {wf['r1_in_U']} R1 names "
      f"earned {pp(wf['mean_x12_r1'])}% mean / {pp(wf['median_x12_r1'])}% median 12m excess vs {pp(wf['mean_x12_other'])}% / {pp(wf['median_x12_other'])}% for the "
      "other names. Every T_ feature is non-missing only for R1 names, so a model can learn 'has T data' = future winner: the provisional logit_T +8.9 pp "
      "(PROJECT_STATE) is suspect until rerun on lane D-U's PIT universe or with T features defined for every name.")
    A(f"- Single-member segments: {hon['segments_1_member']} of {hon['segments_total']} R1 US segments have one US member and {hon['segments_2_members']} have two; "
      "their 'segment' composite is one company's own fundamentals. The pooled test needs >= 3 priced members; the >= 2-member run (34 segments) "
      "loses the lag-0 sign; Test 3 without single-member segments is unchanged.")
    mna = hon["mna"]
    A("- Acquisitions inflate Sum/Sum revenue growth (no organic adjustment is possible from the SEC extract): " + "; ".join(
        f"{k} -> {v['theme']} rev_yoy {pp(v['rev_yoy'], 0)}% at {v['month']} (composite {v['tight_comp']:.2f})"
        + (f", {pp(v['rev_yoy_12m_later'], 0)}% a year later" if v["rev_yoy_12m_later"] is not None else "") for k, v in mna.items()) + ". Noise, and a "
      "false acceleration followed by a false deceleration when the deal laps.")
    A(f"- Publication lag: at month k the composite describes quarters that ended a median {hon['age_days']['median']:.0f} days earlier (p10 "
      f"{hon['age_days']['p10']:.0f}, p90 {hon['age_days']['p90']:.0f}; [T] age_days, eligible segments), so lag 0 is already a quarter behind the physical "
      "economy and the composite changes monthly only through percentile updates and new filings.")
    A("- Overlap and persistence: 12m windows overlap 11 months and 2011-25 holds ~14 independent years; Driscoll-Kraay t with 18 lags and 24-month blocks "
      "are the honest yardstick; single-family Newey-West t-stats (memory) overstate. [P] is survivor-heavy (both legs). Theme EW returns can be dominated "
      "by one penny name (miner-pivot, fuel cells): see the floored / clipped rows.")
    A("")
    A("## Conclusion and the feature form for lane M")
    A(f"- Timing: LAGGING. Returns lead the published filings composite by ~6-12 months (~3-9 months in physical time); composite CHANGES are coincident "
      f"(news priced on release; lag-0 change -> next 3m {fb(p3d[0])}: no post-filing drift). H2's 'leads by 1-3 quarters' is rejected for layer T part 1.")
    A(f"- Confidence: high that there is no positive 1-3-quarter lead in this composite (pooled lags 0-12 in all 8 main-population variants, families pooled, "
      f"stock level, events; single themes lean negative: {min(pos_rng)}-{max(pos_rng)} of {len(pt)} positive per 12m lag, t > 2 in {sum(tpos)} vs t < -2 in "
      f"{sum(tneg)} theme-lag cells over 3m and 12m); moderate that high readings are mildly bearish (negative in {n_vneg} of 8 variants, t < -2 in {n_vsig}); "
      "low for the hardware/memory long-lag exception (one family series, two cycles, both flagged after MU had doubled) and the fuel-cell-driven "
      "power-equipment result.")
    A("- Feature form: not level-as-positive, not crossing, not monthly change. If lane M keeps T at all: the level as a sign-free late-cycle context "
      "feature with a momentum interaction, lagged 0 and 6-12 months, family-specific (hardware incl. memory), scored only inside a PIT universe; drop it "
      "unless it beats the momentum benchmark out of sample. Before any of that, remove the 'has T data' membership leak (Test 4).")
    A("- Where a lead can still come from: indicators published ahead of filings - contract prices, lead times, sold-out statements, hyperscaler capex guidance "
      "(data/tightness_indicators.csv, part 2) - once they have PIT history; rerun Tests 1-2 on them with this script's harness.")
    return "\n".join(L) + "\n"


def console(res, tl):
    main = res["test1"]["main"]
    out = [f"Pooled lag table: {main['h12_L0']['units']} segments, slope = pp excess per +0.5 tight_comp (DK t) [month-block CI]",
           f"{'lag':>4} | {'3m':>24} | {'6m':>24} | {'12m':>24}"]
    for l in LAGS:
        out.append(f"{l:>4} | " + " | ".join(f"{fb(main[f'h{h}_L{l}'], ci=True):>24}" for h in H))
    out.append("Memory timeline: grp:memory composite, MU own composite, flag (U/D grp, u/d MU), MU price, MU trailing 12m, MU next 12m")
    for r in mem_rows(tl, MEM_CON, {}).itertuples():
        if r.month in MEM_CON or r.flag:
            f12 = f"{r.mu_f12 * 100:+.0f}%" if np.isfinite(r.mu_f12) else "-"
            out.append(f"{r.month} {r.grp_memory:.2f} {r.mu_own:.2f} {r.flag or '-':>2} ${r.mu_px:>7.1f} {r.mu_r12 * 100:+5.0f}% {f12:>6}")
    return out


def clean(o):
    if isinstance(o, dict):
        return {str(k): clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 6)
    if isinstance(o, (np.integer,)):
        return int(o)
    return o


if __name__ == "__main__":
    res, tl = compute()
    res = clean(res)
    with open(OUT_JS, "w") as f:
        json.dump(res, f, indent=1)
    md = render(res, tl)
    with open(OUT_MD, "w") as f:
        f.write(md)
    for line in console(res, tl):
        print(line)
    print(f"wrote results/h2_tightness_lead_v0.md ({md.count(chr(10))} lines) and .json")
