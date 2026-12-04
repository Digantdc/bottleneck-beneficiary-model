#!/usr/bin/env python3
"""build_layer_T_us.py - Lane D-T (BRIEF.md s2 H2, s4 layer T): the TIGHTNESS layer, part 1 (validated quant layer, US filings).
Segment-level and customer-level tightness series, point-in-time, monthly on the growth-model dataset_deep_v4a fdate grid from 2010-01.

Inputs (read-only; nothing is fetched from the web):
  [F]  growth-model/data/sec_facts_wide.parquet   SEC XBRL company facts (us-gaap, undimensioned); snapshot ends 2026-09-04
  [G]  growth-model/data/dataset_deep_v4a.parquet  fdate grid (column fdate) and the (fdate, symbol) pairs for the on-grid flag
  [R1] research/R1_beneficiaries.csv               segment taxonomy (columns ticker, market, segment, role); US rows only
Reused, not reinvented: code/build_booked_demand_us.py (lane D-B) - fact loading (known = filed + 1 day, 8-K XBRL skipped, period
  identity from each fact's own start/end), vintages, latest(), quarter() (direct 3M else YTD differences, Q4 = FY - 9M), ttm(),
  look(), the 400-day carry cap and the max-of-revenue-tags rule. This file only adds cross-member aggregation and the composite.
Outputs: data/layer_T.parquet (fdate, theme), data/layer_T_symbol.parquet (fdate, symbol), data/layer_T_meta.json,
         docs/FEATURES_T.md (generated), state/lane_dt_build.done
Run:     python3 code/build_layer_T_us.py > state/lane_dt_build.log 2>&1      (about 30-60 s)

Aggregation rule (every level): a segment is solved as one company (Sum/Sum) on a MATCHED member set - a growth or change uses only
members with both legs known at fdate, so a member entering or leaving never shows up as growth. Each member contributes its own
latest fiscal period known at fdate (members' fiscal calendars differ; nothing is aligned to calendar quarters).
Composite: for each theme, each of (revenue acceleration, gross-margin change, inventory-days decline, customer capex acceleration)
is turned into an expanding percentile of its own prior monthly history (strictly earlier months, >= 8 of them; ties count half);
tight_comp = mean of the available percentiles, required >= 2 components of which >= 1 is segment-specific (not customer capex).
No model is fitted anywhere in this file.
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

ROOT = os.path.expanduser("~/Trading View/bottleneck-beneficiary-model")
GM = os.path.expanduser("~/Trading View/growth-model")
SRC = {"F": f"{GM}/data/sec_facts_wide.parquet", "G": f"{GM}/data/dataset_deep_v4a.parquet",
       "R1": f"{ROOT}/research/R1_beneficiaries.csv", "BD": f"{ROOT}/code/build_booked_demand_us.py"}
OUT_T = f"{ROOT}/data/layer_T.parquet"
OUT_S = f"{ROOT}/data/layer_T_symbol.parquet"
OUT_META = f"{ROOT}/data/layer_T_meta.json"
OUT_DOC = f"{ROOT}/docs/FEATURES_T.md"
DONE = f"{ROOT}/state/lane_dt_build.done"
START = pd.Timestamp("2010-01-01")
MIN_PRIOR = 8                    # composite: expanding percentile needs >= 8 prior months with a value
DISP_CLIP = (-1.0, 3.0)          # member revenue growth is clipped to [-100%, +300%] before the dispersion (pre-revenue names)
GM_ABS_MAX = 1.0                 # a member-quarter gross margin outside [-100%, +100%] is treated as a tagging error (dropped)
T0 = time.time()

# customer sets (BRIEF lane D-T (a)); CRWV and NBIS enter "when present" (matched-set growth makes entry neutral)
HYPERSCALERS = ["MSFT", "GOOGL", "AMZN", "META", "ORCL", "CRWV", "NBIS"]
# registrants whose earlier filing history is a different business: facts filed before the date are dropped
MEMBER_FILED_FROM = {
    "NBIS": ("2025-01-01", "Yandex N.V. until the 2024 divestiture; the FY2024 20-F (filed 2025-04-30) restates continuing ops"),
    "WULF": ("2022-01-01", "CIK 1083301 is IKONICS (imaging, ~$17m revenue 2017-20) before the Dec-2021 TeraWulf reverse merger"),
}
# set members whose capex tag is missing from [F] for part of history: left out of the capex pulse at ALL dates (constant definition)
CAPEX_TAG_GAP = {"AMZN": "capex is tagged PaymentsToAcquireProductiveAssets from 2017-Q2 and that tag is not in the sec_facts_wide extract "
                         "(last PaymentsToAcquirePropertyPlantAndEquipment period 2017-03-31)"}
# members whose reported revenue is not comparable with the segment (kept in the symbol map, excluded from aggregates)
EXCLUDE = {"GLXY": "revenue is gross digital-asset sales ($51.6B FY2023 in sec_facts_wide), not comparable with miners' revenue"}
T_TAG_UNIT = {t: "USD" for t in ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
                                 "RevenueFromContractWithCustomerIncludingAssessedTax", "GrossProfit", "CostOfRevenue",
                                 "CostOfGoodsAndServicesSold", "InventoryNet", "RevenueRemainingPerformanceObligation",
                                 "PaymentsToAcquirePropertyPlantAndEquipment"]}
COMPONENTS = [("rev_accel", 1.0, "pct_rev_accel"), ("gm_chg", 1.0, "pct_gm_chg"),
              ("inv_days_chg", -1.0, "pct_inv_decline"), ("cust_capex_accel", 1.0, "pct_cust_capex_accel")]
N_SEGMENT_SPECIFIC = 3           # the first three components are segment-specific
CAPEX_BACK_Q = 4                 # capex growth legs may fall back up to 4 fiscal quarters when the latest TTM pair is missing


def log(msg):
    print(f"[{time.time() - T0:7.1f}s] {msg}", flush=True)


def load_bd():
    spec = importlib.util.spec_from_file_location("bd", SRC["BD"])
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


bd = load_bd()


# ------------------------------------------------------------------ membership
def group_of(segment):
    """Coarse family of an R1 segment: the text before the first hyphen (memory-hbm -> grp:memory)."""
    return "grp:" + str(segment).split("-")[0]


def load_members(path=SRC["R1"]):
    """US rows of the R1 CSV -> (members DataFrame ticker/segment/role in CSV order, compute-buyer list).
    AI compute buyers = US rows in segment 'neocloud' or whose role text says they run an 'AI cloud' (buy and operate
    accelerators); hosting/lessor miners are not buyers of compute. The R1 CSV has no explicit buyer flag."""
    r1 = pd.read_csv(path, usecols=["ticker", "market", "segment", "role"])
    us = r1[r1.market == "US"].dropna(subset=["ticker", "segment"]).copy()
    us["ticker"] = us.ticker.str.strip()
    us["segment"] = us.segment.str.strip()
    us = us.drop_duplicates(["ticker", "segment"]).reset_index(drop=True)
    cb = us[(us.segment == "neocloud") | us.role.fillna("").str.contains("AI cloud", case=False)].ticker
    return us[["ticker", "segment", "role"]], sorted(cb.unique())


# ------------------------------------------------------------------ facts (D-B loader, our tag set)
def load_facts_T(sym2sid):
    saved = bd.TAG_UNIT
    bd.TAG_UNIT = T_TAG_UNIT
    try:
        f = bd.load_facts(sym2sid)
    finally:
        bd.TAG_UNIT = saved
    drop = np.zeros(len(f), dtype=bool)
    for s, (d0, _) in MEMBER_FILED_FROM.items():
        drop |= (f.symbol.values == s) & (f.filed.values < np.datetime64(pd.Timestamp(d0)))
    f = f[~drop]
    log(f"facts after member-history filters: {len(f):,} rows ({int(drop.sum()):,} dropped: {', '.join(MEMBER_FILED_FROM)})")
    return f


def concepts(f):
    return {"rev": bd.concept(f, bd.REV_TAGS, "max", False),
            "gp": bd.concept(f, ["GrossProfit"], "first", False),
            "cost": bd.concept(f, ["CostOfRevenue", "CostOfGoodsAndServicesSold"], "max", False),
            "inv": bd.concept(f, ["InventoryNet"], "first", True),
            "rpo": bd.concept(f, ["RevenueRemainingPerformanceObligation"], "first", True),
            "capex": bd.concept(f, ["PaymentsToAcquirePropertyPlantAndEquipment"], "first", False)}


def first_fill(a, b):
    return np.where(np.isfinite(a), a, b)


def member_panel(V, fdates, syms):
    """Member-level PIT quantities on the synthetic grid fdates x syms (every member at every fdate, listed or not)."""
    fdates = np.sort(pd.DatetimeIndex(fdates).values.astype("datetime64[ns]"))
    nf, ns = len(fdates), len(syms)
    g = bd.Grid(np.repeat(fdates, ns), np.tile(np.arange(ns, dtype=np.int64), nf))
    E = {c: bd.latest(V[c], g)[0] for c in ("rev", "inv", "rpo", "capex")}
    q = lambda c, e: bd.quarter(V[c], g, e)
    t = lambda c, e: bd.ttm(V[c], g, e)
    er = E["rev"]
    out = {"fdate": g.fdate, "symbol": np.asarray(syms, dtype=object)[g.sid]}
    out["rq0"], out["rq12"], out["rq3"], out["rq15"] = q("rev", er), q("rev", er - 12), q("rev", er - 3), q("rev", er - 15)
    out["rt0"], out["rt12"] = t("rev", er), t("rev", er - 12)
    # gross profit of the same fiscal quarter: GrossProfit tag, else revenue - cost of revenue
    out["gq0"] = first_fill(q("gp", er), out["rq0"] - q("cost", er))
    out["gq12"] = first_fill(q("gp", er - 12), out["rq12"] - q("cost", er - 12))
    out["age_rev"] = np.where(np.isfinite(er), (g.fdate - bd.pk_to_date(er)) / np.timedelta64(1, "D"), np.nan)
    # inventory days = InventoryNet / TTM cost of revenue (cost tag, else revenue - gross profit) at the inventory period end
    ei = E["inv"]
    out["i0"], out["i12"] = bd.look(V["inv"], g, ei, 0), bd.look(V["inv"], g, ei - 12, 0)
    out["ct0"] = first_fill(t("cost", ei), t("rev", ei) - t("gp", ei))
    out["ct12"] = first_fill(t("cost", ei - 12), t("rev", ei - 12) - t("gp", ei - 12))
    ep = E["rpo"]
    out["p0"], out["p12"] = bd.look(V["rpo"], g, ep, 0), bd.look(V["rpo"], g, ep - 12, 0)
    ec = E["capex"]
    C = {k: t("capex", ec - k) for k in range(0, 3 * CAPEX_BACK_Q + 18, 3)}
    out["c0"], out["rcx"] = C[0], t("rev", ec)               # level and capex/revenue: latest period only
    # growth legs: the latest computable TTM pair, up to CAPEX_BACK_Q fiscal quarters older when the latest pair is missing
    n = len(C[0])
    cy0, cy12, cy3, cy15, cj = (np.full(n, np.nan) for _ in range(5))
    for j in range(CAPEX_BACK_Q + 1):
        a, b = C[3 * j], C[3 * j + 12]
        ok = np.isnan(cy0) & np.isfinite(a) & np.isfinite(b) & (b > 0)
        cy0[ok], cy12[ok], cy3[ok], cy15[ok], cj[ok] = a[ok], b[ok], C[3 * j + 3][ok], C[3 * j + 15][ok], j
    out["cy0"], out["cy12"], out["cy3"], out["cy15"], out["cy_back_q"] = cy0, cy12, cy3, cy15, cj
    return pd.DataFrame(out)


# ------------------------------------------------------------------ aggregation (pure functions; unit-tested)
AGG_COLS = ["n_rev", "rev_yoy", "rev_accel", "rev_yoy_ttm", "rev_yoy_med", "rev_disp", "age_days", "n_gm", "gm", "gm_chg", "n_inv",
            "inv_days", "inv_days_chg", "n_rpo", "rpo_yoy", "n_capex", "own_capex_ttm", "capex_to_rev", "own_capex_yoy",
            "own_capex_accel", "capex_back_q", "top_share"]


def _sum(M, col, mask):
    return M[col].where(mask).groupby(M.fdate).sum(min_count=1)


def _cnt(M, mask):
    return mask.groupby(M.fdate).sum()


def fin(s):
    return np.isfinite(s.astype(float))


def aggregate(M, fdates):
    """M: member rows (fdate, symbol, rq0..rcx) of ONE theme -> DataFrame indexed by fdate (all fdates) with Sum/Sum aggregates."""
    idx = pd.DatetimeIndex(np.sort(pd.unique(pd.DatetimeIndex(fdates))), name="fdate")
    o = pd.DataFrame(index=idx)
    if len(M) == 0:
        o = o.reindex(columns=AGG_COLS)
        for c in ("n_rev", "n_gm", "n_inv", "n_rpo", "n_capex"):
            o[c] = 0.0
        return o.astype(float)
    M = M.reset_index(drop=True)
    rq0, rq12, rq3, rq15 = M.rq0, M.rq12, M.rq3, M.rq15
    m2 = fin(rq0) & fin(rq12) & (rq12 > 0) & (rq0 >= 0)
    o["n_rev"] = _cnt(M, m2)
    o["rev_yoy"] = _sum(M, "rq0", m2) / _sum(M, "rq12", m2) - 1.0
    m4 = m2 & fin(rq3) & fin(rq15) & (rq15 > 0) & (rq3 >= 0)
    o["rev_accel"] = (_sum(M, "rq0", m4) / _sum(M, "rq12", m4)) - (_sum(M, "rq3", m4) / _sum(M, "rq15", m4))
    mt = fin(M.rt0) & fin(M.rt12) & (M.rt12 > 0) & (M.rt0 >= 0)
    o["rev_yoy_ttm"] = _sum(M, "rt0", mt) / _sum(M, "rt12", mt) - 1.0
    gy = (rq0 / rq12 - 1.0).where(m2)
    o["rev_yoy_med"] = gy.groupby(M.fdate).median()
    gyc = gy.clip(*DISP_CLIP)
    sd = gyc.groupby(M.fdate).std(ddof=1)
    o["rev_disp"] = sd.where(o.n_rev.reindex(sd.index) >= 3)
    o["age_days"] = M.age_rev.where(m2).groupby(M.fdate).mean()
    # gross margin of the latest fiscal quarter and its change vs the same quarter a year earlier
    gm0 = M.gq0 / rq0.where(rq0 > 0)
    gm12 = M.gq12 / rq12.where(rq12 > 0)
    mg = fin(M.gq0) & fin(rq0) & (rq0 > 0) & (gm0.abs() <= GM_ABS_MAX)
    o["n_gm"] = _cnt(M, mg)
    o["gm"] = _sum(M, "gq0", mg) / _sum(M, "rq0", mg)
    mg2 = mg & fin(M.gq12) & fin(rq12) & (rq12 > 0) & (gm12.abs() <= GM_ABS_MAX)
    o["gm_chg"] = _sum(M, "gq0", mg2) / _sum(M, "rq0", mg2) - _sum(M, "gq12", mg2) / _sum(M, "rq12", mg2)
    # inventory days (InventoryNet / TTM cost of revenue x 365) and the change vs a year earlier
    mi = fin(M.i0) & fin(M.ct0) & (M.ct0 > 0) & (M.i0 >= 0)
    o["n_inv"] = _cnt(M, mi)
    o["inv_days"] = 365.0 * _sum(M, "i0", mi) / _sum(M, "ct0", mi)
    mi2 = mi & fin(M.i12) & fin(M.ct12) & (M.ct12 > 0) & (M.i12 >= 0)
    o["inv_days_chg"] = 365.0 * (_sum(M, "i0", mi2) / _sum(M, "ct0", mi2) - _sum(M, "i12", mi2) / _sum(M, "ct12", mi2))
    # remaining performance obligations (ASC 606 tag; FY2018 onwards)
    mp = fin(M.p0) & fin(M.p12) & (M.p12 > 0) & (M.p0 >= 0)
    o["n_rpo"] = _cnt(M, mp)
    o["rpo_yoy"] = _sum(M, "p0", mp) / _sum(M, "p12", mp) - 1.0
    # own capex: TTM level, capex / revenue, yoy and acceleration
    mc = fin(M.c0) & (M.c0 >= 0)
    o["n_capex"] = _cnt(M, mc)
    o["own_capex_ttm"] = _sum(M, "c0", mc)
    mcr = mc & fin(M.rcx) & (M.rcx > 0)
    o["capex_to_rev"] = _sum(M, "c0", mcr) / _sum(M, "rcx", mcr)
    mc2 = fin(M.cy0) & fin(M.cy12) & (M.cy12 > 0) & (M.cy0 >= 0)
    o["own_capex_yoy"] = _sum(M, "cy0", mc2) / _sum(M, "cy12", mc2) - 1.0
    mc4 = mc2 & fin(M.cy3) & fin(M.cy15) & (M.cy15 > 0) & (M.cy3 >= 0)
    o["own_capex_accel"] = (_sum(M, "cy0", mc4) / _sum(M, "cy12", mc4)) - (_sum(M, "cy3", mc4) / _sum(M, "cy15", mc4))
    o["capex_back_q"] = M.cy_back_q.where(mc2).groupby(M.fdate).mean()
    # concentration: the largest member's share of the members' TTM revenue
    mr = fin(M.rt0) & (M.rt0 > 0)
    tot = _sum(M, "rt0", mr)
    o["top_share"] = M.rt0.where(mr).groupby(M.fdate).max() / tot
    o = o.reindex(index=idx, columns=AGG_COLS)
    for c in ("n_rev", "n_gm", "n_inv", "n_rpo", "n_capex"):
        o[c] = o[c].fillna(0.0)
    return o


def expanding_pct(x, min_prior=MIN_PRIOR):
    """Percentile of x[i] among the finite x[j], j < i (ties count half); NaN until >= min_prior prior values exist."""
    x = np.asarray(x, dtype=float)
    out = np.full(len(x), np.nan)
    hist = []
    for i, v in enumerate(x):
        if np.isfinite(v) and len(hist) >= min_prior:
            h = np.asarray(hist)
            out[i] = ((h < v).sum() + 0.5 * (h == v).sum()) / len(h)
        if np.isfinite(v):
            hist.append(v)
    return out


def add_composite(o, min_prior=MIN_PRIOR):
    """o: one theme's monthly series sorted by fdate, with rev_accel, gm_chg, inv_days_chg, cust_capex_accel."""
    P = []
    for col, sign, name in COMPONENTS:
        o[name] = expanding_pct(sign * o[col].values.astype(float), min_prior)
        P.append(o[name].values)
    P = np.column_stack(P)
    n = np.isfinite(P).sum(1)
    nseg = np.isfinite(P[:, :N_SEGMENT_SPECIFIC]).sum(1)
    ok = (n >= 2) & (nseg >= 1)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)   # all-NaN rows -> NaN, masked below
        mean = np.nanmean(P, axis=1) if P.size else np.array([])
    o["tight_comp"] = np.where(ok, mean, np.nan)
    o["tight_ncomp"] = np.where(ok, n, 0).astype(float)
    return o


