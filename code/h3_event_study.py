#!/usr/bin/env python3
"""Lane M-H3 -- H3/H4 event study on local prices (offline; pandas/numpy/pyarrow only).

H3 (BRIEF.md section 2): when large players sign with smaller counterparties, the counterparties
re-rate within 1-2 quarters of the announcement; a second leg follows first revenue recognition.
H4: business-model pivots re-rate when the first contract lands, not when intent is announced.

Events : research/R2_deals.csv, ONLY rows whose `verification` starts with VERIFIED and that carry a
         supplier_ticker (57 rows, 31 tickers). Same ticker + same day rows are merged into one event.
Prices : US   -> growth-model/data/ohlcv_deep.parquet (split-adjusted daily closes)
         other-> sp500-dashboard/data/ohlcv.parquet (local currency; also fills US gaps, e.g. GOOGL)
Bench  : SPY  -> sp500-dashboard/data/benchmarks.parquet
         theme EW -> daily equal-weight return of data/theme_universe_provisional.parquet members
                     (US panel; leave-one-out when the event stock is itself a member)
Size   : value_usd_m / today's mcap (sp500-dashboard/web/data/fundamentals.json rows[sym].mcap, USD) -- crude;
         a price-scaled variant beside it; and the point-in-time ratio for US names from data/mcap_pit_us.parquet
         (lane D-M): previous month-end shares_adj x adjusted close on t-1 (confidence high/medium, domestic
         filers only; t-1 rather than day 0 so the announcement jump does not enter the denominator).
Pivots : intent dates from research/R2_capex_backlog.md section (c) where given; otherwise the first
         filing in the local EDGAR full-text cache (data/edgar_fts/pivot_*) that uses the pivot
         vocabulary (a reproducible but early-biased proxy). BTC-USD (macro_series.parquet) as context.

Run    : python3 code/h3_event_study.py [--boot 10000] [--seed 7]
Writes : results/h3_event_study_v0.json and results/h3_event_study_v0.md
"""
from __future__ import annotations

import argparse
import gzip
import json
import math
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.dataset as ds

ROOT = Path(__file__).resolve().parents[1]
TVDIR = ROOT.parent
PATHS = {
    "deals": ROOT / "research" / "R2_deals.csv",
    "capex_doc": ROOT / "research" / "R2_capex_backlog.md",
    "universe": ROOT / "data" / "theme_universe_provisional.parquet",
    "fts": ROOT / "data" / "edgar_fts",
    "deep": TVDIR / "growth-model" / "data" / "ohlcv_deep.parquet",
    "cockpit": TVDIR / "sp500-dashboard" / "data" / "ohlcv.parquet",
    "bench": TVDIR / "sp500-dashboard" / "data" / "benchmarks.parquet",
    "fund": TVDIR / "sp500-dashboard" / "web" / "data" / "fundamentals.json",
    "macro": TVDIR / "sp500-dashboard" / "data" / "macro_series.parquet",
    "mcap_pit": ROOT / "data" / "mcap_pit_us.parquet",  # lane D-M (docs/MCAP_PIT.md), added 2026-10-08
}
OUT_MD = ROOT / "results" / "h3_event_study_v0.md"
OUT_JSON = ROOT / "results" / "h3_event_study_v0.json"
PRICE_START = pd.Timestamp("2020-01-01")

# name, first offset, last offset (trading days of the stock's own calendar; day 0 = announcement day,
# or the next trading day when announced on a non-trading day). Window return = close[b] / close[a-1] - 1.
WINDOWS = [
    ("pre60", -60, -1), ("pre5", -5, -1), ("d0", 0, 0), ("d01", 0, 1), ("react", 0, 5),
    ("drift1", 6, 63), ("drift2", 64, 126), ("drift3", 127, 252),
    ("q1", 0, 63), ("q2", 0, 126), ("y1", 0, 252), ("post6_126", 6, 126), ("post6_252", 6, 252),
]
WIN = {w: (a, b) for w, a, b in WINDOWS}
REQUIRED = ["pre60", "react", "drift1", "drift2", "drift3"]  # the brief's five windows (+ d0)

CLASS_ORDER = ["firm", "up-to", "undisclosed", "intent", "equity"]
CLASS_LABEL = {
    "firm": "Firm lease / take-or-pay / firm contract",
    "up-to": "Up-to / contingent / backstop / warrant cap",
    "undisclosed": "Definitive deal, value undisclosed",
    "intent": "Intent / LOI / MoU / non-binding / press-only",
    "equity": "Equity investment / JV financing",
}
CLASS_PRIORITY = {"firm": 0, "undisclosed": 1, "up-to": 2, "equity": 3, "intent": 4, "other": 5}
SIZE_ORDER = ["<0.1", "0.1-0.5", "0.5-1", ">1", "unknown"]
# Rows whose `notes` say the deal was disclosed inside a results release (day-0 mixes deal + earnings).
WITH_RESULTS = {"R013", "R058", "R061", "R096", "R104", "R115"}
# research/R2_capex_backlog.md section (c): the only two datable intents in the doc.
PIVOT_DOC_INTENT = {
    "IREN": ("2024-01-02", 'R2_capex_backlog.md (c): "pivot began early 2024" (search summary); '
                           "first trading day of 2024 used"),
    "NOKIA.HE": ("2024-06-27", "R2_capex_backlog.md (c): Infinera $2.3B acquisition announced 2024-06-27"),
}
PIVOT_TICKERS = ["IREN", "CIFR", "WULF", "HUT", "CORZ", "APLD", "NOKIA.HE", "RIOT", "NBIS"]


# ----------------------------------------------------------------------------- pure helpers (tested)
def rid(idx: int) -> str:
    """CSV data-row index (0-based) -> the R-id used by R2b_verification_log.md (1-based)."""
    return "R%03d" % (int(idx) + 1)


