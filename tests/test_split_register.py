"""Lane D-M tests: split register + point-in-time market cap (no network).

Synthetic cases test the price-fingerprint locator and the filing helpers; the hand-list cases read the built outputs
(data/split_register_us.parquet, data/mcap_pit_us.parquet) and are skipped until code/build_split_register_us.py ran.
Run: python3 -m pytest -q tests/test_split_register.py
"""
import os
import sys
import unittest

import numpy as np
import pandas as pd

ROOT = os.path.expanduser("~/Trading View/bottleneck-beneficiary-model")
sys.path.insert(0, os.path.join(ROOT, "code"))
import build_split_register_us as B  # noqa: E402

REG = os.path.join(ROOT, "data", "split_register_us.parquet")
MCAP = os.path.join(ROOT, "data", "mcap_pit_us.parquet")


def synthetic(k, split_at=60, n=120, start_cents=10000, seed=0, sub_dollar_pre=False):
    """One symbol 'SYN': raw prices on the tick grid, volumes whole; the panel divides pre-split prices by k and
    multiplies pre-split volumes by k (k = new shares per old share)."""
    rng = np.random.default_rng(seed)
    if sub_dollar_pre:                       # pre-split raw prices below $1 on the $0.0001 grid
        pre = 4000 + np.cumsum(rng.integers(-40, 41, split_at))          # in 1/10,000 dollars
        raw_pre = pre / 1e4
        post = np.round(raw_pre[-1] / k * 100) + np.cumsum(rng.integers(-8, 9, n - split_at))
        raw_post = post / 100
        raw_c = np.r_[raw_pre, raw_post]
    else:                                    # independent 1-cent walks before and after the split
        pre = start_cents + np.cumsum(rng.integers(-150, 151, split_at))
        step = max(2, int(150 / max(k, 1.0)))
        post = np.round(pre[-1] / k) + np.cumsum(rng.integers(-step, step + 1, n - split_at))
        raw_c = np.r_[pre, post] / 100.0
    tick = np.where(raw_c >= 1, 0.01, 1e-4)
    raw_o = raw_c + rng.integers(-20, 21, n) * tick
    raw_h = np.maximum(raw_o, raw_c) + rng.integers(0, 15, n) * tick
    raw_l = np.minimum(raw_o, raw_c) - rng.integers(0, 15, n) * tick
    vol = rng.integers(100_000, 5_000_000, n).astype(float)
    m = np.where(np.arange(n) < split_at, 1.0 / k, 1.0)                  # adjusted = raw x m(t) ... prices
    adj = [x * m for x in (raw_o, raw_h, raw_l, raw_c)]
    v = vol / m
    if k < 1:                                                            # TV rounds adjusted volumes
        v = np.round(v)
    d = np.arange(n, dtype=np.int64) + 20000
    return B.Prices(d, *adj, v, {"SYN": (0, n)}), d