def customer_pulse(M, fdates):
    """Sum/Sum TTM capex of a buyer set: level, yoy (matched) and acceleration (matched on all four TTM legs)."""
    a = aggregate(M, fdates)
    return pd.DataFrame({"ttm": a["own_capex_ttm"], "yoy": a["own_capex_yoy"], "accel": a["own_capex_accel"],
                         "n": a["n_capex"]}, index=a.index)


def symbol_map(T, members, fdates, cols):
    """Every (fdate, US R1 symbol) -> its segment's series; a symbol in several segments takes the segment with the max
    tight_comp at that fdate (NaN loses; all NaN -> first segment in CSV order). Returns the chosen segment per row."""
    seg = T[T.level == "segment"].set_index(["theme", "fdate"])
    rows = []
    fdates = pd.DatetimeIndex(np.sort(pd.unique(pd.DatetimeIndex(fdates))))
    for sym, grp in members.groupby("ticker", sort=False):
        segs = list(dict.fromkeys(grp.segment))
        comps = np.column_stack([seg["tight_comp"].reindex(pd.MultiIndex.from_product([[s], fdates])).values for s in segs])
        filled = np.where(np.isfinite(comps), comps, -np.inf)
        pick = np.argmax(filled, axis=1)            # ties and all-NaN -> the first segment
        chosen = np.asarray(segs, dtype=object)[pick]
        d = pd.DataFrame({"fdate": fdates, "symbol": sym, "T_segment": chosen, "T_n_segments": float(len(segs))})
        rows.append(d)
    S = pd.concat(rows, ignore_index=True)
    look = seg[cols].reset_index().rename(columns={"theme": "T_segment"})
    S = S.merge(look, on=["T_segment", "fdate"], how="left")
    return S


