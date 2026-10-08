"""Invariants of lane P outputs (results/problem_statement_v0.json / .md). No network; reads files only.
Run: python3 -m pytest -q tests/test_lane_p_outputs.py   (after code/lane_p_problem_statement.py and code/lane_p_render.py)"""
import json, os, unittest

BB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JP = os.path.join(BB, "results", "problem_statement_v0.json")
MP = os.path.join(BB, "results", "problem_statement_v0.md")


class TestLanePOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.R = json.load(open(JP))

    def blocks(self):
        for uni, hs in self.R["universes"].items():
            for h, blk in hs.items():
                for reg in ("US", "nonUS"):
                    if reg in blk["labels"] and reg in blk["sorts"]:
                        yield uni, h, reg, blk

    def test_required_sections(self):
        for k in ("meta", "universes", "theme", "owner_names", "profit_table", "profit_table_definitions", "verdict", "recommendation"):
            self.assertIn(k, self.R)

    def test_random_benchmark_is_unbiased(self):
        """a random 10 must earn ~0 excess and hit each label at its base rate: validates selection, weighting and excess"""
        for uni, h, reg, blk in self.blocks():
            rnd = blk["sorts"][reg]["random"]["pooled"]
            self.assertLess(abs(rnd["excess"]), 0.02, (uni, h, reg))
            for lab in blk["label_names"]:
                base = blk["labels"][reg][lab]["base"]
                self.assertAlmostEqual(rnd[lab], base, delta=max(0.01, 0.1 * base), msg=(uni, h, reg, lab))

    def test_base_rates_fall_with_threshold(self):
        for uni, h, reg, blk in self.blocks():
            absl = [l for l in blk["label_names"] if l != "Q5"]
            bases = [blk["labels"][reg][l]["base"] for l in absl]
            self.assertEqual(bases, sorted(bases, reverse=True), (uni, h, reg))
            self.assertAlmostEqual(blk["labels"][reg]["Q5"]["base"], 0.2, delta=0.02)

    def test_shares_are_probabilities(self):
        for uni, h, reg, blk in self.blocks():
            for lab in blk["label_names"]:
                L = blk["labels"][reg][lab]
                for k, v in L.items():
                    if k.startswith(("share_", "pop_share_")):
                        self.assertTrue(0.0 <= v <= 1.0, (uni, h, reg, lab, k, v))
                self.assertGreaterEqual(L["share_hits_either"], max(L["share_hits_top_vol_tercile"], L["share_hits_top_mom_tercile"]) - 1e-9)

    def test_profit_table_consistent(self):
        rows = self.R["profit_table"]
        self.assertEqual(len(rows), 40)
        ann = [r["headroom_ann"] for r in rows]
        self.assertEqual(ann, sorted(ann, reverse=True))
        for r in rows:
            self.assertAlmostEqual(r["headroom"], r["V_gate"] - r["best_cheap_excess"], delta=2e-4)
            self.assertAlmostEqual(r["headroom_ann"], r["headroom"] * 12 / r["horizon_m"], delta=2e-4)
            lo, hi = r["best_cheap_excess_ci"]
            self.assertLessEqual(lo, hi)

    def test_owner_names_present(self):
        for s in ("MU", "SNDK", "MRVL", "NBIS", "NVDA", "AMD", "IREN", "NOK", "SOFI"):
            self.assertIn(s, self.R["owner_names"])
            self.assertIn("m001_today", self.R["owner_names"][s])

    def test_markdown_limits_and_captions(self):
        lines = open(MP).read().splitlines()
        self.assertLessEqual(len(lines), 220)
        caps = [l for l in lines if l.startswith("**Table")]
        self.assertGreaterEqual(len(caps), 11)
        for c in caps:  # every table names its population/period and a source tag
            self.assertIn("[", c, c)
            self.assertRegex(c, r"20(1|2)\d|2017", c)


if __name__ == "__main__":
    unittest.main()
