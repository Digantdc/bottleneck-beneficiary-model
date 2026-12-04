#!/usr/bin/env python3
"""build_booked_demand_us.py - Lane D-B (BRIEF.md s2 H1, s4 layer B): US booked-demand + filings-event features,
point-in-time, on the growth-model dataset_deep_v4a month-end grid from 2010-01.

Inputs (read-only; nothing is fetched from the web):
  [G] growth-model/data/dataset_deep_v4a.parquet  grid (fdate, symbol); log_price/log_dv only for the coverage tables
  [F] growth-model/data/sec_facts_wide.parquet    SEC XBRL company facts (us-gaap, undimensioned), cols symbol..fy
  [E] growth-model/data/edgar_8k_events.parquet   8-K item codes with acceptance time (UTC); covers ~55% of grid symbols
  [Z] growth-model/data/edgar/submissions.zip     SEC bulk submissions snapshot (2026-09-04), the same source [E] was
                                                  built from; read ONLY for grid symbols that [E] lacks (CIK from [F])
Outputs: data/booked_demand_us.parquet, data/booked_demand_us_meta.json, docs/FEATURES_B_us.md (generated)
Run:     python3 code/build_booked_demand_us.py          (about 2-4 minutes; writes state/lane_db_build.done at the end)

Point-in-time rules (full text in docs/FEATURES_B_us.md):
  facts   known from filed + 1 day; usable at formation date fdate iff known <= fdate. 8-K XBRL exhibits are skipped.
  period  each fact is keyed by its period end mapped to the nearest month-end (pk, integer months) and its duration in
          months (0 = instant; 3/6/9/12 = flows, +-20 days tolerance for 52/53-week years). fp/fy describe the FILING,
          not the fact, so they are not used to identify periods.
  latest  E*(concept, fdate) = the most recent period end known at fdate; every value is the latest-filed vintage of
          that (period, duration) known at fdate (restated comparatives replace originals only from their filing date).
  flows   discrete quarter Q(E) = direct 3-month fact, else YTD(E,d) - YTD(E-3m,d-3) for d in 12,9,6 (Q4 = FY - 9M);
          TTM(E) = 12-month fact ending at E, else YTD(E,d) + FY(E-d) - YTD(E-12m,d), else the sum of four quarters.
  carry   a concept is NaN once fdate is > 400 days after its latest period first became known (no longer carry).
  8-K     effective date = acceptance date in New York time, +1 day when accepted after 16:00 ET (growth-model rule);
          counted at fdate iff effective date <= fdate; original 8-K only (8-K/A not counted twice).
"""
import json
import os
import sys
import time
import zipfile

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.expanduser("~/Trading View/bottleneck-beneficiary-model")
GM = os.path.expanduser("~/Trading View/growth-model")
SRC = {"G": f"{GM}/data/dataset_deep_v4a.parquet", "F": f"{GM}/data/sec_facts_wide.parquet",
       "E": f"{GM}/data/edgar_8k_events.parquet", "Z": f"{GM}/data/edgar/submissions.zip"}
OUT_PQ = f"{ROOT}/data/booked_demand_us.parquet"
OUT_META = f"{ROOT}/data/booked_demand_us_meta.json"
OUT_DOC = f"{ROOT}/docs/FEATURES_B_us.md"
DONE = f"{ROOT}/state/lane_db_build.done"
START = pd.Timestamp("2010-01-01")
MAX_CARRY = 400            # days: never carry a value further than this past its first-known date
SRC8K_GRACE = 7            # days: 8-K window features are NaN for fdate > 8-K source end + grace (they would undercount)
KS = 10_000_000            # bkey = sid*KS + pk*100 + dur
DUR_OK = (3, 6, 9, 12)
EPOCH = pd.Timestamp("1970-01-01")
T0 = time.time()

TAG_UNIT = {
    "RevenueRemainingPerformanceObligation": "USD",
    "ContractWithCustomerLiability": "USD", "ContractWithCustomerLiabilityCurrent": "USD",
    "ContractWithCustomerLiabilityNoncurrent": "USD",
    "DeferredRevenue": "USD", "DeferredRevenueCurrent": "USD", "DeferredRevenueNoncurrent": "USD",
    "IncreaseDecreaseInContractWithCustomerLiability": "USD", "IncreaseDecreaseInDeferredRevenue": "USD",
    "Revenues": "USD", "RevenueFromContractWithCustomerExcludingAssessedTax": "USD", "SalesRevenueNet": "USD",
    "RevenueFromContractWithCustomerIncludingAssessedTax": "USD",
    "InventoryNet": "USD", "IncreaseDecreaseInInventories": "USD", "AccountsReceivableNetCurrent": "USD",
    "PaymentsToAcquirePropertyPlantAndEquipment": "USD", "PropertyPlantAndEquipmentNet": "USD",
    "StockIssuedDuringPeriodSharesNewIssues": "shares", "ProceedsFromIssuanceOrSaleOfEquity": "USD",
    "ProceedsFromIssuanceOfCommonStock": "USD", "CommonStockSharesOutstanding": "shares", "Assets": "USD",
}
REV_TAGS = ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax", "SalesRevenueNet",
            "RevenueFromContractWithCustomerIncludingAssessedTax"]


def log(msg):
    print(f"[{time.time() - T0:7.1f}s] {msg}", flush=True)


# ------------------------------------------------------------------ period keys
def month_key(dates):
    """Nearest month-end of each date as an integer month index (year*12 + month-1)."""
    d = pd.DatetimeIndex(dates)
    k = d.year.values.astype(np.int64) * 12 + d.month.values.astype(np.int64) - 1
    return np.where(d.day.values <= 15, k - 1, k)