# ------------------------------------------------------------------ build
def compute_layer(f, us, cbuyers, fdates):
    """Facts (D-B loader output) + members -> (T, theme_meta, V). Pure in the facts: rows filed after a date cannot change any
    value at an fdate before it (tested in tests/test_layer_T.py)."""
    syms = sorted(set(us.ticker) | set(HYPERSCALERS) | set(cbuyers))
    have = set(f.symbol.unique())
    V = concepts(f)
    P = member_panel(V, fdates, syms)
    pulse_set = lambda mem: [m for m in mem if m in have and m not in EXCLUDE and m not in CAPEX_TAG_GAP]
    hyp = customer_pulse(P[P.symbol.isin(pulse_set(HYPERSCALERS))], fdates)
    cbp = customer_pulse(P[P.symbol.isin(pulse_set(cbuyers))], fdates)
    themes = []
    for s, g in us.groupby("segment", sort=True):
        themes.append(("segment", s, list(g.ticker)))
    for gname, g in us.assign(group=us.segment.map(group_of)).groupby("group", sort=True):
        themes.append(("group", gname, sorted(set(g.ticker))))
    themes.append(("customer", "cust:hyperscaler", list(HYPERSCALERS)))
    themes.append(("customer", "cust:compute_buyer", list(cbuyers)))
    capex_syms = set(np.asarray(syms, dtype=object)[V["capex"].sid.unique()]) if len(V["capex"]) else set()
    first_known = f.groupby("symbol").known.min()          # n_members_facts counts members with a fact known by fdate (PIT)
    parts, theme_meta = [], {}
    for level, name, mem in themes:
        used = pulse_set(mem) if level == "customer" else [m for m in mem if m in have and m not in EXCLUDE]
        o = aggregate(P[P.symbol.isin(used)], fdates)
        o["cust_capex_ttm"], o["cust_capex_yoy"], o["cust_capex_accel"] = hyp.ttm, hyp.yoy, hyp.accel
        o["cb_capex_ttm"], o["cb_capex_yoy"], o["cb_capex_accel"] = cbp.ttm, cbp.yoy, cbp.accel
        o = o.reset_index()
        if level != "customer":
            o = add_composite(o)
        o.insert(1, "theme", name)
        o.insert(2, "level", level)
        o.insert(3, "n_members", float(len(mem)))
        firsts = np.sort(first_known.reindex(used).dropna().values.astype("datetime64[ns]"))
        o.insert(4, "n_members_facts", np.searchsorted(firsts, o.fdate.values.astype("datetime64[ns]"), side="right").astype(float))
        parts.append(o)
        theme_meta[name] = {"level": level, "members": mem, "used": used,
                            "no_facts": [m for m in mem if m not in have],
                            "no_capex_tag": [m for m in used if m not in capex_syms],
                            "excluded": [m for m in mem if m in EXCLUDE or (level == "customer" and m in CAPEX_TAG_GAP)]}
    T = pd.concat(parts, ignore_index=True)
    for c in [c for c in T.columns if c not in ("fdate", "theme", "level")]:
        T[c] = T[c].astype("float32")
    T = T.sort_values(["level", "theme", "fdate"], kind="mergesort").reset_index(drop=True)
    assert not T.duplicated(["fdate", "theme"]).any()
    return T, theme_meta, V


