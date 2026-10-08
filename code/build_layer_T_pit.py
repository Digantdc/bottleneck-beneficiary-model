#!/usr/bin/env python3
"""build_layer_T_pit.py - Lane D-T2: the tightness layer T rebuilt WITHOUT membership look-ahead.

Lane D-T (code/build_layer_T_us.py) aggregated filings over today's R1 beneficiary list (62 hindsight segments, 175 US names), so a
model could learn "has T data = today's winner" (lane M-H2 open issue 1). Here the segments are the point-in-time EDGAR full-text
themes of lane D-U (data/theme_universe_pit.parquet, US rows with pit = True) and membership is TIME-VARYING: a name contributes to a
theme's aggregate only in months m with entry_month <= m < exit_month (the D-U / wf_theme.py convention).
  core pool  : ai_buildout_core, power, memory, packaging_optics, cooling, capacity, pivot   (the AI-era core union's themes)
  cycle pool : core pool + 5g_2019, ev_2019, solar_2019, semi_shortage_2021, crypto_mining_2017   (for the H6 cycle runs)
Reused by import, not re-implemented: lane D-T's member panel (D-B's PIT fact engine: known = filed + 1 day, latest vintage, quarter
and TTM rules, 400-day carry cap), Sum/Sum matched-member aggregation, expanding-percentile composite and the customer capex pulses
(hyperscaler set and R1 compute-buyer set, unchanged: they do not depend on theme membership).
Baseline months: the FTS window starts 2015-01, so the first evaluable quarter end is 2015-03. Spells that start exactly 2015-03 are
  extended back to the grid start for the THEME AGGREGATES ONLY, so composite percentiles have a 2010-2015 history; theme rows before
  2015-03 are flagged baseline = 1 (membership not yet known then) and no symbol row exists before a symbol's own entry. For every
  fdate >= 2015-03 all inputs (the 2015-03 member list, facts known at each month) are known at that fdate.
Symbol map (several themes -> the max composite, recorded in T_theme): for every (fdate, symbol) with >= 1 active theme of the pool.
  Gap months (after a spell ends; the core union keeps such names) carry the symbol's LAST active theme set (T_active = 0) so the
  harness sees no "currently has data" shortcut; the strict variant drops them. Months before a symbol's first entry have no row (NaN).
Outputs: data/layer_T_pit.parquet (fdate, theme), data/layer_T_symbol_pit.parquet (fdate, symbol; core pool, main),
  data/layer_T_symbol_pit_nocust.parquet (composite without the hyperscaler capex component; T_cust_* / T_cb_* dropped),
  data/layer_T_symbol_pit_strict.parquet (main without gap-month rows), data/layer_T_symbol_pit_cycles.parquet and
  data/layer_T_symbol_pit_cycles_nocust.parquet (cycle pool), data/layer_T_pit_meta.json, docs/FEATURES_T_pit.md (generated).
Run: python3 code/build_layer_T_pit.py > state/lane_dt2_build.log 2>&1      (offline; about 1-3 minutes)
Tests: python3 -m pytest -q tests/test_layer_T_pit.py
"""
import importlib.util
import json
import os
import sys
import time
import warnings

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lt = _load("lt_dt", "code/build_layer_T_us.py")       # lane D-T (which loads lane D-B's engine as lt.bd)
bd = lt.bd

SRC = {"TU": f"{ROOT}/data/theme_universe_pit.parquet", "CU": f"{ROOT}/data/theme_universe_core_union.parquet",
       "F": lt.SRC["F"], "G": lt.SRC["G"], "R1": lt.SRC["R1"], "OLD_S": lt.OUT_S}
OUT_T = f"{ROOT}/data/layer_T_pit.parquet"
OUT_S = {"main": f"{ROOT}/data/layer_T_symbol_pit.parquet",
         "nocust": f"{ROOT}/data/layer_T_symbol_pit_nocust.parquet",
         "strict": f"{ROOT}/data/layer_T_symbol_pit_strict.parquet",
         "cycles": f"{ROOT}/data/layer_T_symbol_pit_cycles.parquet",
         "cycles_nocust": f"{ROOT}/data/layer_T_symbol_pit_cycles_nocust.parquet",
         "ew": f"{ROOT}/data/layer_T_symbol_pit_ew.parquet"}
OUT_META = f"{ROOT}/data/layer_T_pit_meta.json"
OUT_DOC = f"{ROOT}/docs/FEATURES_T_pit.md"
DONE = f"{ROOT}/state/lane_dt2_build.done"

