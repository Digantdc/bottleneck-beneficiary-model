#!/usr/bin/env python3
"""build_split_register_us.py - Lane D-M (BRIEF.md s2 H1): US split register + point-in-time market cap, local files only.

Why: the growth-model price panel (ohlcv_deep) is split-adjusted backwards to its build date while SEC share counts are
as filed, so filed shares x adjusted price is wrong by the product of every later split. This script finds the splits
from the filings, dates them from the price panel's own decimal fingerprint, and builds mcap_pit on the month-end grid.

Inputs (read-only; nothing is fetched from the web):
  [F] growth-model/data/sec_facts_wide.parquet    dei EntityCommonStockSharesOutstanding (cover page), us-gaap
                                                  CommonStockSharesOutstanding (CSO), WeightedAverageNumberOfShares-
                                                  OutstandingBasic (WASO); long format symbol..fy
  [P] growth-model/data/ohlcv_deep.parquet        split-adjusted daily OHLCV (TradingView), 3,110 US symbols
  [G] growth-model/data/dataset_deep_v4a.parquet  month-end grid (fdate, symbol); rows from 2010-01 as in lane D-B
  [T] sp500-dashboard/web/data/fundamentals.json  today's TradingView market caps (validation only, never a feature)
Outputs: data/split_register_us.parquet (applied splits), data/split_candidates_us.parquet (every candidate + verdict),
         data/mcap_pit_us.parquet, results/mcap_pit_validation.json, docs/MCAP_PIT.md (generated), state/lane_dm_build.done
Run:     python3 code/build_split_register_us.py > state/lane_dm_build.log 2>&1      (about 1-2 minutes)

Method in one paragraph (full text in docs/MCAP_PIT.md):
  1 candidates  cover-page counts ordered by as-of date: consecutive ratio >= 1.8 or <= 0.56 within 10% of a common
                factor (main set); 1.2-1.8 / 0.56-0.83 jumps are 'moderate' candidates for 5:4 / 3:2 / 2:1 factors that need
                confirmation; restated comparatives (the same CSO/WASO period filed twice with ratio within 2.5% of a
                factor) give an exact factor and a filing window; both are merged per symbol.
  2 location    raw price = adjusted price x m, where m = product of the splits on or after the day; raw prices sit on the
                tick grid ($0.01, or $0.0001 below $1) and raw volumes are whole shares. For each trading day in the
                window the share of 8 checks (O,H,L,C, H-L, C-O, H-C on the tick grid; volume/m whole) is scored under
                m_pre = C_later x k and m_post = C_later. The ex-date is the day d maximising
                S(d) = sum_{t<d} score_pre(t) + sum_{t>=d} score_post(t) (earliest maximiser for k>1, latest for k<1).
                confirmed: gain >= 2 day-equivalents, contrast >= 0.2/day, both sides fit >= 0.65;
                refuted: no switch and the window fits the no-split multiplier (>= 0.8): the panel holds no such split.
  3 mcap        shares_adj(t) = latest count known at t (filed + 1 day <= t, carried <= 400 days) x product of applied
                split factors dated after the count's unit date (cover: its as-of date; CSO/WASO: the filing date, because
                statements are restated for splits before issuance); mcap_pit = shares_adj x adjusted close at fdate.
"""
import json
import os
import sys
import time

from fractions import Fraction

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.expanduser("~/Trading View/bottleneck-beneficiary-model")
GM = os.path.expanduser("~/Trading View/growth-model")
SRC = {"F": f"{GM}/data/sec_facts_wide.parquet", "P": f"{GM}/data/ohlcv_deep.parquet",
       "G": f"{GM}/data/dataset_deep_v4a.parquet",
       "T": os.path.expanduser("~/Trading View/sp500-dashboard/web/data/fundamentals.json")}
OUT_REG = f"{ROOT}/data/split_register_us.parquet"
OUT_CAND = f"{ROOT}/data/split_candidates_us.parquet"
OUT_MCAP = f"{ROOT}/data/mcap_pit_us.parquet"
OUT_VAL = f"{ROOT}/results/mcap_pit_validation.json"
OUT_DOC = f"{ROOT}/docs/MCAP_PIT.md"
DONE = f"{ROOT}/state/lane_dm_build.done"

EPOCH = pd.Timestamp("1970-01-01")
START = pd.Timestamp("2010-01-01")      # grid start, identical to lane D-B (data/booked_demand_us.parquet)
MAX_CARRY = 400                         # days: a share count is never carried further than this past its filing
SHARE_TAGS = {"EntityCommonStockSharesOutstanding": "cover", "CommonStockSharesOutstanding": "cso",
              "WeightedAverageNumberOfSharesOutstandingBasic": "waso"}
FWD = [2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30, 40, 50]
REV = [2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30, 35, 40, 50, 60, 75, 100]
MAIN = [float(x) for x in FWD] + [1.0 / x for x in REV]
MODERATE = [1.25, 1.5, 2.0, 0.8, 2.0 / 3.0, 0.5]   # factors a 1.2-1.8x / 0.56-0.83x cover jump may hide
JUMP_UP, JUMP_DN = 1.8, 0.56            # main-candidate thresholds on consecutive cover ratios (brief)
MOD_UP, MOD_DN = 1.2, 0.83              # moderate jumps: only with restatement or price confirmation
TOL_MAIN = np.log(1.10)                 # cover ratio vs factor (buyback / issuance drift)
SLACK = 45                              # days: cover window vs restatement window overlap slack
TOL_GRID = 0.15                         # fraction of a tick: |raw/tick - round| below this = on the grid
MARGIN = 10                             # trading days added on each side of a filing window
R_LEVEL = {"o": 0.93, "h": 0.9, "l": 0.9, "c": 0.97}   # P(on grid at the true multiplier): closes are auction prints
R_RANGE, R_VOLUME = 0.88, 0.97          # H-L, C-O, H-C checks; volume / m whole
LLR_NU, LLR_FLOOR, LLR_CLIP = 0.5, 0.02, 4.0
G_MIN, FIT_MIN, REFUTE_FIT = 25.0, 0.6, 0.8   # nats; split-free windows score 0-7, known splits 120-680
TAIL = dict(g_min=30.0, fit=0.8, n_pre=5, n_post=3)  # live edge: few post-split days, so lower gain + volume veto
PRICE_ONLY = dict(g_min=40.0, fit=0.8)      # a fingerprint without restated comparatives must clear this
TURNOVER_MAX, TURNOVER_MIN = 0.5, 1e-5       # daily dollar volume / mcap outside this band = count off by orders
FOREIGN_FORMS = {"20-F", "20-F/A", "40-F", "40-F/A", "6-K", "6-K/A"}
CONF = ["low", "medium", "high"]
T0 = time.time()

# Hand list (brief s2 of lane D-M). GOOGL is not in the price panel: GOOG (class C) split the same day.
# AAPL 7:1 (2014) added: the only other split of the listed names inside the XBRL era. Reverse splits: two large caps
# and micro/small caps; each is checked against the local evidence (cover jump, restated comparatives, price fingerprint).
HAND = [("NVDA", "2024-06-10", 10), ("NVDA", "2021-07-20", 4), ("AAPL", "2020-08-31", 4), ("AAPL", "2014-06-09", 7),
        ("TSLA", "2022-08-25", 3), ("TSLA", "2020-08-31", 5), ("AMZN", "2022-06-06", 20), ("GOOG", "2022-07-18", 20),
        ("SMCI", "2024-10-01", 10), ("AVGO", "2024-07-15", 10), ("CMG", "2024-06-26", 50), ("WMT", "2024-02-26", 3),
        ("GE", "2021-08-02", 1 / 8), ("C", "2011-05-09", 1 / 10), ("AMC", "2023-08-24", 1 / 10),
        ("LCID", "2025-09-02", 1 / 10), ("NVAX", "2019-05-10", 1 / 20), ("SPCE", "2024-06-17", 1 / 20),
        ("FCEL", "2019-05-09", 1 / 12), ("FCEL", "2024-11-11", 1 / 30)]
# Other real events on hand-list symbols (counted as true positives for precision, not part of recall).
HAND_OTHER = [("FCEL", "2015-12-03", 1 / 12)]   # GOOG 2014 class-C issue predates GOOG's panel history (2014-03-27)
HAND_DATE_TOL = 5          # calendar days between register date and the known ex-date


def log(msg):
    print(f"[{time.time() - T0:7.1f}s] {msg}", flush=True)


def dnum(x):
    """datetime-like -> int64 day numbers since 1970-01-01."""
    return np.asarray(pd.to_datetime(x).values.astype("datetime64[D]").astype(np.int64))


def ddate(n):
    return (EPOCH + pd.to_timedelta(np.asarray(n, dtype=np.int64), unit="D"))


def nearest_factor(r, factors):
    """Nearest factor (log distance) for each ratio in r. Returns (factor, |log(r/factor)|)."""
    r = np.atleast_1d(np.asarray(r, float))
    f = np.asarray(factors, float)
    lr = np.log(r)[:, None] - np.log(f)[None, :]
    j = np.argmin(np.abs(lr), axis=1)
    return f[j], np.abs(lr[np.arange(len(r)), j])


# ------------------------------------------------------------------------------------------------ prices + fingerprint
class Prices:
    """Daily OHLCV for many symbols in flat sorted arrays; idx[symbol] = (i0, i1)."""

    def __init__(self, d, o, h, lo, c, v, idx):
        self.d, self.o, self.h, self.l, self.c, self.v, self.idx = d, o, h, lo, c, v, idx

    def sym(self, s):
        return self.idx.get(s)