def grid_fdates():
    fd_all = pq.read_table(SRC["G"], columns=["fdate"]).column("fdate").to_pandas()
    return pd.DatetimeIndex(np.sort(fd_all[fd_all >= START].unique()))


def build():
    us, cbuyers = load_members()
    fdates = grid_fdates()
    log(f"grid fdates: {len(fdates)} ({fdates.min().date()} -> {fdates.max().date()}); R1 US rows {len(us)} "
        f"({us.ticker.nunique()} symbols, {us.segment.nunique()} segments); compute buyers {cbuyers}")
    syms = sorted(set(us.ticker) | set(HYPERSCALERS) | set(cbuyers))
    f = load_facts_T({s: i for i, s in enumerate(syms)})
    have = set(f.symbol.unique())
    T, theme_meta, V = compute_layer(f, us, cbuyers, fdates)
    lagstats = {}
    for c, v in V.items():
        e = v.groupby(["sid", "pk"]).known.min().reset_index()
        e = e[e.pk >= 2012 * 12]
        lag = (e.known - pd.DatetimeIndex(bd.pk_to_date(e.pk.values))).dt.days
        lagstats[c] = {"symbols": int(v.sid.nunique()), "median_days": float(np.median(lag)) if len(lag) else None,
                       "p90_days": float(np.percentile(lag, 90)) if len(lag) else None}
    log("concepts: " + ", ".join(f"{c}={len(v):,}" for c, v in V.items()))
    log(f"layer_T: {len(T):,} rows, {T.theme.nunique()} themes ({(T.level == 'segment').sum() // len(fdates)} segments)")

    # symbol map
    scol = ["tight_comp", "tight_ncomp", "rev_yoy", "rev_accel", "rev_yoy_med", "rev_disp", "gm_chg", "inv_days_chg", "rpo_yoy",
            "capex_to_rev", "own_capex_yoy", "n_rev", "top_share", "cust_capex_yoy", "cust_capex_accel", "cb_capex_yoy",
            "cb_capex_accel"]
    S = symbol_map(T, us, fdates, scol)
    ren = {"tight_comp": "T_comp", "tight_ncomp": "T_comp_n"}
    S = S.rename(columns={c: ren.get(c, "T_" + c) for c in scol})
    S["T_group"] = S.T_segment.map(group_of)
    grp = T[T.level == "group"][["theme", "fdate", "tight_comp"]].rename(columns={"theme": "T_group", "tight_comp": "T_grp_comp"})
    S = S.merge(grp, on=["T_group", "fdate"], how="left")
    gp = pq.read_table(SRC["G"], columns=["fdate", "symbol"], filters=[("symbol", "in", sorted(us.ticker.unique()))]).to_pandas()
    gp["T_on_grid"] = 1
    S = S.merge(gp.drop_duplicates(["fdate", "symbol"]), on=["fdate", "symbol"], how="left")
    S["T_on_grid"] = S.T_on_grid.fillna(0).astype("int8")
    S["T_excluded"] = S.symbol.isin(EXCLUDE).astype("int8")
    S["T_has_facts"] = S.symbol.isin(have).astype("int8")
    for c in S.columns:
        if c.startswith("T_") and S[c].dtype == float:
            S[c] = S[c].astype("float32")
    first = ["fdate", "symbol", "T_segment", "T_group", "T_n_segments", "T_on_grid", "T_has_facts", "T_excluded", "T_comp",
             "T_comp_n", "T_grp_comp"]
    S = S[first + [c for c in S.columns if c not in first]].sort_values(["fdate", "symbol"], kind="mergesort")
    S = S.reset_index(drop=True)
    assert not S.duplicated(["fdate", "symbol"]).any()
    log(f"layer_T_symbol: {len(S):,} rows, {S.symbol.nunique()} symbols, on grid {int(S.T_on_grid.sum()):,}")

    os.makedirs(os.path.dirname(OUT_T), exist_ok=True)
    T.to_parquet(OUT_T, index=False)
    S.to_parquet(OUT_S, index=False)
    meta = {"built": time.strftime("%Y-%m-%d %H:%M:%S"), "sources": SRC,
            "facts_latest_filed": str(pd.Timestamp(f.filed.max()).date()), "fdates": [str(fdates.min().date()), str(fdates.max().date()), len(fdates)],
            "hyperscalers": HYPERSCALERS, "compute_buyers": cbuyers, "member_filed_from": MEMBER_FILED_FROM, "exclude": EXCLUDE,
            "capex_tag_gap": CAPEX_TAG_GAP,
            "min_prior_months": MIN_PRIOR, "components": [c[0] for c in COMPONENTS], "lags": lagstats,
            "rows": {"layer_T": int(len(T)), "layer_T_symbol": int(len(S))}, "themes": theme_meta}
    with open(OUT_META, "w") as fh:
        json.dump(meta, fh, indent=1, default=str)
    write_doc(T, S, meta)
    log(f"wrote {OUT_T}, {OUT_S}, {OUT_META}, {OUT_DOC}")
    return T, S, meta