CORE = ["ai_buildout_core", "power", "memory", "packaging_optics", "cooling", "capacity", "pivot"]
CYCLES = ["5g_2019", "ev_2019", "solar_2019", "semi_shortage_2021", "crypto_mining_2017"]
POOLS = {"core": CORE, "cycles": CORE + CYCLES}
FTS_START = pd.Timestamp("2015-03-01")                 # first quarter end the 2015-01.. FTS window can evaluate
NOCUST_MIN = 2                                         # no-cust composite: >= 2 of the 3 segment components
OPEN = 10 ** 9                                         # month key of an open spell's exit
SCOL = ["tight_comp", "tight_ncomp", "rev_yoy", "rev_accel", "rev_yoy_med", "rev_disp", "gm_chg", "inv_days_chg", "rpo_yoy",
        "capex_to_rev", "own_capex_yoy", "n_rev", "top_share", "n_members", "cust_capex_yoy", "cust_capex_accel", "cb_capex_yoy",
        "cb_capex_accel"]
CUSTCOLS = ["T_cust_capex_yoy", "T_cust_capex_accel", "T_cb_capex_yoy", "T_cb_capex_accel"]
T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:7.1f}s] {msg}", flush=True)


def mkey(d):
    d = pd.DatetimeIndex(d)
    return d.year.values.astype(np.int64) * 12 + d.month.values.astype(np.int64) - 1


FTS_K = int(mkey([FTS_START])[0])


# ------------------------------------------------------------------ membership
def load_spells(path=SRC["TU"], themes=tuple(CORE + CYCLES)):
    """US filing-text spells (pit = True) of the given themes -> symbol, theme, ek, xk (month keys; xk = OPEN when still a member)."""
    tu = pd.read_parquet(path)
    s = tu[(tu.market == "US") & tu.pit.astype(bool) & tu.theme.isin(list(themes))].copy()
    s["ek"] = mkey(pd.to_datetime(s.entry_month))
    x = pd.to_datetime(s.exit_month)
    s["xk"] = np.where(x.notna(), mkey(x.fillna(pd.Timestamp("2000-01-01"))), OPEN)
    return s[["symbol", "theme", "entry_month", "exit_month", "ek", "xk", "left_censored"]].reset_index(drop=True)