def vtag_of(evidence) -> str:
    m = re.search(r"v:([A-Za-z\-/]+)", str(evidence or ""))
    return m.group(1).lower() if m else ""


def classify_deal(vtag: str, deal_type: str) -> str:
    """Map the R2b value flag (v:...) + deal_type onto the five deal classes."""
    t = (vtag or "").lower()
    dt = (deal_type or "").lower()
    if t.startswith(("equity", "project-cost")):
        return "equity"
    if t.startswith(("intent", "press")):
        return "intent"
    if t.startswith("potential-base"):
        return "firm"  # CORZ's own wording for signed lease contract value
    if t.startswith(("up-to", "contingent", "backstop", "potential")):
        return "up-to"
    if t.startswith(("firm", "contracted", "expansion-commitment")):
        return "firm"
    if t.startswith("none"):
        if "contract" not in dt and any(k in dt for k in ("mou", "non-binding", "framework")):
            return "intent"
        if "equity" in dt:
            return "equity"
        return "undisclosed"
    return "other"


def buyer_group(buyer: str) -> str:
    s = (buyer or "").lower()
    rules = [
        ("ai developers", "AI developers (aggregate)"), ("fluidstack", "Fluidstack (Google-backstopped)"),
        ("hyperscaler", "Unnamed hyperscaler"), ("same high-investment-grade tenant", "Unnamed hyperscaler"),
        ("openai", "OpenAI"), ("meta", "Meta"), ("microsoft", "Microsoft"), ("amazon", "Amazon"),
        ("aws", "Amazon"), ("alphabet", "Alphabet"), ("google", "Alphabet"), ("nvidia", "Nvidia"),
        ("apple", "Apple"), ("coreweave", "CoreWeave"), ("anthropic", "Anthropic"),
        ("brookfield", "Brookfield"), ("defense", "US government"), ("us government", "US government"),
        ("softbank", "SoftBank"), ("oracle", "Oracle"), ("amd", "AMD"), ("switch", "Switch"),
        ("blackstone", "Blackstone"),
    ]
    for key, name in rules:
        if key in s:
            return name
    return buyer or "unknown"


def size_bucket(ratio) -> str:
    if ratio is None or not np.isfinite(ratio):
        return "unknown"
    if ratio < 0.1:
        return "<0.1"
    if ratio < 0.5:
        return "0.1-0.5"
    if ratio <= 1.0:
        return "0.5-1"
    return ">1"


def window_return(closes: np.ndarray, i0: int, a: int, b: int) -> float:
    """close[i0+b] / close[i0+a-1] - 1; NaN when the window starts before the data or has not matured."""
    s, e = i0 + a - 1, i0 + b
    if s < 0 or e >= len(closes) or e < s:
        return float("nan")
    return float(closes[e] / closes[s] - 1.0)


def asof_value(level: pd.Series, d, tol_days: int = 6) -> float:
    """Last value on or before d, if it is no older than tol_days calendar days."""
    idx = level.index.searchsorted(pd.Timestamp(d), side="right") - 1
    if idx < 0:
        return float("nan")
    if (pd.Timestamp(d) - level.index[idx]).days > tol_days:
        return float("nan")
    return float(level.iloc[idx])


def bench_return(level: pd.Series, d_start, d_end, tol_days: int = 6) -> float:
    s, e = asof_value(level, d_start, tol_days), asof_value(level, d_end, tol_days)
    return e / s - 1.0 if (np.isfinite(s) and np.isfinite(e) and s > 0) else float("nan")


def boot_ci(x, B: int = 10000, seed: int = 7, alpha: float = 0.05):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 3:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    m = x[rng.integers(0, len(x), size=(B, len(x)))].mean(axis=1)
    return (float(np.quantile(m, alpha / 2)), float(np.quantile(m, 1 - alpha / 2)))


def cluster_boot_ci(x, groups, B: int = 10000, seed: int = 7, alpha: float = 0.05):
    """Resample tickers (clusters) with replacement; mean over all events of the drawn tickers."""
    x = np.asarray(x, float)
    g = np.asarray(groups)
    ok = np.isfinite(x)
    x, g = x[ok], g[ok]
    uniq = np.unique(g)
    if len(uniq) < 3:
        return (float("nan"), float("nan"))
    sums = np.array([x[g == u].sum() for u in uniq])
    cnts = np.array([(g == u).sum() for u in uniq])
    rng = np.random.default_rng(seed)
    draw = rng.integers(0, len(uniq), size=(B, len(uniq)))
    m = sums[draw].sum(axis=1) / cnts[draw].sum(axis=1)
    return (float(np.quantile(m, alpha / 2)), float(np.quantile(m, 1 - alpha / 2)))


def binom_two_sided(k: int, n: int) -> float:
    if n == 0:
        return float("nan")
    pmf = [math.comb(n, i) * 0.5 ** n for i in range(n + 1)]
    lo, hi = sum(pmf[: k + 1]), sum(pmf[k:])
    return float(min(1.0, 2 * min(lo, hi)))


def n_required(sigma: float, delta: float, z_alpha: float = 1.959964, z_power: float = 0.841621) -> float:
    """Events needed to detect a mean excess of `delta` (two-sided 5%, 80% power), iid events."""
    if not (np.isfinite(sigma) and delta > 0):
        return float("nan")
    return float(((z_alpha + z_power) * sigma / delta) ** 2)