def load_prices(path=None):
    t = pq.read_table(path or SRC["P"], columns=["symbol", "date", "open", "high", "low", "close", "volume"],
                      read_dictionary=["symbol"])
    df = t.to_pandas()
    code = df.symbol.cat.codes.values.astype(np.int32)
    cats = df.symbol.cat.categories
    dn = df.date.values.astype("datetime64[D]").astype(np.int64)
    order = np.lexsort((dn, code))
    code = code[order]
    arrs = [df[c].values.astype(np.float64)[order] for c in ["open", "high", "low", "close", "volume"]]
    dn = dn[order]
    b = np.flatnonzero(np.diff(code)) + 1
    starts, ends = np.r_[0, b], np.r_[b, len(code)]
    idx = {cats[code[s]]: (int(s), int(e)) for s, e in zip(starts, ends)}
    return Prices(dn, *arrs, idx)


def pi_coincidence(c, tol, subdollar=False):
    """P(value on the true grid also lands on the wrong grid) when one true tick = c wrong ticks.
    c integer -> always (1.0); c = p/q -> residues are multiples of 1/q, those within tol of an integer pass;
    +0.05 for price clustering; sub-dollar true prices cluster on 0.0005/0.001, so at least 0.5 there."""
    key = (round(float(c), 9), tol, subdollar)
    p = _PI_CACHE.get(key)
    if p is None:
        q = Fraction(float(c)).limit_denominator(100000).denominator
        p = 1.0 if q == 1 else min(1.0, (1 + 2 * int(np.floor(tol * q - 1e-9))) / q + 0.05)
        if subdollar:
            p = max(p, 0.5)
        _PI_CACHE[key] = p
    return p


_PI_CACHE = {}


def value_llr(A, B, piA, piB, r):
    """log P(outcome | day is pre-split) - log P(outcome | day is post-split) for one check.
    A = passes at m_post, B = passes at m_pre; r = P(pass at the true multiplier) (data quality);
    piA = P(A | pre, B) and piB = P(B | post, A) are coincidence probabilities; NU = P(wrong-scale pass | true miss)."""
    piA = np.clip(piA, LLR_FLOOR, 1 - LLR_FLOOR)
    piB = np.clip(piB, LLR_FLOOR, 1 - LLR_FLOOR)
    pp = np.where(B, r * np.where(A, piA, 1 - piA), (1 - r) * np.where(A, LLR_NU, 1 - LLR_NU))
    pq_ = np.where(A, r * np.where(B, piB, 1 - piB), (1 - r) * np.where(B, LLR_NU, 1 - LLR_NU))
    return np.clip(np.log(pp) - np.log(pq_), -LLR_CLIP, LLR_CLIP)


def day_llr(px, i0, i1, m_pre, m_post, k):
    """Per-day evidence (nats) that the day trades on the pre-split scale, plus per-day fit at each scale
    (max of close-on-grid and share of the three range checks on grid)."""
    o, h, lo, c, v = px.o[i0:i1], px.h[i0:i1], px.l[i0:i1], px.c[i0:i1], px.v[i0:i1]
    with np.errstate(invalid="ignore", divide="ignore"):
        tp = np.where(c * m_pre >= 1.0, 0.01, 1e-4)
        tq = np.where(c * m_post >= 1.0, 0.01, 1e-4)
        piA = np.ones(len(c))
        piB = np.ones(len(c))
        for a in (0.01, 1e-4):
            for b in (0.01, 1e-4):
                msk = (tp == a) & (tq == b)
                if msk.any():
                    piA[msk] = pi_coincidence(a / (k * b), TOL_GRID, subdollar=(a < 0.01))
                    piB[msk] = pi_coincidence(k * b / a, TOL_GRID, subdollar=(b < 0.01))

        def on(x, t):
            q = x / t
            return np.abs(q - np.rint(q)) < TOL_GRID

        L = np.zeros(len(c))
        for x, r in ((o, R_LEVEL["o"]), (h, R_LEVEL["h"]), (lo, R_LEVEL["l"]), (c, R_LEVEL["c"])):
            L += value_llr(on(x * m_post, tq), on(x * m_pre, tp), piA, piB, r)
        cA, cB = on(c * m_post, tq), on(c * m_pre, tp)
        dA, dB = [], []
        for x in (h - lo, c - o, h - c):
            a_, b_ = on(x * m_post, tq), on(x * m_pre, tp)
            L += value_llr(a_, b_, piA, piB, R_RANGE)
            dA.append(a_)
            dB.append(b_)
        vq, vp = v / m_post, v / m_pre
        vv = np.isfinite(v) & (v > 0)
        Av = np.abs(vq - np.rint(vq)) < 0.02
        Bv = np.abs(vp - np.rint(vp)) < 0.02
        L += np.where(vv, value_llr(Av, Bv, pi_coincidence(k, 0.02), pi_coincidence(1.0 / k, 0.02), R_VOLUME), 0.0)
    valid = np.isfinite(o) & np.isfinite(h) & np.isfinite(lo) & np.isfinite(c) & (c > 0)
    fA = np.maximum(cA.astype(float), np.mean(dA, axis=0))
    fB = np.maximum(cB.astype(float), np.mean(dB, axis=0))
    return np.where(valid, L, 0.0), np.where(valid, fA, np.nan), np.where(valid, fB, np.nan)


def locate(px, sym, lo, hi, k, c_later, margin=MARGIN, g_min=G_MIN, fit=FIT_MIN, n_pre_min=2, n_post_min=2):
    """Locate a split of factor k (new shares per old share) with ex-date in (lo, hi] (int day numbers), given the
    product c_later of the splits after it. Change point d* = argmax_d sum_{t<d} LLR(t) (pre before d, post from d);
    gain = LLR(d*) - max(LLR of 'all post', LLR of 'all pre'), in nats.
    Returns dict(status=confirmed|refuted|inconclusive|no_prices, date, gain, fit_pre, fit_post, n_pre, n_post, clean)."""
    out = dict(status="no_prices", date=None, gain=np.nan, fit_pre=np.nan, fit_post=np.nan, n_pre=0, n_post=0,
               clean=np.nan, edge_post=np.nan, edge_pre=np.nan, vol_int=np.nan, vol_div_pre=np.nan)
    ix = px.sym(sym)
    if ix is None:
        return out
    a, b = ix
    d = px.d[a:b]
    i_lo = int(np.searchsorted(d, lo, "right"))
    i0 = max(0, i_lo - margin) + a
    i1 = min(len(d), int(np.searchsorted(d, hi, "right")) + margin) + a
    n = i1 - i0
    if n < 8:
        return out
    L, fA, fB = day_llr(px, i0, i1, c_later * k, c_later, k)
    ne = i_lo + a - i0                                   # trading days before the window: pre-split if the split is real
    C = np.concatenate([[0.0], np.cumsum(L)])
    j = int(np.argmax(C)) if k > 1 else n - int(np.argmax(C[::-1]))
    gain = float(C[j] - max(C[0], C[n]))
    with np.errstate(invalid="ignore"):
        fit_pre = float(np.nanmean(fB[:j])) if j > 0 else np.nan
        fit_post = float(np.nanmean(fA[j:])) if j < n else np.nan
        clean = float(np.nanmean(fA))
        e_post = float(np.nanmean(fA[:ne])) if ne >= 3 else np.nan     # pre-window days at the no-split multiplier
        e_pre = float(np.nanmean(fB[:ne])) if ne >= 3 else np.nan      # ... and at the candidate's pre multiplier
    vol = px.v[i0:i1]
    okv = np.isfinite(vol) & (vol > 0)
    with np.errstate(invalid="ignore", divide="ignore"):
        vq, vp = vol / c_later, vol / (c_later * k)
        vint = float(np.mean((np.abs(vq - np.rint(vq)) < 0.02)[okv])) if okv.any() else np.nan
        vdiv = (float(np.mean((np.abs(vp - np.rint(vp)) < 0.02)[:j][okv[:j]])) if j > 0 and okv[:j].any()
                else np.nan)
    out.update(gain=gain, fit_pre=fit_pre, fit_post=fit_post, n_pre=j, n_post=n - j, clean=clean, edge_post=e_post,
               edge_pre=e_pre, vol_int=vint, vol_div_pre=vdiv)
    if gain >= g_min and j >= n_pre_min and n - j >= n_post_min and fit_pre >= fit and fit_post >= fit:
        out.update(status="confirmed", date=int(px.d[i0 + j]))
    elif e_post >= REFUTE_FIT and (k > 1 or e_pre <= 0.5):
        # the days before the window (pre-split if the split were in the panel) sit on the no-split grid
        # (forward: on the coarse grid; reverse: on the post grid but not on the finer pre grid)
        out["status"] = "refuted"
    else:
        out["status"] = "inconclusive"
    return out


def volume_veto(F, r):
    """Forward split confirmed on prices but the panel's volumes are whole numbers and most pre-split volumes are not
    divisible by k: a real k:1 adjustment multiplies every pre-split volume by k (NVTS 2026: 57% even)."""
    return F > 1 and r["vol_int"] >= 0.9 and np.isfinite(r["vol_div_pre"]) and r["vol_div_pre"] < 0.7


