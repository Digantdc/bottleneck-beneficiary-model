"""Unit tests for code/build_booked_demand_us.py (PIT engine, flow de-duplication, 8-K timing). No network.
Run: python3 -m pytest -q tests/test_booked_demand_us.py"""
import importlib.util
import os
import unittest

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("bd", os.path.join(HERE, "..", "code", "build_booked_demand_us.py"))
bd = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bd)


def facts(rows):
    """rows: (start or None, end, val, filed) for sid 0 -> vintage table."""
    df = pd.DataFrame(rows, columns=["start", "end", "val", "filed"])
    df["end"] = pd.to_datetime(df.end)
    df["start"] = pd.to_datetime(df.start)
    df["filed"] = pd.to_datetime(df.filed)
    df["known"] = df.filed + pd.Timedelta(days=1)
    df["sid"] = 0
    df["pk"] = bd.month_key(df.end)
    inst = df.start.isna().values
    dur = np.zeros(len(df), dtype=np.int64)
    if (~inst).any():
        dur[~inst] = bd.dur_months(df.start.values[~inst], df.end.values[~inst])
    df["dur"] = dur
    return bd.make_vintages(df)


def grid(dates):
    return bd.Grid(pd.to_datetime(dates), np.zeros(len(dates), dtype=np.int64))


def pk(s):
    return float(bd.month_key(pd.to_datetime([s]))[0])


# capex-style cash-flow item: 10-Qs give YTD only, 10-K gives FY (calendar fiscal year)
CAPEX = [("2021-01-01", "2021-03-31", 8, "2021-05-01"), ("2021-01-01", "2021-06-30", 20, "2021-08-01"),
         ("2021-01-01", "2021-09-30", 33, "2021-11-01"), ("2021-01-01", "2021-12-31", 50, "2022-02-15"),
         ("2022-01-01", "2022-03-31", 10, "2022-05-01"), ("2021-01-01", "2021-03-31", 8, "2022-05-01"),
         ("2022-01-01", "2022-06-30", 25, "2022-08-01"), ("2021-01-01", "2021-06-30", 20, "2022-08-01"),
         ("2022-01-01", "2022-09-30", 45, "2022-11-01"), ("2021-01-01", "2021-09-30", 33, "2022-11-01"),
         ("2022-01-01", "2022-12-31", 70, "2023-02-15"), ("2021-01-01", "2021-12-31", 50, "2023-02-15")]


class TestPeriods(unittest.TestCase):
    def test_month_key_nearest_month_end(self):
        k = bd.month_key(pd.to_datetime(["2024-01-28", "2022-09-01", "2024-02-29", "2023-12-30", "2024-01-02"]))
        self.assertEqual([int(x % 12) + 1 for x in k], [1, 8, 2, 12, 12])

    def test_duration_buckets(self):
        s = pd.to_datetime(["2023-01-30", "2023-01-30", "2023-01-30", "2022-01-01", "2022-01-01"])
        e = pd.to_datetime(["2023-04-30", "2024-01-28", "2023-10-29", "2022-04-30", "2022-12-31"])
        self.assertEqual(list(bd.dur_months(s.values, e.values)), [3, 12, 9, -1, 12])


class TestFlows(unittest.TestCase):
    def setUp(self):
        self.V = facts(CAPEX)

    def test_q4_is_fy_minus_9m_only_after_10k(self):
        g = grid(["2023-01-31", "2023-02-15", "2023-02-28"])
        q = bd.quarter(self.V, g, np.full(3, pk("2022-12-31")))
        self.assertTrue(np.isnan(q[0]) and np.isnan(q[1]))      # 10-K filed 02-15 -> known 02-16
        self.assertEqual(q[2], 25.0)                              # 70 - 45

    def test_q2_from_ytd_difference(self):
        g = grid(["2022-08-31"])
        self.assertEqual(bd.quarter(self.V, g, np.array([pk("2022-06-30")]))[0], 15.0)  # 25 - 10

    def test_ttm_from_ytd(self):
        g = grid(["2022-11-30", "2023-02-28"])
        t = bd.ttm(self.V, g, np.array([pk("2022-09-30"), pk("2022-12-31")]))
        self.assertEqual(list(t), [62.0, 70.0])                   # 45 + 50 - 33 ; FY

    def test_latest_and_400_day_carry(self):
        g = grid(["2022-11-30", "2023-02-15", "2023-02-16", "2024-03-20", "2024-03-31"])
        E, _ = bd.latest(self.V, g)
        self.assertEqual(E[0], pk("2022-09-30"))
        self.assertEqual(E[1], pk("2022-09-30"))
        self.assertEqual(E[2], pk("2022-12-31"))
        self.assertEqual(E[3], pk("2022-12-31"))                  # 398 days after first known
        self.assertTrue(np.isnan(E[4]))                           # 409 days -> NaN