def summarize(x, groups=None, B: int = 10000, seed: int = 7) -> dict:
    x = np.asarray(x, float)
    ok = np.isfinite(x)
    xv = x[ok]
    n = int(len(xv))
    out = {"n": n}
    if n == 0:
        return out
    k = int((xv > 0).sum())
    out.update(mean=float(xv.mean()), median=float(np.median(xv)), sd=float(xv.std(ddof=1)) if n > 1 else None,
               share_pos=k / n, binom_p=binom_two_sided(k, n))
    lo, hi = boot_ci(xv, B, seed)
    out.update(ci_lo=lo, ci_hi=hi)
    if groups is not None:
        clo, chi = cluster_boot_ci(x[ok], np.asarray(groups)[ok], B, seed)
        out.update(cl_lo=clo, cl_hi=chi, n_tickers=int(len(np.unique(np.asarray(groups)[ok]))))
    return out


# ----------------------------------------------------------------------------- data loading
def load_events():
    raw = pd.read_csv(PATHS["deals"])
    raw["rid"] = [rid(i) for i in raw.index]
    ver = raw[raw["verification"].astype(str).str.startswith("VERIFIED") & raw["supplier_ticker"].notna()].copy()
    ver["vtag"] = ver["evidence"].map(vtag_of)
    ver["deal_class"] = [classify_deal(t, d) for t, d in zip(ver["vtag"], ver["deal_type"])]
    ds_ = ver["date_announced"].astype(str)
    ver["date_quality"] = np.where(ds_.str.fullmatch(r"\d{4}-\d{2}"), "month-only", "exact")
    ver.loc[ver["evidence"].astype(str).str.contains("date=upper-bound"), "date_quality"] = "upper-bound"
    ver["date"] = pd.to_datetime(ds_, format="%Y-%m-%d", errors="coerce")
    ver["buyer_group"] = ver["buyer"].map(buyer_group)
    ver["with_results"] = ver["rid"].isin(WITH_RESULTS)
    n_rows, n_tick = len(ver), ver["supplier_ticker"].nunique()
    # merge same ticker + same day (WULF 2025-08-14: Fluidstack lease + Google backstop/warrants)
    events = []
    for (tk, ds_key), g in ver.groupby(["supplier_ticker", ds_], sort=False):
        g = g.assign(_p=g["deal_class"].map(CLASS_PRIORITY)).sort_values("_p")
        p = g.iloc[0].to_dict()
        p["merged_rids"] = list(g["rid"])
        p["merged_classes"] = list(g["deal_class"])
        events.append(p)
    ev = pd.DataFrame(events).sort_values(["date_announced", "supplier_ticker"]).reset_index(drop=True)
    return raw, ver, ev, n_rows, n_tick


def _read_closes(path, symbols, start):
    if not symbols:
        return pd.DataFrame(columns=["symbol", "date", "close"])
    t = ds.dataset(str(path)).to_table(
        columns=["symbol", "date", "close"],
        filter=pc.field("symbol").isin(sorted(set(symbols))) & (pc.field("date") >= start))
    df = t.to_pandas()
    df["date"] = pd.to_datetime(df["date"]).dt.normalize()
    df = df[np.isfinite(df["close"]) & (df["close"] > 0)]
    return df.drop_duplicates(["symbol", "date"], keep="last").sort_values(["symbol", "date"])


def load_prices(symbols, start=PRICE_START):
    """US closes from the deep panel; anything missing there (non-US, GOOGL) from the cockpit panel."""
    deep = _read_closes(PATHS["deep"], symbols, start)
    missing = sorted(set(symbols) - set(deep["symbol"]))
    ck = _read_closes(PATHS["cockpit"], missing, start)
    src = {s: "growth-model/data/ohlcv_deep.parquet" for s in deep["symbol"].unique()}
    src.update({s: "sp500-dashboard/data/ohlcv.parquet" for s in ck["symbol"].unique()})
    out = {}
    for s, g in pd.concat([deep, ck]).groupby("symbol"):
        out[s] = pd.Series(g["close"].values, index=pd.DatetimeIndex(g["date"].values), name=s)
    return out, src


def load_spy():
    t = ds.dataset(str(PATHS["bench"])).to_table(columns=["symbol", "date", "close"],
                                                 filter=pc.field("symbol") == "SPY").to_pandas()
    t["date"] = pd.to_datetime(t["date"]).dt.normalize()
    t = t.drop_duplicates("date").sort_values("date")
    return pd.Series(t["close"].values, index=pd.DatetimeIndex(t["date"].values), name="SPY")


def load_btc():
    try:
        m = pd.read_parquet(PATHS["macro"], filters=[("symbol", "==", "BTC-USD")])
    except Exception:
        return pd.Series(dtype=float)
    m["date"] = pd.to_datetime(m["date"]).dt.normalize()
    m = m.drop_duplicates("date").sort_values("date")
    return pd.Series(m["close"].values, index=pd.DatetimeIndex(m["date"].values), name="BTC")


class ThemeEW:
    """Daily equal-weight return of the provisional theme universe on the SPY calendar."""

    def __init__(self, spy: pd.Series):
        uni = pd.read_parquet(PATHS["universe"], columns=["symbol", "market"])
        syms = sorted(uni.loc[uni["market"] == "US", "symbol"].unique())
        px, src = load_prices(syms)
        self.n_universe, self.n_priced = len(syms), len(px)
        self.n_from_cockpit = sum(1 for s in px if "sp500-dashboard" in src[s])
        cal = spy.index[spy.index >= PRICE_START]
        wide = pd.DataFrame({s: v.reindex(cal) for s, v in px.items()})
        self.wide_ff = wide.ffill(limit=7)
        r = wide / wide.shift(1) - 1.0
        bad = (r > 2.0) | (r < -0.75)
        self.n_bad_prints = int(bad.sum().sum())
        self.r = r.mask(bad)
        self.S = self.r.sum(axis=1, min_count=1)
        self.N = self.r.notna().sum(axis=1)
        self.cal = cal
        self._cache = {}

    def level(self, exclude: str | None = None) -> pd.Series:
        key = exclude if (exclude in self.r.columns) else None
        if key in self._cache:
            return self._cache[key]
        if key is None:
            ew = self.S / self.N
        else:
            ri = self.r[key]
            ew = (self.S - ri.fillna(0.0)) / (self.N - ri.notna().astype(int))
        ew = ew.where(self.N >= 50)
        lvl = (1.0 + ew.fillna(0.0)).cumprod()
        self._cache[key] = lvl
        return lvl

    def mom_cross(self, d_end) -> pd.Series:
        """12-month return of every member at d_end (calendar 365-day lookback, as-of on SPY days)."""
        i_end = self.cal.searchsorted(pd.Timestamp(d_end), side="right") - 1
        i_st = self.cal.searchsorted(pd.Timestamp(d_end) - pd.Timedelta(days=365), side="right") - 1
        if i_end < 0 or i_st < 0:
            return pd.Series(dtype=float)
        m = self.wide_ff.iloc[i_end] / self.wide_ff.iloc[i_st] - 1.0
        return m.dropna()


