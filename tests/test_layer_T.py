"""Tests for lane D-T: code/build_layer_T_us.py (aggregation, composite, symbol map, PIT) and
code/update_tightness_indicators.py (CSV validation, threshold grammar, PIT scoreboard). No network.
Run: python3 -m pytest -q tests/test_layer_T.py"""
import datetime as dt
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


lt = _load("lt", "code/build_layer_T_us.py")
ti = _load("ti", "code/update_tightness_indicators.py")
bd = lt.bd
D = pd.Timestamp


def member_rows(fd, sym, **kw):
    cols = ["rq0", "rq12", "rq3", "rq15", "rt0", "rt12", "gq0", "gq12", "age_rev", "i0", "i12", "ct0", "ct12", "p0", "p12",
            "c0", "rcx", "cy0", "cy12", "cy3", "cy15", "cy_back_q"]
    r = {c: np.nan for c in cols}
    r.update(kw)
    r.update(fdate=D(fd), symbol=sym)
    return r


def facts(rows, sid=0):
    """rows: (start or None, end, val, filed) -> vintage table (same construction as tests/test_booked_demand_us.py)."""
    df = pd.DataFrame(rows, columns=["start", "end", "val", "filed"])
    df["end"], df["start"], df["filed"] = pd.to_datetime(df.end), pd.to_datetime(df.start), pd.to_datetime(df.filed)
    df["known"] = df.filed + pd.Timedelta(days=1)
    df["sid"] = sid
    df["pk"] = bd.month_key(df.end)
    inst = df.start.isna().values
    dur = np.zeros(len(df), dtype=np.int64)
    if (~inst).any():
        dur[~inst] = bd.dur_months(df.start.values[~inst], df.end.values[~inst])
    df["dur"] = dur
    return bd.make_vintages(df)


class TestExpandingPct(unittest.TestCase):
    def test_min_prior_and_ties(self):
        x = np.arange(1, 13, dtype=float)
        p = lt.expanding_pct(x, 8)
        self.assertTrue(np.isnan(p[:8]).all())
        self.assertEqual(p[8], 1.0)                      # 9 beats all 8 prior values
        y = np.array([1, 2, 3, 4, 5, 6, 7, 8, 4.0])
        self.assertAlmostEqual(lt.expanding_pct(y, 8)[8], (3 + 0.5) / 8)   # 3 below, one tie

    def test_nan_skipped_and_no_lookahead(self):
        x = np.array([np.nan, 1, 2, np.nan, 3, 4, 5, 6, 7, 8, 0.5, 9])
        p = lt.expanding_pct(x, 8)
        self.assertTrue(np.isnan(p[:10]).all())          # only 8 finite values precede index 10
        self.assertEqual(p[10], 0.0)
        x2 = x.copy()
        x2[11] = -100.0                                  # changing the future leaves the past unchanged
        np.testing.assert_array_equal(lt.expanding_pct(x2, 8)[:11], p[:11])


