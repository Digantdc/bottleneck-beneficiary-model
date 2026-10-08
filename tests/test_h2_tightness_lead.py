"""Tests for lane M-H2: code/h2_tightness_lead.py (fixed-effect slopes, Driscoll-Kraay / Newey-West SE, block bootstrap, event flags,
lag alignment, terciles, excess benchmark) and the shape of its outputs. Synthetic data only; no network.
Run: python3 -m pytest -q tests/test_h2_tightness_lead.py"""
import importlib.util
import json
import os
import unittest

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


h2 = _load("h2", "code/h2_tightness_lead.py")


def panel(n_units=6, n_months=80, slope=2.0, noise=0.5, seed=1):
    rng = np.random.default_rng(seed)
    rows = []
    for u in range(n_units):
        fe = rng.normal(0, 3)
        for k in range(n_months):
            x = rng.normal()
            rows.append({"theme": f"s{u}", "k": 24000 + k, "x": x, "y": fe + slope * x + rng.normal(0, noise)})
    return pd.DataFrame(rows)


class TestRegression(unittest.TestCase):
    def test_within_two_way_removes_both_means(self):
        d = panel(4, 30)
        u = pd.factorize(d.theme)[0]
        t = (d.k - d.k.min()).to_numpy()
        v = h2.within(d.y.to_numpy(), u, t)
        self.assertLess(np.abs(pd.Series(v).groupby(u).mean()).max(), 1e-9)
        self.assertLess(np.abs(pd.Series(v).groupby(t).mean()).max(), 1e-9)

    def test_fe_fit_recovers_slope_through_unit_effects(self):
        r = h2.fe_fit(panel(), "y", "x", 3)
        self.assertAlmostEqual(r["b"], 2.0, delta=0.05)
        self.assertGreater(r["t"], 20)
        self.assertEqual((r["units"], r["months"]), (6, 80))

    def test_single_unit_se_equals_statsmodels_newey_west(self):
        try:
            import statsmodels.api as sm
        except ImportError:
            self.skipTest("statsmodels not installed")
        d = panel(1, 120, noise=1.0, seed=3)
        r = h2.fe_fit(d, "y", "x", 6)
        ols = sm.OLS(d.y.to_numpy(), sm.add_constant(d.x.to_numpy())).fit(cov_type="HAC", cov_kwds={"maxlags": h2.nwl(6), "use_correction": False})
        self.assertAlmostEqual(r["b"], ols.params[1], places=10)
        self.assertAlmostEqual(r["se"], ols.bse[1], places=8)

    def test_block_counts_cover_every_month(self):
        C = h2.block_counts(30, 12, nb=50, seed=0)
        self.assertTrue(np.allclose(C.sum(1), 30))
        self.assertTrue(np.allclose(h2.block_counts(10, 10, nb=5), 1.0))

    def test_boot_fe_ci_brackets_estimate_with_sane_width(self):
        d = panel(noise=1.0)
        r = h2.fe_fit(d, "y", "x", 3)
        ci, p_pos = h2.boot_fe(d, "y", "x", 3, nb=400)
        self.assertLess(ci[0], r["b"])
        self.assertGreater(ci[1], r["b"])
        self.assertTrue(0.3 < (ci[1] - ci[0]) / (2 * 1.96 * r["se"]) < 3.0)
        self.assertEqual(p_pos, 1.0)

    def test_nw_mean(self):
        m, t = h2.nw_mean(pd.Series([1.0, 2.0, 3.0, 2.0, 1.0, 2.0, 3.0, 2.0]), 2)
        self.assertAlmostEqual(m, 2.0)
        self.assertTrue(np.isfinite(t))


class TestAlignment(unittest.TestCase):
    def test_add_lags_puts_value_of_k_minus_L_at_k(self):
        T = pd.DataFrame({"theme": "a", "k": np.arange(100, 120), "c": np.arange(20, dtype=float)})
        G = h2.add_lags(T, ["c"], (-3, 0, 3))
        row = G[G.k == 110].iloc[0]
        self.assertEqual((row["c@0"], row["c@3"], row["c@-3"]), (10.0, 7.0, 13.0))
        self.assertTrue(np.isnan(G[G.k == 101].iloc[0]["c@3"]))

    def test_flag_events_needs_six_prior_months(self):
        vals = [np.nan, 0.5, 0.5, 0.5, 0.5, 0.5, 0.5, 0.75, 0.75, 0.6, 0.6, 0.6, 0.6, 0.6, 0.6, 0.2]
        T = pd.DataFrame({"theme": "a", "k": np.arange(len(vals)), "tight_comp": vals})
        E = h2.flag_events(T).set_index("k")
        self.assertEqual(list(E.index[E.up]), [7])          # 6 months < 0.7 before
        self.assertEqual(list(E.index[E.dn]), [15])         # 6 months > 0.3 before
        T2 = T.assign(tight_comp=[0.5] * 5 + [0.8] + [0.5] * 10)
        self.assertFalse(h2.flag_events(T2).up.any())       # only 5 prior months

    def test_terciles_and_excess(self):
        d = pd.DataFrame({"k": 1, "v": np.arange(9.0)})
        self.assertEqual(h2.terciles(d, "v", "k").tolist(), [1, 1, 1, 2, 2, 2, 3, 3, 3])
        P = pd.DataFrame({"symbol": ["A", "B", "C"], "k": 5, "floored": [True, True, False], "f3": [0.1, 0.3, 0.9],
                          "f6": [0.0, 0.0, 0.0], "f12": [0.2, 0.4, np.nan]})
        X = h2.excess(P, {"A", "B"})
        self.assertAlmostEqual(X.x3.iloc[2], 0.9 - 0.2)
        self.assertAlmostEqual(X.x12.iloc[0], -0.1)
        self.assertEqual(len(h2.excess(P, {"A", "C"}, floored=True)), 2)


class TestOutputs(unittest.TestCase):
    def test_report_shape(self):
        js, md = os.path.join(ROOT, "results", "h2_tightness_lead_v0.json"), os.path.join(ROOT, "results", "h2_tightness_lead_v0.md")
        if not (os.path.exists(js) and os.path.exists(md)):
            self.skipTest("run code/h2_tightness_lead.py first")
        r = json.load(open(js))
        for key in ("test1", "profile", "forms", "families", "events", "memory_cycles", "test3", "honesty"):
            self.assertIn(key, r)
        self.assertEqual(set(r["test1"]["main"]) >= {f"h{h}_L{l}" for h in (3, 6, 12) for l in (0, 3, 6, 9, 12)}, True)
        text = open(md).read()
        self.assertLessEqual(text.count("\n"), 180)
        self.assertNotIn("/Users/", text)


if __name__ == "__main__":
    unittest.main()