def active_pairs(spells, fdates, baseline=True):
    """(fdate, symbol, theme, base) for every grid fdate a spell covers (ek <= month < xk). baseline: spells starting at the first FTS
    quarter end (2015-03) also cover earlier grid months with base = 1 (theme aggregates only; never a symbol-map row)."""
    fd = pd.DatetimeIndex(np.sort(pd.unique(pd.DatetimeIndex(fdates))))
    fk = mkey(fd)
    ek, xk = spells.ek.to_numpy(np.int64), spells.xk.to_numpy(np.int64)
    ek_eff = np.where(ek == FTS_K, np.iinfo(np.int64).min // 2, ek) if baseline else ek
    ii, jj = np.nonzero((fk[None, :] >= ek_eff[:, None]) & (fk[None, :] < xk[:, None]))
    out = pd.DataFrame({"fdate": fd.values[jj], "symbol": spells.symbol.values[ii], "theme": spells.theme.values[ii],
                        "base": (fk[jj] < ek[ii]).astype(np.int8)})
    out = out.sort_values(["theme", "symbol", "fdate", "base"], kind="mergesort")
    return out.drop_duplicates(["theme", "symbol", "fdate"], keep="first").reset_index(drop=True)


# ------------------------------------------------------------------ theme layer
EW_COLS = ["rev_accel_med", "gm_chg_med", "inv_days_chg_med"]


def member_medians(M, fdates):
    """Equal-weight check on Sum/Sum (broad PIT themes are led by mega-caps): the MEDIAN over matched members of each member's own
    revenue acceleration, gross-margin change and inventory-days change (same legs, guards and PIT rules as lt.aggregate)."""
    idx = pd.DatetimeIndex(np.sort(pd.unique(pd.DatetimeIndex(fdates))), name="fdate")
    if len(M) == 0:
        return pd.DataFrame(index=idx, columns=EW_COLS, dtype=float)
    M = M.reset_index(drop=True)
    fin = lambda s: np.isfinite(s.astype(float))
    rq0, rq12, rq3, rq15 = M.rq0, M.rq12, M.rq3, M.rq15
    m4 = fin(rq0) & fin(rq12) & (rq12 > 0) & (rq0 >= 0) & fin(rq3) & fin(rq15) & (rq15 > 0) & (rq3 >= 0)
    acc = (rq0 / rq12.where(rq12 > 0) - rq3 / rq15.where(rq15 > 0)).where(m4)
    gm0, gm12 = M.gq0 / rq0.where(rq0 > 0), M.gq12 / rq12.where(rq12 > 0)
    gch = (gm0 - gm12).where(fin(gm0) & fin(gm12) & (gm0.abs() <= lt.GM_ABS_MAX) & (gm12.abs() <= lt.GM_ABS_MAX))
    mi = fin(M.i0) & fin(M.ct0) & (M.ct0 > 0) & (M.i0 >= 0) & fin(M.i12) & fin(M.ct12) & (M.ct12 > 0) & (M.i12 >= 0)
    ich = (365.0 * (M.i0 / M.ct0.where(M.ct0 > 0) - M.i12 / M.ct12.where(M.ct12 > 0))).where(mi)
    out = pd.DataFrame({"rev_accel_med": acc.groupby(M.fdate).median(), "gm_chg_med": gch.groupby(M.fdate).median(),
                        "inv_days_chg_med": ich.groupby(M.fdate).median()})
    return out.reindex(idx)


def compute_layer_pit(f, spells, cbuyers, fdates, baseline=True, themes=None):
    """Facts (D-B loader output) + PIT spells -> (T, meta, pairs). Pure in its inputs: facts filed after a date and spells entering
    after it cannot change any value at an fdate before it (tests/test_layer_T_pit.py). themes: the theme rows to build (default:
    every core/cycle theme present in spells); a listed theme with no member yet gets all-NaN rows."""
    fdates = pd.DatetimeIndex(np.sort(pd.unique(pd.DatetimeIndex(fdates))))
    pairs = active_pairs(spells, fdates, baseline)
    syms = sorted(set(spells.symbol) | set(lt.HYPERSCALERS) | set(cbuyers))
    sid = {s: i for i, s in enumerate(syms)}                  # re-key facts so sid indexes THIS list whatever the caller used
    f = f[f.symbol.isin(sid)].assign(sid=lambda d: d.symbol.map(sid).astype(np.int64))
    have = set(f.symbol.unique())
    V = lt.concepts(f)
    P = lt.member_panel(V, fdates, syms)
    pulse_set = lambda mem: [m for m in mem if m in have and m not in lt.EXCLUDE and m not in lt.CAPEX_TAG_GAP]
    hyp = lt.customer_pulse(P[P.symbol.isin(pulse_set(lt.HYPERSCALERS))], fdates)
    cbp = lt.customer_pulse(P[P.symbol.isin(pulse_set(cbuyers))], fdates)
    first_known = f.groupby("symbol").known.min()
    parts, meta = [], {}
    themes = [t for t in CORE + CYCLES if t in set(spells.theme)] if themes is None else list(themes)
    for th in themes:
        pr = pairs[pairs.theme == th]
        used = pr[pr.symbol.isin(have) & ~pr.symbol.isin(list(lt.EXCLUDE))]
        M = P.merge(used[["fdate", "symbol"]], on=["fdate", "symbol"], how="inner")
        o = lt.aggregate(M, fdates).join(member_medians(M, fdates))
        o["cust_capex_ttm"], o["cust_capex_yoy"], o["cust_capex_accel"] = hyp.ttm, hyp.yoy, hyp.accel
        o["cb_capex_ttm"], o["cb_capex_yoy"], o["cb_capex_accel"] = cbp.ttm, cbp.yoy, cbp.accel
        o = lt.add_composite(o.reset_index())
        Pe = np.column_stack([lt.expanding_pct(sg * o[c].to_numpy(float)) for c, sg in zip(EW_COLS, (1.0, 1.0, -1.0))]
                             + [o["pct_cust_capex_accel"].to_numpy(float)])
        ne, nse = np.isfinite(Pe).sum(1), np.isfinite(Pe[:, :3]).sum(1)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=RuntimeWarning)
            me = np.nanmean(Pe, axis=1)
        o["tight_comp_ew"] = np.where((ne >= 2) & (nse >= 1), me, np.nan)
        o["tight_ncomp_ew"] = np.where((ne >= 2) & (nse >= 1), ne, 0).astype(float)
        Pp = o[[c[2] for c in lt.COMPONENTS[:lt.N_SEGMENT_SPECIFIC]]].to_numpy(float)
        n = np.isfinite(Pp).sum(1)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", category=RuntimeWarning)
            mean = np.nanmean(Pp, axis=1)
        o["tight_comp_nocust"] = np.where(n >= NOCUST_MIN, mean, np.nan)
        o["tight_ncomp_nocust"] = np.where(n >= NOCUST_MIN, n, 0).astype(float)
        o["n_members"] = pr.groupby("fdate").size().reindex(fdates).fillna(0).to_numpy(float)
        o["n_members_base"] = pr[pr.base == 1].groupby("fdate").size().reindex(fdates).fillna(0).to_numpy(float)
        fk_known = pr.symbol.map(first_known)
        o["n_members_facts"] = (fk_known <= pr.fdate).groupby(pr.fdate).sum().reindex(fdates).fillna(0).to_numpy(float)
        mr = M[np.isfinite(M.rt0.astype(float)) & (M.rt0 > 0)].sort_values(["fdate", "rt0"], ascending=[True, False])
        top = mr.drop_duplicates("fdate").set_index("fdate").symbol
        o["top_member"] = top.reindex(fdates).to_numpy(object)
        o.insert(1, "theme", th)
        o.insert(2, "level", "theme")
        o.insert(3, "pool", "core" if th in CORE else "cycle")
        o.insert(4, "baseline", (o.fdate < FTS_START).astype(np.int8))
        parts.append(o)
        meta[th] = {"pool": "core" if th in CORE else "cycle", "spells": int((spells.theme == th).sum()),
                    "symbols_ever": int(spells[spells.theme == th].symbol.nunique()),
                    "symbols_with_facts": int(spells[(spells.theme == th) & spells.symbol.isin(have)].symbol.nunique()),
                    "baseline_members": sorted(pr[pr.base == 1].symbol.unique().tolist()),
                    "excluded": sorted(set(pr.symbol) & set(lt.EXCLUDE))}
    for name, mem, pulse in (("cust:hyperscaler", list(lt.HYPERSCALERS), hyp), ("cust:compute_buyer", list(cbuyers), cbp)):
        o = lt.aggregate(P[P.symbol.isin(pulse_set(mem))], fdates)
        o["cust_capex_ttm"], o["cust_capex_yoy"], o["cust_capex_accel"] = hyp.ttm, hyp.yoy, hyp.accel
        o["cb_capex_ttm"], o["cb_capex_yoy"], o["cb_capex_accel"] = cbp.ttm, cbp.yoy, cbp.accel
        o = o.reset_index()
        o.insert(1, "theme", name)
        o.insert(2, "level", "customer")
        o.insert(3, "pool", "customer")
        o.insert(4, "baseline", np.int8(0))
        o["n_members"] = float(len(mem))
        parts.append(o)
        meta[name] = {"pool": "customer", "members": mem, "used": pulse_set(mem)}
    T = pd.concat(parts, ignore_index=True)
    for c in T.columns:
        if c not in ("fdate", "theme", "level", "pool", "top_member", "baseline"):
            T[c] = T[c].astype("float32")
    T = T.sort_values(["level", "theme", "fdate"], kind="mergesort").reset_index(drop=True)
    assert not T.duplicated(["fdate", "theme"]).any()
    return T, meta, pairs


