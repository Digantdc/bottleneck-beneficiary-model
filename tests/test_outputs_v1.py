"""tests/test_outputs_v1.py - lane H: the two-layer outputs table (code/build_outputs_v1.py), its rules and the M-024 card.
Run: python3 -m pytest -q tests/test_outputs_v1.py   (offline; synthetic frames + read-only checks of the files on disk)"""
import importlib.util
import json
import re
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("build_outputs_v1", ROOT / "code/build_outputs_v1.py")
B = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(B)
CSV, META, CARD = ROOT / "results/outputs_today_v1.csv", ROOT / "results/outputs_meta_v1.json", ROOT / "MODEL_CARD.json"
DECISION = ROOT / "results/MODEL_DECISION_v1.md"
VALIDATOR = ROOT.parent / "model-risk-platform/pipeline/validate_card.py"
REGISTRY = ROOT.parent / "model-risk-platform/pipeline/models_registry.json"
STATUSES = {"confirmed", "open", "refuted", "conflict", "no data"}


def _nums(text):
    return [float(x) for x in re.findall(r"\d+(?:\.\d+)?", text)]


class TestRules(unittest.TestCase):
    def test_covers_and_members(self):
        active = pd.DataFrame({"symbol": ["A", "A", "B", "C"], "entry_month": ["2020-03", "2026-03", "2025-06", "2026-12"],
                               "exit_month": ["2021-03", None, "2026-09", None]})
        spells = pd.DataFrame({"symbol": ["A", "A", "B", "C"], "market": "US", "pit": True,
                               "theme": ["power", "ai_buildout_core", "memory", "cooling"],
                               "entry_month": ["2026-03", "2026-06", "2025-06", "2026-12"], "exit_month": [None, None, "2026-09", None]})
        mem, mismatch = B.current_members(active, spells, "2026-10")
        self.assertEqual(list(mem.symbol), ["A"])                      # B exited 2026-09, C enters later
        self.assertEqual(mem.member_since.iloc[0], "2026-03")
        self.assertEqual(mem.themes.iloc[0], "ai_buildout_core|power")  # CORE order, not file order
        self.assertEqual(mismatch, [])

    def test_rank_within(self):
        r = B.rank_within(pd.Series([0.1, np.nan, 0.3, 0.1], index=["b", "x", "c", "a"]))
        self.assertEqual(r.to_dict()["c"], 1)
        self.assertEqual((r["a"], r["b"]), (2, 3))                      # tie broken by symbol
        self.assertTrue(pd.isna(r["x"]))

    def test_section_r_parse_and_labels(self):
        sec = B.parse_section_r((ROOT / "research/R1_supply_chain_map.md").read_text())
        self.assertEqual(sorted(sec), list(range(1, 16)))
        self.assertIn("CEG", sec[1]["tickers"])
        self.assertIn("NBIS", sec[14]["tickers"])
        self.assertEqual(sec[15]["tickers"], [])                        # 'not binding' is not a ticker
        tok = lambda s: {t for t in re.findall(r"[a-z0-9]+", s.lower()) if len(t) >= 3}
        for cid, short in B.CONSTRAINT_SHORT.items():
            self.assertTrue(tok(short) & tok(sec[cid]["label"]), f"#{cid} short label drifted from section R")

    def test_segment_map_covers_r1(self):
        segs = set(pd.read_csv(ROOT / "research/R1_beneficiaries.csv").segment.dropna())
        self.assertEqual(sorted(segs - set(B.SEG2CON)), [])
        self.assertTrue(all(v is None or 1 <= v <= 15 for v in B.SEG2CON.values()))

    def test_constraint_for(self):
        named = {"ETN": [1], "EQIX": [1, 7], "PWR": [1, 11]}
        self.assertEqual(B.constraint_for("ETN", "grid-switchgear", named), (1, [1, 3], "named in R1 section R"))
        self.assertEqual(B.constraint_for("EQIX", "dc-reit", named)[0], 7)      # segment row kept when it names the ticker
        self.assertEqual(B.constraint_for("PWR", "grid-epc", named)[0], 11)
        self.assertEqual(B.constraint_for("XX", "cooling", named), (8, [8], "R1 segment map"))
        self.assertEqual(B.constraint_for("XX", "network-switch", named), (None, [], "segment has no section-R constraint"))
        self.assertEqual(B.constraint_for("XX", "", named), (None, [], "not in R1 map"))

    def test_aggregate_status(self):
        self.assertEqual(B.aggregate_status([])[0], "no data")
        self.assertEqual(B.aggregate_status(["no data"])[0], "no data")
        self.assertEqual(B.aggregate_status(["confirmed", "open"])[0], "confirmed")
        self.assertEqual(B.aggregate_status(["confirmed", "open", "open"])[0], "open")
        self.assertEqual(B.aggregate_status(["confirmed", "refuted"])[0], "conflict")
        self.assertEqual(B.aggregate_status(["refuted", "no data"])[0], "refuted")
        s, d = B.aggregate_status(["confirmed", "confirmed", "open"], [True, True, False])
        self.assertEqual((s, d), ("confirmed", "2/3 confirmed, open 1; 2 stale"))

    def test_deals_summary(self):
        r2 = pd.DataFrame({
            "supplier_ticker": ["AAA", "AAA", "AAA", "AAA", "BBB", None],
            "verification": ["VERIFIED-PRIMARY", "VERIFIED-PRESS", "UNVERIFIED", "VERIFIED-PRIMARY", "WRONG", "VERIFIED-PRIMARY"],
            "date_announced": ["2025-01-02", "2026-09", "2025-05-05", "2026-11-01", "2025-01-01", "2025-01-01"],
            "value_usd_m": [1000, np.nan, 500, 900, 100, 50],
            "evidence": ["read | v:firm", "excerpt | v:up-to", "", "read | v:firm", "", ""]})
        d = B.deals_summary(r2, "2026-10-06")
        self.assertEqual(list(d.index), ["AAA"])                         # WRONG, UNVERIFIED, no-ticker rows dropped
        self.assertEqual(int(d.at["AAA", "deals_verified_n"]), 2)        # 2026-11-01 is after as_of
        self.assertEqual(float(d.at["AAA", "deals_value_usd_m"]), 1000.0)
        self.assertEqual(d.at["AAA", "deals_last"], "2026-09-30")        # month-only date counts at month end
        self.assertEqual(d.at["AAA", "deals_kinds"], "firm|up-to")

    def test_mcap_trust_and_fallback(self):
        mc = pd.DataFrame({"fdate": pd.to_datetime(["2026-10-06", "2026-10-06", "2026-06-30", "2026-10-06"]),
                           "symbol": ["OK", "ADR", "OLD", "NONE"], "mcap_pit_usd": [5e9, 9e10, 2e9, 1e9],
                           "confidence": ["high", "low", "high", "low"], "foreign_form": [False, True, False, False],
                           "mcap_flag": ["", "", "", ""]})
        t = B.mcap_table(mc, {"ADR": 9.0, "OLD": 2.5}, ["OK", "ADR", "OLD", "NONE", "MISSING"], "2026-10-06")
        self.assertEqual((t.at["OK", "mcap_b"], t.at["OK", "mcap_src"]), (5.0, "pit"))     # no Cockpit figure: trusted SEC value
        self.assertEqual((t.at["ADR", "mcap_b"], t.at["ADR", "mcap_src"]), (9.0, "tv"))     # low confidence / 6-K filer
        self.assertEqual(t.at["OLD", "mcap_src"], "tv")                                       # > 45 days old
        self.assertTrue(np.isnan(t.at["NONE", "mcap_b"]) and t.at["NONE", "mcap_src"] == "")
        self.assertEqual(t.at["MISSING", "mcap_src"], "")
        # D-023: size orders the list, so the single dated source (the Cockpit's figure) leads even when a trusted SEC value exists
        t = B.mcap_table(mc, {"OK": 6.0, "NONE": 0.0}, ["OK", "NONE"], "2026-10-06")
        self.assertEqual((t.at["OK", "mcap_b"], t.at["OK", "mcap_src"]), (6.0, "tv"))
        self.assertEqual(t.at["NONE", "mcap_src"], "")                                        # a zero figure is not a size

    def test_orders_and_research_side_files(self):
        self.assertEqual(B.DEFAULT_ORDER, "size")
        self.assertEqual(B.ORDERS["size"][0], "mcap_b")
        self.assertEqual(B.out_paths("size"), (B.OUT_CSV, B.OUT_META))
        for o in ("v5", "serving"):                                        # research orders never replace the published list
            csv, meta = B.out_paths(o)
            self.assertNotIn(csv, (B.OUT_CSV, B.OUT_META))
            self.assertNotIn(meta, (B.OUT_CSV, B.OUT_META))
            self.assertIn(o, csv.name)
        with self.assertRaises(SystemExit):
            B.build(order="bogus")

    def test_live_scores_dated_differently_are_not_used(self):
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            pd.DataFrame({"symbol": ["A", "B"], "market": "US", "fdate": "2026-11-30", "s150_raw": [0.1, 0.2]}).to_csv(td / "v5.csv", index=False)
            pd.DataFrame({"symbol": ["A", "B"], "market": "US", "fdate": "2026-10-31", "score": [0.9, 0.1]}).to_csv(td / "live.csv", index=False)
            (td / "card.json").write_text(json.dumps({"version": "v9", "outputs": {"source": "live.csv"}}))
            base, live, info = B.m001_scores({"m001": td / "v5.csv", "m001_card": td / "card.json"})
            self.assertIsNone(live)
            self.assertTrue(info["live"]["status"].startswith("not used"))
            self.assertEqual(info["v5"]["as_of"], "2026-11-30")
            pd.DataFrame({"symbol": ["A", "B"], "market": "US", "fdate": "2026-11-30", "score": [0.9, 0.1]}).to_csv(td / "live.csv", index=False)
            base, live, info = B.m001_scores({"m001": td / "v5.csv", "m001_card": td / "card.json"})
            self.assertEqual((info["live"]["status"], info["live"]["version"]), ("ok", "v9"))
            self.assertEqual(list(live.index), ["A", "B"])
            base, live, info = B.m001_scores({"m001": td / "v5.csv", "m001_card": td / "missing.json"})
            self.assertIsNone(live)
            self.assertTrue(info["live"]["status"].startswith("not read"))

    def test_rpo_flag_is_top_decile_of_floored(self):
        syms = [f"S{i:02d}" for i in range(30)]
        bd = pd.DataFrame({"fdate": pd.Timestamp("2026-10-06"), "symbol": syms + ["OUT"],
                           "rpo": 1.0, "rpo_accel": list(np.arange(30) / 100.0) + [9.9]})
        t, info = B.rpo_table(bd, set(syms), "2026-10-06")
        self.assertAlmostEqual(info["top_decile_threshold"], float(np.quantile(np.arange(30) / 100.0, 0.9)), places=6)
        self.assertEqual(int((t.rpo_accel_flag == True).sum()), 4)       # noqa: E712  S27-S29 and OUT (above the threshold)
        self.assertEqual(info["decile_pool"], 30)

    def test_thesis_format(self):
        row = {"themes": "ai_buildout_core|power", "member_since": "2024-03", "constraint_id": 7, "constraint": "#7 powered DC shells",
               "constraint_status": "confirmed", "_status_short": "1/1", "segment_r1": "miner-pivot", "rpo_tag": False, "rpo_accel": np.nan,
               "rpo_accel_flag": pd.NA, "deals_verified_n": 2, "deals_value_to_mcap": 1.6521, "deals_value_usd_m": 12200.0,
               "contract_event_recent": 166, "rank_in_universe": 48, "floored": True, "mcap_b": 12.34,
               "rank_moonshot_v5": 12, "rank_moonshot_live": 300}
        t = B.thesis_for(row, 376)
        self.assertEqual(t, "AI core + DC power (member since 2024-03); constraint #7 powered DC shells: confirmed 1/1; "
                            "booked demand: no backlog tag; deals: 2 verified, 1.65x mcap; contract 8-K 166d ago; "
                            "size rank 48 of 376 (mcap $12B); Moonshot ranks (context, unproven in this group): older 12, live 300")
        self.assertIn("older-Moonshot rank 48 of 376; Moonshot ranks", B.thesis_for(row, 376, "v5"))   # research order: no size text
        row.update(constraint_id=pd.NA, segment_r1="", deals_verified_n=0, rpo_tag=True, rpo_accel=-3.27, contract_event_recent=900,
                   rank_in_universe=pd.NA, floored=False, mcap_b=np.nan, rank_moonshot_v5=pd.NA, rank_moonshot_live=pd.NA)
        t = B.thesis_for(row, 376)
        self.assertIn("constraint none (not in R1 map): no data", t)
        self.assertIn("RPO accel <-100 pp", t)
        self.assertIn("deals: none verified", t)
        self.assertNotIn("contract 8-K", t)                              # older than 365 days
        self.assertTrue(t.endswith("size rank n/a (no market cap); Moonshot ranks (context, unproven in this group): older n/a, live n/a"))
        self.assertEqual([B._fmt_cap(x) for x in (5144.39, 884.4, 9.87, 0.42, 0.05)], ["$5.14T", "$884B", "$9.9B", "$0.4B", "$50M"])