class LocatorTest(unittest.TestCase):
    def test_forward_split_dated_exactly(self):
        for k in (2, 3, 4, 10, 20, 50):
            px, d = synthetic(k, seed=k)
            r = B.locate(px, "SYN", d[30], d[90], float(k), 1.0)
            self.assertEqual(r["status"], "confirmed", (k, r))
            # 2:1 can be dated one day early when the last pre-split day trades on even cents throughout
            self.assertLessEqual(abs(int(r["date"]) - int(d[60])), 1 if k == 2 else 0, k)

    def test_reverse_split_dated_exactly(self):
        for n in (5, 8, 10, 20):
            px, d = synthetic(1.0 / n, start_cents=500, seed=n)
            r = B.locate(px, "SYN", d[30], d[90], 1.0 / n, 1.0)
            self.assertEqual(r["status"], "confirmed", (n, r))
            self.assertEqual(r["date"], d[60], n)

    def test_sub_dollar_reverse_split(self):
        px, d = synthetic(1.0 / 20, seed=7, sub_dollar_pre=True)
        r = B.locate(px, "SYN", d[30], d[90], 1.0 / 20, 1.0)
        self.assertEqual(r["status"], "confirmed", r)
        self.assertLessEqual(abs(int(r["date"]) - int(d[60])), 1)

    def test_no_split_is_refuted(self):
        px, d = synthetic(1.0, seed=3)                  # k = 1: nothing happens
        for k in (2.0, 10.0, 0.1):
            r = B.locate(px, "SYN", d[30], d[90], k, 1.0)
            self.assertEqual(r["status"], "refuted", (k, r))

    def test_later_split_factor_respected(self):
        # a 4:1 split at day 60, then the whole series divided by 10 for a later split (c_later = 10)
        px, d = synthetic(4, seed=11)
        for arr in (px.o, px.h, px.l, px.c):
            arr /= 10.0
        px.v *= 10.0
        r = B.locate(px, "SYN", d[30], d[90], 4.0, 10.0)
        self.assertEqual((r["status"], r["date"]), ("confirmed", d[60]))

    def test_off_grid_data_inconclusive(self):
        px, d = synthetic(10, seed=5)
        for arr in (px.o, px.h, px.l, px.c):          # a non-split adjustment (spin-off style) breaks the grid
            arr *= 0.9137
        r = B.locate(px, "SYN", d[30], d[90], 10.0, 1.0)
        self.assertEqual(r["status"], "inconclusive", r)


class FilingHelpersTest(unittest.TestCase):
    def test_restated_factor(self):
        r = np.array([10.0, 0.05, 1.5, 2.43, 20.004, 1 / 12.0 * 1.003, 1.1])
        f = B.restated_factor(r)
        self.assertEqual(f[0], 10.0)
        self.assertAlmostEqual(f[1], 0.05)
        self.assertEqual(f[2], 1.5)
        self.assertTrue(np.isnan(f[3]))
        self.assertEqual(f[4], 20.0)
        self.assertAlmostEqual(f[5], 1 / 12.0)
        self.assertTrue(np.isnan(f[6]))

    def test_cover_candidates(self):
        u = pd.to_datetime(["2020-01-31", "2020-04-30", "2020-07-31", "2020-10-31", "2021-01-31", "2021-04-30"])
        v = [100e6, 101e6, 403e6, 404e6, 405e6, 330e6]
        cov = pd.DataFrame({"symbol": "SYN", "u": u, "filed": u + pd.Timedelta(days=5), "val": v})
        cc = B.cover_candidates(cov)
        main = cc[cc.kind == "main"]
        self.assertEqual(len(main), 1)
        self.assertEqual(main.F.iloc[0], 4.0)
        self.assertTrue(bool(main.stable.iloc[0]))
        self.assertEqual(int((cc.kind == "moderate").sum()), 1)       # 405 -> 330 (0.81x) is a moderate jump

    def test_factor_options(self):
        self.assertEqual(B.factor_options(0.0692, "main", 0.05)[:2], [0.05, 1 / 15.0])
        self.assertIn(1 / 10.0, B.factor_options(0.088, "main"))


