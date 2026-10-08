"""Unit tests for code/build_theme_universe.py (lane D-U). No network: everything runs on synthetic data.
Run: python3 -m pytest -q tests/test_build_theme_universe.py
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import build_theme_universe as B  # noqa: E402


def _filing(theme, cik, adsh, date, form="10-Q", spec=False, press=False):
    return {"theme": theme, "cik": cik, "adsh": adsh, "file_date": pd.Timestamp(date), "form": form, "spec": spec, "press": press}


class TestPureLogic(unittest.TestCase):
    def test_spells_from_row(self):
        m = np.array([0, 1, 1, 0, 0, 1, 1, 1], dtype=bool)
        self.assertEqual(B.spells_from_row(m), [(1, 3), (5, None)])
        self.assertEqual(B.spells_from_row(np.zeros(4, bool)), [])
        self.assertEqual(B.spells_from_row(np.ones(3, bool)), [(0, None)])

    def test_rolling_counts(self):
        C = np.array([[1, 0, 0, 0, 1, 1]])
        self.assertEqual(B.rolling_counts(C, 4).tolist(), [[1, 1, 1, 1, 1, 2]])

    def test_quarter_index_drops_incomplete_last_quarter(self):
        q = B.quarter_index("2015-01-01", "2026-10-07")
        self.assertEqual(str(q[0]), "2015Q1")
        self.assertEqual(str(q[-1]), "2026Q3")
        q2 = B.quarter_index("2015-01-01", "2026-09-30")
        self.assertEqual(str(q2[-1]), "2026Q3")

    def test_split_window(self):
        qs = B.split_window("2024-01-01", "2024-12-31")
        self.assertEqual(qs[0], ("2024-01-01", "2024-03-31"))
        self.assertEqual(qs[-1], ("2024-10-01", "2024-12-31"))
        self.assertEqual(len(qs), 4)
        ms = B.split_window("2024-04-01", "2024-06-30")
        self.assertEqual(ms, [("2024-04-01", "2024-04-30"), ("2024-05-01", "2024-05-31"), ("2024-06-01", "2024-06-30")])
        partial = B.split_window("2026-01-01", "2026-10-07")
        self.assertEqual(partial[-1], ("2026-10-01", "2026-10-07"))

    def test_year_windows_clip(self):
        w = B.year_windows("2015-01-01", "2016-03-05")
        self.assertEqual(w, [("2015-01-01", "2015-12-31"), ("2016-01-01", "2016-03-05")])

    def test_segment_theme(self):
        self.assertEqual(B.segment_theme("memory-hbm"), "memory")
        self.assertEqual(B.segment_theme("substrate-abf"), "packaging_optics")
        self.assertEqual(B.segment_theme("substrate-memory"), "memory")
        self.assertEqual(B.segment_theme("grid-transformer"), "power")
        self.assertEqual(B.segment_theme("miner-pivot"), "pivot")
        self.assertEqual(B.segment_theme("compute-gpu"), "ai_buildout")
        self.assertEqual(B.segment_theme(None), "ai_buildout")


class TestQueries(unittest.TestCase):
    def test_one_or_group_per_query(self):
        """FTS merges every OR term into ONE any-of group, so an AND term after an OR chain would silently become
        optional. Each query must be: plain AND terms, then at most one OR chain at the end."""
        import re
        for qid, spec in B.QUERIES.items():
            toks = re.findall(r'"[^"]+"|OR', spec["q"])
            if "OR" in toks:
                first = toks.index("OR") - 1
                chain = toks[first:]
                self.assertTrue(all(t == "OR" for t in chain[1::2]), qid)
                self.assertTrue(all(t != "OR" for t in chain[0::2]), qid)
            self.assertIn(spec["theme"], B.THEMES, qid)

    def test_plurals_present(self):
        anchors = set(B.DC_ANCHORS.values())
        self.assertTrue({'"data center"', '"data centers"'} <= anchors)
        self.assertIn('"hyperscalers"', B.AI_SPEC)
        self.assertIn('"GPUs"', B.AI_SPEC)
        self.assertIn('"transformers"', B.POWER)

    def test_every_theme_has_a_query(self):
        self.assertEqual({v["theme"] for v in B.QUERIES.values()} | set(B.DERIVED_THEMES), set(B.THEMES))

    def test_cache_path_depends_on_query_text(self):
        p1 = B.cache_path("memory", "2015-01-01", "2015-12-31", 100)
        self.assertTrue(str(p1).endswith("2015-01-01_2015-12-31_p00100.json.gz"))
        self.assertIn("memory__", str(p1.parent.name))

    def test_offline_fetcher_raises_on_miss_without_network(self):
        f = B.Fetcher(offline=True)
        with self.assertRaises(B.CacheMiss):
            f.http_json("https://example.invalid/never")


class TestParsingAndMembership(unittest.TestCase):
    def test_hit_rows_multi_cik(self):
        resp = {"hits": {"hits": [{"_id": "0000000001-24-000001:ex991.htm", "_source": {
            "ciks": ["0000000011", "0000000022"], "adsh": "0000000001-24-000001", "form": "8-K", "root_forms": ["8-K"],
            "file_type": "EX-99.1", "file_date": "2024-02-01", "sics": ["4911"],
            "display_names": ["PARENT CO  (PRNT)  (CIK 0000000011)", "SUB LLC  (CIK 0000000022)"]}}]}}
        rows = list(B.hit_rows("power_dc", "power", resp))
        self.assertEqual([r["cik"] for r in rows], [11, 22])
        self.assertEqual(rows[0]["display_name"], "PARENT CO  (PRNT)  (CIK 0000000011)")
        self.assertEqual(rows[1]["root_form"], "8-K")

    def test_filings_from_hits_dedupes_and_drops_amendments(self):
        hits = pd.DataFrame([
            {"qid": "ai_broad_dc", "theme": "ai_buildout", "adsh": "A1", "cik": 1, "form": "10-K", "root_form": "10-K", "file_date": "2024-02-01"},
            {"qid": "ai_spec_dcs", "theme": "ai_buildout", "adsh": "A1", "cik": 1, "form": "10-K", "root_form": "10-K", "file_date": "2024-02-01"},
            {"qid": "ai_broad_dc", "theme": "ai_buildout", "adsh": "A2", "cik": 1, "form": "10-K/A", "root_form": "10-K", "file_date": "2024-03-01"},
            {"qid": "ai_broad_dc", "theme": "ai_buildout", "adsh": "A3", "cik": 1, "form": "8-K", "root_form": "8-K", "file_date": "2024-05-01"},
        ])
        f = B.filings_from_hits(hits)
        self.assertEqual(sorted(f[f.theme == "ai_buildout"]["adsh"]), ["A1", "A3"])
        self.assertEqual(f[f.theme == "ai_buildout_core"]["adsh"].tolist(), ["A1"])   # derived: specific co-terms only
        f = f[f.theme == "ai_buildout"]
        self.assertTrue(bool(f.set_index("adsh").loc["A1", "spec"]))
        self.assertTrue(bool(f.set_index("adsh").loc["A3", "press"]))

    def test_build_membership_entry_exit(self):
        q = B.quarter_index("2015-01-01", "2018-12-31")
        rows = [
            # cik 7: filings in 2016Q1 and 2016Q3 -> member 2016Q3..2016Q4; at 2017Q1 the trailing 4Q hold 1 -> exit 2017Q1
            _filing("memory", 7, "a", "2016-02-10"), _filing("memory", 7, "b", "2016-08-10", form="8-K", press=True),
            # cik 9: two filings in 2015Q1 -> left-censored entry at 2015Q1, still a member at the end
            _filing("memory", 9, "c", "2015-01-10"), _filing("memory", 9, "d", "2015-02-10"),
        ] + [_filing("memory", 9, f"e{i}", f"{y}-0{m}-15") for i, (y, m) in enumerate([(y, m) for y in (2015, 2016, 2017, 2018) for m in (5, 8)])]
        panel, sp = B.build_membership(pd.DataFrame(rows), q)
        s7 = sp[sp.cik == 7].iloc[0]
        self.assertEqual((s7.entry_q, s7.exit_q, s7.entry_month, s7.exit_month), ("2016Q3", "2017Q1", "2016-09", "2017-03"))
        self.assertEqual(int(s7.evidence_at_entry), 2)
        self.assertFalse(bool(s7.left_censored))
        s9 = sp[sp.cik == 9].iloc[0]
        self.assertEqual(s9.entry_q, "2015Q1")
        self.assertIsNone(s9.exit_q)
        self.assertTrue(bool(s9.left_censored))
        p7 = panel[(panel.cik == 7) & (panel.quarter == "2016Q3")].iloc[0]
        self.assertEqual((int(p7.n_last4q), int(p7.n_press_last4q), bool(p7.member)), (2, 1, True))

    def test_members_at(self):
        sp = pd.DataFrame([
            {"symbol": "A", "theme": "power", "entry_month": "2020-03", "exit_month": "2021-06", "pit": True},
            {"symbol": "B", "theme": "power", "entry_month": "2019-12", "exit_month": None, "pit": True},
            {"symbol": "C", "theme": "power", "entry_month": None, "exit_month": None, "pit": False},
            {"symbol": "D", "theme": "memory", "entry_month": "2015-03", "exit_month": None, "pit": False},
        ])
        self.assertEqual(sorted(B.members_at(sp, "2020-03")["symbol"]), ["A", "B", "D"])
        self.assertEqual(sorted(B.members_at(sp, "2021-06")["symbol"]), ["B", "D"])
        self.assertEqual(sorted(B.members_at(sp, "2020-06", themes=["power"], pit_only=True)["symbol"]), ["A", "B"])


class TestPredecessorLinks(unittest.TestCase):
    def test_norm_name(self):
        self.assertEqual(B.norm_name("Marvell Technology, Inc.  (MRVL)  (CIK 0001835632)"), "MARVELL TECHNOLOGY")
        self.assertEqual(B.norm_name("MARVELL TECHNOLOGY GROUP LTD  (CIK 0001058057)"), "MARVELL TECHNOLOGY")
        self.assertEqual(B.norm_name("NVIDIA CORP/CA"), "NVIDIA")
        self.assertEqual(B.norm_name("TIM S.p.A."), "TIM")

    def test_exact_name_and_succession_rule(self):
        smap = pd.DataFrame([{"symbol": "XYZW", "cik": 200, "market": "US", "name": "Xyzzy Widgets"},
                             {"symbol": "ABCD", "cik": 300, "market": "US", "name": "Abcde Systems"}])
        hits = pd.DataFrame([
            {"cik": 200, "file_date": "2021-03-01", "display_name": "Xyzzy Widgets, Inc.  (XYZW)  (CIK 0000000200)"},
            {"cik": 100, "file_date": "2017-03-01", "display_name": "XYZZY WIDGETS GROUP LTD  (CIK 0000000100)"},   # true predecessor
            {"cik": 101, "file_date": "2012-03-01", "display_name": "Xyzzy Widgets Corp  (CIK 0000000101)"},        # same name, stopped long before
            {"cik": 102, "file_date": "2019-03-01", "display_name": "Xyzzy Gadgets Ltd  (CIK 0000000102)"},         # different name
            {"cik": 300, "file_date": "2016-03-01", "display_name": "Abcde Systems Inc  (ABCD)  (CIK 0000000300)"},
        ])
        first = pd.Series({"XYZW": "2015-01", "ABCD": "2015-01"})
        spans = {200: {"name": "Xyzzy Widgets, Inc.", "first": "2020-12-01", "last": "2026-09-01"},
                 100: {"name": "XYZZY WIDGETS GROUP LTD", "first": "2001-01-01", "last": "2021-05-01"},
                 101: {"name": "Xyzzy Widgets Corp", "first": "2001-01-01", "last": "2013-01-01"},
                 102: {"name": "Xyzzy Gadgets Ltd", "first": "2001-01-01", "last": "2021-01-01"},
                 300: {"name": "Abcde Systems Inc", "first": "2001-01-01", "last": "2026-09-01"}}
        links, flagged = B.predecessor_links(smap, hits, first, spans=spans)
        self.assertEqual(sorted(flagged["symbol"]), ["XYZW"])          # ABCD's CIK is older than its price history
        self.assertEqual(links[["symbol", "pred_cik"]].values.tolist(), [["XYZW", 100]])
        B.NOT_PREDECESSORS.add(("XYZW", 100))
        try:
            links2, _ = B.predecessor_links(smap, hits, first, spans=spans)
            self.assertEqual(len(links2), 0)
        finally:
            B.NOT_PREDECESSORS.discard(("XYZW", 100))


class TestThemeSets(unittest.TestCase):
    def test_core_union_definition(self):
        self.assertNotIn("ai_buildout", B.AI_CORE_THEMES)
        self.assertIn("ai_buildout_core", B.AI_CORE_THEMES)
        self.assertEqual(set(B.AI_CORE_THEMES) | {"ai_buildout"}, set(B.AI_THEMES))
        self.assertTrue(set(B.H6_THEMES).isdisjoint(B.AI_THEMES))


class TestCuratedMerge(unittest.TestCase):
    def test_merge_curated_rules(self):
        spells = pd.DataFrame([
            {"symbol": "NVDA", "market": "US", "theme": "ai_buildout", "entry_month": "2015-03", "exit_month": None, "source": "fts", "pit": True},
            {"symbol": "2330.TW", "market": "Taiwan", "theme": "ai_buildout", "entry_month": "2016-07", "exit_month": None, "source": "industry", "pit": False},
        ])
        universe = pd.DataFrame([
            {"symbol": "NVDA", "name": "Nvidia", "industry": "Semiconductors", "region": "US"},
            {"symbol": "FCX", "name": "Freeport", "industry": "Copper", "region": "US"},
            {"symbol": "2330.TW", "name": "TSMC", "industry": "Semiconductors", "region": "Taiwan"},
            {"symbol": "000660.KS", "name": "SK hynix", "industry": "Semiconductors", "region": "Korea"},
        ])
        first = pd.Series({"2330.TW": "2016-07", "000660.KS": "2016-07", "FCX": "2015-11", "NVDA": "2015-11"})
        cur = pd.DataFrame([
            {"ticker": "NVDA", "market": "US", "company": "NVIDIA", "segment": "compute-gpu"},          # FTS member -> skip
            {"ticker": "FCX", "market": "US", "company": "Freeport", "segment": "materials-copper"},    # US, no FTS -> as-of entry
            {"ticker": "2330.TW", "market": "Taiwan", "company": "TSMC", "segment": "compute-gpu"},    # same theme as industry -> skip
            {"ticker": "2330.TW", "market": "Taiwan", "company": "TSMC", "segment": "packaging-osat"},  # new theme -> add
            {"ticker": "000660.KS", "market": "Korea", "company": "SK hynix", "segment": "memory-hbm"},
            {"ticker": "ZZZZ", "market": "US", "company": "Unknown", "segment": "cooling"},            # not in universe -> skip
        ])
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "R1.csv"
            cur.to_csv(p, index=False)
            out = B.merge_curated(spells, p, first, universe, asof_month="2026-10")
        add = out[out.source == "curated"].set_index(["symbol", "theme"])
        self.assertEqual(sorted(add.index.tolist()), [("000660.KS", "memory"), ("2330.TW", "packaging_optics"), ("FCX", "ai_buildout")])
        self.assertEqual(add.loc[("FCX", "ai_buildout"), "entry_month"], "2026-10")
        self.assertEqual(add.loc[("000660.KS", "memory"), "entry_month"], "2016-07")
        self.assertFalse(add["pit"].any())

    def test_merge_curated_missing_file_is_noop(self):
        sp = pd.DataFrame([{"symbol": "X", "market": "US", "theme": "power", "entry_month": "2020-03", "exit_month": None, "source": "fts", "pit": True}])
        out = B.merge_curated(sp, Path(tempfile.gettempdir()) / "definitely_missing_R1.csv")
        self.assertEqual(len(out), 1)


if __name__ == "__main__":
    unittest.main()