class TestAggregate(unittest.TestCase):
    def test_matched_sum_sum(self):
        fd = "2020-06-30"
        M = pd.DataFrame([
            member_rows(fd, "A", rq0=120, rq12=100, rq3=110, rq15=100, rt0=440, rt12=400, gq0=60, gq12=40,
                        i0=50, i12=60, ct0=365, ct12=365, p0=300, p12=200, c0=40, rcx=400, cy0=40, cy12=20, cy3=30,
                        cy15=20, cy_back_q=0, age_rev=60),
            member_rows(fd, "B", rq0=50, rq12=np.nan, rt0=200, gq0=10, c0=10, rcx=100, cy0=10, cy12=10,
                        cy_back_q=1, age_rev=90),
        ])
        o = lt.aggregate(M, [D(fd)]).iloc[0]
        self.assertEqual(o.n_rev, 1)                     # B has no year-ago quarter: excluded from growth
        self.assertAlmostEqual(o.rev_yoy, 0.2)
        self.assertAlmostEqual(o.rev_accel, 0.2 - 0.1)
        self.assertAlmostEqual(o.gm, (60 + 10) / (120 + 50))         # level uses every member with a margin
        self.assertAlmostEqual(o.gm_chg, 0.5 - 0.4)                  # change only on matched members
        self.assertAlmostEqual(o.inv_days, 50.0)
        self.assertAlmostEqual(o.inv_days_chg, 50.0 - 60.0)
        self.assertAlmostEqual(o.rpo_yoy, 0.5)
        self.assertAlmostEqual(o.capex_to_rev, 50 / 500)
        self.assertAlmostEqual(o.own_capex_ttm, 50)
        self.assertAlmostEqual(o.own_capex_yoy, (40 + 10) / (20 + 10) - 1)
        self.assertAlmostEqual(o.own_capex_accel, 40 / 20 - 30 / 20)  # B lacks the accel legs
        self.assertAlmostEqual(o.capex_back_q, 0.5)
        self.assertAlmostEqual(o.top_share, 440 / 640)
        self.assertTrue(np.isnan(o.rev_disp))           # fewer than 3 members

    def test_gross_margin_guard_and_empty(self):
        fd = "2021-03-31"
        M = pd.DataFrame([member_rows(fd, "A", rq0=10, rq12=8, gq0=-30, gq12=2),   # -300% margin: tagging error
                          member_rows(fd, "B", rq0=100, rq12=80, gq0=40, gq12=30)])
        o = lt.aggregate(M, [D(fd)]).iloc[0]
        self.assertAlmostEqual(o.gm, 0.4)
        self.assertEqual(o.n_gm, 1)
        e = lt.aggregate(M.iloc[0:0], [D(fd)])
        self.assertEqual(list(e.columns), lt.AGG_COLS)
        self.assertEqual(e.n_rev.iloc[0], 0)


class TestComposite(unittest.TestCase):
    def test_component_rules(self):
        n = 12
        o = pd.DataFrame({"fdate": pd.date_range("2015-01-31", periods=n, freq="ME"),
                          "rev_accel": np.nan, "gm_chg": np.nan, "inv_days_chg": np.nan,
                          "cust_capex_accel": np.arange(n, dtype=float)})
        c = lt.add_composite(o.copy(), 8)
        self.assertTrue(c.tight_comp.isna().all())       # customer capex alone is not a segment composite
        o["rev_accel"] = np.arange(n, dtype=float)[::-1]
        o["inv_days_chg"] = np.arange(n, dtype=float)    # rising inventory days = looser
        c = lt.add_composite(o.copy(), 8)
        self.assertTrue(c.tight_comp.iloc[:8].isna().all())
        self.assertAlmostEqual(c.pct_inv_decline.iloc[8], 0.0)
        self.assertAlmostEqual(c.pct_rev_accel.iloc[8], 0.0)
        self.assertAlmostEqual(c.pct_cust_capex_accel.iloc[8], 1.0)
        self.assertAlmostEqual(c.tight_comp.iloc[8], 1.0 / 3)
        self.assertEqual(c.tight_ncomp.iloc[8], 3)


class TestSymbolMap(unittest.TestCase):
    def test_max_composite_and_fallback(self):
        fds = pd.to_datetime(["2020-01-31", "2020-02-28"])
        T = pd.DataFrame({"fdate": list(fds) * 2, "theme": ["s1", "s1", "s2", "s2"], "level": "segment",
                          "tight_comp": [0.2, np.nan, 0.7, np.nan], "rev_yoy": [0.1, 0.2, 0.3, 0.4]})
        mem = pd.DataFrame({"ticker": ["X", "X", "Y"], "segment": ["s1", "s2", "s1"]})
        S = lt.symbol_map(T, mem, fds, ["tight_comp", "rev_yoy"]).set_index(["symbol", "fdate"])
        self.assertEqual(S.loc[("X", fds[0]), "T_segment"], "s2")            # the larger composite wins
        self.assertAlmostEqual(S.loc[("X", fds[0]), "rev_yoy"], 0.3)
        self.assertEqual(S.loc[("X", fds[1]), "T_segment"], "s1")            # all NaN -> first segment in CSV order
        self.assertEqual(S.loc[("X", fds[1]), "T_n_segments"], 2)
        self.assertEqual(S.loc[("Y", fds[0]), "T_segment"], "s1")
        self.assertEqual(len(S), 4)