def choose_option(res, restated=None):
    """Pick among fingerprint results [(factor, locate-result)]. The exact restated factor wins when confirmed.
    Otherwise nested factors are separated on the pre-split side, where they differ: forward = the largest k whose
    pre-split volumes are all (>= 90%) divisible by k, when the panel's volumes carry that information; reverse = the
    largest n whose pre-split prices fit the finer grid (>= 0.9); else the largest gain. Post-split days always favour
    the larger factor, so the gain alone cannot separate 2:1 from 4:1."""
    conf = [(F, r) for F, r in res if r["status"] == "confirmed"]
    if not conf:
        return res[0]
    if restated is not None:
        for F, r in conf:
            if abs(np.log(F / restated)) < 1e-6:
                return F, r
    picks = []
    fwd = [(F, r) for F, r in conf if F > 1]
    rev = [(F, r) for F, r in conf if F < 1]
    if fwd:
        good = [(F, r) for F, r in fwd if r["vol_div_pre"] >= 0.9]
        picks.append(max(good, key=lambda x: x[0]) if good else max(fwd, key=lambda x: x[1]["gain"]))
    if rev:
        good = [(F, r) for F, r in rev if r["fit_pre"] >= 0.9]
        picks.append(min(good, key=lambda x: x[0]) if good else max(rev, key=lambda x: x[1]["gain"]))
    return max(picks, key=lambda x: x[1]["gain"])


def tail_scan(px, sym, lo, hi):
    """Splits after the last filing (live edge, at most MAX_CARRY days after it: later ones never meet a carried
    count): every forward and reverse factor is tested; choose_option picks; forward picks pass the volume veto."""
    kw = dict(g_min=TAIL["g_min"], fit=TAIL["fit"], n_pre_min=TAIL["n_pre"], n_post_min=TAIL["n_post"])
    hi = min(hi, lo + MAX_CARRY)
    res = []
    for k in [1.5] + FWD + [1.0 / n for n in REV + [1.5]]:
        r = locate(px, sym, lo, hi, float(k), 1.0, **kw)
        if r["status"] == "no_prices":
            return None
        res.append((float(k), r))
    F, r = choose_option(res)
    if r["status"] != "confirmed" or volume_veto(F, r):
        return None
    return F, r


# ------------------------------------------------------------------------------------------------ filings
def load_counts(panel):
    cols = ["symbol", "cik", "tag", "unit", "start", "end", "val", "filed", "form"]
    f = pq.read_table(SRC["F"], columns=cols, filters=[("tag", "in", list(SHARE_TAGS))]).to_pandas()
    n_raw = len(f)
    f = f[(f.unit == "shares") & ~f.form.isin(["8-K", "8-K/A"])]
    cik_syms = f.groupby("cik").symbol.unique()
    multi = {s for syms in cik_syms[cik_syms.map(len) > 1] for s in syms}
    f = f[f.symbol.isin(panel)].copy()
    for c in ["start", "end", "filed"]:
        f[c] = pd.to_datetime(f[c], errors="coerce")
    f = f.dropna(subset=["end", "filed", "val"])
    f = f[f.val > 1000]                       # sub-1,000-share counts are data errors (e.g. FOXA 2019 = 1)
    f["src"] = f.tag.map(SHARE_TAGS)
    log(f"facts: {n_raw:,} share-count rows -> {len(f):,} usable on {f.symbol.nunique():,} panel symbols; "
        f"multi-symbol CIKs cover {len(multi)} symbols")
    return f, multi


def clean_spikes(s, key, col="val"):
    """Drop single-filing outliers: a value > 1.8x away from its predecessor that comes straight back (its neighbours
    agree within 25%). Used on split-ADJUSTED counts only: on raw counts a split followed at once by heavy issuance
    (FCEL 2019) looks like a spike."""
    s = s.sort_values(["symbol", key, "filed"]).reset_index(drop=True)
    if len(s) < 3:
        return s, 0
    lv = np.log(s[col].values)
    sym = s.symbol.values
    a = lv[1:-1] - lv[:-2]
    b = lv[2:] - lv[1:-1]
    c = lv[2:] - lv[:-2]
    spike = ((sym[1:-1] == sym[:-2]) & (sym[1:-1] == sym[2:]) & (np.abs(a) > np.log(1.8))
             & (np.abs(c) < np.log(1.25)) & (np.sign(a) != np.sign(b)))
    drop = np.zeros(len(s), bool)
    drop[1:-1] = spike
    return s[~drop].reset_index(drop=True), int(drop.sum())


def fix_units(s):
    """Counts tagged in thousands (or x1,000 too high): a value within 1.5x of 1/1,000 or 1,000 times the median of
    its 5-count neighbourhood (itself included) is rescaled. 1,000x is never a split (factors are capped at 100 / 1:300).
    Returns (series, n_rescaled)."""
    s = s.copy()
    lv = np.log(s.val.values)
    med = (pd.Series(lv).groupby(s.symbol.values).transform(lambda x: x.rolling(5, center=True, min_periods=3)
                                                             .median()).values)
    d = lv - med
    lo_, hi_ = np.abs(d + np.log(1000)) < np.log(1.5), np.abs(d - np.log(1000)) < np.log(1.5)
    s.loc[lo_, "val"] = s.val.values[lo_] * 1000.0
    s.loc[hi_, "val"] = s.val.values[hi_] / 1000.0
    return s, int(lo_.sum() + hi_.sum())


def count_series(f):
    """Per-source raw count series. Unit date u: cover = as-of date (never restated); CSO / WASO = filing date
    (statements restate share data for splits effected before issuance: SAB Topic 4C, ASC 260)."""
    out = {}
    nfix = {}
    c = f[f.src == "cover"].copy()
    lag = (c.filed - c.end).dt.days.values
    c["u"] = np.where(lag >= 0, c.end.values, c.filed.values)
    c = c.sort_values(["symbol", "u", "filed", "val"], ascending=[True, True, True, False])
    out["cover"], nfix["cover"] = fix_units(c.drop_duplicates(["symbol", "u"], keep="first")
                                            .sort_values(["symbol", "u"]).reset_index(drop=True))
    for src in ("cso", "waso"):
        d = f[f.src == src].copy()
        d["dur"] = (d.end - d.start).dt.days.fillna(0)
        d = d.sort_values(["symbol", "filed", "end", "dur"], ascending=[True, True, False, True])
        d = d.drop_duplicates(["symbol", "filed"], keep="first")      # the filing's own (latest) period
        d["u"] = d.filed
        out[src], nfix[src] = fix_units(d.sort_values(["symbol", "u"]).reset_index(drop=True))
    log("count series: " + ", ".join(f"{k} {len(v):,} counts / {v.symbol.nunique():,} symbols" for k, v in out.items())
        + f"; x1,000 unit errors rescaled {nfix}")
    return out


def cover_candidates(cov):
    """Consecutive cover-count ratios (as-of order) -> main / moderate candidates with stability flags."""
    rows = []
    for sym, d in cov.groupby("symbol", sort=False):
        v = d.val.values
        if len(v) < 2:
            continue
        u = dnum(d.u)
        fl = dnum(d.filed)
        r = v[1:] / v[:-1]
        for i in np.flatnonzero((r >= MOD_UP) | (r <= MOD_DN)):
            ri = r[i]
            kind = "main" if (ri >= JUMP_UP or ri <= JUMP_DN) else "moderate"
            prev = v[max(0, i - 2):i + 1]
            nxt = v[i + 1:i + 4]
            stable = (abs(np.log(np.median(prev) / v[i])) < np.log(1.25)
                      and abs(np.log(np.median(nxt) / v[i + 1])) < np.log(1.25) and len(nxt) >= 2)
            rows.append((sym, int(u[i]), int(u[i + 1]), int(fl[i]), int(fl[i + 1]), float(v[i]), float(v[i + 1]),
                         float(ri), kind, bool(stable)))
    cc = pd.DataFrame(rows, columns=["symbol", "a1", "a2", "f1", "f2", "v1", "v2", "r", "kind", "stable"])
    F, err = nearest_factor(cc.r.values, MAIN)
    cc["F"], cc["err"] = F, err
    m = (cc.kind == "moderate").values
    if m.any():
        Fm, em = nearest_factor(cc.r.values[m], MODERATE)
        cc.loc[m, "F"], cc.loc[m, "err"] = Fm, em
    log(f"cover candidates: {int((cc.kind == 'main').sum()):,} main jumps "
        f"({int(((cc.kind == 'main') & (cc.err <= TOL_MAIN)).sum()):,} within 10% of a common factor), "
        f"{int((cc.kind == 'moderate').sum()):,} moderate jumps")
    return cc


def restated_factor(r):
    """Exact split factor implied by a restated ratio, else NaN: n (2..100) or 1/n (2..300) within 1%, or one of
    3:2, 5:4, 4:3 and their inverses within 1%."""
    r = np.asarray(r, float)
    out = np.full(len(r), np.nan)
    with np.errstate(divide="ignore", invalid="ignore"):
        up = r >= 1
        n_up = np.rint(r)
        ok = up & (n_up >= 2) & (n_up <= 100) & (np.abs(r / np.maximum(n_up, 1) - 1) <= 0.01)
        out[ok] = n_up[ok]
        inv = 1.0 / r
        n_dn = np.rint(inv)
        ok = ~up & (r > 0) & (n_dn >= 2) & (n_dn <= 300) & (np.abs(inv / np.maximum(n_dn, 1) - 1) <= 0.01)
        out[ok] = 1.0 / n_dn[ok]
        for m in (1.5, 1.25, 4 / 3, 2 / 3, 0.8, 0.75):
            hit = np.isnan(out) & (r > 0) & (np.abs(np.log(np.where(r > 0, r, 1.0) / m)) <= 0.01)
            out[hit] = m
    return out


