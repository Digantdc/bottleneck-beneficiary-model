"""Unit tests for code/h3_event_study.py (deal classes, windows, benchmarks, bootstrap, PIT market cap). No network.
Run: python3 -m pytest -q tests/test_h3_event_study.py"""
import importlib.util
import math
import os
import unittest

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("h3", os.path.join(HERE, "..", "code", "h3_event_study.py"))
h3 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(h3)


class TestClassify(unittest.TestCase):
    def test_value_flags_from_r2b(self):
        cases = [
            ("firm-initial-term", "capacity lease", "firm"),
            ("firm", "contract", "firm"),
            ("contracted", "contract", "firm"),
            ("potential-base", "capacity lease", "firm"),        # CORZ wording for signed lease value
            ("up-to", "contract", "up-to"),
            ("up-to-framework", "investment framework", "up-to"),
            ("contingent", "warrant+purchase", "up-to"),
            ("backstop-guarantee", "backstop+equity", "up-to"),
            ("potential", "framework contract", "up-to"),         # LU-VE call-off framework
            ("intent/up-to", "loi", "intent"),
            ("press", "contract", "intent"),
            ("equity", "equity investment", "equity"),
            ("equity-financing", "jv equity financing", "equity"),
            ("project-cost", "jv", "equity"),
            ("none", "mou", "intent"),
            ("none", "master power agreement (non-binding)", "intent"),
            ("none", "framework", "intent"),
            ("none", "contract", "undisclosed"),
            ("none-in-primary", "offtake", "undisclosed"),
            ("none", "supply+warrant", "undisclosed"),
        ]
        for vtag, dt, want in cases:
            self.assertEqual(h3.classify_deal(vtag, dt), want, (vtag, dt))

    def test_vtag_and_rid(self):
        self.assertEqual(h3.vtag_of("read | v:firm base 17400 with up-to upside 19400 | 6-K"), "firm")
        self.assertEqual(h3.vtag_of("read | v:intent/up-to (LOI; not definitive)"), "intent/up-to")
        self.assertEqual(h3.vtag_of(None), "")
        self.assertEqual(h3.rid(56), "R057")

    def test_buyer_groups(self):
        self.assertEqual(h3.buyer_group("Fluidstack (Google backstop; end user Anthropic per press)"),
                         "Fluidstack (Google-backstopped)")
        self.assertEqual(h3.buyer_group("Amazon/AWS"), "Amazon")
        self.assertEqual(h3.buyer_group("AI developers (named: Microsoft; NVIDIA)"), "AI developers (aggregate)")
        self.assertEqual(h3.buyer_group("Same high-investment-grade tenant as May lease"), "Unnamed hyperscaler")
        self.assertEqual(h3.buyer_group("US Dept of Defense"), "US government")

    def test_size_bucket_edges(self):
        self.assertEqual(h3.size_bucket(float("nan")), "unknown")
        self.assertEqual(h3.size_bucket(0.0999), "<0.1")
        self.assertEqual(h3.size_bucket(0.1), "0.1-0.5")
        self.assertEqual(h3.size_bucket(0.5), "0.5-1")
        self.assertEqual(h3.size_bucket(1.0), "0.5-1")
        self.assertEqual(h3.size_bucket(1.01), ">1")


class TestWindows(unittest.TestCase):
    def setUp(self):
        self.c = np.array([100.0, 110.0, 121.0, 133.1, 146.41])  # +10%/day

    def test_window_formula(self):
        # [0,0] at i0=2 = close[2]/close[1]-1 ; [0,+2] = close[4]/close[1]-1
        self.assertAlmostEqual(h3.window_return(self.c, 2, 0, 0), 0.10)
        self.assertAlmostEqual(h3.window_return(self.c, 2, 0, 2), 146.41 / 110.0 - 1)
        self.assertAlmostEqual(h3.window_return(self.c, 3, -2, -1), 121.0 / 100.0 - 1)  # close[2]/close[0]-1

    def test_not_matured_or_before_data_is_nan(self):
        self.assertTrue(math.isnan(h3.window_return(self.c, 2, 0, 3)))   # needs close[5]
        self.assertTrue(math.isnan(h3.window_return(self.c, 1, -2, -1)))  # needs close[-2]

    def test_asof_and_bench(self):
        idx = pd.to_datetime(["2025-01-02", "2025-01-03", "2025-01-06"])
        lvl = pd.Series([100.0, 102.0, 105.0], index=idx)
        self.assertEqual(h3.asof_value(lvl, "2025-01-05"), 102.0)        # weekend -> Friday
        self.assertTrue(math.isnan(h3.asof_value(lvl, "2025-01-01")))   # before start
        self.assertTrue(math.isnan(h3.asof_value(lvl, "2025-02-01", tol_days=6)))  # stale
        self.assertAlmostEqual(h3.bench_return(lvl, "2025-01-02", "2025-01-06"), 0.05)

    def test_beta(self):
        rng = np.random.default_rng(0)
        rb = rng.normal(0, 0.01, 300)
        lvl = pd.Series(np.cumprod(1 + rb) * 100, index=pd.bdate_range("2024-01-01", periods=300))
        closes = 50 * np.cumprod(1 + 2 * rb)
        self.assertAlmostEqual(h3.beta_vs(lvl.index, closes, lvl, 0, 299), 2.0, places=6)
        self.assertTrue(math.isnan(h3.beta_vs(lvl.index, closes, lvl, 0, 50)))  # too few observations


