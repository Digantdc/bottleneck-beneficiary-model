"""Tests for lane D-T2: code/build_layer_T_pit.py - time-varying point-in-time theme membership for layer T, the symbol map
(max composite, gap carry, strict and no-cust variants), no look-ahead on real facts and spells, and the walk-forward check
that T_comp covers >= 95% of core-union member-months for R1 and non-R1 names alike (no 'has data' shortcut). No network.
Run: python3 -m pytest -q tests/test_layer_T_pit.py"""
import importlib.util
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


tp = _load("tp_test", "code/build_layer_T_pit.py")
lt, bd = tp.lt, tp.bd
D = pd.Timestamp
GRID = pd.date_range("2013-01-31", "2019-12-31", freq="BME")
HARNESS = ["T_comp", "T_grp_comp", "T_rev_yoy", "T_rev_accel", "T_rev_disp", "T_gm_chg", "T_inv_days_chg", "T_rpo_yoy", "T_capex_to_rev",
           "T_own_capex_yoy", "T_cust_capex_yoy", "T_cust_capex_accel", "T_cb_capex_yoy", "T_cb_capex_accel", "T_top_share"]


def spells(rows):
    """rows: (symbol, theme, entry 'YYYY-MM', exit 'YYYY-MM' or None) -> load_spells() layout."""
    s = pd.DataFrame(rows, columns=["symbol", "theme", "entry_month", "exit_month"])
    s["ek"] = tp.mkey(pd.to_datetime(s.entry_month))
    x = pd.to_datetime(s.exit_month)
    s["xk"] = np.where(x.notna(), tp.mkey(x.fillna(D("2000-01-01"))), tp.OPEN)
    s["left_censored"] = False
    return s


def rev_facts(sym, vals, start_year=2014):
    """Consecutive 3-month revenue facts from start_year Q1, each filed 40 days after its quarter end (D-B fact layout)."""
    rows = []
    for i, v in enumerate(vals):
        st = D(f"{start_year}-01-01") + pd.DateOffset(months=3 * i)
        en = st + pd.DateOffset(months=3) - pd.Timedelta(days=1)
        rows.append(dict(symbol=sym, tag="Revenues", start=st, end=en, val=float(v), filed=en + pd.Timedelta(days=40), form="10-Q"))
    f = pd.DataFrame(rows)
    f["known"] = f.filed + pd.Timedelta(days=1)
    f["pk"] = bd.month_key(f.end)
    f["dur"] = bd.dur_months(f.start.values, f.end.values)
    f["sid"] = 0                                     # re-keyed inside compute_layer_pit
    return f


class TestActivePairs(unittest.TestCase):
    def test_window_and_baseline(self):
        sp = spells([("A", "x", "2015-03", None), ("B", "x", "2016-03", "2017-06"), ("C", "x", "2015-06", None)])
        pr = tp.active_pairs(sp, GRID)
        b = pr[pr.symbol == "B"]
        self.assertEqual((b.fdate.min(), b.fdate.max()), (D("2016-03-31"), D("2017-05-31")))   # entry <= month < exit
        self.assertTrue((b.base == 0).all())
        a = pr[pr.symbol == "A"]
        self.assertEqual(a.fdate.min(), GRID.min())                                          # 2015-03 starter: baseline back to grid start
        self.assertTrue((a[a.fdate < D("2015-03-01")].base == 1).all())
        self.assertTrue((a[a.fdate >= D("2015-03-01")].base == 0).all())
        self.assertEqual(pr[pr.symbol == "C"].fdate.min(), D("2015-06-30"))                   # a later 2015 entry is never extended
        strict = tp.active_pairs(sp, GRID, baseline=False)
        self.assertEqual(strict[strict.symbol == "A"].fdate.min(), D("2015-03-31"))

    def test_touching_spells_do_not_duplicate(self):
        pr = tp.active_pairs(spells([("A", "x", "2016-03", "2016-09"), ("A", "x", "2016-09", None)]), GRID, baseline=False)
        self.assertFalse(pr.duplicated(["theme", "symbol", "fdate"]).any())
        self.assertEqual(pr.fdate.min(), D("2016-03-31"))
        self.assertEqual(pr.fdate.max(), GRID.max())