def restatement_clusters(f):
    """Same CSO period / same WASO period filed twice with an exact split ratio -> a split took effect between the two
    filing dates. Pairs are intersected into clusters per (symbol, factor)."""
    pairs = []
    for src in ("cso", "waso"):
        d = f[f.src == src]
        g = (d.groupby(["symbol", "start", "end", "filed"], dropna=False).val.median().reset_index()
             .sort_values(["symbol", "start", "end", "filed"]))
        sym, st, en = g.symbol.values, g.start.values, g.end.values
        same = np.r_[False, (sym[1:] == sym[:-1]) & (en[1:] == en[:-1])
                     & ((st[1:] == st[:-1]) | (pd.isna(st[1:]) & pd.isna(st[:-1])))]
        v = g.val.values
        r = np.full(len(g), np.nan)
        r[1:] = v[1:] / v[:-1]
        with np.errstate(divide="ignore", invalid="ignore"):
            ok = same & np.isfinite(r) & (np.abs(np.log(np.where(r > 0, r, 1.0))) > np.log(1.2))
        if not ok.any():
            continue
        F = restated_factor(r[ok])
        keep = np.isfinite(F)
        ii = np.flatnonzero(ok)[keep]
        fl = dnum(g.filed)
        pairs.append(pd.DataFrame({"symbol": sym[ii], "F": F[keep], "lo": fl[ii - 1], "hi": fl[ii], "src": src}))
    p = pd.concat(pairs, ignore_index=True) if pairs else pd.DataFrame(columns=["symbol", "F", "lo", "hi", "src"])
    p = p[p.hi > p.lo].sort_values(["symbol", "F", "hi", "lo"]).reset_index(drop=True)
    cl = []
    for (sym, F), d in p.groupby(["symbol", "F"], sort=False):
        cur = None
        for lo, hi, src in zip(d.lo.values, d.hi.values, d.src.values):
            if cur is not None and lo < cur["hi"] and hi > cur["lo"]:
                cur["lo"], cur["hi"] = max(cur["lo"], int(lo)), min(cur["hi"], int(hi))
                cur["n"] += 1
                cur["srcs"].add(src)
            else:
                if cur is not None:
                    cl.append(cur)
                cur = {"symbol": sym, "F": float(F), "lo": int(lo), "hi": int(hi), "n": 1, "srcs": {src}}
        if cur is not None:
            cl.append(cur)
    rc = pd.DataFrame(cl, columns=["symbol", "F", "lo", "hi", "n", "srcs"])
    rc["srcs"] = rc.srcs.map(lambda s: "+".join(sorted(s)))
    log(f"restatement: {len(p):,} restated pairs -> {len(rc):,} clusters on {rc.symbol.nunique():,} symbols")
    return rc


def factor_options(r, kind, F_restated=None):
    """Factors the price fingerprint tests for one candidate: the exact restated factor, then common factors near the
    cover ratio (main: within 25%; moderate: 5:4, 3:2, 2:1 and inverses within 20%)."""
    opts = [] if F_restated is None else [float(F_restated)]
    if r is not None and np.isfinite(r):
        pool, tol = (MAIN, np.log(1.25)) if kind == "main" else (MODERATE, np.log(1.2))
        for F in sorted(pool, key=lambda x: abs(np.log(r / x))):
            if abs(np.log(r / F)) <= tol and all(abs(np.log(F / o)) > 1e-6 for o in opts):
                opts.append(float(F))
    return opts


def merge_candidates(cc, rc, cov):
    """One candidate per (symbol, event): cover jump and/or restatement cluster; window (lo, hi] in day numbers."""
    cands = []
    used = set()
    rc_by = {s: d for s, d in rc.groupby("symbol")}
    cov_by = {s: (dnum(d.filed), d.val.values) for s, d in cov.groupby("symbol")}
    for row in cc.itertuples(index=False):
        R = rc_by.get(row.symbol)
        match = None
        if R is not None:
            ov = (R.lo.values < row.a2 + SLACK) & (R.hi.values > row.a1 - SLACK)
            lr = np.abs(np.log(row.r / R.F.values))
            ok = ov & (lr <= (np.log(1.5) if row.kind == "main" else np.log(1.25)))
            if ok.any():
                cand_i = np.flatnonzero(ok)
                k = cand_i[np.lexsort((-R.n.values[cand_i], lr[cand_i]))[0]]
                match = R.iloc[k]
                used.add((row.symbol, int(R.index[k])))
        if row.kind == "main" and row.err > TOL_MAIN and match is None:
            continue                                  # unmatched jump: issuance, merger or class change
        opts = factor_options(row.r, row.kind, None if match is None else match.F)
        lo, hi = row.a1, row.a2
        if match is not None:
            l2, h2 = max(row.a1, int(match.lo)), min(row.a2, int(match.hi))
            if l2 < h2:
                lo, hi = l2, h2
        cands.append(dict(symbol=row.symbol, F=opts[0], opts=opts, lo=int(lo), hi=int(hi), kind=row.kind,
                          cover=True, r_obs=row.r, stable=row.stable,
                          n_restate=int(match.n) if match is not None else 0,
                          restate_src=match.srcs if match is not None else "", cover_dir=-1))
    for i, R in rc.iterrows():
        if (R.symbol, int(i)) in used:
            continue
        cdir = -1                                     # -1 no bracketing cover counts, 1 supports, 0 contradicts
        cv = cov_by.get(R.symbol)
        if cv is not None:
            fl, v = cv
            jb = np.searchsorted(fl, R.lo, "right") - 1
            ja = np.searchsorted(fl, R.hi, "left")
            if jb >= 0 and ja < len(fl) and fl[ja] - fl[jb] <= 600:
                lb = np.log(v[ja] / v[jb])
                cdir = int(np.sign(lb) == np.sign(np.log(R.F)) and abs(lb) >= 0.4 * abs(np.log(R.F)))
        kind = "main" if (R.F >= JUMP_UP or R.F <= JUMP_DN) else "moderate"
        cands.append(dict(symbol=R.symbol, F=float(R.F), opts=[float(R.F)], lo=int(R.lo), hi=int(R.hi), kind=kind,
                          cover=False, r_obs=np.nan, stable=False, n_restate=int(R.n), restate_src=R.srcs,
                          cover_dir=cdir))
    cd = pd.DataFrame(cands)
    log(f"merged candidates: {len(cd):,} ({int(cd.cover.sum()):,} with a cover jump, "
        f"{int((cd.n_restate > 0).sum()):,} with restated comparatives)")
    return cd


def decide(c, fp):
    """Verdict for one candidate given the price fingerprint of its chosen factor. Returns (applied, confidence,
    reason). The price panel is what must be undone, so a refutation always wins."""
    st = fp["status"]
    rs = c["n_restate"] > 0
    err = abs(np.log(c["r_obs"] / c["F"])) if c["cover"] else np.inf
    if st == "refuted":
        return False, "", "price panel shows no such split"
    if st == "confirmed" and not rs and (fp["gain"] < PRICE_ONLY["g_min"] or min(fp["fit_pre"], fp["fit_post"])
                                         < PRICE_ONLY["fit"] or volume_veto(c["F"], fp)):
        st = "inconclusive"                           # price-only evidence must clear the stricter bar
    if st == "confirmed":
        strong = (c["cover"] and rs) or c["n_restate"] >= 3 or err <= np.log(1.05)
        return True, ("high" if strong else "medium"), ""
    if c["cover"] and rs:
        return True, "medium", ""
    if c["kind"] == "moderate":
        return False, "", "moderate jump, no restatement or price confirmation (issuance?)"
    if c["cover"]:
        if c["stable"] and err <= np.log(1.03):
            return True, "low", ""
        return False, "", "cover jump alone, not exact or not stable"
    if c["n_restate"] >= 3 and c["cover_dir"] != 0:
        return True, "low", ""
    return False, "", ("cover counts contradict the restatement" if c["cover_dir"] == 0
                       else "fewer than 3 restated pairs")