def pk_to_date(pk):
    """Month-end date of a month index (float array with NaN allowed) -> datetime64 array (NaT for NaN)."""
    pk = np.asarray(pk, dtype=float)
    out = np.full(pk.shape, np.datetime64("NaT"), dtype="datetime64[ns]")
    ok = np.isfinite(pk)
    if ok.any():
        k = pk[ok].astype(np.int64)
        first = pd.to_datetime({"year": k // 12, "month": k % 12 + 1, "day": np.ones(len(k), dtype=int)})
        out[ok] = (first + pd.offsets.MonthEnd(0)).values
    return out


def dur_months(start, end):
    """Duration in months (3/6/9/12) of [start, end]; -1 when outside +-20 days of a whole quarter multiple."""
    days = (pd.DatetimeIndex(end) - pd.DatetimeIndex(start)).days.values.astype(float) + 1.0
    m = np.rint(days / 30.4375)
    ok = (np.abs(days - m * 30.4375) <= 20) & np.isin(m, DUR_OK)
    return np.where(ok, m, -1).astype(np.int64)


def growth(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    out = np.full(a.shape, np.nan)
    ok = np.isfinite(a) & np.isfinite(b) & (b > 0)
    out[ok] = a[ok] / b[ok] - 1.0
    return out


def ratio(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    out = np.full(a.shape, np.nan)
    ok = np.isfinite(a) & np.isfinite(b) & (b > 0)
    out[ok] = a[ok] / b[ok]
    return out


# ------------------------------------------------------------------ as-of engine
class Grid:
    """(fdate, sid) rows sorted by fdate; every lookup returns an array aligned to these rows."""

    def __init__(self, fdate, sid):
        self.fdate = pd.DatetimeIndex(fdate).values.astype("datetime64[ns]")
        self.sid = np.asarray(sid, dtype=np.int64)
        assert np.all(self.fdate[1:] >= self.fdate[:-1]), "grid must be sorted by fdate"
        self.n = len(self.sid)


def make_vintages(df):
    """df: sid, pk, dur, known, val -> one row per (sid, pk, dur, known), sorted by known, with bkey."""
    v = df[["sid", "pk", "dur", "known", "val"]].copy()
    v = v.groupby(["sid", "pk", "dur", "known"], as_index=False, sort=False).val.last()
    v["bkey"] = v.sid.astype(np.int64) * KS + v.pk.astype(np.int64) * 100 + v.dur.astype(np.int64)
    return v.sort_values("known", kind="mergesort").reset_index(drop=True)


def look(V, g, pk, dur):
    """Value of (sid, period pk, duration dur) as known at each grid fdate (latest vintage with known <= fdate)."""
    pk = np.asarray(pk, dtype=float)
    if pk.ndim == 0:
        pk = np.full(g.n, float(pk))
    dur = np.broadcast_to(np.asarray(dur, dtype=np.int64), pk.shape)
    ok = np.isfinite(pk)
    out = np.full(g.n, np.nan)
    if not ok.any() or len(V) == 0:
        return out
    L = pd.DataFrame({"fdate": g.fdate[ok],
                      "bkey": g.sid[ok] * KS + pk[ok].astype(np.int64) * 100 + dur[ok],
                      "i": np.flatnonzero(ok)})
    m = pd.merge_asof(L, V[["known", "bkey", "val"]], left_on="fdate", right_on="known", by="bkey",
                      direction="backward")
    out[m.i.values] = m.val.values
    return out


def latest(V, g, max_carry=MAX_CARRY):
    """E*(fdate): most recent period end (pk) known at fdate, and the date it first became known.
    Returns (E, kset) with E = NaN when nothing is known or when fdate - kset > max_carry days."""
    E = np.full(g.n, np.nan)
    kset = np.full(g.n, np.datetime64("NaT"), dtype="datetime64[ns]")
    if len(V) == 0:
        return E, kset
    ev = V.groupby(["sid", "pk"], as_index=False).known.min()
    ev = ev.sort_values(["sid", "known", "pk"]).reset_index(drop=True)
    ev["rk"] = ev.groupby("sid").pk.cummax()
    ev["kset"] = ev.known.where(ev.pk == ev.rk)
    ev["kset"] = ev.groupby("sid").kset.ffill()
    ev = ev.sort_values("known", kind="mergesort")
    L = pd.DataFrame({"fdate": g.fdate, "sid": g.sid, "i": np.arange(g.n)})
    m = pd.merge_asof(L, ev[["known", "sid", "rk", "kset"]], left_on="fdate", right_on="known", by="sid",
                      direction="backward")
    E[m.i.values] = m.rk.values
    kset[m.i.values] = m.kset.values
    age = (g.fdate - kset) / np.timedelta64(1, "D")
    E[~(age <= max_carry)] = np.nan
    return E, kset


def quarter(V, g, pk):
    """Discrete fiscal-quarter value of a flow ending at pk: direct 3-month fact, else YTD difference."""
    pk = np.asarray(pk, dtype=float)
    q = look(V, g, pk, 3)
    for d in (12, 9, 6):
        need = np.isnan(q) & np.isfinite(pk)
        if not need.any():
            break
        p = np.where(need, pk, np.nan)
        a = look(V, g, p, d)
        b = look(V, g, p - 3, d - 3)
        q = np.where(need & np.isfinite(a) & np.isfinite(b), a - b, q)
    return q


def ttm(V, g, pk):
    """Trailing-12-month value of a flow ending at pk (12m fact, else YTD + prior FY - prior YTD, else 4 quarters)."""
    pk = np.asarray(pk, dtype=float)
    t = look(V, g, pk, 12)
    for d in (9, 6, 3):
        need = np.isnan(t) & np.isfinite(pk)
        if not need.any():
            break
        p = np.where(need, pk, np.nan)
        a = look(V, g, p, d)
        fy = look(V, g, p - d, 12)
        pr = look(V, g, p - 12, d)
        ok = need & np.isfinite(a) & np.isfinite(fy) & np.isfinite(pr)
        t = np.where(ok, a + fy - pr, t)
    need = np.isnan(t) & np.isfinite(pk)
    if need.any():
        p = np.where(need, pk, np.nan)
        qs = [quarter(V, g, p - 3 * j) for j in range(4)]
        s = qs[0] + qs[1] + qs[2] + qs[3]
        t = np.where(need & np.isfinite(s), s, t)
    return t


# ------------------------------------------------------------------ facts -> concepts
def load_facts(sym2sid):
    tab = pq.read_table(SRC["F"], columns=["symbol", "cik", "tag", "unit", "start", "end", "val", "filed", "form"],
                        filters=[("tag", "in", list(TAG_UNIT))])
    f = tab.to_pandas()
    n_raw = len(f)
    f = f[f.symbol.isin(sym2sid)]
    f = f[f.unit.values == f.tag.map(TAG_UNIT).values]
    f = f[~f.form.isin(["8-K", "8-K/A"])]
    f["end"] = pd.to_datetime(f.end, errors="coerce")
    f["start"] = pd.to_datetime(f.start, errors="coerce")
    f["filed"] = pd.to_datetime(f.filed, errors="coerce")
    f = f.dropna(subset=["end", "filed", "val"])
    f["known"] = f.filed + pd.Timedelta(days=1)
    f["sid"] = f.symbol.map(sym2sid).astype(np.int64)
    f["pk"] = month_key(f.end)
    inst = f.start.isna().values
    dur = np.zeros(len(f), dtype=np.int64)
    if (~inst).any():
        dur[~inst] = dur_months(f.start.values[~inst], f.end.values[~inst])
    f["dur"] = dur
    f = f[inst | (f.dur.values > 0)]
    log(f"facts: {n_raw:,} rows for {len(TAG_UNIT)} tags -> {len(f):,} usable rows on {f.sid.nunique():,} grid symbols")
    return f


def concept(f, tags, how, instant):
    x = f[f.tag.isin(tags) & ((f.dur == 0) if instant else (f.dur > 0))]
    if how == "max":
        x = x.groupby(["sid", "pk", "dur", "known"], as_index=False).val.max()
    elif how == "first":   # priority order of tags
        x = x.assign(r=x.tag.map({t: i for i, t in enumerate(tags)})).sort_values("r")
        x = x.drop_duplicates(["sid", "pk", "dur", "known"], keep="first")
    return make_vintages(x)


def combo_liability(f, total, cur, nc):
    """Total if reported in the filing; else current + noncurrent if both; else current alone."""
    x = f[f.tag.isin([total, cur, nc]) & (f.dur == 0)]
    p = x.pivot_table(index=["sid", "pk", "dur", "known"], columns="tag", values="val", aggfunc="last")
    for t in (total, cur, nc):
        if t not in p:
            p[t] = np.nan
    v = p[total].where(p[total].notna(), p[cur] + p[nc])
    v = v.where(v.notna(), p[cur])
    out = v.rename("val").reset_index().dropna(subset=["val"])
    return make_vintages(out)


# ------------------------------------------------------------------ 8-K events
def eff_date(accepted_utc, filed):
    """growth-model rule: New York date of acceptance, +1 day when accepted after 16:00:00 ET; filed+1 if no time."""
    acc = pd.to_datetime(accepted_utc, utc=True, errors="coerce")
    et = acc.dt.tz_convert("America/New_York")
    d = et.dt.tz_localize(None).dt.normalize()
    secs = et.dt.hour * 3600 + et.dt.minute * 60 + et.dt.second
    eff = d + pd.to_timedelta((secs > 16 * 3600).astype(int), unit="D")
    return eff.fillna(pd.to_datetime(filed) + pd.Timedelta(days=1))


def read_zip_8k(ciks):
    """8-K rows (cik, accepted, filed, items) for the given CIKs from the local SEC bulk submissions.zip."""
    rows, missing = [], []
    with zipfile.ZipFile(SRC["Z"]) as z:
        names = set(z.namelist())
        for cik in sorted(set(int(c) for c in ciks)):
            main = f"CIK{cik:010d}.json"
            if main not in names:
                missing.append(cik)
                continue
            j = json.loads(z.read(main))
            blocks = [j.get("filings", {}).get("recent", {})]
            for fpage in j.get("filings", {}).get("files", []):
                if fpage.get("name") in names:
                    blocks.append(json.loads(z.read(fpage["name"])))
            for b in blocks:
                if not b or "form" not in b:
                    continue
                n = len(b["form"])
                acc = b.get("acceptanceDateTime", [""] * n)
                itm = b.get("items", [""] * n)
                fd = b.get("filingDate", [""] * n)
                for k in range(n):
                    if b["form"][k] == "8-K":
                        rows.append((cik, acc[k] or None, fd[k], itm[k] or ""))
    z8 = pd.DataFrame(rows, columns=["cik", "accepted", "filed", "items"])
    z8["accepted"] = pd.to_datetime(z8.accepted, utc=True, errors="coerce")
    z8["filed"] = pd.to_datetime(z8.filed, errors="coerce")
    return z8, missing


def window_counts(ev_sid, ev_day, g_sid, g_day, win):
    """Count events with day in (g_day - win, g_day] per sid (both arrays int)."""
    key = np.sort(ev_sid.astype(np.int64) * 100_000 + ev_day.astype(np.int64))
    gk = g_sid.astype(np.int64) * 100_000 + g_day.astype(np.int64)
    return (np.searchsorted(key, gk, "right") - np.searchsorted(key, gk - win, "right")).astype(float)


def days_since(ev_sid, ev_day, g_sid, g_day):
    key = np.sort(ev_sid.astype(np.int64) * 100_000 + ev_day.astype(np.int64))
    gk = g_sid.astype(np.int64) * 100_000 + g_day.astype(np.int64)
    j = np.searchsorted(key, gk, "right") - 1
    out = np.full(len(gk), np.nan)
    ok = j >= 0
    kk = key[np.where(ok, j, 0)]
    ok &= (kk // 100_000) == g_sid
    out[ok] = (g_day[ok] - (kk[ok] % 100_000)).astype(float)
    return out


# ------------------------------------------------------------------ main build
def build():
    G = pd.read_parquet(SRC["G"], columns=["fdate", "symbol", "log_price", "log_dv"])
    G = G[G.fdate >= START].sort_values(["fdate", "symbol"], kind="mergesort").reset_index(drop=True)
    syms = sorted(G.symbol.unique())
    sym2sid = {s: i for i, s in enumerate(syms)}
    G["sid"] = G.symbol.map(sym2sid).astype(np.int64)
    g = Grid(G.fdate.values, G.sid.values)
    gday = ((G.fdate - EPOCH).dt.days).values.astype(np.int64)
    log(f"grid: {g.n:,} rows, {len(syms):,} symbols, {G.fdate.min().date()} -> {G.fdate.max().date()}")

    f = load_facts(sym2sid)
    V = {
        "rpo": concept(f, ["RevenueRemainingPerformanceObligation"], "first", True),
        "cl": combo_liability(f, "ContractWithCustomerLiability", "ContractWithCustomerLiabilityCurrent",
                              "ContractWithCustomerLiabilityNoncurrent"),
        "dr": combo_liability(f, "DeferredRevenue", "DeferredRevenueCurrent", "DeferredRevenueNoncurrent"),
        "inv": concept(f, ["InventoryNet"], "first", True),
        "ar": concept(f, ["AccountsReceivableNetCurrent"], "first", True),
        "sh": concept(f, ["CommonStockSharesOutstanding"], "first", True),
        "assets": concept(f, ["Assets"], "first", True),
        "rev": concept(f, REV_TAGS, "max", False),
        "capex": concept(f, ["PaymentsToAcquirePropertyPlantAndEquipment"], "first", False),
        "dcl": concept(f, ["IncreaseDecreaseInContractWithCustomerLiability", "IncreaseDecreaseInDeferredRevenue"],
                       "first", False),
        "dinv": concept(f, ["IncreaseDecreaseInInventories"], "first", False),
        "shiss": concept(f, ["StockIssuedDuringPeriodSharesNewIssues"], "first", False),
        "eqpro": concept(f, ["ProceedsFromIssuanceOrSaleOfEquity", "ProceedsFromIssuanceOfCommonStock"], "first", False),
    }
    # spliced booked-demand balance: contract liabilities where reported, else deferred revenue (same filing)
    cl_k = V["cl"].assign(src=1)
    dr_k = V["dr"].assign(src=2)
    sp = pd.concat([cl_k, dr_k]).sort_values("src").drop_duplicates(["sid", "pk", "dur", "known"], keep="first")
    V["cldr"] = make_vintages(sp)
    lagstats = {}
    for c, v in V.items():
        e = v.groupby(["sid", "pk"]).known.min().reset_index()
        e = e[e.pk >= 2012 * 12]   # after the XBRL phase-in; earlier periods first appear as comparatives
        lag = (e.known - pd.DatetimeIndex(pk_to_date(e.pk.values))).dt.days
        lagstats[c] = {"vintage_rows": int(len(v)), "symbols": int(v.sid.nunique()),
                       "median_days_period_end_to_known": float(np.median(lag)) if len(lag) else None,
                       "p90_days": float(np.percentile(lag, 90)) if len(lag) else None,
                       "share_over_120d": float((lag > 120).mean()) if len(lag) else None}
    log("concepts: " + ", ".join(f"{c}={len(v):,}" for c, v in V.items()))

    E, KS_ = {}, {}
    for c in V:
        E[c], KS_[c] = latest(V[c], g)
    log("latest period ends done")

    out = {}
    # --- RPO
    r0 = look(V["rpo"], g, E["rpo"], 0)
    rq = look(V["rpo"], g, E["rpo"] - 3, 0)
    ry = look(V["rpo"], g, E["rpo"] - 12, 0)
    rqy = look(V["rpo"], g, E["rpo"] - 15, 0)
    out["rpo"] = r0
    rev_ttm_rpo = ttm(V["rev"], g, E["rpo"])
    out["rpo_to_rev_ttm"] = ratio(r0, rev_ttm_rpo / 4.0)
    out["rpo_g_qoq"] = growth(r0, rq)
    out["rpo_g_yoy"] = growth(r0, ry)
    out["rpo_accel"] = out["rpo_g_yoy"] - growth(rq, rqy)
    out["rpo_age_days"] = np.where(np.isfinite(r0), (g.fdate - pk_to_date(E["rpo"])) / np.timedelta64(1, "D"), np.nan)
    log("rpo features done")
    # --- contract liabilities / deferred revenue / spliced proxy
    for c, name in (("cl", "contract_liab_g_yoy"), ("dr", "defrev_g_yoy"), ("cldr", "cldr_g_yoy")):
        out[name] = growth(look(V[c], g, E[c], 0), look(V[c], g, E[c] - 12, 0))
    bp = np.where(np.isfinite(out["rpo_g_yoy"]), out["rpo_g_yoy"], out["cldr_g_yoy"])
    out["bookings_proxy_g_yoy"] = bp
    out["bookings_proxy_src"] = np.where(np.isfinite(out["rpo_g_yoy"]), 1.0, np.where(np.isfinite(out["cldr_g_yoy"]), 2.0, np.nan))
    del out["cldr_g_yoy"]
    out["dcl_ttm_to_rev"] = ratio(ttm(V["dcl"], g, E["dcl"]), ttm(V["rev"], g, E["dcl"]))
    log("contract-liability / deferred-revenue features done")
    # --- revenue
    q0 = quarter(V["rev"], g, E["rev"])
    qy = quarter(V["rev"], g, E["rev"] - 12)
    qq = quarter(V["rev"], g, E["rev"] - 3)
    qqy = quarter(V["rev"], g, E["rev"] - 15)
    out["rev_g_yoy"] = growth(q0, qy)
    out["rev_accel"] = out["rev_g_yoy"] - growth(qq, qqy)
    out["rev_ttm"] = ttm(V["rev"], g, E["rev"])
    log("revenue features done")
    # --- inventory / receivables
    i0 = look(V["inv"], g, E["inv"], 0)
    iy = look(V["inv"], g, E["inv"] - 12, 0)
    out["inv_g_yoy"] = growth(i0, iy)
    days0 = ratio(i0, ttm(V["rev"], g, E["inv"])) * 365.0
    days1 = ratio(iy, ttm(V["rev"], g, E["inv"] - 12)) * 365.0
    out["inv_days_chg"] = days0 - days1
    a0 = look(V["ar"], g, E["ar"], 0)
    ay = look(V["ar"], g, E["ar"] - 12, 0)
    out["ar_minus_rev_g_yoy"] = growth(a0, ay) - growth(quarter(V["rev"], g, E["ar"]), quarter(V["rev"], g, E["ar"] - 12))
    out["dinv_ttm_to_rev"] = ratio(ttm(V["dinv"], g, E["dinv"]), ttm(V["rev"], g, E["dinv"]))
    log("inventory / receivables features done")
    # --- capex and funding
    c0 = ttm(V["capex"], g, E["capex"])
    cy = ttm(V["capex"], g, E["capex"] - 12)
    out["capex_g_yoy"] = growth(c0, cy)
    out["capex_to_rev"] = ratio(c0, ttm(V["rev"], g, E["capex"]))
    sh_at = look(V["sh"], g, E["shiss"], 0)
    sh_latest = look(V["sh"], g, E["sh"], 0)
    sh_den = np.where(np.isfinite(sh_at), sh_at, sh_latest)
    out["equity_issuance_12m"] = ratio(ttm(V["shiss"], g, E["shiss"]), sh_den)
    out["eq_proceeds_12m_to_assets"] = ratio(ttm(V["eqpro"], g, E["eqpro"]), look(V["assets"], g, E["eqpro"], 0))
    log("capex / funding features done")
    # --- staleness: days since the latest filing that delivered any loaded fact
    fl = f[["sid", "filed"]].drop_duplicates()
    out["filing_age_days"] = days_since(fl.sid.values, ((fl.filed - EPOCH).dt.days + 1).values, g.sid, gday) + 1.0

    # --- 8-K events
    e = pd.read_parquet(SRC["E"], columns=["cik", "symbol", "form", "filed", "accepted", "items"])
    src_end = e.accepted.max()
    e8 = e[(e.form == "8-K") & e.symbol.isin(sym2sid)].copy()
    covered_e = set(e8.symbol) | set(e[e.symbol.isin(sym2sid)].symbol)
    smap = pq.read_table(SRC["F"], columns=["symbol", "cik"]).to_pandas().drop_duplicates()
    smap = pd.concat([smap, e[["symbol", "cik"]].drop_duplicates()]).drop_duplicates("symbol")
    sym2cik = dict(zip(smap.symbol, smap.cik.astype(np.int64)))
    need = sorted(s for s in syms if s not in covered_e and s in sym2cik)
    rng = np.random.RandomState(7)
    val_syms = sorted(rng.choice(sorted(s for s in covered_e if s in sym2cik), size=60, replace=False))
    z8, zmiss = read_zip_8k([sym2cik[s] for s in need + list(val_syms)])
    log(f"8-K: parquet covers {len(covered_e):,} grid symbols; zip supplement for {len(need):,} symbols "
        f"({len(zmiss)} CIKs absent from zip); zip 8-K rows read {len(z8):,}")
    # validation: zip vs parquet on 60 symbols the parquet covers
    vrows = []
    for s in val_syms:
        ee = e8[e8.symbol == s]
        a = set(zip(pd.to_datetime(ee.filed).dt.strftime("%Y-%m-%d"), ee["items"].fillna("")))
        zz = z8[(z8.cik == sym2cik[s]) & (z8.accepted.isna() | (z8.accepted <= src_end))]
        b = set(zip(zz.filed.dt.strftime("%Y-%m-%d"), zz["items"].fillna("")))
        vrows.append((s, len(a), len(b), len(a & b)))
    vdf = pd.DataFrame(vrows, columns=["symbol", "n_parquet", "n_zip", "n_both"])
    val = {"symbols": len(vdf), "n_parquet": int(vdf.n_parquet.sum()), "n_zip": int(vdf.n_zip.sum()),
           "n_both": int(vdf.n_both.sum()), "symbols_exact_match": int(((vdf.n_parquet == vdf.n_both) & (vdf.n_zip == vdf.n_both)).sum())}
    log(f"8-K zip-vs-parquet validation: {val}")
    cik2syms = {}
    for s in need:
        cik2syms.setdefault(sym2cik[s], []).append(s)
    zs = z8[z8.cik.isin(cik2syms)].copy()
    zs["symbol"] = zs.cik.map(cik2syms)
    zs = zs.explode("symbol")
    zs = zs[zs.accepted.isna() | (zs.accepted <= src_end)]
    ev = pd.concat([e8[["symbol", "filed", "accepted", "items"]].assign(src="parquet"),
                    zs[["symbol", "filed", "accepted", "items"]].assign(src="zip")], ignore_index=True)
    ev["eff"] = eff_date(ev.accepted, ev.filed)
    ev["sid"] = ev.symbol.map(sym2sid).astype(np.int64)
    ev["day"] = ((ev.eff - EPOCH).dt.days).astype(np.int64)
    it = "," + ev["items"].fillna("").astype(str).str.replace(" ", "", regex=False) + ","
    cov_syms = covered_e | set(zs.symbol) | set(s for s in need if sym2cik[s] not in zmiss)
    cov = G.symbol.isin(cov_syms).values & (G.fdate.values <= (src_end.tz_convert(None) + pd.Timedelta(days=SRC8K_GRACE)).to_datetime64())
    for code, name, win in (("1.01", "n_8k_i101_90", 90), ("1.01", "n_8k_i101_365", 365),
                            ("8.01", "n_8k_801_90", 90), ("1.02", "n_8k_i102_365", 365)):
        m = it.str.contains("," + code + ",", regex=False).values
        out[name] = np.where(cov, window_counts(ev.sid.values[m], ev.day.values[m], g.sid, gday, win), np.nan)
    m = it.str.contains(",1.01,", regex=False).values
    ds = days_since(ev.sid.values[m], ev.day.values[m], g.sid, gday)
    out["days_since_i101"] = np.where(cov, ds, np.nan)
    out["cov_8k"] = np.where(cov, 1.0, np.nan)
    log("8-K features done")

    # --- assemble
    cols = list(FEATURES)
    D = pd.DataFrame({"fdate": G.fdate.values, "symbol": G.symbol.values})
    for c in cols:
        x = np.asarray(out[c], dtype=float)
        x[~np.isfinite(x)] = np.nan
        D[c] = x.astype(np.float32)
    D = D.sort_values(["fdate", "symbol"]).reset_index(drop=True)
    tmp = OUT_PQ + ".tmp"
    D.to_parquet(tmp, index=False)
    os.replace(tmp, OUT_PQ)
    log(f"wrote {OUT_PQ}: {len(D):,} rows x {len(cols)} features")

    # --- coverage tables (share of rows with a value), all grid rows and liquidity-floored rows
    fl_mask = ((np.exp(G.log_dv.astype(float)) >= 1e7) & (np.exp(G.log_price.astype(float)) >= 5)).values
    yr = G.fdate.dt.year.values
    cov_all, cov_fl = {}, {}
    for c in cols:
        nn = D[c].notna().values  # D is in grid order (both sorted by fdate, symbol)
        cov_all[c] = pd.Series(nn).groupby(yr).mean().round(4).to_dict()
        cov_fl[c] = pd.Series(nn[fl_mask]).groupby(yr[fl_mask]).mean().round(4).to_dict()
    n_fl = pd.Series(fl_mask).groupby([yr, G.fdate.values]).sum().groupby(level=0).mean().round(1).to_dict()
    meta = {"built": pd.Timestamp.now().isoformat(timespec="seconds"), "sources": SRC,
            "rows": int(len(D)), "symbols": int(D.symbol.nunique()),
            "fdate_range": [str(D.fdate.min().date()), str(D.fdate.max().date())],
            "facts_snapshot_max_filed": str(f.filed.max().date()), "eightk_source_end_utc": str(src_end),
            "eightk_zip_validation": val, "eightk_zip_supplement_symbols": len(need), "eightk_zip_missing_ciks": len(zmiss),
            "eightk_covered_symbols": len(cov_syms),
            "concept_lags": lagstats, "floored_rows_per_month_by_year": {int(k): v for k, v in n_fl.items()},
            "coverage_all_rows_by_year": {c: {int(k): v for k, v in d.items()} for c, d in cov_all.items()},
            "coverage_floored_rows_by_year": {c: {int(k): v for k, v in d.items()} for c, d in cov_fl.items()},
            "rules": {"max_carry_days": MAX_CARRY, "facts_known": "filed + 1 day", "eightk_eff": "ET date, +1 day after 16:00 ET",
                      "eightk_nan_after": f"source end + {SRC8K_GRACE} days"}}
    with open(OUT_META + ".tmp", "w") as fh:
        json.dump(meta, fh, indent=1, default=str)
    os.replace(OUT_META + ".tmp", OUT_META)
    hc = hand_check(f, sym2sid)
    write_doc(meta, hc)
    log(f"wrote {OUT_META} and {OUT_DOC}")


# ------------------------------------------------------------------ hand check (two names) + doc
def hand_check(f, sym2sid):
    """NVDA revenue FY2024 (FYE 2024-01-28) and MU capex FY2024 (FYE 2024-08-29): raw facts -> derived quarters."""
    lines = []
    cases = [("NVDA", REV_TAGS, "max", "2023-01-29", "2024-01-28", ["2024-01-31", "2024-02-29"],
              "published FY2024 quarterly revenue $7,192m / $13,507m / $18,120m / $22,103m, FY $60,922m"),
             ("MU", ["PaymentsToAcquirePropertyPlantAndEquipment"], "first", "2023-09-01", "2024-08-29",
              ["2024-09-30", "2024-10-31"], "10-Q cash-flow statements give only YTD capex (3M/6M/9M), the 10-K gives FY")]
    for sym, tags, how, fs, fe, asof, note in cases:
        sid = sym2sid[sym]
        x = f[(f.sid == sid) & f.tag.isin(tags) & (f.dur > 0) & (f.end > pd.Timestamp(fs)) & (f.end <= pd.Timestamp(fe))]
        x = x[x.start >= pd.Timestamp(fs) - pd.Timedelta(days=3)].sort_values(["end", "dur", "filed"])
        x = x.drop_duplicates(["tag", "start", "end", "val"], keep="first")
        lines.append(f"**{sym}** ({', '.join(sorted(set(x.tag)))}; {note}). Raw facts, first filing of each (start, end):\n")
        lines.append("| start | end | months | value ($m) | filed | form |\n|---|---|---|---|---|---|")
        for r in x.itertuples():
            lines.append(f"| {r.start.date()} | {r.end.date()} | {r.dur} | {r.val / 1e6:,.0f} | {r.filed.date()} | {r.form} |")
        V = concept(f[f.sid == sid], tags, how, False)
        pks = sorted(set(month_key(x.end)))
        lines.append("\nDerived discrete quarters and TTM as known at each formation date (NaN = not yet filed):\n")
        lines.append("| fdate | " + " | ".join(f"Q ending {pk_to_date([p])[0].astype('datetime64[D]')}" for p in pks) + " | TTM at FY end |")
        lines.append("|---" * (len(pks) + 2) + "|")
        for d in asof:
            gg = Grid([pd.Timestamp(d)], [sid])
            qs = [quarter(V, gg, np.array([float(p)]))[0] for p in pks]
            t = ttm(V, gg, np.array([float(pks[-1])]))[0]
            lines.append(f"| {d} | " + " | ".join("NaN" if np.isnan(q) else f"{q / 1e6:,.0f}" for q in qs) +
                         f" | {'NaN' if np.isnan(t) else f'{t / 1e6:,.0f}'} |")
        lines.append("")
    return "\n".join(lines)


FEATURES = {
    # name: (definition, availability, expected sign, group)
    "rpo": ("RevenueRemainingPerformanceObligation at the latest period end E* known at fdate (USD, latest vintage)", "F", "+ (size of booked demand)", "B"),
    "rpo_to_rev_ttm": ("RPO(E*) / (TTM revenue ending at E* / 4): quarters of revenue already booked", "F", "+", "B"),
    "rpo_g_qoq": ("RPO(E*) / RPO(E*-3m) - 1 (NaN for annual-only disclosers)", "F", "+", "B"),
    "rpo_g_yoy": ("RPO(E*) / RPO(E*-12m) - 1", "F", "+ (H1 headline)", "B"),
    "rpo_accel": ("rpo_g_yoy(E*) - rpo_g_yoy(E*-3m), i.e. change in yoy growth vs the prior fiscal quarter", "F", "+", "B"),
    "rpo_age_days": ("fdate - E* (period end of the RPO used, nearest month-end); staleness of the RPO fact", "F", "- / neutral", "B"),
    "contract_liab_g_yoy": ("Contract liabilities (ContractWithCustomerLiability, else Current+Noncurrent, else Current) yoy growth at E*", "F", "+", "B"),
    "defrev_g_yoy": ("Deferred revenue (DeferredRevenue, else Current+Noncurrent, else Current) yoy growth at E* (pre-ASC 606 proxy)", "F", "+", "B"),
    "bookings_proxy_g_yoy": ("rpo_g_yoy where available, else spliced contract-liability/deferred-revenue yoy (CL preferred within a filing)", "F", "+", "B"),
    "bookings_proxy_src": ("source of bookings_proxy_g_yoy: 1 = RPO, 2 = contract liabilities / deferred revenue", "F", "n/a (flag)", "B"),
    "dcl_ttm_to_rev": ("TTM IncreaseDecreaseInContractWithCustomerLiability (else ...InDeferredRevenue) / TTM revenue: billings in excess of revenue", "F", "+", "B"),
    "rev_g_yoy": ("Latest discrete fiscal-quarter revenue / same quarter a year earlier - 1 (revenue = max of the 4 revenue tags per period and filing)", "F", "+", "R"),
    "rev_accel": ("rev_g_yoy(E*) - rev_g_yoy(E*-3m)", "F", "+", "R"),
    "rev_ttm": ("TTM revenue at E* (USD); size and denominator", "F", "- (size)", "R"),
    "inv_g_yoy": ("InventoryNet(E*) / InventoryNet(E*-12m) - 1", "F", "- (inventory build), + in a shortage", "W"),
    "inv_days_chg": ("Days of sales in inventory, 365*Inv/TTM revenue, at E* minus the same a year earlier", "F", "-", "W"),
    "ar_minus_rev_g_yoy": ("AccountsReceivableNetCurrent yoy growth minus the same-quarter revenue yoy growth (both at the AR period end)", "F", "-", "W"),
    "dinv_ttm_to_rev": ("TTM IncreaseDecreaseInInventories / TTM revenue (positive = inventory build)", "F", "-", "W"),
    "capex_g_yoy": ("TTM PaymentsToAcquirePropertyPlantAndEquipment / the TTM a year earlier - 1", "F", "ambiguous (+ capacity for booked demand, - asset growth)", "C"),
    "capex_to_rev": ("TTM capex / TTM revenue at the capex period end", "F", "ambiguous", "C"),
    "equity_issuance_12m": ("TTM StockIssuedDuringPeriodSharesNewIssues / CommonStockSharesOutstanding (same period end, else latest)", "F", "- (issuance)", "C"),
    "eq_proceeds_12m_to_assets": ("TTM ProceedsFromIssuanceOrSaleOfEquity (else ...OfCommonStock) / Assets at the same period end", "F", "- (issuance); + for funded capacity builds", "C"),
    "filing_age_days": ("fdate - filed date of the most recent filing that delivered any loaded XBRL fact", "F", "- / neutral", "S"),
    "n_8k_i101_90": ("Count of 8-K filings with Item 1.01 (material definitive agreement), effective date in (fdate-90d, fdate]", "K", "+ (H1/H3)", "K"),
    "n_8k_i101_365": ("Same, (fdate-365d, fdate]", "K", "+", "K"),
    "days_since_i101": ("fdate - effective date of the latest Item 1.01 8-K (NaN if none in the covered history)", "K", "- (recent is better)", "K"),
    "n_8k_801_90": ("Count of 8-K filings with Item 8.01 (other events) in (fdate-90d, fdate]", "K", "+/- (news flow)", "K"),
    "n_8k_i102_365": ("Count of 8-K filings with Item 1.02 (termination of a material agreement) in the last 365 days", "K", "-", "K"),
    "cov_8k": ("1 when the symbol's 8-K history is covered ([E] or [Z]) and fdate is inside the source window; NaN otherwise", "K", "n/a (flag)", "K"),
}


def write_doc(meta, hc):
    yrs = sorted(int(y) for y in meta["floored_rows_per_month_by_year"])
    hdr = "| feature | " + " | ".join(str(y)[2:] for y in yrs) + " |\n|---" * 1 + "|---" * len(yrs) + "|"
    rows = [f"| floored names / month | " + " | ".join(f"{meta['floored_rows_per_month_by_year'][y]:.0f}" for y in yrs) + " |"]
    for c in FEATURES:
        d = meta["coverage_floored_rows_by_year"][c]
        rows.append(f"| {c} | " + " | ".join(f"{100 * d.get(y, 0):.0f}" for y in yrs) + " |")
    lag = meta["concept_lags"]
    lagtxt = "; ".join(f"{c} {v['median_days_period_end_to_known']:.0f}d (p90 {v['p90_days']:.0f}d, {100 * v['share_over_120d']:.0f}% > 120d)"
                       for c, v in lag.items() if v["median_days_period_end_to_known"] is not None)
    grp = {"B": "Booked demand", "R": "Revenue", "W": "Working capital", "C": "Capex and funding", "S": "Staleness", "K": "8-K filing events"}
    body = []
    for gk, gname in grp.items():
        body.append(f"\n### {gname}\n\n| feature | definition | availability | expected sign |\n|---|---|---|---|")
        for c, (d, a, s, gg) in FEATURES.items():
            if gg == gk:
                av = ("filed + 1 day; latest period end known; NaN beyond 400 days after it was first known" if a == "F"
                      else "8-K acceptance (ET, +1 day after 16:00); NaN where coverage is missing")
                body.append(f"| `{c}` | {d} | {av} | {s} |")
    v = meta["eightk_zip_validation"]
    txt = f"""# FEATURES_B_us - booked demand + filings events (US), point-in-time
Generated by `code/build_booked_demand_us.py` on {meta['built']} -> `data/booked_demand_us.parquet` ({meta['rows']:,} rows, {meta['symbols']:,} symbols,
{meta['fdate_range'][0]} -> {meta['fdate_range'][1]}; keys fdate, symbol on the growth-model `dataset_deep_v4a` month-end grid; every feature float32, NaN = unknown).
Sources: [F] `growth-model/data/sec_facts_wide.parquet` (snapshot: latest filing {meta['facts_snapshot_max_filed']}); [E] `growth-model/data/edgar_8k_events.parquet`
(ends {meta['eightk_source_end_utc']}); [Z] `growth-model/data/edgar/submissions.zip` (same SEC bulk snapshot; used only for the {meta['eightk_zip_supplement_symbols']:,}
grid symbols [E] lacks, e.g. NVDA, SMCI, VRT, VST, PLTR). Zip-vs-[E] check on {v['symbols']} symbols both cover: {v['n_both']:,} of {v['n_parquet']:,} [E] 8-Ks found
in [Z] ({v['symbols_exact_match']} symbols identical).

## Point-in-time rules
1. A fact is known from `filed` + 1 day and used at formation date fdate only if known <= fdate (a 10-Q filed on fdate is not used).
2. Period identity comes from the fact's own `start`/`end`, never from `fp`/`fy` (those describe the filing: a Q2 10-Q tagged fp=Q2 also carries
   prior-year 3M and 6M comparatives; a 10-K tagged fp=FY carries three fiscal years). Period end -> nearest month-end (handles 52/53-week years);
   duration -> 3/6/9/12 months within +-20 days; other durations (transition periods) are dropped. 8-K XBRL exhibits are skipped (rare, partial).
3. For each symbol, concept and fdate: E* = the most recent period end known at fdate; each value is the latest-filed vintage of that period known
   at fdate (a restated comparative replaces the original only from its own filing date). Lagged values (E*-3m, E*-12m, E*-15m) follow the same rule.
4. Quarterly flows (the fp FY vs Q1-Q3 de-duplication): the discrete quarter is the direct 3-month fact when filed; otherwise YTD(E, d) - YTD(E-3m, d-3)
   for d = 12, 9, 6 with both legs present (so Q4 = FY - 9M YTD, Q2 = 6M - 3M); TTM = the 12-month fact ending at E, else YTD(E,d) + FY(E-d) -
   YTD(E-12m,d), else the sum of four discrete quarters. FY cumulative values are never added to quarterly values directly.
5. Never carried more than 400 days: a concept is NaN once fdate is more than 400 days after its latest period was first known.
6. Revenue = max of Revenues / RevenueFromContractWithCustomerExcludingAssessedTax / SalesRevenueNet / ...IncludingAssessedTax for the same period
   and filing (handles the 2018 ASC 606 re-tagging; comparatives are re-tagged in the same filing). Liabilities: the total tag if filed, else
   Current + Noncurrent, else Current.
7. 8-K: effective date = acceptance date in New York time, +1 day when accepted after 16:00:00 ET (growth-model convention); original 8-K only
   (8-K/A not double counted); window features are NaN for fdate later than the 8-K source end + {SRC8K_GRACE} days (2026-09-30, 2026-10-06 cohorts).
Days from period end to first knowledge (periods ending 2012+; '> 120d' = history first seen later, e.g. in an IPO prospectus or a
restated comparative): {lagtxt}.

## Feature dictionary
{chr(10).join(body)}

Not built, with reason: market-cap scaled features (RPO / market cap, proceeds / market cap) - the grid's `log_price` is split-adjusted backwards
(NVDA 2024-03-28 = $90.36) while filed share counts are as-reported, so price x shares is wrong across splits; needs a TV market-cap history or a
split register. Net share-count growth is split-contaminated for the same reason. Absent issuance tags are NaN, not zero (unknown).

## Coverage by year (% of liquidity-floored rows with a value; floor = exp(log_dv) >= $10m and split-adjusted price >= $5)
{hdr}
{chr(10).join(rows)}

## Hand check of the flow rule on two names
{hc}
"""
    with open(OUT_DOC + ".tmp", "w") as fh:
        fh.write(txt)
    os.replace(OUT_DOC + ".tmp", OUT_DOC)


if __name__ == "__main__":
    try:
        if os.path.exists(DONE):
            os.remove(DONE)
        build()
        with open(DONE, "w") as fh:
            fh.write(time.strftime("%Y-%m-%d %H:%M:%S") + " ok\n")
        log("DONE")
    except Exception:
        import traceback
        traceback.print_exc()
        sys.exit(1)