# ------------------------------------------------------------------ doc
FEATURES = [
    ("rev_yoy", "Sum of members' latest discrete fiscal-quarter revenue / sum of the same quarters a year earlier - 1 (matched members)", "+"),
    ("rev_yoy_ttm", "Same on TTM revenue (smoother; matched members)", "+"),
    ("rev_accel", "rev_yoy minus the same aggregate one fiscal quarter earlier, both on the members with all four quarters", "+ (composite)"),
    ("rev_yoy_med", "Median of member revenue yoy (equal-weight check on the Sum/Sum figure)", "+"),
    ("rev_disp", "Std of member revenue yoy clipped to [-100%, +300%]; NaN below 3 members", "- broad-based tightness / ambiguous"),
    ("gm", "Sum of gross profit / sum of revenue, latest fiscal quarter (GrossProfit tag, else revenue - CostOfRevenue)", "+ level (diagnostic)"),
    ("gm_chg", "gm minus the same members' gm in the same quarter a year earlier (fraction; 0.10 = +10 pp)", "+ (composite)"),
    ("inv_days", "365 x sum of InventoryNet / sum of TTM cost of revenue at each member's latest balance-sheet date", "- level (diagnostic)"),
    ("inv_days_chg", "inv_days minus the same members' inv_days a year earlier (days)", "- (decline = tighter; composite)"),
    ("rpo_yoy", "Sum of RevenueRemainingPerformanceObligation / the same a year earlier - 1 (FY2018+ tag)", "+"),
    ("own_capex_ttm / own_capex_yoy / own_capex_accel", "The theme's own TTM PaymentsToAcquirePropertyPlantAndEquipment: level (latest period), yoy and change in yoy "
     "on each member's latest COMPUTABLE TTM pair (falls back up to 4 fiscal quarters when the latest pair is missing, e.g. GOOGL in 2016: Alphabet's "
     "first filings lack 2014 quarterly comparatives)", "ambiguous (supply response)"),
    ("capex_to_rev", "Sum of TTM capex / sum of TTM revenue at each member's latest capex period end", "ambiguous"),
    ("capex_back_q", "Mean number of fiscal quarters the capex growth legs fell back (0 = every member on its latest period)", "n/a (diagnostic)"),
    ("top_share", "Largest member's share of the members' TTM revenue (1.0 = the segment is one company)", "n/a (diagnostic)"),
    ("age_days", "Mean days from the revenue period end used to fdate (the effective publication lag)", "n/a (diagnostic)"),
    ("cust_capex_ttm / cust_capex_yoy / cust_capex_accel", "Hyperscaler set TTM capex: level (USD), yoy (matched), yoy minus the yoy one fiscal quarter earlier (matched on 4 legs)", "+ (accel in composite)"),
    ("cb_capex_ttm / cb_capex_yoy / cb_capex_accel", "Same for the AI compute-buyer set", "+"),
    ("pct_rev_accel / pct_gm_chg / pct_inv_decline / pct_cust_capex_accel", "Expanding percentile of each component within the theme's own prior months (>= 8; ties half)", "+"),
    ("tight_comp", "Mean of the available component percentiles (>= 2 incl. >= 1 segment-specific); 0..1", "+ (H2: leads revisions/returns 1-3 quarters)"),
    ("tight_ncomp", "Number of components in tight_comp (0 = no composite)", "n/a"),
    ("n_members / n_members_facts / n_rev / n_gm / n_inv / n_rpo / n_capex", "R1 US members (static list); members with any fact known by fdate; members in each aggregate at fdate", "n/a (coverage)"),
]