def build_register(cd, px, series, panel_end):
    """Fingerprint every candidate (latest first, so C_later is known) plus the live-edge tail scan; verdicts."""
    last_u = {}
    for src, s in series.items():
        for sym, uu in zip(s.symbol.values, dnum(s.u)):
            last_u[sym] = max(last_u.get(sym, 0), int(uu))
    rows = []
    by_sym = {s: d.sort_values("hi", ascending=False) for s, d in cd.groupby("symbol")}
    n_tail = 0

    def rank(row):
        return (CONF.index(row["confidence"]) + (row["fp_status"] == "confirmed"),
                row["fp_gain"] if np.isfinite(row["fp_gain"]) else -1.0)

    for sym in sorted(set(by_sym) | set(last_u)):
        accepted = []                                     # (day, factor) of applied events (deduplicated)
        acc_rows = []                                     # matching rows
        lu = last_u.get(sym)
        if lu is not None and panel_end - lu >= 20:
            t = tail_scan(px, sym, lu, panel_end)
            if t is not None:
                k, r = t
                accepted.append((r["date"], k))
                n_tail += 1
                acc_rows.append(len(rows))
                rows.append(dict(symbol=sym, F=k, opts=[k], lo=lu, hi=min(panel_end, lu + MAX_CARRY), kind="tail",
                                 cover=False, r_obs=np.nan, stable=False, n_restate=0, restate_src="", cover_dir=-1,
                                 fp_status=r["status"], fp_date=r["date"], fp_gain=r["gain"], fp_fit_pre=r["fit_pre"],
                                 fp_fit_post=r["fit_post"], fp_clean=r["clean"], fp_edge_post=r["edge_post"],
                                 fp_edge_pre=r["edge_pre"], fp_vol_int=r["vol_int"], fp_vol_div_pre=r["vol_div_pre"],
                                 c_later=1.0, applied=True, confidence="medium" if r["gain"] >= 100 else "low",
                                 reason="", split_day=r["date"]))
        ix = px.sym(sym)
        first_day = int(px.d[ix[0]]) if ix is not None else None
        for c in (by_sym[sym].to_dict("records") if sym in by_sym else []):
            c_later = float(np.prod([k for (dd, k) in accepted if dd > c["hi"]])) if accepted else 1.0
            if first_day is None or c["hi"] < first_day - 30:
                # before the symbol's price history: nothing to undo, and a newer count always supersedes
                c.update(fp_status="no_prices", fp_date=None, fp_gain=np.nan, fp_fit_pre=np.nan, fp_fit_post=np.nan,
                         fp_clean=np.nan, fp_edge_post=np.nan, fp_edge_pre=np.nan, fp_vol_int=np.nan,
                         fp_vol_div_pre=np.nan, c_later=c_later, applied=False,
                         confidence="", reason="before the symbol's price history", split_day=c["hi"])
                rows.append(c)
                continue
            res = [(F, locate(px, sym, c["lo"], c["hi"], F, c_later)) for F in c["opts"]]
            F, fp = choose_option(res, c["opts"][0] if c["n_restate"] > 0 else None)
            c["F"] = F
            applied, conf, reason = decide(c, fp)
            day = fp["date"] if fp["status"] == "confirmed" else c["hi"]
            c.update(fp_status=fp["status"], fp_date=fp["date"], fp_gain=fp["gain"], fp_fit_pre=fp["fit_pre"],
                     fp_fit_post=fp["fit_post"], fp_clean=fp["clean"], fp_edge_post=fp["edge_post"],
                     fp_edge_pre=fp["edge_pre"], fp_vol_int=fp["vol_int"], fp_vol_div_pre=fp["vol_div_pre"],
                     c_later=c_later, applied=applied, confidence=conf, reason=reason, split_day=day)
            if applied:
                near = [q for q, (dd, _) in enumerate(accepted) if abs(dd - day) < 45]
                if near:                                  # same event reached by two routes: keep the better one
                    q = near[0]
                    old = rows[acc_rows[q]]
                    if rank(c) > rank(old):
                        old["applied"], old["reason"] = False, "duplicate of a better-evidenced event"
                        accepted[q], acc_rows[q] = (day, F), len(rows)
                    else:
                        c["applied"], c["reason"] = False, "duplicate of a better-evidenced event"
                else:
                    accepted.append((day, F))
                    acc_rows.append(len(rows))
            rows.append(c)
    cand = pd.DataFrame(rows)
    # one event per symbol per 45 days (the same event reached by two routes): keep the better-evidenced one
    cand["rank"] = cand.confidence.map({"high": 3, "medium": 2, "low": 1}).fillna(0) + (cand.fp_status == "confirmed")
    cand = cand.sort_values(["symbol", "split_day", "rank"], ascending=[True, True, False]).reset_index(drop=True)
    for sym, d in cand[cand.applied].groupby("symbol"):
        keep = []
        for i in d.index:
            if keep and cand.at[i, "split_day"] - cand.at[keep[-1], "split_day"] < 45:
                j = keep[-1]
                lose = j if cand.at[i, "rank"] > cand.at[j, "rank"] else i
                cand.at[lose, "applied"], cand.at[lose, "reason"] = False, "duplicate of a better-evidenced event"
                if lose == j:
                    keep[-1] = i
            else:
                keep.append(i)
    meth = []
    for c in cand.itertuples(index=False):
        if c.kind == "tail":
            meth.append("price_tail")
            continue
        parts = (["cover"] if c.cover else []) + (["restate"] if c.n_restate > 0 else []) + \
                (["price"] if c.fp_status == "confirmed" else [])
        meth.append("+".join(parts))
    cand["method"] = meth
    cand["split_date"] = ddate(cand.split_day.values)
    cand["window_lo"], cand["window_hi"] = ddate(cand.lo.values), ddate(cand.hi.values)
    cand["date_located"] = cand.fp_status == "confirmed"
    cand["opts"] = cand.opts.map(lambda o: ",".join(f"{x:.6g}" for x in o))
    log(f"register: {int(cand.applied.sum()):,} applied of {len(cand):,} candidates "
        f"({n_tail} live-edge tail splits); fingerprint: {cand.fp_status.value_counts().to_dict()}")
    return cand


# ------------------------------------------------------------------------------------------------ market cap
def build_mcap(series, reg, multi, px):
    G = pd.read_parquet(SRC["G"], columns=["fdate", "symbol", "log_dv"])
    G = G[G.fdate >= START].sort_values(["fdate", "symbol"], kind="mergesort").reset_index(drop=True)
    G["fday"] = dnum(G.fdate)
    # adjusted close on fdate (exact trading-day match; log_price in the grid equals log(close) to 3e-7)
    close = np.full(len(G), np.nan)
    for sym, d in G.groupby("symbol"):
        ix = px.sym(sym)
        if ix is None:
            continue
        a, b = ix
        j = np.clip(np.searchsorted(px.d[a:b], d.fday.values), 0, b - a - 1)
        hit = px.d[a:b][j] == d.fday.values
        close[d.index.values[hit]] = px.c[a:b][j[hit]]
    G["close"] = close
    sp = {s: (d.split_day.values.astype(np.int64), d.F.values, d.confidence.values) for s, d in reg.groupby("symbol")}
    best = None
    n_spk = {}
    for src, s in series.items():
        s = s.copy().reset_index(drop=True)
        s["uday"] = dnum(s.u)
        s["known"] = s.filed + pd.Timedelta(days=1)
        fa = np.ones(len(s))
        minconf = np.full(len(s), 2)
        for sym, d in s.groupby("symbol"):
            if sym not in sp:
                continue
            days, F, conf = sp[sym]
            after = d.uday.values[:, None] < days[None, :]
            fa[d.index.values] = np.prod(np.where(after, F[None, :], 1.0), axis=1)
            cl = np.array([CONF.index(x) for x in conf])
            minconf[d.index.values] = np.min(np.where(after, cl[None, :], 2), axis=1)
        s["shares_adj"] = s.val.values * fa
        s["split_after"] = fa
        s["split_conf"] = minconf
        s, n_spk[src] = clean_spikes(s, "u", "shares_adj")
        # supersede counts whose unit date is older than one already known (late amendments)
        s = s.sort_values(["symbol", "known", "uday"]).reset_index(drop=True)
        s["umax"] = s.groupby("symbol").uday.cummax()
        s = s[s.uday >= s.umax]
        m = pd.merge_asof(G[["fdate", "symbol"]].reset_index().sort_values("fdate"),
                          s[["symbol", "known", "filed", "uday", "val", "shares_adj", "split_after", "split_conf",
                             "form"]].sort_values("known"),
                          left_on="fdate", right_on="known", by="symbol", direction="backward")
        m = m.set_index("index").sort_index()
        age = (m.fdate - m.filed).dt.days
        m.loc[age > MAX_CARRY, ["shares_adj", "val"]] = np.nan
        m["age"] = age
        m["src"] = src
        if best is None:
            best = m
            continue
        # per row: freshest filing among cover and CSO (cover kept when within 45 days); WASO only as a fallback
        have_b, have_m = best.shares_adj.notna(), m.shares_adj.notna()
        if src == "cso":
            take = have_m & (~have_b | (m.filed > best.filed + pd.Timedelta(days=45)))
        else:
            take = have_m & ~have_b
        best.loc[take] = m.loc[take]
    log(f"mcap counts: spikes dropped after split adjustment {n_spk}")
    ok = best.shares_adj.notna()
    G["shares_adj"] = best.shares_adj.values
    G["filing_age_days"] = best.age.where(ok).values
    G["share_src"] = best.src.where(ok).values
    G["split_factor_after"] = best.split_after.where(ok).values
    G["mcap_pit_usd"] = G.shares_adj * G.close
    # sanity: daily dollar volume (grid log_dv, split-invariant) / mcap outside [1e-5, 0.5] means the count is off by
    # orders of magnitude (thousands-tagged counts, shell-company counts, ADR ratios of 100+): null those rows
    turnover = np.exp(G.log_dv.values) / G.mcap_pit_usd.values
    bad = np.isfinite(turnover) & ((turnover > TURNOVER_MAX) | (turnover < TURNOVER_MIN))
    G["mcap_flag"] = np.where(bad, "turnover", np.where(G.mcap_pit_usd.notna(), "", None))
    G.loc[bad, ["mcap_pit_usd", "shares_adj"]] = np.nan
    log(f"turnover sanity: {int(bad.sum()):,} rows nulled (turnover > {TURNOVER_MAX} or < {TURNOVER_MIN:g} per day)")
    ok = ok & ~pd.Series(bad)
    foreign = best.form.isin(FOREIGN_FORMS).values & ok.values
    lvl = best.src.map({"cover": 2, "cso": 1, "waso": 0}).values.astype(float)
    lvl = lvl - (best.age.values > 135)
    lvl = np.where(foreign, 0, lvl)
    lvl = np.where(G.symbol.isin(multi).values, 0, lvl)
    lvl = np.minimum(lvl, best.split_conf.fillna(2).values)
    lvl = np.clip(np.nan_to_num(lvl), 0, 2).astype(int)
    has = G.mcap_pit_usd.notna().values
    G["confidence"] = np.where(has, np.array(CONF, dtype=object)[lvl], None)
    G["foreign_form"] = foreign & has
    out = G[["fdate", "symbol", "shares_adj", "mcap_pit_usd", "filing_age_days", "confidence", "share_src",
             "split_factor_after", "foreign_form", "mcap_flag"]].copy()
    for c in ["shares_adj", "mcap_pit_usd", "filing_age_days", "split_factor_after"]:
        out[c] = out[c].astype("float64")
    cov = out.mcap_pit_usd.notna()
    log(f"mcap: {len(out):,} grid rows, {int(cov.sum()):,} with mcap_pit ({cov.mean():.1%}); "
        f"confidence {out.confidence.value_counts().to_dict()}; source {out.share_src.value_counts().to_dict()}")
    return out