def beta_vs(dates, closes, level: pd.Series, i_from: int, i_to: int, min_obs: int = 120) -> float:
    """OLS beta of the stock's daily returns on the benchmark's (as-of) returns over closes[i_from..i_to]."""
    i_from = max(i_from, 0)
    if i_to - i_from < min_obs:
        return float("nan")
    d = dates[i_from:i_to + 1]
    rs = np.diff(closes[i_from:i_to + 1]) / closes[i_from:i_to]
    lv = np.array([asof_value(level, x, 6) for x in d])
    rb = np.diff(lv) / lv[:-1]
    ok = np.isfinite(rs) & np.isfinite(rb)
    if ok.sum() < min_obs or np.var(rb[ok]) <= 0:
        return float("nan")
    return float(np.cov(rs[ok], rb[ok])[0, 1] / np.var(rb[ok], ddof=1))


def mom_12m(series: pd.Series, d_end) -> float:
    c_end = asof_value(series, d_end, 6)
    c_st = asof_value(series, pd.Timestamp(d_end) - pd.Timedelta(days=365), 10)
    return c_end / c_st - 1.0 if (np.isfinite(c_end) and np.isfinite(c_st)) else float("nan")


def load_mcaps(symbols):
    rows = json.load(open(PATHS["fund"]))
    as_of = rows.get("as_of")
    rows = rows.get("rows", {})
    out = {}
    for s in symbols:
        r = rows.get(s)
        v = r.get("mcap") if isinstance(r, dict) else None
        out[s] = float(v) / 1e6 if v else float("nan")
    return out, as_of


def load_mcap_pit(symbols):
    """Monthly point-in-time share counts (lane D-M). None when the file is absent."""
    if not PATHS["mcap_pit"].exists():
        return None
    m = pd.read_parquet(PATHS["mcap_pit"], columns=["fdate", "symbol", "shares_adj", "confidence", "foreign_form",
                                                     "mcap_flag", "share_src", "filing_age_days"],
                        filters=[("symbol", "in", sorted(set(symbols)))])
    m["fdate"] = pd.to_datetime(m["fdate"]).dt.normalize()
    return m.sort_values(["symbol", "fdate"])


def pit_mcap_usd_m(pit, sym, d_event, close_tm1):
    """(mcap in $m, info) from the last month-end row strictly before the announcement; NaN + reason otherwise."""
    if pit is None:
        return float("nan"), "no PIT file"
    g = pit[(pit["symbol"] == sym) & (pit["fdate"] < pd.Timestamp(d_event))]
    if not len(g):
        return float("nan"), "no PIT row before the event"
    r = g.iloc[-1]
    info = "%s %s %s%s" % (r["fdate"].date(), r["confidence"], r["share_src"], " foreign" if r["foreign_form"] else "")
    if (pd.Timestamp(d_event) - r["fdate"]).days > 45:
        return float("nan"), "stale PIT row (%s)" % info
    if r["confidence"] not in ("high", "medium") or bool(r["foreign_form"]) or (r["mcap_flag"] or "") != "" \
            or not (np.isfinite(r["shares_adj"]) and r["shares_adj"] > 0):
        return float("nan"), "PIT row fails filter (%s)" % info
    return float(r["shares_adj"]) * float(close_tm1) / 1e6, info


def edgar_first_mention(tickers):
    """Earliest filing in data/edgar_fts/pivot_* whose display name lists the ticker."""
    best = {}
    pat = re.compile(r"\(([A-Z0-9.\- ,]+)\)\s+\(CIK")
    for f in sorted(PATHS["fts"].glob("pivot_*/*.json.gz")):
        d = json.load(gzip.open(f, "rt"))
        for h in d.get("response", {}).get("hits", {}).get("hits", []):
            s = h.get("_source", {})
            for nm in s.get("display_names", []):
                m = pat.search(nm)
                if not m:
                    continue
                tks = [z.strip() for z in m.group(1).split(",")]
                for t in tickers:
                    if t in tks and (t not in best or s["file_date"] < best[t]["date"]):
                        best[t] = {"date": s["file_date"], "form": s.get("form"), "adsh": s.get("adsh"),
                                   "query": d.get("qid"), "file": f.parent.name}
    return best