class TestMemberPanelCapexFallback(unittest.TestCase):
    def test_previous_pair_used_when_latest_pair_missing(self):
        cap = facts([("2014-01-01", "2014-12-31", 100.0, "2015-02-01"),
                     ("2015-01-01", "2015-12-31", 150.0, "2016-02-01"),
                     ("2016-01-01", "2016-03-31", 40.0, "2016-04-28"),
                     ("2015-01-01", "2015-03-31", 30.0, "2016-04-28")])   # no Q1-2014: TTM at 2015-03 is unknowable
        empty = cap.iloc[0:0]
        V = {"rev": empty, "gp": empty, "cost": empty, "inv": empty, "rpo": empty, "capex": cap}
        P = lt.member_panel(V, pd.to_datetime(["2016-03-31", "2016-05-31"]), ["Z"])
        before, after = P.iloc[0], P.iloc[1]
        self.assertAlmostEqual(before.c0, 150.0)                     # FY2015 is the latest period on 2016-03-31
        self.assertEqual((before.cy0, before.cy12, before.cy_back_q), (150.0, 100.0, 0.0))
        self.assertAlmostEqual(after.c0, 40 + 150 - 30)              # TTM to 2016-03 once the Q1 10-Q is known
        self.assertEqual((after.cy0, after.cy12, after.cy_back_q), (150.0, 100.0, 1.0))


GM_FACTS = os.path.join(lt.GM, "data", "sec_facts_wide.parquet")
OUT_T, OUT_S = lt.OUT_T, lt.OUT_S


@unittest.skipUnless(os.path.exists(GM_FACTS), "growth-model facts not available")
class TestPointInTimeOnRealFacts(unittest.TestCase):
    def test_truncated_facts_reproduce_the_past(self):
        us, cb = lt.load_members()
        us = us[us.segment.str.startswith(("memory", "storage"))]
        fdates = pd.date_range("2016-01-31", "2020-12-31", freq="BME")
        syms = sorted(set(us.ticker) | set(lt.HYPERSCALERS) | set(cb))
        f = lt.load_facts_T({s: i for i, s in enumerate(syms)})
        cut = D("2019-06-30")
        T1, _, _ = lt.compute_layer(f, us, cb, fdates)
        T2, _, _ = lt.compute_layer(f[f.filed < cut], us, cb, fdates)
        a = T1[T1.fdate <= cut].set_index(["theme", "fdate"]).sort_index()
        b = T2[T2.fdate <= cut].set_index(["theme", "fdate"]).sort_index()
        num = [c for c in a.columns if c != "level"]
        self.assertGreater(a.tight_comp.notna().sum(), 50)
        pd.testing.assert_frame_equal(a[num], b[num])
        later = T1[T1.fdate > cut].set_index(["theme", "fdate"]).sort_index()
        later2 = T2[T2.fdate > cut].set_index(["theme", "fdate"]).sort_index()
        self.assertFalse(later.rev_yoy.equals(later2.rev_yoy))   # the truncation does bite after the cut


@unittest.skipUnless(os.path.exists(OUT_T) and os.path.exists(OUT_S), "run code/build_layer_T_us.py first")
class TestOutputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.T = pd.read_parquet(OUT_T)
        cls.S = pd.read_parquet(OUT_S)
        cls.us, _ = lt.load_members()

    def test_keys_and_coverage(self):
        T, S, us = self.T, self.S, self.us
        self.assertFalse(T.duplicated(["fdate", "theme"]).any())
        self.assertFalse(S.duplicated(["fdate", "symbol"]).any())
        fd = set(T.fdate.unique())
        self.assertEqual(fd, set(S.fdate.unique()))
        seg = T[T.level == "segment"]
        self.assertEqual(set(seg.theme), set(us.segment))
        self.assertTrue((seg.groupby("theme").fdate.nunique() == len(fd)).all())
        self.assertEqual(set(S.symbol), set(us.ticker))
        self.assertEqual(len(S), len(fd) * us.ticker.nunique())
        self.assertTrue({"cust:hyperscaler", "cust:compute_buyer", "grp:memory"} <= set(T.theme))

    def test_symbol_file_joins_cleanly(self):
        S = self.S
        bad = [c for c in S.columns if c not in ("fdate", "symbol") and not c.startswith("T_")]
        self.assertEqual(bad, [])                        # nothing collides with wf_theme.py's panel columns
        ok = S.T_comp.dropna()
        self.assertTrue(((ok >= 0) & (ok <= 1)).all())
        seg = self.T[self.T.level == "segment"].set_index(["theme", "fdate"]).tight_comp
        got = S.dropna(subset=["T_comp"]).set_index(["T_segment", "fdate"]).T_comp
        np.testing.assert_allclose(got.values, seg.reindex(got.index).values)

    def test_memory_cycles_visible(self):
        m = self.T[self.T.theme == "grp:memory"].set_index("fdate").tight_comp
        y = m.groupby(m.index.year).mean()
        self.assertGreater(y[2017], y[2019])             # 2017-18 up-cycle vs 2019 bust
        self.assertGreater(y[2024], y[2023])             # 2024-26 up-cycle vs 2023 bust
        h = self.T[self.T.theme == "cust:hyperscaler"].set_index("fdate").own_capex_yoy
        self.assertGreater(h.loc["2025-06":].min(), 0.3)