# ------------------------------------------------------------------------------------------------ validation
def hand_validation(reg_all):
    reg = reg_all[reg_all.applied]
    truth = [(s, pd.Timestamp(d), float(k), "hand") for s, d, k in HAND] + \
            [(s, pd.Timestamp(d), float(k), "other") for s, d, k in HAND_OTHER]
    syms = sorted({t[0] for t in truth})
    sub = reg[reg.symbol.isin(syms) & (reg.split_date >= "2009-07-01")]
    used = set()
    rows = []
    for s, d, k, kind in truth:
        cand = sub[(sub.symbol == s) & (np.abs(np.log(sub.F / k)) < 0.01)]
        dd = (cand.split_date - d).dt.days.abs()
        inwin = (cand.window_lo < d) & (d <= cand.window_hi + pd.Timedelta(days=HAND_DATE_TOL))
        ok = (dd <= HAND_DATE_TOL) | (~cand.date_located & inwin)
        hit = cand[ok]
        if len(hit):
            i = hit.index[0]
            used.add(i)
            r = hit.iloc[0]
            rows.append(dict(symbol=s, known_date=str(d.date()), factor=k, kind=kind, found=True,
                             register_date=str(r.split_date.date()), days_off=int((r.split_date - d).days),
                             method=r.method, confidence=r.confidence))
        else:
            near = reg_all[(reg_all.symbol == s) & ((reg_all.split_date - d).dt.days.abs() < 400)]
            why = "; ".join(f"{x.F:g} {x.split_date.date()} {x.reason or x.fp_status}" for x in near.itertuples())
            rows.append(dict(symbol=s, known_date=str(d.date()), factor=k, kind=kind, found=False,
                             register_date="", days_off=None, method="", confidence="", note=why or "no candidate"))
    hand = [r for r in rows if r["kind"] == "hand"]
    tp_reg = len(used)
    fp_rows = sub[~sub.index.isin(used)]
    res = dict(n_hand=len(hand), recall=sum(r["found"] for r in hand) / len(hand),
               exact_date=sum(1 for r in hand if r["found"] and r["days_off"] == 0) / len(hand),
               n_register_on_hand_symbols=len(sub), precision=tp_reg / len(sub) if len(sub) else float("nan"),
               false_positives=[dict(symbol=x.symbol, date=str(x.split_date.date()), factor=x.F, method=x.method,
                                     confidence=x.confidence) for x in fp_rows.itertuples()],
               rows=rows)
    return res


def mismatch_validation(mc, reg_all, series, multi):
    fund = json.load(open(SRC["T"]))
    rows = fund["rows"]
    last = mc.fdate.max()
    L = mc[(mc.fdate == last)].copy()
    n_flag = int((L.mcap_flag == "turnover").sum()) if "mcap_flag" in L else 0
    L["mcap_today"] = L.symbol.map(lambda s: (rows.get(s) or {}).get("mcap"))
    L = L.dropna(subset=["mcap_pit_usd", "mcap_today"])
    L = L[L.mcap_today > 0]
    L["lr"] = np.log(L.mcap_pit_usd / L.mcap_today.astype(float))
    q = L.lr.quantile([0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99])

    def share(x, t):
        return float((x.abs() <= np.log(t)).mean())

    def dist(x):
        return dict(n=int(len(x)), median=float(x.median()) if len(x) else None,
                    within_5pct=share(x, 1.05), within_10pct=share(x, 1.10), within_25pct=share(x, 1.25),
                    off_2x=float((x.abs() > np.log(2)).mean()) if len(x) else None)

    by_conf = {c: dist(L.lr[L.confidence == c]) for c in CONF}
    by_src = {s: dist(L.lr[L.share_src == s]) for s in ["cover", "cso", "waso"]}
    dom = dist(L.lr[~L.foreign_form])
    forg = dist(L.lr[L.foreign_form])
    cov_grid = int((mc.fdate == last).sum())
    # diagnosis of the 20 worst
    last_split = reg_all[reg_all.applied].groupby("symbol").split_date.max()
    cov = series["cover"]
    ncls = cov.groupby("symbol").size()
    W = L.reindex(L.lr.abs().sort_values(ascending=False).index).head(20)
    worst = []
    for r in W.itertuples():
        ratio = float(np.exp(r.lr))
        hints = []
        if r.foreign_form:
            adr = 1 / ratio if ratio < 1 else ratio
            hints.append(f"foreign filer (20-F/40-F/6-K): ordinary shares vs ADR price, implied ADR ratio ~{adr:.2f}")
        if r.symbol in multi:
            hints.append("multi-class CIK: count covers one class or the price is one class")
        if r.filing_age_days > 135:
            hints.append(f"stale count ({int(r.filing_age_days)} days since filing)")
        n_int = round(ratio)
        if ratio >= 1.8 and abs(np.log(ratio / n_int)) < np.log(1.06) and not r.foreign_form:
            hints.append(f"ratio ~{n_int}: ADS ratio at a 10-K filer, or a split after the last filing / a missed split")
        elif ratio < 0.67 and not r.foreign_form:
            hints.append("count below TradingView's: one share class only (Up-C / dual class), a pre-IPO count, or "
                         "issuance since the filing")
        if r.share_src != "cover":
            hints.append(f"count from {r.share_src} (no cover-page count)")
        if r.symbol in last_split.index and last_split[r.symbol] > last - pd.Timedelta(days=400):
            hints.append(f"recent split {last_split[r.symbol].date()}")
        worst.append(dict(symbol=r.symbol, mcap_pit=float(r.mcap_pit_usd), mcap_today=float(r.mcap_today),
                          ratio=ratio, share_src=r.share_src, filing_age_days=int(r.filing_age_days),
                          confidence=r.confidence, diagnosis="; ".join(hints) or "unexplained"))
    return dict(cohort=str(last.date()), fundamentals_as_of=fund.get("as_of"), n_grid=cov_grid, n_turnover_nulled=n_flag,
                n_compared=int(len(L)), quantiles={f"{k:.2f}": float(v) for k, v in q.items()},
                all=dist(L.lr), domestic=dom, foreign=forg, by_confidence=by_conf, by_source=by_src, worst=worst)


def continuity(mc, reg):
    """Month-end to month-end jumps of shares_adj (log) across the panel: share of transitions > 1.8x, with the
    register versus the naive count (shares_adj / split_factor_after)."""
    m = mc.dropna(subset=["shares_adj"]).sort_values(["symbol", "fdate"])
    same = m.symbol.values[1:] == m.symbol.values[:-1]
    a = np.log(m.shares_adj.values)
    naive = np.log(m.shares_adj.values / m.split_factor_after.values)
    ja = np.abs(np.diff(a))[same]
    jn = np.abs(np.diff(naive))[same]
    out = dict(transitions=int(same.sum()), jumps_gt_1p8_register=int((ja > np.log(1.8)).sum()),
               jumps_gt_1p8_naive=int((jn > np.log(1.8)).sum()))
    return out