class TestTimeVaryingAggregate(unittest.TestCase):
    def test_member_counts_only_inside_its_spell(self):
        a = [100.0 * 1.1 ** (i // 4) for i in range(20)]                         # +10% yoy every quarter 2014-18
        b = [50.0] * 8 + [75.0] * 4 + [100.0] * 4 + [110.0] * 4                   # B: +33% yoy in 2017-Q1
        f = pd.concat([rev_facts("A", a), rev_facts("B", b)], ignore_index=True)
        sp = spells([("A", "x", "2015-03", None), ("B", "x", "2017-03", None)])
        T, meta, pairs = tp.compute_layer_pit(f, sp, [], GRID, themes=["x"])
        x = T[T.theme == "x"].set_index("fdate")
        jan, jun = x.loc[D("2017-01-31")], x.loc[D("2017-06-30")]
        self.assertEqual((jan.n_members, jan.n_rev), (1.0, 1.0))                  # B has facts but is not yet a member
        self.assertAlmostEqual(float(jan.rev_yoy), 0.10, places=5)
        self.assertEqual((jun.n_members, jun.n_rev), (2.0, 2.0))
        self.assertAlmostEqual(float(jun.rev_yoy), (133.1 + 100.0) / (121.0 + 75.0) - 1.0, places=5)   # Sum/Sum of A and B 2017-Q1
        self.assertEqual(jun.top_member, "A")
        self.assertEqual(int(x.loc[D("2014-06-30")].baseline), 1)
        self.assertEqual(float(x.loc[D("2014-06-30")].n_members_base), 1.0)        # only A (2015-03 spell) feeds the baseline


class TestSymbolMap(unittest.TestCase):
    def setUp(self):
        self.fd = fd = pd.DatetimeIndex(["2016-01-29", "2016-02-29", "2016-03-31", "2016-04-29", "2016-05-31", "2016-06-30"])
        comp = {"x": [0.2, 0.9, 0.5, 0.5, 0.6, 0.1], "y": [0.8, 0.3, np.nan, 0.4, 0.7, 0.3]}
        rows = []
        for t, v in comp.items():
            for d, c in zip(fd, v):
                r = {k: np.nan for k in tp.SCOL}
                r.update(theme=t, fdate=d, level="theme", tight_comp=c, tight_ncomp=2.0, tight_comp_nocust=c, tight_ncomp_nocust=2.0,
                         rev_yoy=0.1 if t == "x" else 0.2)
                rows.append(r)
        self.T = pd.DataFrame(rows)
        pr = [(fd[i], "S1", t, 0) for i in range(3) for t in ("x", "y")] + [(fd[5], "S1", "y", 0)] + [(fd[i], "S2", "x", 0) for i in range(2, 6)]
        self.pairs = pd.DataFrame(pr, columns=["fdate", "symbol", "theme", "base"])   # S1: x+y Jan-Mar, gap Apr-May, y Jun; S2: x from Mar

    def test_max_composite_nan_loses_and_record(self):
        s1 = tp.symbol_map_pit(self.T, self.pairs, ["x", "y"], self.fd).set_index(["symbol", "fdate"]).loc["S1"]
        self.assertEqual(list(s1.T_theme.iloc[:3]), ["y", "x", "x"])               # 0.8 > 0.2; 0.9 > 0.3; NaN loses
        self.assertAlmostEqual(float(s1.T_grp_comp.iloc[0]), 0.5, places=6)        # mean over the name's themes
        self.assertEqual((s1.T_themes.iloc[0], float(s1.T_n_themes.iloc[0])), ("x|y", 2.0))
        self.assertAlmostEqual(float(s1.T_rev_yoy.iloc[0]), 0.2, places=6)         # the chosen theme's series

    def test_gap_months_carry_last_set_and_strict_drops_them(self):
        s1 = tp.symbol_map_pit(self.T, self.pairs, ["x", "y"], self.fd).set_index(["symbol", "fdate"]).loc["S1"]
        self.assertEqual(list(s1.T_active), [1, 1, 1, 0, 0, 1])
        self.assertEqual(list(s1.T_months_since_active), [0, 0, 0, 1, 2, 0])
        self.assertEqual(list(s1.T_theme.iloc[3:]), ["x", "y", "y"])              # carried {x, y}: 0.5 > 0.4, then 0.7 > 0.6; Jun active in y
        strict = tp.symbol_map_pit(self.T, self.pairs, ["x", "y"], self.fd, sticky=False)
        self.assertEqual(int((strict.T_active == 0).sum()), 0)
        self.assertNotIn(self.fd[3], set(strict[strict.symbol == "S1"].fdate))

    def test_no_row_before_entry_and_baseline_never_maps(self):
        pr = pd.concat([self.pairs, pd.DataFrame([(self.fd[0], "S3", "x", 1)], columns=self.pairs.columns)], ignore_index=True)
        S = tp.symbol_map_pit(self.T, pr, ["x", "y"], self.fd)
        self.assertEqual(S[S.symbol == "S2"].fdate.min(), self.fd[2])
        self.assertNotIn("S3", set(S.symbol))

    def test_ties_follow_pool_order(self):
        T = self.T.copy()
        T.loc[T.fdate == self.fd[0], "tight_comp"] = 0.5
        S = tp.symbol_map_pit(T, self.pairs, ["y", "x"], self.fd).set_index(["symbol", "fdate"])
        self.assertEqual(S.loc[("S1", self.fd[0]), "T_theme"], "y")


@unittest.skipUnless(os.path.exists(lt.SRC["F"]) and os.path.exists(tp.SRC["TU"]), "growth-model facts or theme universe not available")
class TestPointInTimeOnRealData(unittest.TestCase):
    def test_truncated_facts_and_spells_reproduce_the_past(self):
        sp = tp.load_spells(themes=("memory", "cooling", "pivot"))
        _, cb = lt.load_members()
        fd = lt.grid_fdates()
        fd = fd[(fd >= "2014-01-01") & (fd <= "2021-12-31")]
        f = lt.load_facts_T({s: i for i, s in enumerate(sorted(set(sp.symbol) | set(lt.HYPERSCALERS) | set(cb)))})
        cut = D("2019-06-30")
        K = int(tp.mkey([cut])[0])
        sp2 = sp[sp.ek <= K].copy()                                   # what was known at the cut: entries so far, exits not yet seen
        sp2["xk"] = np.where(sp2.xk > K, tp.OPEN, sp2.xk)
        th = ["memory", "cooling", "pivot"]                         # cooling has no member before 2019-12: NaN rows in both runs
        T1, _, p1 = tp.compute_layer_pit(f, sp, cb, fd, themes=th)
        T2, _, p2 = tp.compute_layer_pit(f[f.filed < cut], sp2, cb, fd, themes=th)
        a = T1[T1.fdate <= cut].set_index(["theme", "fdate"]).sort_index()
        b = T2[T2.fdate <= cut].set_index(["theme", "fdate"]).sort_index()
        self.assertGreater(a.tight_comp.notna().sum(), 50)
        pd.testing.assert_frame_equal(a, b)
        S1 = tp.symbol_map_pit(T1, p1, ["memory", "cooling", "pivot"], fd)
        S2 = tp.symbol_map_pit(T2, p2, ["memory", "cooling", "pivot"], fd)
        k = ["fdate", "symbol"]
        pd.testing.assert_frame_equal(S1[S1.fdate <= cut].sort_values(k).reset_index(drop=True), S2[S2.fdate <= cut].sort_values(k).reset_index(drop=True))
        later = T1[T1.fdate > cut].set_index(["theme", "fdate"]).sort_index().rev_yoy
        later2 = T2[T2.fdate > cut].set_index(["theme", "fdate"]).sort_index().rev_yoy
        self.assertFalse(later.equals(later2))                        # the truncation bites after the cut


OUTS = [tp.OUT_T] + list(tp.OUT_S.values())


@unittest.skipUnless(all(os.path.exists(p) for p in OUTS) and os.path.exists(tp.SRC["CU"]), "run code/build_layer_T_pit.py first")
class TestOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = pd.read_parquet(tp.OUT_T)
        cls.S = {k: pd.read_parquet(v) for k, v in tp.OUT_S.items()}
        cls.panel = tp.union_panel()
        cls.r1 = set(pd.read_csv(tp.SRC["R1"]).query("market == 'US'").ticker)

    def test_keys_names_and_ranges(self):
        self.assertFalse(self.T.duplicated(["fdate", "theme"]).any())
        self.assertEqual(set(self.T[self.T.level == "theme"].theme), set(tp.CORE + tp.CYCLES))
        self.assertTrue({"cust:hyperscaler", "cust:compute_buyer"} <= set(self.T.theme))
        for k, S in self.S.items():
            self.assertFalse(S.duplicated(["fdate", "symbol"]).any(), k)
            self.assertEqual([c for c in S.columns if c not in ("fdate", "symbol") and not c.startswith("T_")], [], k)  # merges cleanly
            want = [c for c in HARNESS if not ("nocust" in k and c in tp.CUSTCOLS)]
            self.assertEqual([c for c in want if c not in S.columns], [], k)       # the harness's T_FEATS names
            ok = S.T_comp.dropna()
            self.assertTrue(((ok >= 0) & (ok <= 1)).all(), k)
        self.assertFalse(any(c in self.S["nocust"].columns for c in tp.CUSTCOLS))

    def test_symbol_values_are_the_chosen_themes_series(self):
        th = self.T[self.T.level == "theme"].set_index(["theme", "fdate"])
        for k, comp in (("main", "tight_comp"), ("nocust", "tight_comp_nocust"), ("cycles", "tight_comp"), ("ew", "tight_comp_ew")):
            S = self.S[k].dropna(subset=["T_comp"]).set_index(["T_theme", "fdate"])
            np.testing.assert_allclose(S.T_comp.values, th[comp].reindex(S.index).values)
        S = self.S["main"].set_index(["T_theme", "fdate"])
        np.testing.assert_allclose(S.T_rev_yoy.values, th.rev_yoy.reindex(S.index).values, equal_nan=True)

    def test_membership_is_point_in_time(self):
        pr = tp.active_pairs(tp.load_spells(themes=tuple(tp.CORE)), sorted(self.T.fdate.unique()), baseline=False)
        act = set(zip(pr.fdate, pr.symbol))
        S = self.S["main"]
        a = S[S.T_active == 1]
        self.assertTrue(all(p in act for p in zip(a.fdate, a.symbol)))           # active rows = an active core spell that month
        self.assertEqual(len(a), len(act))
        first = pr.groupby("symbol").fdate.min()
        self.assertTrue((S.fdate.values >= S.symbol.map(first).values).all())      # no row before the first entry
        n = pr[pr.theme == "memory"].groupby("fdate").size()
        mem = self.T[(self.T.theme == "memory") & (self.T.fdate >= tp.FTS_START)].set_index("fdate").n_members
        np.testing.assert_allclose(mem.values, n.reindex(mem.index).fillna(0).values)   # theme size = active spells
        th = self.T[self.T.level == "theme"]
        self.assertTrue((th[th.fdate >= tp.FTS_START].baseline == 0).all() and (th[th.fdate < tp.FTS_START].baseline == 1).all())

    def test_coverage_in_core_union_and_no_has_data_shortcut(self):
        """Brief check: T_comp exists for >= 95% of the walk-forward member-months, for R1 and non-R1 names alike."""
        isr = self.panel.symbol.isin(self.r1).to_numpy()
        for k in ("main", "nocust", "ew"):
            c = tp.coverage(self.panel, self.S[k])
            self.assertGreaterEqual(c.mean(), 0.95, k)
            self.assertGreaterEqual(min(c[isr].mean(), c[~isr].mean()), 0.95, k)
            self.assertLess(abs(c[isr].mean() - c[~isr].mean()), 0.05, k)
        if os.path.exists(lt.OUT_S):                                               # documents the old leak: T only for today's R1 list
            c = tp.coverage(self.panel, pd.read_parquet(lt.OUT_S, columns=["fdate", "symbol", "T_comp"]))
            self.assertLess(c[~isr].mean(), 0.05)
            self.assertGreater(c[isr].mean(), 0.9)

    def test_cycle_file_covers_cycle_universes(self):
        tu = pd.read_parquet(tp.SRC["TU"])
        for th in ("5g_2019", "ev_2019", "solar_2019"):
            panel = tp.union_panel(tu[tu.theme == th])
            self.assertGreaterEqual(tp.coverage(panel, self.S["cycles"]).mean(), 0.95, th)
            self.assertGreaterEqual(tp.coverage(panel, self.S["cycles_nocust"]).mean(), 0.95, th)

    def test_strict_is_main_without_gap_rows(self):
        m, s = self.S["main"], self.S["strict"]
        pd.testing.assert_frame_equal(m[m.T_active == 1].reset_index(drop=True), s.reset_index(drop=True))
        self.assertGreater(int((m.T_active == 0).sum()), 0)

    def test_harness_override_keeps_the_default(self):
        src = open(os.path.join(ROOT, "code", "wf_theme.py")).read()
        self.assertIn('T_FILE = os.environ.get("T_FILE", "layer_T_symbol.parquet")', src)
        self.assertIn('os.environ.get("PRED_DIR", os.path.join(ROOT, "validation", "theme_preds"))', src)


if __name__ == "__main__":
    unittest.main()