class TestInstants(unittest.TestCase):
    def test_restated_comparative_used_only_from_its_filing(self):
        V = facts([(None, "2022-12-31", 100, "2023-02-15"), (None, "2022-12-31", 110, "2023-05-01"),
                    (None, "2023-03-31", 120, "2023-05-01")])
        g = grid(["2023-03-31", "2023-05-31"])
        self.assertEqual(list(bd.look(V, g, np.full(2, pk("2022-12-31")), 0)), [100.0, 110.0])
        E, _ = bd.latest(V, g)
        self.assertEqual(list(E), [pk("2022-12-31"), pk("2023-03-31")])


class TestEvents(unittest.TestCase):
    def test_eff_date_16h_cutoff(self):
        acc = pd.Series(pd.to_datetime(["2024-05-22T20:05:00Z", "2024-05-22T19:59:00Z", "2024-01-10T21:00:00Z", None], utc=True))
        filed = pd.Series(pd.to_datetime(["2024-05-22", "2024-05-22", "2024-01-10", "2024-01-10"]))
        eff = bd.eff_date(acc, filed)
        self.assertEqual([str(x.date()) for x in eff], ["2024-05-23", "2024-05-22", "2024-01-10", "2024-01-11"])

    def test_windows(self):
        ev_sid = np.array([0, 0, 0, 1]); ev_day = np.array([100, 150, 195, 150])
        g_sid = np.array([0, 0, 1, 2]); g_day = np.array([200, 240, 200, 200])
        self.assertEqual(list(bd.window_counts(ev_sid, ev_day, g_sid, g_day, 90)), [2.0, 1.0, 1.0, 0.0])  # (110,200]: 150,195
        ds = bd.days_since(ev_sid, ev_day, g_sid, g_day)
        self.assertEqual(list(ds[:3]), [5.0, 45.0, 50.0])
        self.assertTrue(np.isnan(ds[3]))


@unittest.skipUnless(os.path.exists(bd.SRC["F"]), "local SEC facts parquet not present")
class TestHandCheckRealNames(unittest.TestCase):
    """NVDA FY2024 revenue (published: 7,192 / 13,507 / 18,120 / 22,103; FY 60,922 $m) and MU FY2024 capex YTD chain."""

    def test_nvda_and_mu(self):
        f = bd.load_facts({"NVDA": 0, "MU": 1})
        Vn = bd.concept(f[f.sid == 0], bd.REV_TAGS, "max", False)
        g = bd.Grid(pd.to_datetime(["2024-02-29"] * 5), np.zeros(5, dtype=np.int64))
        q = bd.quarter(Vn, g, np.array([pk(d) for d in ["2023-04-30", "2023-07-30", "2023-10-29", "2024-01-28", "2024-01-28"]]))
        self.assertEqual([round(x / 1e6) for x in q[:4]], [7192, 13507, 18120, 22103])
        self.assertEqual(round(bd.ttm(Vn, g, np.array([pk("2024-01-28")] * 5))[0] / 1e6), 60922)
        Vm = bd.concept(f[f.sid == 1], ["PaymentsToAcquirePropertyPlantAndEquipment"], "first", False)
        g2 = bd.Grid(pd.to_datetime(["2024-10-31"] * 4), np.ones(4, dtype=np.int64))
        qm = bd.quarter(Vm, g2, np.array([pk(d) for d in ["2023-11-30", "2024-02-29", "2024-05-30", "2024-08-29"]]))
        self.assertEqual([round(x / 1e6) for x in qm], [1796, 1384, 2086, 3120])   # 1796; 3180-1796; 5266-3180; 8386-5266


if __name__ == "__main__":
    unittest.main()