# ------------------------------------------------------------------ symbol map
def membership_sets(pairs, pool, fdates, sticky=True):
    """(fdate, symbol, theme, active, last_fd) rows: the symbol's active pool themes, or in a gap month (sticky) its last active set."""
    A = pairs[(pairs.base == 0) & pairs.theme.isin(pool)][["fdate", "symbol", "theme"]].copy()
    A["active"] = np.int8(1)
    A["last_fd"] = A.fdate
    if not sticky or A.empty:
        return A
    fd = pd.DatetimeIndex(np.sort(pd.unique(pd.DatetimeIndex(fdates))))
    act = A[["fdate", "symbol"]].drop_duplicates()
    first = act.groupby("symbol").fdate.min()
    sym = first.index.to_numpy(object)
    ii, jj = np.nonzero(fd.values[None, :] >= first.to_numpy("datetime64[ns]")[:, None])
    G = pd.DataFrame({"fdate": fd.values[jj], "symbol": sym[ii]})
    G = G.merge(act.assign(last_fd=act.fdate), on=["fdate", "symbol"], how="left").sort_values(["symbol", "fdate"], kind="mergesort")
    G["last_fd"] = G.groupby("symbol").last_fd.ffill()
    gap = G[G.fdate != G.last_fd][["fdate", "symbol", "last_fd"]]
    C = gap.merge(A[["fdate", "symbol", "theme"]].rename(columns={"fdate": "last_fd"}), on=["last_fd", "symbol"])
    C["active"] = np.int8(0)
    return pd.concat([A, C[["fdate", "symbol", "theme", "active", "last_fd"]]], ignore_index=True)


def symbol_map_pit(T, pairs, pool, fdates, comp_col="tight_comp", ncomp_col="tight_ncomp", sticky=True):
    """Every (fdate, symbol) with an active (or, sticky, carried) pool theme -> the theme with the max comp_col at fdate (NaN loses;
    ties -> pool order) and that theme's series as T_* columns. T_grp_comp = mean comp_col over the symbol's set."""
    A = membership_sets(pairs, pool, fdates, sticky)
    th = T[T.level == "theme"].set_index(["theme", "fdate"])
    A["comp"] = th[comp_col].reindex(pd.MultiIndex.from_arrays([A.theme, A.fdate])).to_numpy(float)
    order = {t: i for i, t in enumerate(pool)}
    A["prank"] = A.theme.map(order).astype(np.int64)
    A["key"] = np.where(np.isfinite(A.comp), A.comp, -np.inf)
    A["bit"] = np.left_shift(np.int64(1), A.prank.to_numpy(np.int64))
    A = A.sort_values(["fdate", "symbol", "key", "prank"], ascending=[True, True, False, True], kind="mergesort")
    g = A.groupby(["fdate", "symbol"], sort=False)
    S = g[["theme", "active", "last_fd"]].first().rename(columns={"theme": "T_theme"})
    S["T_n_themes"] = g.size().astype("float32")
    S["mask"] = g.bit.sum()
    S["T_grp_comp"] = g.comp.mean()
    S = S.reset_index()
    names = {m: "|".join(t for t in pool if m & (1 << order[t])) for m in S["mask"].unique()}
    S["T_themes"] = S["mask"].map(names)
    S["T_active"] = S.active.astype(np.int8)
    S["T_months_since_active"] = (mkey(S.fdate) - mkey(S.last_fd)).astype("float32")
    S = S.drop(columns=["mask", "active", "last_fd"])
    cols = [c for c in SCOL if c not in ("tight_comp", "tight_ncomp")]
    look = T[T.level == "theme"][["theme", "fdate", comp_col, ncomp_col] + cols].rename(
        columns={"theme": "T_theme", comp_col: "T_comp", ncomp_col: "T_comp_n", **{c: "T_" + c for c in cols}})
    S = S.merge(look, on=["T_theme", "fdate"], how="left")
    for c in S.columns:
        if c.startswith("T_") and S[c].dtype.kind == "f":
            S[c] = S[c].astype("float32")
    return S