class TestIndicators(unittest.TestCase):
    def test_real_csv_validates(self):
        df = ti.load()
        err, _ = ti.validate(df, today=dt.date(2026, 10, 8))
        self.assertEqual(err, [])
        self.assertEqual(list(df.columns[:10]), ti.SPEC_COLS)
        self.assertGreaterEqual(df.r1_constraint.nunique(), 12)

    def test_rule_grammar(self):
        self.assertEqual(ti.parse_rule(">=125"), ("cmp", False, ">=", 125.0))
        self.assertEqual(ti.parse_rule("2x<=0"), ("cmp", True, "<=", 0.0))
        self.assertEqual(ti.parse_rule("=lapsed"), ("cmp", False, "=", "lapsed"))
        self.assertEqual(ti.parse_rule("2x_nonrising"), ("trend", True, "nonrising"))
        self.assertIsNone(ti.parse_rule(""))
        with self.assertRaises(ValueError):
            ti.parse_rule("about 5")
        self.assertTrue(ti.eval_rule(ti.parse_rule("2x<=0"), ["3", "-1", "0"]))
        self.assertFalse(ti.eval_rule(ti.parse_rule("2x<=0"), ["-1", "2"]))
        self.assertIsNone(ti.eval_rule(ti.parse_rule("2x_nonrising"), ["100", "116"]))
        self.assertTrue(ti.eval_rule(ti.parse_rule("2x_nonrising"), ["116", "116", "110"]))
        self.assertTrue(ti.eval_rule(ti.parse_rule("=Constrained"), ["constrained"]))

    def test_scoreboard_is_point_in_time(self):
        df = ti.load()
        early = ti.status_asof(df, "2026-06-30").set_index("indicator").status
        late = ti.status_asof(df, "2026-08-31").set_index("indicator").status
        self.assertEqual(early["InP laser supply statement"], "refuted")      # only LightCounting was out
        self.assertEqual(late["InP laser supply statement"], "confirmed")     # TrendForce 2026-08-06
        self.assertEqual(early["GEV gas backlog + slot reservations"], "no data")
        self.assertEqual(late["GEV gas backlog + slot reservations"], "open")  # 116 < 125, not two flat prints
        self.assertEqual(late["Vertiv book-to-bill"], "no data")

    def test_validator_catches_errors(self):
        df = ti.load()
        bad = df.copy()
        bad.loc[0, "publication_date"] = "2026-13-01"
        bad.loc[2, "threshold_confirm"] = "<=120"                    # contradicts higher_is_tighter
        bad.loc[5, "segment"] = "not-a-segment"
        bad.loc[7, "publication_date"] = "2030-01-01"
        i = bad.index[bad.indicator == "Seagate exabytes shipped y/y"][0]
        bad.loc[i, "publication_date"] = "2026-06-01"                # actual published before its period ends
        err, _ = ti.validate(bad, today=dt.date(2026, 10, 8))
        text = "\n".join(err)
        for needle in ("not YYYY-MM-DD", "contradicts direction", "not-a-segment", "in the future", "before the period"):
            self.assertIn(needle, text)


if __name__ == "__main__":
    unittest.main()