def fmt(x, p=1, pct=False):
    if x is None or not np.isfinite(x):
        return "-"
    return f"{x * 100:.{p}f}" if pct else f"{x:.{p}f}"


def write_doc(T, S, meta):
    seg = T[T.level == "segment"].copy()
    seg["year"] = seg.fdate.dt.year
    years = sorted(seg.year.unique())
    L = []
    L.append("# FEATURES_T - tightness layer (US filings, part 1 = validated quant layer; part 2 = judgment layer)")
    L.append(f"Generated by `code/build_layer_T_us.py` on {meta['built']} -> `data/layer_T.parquet` ({meta['rows']['layer_T']:,} rows, keyed fdate, theme) and "
             f"`data/layer_T_symbol.parquet` ({meta['rows']['layer_T_symbol']:,} rows, keyed fdate, symbol). Grid: the {meta['fdates'][2]} growth-model "
             f"`dataset_deep_v4a` fdates {meta['fdates'][0]} -> {meta['fdates'][1]}. Source [F] `growth-model/data/sec_facts_wide.parquet` (latest filing "
             f"{meta['facts_latest_filed']}); segments from `research/R1_beneficiaries.csv` (US rows). No model is fitted; nothing is fetched.")
    L.append("")
    L.append("## Point-in-time rules")
    L.append("1. Member facts follow lane D-B exactly (`code/build_booked_demand_us.py`, reused by import): known from `filed` + 1 day; period identity from each "
             "fact's own start/end; discrete quarter = direct 3-month fact else YTD difference (Q4 = FY - 9M); TTM = 12-month fact, else YTD + prior FY - prior YTD, "
             "else four quarters; latest vintage known at fdate; nothing carried more than 400 days. Revenue = max of the four revenue tags per period and filing.")
    L.append("2. Each member contributes its own latest fiscal period known at fdate; aggregates are Sum/Sum on MATCHED members (both legs of a growth or change "
             "known at fdate), so entry, exit and late filers never register as growth.")
    L.append(f"3. Composite percentiles compare a month only with STRICTLY EARLIER months of the same theme (>= {MIN_PRIOR} with a value), each computed as known then: "
             "no revision or future value enters any month.")
    ag = T[(T.level == "segment") & (T.fdate >= "2012-01-01")].age_days.dropna()
    L.append("4. Lag: a quarter is usable ~40 days after its period end (median; see table) and the aggregate at fdate describes quarters that ended "
             f"`age_days` before fdate (segments 2012+: p10 {ag.quantile(.1):.0f}, median {ag.median():.0f}, p90 {ag.quantile(.9):.0f} days). "
             "Expect the composite to trail physical tightness by about one reporting cycle.")
    lg = meta["lags"]
    L.append("")
    L.append("| concept (members) | symbols | median days period end -> known | p90 |")
    L.append("|---|---|---|---|")
    for c, s in lg.items():
        L.append(f"| {c} | {s['symbols']} | {fmt(s['median_days'], 0)} | {fmt(s['p90_days'], 0)} |")
    L.append("")
    L.append("## Member rules")
    L.append(f"- Hyperscaler set: {', '.join(meta['hyperscalers'])} (CRWV and NBIS enter when their filings exist). AI compute-buyer set (R1 rows in segment "
             f"`neocloud` or with 'AI cloud' in the role; the CSV has no explicit buyer flag): {', '.join(meta['compute_buyers'])}.")
    L.append("- Google before Alphabet's first filings (late 2015) is absent from [F] (GOOGL/GOOG map to CIK 1652044 only), so the hyperscaler pulse before 2016 is "
             "MSFT + META + ORCL (AMZN: see below); matched-set growth keeps every entry (GOOGL 2016, CRWV 2025-26, NBIS 2025) neutral.")
    for s, (d0, why) in meta["member_filed_from"].items():
        L.append(f"- {s}: facts filed before {d0} dropped - {why}.")
    for s, why in meta["exclude"].items():
        L.append(f"- {s}: excluded from aggregates (kept in the symbol map) - {why}.")
    for s, why in meta["capex_tag_gap"].items():
        L.append(f"- {s}: left out of the capex pulse at all dates (constant definition) - {why}. Fix: add that tag to the growth-model "
                 "extract (EDGAR companyfacts; free) and rebuild.")
    nofacts = sorted({m for t in meta["themes"].values() if t["level"] == "segment" for m in t["no_facts"]})
    L.append(f"- R1 US members with no us-gaap facts in [F] (foreign IFRS filers or not in the extract): {', '.join(nofacts)}. They take their segment's "
             "series in the symbol map but add nothing to it.")
    L.append("- Membership is today's R1 list applied to all history (look-ahead in WHO is a member, not in the values); replace with lane D-U's PIT entry dates "
             "when available. Pre-pivot histories of the same registrant are kept (RIOT, MARA, CLSK, SLNH, APLD: small revenue before mining/hosting).")
    nocx = sorted({m for t in meta["themes"].values() if t["level"] == "segment" for m in t["no_capex_tag"]})
    L.append("- Capex = PaymentsToAcquirePropertyPlantAndEquipment only (the extract has no PaymentsToAcquireProductiveAssets or real-estate capex tags). "
             f"Members with facts but never this tag (absent from capex aggregates): {', '.join(nocx)}. Finance-lease and off-balance-sheet data-centre "
             "spend (Meta-BlackRock vehicle, Microsoft lease shifts [R1 V4]) is in no capex tag.")
    L.append("")
    L.append("## Feature dictionary (layer_T.parquet; the symbol file carries the same series with a `T_` prefix)")
    L.append("| feature | definition | expected sign |")
    L.append("|---|---|---|")
    for a, b, c in FEATURES:
        L.append(f"| `{a}` | {b} | {c} |")
    L.append("Levels: `segment` = each R1 segment with a US member; `group` = `grp:<prefix>` families of segments (memory-hbm + memory-nand + memory-interface "
             "= grp:memory); some families are heterogeneous (grp:power mixes utilities, gas pipelines, TSLA and CAT) - use the segment level first; `customer` "
             "= cust:hyperscaler and cust:compute_buyer (own_capex_* = the set's pulse). Symbol file extras: `T_segment` (segment used; max composite when a symbol "
             "sits in several), `T_n_segments`, `T_group`, `T_grp_comp`, `T_on_grid` (pair exists in dataset_deep_v4a), `T_has_facts`, `T_excluded`. "
             "Join: wf_theme.py merges layer_T_symbol.parquet on (fdate, symbol); every column is `T_`-prefixed so nothing collides with B or P features.")
    L.append("")
    # coverage by segment and year
    L.append("## Coverage by segment and year")
    L.append("Cell = mean number of members with revenue yoy that year; `*` = tight_comp present in >= 6 months of the year; `-` = none. "
             "Column n = R1 US members / members with facts / top_share at the last fdate (1.00 = one company is the whole Sum/Sum).")
    hdr = "| segment | n | " + " | ".join(str(y)[2:] for y in years) + " |"
    L.append(hdr)
    L.append("|---|---|" + "---|" * len(years))
    for s, g in seg.groupby("theme"):
        tm = meta["themes"][s]
        cells = []
        for y in years:
            gy = g[g.year == y]
            n = gy.n_rev.mean()
            star = "*" if (gy.tight_comp.notna().sum() >= 6) else ""
            cells.append(("-" if not n or not np.isfinite(n) or n < 0.5 else f"{n:.0f}") + star)
        ts = g.sort_values("fdate").top_share.iloc[-1]
        L.append(f"| {s} | {len(tm['members'])}/{len(tm['used'])}/{fmt(ts, 2)} | " + " | ".join(cells) + " |")
    cm = seg.assign(has=seg.tight_comp.notna()).groupby(["year", "theme"]).has.sum()
    by = (cm >= 6).groupby(level=0).sum()
    sc = S.T_comp.notna().groupby(S.fdate.dt.year).mean()
    L.append("| segments with a composite | | " + " | ".join(str(int(by.get(y, 0))) for y in years) + " |")
    L.append("| % of R1 US symbols with T_comp | | " + " | ".join(f"{100 * sc.get(y, 0):.0f}" for y in years) + " |")
    L.append("")
    # memory example
    mem = T[(T.theme == "grp:memory")].copy()
    mm = meta["themes"]["grp:memory"]
    L.append("## Example: memory (grp:memory = " + ", ".join(mm["used"]) + "; Sum/Sum is dominated by MU) and the hyperscaler pulse, quarter-ends 2017-2026")
    L.append("Up-cycles to look for: 2017-18 (DRAM super-cycle) and 2024-26 (HBM/AI); down-cycles 2019 and 2022-23. Values as known at each fdate.")
    L.append("")
    L.append("| fdate | n_rev | rev_yoy % | rev_accel pp | gm % | gm_chg pp | inv_days | inv_days_chg | hyperscaler capex yoy % | capex accel pp | tight_comp |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|")
    ex = mem[(mem.fdate >= "2017-01-01") & (mem.fdate.dt.month.isin([3, 6, 9, 12]))]
    for r in ex.itertuples():
        L.append(f"| {r.fdate.date()} | {fmt(r.n_rev, 0)} | {fmt(r.rev_yoy, 0, True)} | {fmt(r.rev_accel, 0, True)} | {fmt(r.gm, 0, True)} | "
                 f"{fmt(r.gm_chg, 0, True)} | {fmt(r.inv_days, 0)} | {fmt(r.inv_days_chg, 0)} | {fmt(r.cust_capex_yoy, 0, True)} | "
                 f"{fmt(r.cust_capex_accel, 0, True)} | {fmt(r.tight_comp, 2)} |")
    L.append("")
    L.append("## Part 2 - judgment layer (hand-maintained; never blended silently into the quant layer)")
    L.append("`data/tightness_indicators.csv` holds one row per published print of each R1 section-R confirming indicator (columns indicator, segment, source_url, "
             "cadence, latest_value, latest_date, publication_date, threshold_confirm, threshold_refute, direction, then r1_constraint, unit, value_kind, "
             "evidence, claim_status, note). `latest_date` = the period the value describes; `publication_date` = when it became public (the PIT stamp; when R1 "
             "gives only a month, the month-end is used). Values were copied from research/R1_supply_chain_map.md with their [V#]/[S#] tags - nothing was "
             "fetched; measures R1 did not find say `to collect`. Thresholds are R1's proposed trip-wires (R1 header: 'not sourced values'); where R1 gave none "
             "the note says so.")
    L.append("Threshold grammar: `>=125`, `<100`, `=constrained` test the latest print; `2x<=0` = the latest two prints both satisfy; `falling` / `nonfalling` "
             "compare the latest print with the previous one; `2x_falling` / `2x_nonrising` = two consecutive prints. `code/update_tightness_indicators.py` "
             "validates the file (dates, publication not before the period for actuals, thresholds parse and agree with `direction`, segments exist in R1) and "
             "prints the scoreboard as of any month (`--asof`), PIT on publication_date: confirmed / refuted / open / no data, plus a month-by-month grid.")
    L.append("To update: append a row per new print (do not overwrite history), run `python3 code/update_tightness_indicators.py --check`.")
    L.append("The brief's 13 indicators map to 20 measures (R1 rank in brackets): GEV backlog+slots [3]; transformer lead time = power + GSU [3]; CBRE "
             "vacancy [1] and preleased share [7]; PJM price and shortfall [1]; DRAM and NAND contract q/q [2, 9]; InP statements [4]; ABF gap [5]; TSMC "
             "capex and CoWoS guide [6]; Vertiv backlog and book-to-bill [8]; Seagate EB y/y plus R1's second #9 trip-wire, enterprise SSD q/q [9]; "
             "Advantest/Teradyne orders [10]; copper [12]; MOFCOM suspension [13].")
    try:
        ti = _load_ti()
        df = ti.load()
        err, _ = ti.validate(df)
        st = ti.status_asof(df, meta["built"][:10])
        L.append("")
        L.append(f"Scoreboard as of {meta['built'][:10]} (validation: {len(err)} errors):")
        L.append("")
        L.append("| R1 | indicator | status | latest value | unit | period | published |")
        L.append("|---|---|---|---|---|---|---|")
        st = st.assign(rk=st.r1.astype(str).str.zfill(2)).sort_values(["rk", "indicator"])
        for r in st.itertuples():
            L.append(f"| {r.r1} | {r.indicator} | {r.status}{' (stale)' if r.stale else ''} | {r.value or '-'} | {r.unit} | "
                     f"{r.period or '-'} | {r.published or '-'} |")
    except Exception as e:                       # the quant layer must not fail on the hand-maintained file
        L.append(f"(scoreboard unavailable: {e})")
    L.append("")
    L.append("## Limitations")
    L.append("- US us-gaap filers only; the true customers of equipment and materials segments (TSMC, Samsung, SK hynix) are not in [F], so equipment segments "
             "use the hyperscaler pulse; a fab-capex pulse needs non-US data.")
    L.append("- Many R1 segments have 1-3 US members (top_share near 1.00): their 'segment' series is one company's fundamentals. grp:* rows pool families.")
    L.append("- Segment revenue is total company revenue (no XBRL segment dimensions in [F]); conglomerates (TSLA, CAT, ORCL, INTC) dilute their segment's signal.")
    L.append("- RPO exists from FY2018 only; inventory and gross margin are absent for REITs, utilities, software and pre-revenue names.")
    L.append(f"- [F] ends with filings of {meta['facts_latest_filed']} for these members: refresh before scoring live cohorts (the 2026-09-30 and 2026-10-06 rows "
             "carry early-September knowledge).")
    L.append("- Revenue growth includes M&A (e.g. Micron-Elpida 2013 lifts grp:memory in 2013-14); no organic adjustment is possible from [F].")
    with open(OUT_DOC, "w") as fh:
        fh.write("\n".join(L) + "\n")