def finish_symbol_file(S, have, gp):
    S = S.merge(gp, on=["fdate", "symbol"], how="left")
    S["T_on_grid"] = S.T_on_grid.fillna(0).astype("int8")
    S["T_has_facts"] = S.symbol.isin(have).astype("int8")
    S["T_excluded"] = S.symbol.isin(list(lt.EXCLUDE)).astype("int8")
    first = ["fdate", "symbol", "T_theme", "T_themes", "T_n_themes", "T_active", "T_months_since_active", "T_on_grid", "T_has_facts",
             "T_excluded", "T_comp", "T_comp_n", "T_grp_comp"]
    S = S[first + [c for c in S.columns if c not in first]].sort_values(["fdate", "symbol"], kind="mergesort").reset_index(drop=True)
    assert not S.duplicated(["fdate", "symbol"]).any()
    assert all(c.startswith("T_") for c in S.columns if c not in ("fdate", "symbol"))
    return S


def make_variants(T, pairs, fdates, have, gp):
    out = {}
    for pool_name, pool in POOLS.items():
        for cust in (True, False):
            comp, ncomp = ("tight_comp", "tight_ncomp") if cust else ("tight_comp_nocust", "tight_ncomp_nocust")
            S = finish_symbol_file(symbol_map_pit(T, pairs, pool, fdates, comp, ncomp), have, gp)
            if not cust:
                S = S.drop(columns=CUSTCOLS)
            key = ("main" if cust else "nocust") if pool_name == "core" else ("cycles" if cust else "cycles_nocust")
            out[key] = S
    out["strict"] = out["main"][out["main"].T_active == 1].reset_index(drop=True)
    S = finish_symbol_file(symbol_map_pit(T, pairs, CORE, fdates, "tight_comp_ew", "tight_ncomp_ew"), have, gp)
    look = T[T.level == "theme"][["theme", "fdate", "rev_yoy_med"] + EW_COLS].rename(
        columns={"theme": "T_theme", "rev_yoy_med": "T_rev_yoy", "rev_accel_med": "T_rev_accel", "gm_chg_med": "T_gm_chg",
                 "inv_days_chg_med": "T_inv_days_chg"})
    S = S.drop(columns=["T_rev_yoy", "T_rev_accel", "T_gm_chg", "T_inv_days_chg"]).merge(look, on=["T_theme", "fdate"], how="left")
    for c in ("T_rev_yoy", "T_rev_accel", "T_gm_chg", "T_inv_days_chg"):
        S[c] = S[c].astype("float32")
    out["ew"] = S
    return out


# ------------------------------------------------------------------ harness-universe coverage (used by the doc and the tests)
def union_panel(union=SRC["CU"], start="2015-01-01"):
    """The wf_theme.py panel rows: dataset_deep_v4a fdate >= 2015-01-01 x THEME_FILE spells (entry <= fdate <= exit-month start).
    union: a THEME_FILE path or a DataFrame of spells (symbol, theme, entry_month, exit_month)."""
    px = pq.read_table(SRC["G"], columns=["fdate", "symbol", "fwd_ret"]).to_pandas()
    px = px[px.fdate >= start]
    tu = pd.read_parquet(union) if isinstance(union, str) else union.copy()
    tu["entry_month"], tu["exit_month"] = pd.to_datetime(tu.entry_month), pd.to_datetime(tu.exit_month)
    m = px.merge(tu[["symbol", "theme", "entry_month", "exit_month"]], on="symbol", how="inner")
    return m[(m.fdate >= m.entry_month) & (m.exit_month.isna() | (m.fdate <= m.exit_month))].reset_index(drop=True)


def coverage(panel, S, col="T_comp"):
    j = panel[["fdate", "symbol"]].merge(S[["fdate", "symbol", col]], on=["fdate", "symbol"], how="left")
    return j[col].notna().to_numpy()