# ------------------------------------------------------------------------------------------------ doc
def write_doc(reg_all, val, mc):
    reg = reg_all[reg_all.applied]
    hv, mm, ct = val["hand"], val["mismatch"], val["continuity"]
    L = []
    w = L.append
    w("# MCAP_PIT - US split register and point-in-time market cap (lane D-M, generated by "
      "code/build_split_register_us.py)")
    w("")
    w(f"Built {time.strftime('%Y-%m-%d %H:%M')}. Local files only (growth-model SEC facts + TradingView price panel); "
      "fundamentals.json is used for validation only.")
    w("")
    w("## Why")
    w("The price panel (growth-model/data/ohlcv_deep.parquet) is split-adjusted backwards to 2026-10-06; SEC share counts "
      "are as filed. Filed shares x adjusted price is therefore wrong by the product of every split after the count "
      "(NVDA 2020: x40). This blocked lane D-B's contract value / market cap and equity raised / market cap features.")
    w("")
    w("## Method")
    w("1. **Count series.** Cover-page `dei:EntityCommonStockSharesOutstanding` (unit date = its as-of date; it is never "
      "restated), `CommonStockSharesOutstanding` (CSO) and `WeightedAverageNumberOfSharesOutstandingBasic` (WASO) "
      "(one value per filing, the filing's own latest period; unit date = filing date, because SAB Topic 4C / ASC 260 "
      "restate share data for splits effected before the statements are issued). Counts below 1,000 shares are dropped; "
      "a count within 1.5x of 1,000 or 1/1,000 times the median of its 5-count neighbourhood is rescaled (tagged in "
      "thousands; GRMN 2016, CPK 2024); 8-K XBRL is skipped. Detection runs on these raw counts; single-filing spikes "
      "(> 1.8x away and straight back) are dropped only from the split-adjusted counts used for mcap, because a split "
      "followed at once by heavy issuance (FCEL 2019) looks like a spike on raw counts.")
    w("2. **Candidates.** Consecutive cover counts (by as-of date): ratio >= 1.8 or <= 0.56 within 10% of a factor in "
      f"{{{', '.join(str(x) for x in FWD)}}} or 1/{{{', '.join(str(x) for x in REV)}}} = main candidate; "
      "1.2-1.8 / 0.56-0.83 = moderate candidate for 5:4, 3:2 or 2:1 (needs restatement or price confirmation). "
      "Restated comparatives: the same CSO period or WASO period filed twice with a ratio within 1% of n or 1/n "
      "(n = 2..100 forward, 2..300 reverse) or of 3:2, 5:4, 4:3 puts a split of exactly that factor between the two "
      "filing dates; pairs are intersected into clusters per (symbol, factor). A cover jump and a cluster whose "
      "windows overlap (45-day slack) and whose factor is within 50% of the cover ratio (25% for moderate jumps; "
      "issuance in the same window moves the cover ratio) are one candidate; the exact restated factor leads, the "
      "window is the intersection.")
    w("3. **Locating the ex-date (exact rule).** Adjusted price = raw price / m(t) and adjusted volume = raw volume x "
      "m(t), with m(t) = product of the split factors after day t. Raw prices sit on the tick grid ($0.01; $0.0001 "
      "below $1) and raw volumes are whole shares, so the panel's decimals carry the split history (NVDA 2024-06-07 "
      "close 120.888 = $1,208.88 / 10; 2024-06-10 close 121.79). For a candidate of factor k with later factors "
      "C_later (from splits already applied; candidates run latest-first), m_post = C_later and m_pre = C_later x k. "
      "Each trading day in the window (+-" + str(MARGIN) + " trading days) gets a log-likelihood ratio, pre vs post: "
      "8 checks (O, H, L, C and H-L, C-O, H-C on the tick grid within " + str(TOL_GRID) + " tick; volume / m whole) "
      "are evaluated under both multipliers; a value that passes only at m_pre is evidence for pre, one that passes at "
      "both is evidence for whichever scale makes that a non-coincidence (on the true grid, a value lands on the other "
      "grid with probability 1/q, q = the denominator of tick_true x ratio / tick_other, 1 when it divides; sub-dollar "
      "prices cluster, so at least 0.5 there), a value failing both is uninformative. P(on grid at the true scale) = "
      "0.97 close, 0.93 open, 0.90 high/low, 0.88 ranges, 0.97 volume. **Ex-date** d* = argmax_d sum_{t<d} LLR(t) (days "
      "before d on the pre scale, from d on the post scale). **Gain** = that sum minus the better of 'all post' and "
      "'all pre', in nats. **Confirmed**: gain >= " + f"{G_MIN:g}" + " (split-free windows score 0-7, known splits "
      "40-730), >= 2 days each side, and each side fits its own scale >= " + f"{FIT_MIN:g}" + " (max of close-on-grid "
      "and share of range checks on grid). **Refuted**: not confirmed and the trading days just before the window - "
      "pre-split if the panel held the split - sit on the no-split grid (>= " + f"{REFUTE_FIT:g}" + "; for reverse "
      "splits also off the finer pre grid, <= 0.5): the panel holds no such split, so nothing must be undone. "
      "Otherwise **inconclusive** (decimals broken, e.g. GE and AMC are adjusted for spin-offs / the APE "
      "distribution). Each candidate tests its restated factor and the common factors within 25% of its cover ratio; "
      "the confirmed option with the largest gain wins. Without a confirmed date the register date is the window end "
      "(the first post-split filing evidence); that does not move mcap_pit, which only needs to know whether a split "
      "falls after a count's unit date, and no count lies inside the window.")
    w("4. **Verdicts.** Refuted -> not applied. Confirmed -> applied, high when cover and restatement agree or >= 3 "
      "restated pairs or the cover ratio is within 5% of the factor, else medium; without restated comparatives the "
      f"price evidence must clear gain >= {PRICE_ONLY['g_min']:g} and fit >= {PRICE_ONLY['fit']:g}. Inconclusive -> "
      "the filings decide: cover + restatement -> medium; cover alone -> low only if within 3% of the factor with "
      "stable levels on both sides; restatement alone -> low with >= 3 restated pairs unless the cover counts around "
      "the window contradict it (flat or the wrong direction); moderate jumps -> rejected. **Factor choice** among "
      "confirmed options: the exact restated factor; else, because post-split days always favour the larger factor, "
      "nested factors are separated on the pre-split side - forward: the largest k whose pre-split volumes are >= 90% "
      "divisible by k (a k:1 adjustment multiplies every pre-split volume by k), reverse: the largest n whose "
      "pre-split prices fit >= 0.9; else the largest gain. **Volume veto**: a forward split confirmed on prices alone "
      "is dropped when the panel's volumes are whole numbers but < 70% of pre-split volumes divide by k. **Live edge**: "
      f"from the last filing (at most {MAX_CARRY} days on) every factor is scanned on prices alone (gain >= "
      f"{TAIL['g_min']:g}, >= {TAIL['n_pre']} pre and {TAIL['n_post']} post days, fit >= {TAIL['fit']:g}, factor "
      "choice + veto as above) -> medium when gain >= 100, else low (provisional until the next filing). Windows ending > 30 "
      "days before a symbol's first price are not applied (nothing to undo). One event per symbol per 45 days (the "
      "better-evidenced route wins, before later candidates use it in C_later). Every candidate and its verdict is in "
      "data/split_candidates_us.parquet.")
    w(f"5. **Market cap.** On the dataset_deep_v4a month-end grid from {START.date()} (same keys as "
      "data/booked_demand_us.parquet): per source the latest count known at fdate (filed + 1 day <= fdate, the latest "
      f"unit date wins over late amendments), carried at most {MAX_CARRY} days from its filing; source = the freshest "
      "of cover and CSO (cover kept when within 45 days), WASO only as a fallback. shares_adj = count x product of "
      "applied split factors dated after the count's unit date; mcap_pit_usd = shares_adj x adjusted close at fdate. "
      "Confidence: cover = high, CSO = medium, WASO = low; one level down when the filing is > 135 days old; low for "
      "20-F/40-F/6-K filers (ordinary shares vs ADR price) and multi-symbol CIKs (dual class); capped by the weakest "
      "split applied after the count. **Sanity filter**: daily dollar volume (grid `log_dv`, split-invariant) / mcap "
      f"outside [{TURNOVER_MIN:g}, {TURNOVER_MAX:g}] per day means a count off by orders of magnitude (thousands-tagged "
      "counts, shell-company counts, ADR ratios of 100+); those rows are nulled and flagged `mcap_flag = 'turnover'`.")
    w("")
    w("## Validation")
    w(f"### Hand list (recall {hv['recall']:.0%}, exact ex-date {hv['exact_date']:.0%}; precision on hand-list symbols "
      f"{hv['precision']:.0%} = {hv['n_register_on_hand_symbols'] - len(hv['false_positives'])}/"
      f"{hv['n_register_on_hand_symbols']} register entries since 2009-07)")
    w("| symbol | known ex-date | factor | found | register date | days off | method | confidence |")
    w("|---|---|---|---|---|---|---|---|")
    for r in hv["rows"]:
        fac = f"{r['factor']:g}" if r["factor"] >= 1 else f"1/{1 / r['factor']:.0f}"
        w(f"| {r['symbol']} | {r['known_date']} | {fac} | {'yes' if r['found'] else 'NO'} | {r['register_date']} | "
          f"{'' if r['days_off'] is None else r['days_off']} | {r['method']} | {r['confidence']}"
          f"{'' if r['found'] else ' ' + r.get('note', '')} |")
    if hv["false_positives"]:
        w("")
        w("False positives on hand-list symbols: " + "; ".join(
            f"{x['symbol']} {x['date']} x{x['factor']:g} ({x['method']}, {x['confidence']})"
            for x in hv["false_positives"]))
    w("")
    w("### Register")
    vc = reg.groupby(["method", "confidence"]).size().unstack(fill_value=0)
    w(f"{len(reg):,} applied splits on {reg.symbol.nunique():,} symbols "
      f"({int((reg.F > 1).sum()):,} forward, {int((reg.F < 1).sum()):,} reverse); "
      f"{int(reg.date_located.sum()):,} dated exactly by the price fingerprint; "
      f"{int((~reg_all.applied).sum()):,} candidates rejected "
      f"({'; '.join(f'{k}: {v}' for k, v in reg_all[~reg_all.applied].reason.value_counts().items())}).")
    w("")
    w("| method | " + " | ".join(vc.columns) + " |")
    w("|---|" + "---|" * len(vc.columns))
    for m_, r in vc.iterrows():
        w(f"| {m_} | " + " | ".join(str(int(x)) for x in r.values) + " |")
    w("")
    w(f"Share-count continuity (month-end to month-end, all symbols): {ct['transitions']:,} transitions; jumps > 1.8x "
      f"{ct['jumps_gt_1p8_naive']:,} with raw counts -> {ct['jumps_gt_1p8_register']:,} after the register "
      "(the rest are issuance, mergers, class-reporting changes and unresolved splits).")
    w("")
    w(f"### Latest cohort vs today's TradingView market cap ({mm['cohort']} grid vs fundamentals.json "
      f"{mm['fundamentals_as_of']})")
    a = mm["all"]
    w(f"{mm['n_compared']:,} of {mm['n_grid']:,} cohort names compared ({mm.get('n_turnover_nulled', 0)} nulled by the "
      "turnover filter). log(mcap_pit / mcap_today): median "
      f"{a['median']:+.3f}; within 5% {a['within_5pct']:.0%}, within 10% {a['within_10pct']:.0%}, within 25% "
      f"{a['within_25pct']:.0%}, off by > 2x {a['off_2x']:.1%}. Quantiles: "
      + ", ".join(f"p{float(k) * 100:.0f} {v:+.2f}" for k, v in mm["quantiles"].items()) + ".")
    w("")
    w("| slice | n | median | within 10% | within 25% | off > 2x |")
    w("|---|---|---|---|---|---|")
    sl = [("domestic filers", mm["domestic"]), ("foreign filers", mm["foreign"])] + \
         [(f"confidence {k}", v) for k, v in mm["by_confidence"].items()] + \
         [(f"source {k}", v) for k, v in mm["by_source"].items()]
    for name, d in sl:
        if d["n"]:
            w(f"| {name} | {d['n']:,} | {d['median']:+.3f} | {d['within_10pct']:.0%} | {d['within_25pct']:.0%} | "
              f"{d['off_2x']:.1%} |")
    w("")
    cats = {"foreign filer (ADR ratio)": sum("foreign filer" in r["diagnosis"] for r in mm["worst"]),
            "integer ratio at a domestic filer": sum("ADS ratio at a 10-K" in r["diagnosis"] for r in mm["worst"]),
            "count below TradingView's (class / pre-IPO / issuance)": sum("count below" in r["diagnosis"]
                                                                          for r in mm["worst"]),
            "stale CSO/WASO only": sum(("stale" in r["diagnosis"] and "foreign" not in r["diagnosis"]
                                        and "ADS ratio" not in r["diagnosis"] and "count below" not in r["diagnosis"])
                                       for r in mm["worst"]),
            "unexplained": sum(r["diagnosis"] == "unexplained" for r in mm["worst"])}
    w("20 worst mismatches (ratio = mcap_pit / mcap_today): " + "; ".join(f"{k} {v}" for k, v in cats.items() if v)
      + ". Automated hints; read with the limitations below.")
    w("")
    w("| symbol | ratio | source | filing age | confidence | diagnosis |")
    w("|---|---|---|---|---|---|")
    for r in mm["worst"]:
        w(f"| {r['symbol']} | {r['ratio']:.3g} | {r['share_src']} | {r['filing_age_days']} | {r['confidence']} | "
          f"{r['diagnosis']} |")
    w("")
    w(DOC_NOTES)
    w("")
    w("## Reproduce")
    w("```")
    w('cd ~/"Trading View/bottleneck-beneficiary-model"')
    w("nohup python3 code/build_split_register_us.py > state/lane_dm_build.log 2>&1 &   # ~1-2 min, writes "
      "state/lane_dm_build.done")
    w("python3 -m pytest -q tests/test_split_register.py")
    w("```")
    with open(OUT_DOC, "w") as fh:
        fh.write("\n".join(L) + "\n")