def _load_ti():
    spec = importlib.util.spec_from_file_location("ti", f"{ROOT}/code/update_tightness_indicators.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def summary(T):
    """<= 20 lines: memory composite by year and the hyperscaler / compute-buyer capex yoy by year (December, else last month)."""
    mem = T[T.theme == "grp:memory"].set_index("fdate")
    hc = T[T.theme == "cust:hyperscaler"].set_index("fdate")
    print("year | memory tight_comp mean (min-max) | memory rev_yoy Dec | hyperscaler capex yoy Dec | compute-buyer capex yoy Dec")
    for y in range(2011, 2027):
        m = mem[mem.index.year == y]
        h = hc[hc.index.year == y]
        if not len(m):
            continue
        last_m, last_h = m.iloc[-1], h.iloc[-1]
        print(f"{y} | {fmt(m.tight_comp.mean(), 2)} ({fmt(m.tight_comp.min(), 2)}-{fmt(m.tight_comp.max(), 2)}) | "
              f"{fmt(last_m.rev_yoy, 0, True)}% | {fmt(last_h.own_capex_yoy, 0, True)}% | {fmt(last_h.cb_capex_yoy, 0, True)}%")


if __name__ == "__main__":
    try:
        if os.path.exists(DONE):
            os.remove(DONE)
        T, S, meta = build()
        summary(T)
        with open(DONE, "w") as fh:
            fh.write(time.strftime("%Y-%m-%d %H:%M:%S") + " ok\n")
        log("DONE")
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