# ----------------------------------------------------------------------------- event metrics
def event_metrics(ev, prices, spy, theme, mcaps, pit=None, src=None):
    recs = []
    for _, e in ev.iterrows():
        tk = e["supplier_ticker"]
        rec = {k: e[k] for k in ["rid", "supplier_ticker", "date_announced", "date_quality", "buyer",
                                 "buyer_group", "supplier", "segment", "deal_type", "deal_class", "vtag",
                                 "value_usd_m", "with_results", "merged_rids", "merged_classes"]}
        rec["value_usd_m"] = None if pd.isna(rec["value_usd_m"]) else float(rec["value_usd_m"])
        rec["status"] = "ok"
        s = prices.get(tk)
        if pd.isna(e["date"]):
            rec["status"] = "excluded: month-only date"
            recs.append(rec)
            continue
        if s is None or len(s) == 0:
            rec["status"] = "excluded: no price series"
            recs.append(rec)
            continue
        dates, closes = s.index, s.values
        i0 = int(dates.searchsorted(e["date"], side="left"))
        if i0 >= len(dates) or i0 < 1 or (dates[i0] - e["date"]).days > 7:
            rec["status"] = "excluded: not listed at announcement (first close %s)" % dates[0].date()
            recs.append(rec)
            continue
        rec["day0"] = str(dates[i0].date())
        rec["last_close_date"] = str(dates[-1].date())
        lvl_t = theme.level(exclude=tk)
        # market-model beta vs the theme EW, estimated on [-250, -61] (robustness for the drift windows)
        beta = beta_vs(dates, closes, lvl_t, i0 - 251, i0 - 61)
        rec["beta_theme"] = beta
        for w, a, b in WINDOWS:
            r = window_return(closes, i0, a, b)
            if np.isfinite(r):
                d_s, d_e = dates[i0 + a - 1], dates[i0 + b]
                rs, rt = bench_return(spy, d_s, d_e), bench_return(lvl_t, d_s, d_e)
            else:
                rs = rt = float("nan")
            rec[f"ret_{w}"] = r
            rec[f"xs_spy_{w}"] = r - rs
            rec[f"xs_theme_{w}"] = r - rt
            rec[f"xs_beta_{w}"] = r - beta * rt if np.isfinite(beta) else float("nan")
            rec[f"bench_theme_{w}"] = rt
        # momentum before the announcement (12-month return to t-1), tercile within the theme universe
        d_end = dates[i0 - 1]
        m = mom_12m(s, d_end)
        cross = theme.mom_cross(d_end).drop(labels=[tk], errors="ignore")
        rec["mom12"] = m
        rec["mom_pct"] = float((cross < m).mean()) if (np.isfinite(m) and len(cross) > 50) else float("nan")
        rec["mom_top_tercile"] = (bool(rec["mom_pct"] >= 2 / 3) if np.isfinite(rec["mom_pct"]) else None)
        # size: value / today's mcap (crude) and value / (today's mcap x close[t-1] / last close)
        mc = mcaps.get(tk, float("nan"))
        rec["mcap_today_usd_m"] = mc
        rec["mcap_pricescaled_usd_m"] = mc * closes[i0 - 1] / closes[-1] if np.isfinite(mc) else float("nan")
        v = rec["value_usd_m"]
        rec["ratio_crude"] = v / mc if (v and np.isfinite(mc) and mc > 0) else float("nan")
        mps = rec["mcap_pricescaled_usd_m"]
        rec["ratio_ps"] = v / mps if (v and np.isfinite(mps) and mps > 0) else float("nan")
        # equity rows carry a stake amount, not contract revenue -> kept out of the size buckets
        eq = rec["deal_class"] == "equity"
        rec["size_crude"] = "n/a (equity stake)" if eq else size_bucket(rec["ratio_crude"])
        rec["size_ps"] = "n/a (equity stake)" if eq else size_bucket(rec["ratio_ps"])
        # point-in-time (US, deep panel prices); non-US keeps the crude ratio, labelled
        us = src is not None and "growth-model" in str(src.get(tk, ""))
        if us:
            mp, info = pit_mcap_usd_m(pit, tk, e["date"], closes[i0 - 1])
            rec["mcap_pit_usd_m"], rec["pit_info"] = mp, info
            rec["ratio_pit"] = v / mp if (v and np.isfinite(mp) and mp > 0) else float("nan")
            rec["ratio_pit_src"] = "pit" if np.isfinite(mp) else "none"
        elif "." in tk:
            rec["mcap_pit_usd_m"], rec["pit_info"] = float("nan"), "non-US: crude today's-mcap ratio kept"
            rec["ratio_pit"], rec["ratio_pit_src"] = rec["ratio_crude"], "crude (non-US)"
        else:
            rec["mcap_pit_usd_m"], rec["pit_info"] = float("nan"), "US name priced from the cockpit panel; no PIT row"
            rec["ratio_pit"], rec["ratio_pit_src"] = float("nan"), "none"
        if eq:
            rec["size_pit"] = "n/a (equity stake)"
        elif not v:
            rec["size_pit"] = "unknown"
        elif rec["ratio_pit_src"] == "none":
            rec["size_pit"] = "no qualifying PIT mcap (US)"
        else:
            rec["size_pit"] = size_bucket(rec["ratio_pit"]) + (" (crude, non-US)" if rec["ratio_pit_src"] != "pit" else "")
        recs.append(rec)
    return pd.DataFrame(recs)


def aggregate(df, by, windows, bench, B, seed):
    out = {}
    for key, g in df.groupby(by, sort=False):
        out[str(key)] = {w: summarize(g[f"xs_{bench}_{w}"], g["supplier_ticker"], B, seed) for w in windows}
    return out