@unittest.skipUnless(CSV.exists() and META.exists(), "run code/build_outputs_v1.py first")
class TestOutputsOnDisk(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = pd.read_csv(CSV, keep_default_na=True)
        cls.meta = json.loads(META.read_text())

    def test_columns_and_one_row_per_member(self):
        self.assertEqual(list(self.df.columns), B.COLUMNS)
        active = pd.read_parquet(ROOT / "data/theme_universe_core_union_active.parquet")
        now = set(B.covers(active, self.meta["as_of"][:7]).symbol)
        self.assertEqual(set(self.df.symbol), now)
        self.assertFalse(self.df.symbol.duplicated().any())
        self.assertTrue(self.df.in_universe.all())
        self.assertTrue((self.df.market == "US").all())
        self.assertEqual(self.meta["universe"]["members"], len(self.df))
        self.assertEqual(self.meta["universe"]["theme_spell_mismatch"], [])

    def test_rank_is_size_order(self):
        # D-023: company size, largest first; the file's own mcap_b (rounded before ranking) reproduces the order, ties by symbol
        r = self.meta["ranking"]
        self.assertEqual((r["order"], r["column"], r["rank_column"]), ("size", "mcap_b", "rank_in_universe"))
        s = self.df[self.df.mcap_b.notna()].sort_values(["mcap_b", "symbol"], ascending=[False, True])
        self.assertEqual(list(s.rank_in_universe.astype(int)), list(range(1, len(s) + 1)))
        self.assertTrue(self.df.loc[self.df.mcap_b.isna(), "rank_in_universe"].isna().all())
        self.assertEqual(list(self.df.symbol[: len(s)]), list(s.symbol))              # the file itself is in that order
        self.assertEqual(self.meta["universe"]["ranked"], len(s))
        self.assertEqual(r["cap_date"], self.meta["as_of"])
        self.assertEqual(sum(r["cap_sources"].values()), len(self.df))
        self.assertTrue(set(self.df.mcap_src.fillna("")) <= {"tv", "pit", ""})

    def test_context_ranks_are_not_the_order(self):
        r = self.meta["ranking"]["context_ranks"]
        for rk, sc in (("rank_moonshot_v5", "score_moonshot_v5"), ("rank_moonshot_live", "score_moonshot_live")):
            exp = B.rank_within(self.df.set_index("symbol")[sc])
            got = self.df.set_index("symbol")[rk].astype("Int64")
            self.assertTrue(exp.reindex(got.index).equals(got), rk)                 # 1 = highest score, ties by symbol
            self.assertEqual(r[rk]["ranked_in_universe"], int(got.notna().sum()))
            self.assertEqual(r[rk]["score_column"], sc)
        self.assertEqual(r["rank_moonshot_v5"]["status"], "ok")
        if r["rank_moonshot_live"]["status"] == "ok":
            self.assertEqual(r["rank_moonshot_live"]["as_of"], self.meta["as_of"])
        else:
            self.assertTrue(self.df.rank_moonshot_live.isna().all())
        self.assertEqual(self.meta["ranking"]["context_note"], B.CONTEXT_TIP)
        ev = self.meta["ranking"]["order_test"]
        if ev:
            self.assertEqual((ev["cohorts"], ev["verdict"]), (116, "NO PROVEN ORDER"))

    def test_screen_and_floor(self):
        self.assertTrue((self.df.in_universe_floored == (self.df.in_universe & self.df.floored)).all())
        self.assertTrue((self.df.loc[self.df.floored, "dvol_m"] >= B.FLOOR_DVOL_M).all())
        self.assertTrue(self.df.loc[self.df.floored, "mcap_b"].notna().all())          # every screened name has its order value

    def test_judgment_columns(self):
        self.assertTrue(set(self.df.constraint_status) <= STATUSES)
        mapped = self.df.constraint_id.notna()
        self.assertTrue(self.df.loc[mapped, "constraint"].str.match(r"^#\d+ ").all())
        self.assertTrue((self.df.loc[~mapped, "constraint_status"] == "no data").all())
        self.assertTrue((self.df.deals_verified_n >= 0).all())
        has_ratio = self.df.deals_value_to_mcap.notna()
        self.assertTrue((self.df.loc[has_ratio, "deals_verified_n"] > 0).all())
        flag = self.df.rpo_accel_flag.dropna().astype(str)
        self.assertTrue(set(flag) <= {"True", "False"})
        self.assertTrue(self.df.loc[self.df.rpo_accel_flag.notna(), "rpo_accel"].notna().all())

    def test_thesis(self):
        th = self.df.thesis
        self.assertTrue(th.str.len().gt(0).all())
        self.assertTrue(th.str.contains(r"; constraint .+: ").all())
        self.assertTrue(th.str.contains("booked demand: ").all() and th.str.contains("; deals: ").all())
        ranked = self.df.rank_in_universe.notna()
        n = int(ranked.sum())
        exp = self.df.loc[ranked].apply(lambda r: f"size rank {int(r.rank_in_universe)} of {n} (mcap ", axis=1)
        self.assertTrue(all(e in t for e, t in zip(exp, th[ranked])))
        self.assertTrue(th[~ranked].str.contains("size rank n/a (no market cap)", regex=False).all())
        self.assertTrue(th.str.contains("; Moonshot ranks (context, unproven in this group): older ", regex=False).all())

    def test_meta_sources_dated_and_relative(self):
        self.assertRegex(self.meta["as_of"], r"^\d{4}-\d{2}-\d{2}$")
        for s in self.meta["sources"]:
            self.assertFalse(str(s["path"]).startswith("/"), s["path"])  # no local absolute paths
            self.assertTrue(s.get("file_date"), s["name"])
        self.assertEqual(self.meta["counts"]["deals_verified_names"], int((self.df.deals_verified_n > 0).sum()))


@unittest.skipUnless(CARD.exists(), "MODEL_CARD.json not written yet")
class TestCard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.card = json.loads(CARD.read_text())

    def test_validator_no_errors(self):
        if not VALIDATOR.exists():
            self.skipTest("model-risk-platform checkout not beside this repo")
        spec = importlib.util.spec_from_file_location("validate_card_h", VALIDATOR)
        V = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(V)
        policy = json.loads((VALIDATOR.parent / "policy.json").read_text())
        _, issues = V.load_and_validate(str(CARD), policy)
        self.assertEqual([i for i in issues if i["severity"] == "error"], [])

    def test_identity_and_outputs_block(self):
        c, o = self.card, self.card["outputs"]
        self.assertEqual((c["id"], c["name"]), ("M-024", "Bottleneck Beneficiaries (AI build-out)"))
        self.assertEqual((c["classification"]["class"], c["classification"]["subtype"]), ("model", "rule"))
        self.assertIn("shadow", c["status"].lower())
        self.assertIn("pending", c["validation"]["rating"].lower())
        self.assertEqual((o["source"], o["ranking_column"], o["thesis_column"]), ("results/outputs_today_v1.csv", "mcap_b", "thesis"))
        self.assertEqual(o["stamp"], {"files": ["results/outputs_meta_v1.json"], "key": "as_of"})
        if CSV.exists():
            cols = set(pd.read_csv(CSV, nrows=1).columns)
            self.assertTrue({o["ranking_column"], o["screen_column"], o["thesis_column"]} <= cols)
            self.assertTrue({c["key"] for c in o["columns"] if c["key"] != "rank"} <= cols)

    def test_order_and_context_columns(self):
        # D-023: the Hub column that orders the list says so; both Moonshot ranks are grey context columns with the tooltip
        o = self.card["outputs"]
        self.assertEqual(o["ranking_column"], "mcap_b")                               # the Hub sorts on it, descending
        order = [c for c in o["columns"] if c.get("order")]
        self.assertEqual([(c["key"], c["order"]) for c in order], [("mcap_b", "company size")])
        ctx = [c["key"] for c in o["columns"] if c.get("context")]
        self.assertEqual(ctx, B.CONTEXT_RANK_COLS)
        for block in ("columns", "full_columns"):
            for c in o[block]:
                if c.get("context"):
                    self.assertEqual(c.get("tip"), B.CONTEXT_TIP, f"{block}:{c['key']}")
                    self.assertIn("(context)", c["label"])
        self.assertNotIn("score", {c["key"] for c in o["columns"]})                  # no Moonshot score shown as the order
        self.assertEqual(self.card["monitoring"]["context"], ["score_moonshot_v5", "score_moonshot_live"])
        self.assertIn("mcap_b", self.card["monitoring"]["inputs"])
        self.assertTrue(any(v["v"] == self.card["version"] and "D-023" in v["summary"] for v in self.card["versions"]))

    def test_judgment_labels_and_no_other_rank(self):
        o = self.card["outputs"]
        for block in ("columns", "full_columns"):
            for col in o[block]:
                if col["key"] in B.JUDGMENT_COLS:
                    self.assertIn("JUDGMENT", col["label"], f"{block}:{col['key']}")
                elif col["key"] in B.CONTEXT_RANK_COLS:                                 # D-023: ranks allowed only as context
                    self.assertIn("context", col["label"].lower(), f"{block}:{col['key']}")
                elif col["key"] not in ("rank", "rank_in_universe"):
                    self.assertNotIn("rank", col["label"].lower(), f"{block}:{col['key']} reads as a rank")
        self.assertEqual({c["key"] for c in o["full_columns"]}, set(B.COLUMNS))

    def test_summary_numbers_come_from_the_decision_document(self):
        doc = set(_nums(DECISION.read_text()))
        s = self.card["summary"]
        texts = [s[k] for k in ("problem", "method", "inputs", "output", "method_name", "inputs_short", "output_short", "horizon", "universe")]
        texts += s["features"] + s["used_for"] + [x for pair in s["perf"] for x in pair]
        ev = self.card["development"]["summary"]["evidence"]
        texts += [e[k] for e in ev for k in ("label", "value", "vs")]
        bad = sorted({n for t in texts for n in _nums(t) if n not in doc})
        self.assertEqual(bad, [], f"numbers not in results/MODEL_DECISION_v1.md: {bad}")
        for r in self.card["development"]["performance"]["standard"]:
            for v in [r["value"]] + list(r["ci"] or []):
                if v is not None:
                    self.assertTrue(v in doc or (r["unit"] == "%" and round(v / 100, 4) in doc), (r["key"], v))

    def test_registered_once(self):
        if not REGISTRY.exists():
            self.skipTest("model-risk-platform checkout not beside this repo")
        reg = json.loads(REGISTRY.read_text())
        rows = [m for m in reg["models"] if m["id"] == "M-024"]
        self.assertEqual(rows, [{"id": "M-024", "path": "bottleneck-beneficiary-model", "github": None, "card": "MODEL_CARD.json"}])


if __name__ == "__main__":
    unittest.main()