class TestStats(unittest.TestCase):
    def test_bootstrap_deterministic_and_brackets_mean(self):
        x = np.array([0.1, -0.05, 0.3, 0.02, 0.15, -0.1, 0.4, 0.05])
        a, b = h3.boot_ci(x, B=4000, seed=7), h3.boot_ci(x, B=4000, seed=7)
        self.assertEqual(a, b)
        self.assertLess(a[0], x.mean())
        self.assertGreater(a[1], x.mean())
        self.assertTrue(all(math.isnan(v) for v in h3.boot_ci([0.1, 0.2])))

    def test_cluster_bootstrap_needs_three_clusters(self):
        x = [0.1, 0.2, 0.3, 0.4]
        self.assertTrue(math.isnan(h3.cluster_boot_ci(x, ["A", "A", "B", "B"], B=500)[0]))
        lo, hi = h3.cluster_boot_ci(x + [0.5, 0.6], ["A", "A", "B", "B", "C", "C"], B=2000)
        self.assertLessEqual(lo, hi)

    def test_binomial_and_power(self):
        self.assertAlmostEqual(h3.binom_two_sided(5, 10), 1.0)
        self.assertAlmostEqual(h3.binom_two_sided(0, 5), 2 * 0.5 ** 5)
        self.assertAlmostEqual(h3.n_required(0.1, 0.1), (1.959964 + 0.841621) ** 2, places=6)

    def test_summarize(self):
        s = h3.summarize([0.1, -0.2, 0.3, float("nan")], ["A", "B", "C", "D"], B=500)
        self.assertEqual(s["n"], 3)
        self.assertAlmostEqual(s["share_pos"], 2 / 3)
        self.assertEqual(s["n_tickers"], 3)


class TestPitMcap(unittest.TestCase):
    def setUp(self):
        self.pit = pd.DataFrame({
            "fdate": pd.to_datetime(["2025-06-30", "2025-07-31", "2025-08-29", "2025-07-31", "2025-07-31"]),
            "symbol": ["AAA", "AAA", "AAA", "BBB", "CCC"],
            "shares_adj": [100e6, 110e6, 120e6, 50e6, 70e6],
            "confidence": ["high", "medium", "high", "low", "high"],
            "foreign_form": [False, False, False, False, True],
            "mcap_flag": ["", "", "", "", ""],
            "share_src": ["cover"] * 5,
            "filing_age_days": [10.0] * 5,
        })

    def test_previous_month_end_times_close_tm1(self):
        mc, info = h3.pit_mcap_usd_m(self.pit, "AAA", "2025-08-14", 20.0)
        self.assertAlmostEqual(mc, 110e6 * 20.0 / 1e6)                  # 2025-07-31 row, not 2025-08-29
        self.assertIn("2025-07-31", info)
        mc2, _ = h3.pit_mcap_usd_m(self.pit, "AAA", "2025-08-29", 20.0)  # same-day row is not 'previous'
        self.assertAlmostEqual(mc2, 110e6 * 20.0 / 1e6)

    def test_filters(self):
        self.assertTrue(math.isnan(h3.pit_mcap_usd_m(self.pit, "BBB", "2025-08-14", 10.0)[0]))   # low confidence
        self.assertTrue(math.isnan(h3.pit_mcap_usd_m(self.pit, "CCC", "2025-08-14", 10.0)[0]))   # foreign filer
        self.assertTrue(math.isnan(h3.pit_mcap_usd_m(self.pit, "AAA", "2025-06-15", 10.0)[0]))   # no earlier row
        self.assertTrue(math.isnan(h3.pit_mcap_usd_m(self.pit, "AAA", "2025-12-01", 10.0)[0]))   # stale (> 45 days)
        self.assertTrue(math.isnan(h3.pit_mcap_usd_m(None, "AAA", "2025-08-14", 10.0)[0]))


if __name__ == "__main__":
    unittest.main()