DOC_NOTES = """## How to use
Join `data/mcap_pit_us.parquet` to `data/booked_demand_us.parquet` on (fdate, symbol): same grid, same 378,956 rows.
For value / market-cap features use `confidence in {high, medium}` and `~foreign_form`; `mcap_pit_usd` is NaN where
no count is known within 400 days of its filing, the symbol has no close on fdate, or the turnover filter fired.
`filing_age_days` is the age of the count's filing; `split_factor_after` is the factor applied to that count.
Event dates between month-ends (deal announcements, lane R2): shares_adj of the previous month-end x the panel's
adjusted close on the event day. Both are in today's share units, so a split in between changes neither side.
`data/split_register_us.parquet` holds the applied splits (factor = new shares per old share; 0.1 = 1-for-10);
`date_located` marks ex-dates read from the price panel, otherwise `split_date` is the end of the filing window.
`data/split_candidates_us.parquet` keeps every candidate with its fingerprint statistics and verdict.

## Known limitations
- **ADRs / foreign filers.** 20-F/40-F cover counts are ordinary shares and the panel price is per ADR, so mcap_pit is
  off by the ADR ratio (LTM 2,000, BSAC 400, BCH 200, ENIC 50, EC / AMX 20, TIGR / KC 15). Flagged `foreign_form`,
  confidence low; ratios of 100+ are nulled by the turnover filter. Not corrected: the ratio is not in the local data
  and calibrating it on today's market cap would leak. Some 10-K filers have the same problem (ONC 13, ZLAB 10, GPCR 3).
- **Dual class / Up-C.** Where the count is one class (Class A of an Up-C, or the public class), mcap_pit misses the
  other class that TradingView includes (IBKR, TPG, OWL, MBLY, CVNA, KNTK). Companies that tag share counts only per
  class have no undimensioned cover count at all (Visa after 2010, Berkshire after 2015, Alphabet: CSO only).
  Multi-symbol CIKs (BRK-A/BRK-B, FOX/FOXA, BF-A, PBR-A, ...) are flagged low.
- **Recent IPOs.** The first CSO after an IPO can be a pre-IPO balance-sheet count (MIR, VIA, CHYM, NAVN): mcap_pit is
  understated until the first cover-page count.
- **Non-split price adjustments.** The panel also adjusts for some spin-offs and distributions (GE 2023-24, AMC's APE
  units), which no share count reflects: mcap_pit before such an event is understated by that factor, and the
  fingerprint is inconclusive there (the filings alone decide, dated at the window end).
- **Live edge.** A split after the latest filing is caught only by the price scan; 2:1 splits are the hardest
  (half-cent prints after the split look like pre-split prices): the date can be off by days (MNST 2026: located
  08-21, volumes say 08-11) and a 2:1 is confirmed only when the volume veto passes. Treat `price_tail` rows as
  provisional; the next 10-Q confirms or replaces them.
- **Stale counts.** Counts are carried up to 400 days; issuance between filings (ATM programmes, SPAC mergers, stock
  deals) is missed until the next filing.
- **Survivor panel.** The price panel holds today's listings only; delisted names have no mcap_pit (lane D-U's PIT
  universe will need prices for them)."""


def doc_only():
    """Rewrite docs/MCAP_PIT.md from the saved outputs (no recomputation)."""
    cand = pd.read_parquet(OUT_CAND).rename(columns={"factor": "F"})
    val = json.load(open(OUT_VAL))
    write_doc(cand, val, None)
    log(f"rewrote {OUT_DOC}")


def main():
    if "--doc-only" in sys.argv:
        return doc_only()
    os.makedirs(f"{ROOT}/results", exist_ok=True)
    px = load_prices()
    panel = set(px.idx)
    panel_end = int(px.d.max())
    log(f"prices: {len(px.d):,} rows, {len(panel):,} symbols, last day {ddate([panel_end])[0].date()}")
    f, multi = load_counts(panel)
    series = count_series(f)
    cc = cover_candidates(series["cover"])
    rc = restatement_clusters(f)
    cd = merge_candidates(cc, rc, series["cover"])
    cand = build_register(cd, px, series, panel_end)
    reg_cols = ["symbol", "split_date", "F", "method", "confidence", "date_located", "window_lo", "window_hi", "r_obs",
                "n_restate", "fp_gain", "fp_status"]
    reg = cand[cand.applied].sort_values(["symbol", "split_date"]).reset_index(drop=True)
    reg_out = reg[reg_cols].rename(columns={"F": "factor", "r_obs": "cover_ratio"})
    reg_out.to_parquet(OUT_REG, index=False)
    cand_out = cand.drop(columns=["rank", "lo", "hi", "split_day", "fp_date"]).rename(columns={"F": "factor"})
    cand_out.to_parquet(OUT_CAND, index=False)
    log(f"wrote {OUT_REG} ({len(reg_out):,} rows) and {OUT_CAND} ({len(cand_out):,} rows)")
    mc = build_mcap(series, reg, multi, px)
    mc.to_parquet(OUT_MCAP, index=False)
    log(f"wrote {OUT_MCAP} ({len(mc):,} rows)")
    val = dict(hand=hand_validation(cand), mismatch=mismatch_validation(mc, cand, series, multi),
               continuity=continuity(mc, reg))
    with open(OUT_VAL, "w") as fh:
        json.dump(val, fh, indent=1, default=str)
    write_doc(cand, val, mc)
    hv, mm = val["hand"], val["mismatch"]
    log(f"HAND LIST: recall {hv['recall']:.0%} ({sum(r['found'] for r in hv['rows'] if r['kind'] == 'hand')}/"
        f"{hv['n_hand']}), exact date {hv['exact_date']:.0%}, precision {hv['precision']:.0%} "
        f"({hv['n_register_on_hand_symbols'] - len(hv['false_positives'])}/{hv['n_register_on_hand_symbols']})")
    a = mm["all"]
    log(f"MISMATCH {mm['cohort']}: n={mm['n_compared']:,} median {a['median']:+.3f} within10% {a['within_10pct']:.0%} "
        f"within25% {a['within_25pct']:.0%} off2x {a['off_2x']:.1%}; domestic within10% "
        f"{mm['domestic']['within_10pct']:.0%}")
    with open(DONE, "w") as fh:
        fh.write(time.strftime("%Y-%m-%d %H:%M:%S") + "\n")
    log("done")


if __name__ == "__main__":
    sys.exit(main())