@unittest.skipUnless(os.path.exists(REG) and os.path.exists(MCAP), "run code/build_split_register_us.py first")
class HandListTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg = pd.read_parquet(REG)
        cls.mc = pd.read_parquet(MCAP)

    def test_hand_list_found(self):
        missing = []
        for sym, day, k in B.HAND:
            d = pd.Timestamp(day)
            r = self.reg[(self.reg.symbol == sym) & (np.abs(np.log(self.reg.factor / k)) < 0.01)]
            near = (r.split_date - d).dt.days.abs() <= B.HAND_DATE_TOL
            inwin = ~r.date_located & (r.window_lo < d) & (d <= r.window_hi + pd.Timedelta(days=B.HAND_DATE_TOL))
            if not (near | inwin).any():
                missing.append((sym, day, k))
        self.assertEqual(missing, [])

    def test_price_dated_exactly(self):
        exact = [("NVDA", "2024-06-10"), ("NVDA", "2021-07-20"), ("AAPL", "2020-08-31"), ("AAPL", "2014-06-09"),
                 ("TSLA", "2022-08-25"), ("TSLA", "2020-08-31"), ("AMZN", "2022-06-06"), ("GOOG", "2022-07-18"),
                 ("SMCI", "2024-10-01"), ("AVGO", "2024-07-15"), ("CMG", "2024-06-26"), ("C", "2011-05-09"),
                 ("LCID", "2025-09-02")]
        for sym, day in exact:
            r = self.reg[(self.reg.symbol == sym) & (self.reg.split_date == pd.Timestamp(day))]
            self.assertEqual(len(r), 1, (sym, day))
            self.assertTrue(bool(r.date_located.iloc[0]), (sym, day))

    def test_no_extra_splits_on_hand_symbols(self):
        known = {(s, k) for s, _, k in B.HAND + B.HAND_OTHER}
        syms = {s for s, _ in known}
        r = self.reg[self.reg.symbol.isin(syms) & (self.reg.split_date >= "2009-07-01")]
        self.assertEqual(len(r), len(B.HAND) + len(B.HAND_OTHER), r[["symbol", "split_date", "factor"]])

    def test_shares_continuous_across_splits(self):
        """From the last month-end before each hand-list split to the first month-end whose count was filed after it:
        shares_adj moves like issuance (< 50%), while the naive filed count (shares_adj / split_factor_after) jumps by
        the split factor."""
        mc = self.mc.dropna(subset=["shares_adj"])
        checked = 0
        for sym, day, k in B.HAND:
            d = mc[mc.symbol == sym].sort_values("fdate")
            b = d[d.fdate < day].tail(1)
            a = d[(d.fdate >= day) & (d.split_factor_after == 1.0)].head(1)
            if b.empty or a.empty or (a.fdate.iloc[0] - b.fdate.iloc[0]).days > 200:
                continue
            adj = np.log(a.shares_adj.iloc[0] / b.shares_adj.iloc[0])
            naive = np.log((a.shares_adj.iloc[0] / a.split_factor_after.iloc[0])
                           / (b.shares_adj.iloc[0] / b.split_factor_after.iloc[0]))
            self.assertLess(abs(adj), np.log(1.5), (sym, day, adj))          # issuance only (SPCE ATM: +39%)
            self.assertGreater(abs(naive), 0.6 * abs(np.log(k)), (sym, day, naive))
            checked += 1
        self.assertGreaterEqual(checked, 15)

    def test_known_market_caps(self):
        """Point-in-time values against rough public figures (USD bn) to catch unit errors (x1000) or a missing split."""
        cases = [("AAPL", "2020-08-31", 2200), ("NVDA", "2024-05-31", 2700), ("AMZN", "2022-05-31", 1230),
                 ("TSLA", "2022-07-29", 900), ("WMT", "2024-01-31", 445)]
        for sym, fdate, bn in cases:
            r = self.mc[(self.mc.symbol == sym) & (self.mc.fdate == fdate)]
            self.assertEqual(len(r), 1, (sym, fdate))
            v = r.mcap_pit_usd.iloc[0] / 1e9
            self.assertLess(abs(np.log(v / bn)), np.log(1.15), (sym, fdate, v))

    def test_columns(self):
        for c in ["symbol", "split_date", "factor", "method", "confidence"]:
            self.assertIn(c, self.reg.columns)
        for c in ["fdate", "symbol", "shares_adj", "mcap_pit_usd", "filing_age_days", "confidence"]:
            self.assertIn(c, self.mc.columns)
        self.assertFalse(self.mc.duplicated(["fdate", "symbol"]).any())


if __name__ == "__main__":
    unittest.main()