# ------------------------------------------------------------------ build
def build():
    spells = load_spells()
    _, cbuyers = lt.load_members()
    fdates = lt.grid_fdates()
    syms = sorted(set(spells.symbol) | set(lt.HYPERSCALERS) | set(cbuyers))
    log(f"grid fdates {len(fdates)} ({fdates.min().date()} -> {fdates.max().date()}); US PIT spells {len(spells):,} "
        f"({spells.symbol.nunique():,} symbols, {spells.theme.nunique()} themes); compute buyers {cbuyers}")
    f = lt.load_facts_T({s: i for i, s in enumerate(syms)})
    have = set(f.symbol.unique())
    T, tmeta, pairs = compute_layer_pit(f, spells, cbuyers, fdates)
    log(f"layer_T_pit: {len(T):,} rows, {T.theme.nunique()} themes; member-months {int((pairs.base == 0).sum()):,} "
        f"(+{int((pairs.base == 1).sum()):,} baseline)")
    gp = pq.read_table(SRC["G"], columns=["fdate", "symbol"], filters=[("symbol", "in", sorted(set(spells.symbol)))]).to_pandas()
    gp = gp.drop_duplicates(["fdate", "symbol"]).assign(T_on_grid=1)
    V = make_variants(T, pairs, fdates, have, gp)
    for k, S in V.items():
        log(f"symbol file {k}: {len(S):,} rows, {S.symbol.nunique():,} symbols, T_comp non-NaN {S.T_comp.notna().mean():.3f}, "
            f"active {S.T_active.mean():.3f}")
    os.makedirs(os.path.dirname(OUT_T), exist_ok=True)
    T.to_parquet(OUT_T, index=False)
    for k, S in V.items():
        S.to_parquet(OUT_S[k], index=False)
    panel = union_panel()
    cov = {k: float(coverage(panel, V[k]).mean()) for k in ("main", "nocust", "strict")}
    old = pd.read_parquet(SRC["OLD_S"], columns=["fdate", "symbol", "T_comp"])
    cov["old_R1"] = float(coverage(panel, old).mean())
    meta = {"built": time.strftime("%Y-%m-%d %H:%M:%S"), "sources": {k: os.path.relpath(v, os.path.dirname(ROOT)) for k, v in SRC.items()},
            "facts_latest_filed": str(pd.Timestamp(f.filed.max()).date()),
            "fdates": [str(fdates.min().date()), str(fdates.max().date()), len(fdates)], "pools": POOLS, "fts_start": str(FTS_START.date()),
            "nocust_min_components": NOCUST_MIN, "hyperscalers": lt.HYPERSCALERS, "compute_buyers": cbuyers,
            "member_filed_from": lt.MEMBER_FILED_FROM, "exclude": lt.EXCLUDE, "capex_tag_gap": lt.CAPEX_TAG_GAP,
            "rows": {"layer_T_pit": int(len(T)), **{f"symbol_{k}": int(len(S)) for k, S in V.items()}},
            "core_union_coverage_T_comp": cov, "themes": tmeta}
    with open(OUT_META, "w") as fh:
        json.dump(meta, fh, indent=1, default=str)
    write_doc(T, V, meta, panel, old)
    log(f"core-union T_comp coverage: " + ", ".join(f"{k} {v:.3f}" for k, v in cov.items()))
    return T, V, meta


# ------------------------------------------------------------------ doc
def fmt(x, p=2):
    return "-" if x is None or not np.isfinite(x) else f"{x:.{p}f}"