# ----------------------------------------------------------------------------- pivots (H4)
def pivot_study(raw, prices, spy, theme, btc):
    fts = edgar_first_mention([t for t in PIVOT_TICKERS if "." not in t])
    out = []
    for tk in PIVOT_TICKERS:
        s = prices.get(tk)
        rows = raw[(raw["supplier_ticker"] == tk) & (raw["verification"] != "WRONG")].copy()
        rows["d"] = pd.to_datetime(rows["date_announced"], format="%Y-%m-%d", errors="coerce")
        verified = rows[rows["verification"].astype(str).str.startswith("VERIFIED") & rows["d"].notna()]
        exact = rows[rows["d"].notna()]
        pick = verified.sort_values("d").head(1) if len(verified) else exact.sort_values("d").head(1)
        rec = {"ticker": tk}
        if s is None or not len(pick):
            rec["status"] = "no price series" if s is None else "no dated contract row"
            out.append(rec)
            continue
        c = pick.iloc[0]
        rec.update(contract_rid=rid(c.name), contract_date=str(c["d"].date()), contract_buyer=c["buyer"],
                   contract_value_usd_m=None if pd.isna(c["value_usd_m"]) else float(c["value_usd_m"]),
                   contract_verification=c["verification"], contract_vtag=vtag_of(c["evidence"]))
        earlier = rows[(rows["d"].isna() | (rows["d"] < c["d"])) & (rows.index != c.name)]
        rec["earlier_unverified_rows"] = [f"{rid(i)} {r['date_announced']} {r['buyer']} {r['verification']}"
                                          for i, r in earlier.iterrows()]
        # intent date: doc first, else EDGAR proxy, else relisting after a halt; clip to series start
        f = fts.get(tk)
        rec["edgar_first_mention"] = f
        if tk in PIVOT_DOC_INTENT:
            idate, isrc = PIVOT_DOC_INTENT[tk]
        elif f:
            idate, isrc = f["date"], "EDGAR proxy: first %s (%s, acc %s) in data/edgar_fts/%s" % (
                f["form"], f["date"], f["adsh"], f["file"])
        else:
            idate, isrc = None, "not found"
        dates, closes = s.index, s.values
        gaps = np.where(np.diff(dates.values).astype("timedelta64[D]").astype(int) > 30)[0]
        ic = int(dates.searchsorted(c["d"], side="left"))
        halt = [g for g in gaps if g + 1 <= ic]
        seg0 = halt[-1] + 1 if halt else 0  # first close of the listing segment that contains the contract
        rec["listing_segment_start"] = str(dates[seg0].date())
        if tk == "NBIS" and halt:
            idate, isrc = str(dates[halt[-1] + 1].date()), (
                "relisting after a %d-day halt (price panel); Yandex->Nebius pivot declared during the halt"
                % (dates[halt[-1] + 1] - dates[halt[-1]]).days)
        if idate is not None and pd.Timestamp(idate) < dates[seg0]:
            isrc += "; clipped to listing start %s" % dates[seg0].date()
            idate = str(dates[seg0].date())
        rec.update(intent_date=idate, intent_source=isrc)
        lvl_t = theme.level(exclude=tk)

        def path(i_from, i_to):  # close[i_to] / close[i_from] - 1 with benchmarks on the same dates
            i_from = max(i_from, seg0)
            if i_to >= len(closes) or i_to <= i_from:
                return None
            d_s, d_e = dates[i_from], dates[i_to]
            r = closes[i_to] / closes[i_from] - 1
            rb = bench_return(btc, d_s, d_e, 3) if len(btc) and d_s >= btc.index[0] else float("nan")
            return {"from": str(d_s.date()), "to": str(d_e.date()), "days": int(i_to - i_from),
                    "ret": float(r), "xs_spy": float(r - bench_return(spy, d_s, d_e)),
                    "xs_theme": float(r - bench_return(lvl_t, d_s, d_e)),
                    "xs_btc": float(r - rb) if np.isfinite(rb) else None}

        last = len(closes) - 1
        rec["contract_day0"] = str(dates[ic].date())
        if idate is not None:
            ii = int(dates.searchsorted(pd.Timestamp(idate), side="left"))
            rec["lag_months"] = round((c["d"] - pd.Timestamp(idate)).days / 30.44, 1)
            p = path(ii - 1, ic - 1)
            if p:
                yrs = max(p["days"], 1) / 252.0
                rb_t = (1 + p["ret"] - p["xs_theme"])
                p["xs_theme_ann"] = float((1 + p["ret"]) ** (1 / yrs) - rb_t ** (1 / yrs)) if rb_t > 0 else None
            rec["intent_to_contract"] = p
            # a reaction only means something for a dated announcement (doc intents), not for proxies
            rec["intent_react_0_5"] = path(ii - 1, ii + 5) if (tk in PIVOT_DOC_INTENT and ii - 1 >= seg0) else None
        rec["pre12_before_contract"] = path(ic - 253, ic - 1)
        rec["pre12_clipped"] = bool(ic - 253 < seg0)
        rec["contract_react_0_5"] = path(ic - 1, ic + 5)
        rec["post12_after_contract"] = path(ic - 1, min(ic + 252, last))
        rec["post12_matured"] = bool(ic + 252 <= last)
        rec["post_ex5"] = path(ic + 5, min(ic + 252, last))
        # R2_capex_backlog.md (c) lists an earlier first contract for some names that R2b could not verify and
        # that carries a month-only date (WULF: Core42 2024-12) -> month-resolution sensitivity, no reaction
        alt = rows[rows["d"].isna() & (rows["verification"] == "UNVERIFIED")]
        alt = alt[alt["date_announced"].astype(str).str.fullmatch(r"\d{4}-\d{2}")]
        alt = alt[pd.to_datetime(alt["date_announced"].astype(str) + "-01") < c["d"]]
        if len(alt):
            a = alt.iloc[0]
            ia = int(dates.searchsorted(pd.Timestamp(str(a["date_announced"]) + "-01"), side="left"))
            rec["alt_first_contract"] = {
                "rid": rid(a.name), "month": str(a["date_announced"]), "buyer": a["buyer"],
                "value_usd_m": None if pd.isna(a["value_usd_m"]) else float(a["value_usd_m"]),
                "verification": a["verification"], "pre12": path(ia - 253, ia - 1),
                "post12": path(ia - 1, min(ia + 252, last)), "post12_matured": bool(ia + 252 <= last)}
        rec["status"] = "ok"
        out.append(rec)
    return out


# ----------------------------------------------------------------------------- reporting
def pct(x, nd=1, sign=True):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "n/a"
    return ("%+.*f%%" if sign else "%.*f%%") % (nd, 100 * x)


