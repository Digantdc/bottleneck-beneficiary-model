"""Independent validation V1 (validation/v1/): helper semantics + replication tolerances on the saved outputs. No network."""
import json, os, sys, unittest
import numpy as np, pandas as pd
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V1 = os.path.join(ROOT, "validation", "v1")
sys.path.insert(0, V1)
import common as C  # noqa: E402

def _load(name):
    p = os.path.join(V1, "out", name)
    if not os.path.exists(p): raise unittest.SkipTest(f"{name} not built (run validation/v1/run_all.sh)")
    return json.load(open(p))

class TestHelpers(unittest.TestCase):
    def test_spell_semantics_half_open(self):
        sp = pd.DataFrame({"symbol": ["A", "B"], "entry_month": ["2019-03", "2025-06"], "exit_month": ["2019-06", None]})
        m = C.expand_spells(sp, end=pd.Period("2025-08", "M"))
        a = sorted(str(p) for p in m[m.symbol == "A"].m)
        self.assertEqual(a, ["2019-03", "2019-04", "2019-05"])          # exit month excluded
        self.assertEqual(sorted(str(p) for p in m[m.symbol == "B"].m), ["2025-06", "2025-07", "2025-08"])  # open spell to end
    def test_quarter_flag_covers_three_months(self):
        q = pd.DataFrame({"theme": ["memory"] * 2, "symbol": ["X", "X"], "quarter_end": ["2020-03", "2020-06"], "member": [True, False]})
        m = C.quarterly_flags_to_months(q, ["memory"])
        self.assertEqual(sorted(str(p) for p in m.m), ["2020-03", "2020-04", "2020-05"])
    def test_block_ci_wider_than_iid_on_overlapping_windows(self):
        rng = np.random.default_rng(0); e = rng.normal(0, 1, 140)
        v = pd.Series(e).rolling(12).mean().dropna().values          # 12-month overlapping average
        a, b = C.boot_iid(v, 2000), C.boot_block(v, 12, 2000)
        self.assertGreater(b[1] - b[0], 1.5 * (a[1] - a[0]))
    def test_nw_t_matches_iid_for_white_noise(self):
        rng = np.random.default_rng(1); v = rng.normal(0.1, 1, 5000)
        t_iid = v.mean() / (v.std(ddof=0) / np.sqrt(len(v)))
        self.assertAlmostEqual(C.nw_t(v, 12), t_iid, delta=0.6)

class TestReplication(unittest.TestCase):
    """Tolerances stated in docs/VAL_DECISION_v1.md before each replication."""
    def test_universe_claim(self):
        c = _load("t1_universe.json")["claim_replication"]
        self.assertAlmostEqual(c["pooled_pp"], 11.0, delta=0.5)
        self.assertEqual((c["years_positive"], c["n_years"], c["n_months"]), (8, 10, 117))
        self.assertAlmostEqual(c["ci_iid300_pp"][0], 7.9, delta=1.0); self.assertAlmostEqual(c["ci_iid300_pp"][1], 14.4, delta=1.0)
        for y, v in ((2017, -1.2), (2021, -3.4), (2025, 59.8)): self.assertAlmostEqual(c["by_year_pp"][str(y)], v, delta=1.0)
    def test_membership_rebuild_exact(self):
        r = _load("t1_universe.json")["membership_rebuild"]
        self.assertEqual(r["file_minus_spells"] + r["spells_minus_file"] + r["file_minus_flags"] + r["flags_minus_file"], 0)
    def test_walk_forward_numbers(self):
        r = _load("t2_wf.json")["replication"]
        for k, v in (("bench_vol", 0.8), ("logit_P", 2.8), ("logit_T", 8.8), ("logit_PT_EW", 17.7)):
            self.assertAlmostEqual(r[k]["pooled_pick_mean_pp"], v, delta=0.1)
        self.assertAlmostEqual(r["logit_PT_EW"]["ex2025_month_ew_pp"], 1.4, delta=0.1)
    def test_leak_decomposition(self):
        L = _load("t2_wf.json")["leak_decomposition"]["oos_2019_2025"]
        self.assertAlmostEqual(L["rows_with_old_T"][0], 11.3, delta=0.1); self.assertAlmostEqual(L["any_floored"][0], -5.3, delta=0.1)

class TestDeliverables(unittest.TestCase):
    def test_line_limits(self):
        for rel, lim in (("docs/VAL_DECISION_v1.md", 220), ("state/LANE_V1.md", 25)):
            p = os.path.join(ROOT, rel)
            if not os.path.exists(p): self.skipTest(rel + " missing")
            self.assertLessEqual(len(open(p).read().splitlines()), lim, rel)
    def test_json_shape(self):
        p = os.path.join(ROOT, "results", "validation_decision_v1.json")
        if not os.path.exists(p): self.skipTest("json missing")
        d = json.load(open(p))
        for k in ("rating", "conditions", "findings", "universe_claim"): self.assertIn(k, d)
        self.assertIn(d["rating"], ("sound", "sound with conditions", "not sound"))
        for f in d["findings"]:
            for k in ("id", "severity", "title", "owner", "due"): self.assertIn(k, f)

if __name__ == "__main__":
    unittest.main()