def write_doc(T, V, meta, panel, old):
    th = T[T.level == "theme"].copy()
    th["year"] = th.fdate.dt.year
    years = list(range(2015, 2027))
    L = ["# FEATURES_T_pit - tightness layer T with point-in-time theme membership (lane D-T2)",
         f"Generated by `code/build_layer_T_pit.py` on {meta['built']}. Theme table `data/layer_T_pit.parquet` ({meta['rows']['layer_T_pit']:,} rows, "
         f"keyed fdate, theme); symbol files keyed (fdate, symbol), every column `T_`-prefixed with lane D-T's names, so `code/wf_theme.py` "
         f"merges them via `T_FILE=`. Grid: {meta['fdates'][2]} dataset_deep_v4a fdates {meta['fdates'][0]} -> {meta['fdates'][1]}; facts "
         f"[F] growth-model `sec_facts_wide.parquet` (latest filing {meta['facts_latest_filed']}). Nothing fetched; no model fitted.", "",
         "## What changed vs lane D-T (`docs/FEATURES_T.md`)",
         "- Segments: lane D-U's EDGAR full-text themes (US rows, `pit` = True), not R1's 62 hindsight segments. Core pool = "
         + ", ".join(f"`{t}`" for t in CORE) + "; cycle pool = core + " + ", ".join(f"`{t}`" for t in CYCLES) + ".",
         "- Membership is time-varying: a name enters a theme's Sum/Sum only in months with entry_month <= month < exit_month (as in "
         "`code/wf_theme.py`). n_members in the theme table is the active count each month.",
         "- Baseline: spells starting at the first evaluable FTS quarter end (2015-03) also feed the theme aggregates before 2015-03 so the "
         "expanding percentiles have a 2010-15 history; those theme rows carry `baseline` = 1. No symbol row exists before the symbol's own "
         "entry, and for every fdate >= 2015-03 the member list and the facts used were known at that fdate.",
         "- Symbol map: a name in several themes takes the theme with the max composite (`T_theme`; all active themes in `T_themes`, count "
         "`T_n_themes`). `T_grp_comp` = MEAN composite over the name's themes (D-T: the grp: family composite; there are no families here).",
         "- Gap months: the AI-era core union (`data/theme_universe_core_union.parquet`) keeps a name from its first entry to its final exit, "
         "so it includes months between spells. There the main file carries the name's LAST active theme set (`T_active` = 0, "
         "`T_months_since_active` > 0) so the harness cannot read 'is a current member' off missingness. `layer_T_symbol_pit_strict.parquet` "
         "drops those rows (NaN in gaps).",
         "- No-cust variant: `tight_comp_nocust` = mean of the three segment percentiles (rev accel, GM change, inventory-days decline), >= 2 "
         "required; the symbol files `*_nocust` pick the max theme by it and drop T_cust_* / T_cb_*. The customer pulses themselves are "
         "unchanged (hyperscaler set: MSFT GOOGL AMZN META ORCL CRWV NBIS; compute-buyer set from R1, a market-level series). Note: both pulses are "
         "the same number for every name in a month, so after wf_theme.py's within-month ranking they carry no information except through "
         "T_comp.",
         "- Equal-weight check (`*_ew`): broad themes' Sum/Sum is led by mega-caps (table below), so `tight_comp_ew` replaces the three "
         "segment components by the MEDIAN over matched members of each member's own revenue acceleration, GM change and inventory-days "
         "change (`rev_accel_med`, `gm_chg_med`, `inv_days_chg_med`; same legs and guards), plus the same customer component; "
         "`layer_T_symbol_pit_ew.parquet` uses it for the max rule and carries the medians (and rev_yoy_med) in T_rev_yoy, T_rev_accel, "
         "T_gm_chg, T_inv_days_chg.",
         "- Unchanged from D-T: D-B fact engine, matched Sum/Sum, composite rule (>= 8 strictly earlier months; >= 2 components incl. >= 1 "
         "segment-specific), member history filters (NBIS, WULF) and the GLXY exclusion.", "",
         "## Files", "| file | pool | rows | symbols | T_comp non-NaN | gap rows |", "|---|---|---|---|---|---|"]
    for k, S in V.items():
        L.append(f"| `{os.path.relpath(OUT_S[k], ROOT)}` | {'cycle' if 'cycles' in k else 'core'}{' (no cust)' if 'nocust' in k else ''}"
                 f"{' strict' if k == 'strict' else ''}{' (equal-weight)' if k == 'ew' else ''} | {len(S):,} | {S.symbol.nunique():,} | {S.T_comp.notna().mean():.3f} | "
                 f"{int((S.T_active == 0).sum()):,} |")
    L += ["", "## Coverage inside the walk-forward universe (core union rows of wf_theme.py, share with T_comp)",
          "| year | rows | old D-T (R1 list) | new main | new strict | new no-cust | R1 names: old / new | other names: old / new |",
          "|---|---|---|---|---|---|---|---|"]
    r1 = set(pd.read_csv(SRC["R1"]).query("market == 'US'").ticker)
    cv = {k: coverage(panel, V[k]) for k in ("main", "strict", "nocust")}
    co = coverage(panel, old)
    yr = panel.fdate.dt.year.to_numpy()
    isr1 = panel.symbol.isin(r1).to_numpy()
    for y in years + ["all"]:
        s = (yr == y) if y != "all" else np.ones(len(yr), bool)
        if not s.any():
            continue
        a, b = s & isr1, s & ~isr1
        L.append(f"| {y} | {int(s.sum()):,} | {co[s].mean():.2f} | {cv['main'][s].mean():.2f} | {cv['strict'][s].mean():.2f} | "
                 f"{cv['nocust'][s].mean():.2f} | {co[a].mean():.2f} / {cv['main'][a].mean():.2f} | {co[b].mean():.2f} / {cv['main'][b].mean():.2f} |")
    L += ["", "## Themes by year (December or last month): active members / members with a revenue yoy / tight_comp",
          "| theme | " + " | ".join(str(y)[2:] for y in years) + " |", "|---" * (len(years) + 1) + "|"]
    for t in CORE + CYCLES:
        d = th[th.theme == t].set_index("fdate")
        cells = []
        for y in years:
            r = d[d.index.year == y]
            cells.append("-" if r.empty else f"{int(r.n_members.iloc[-1])}/{int(r.n_rev.iloc[-1])}/{fmt(r.tight_comp.iloc[-1])}")
        L.append(f"| {t} | " + " | ".join(cells) + " |")
    L += ["", "## Who dominates the Sum/Sum (largest TTM-revenue member and its share, last fdate; mean top_share 2019-26)",
          "| theme | top member | top_share last | mean top_share 2019-26 | baseline members (2015-03 spells) |", "|---|---|---|---|---|"]
    for t in CORE + CYCLES:
        d = th[th.theme == t].set_index("fdate")
        last = d.iloc[-1]
        L.append(f"| {t} | {last.top_member} | {fmt(float(last.top_share))} | {fmt(float(d.loc['2019':].top_share.mean()))} | "
                 f"{len(meta['themes'][t]['baseline_members'])} |")
    mem = th[th.theme == "memory"].set_index("fdate")
    L += ["", "## Memory theme (PIT) vs D-T grp:memory, tight_comp by year (mean)", "| year | PIT memory | D-T grp:memory |", "|---|---|---|"]
    try:
        oldT = pd.read_parquet(lt.OUT_T, columns=["fdate", "theme", "tight_comp"])
        og = oldT[oldT.theme == "grp:memory"].set_index("fdate").tight_comp
    except Exception:
        og = pd.Series(dtype=float)
    for y in years:
        a = mem[mem.index.year == y].tight_comp.mean()
        b = og[og.index.year == y].mean() if len(og) else np.nan
        L.append(f"| {y} | {fmt(a)} | {fmt(b)} |")
    L += ["", "## Feature dictionary", "Theme-table columns are lane D-T's (definitions in `docs/FEATURES_T.md`, Feature dictionary) plus: `pool` "
          "(core / cycle / customer), `baseline` (1 = before 2015-03, membership not yet known; aggregates only), `n_members` (active members "
          "that month), `n_members_base` (members included only through the baseline rule), `n_members_facts` (active members with a fact known "
          "by fdate), `top_member` (largest TTM-revenue member), `tight_comp_nocust` / `tight_ncomp_nocust`, `rev_accel_med` / `gm_chg_med` / "
          "`inv_days_chg_med` / `tight_comp_ew` / `tight_ncomp_ew` (equal-weight check). Symbol files: `T_theme`, "
          "`T_themes`, `T_n_themes`, `T_active`, `T_months_since_active`, `T_on_grid`, `T_has_facts`, `T_excluded`, `T_comp`, `T_comp_n`, "
          "`T_grp_comp`, then `T_<col>` of the chosen theme for rev_yoy, rev_accel, rev_yoy_med, rev_disp, gm_chg, inv_days_chg, rpo_yoy, "
          "capex_to_rev, own_capex_yoy, n_rev, top_share, n_members and (main/cycles) cust_capex_yoy, cust_capex_accel, cb_capex_yoy, cb_capex_accel.",
          "", "## Limitations",
          "- Themes are broad (tens to hundreds of names) and Sum/Sum is dominated by the largest filers (table above): the series describe "
          "mega-caps' revenue, margins and inventories more than the small beneficiaries. T varies across names only through which themes "
          "they are in, so a T model is a theme-rotation model; the max rule also gives multi-theme names a higher T_comp on average.",
          "- Membership is filing text: intent, not contracts (D-U). The FTS window starts 2015-01 (left-censored 2015 entries); before 2015-03 "
          "theme rows are a baseline only. Curated US rows (pit = False, entering 2026-10) are not members here.",
          "- Revenue includes M&A; members without us-gaap facts (foreign filers) add nothing to aggregates but take their theme's series.",
          "- [F] ends with filings of " + meta["facts_latest_filed"] + ": refresh before live scoring."]
    with open(OUT_DOC, "w") as fh:
        fh.write("\n".join(L) + "\n")


def summary(T, V):
    th = T[T.level == "theme"]
    print("theme | tight_comp months (>=2015-03) | mean members 2019-26 | composite Dec-2017 / 2020 / 2023 / 2025")
    for t in CORE + CYCLES:
        d = th[th.theme == t].set_index("fdate")
        c = d.loc["2015-03":].tight_comp
        pick = lambda y: fmt(float(d[d.index.year == y].tight_comp.iloc[-1])) if (d.index.year == y).any() else "-"
        print(f"{t} | {int(c.notna().sum())} | {d.loc['2019':].n_members.mean():.0f} | {pick(2017)} / {pick(2020)} / {pick(2023)} / {pick(2025)}")


if __name__ == "__main__":
    try:
        if os.path.exists(DONE):
            os.remove(DONE)
        T, V, meta = build()
        summary(T, V)
        with open(DONE, "w") as fh:
            fh.write(time.strftime("%Y-%m-%d %H:%M:%S") + " ok\n")
        log("DONE")
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