def cell(s, ci=True, cl=False):
    if not s or s.get("n", 0) == 0:
        return "n/a"
    t = pct(s["mean"])
    if ci and s["n"] >= 3 and np.isfinite(s.get("ci_lo", np.nan)):
        t += " [%+.0f, %+.0f]" % (100 * s["ci_lo"], 100 * s["ci_hi"])
    if cl and np.isfinite(s.get("cl_lo", np.nan)):
        t += " {%+.0f, %+.0f}" % (100 * s["cl_lo"], 100 * s["cl_hi"])
    return t


def jclean(o):
    if isinstance(o, dict):
        return {str(k): jclean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jclean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if not np.isfinite(o) else round(float(o), 6)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, pd.Timestamp):
        return str(o.date())
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", type=int, default=10000)
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()
    B, seed = args.boot, args.seed

    raw, ver, ev, n_rows, n_tick = load_events()
    spy = load_spy()
    theme = ThemeEW(spy)
    btc = load_btc()
    syms = sorted(set(ev["supplier_ticker"]) | set(PIVOT_TICKERS))
    prices, src = load_prices(syms)
    mcaps, mcap_asof = load_mcaps(syms)
    pit = load_mcap_pit(syms)
    df = event_metrics(ev, prices, spy, theme, mcaps, pit, src)
    ok = df[df["status"] == "ok"].copy()
    first = ok.sort_values("date_announced").groupby("supplier_ticker", as_index=False).head(1)

    W_ALL = ["pre60", "pre5", "d0", "d01", "react", "drift1", "drift2", "drift3", "q1", "q2", "y1",
             "post6_126", "post6_252"]
    headline = {b: {w: summarize(ok[f"xs_{b}_{w}"], ok["supplier_ticker"], B, seed) for w in W_ALL}
                for b in ["spy", "theme", "beta"]}
    headline_bench = {w: summarize(ok[f"bench_theme_{w}"], None, B, seed) for w in W_ALL}
    headline_raw = {w: summarize(ok[f"ret_{w}"], ok["supplier_ticker"], B, seed) for w in W_ALL}
    headline_first = {w: summarize(first[f"xs_theme_{w}"], None, B, seed) for w in W_ALL}
    W_GRP = ["pre60", "d0", "react", "drift1", "drift2", "drift3", "q2", "post6_126"]
    seg_map = ok["segment"].map(ok["segment"].value_counts()).ge(3)
    ok["segment_g"] = np.where(seg_map, ok["segment"], "other (n<3 each)")
    buy_map = ok["buyer_group"].map(ok["buyer_group"].value_counts()).ge(3)
    ok["buyer_g"] = np.where(buy_map, ok["buyer_group"], "other (n<3 each)")
    ok["mom_g"] = ok["mom_top_tercile"].map({True: "top tercile", False: "not top tercile"}).fillna("n/a (<12m history)")
    groups = {}
    for name, col in [("deal_class", "deal_class"), ("size_crude", "size_crude"), ("size_ps", "size_ps"),
                      ("size_pit", "size_pit"),
                      ("segment", "segment_g"), ("buyer", "buyer_g"), ("momentum", "mom_g")]:
        groups[name] = {b: aggregate(ok, col, W_GRP, b, B, seed) for b in ["theme", "spy"]}
    groups["deal_class_first_event"] = {"theme": aggregate(first, "deal_class", W_GRP, "theme", B, seed)}

    # second leg / anticipation diagnostics (theme excess)
    def spear(a, b):
        z = ok[[a, b]].dropna()
        return (float(z[a].rank().corr(z[b].rank())), int(len(z))) if len(z) >= 5 else (float("nan"), len(z))
    diag = {
        "spearman_react_vs_drift1": spear("xs_theme_react", "xs_theme_drift1"),
        "spearman_react_vs_post6_126": spear("xs_theme_react", "xs_theme_post6_126"),
        "spearman_pre60_vs_react": spear("xs_theme_pre60", "xs_theme_react"),
        "spearman_ratio_ps_vs_react": spear("ratio_ps", "xs_theme_react"),
        "spearman_ratio_ps_vs_drift1": spear("ratio_ps", "xs_theme_drift1"),
        "spearman_ratio_pit_vs_react": spear("ratio_pit", "xs_theme_react"),
        "spearman_ratio_pit_vs_drift1": spear("ratio_pit", "xs_theme_drift1"),
        "spearman_ratio_pit_vs_drift2": spear("ratio_pit", "xs_theme_drift2"),
        "spearman_mom_pct_vs_drift1": spear("mom_pct", "xs_theme_drift1"),
    }
    both = ok[(ok["ratio_pit_src"] == "pit") & np.isfinite(ok["ratio_pit"]) & np.isfinite(ok["ratio_ps"])
              & (ok["deal_class"] != "equity")]
    lr_ps = np.log(both["ratio_ps"] / both["ratio_pit"])
    lr_cr = np.log(both["ratio_crude"] / both["ratio_pit"])
    diag["proxy_vs_pit"] = {
        "n": int(len(both)),
        "median_abs_log_ps": float(lr_ps.abs().median()) if len(both) else None,
        "share_ps_within_25pct": float((lr_ps.abs() <= math.log(1.25)).mean()) if len(both) else None,
        "median_log_ps": float(lr_ps.median()) if len(both) else None,
        "median_abs_log_crude": float(lr_cr.abs().median()) if len(both) else None,
        "share_crude_within_25pct": float((lr_cr.abs() <= math.log(1.25)).mean()) if len(both) else None,
        "median_log_crude": float(lr_cr.median()) if len(both) else None,
        "bucket_agree_ps": float((both["size_ps"] == both["size_pit"]).mean()) if len(both) else None,
        "bucket_agree_crude": float((both["size_crude"] == both["size_pit"]).mean()) if len(both) else None}
    hi = ok["xs_theme_react"] > ok["xs_theme_react"].median()
    diag["drift1_after_big_react"] = summarize(ok.loc[hi, "xs_theme_drift1"], None, B, seed)
    diag["drift1_after_small_react"] = summarize(ok.loc[~hi, "xs_theme_drift1"], None, B, seed)
    q1m = headline["theme"]["q1"]["mean"]
    rm = summarize(ok.loc[ok["xs_theme_q1"].notna(), "xs_theme_react"], None, B, seed).get("mean")
    diag["react_share_of_q1_mean"] = (rm / q1m) if (rm is not None and q1m) else None
    excl = ok[~ok["with_results"] & (ok["date_quality"] == "exact")]
    diag["react_excl_results_and_uncertain_dates"] = summarize(excl["xs_theme_react"], excl["supplier_ticker"], B, seed)
    diag["drift1_excl_results_and_uncertain_dates"] = summarize(excl["xs_theme_drift1"], excl["supplier_ticker"], B, seed)

    # minimum event count (iid, then inflated by the ticker-cluster design effect)
    def deff(w):
        x, g = ok[f"xs_theme_{w}"].values, ok["supplier_ticker"].values
        a, b = boot_ci(x, B, seed), cluster_boot_ci(x, g, B, seed)
        return ((b[1] - b[0]) / (a[1] - a[0])) ** 2 if (a[1] - a[0]) > 0 else float("nan")
    power = {}
    for w, delta in [("react", 0.05), ("drift1", 0.05), ("post6_126", 0.10), ("q2", 0.10)]:
        sd = headline["theme"][w].get("sd")
        de = deff(w)
        n_iid = n_required(sd, delta)
        n_w = headline["theme"][w]["n"]
        mde = (1.959964 + 0.841621) * sd / math.sqrt(n_w) * math.sqrt(de) if (sd and n_w) else float("nan")
        power[w] = {"sd": sd, "delta": delta, "n": n_w, "n_iid": n_iid, "deff": de, "n_clustered": n_iid * de,
                    "mde": mde}  # minimum detectable mean excess with today's n (clustered)

    pivots = pivot_study(raw, prices, spy, theme, btc)

    meta = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "inputs": {k: str(v.relative_to(TVDIR)) for k, v in PATHS.items()},
        "verified_rows_with_ticker": n_rows, "verified_tickers": n_tick, "events_after_merge": int(len(df)),
        "events_tradable": int(len(ok)), "tickers_tradable": int(ok["supplier_ticker"].nunique()),
        "excluded": df.loc[df["status"] != "ok", ["rid", "supplier_ticker", "date_announced", "status"]].to_dict("records"),
        "merged": df.loc[df["merged_rids"].map(len) > 1, ["supplier_ticker", "date_announced", "merged_rids"]].to_dict("records"),
        "price_source": {s: src.get(s) for s in syms},
        "price_last_date": {s: str(prices[s].index[-1].date()) for s in prices},
        "spy_last_date": str(spy.index[-1].date()),
        "theme_universe": {"n_symbols": theme.n_universe, "n_priced": theme.n_priced,
                           "n_from_cockpit_panel": theme.n_from_cockpit, "bad_prints_masked": theme.n_bad_prints,
                           "note": "hindsight industry list (all entry 2015-01, no exits) -> conservative benchmark"},
        "mcap_as_of": mcap_asof, "boot": B, "seed": seed,
        "mcap_pit": "data/mcap_pit_us.parquet: previous month-end shares_adj x close(t-1); confidence high/medium, "
                    "foreign_form False, no mcap_flag; non-US keep the crude today's-mcap ratio (labelled)",
        "windows": {w: [a, b] for w, a, b in WINDOWS},
        "classes": CLASS_LABEL,
    }
    meta["beta_theme"] = summarize(ok["beta_theme"], None, B, seed)
    result = {"meta": meta, "headline": headline, "headline_raw": headline_raw, "headline_theme_ew": headline_bench,
              "headline_first_event_per_ticker": headline_first, "groups": groups, "diagnostics": diag,
              "power": power, "pivots": pivots,
              "events": df.drop(columns=[c for c in df.columns if (c.startswith("ret_") and c not in
                                         ("ret_d0", "ret_react", "ret_q2")) or c.startswith("bench_")]).to_dict("records")}
    OUT_JSON.write_text(json.dumps(jclean(result), indent=1, default=str))
    write_md(result, ok, first)
    print_console(groups)


def print_console(groups):
    g = groups["deal_class"]["theme"]
    print("Excess vs theme EW, mean (n)     [0,+5]          [+6,+63]        [+64,+126]      [+127,+252]")
    for k in CLASS_ORDER:
        if k in g:
            r = g[k]
            print("%-30s" % ("class " + k) + "".join(
                "%-16s" % ("%s (%d)" % (pct(r[w].get("mean")), r[w]["n"])) for w in ["react", "drift1", "drift2", "drift3"]))
    for name, lab in [("size_crude", "size/today mcap"), ("size_pit", "size/PIT mcap")]:
        g = groups[name]["theme"]
        for k in SIZE_ORDER + ["no qualifying PIT mcap (US)"]:
            if k in g:
                r = g[k]
                print("%-30s" % ("%s %s" % (lab, k[:9])) + "".join(
                    "%-16s" % ("%s (%d)" % (pct(r[w].get("mean")), r[w]["n"])) for w in ["react", "drift1", "drift2", "drift3"]))
    print("full tables: results/h3_event_study_v0.md / .json")


def write_md(res, ok, first):
    """The narrative lives in code/h3_event_study_report.py so it can change without touching the maths."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from h3_event_study_report import render
    OUT_MD.write_text(render(res, ok, first))


if __name__ == "__main__":
    main()
