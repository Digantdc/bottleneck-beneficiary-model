"""Lane D-N tests: transparent 8-K contract rules, value/term parsing, PIT effective dates, the item-code financing rule,
layer-N window maths, and (when the local cache / outputs exist) golden labels for known filings and output invariants.
No network: real-document tests read data/edgar_8k_text/ and skip when a file is missing.
Run: python3 -m pytest -q tests/test_layer_N.py"""
import gzip
import os
import sys
import unittest

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code"))
import contract_rules_n as R  # noqa: E402
import build_contract_events_us as B  # noqa: E402


def i101(body):
    return "Item 1.01 Entry into a Material Definitive Agreement.\n" + body + "\nItem 9.01 Financial Statements and Exhibits.\n"


class TestText(unittest.TestCase):
    def test_html_to_text(self):
        t = R.html_to_text(b"<html><head><title>x</title></head><body><ix:header>hidden</ix:header>"
                           b"<p>Item&#160;1.01 Entry</p><div style='display:none'>junk</div><p>A &amp; B &#8220;C&#8221;</p></body></html>")
        self.assertIn("Item 1.01 Entry", t)
        self.assertIn('A & B "C"', t)
        self.assertNotIn("hidden", t)
        self.assertNotIn("junk", t)

    def test_cross_reference_is_not_a_heading(self):
        t = ("Item 1.01 Entry into a Material Definitive Agreement.\nThe information provided under\nItem 3.02 of this Current Report "
             "is incorporated by reference.\nItem 3.02 Unregistered Sales of Equity Securities.\nOn March 13, 2025 the Company issued a warrant.\n"
             "Item 9.01 Financial Statements and Exhibits.")
        secs = R.item_sections(t)
        self.assertIn("1.01", secs)
        self.assertIn("incorporated by reference", secs["1.01"])
        self.assertIn("issued a warrant", secs["3.02"])
        sec, where = R.scope_text(t, "i101")
        self.assertIn("issued a warrant", sec)   # the referenced item is pulled into the Item 1.01 scope


class TestRules(unittest.TestCase):
    def test_credit_agreement_excluded(self):
        x = R.classify(i101('On May 1, 2024, Acme Corp. (the "Company") entered into a Credit Agreement (the "Credit Agreement") '
                            'with JPMorgan Chase Bank, N.A., as administrative agent, and the lenders party thereto, providing for a '
                            '$500 million revolving credit facility.'), "i101", "Acme Corp", 2024, "1.01,2.03,9.01")
        self.assertEqual(x["label"], "excluded")
        self.assertEqual(x["excl"], "credit")

    def test_data_center_lease_seller(self):
        x = R.classify(i101('On May 28, 2025, Acme DC-1 LLC, a wholly owned subsidiary of Acme Digital Corp. (the "Company"), entered '
                            'into a datacenter lease (the "Lease") with Bigcloud, Inc. ("Bigcloud") to deliver up to 100 MW of '
                            'critical IT load to host Bigcloud\'s HPC operations at the Company\'s campus. The Lease has an initial '
                            'fifteen (15)-year term. The total contract value for the initial term is expected to be approximately '
                            '$3 billion.'), "i101", "Acme Digital Corp.", 2025, "1.01,9.01")
        self.assertEqual((x["label"], x["cls"], x["direction"]), ("contract", "capacity", "seller"))
        self.assertEqual(x["counterparty"], "Bigcloud, Inc.")
        self.assertEqual(x["value_usd_m"], 3000.0)
        self.assertEqual(x["term_years"], 15.0)
        self.assertEqual(x["confidence"], "high")

    def test_supply_agreement_where_filer_buys_is_procurement(self):
        x = R.classify(i101('On June 1, 2023, Acme Power Inc. (the "Company") entered into a Supply Agreement (the "Supply Agreement") '
                            'with Engineco Ltd. ("Engineco" or "Supplier"), pursuant to which Engineco will supply engines to the Company.'),
                       "i101", "Acme Power Inc.", 2023, "1.01,9.01")
        self.assertEqual(x["label"], "procurement")

    def test_customer_warrant_rule(self):
        x = R.classify(i101('On March 13, 2025, Optico Inc. (the "Company") and Amazon.com, Inc. ("Parent") entered into a Transaction '
                            'Agreement, under which the Company issued to a wholly-owned subsidiary of Parent ("Warrantholder") a warrant '
                            'to purchase up to 7,945,399 shares, with the balance vesting over time based on discretionary purchases by '
                            'or on behalf of Amazon and its affiliates, up to a total of $4 billion.'), "i101", "Optico Inc.", 2025, "1.01,3.02,9.01")
        self.assertEqual((x["label"], x["cls"], x["rule"]), ("contract", "supply", "R1 customer warrant"))
        self.assertEqual(x["value_usd_m"], 4000.0)
        self.assertTrue(x["large"])
        self.assertEqual(x["cp_group"], "hyperscaler")

    def test_atm_distribution_agreement_excluded(self):
        x = R.classify(i101('On February 22, 2019, Utilco Inc. (the "Company") entered into a Distribution Agreement (the "Agreement") '
                            'with J.P. Morgan Securities LLC, as sales agent, under which the Company may sell shares of its common stock.'),
                       "i101", "Utilco Inc.", 2019, "1.01,9.01")
        self.assertEqual(x["label"], "excluded")

    def test_prepaid_advance_ppa_is_not_power(self):
        x = R.classify(i101('On March 27, 2024, Acme Corp. (the "Company") entered into a Prepaid Advance Agreement (the "PPA") with '
                            'YA II PN, Ltd. pursuant to which the investor will advance up to $50 million.'), "i101", "Acme Corp", 2024, "1.01,2.03,3.02")
        self.assertNotEqual(x["cls"], "power")
        self.assertNotEqual(x["label"], "contract")

    def test_settlement_term_sheet_excluded(self):
        x = R.classify(i101('On October 4, 2019, the Company entered into a binding term sheet (the "Term Sheet") with ON pursuant to which '
                            'the parties agreed to end all outstanding legal and administrative disputes.'), "i101", "Power Chips Inc", 2019, "1.01")
        self.assertEqual(x["label"], "excluded")
        self.assertEqual(x["excl"], "settlement")

    def test_press_release_modes(self):
        good = R.classify("Acme Signs 15-Year, 245 MW AI Data Center Lease with Bigcloud. NEW YORK, May 1, 2026 - Acme Corp. (the "
                          "\"Company\") today announced that it has signed a 15-year lease agreement with Bigcloud Inc. for 245 megawatts "
                          "of IT capacity at the Company's River Bend campus, with a total contract value of $7.0 billion.",
                          "pr", "Acme Corp", 2026, "8.01,9.01")
        self.assertEqual((good["label"], good["cls"]), ("contract", "capacity"))
        self.assertEqual(good["term_years"], 15.0)
        deck = R.classify("Investor Presentation May 2026. Acme signed a colocation agreement with a hyperscaler in 2024.",
                          "pr", "Acme Corp", 2026, "7.01,9.01")
        self.assertNotEqual(deck["label"], "contract")
        mna = R.classify("Acme to Acquire Datacenterco. Acme Corp. today announced it has signed a definitive agreement to acquire "
                         "Datacenterco, a colocation provider, for $1.8 billion.", "pr", "Acme Corp", 2026, "8.01,9.01")
        self.assertEqual(mna["label"], "excluded")


class TestParsing(unittest.TestCase):
    def test_value_sum_enumerated(self):
        v, k = R.disclosed_value("The total contract value, for the initial term, (i) for the Building 2 Lease is expected to be approximately "
                                 "$3 billion, and (ii) for the Building 3 Lease is expected to be approximately $4 billion.")
        self.assertEqual((v, k), (7000.0, "sum"))

    def test_value_ignores_capex_and_takes_up_to(self):
        v, k = R.disclosed_value("The total contract value is approximately $9.7 billion through 2031. Cash flow will finance part of the "
                                 "approximately $5.8 billion of GPU related capital expenditure.")
        self.assertEqual(v, 9700.0)
        v, k = R.disclosed_value("OpenAI has committed to pay the Company up to approximately $6.5 billion through May 31, 2031.")
        self.assertEqual((v, k), (6500.0, "up_to"))

    def test_term(self):
        self.assertEqual(R.term_years("Each lease has an initial approximately fifteen (15)-year term."), 15.0)
        self.assertEqual(R.term_years("committed to pay up to approximately $6.5 billion through May 31, 2031.", 2025), 6.0)
        self.assertEqual(R.term_years("entered into a 15-year lease agreement with Fluidstack"), 15.0)
        self.assertIsNone(R.term_years("no duration stated here"))


class TestPIT(unittest.TestCase):
    def test_effective_date(self):
        e = B.eff_date(np.array(["2024-06-04T12:46:53.000Z", "2025-12-17T21:15:22.000Z", None], dtype=object),
                       np.array(["2024-06-04", "2025-12-17", "2025-01-02"], dtype="datetime64[ns]"))
        e = pd.to_datetime(e)
        self.assertEqual(str(e[0].date()), "2024-06-04")   # 08:46 ET -> same day
        self.assertEqual(str(e[1].date()), "2025-12-18")   # 16:15 ET -> next day
        self.assertEqual(str(e[2].date()), "2025-01-03")   # no time -> filed + 1 day

    def test_item_code_financing_rule(self):
        self.assertTrue(B.pure_financing("1.01,2.03,9.01"))
        self.assertFalse(B.pure_financing("1.01,2.03,3.02,9.01"))    # warrant deals stay in the fetched set
        self.assertFalse(B.pure_financing("1.01,2.03,7.01,9.01"))
        self.assertFalse(B.pure_financing("1.01,9.01"))

    def test_symbol_features_windows_and_coverage(self):
        day = lambda s: (pd.Timestamp(s) - B.EPOCH).days  # noqa: E731
        st = day("2018-01-01")
        ed = np.array([day("2019-03-10"), day("2019-11-01")])
        val = np.array([500.0, np.nan])
        lg = np.array([False, True])
        grid = [day(x) for x in ("2018-06-29", "2019-03-29", "2019-11-29", "2020-12-31")]
        covered = np.array([True, True, True, True])
        mcap = np.array([1e9, 1e9, 2e9, np.nan])
        f = B.symbol_features(ed, val, lg, np.array(grid), st, covered, mcap)
        self.assertTrue(np.isnan(f["N_n_contract_365"][0]))          # window starts before coverage -> unknown
        self.assertEqual(f["N_n_contract_90"][1], 1.0)
        self.assertEqual(f["N_n_contract_365"][2], 2.0)
        self.assertEqual(f["N_n_contract_90"][2], 1.0)
        self.assertEqual(f["N_large_counterparty_flag"][2], 1.0)
        self.assertAlmostEqual(f["N_contract_value_to_mcap"][2], 500e6 / 2e9)
        self.assertTrue(np.isnan(f["N_contract_value_to_mcap"][3]))  # no valued event in window / no trustworthy mcap
        self.assertEqual(f["N_n_contract_365"][3], 0.0)
        self.assertEqual(f["N_days_since_contract"][1], day("2019-03-29") - day("2019-03-10"))
        self.assertTrue(np.isnan(f["N_days_since_contract"][0]))     # nothing seen since coverage start


GOLDEN = [  # (cik, accession, document, mode, filed year, items, expected label, expected class)
    (1769628, "0001193125-25-216497", "d17274d8k.htm", "i101", 2025, "1.01,9.01", "contract", "capacity"),      # CoreWeave-OpenAI order form
    (1769628, "0001193125-25-227562", "d910811d8k.htm", "i101", 2025, "1.01,2.03,9.01", "excluded", None),     # CoreWeave DDTL credit
    (1878848, "0001140361-25-040072", "ef20058139_8k.htm", "i101", 2025, "1.01,7.01,9.01", "contract", "capacity"),  # IREN-Microsoft
    (1158114, "0001683168-25-001580", "appliedopto_8k.htm", "i101", 2025, "1.01,3.02,9.01", "contract", "supply"),   # AAOI-Amazon warrant
    (1144879, "0001641172-25-013199", "form8-k.htm", "i101", 2025, "1.01,3.02,7.01,8.01,9.01", "contract", "capacity"),  # APLD-CoreWeave
    (1964789, "0001104659-25-122052", "hut-20251217x8k.htm", "pr", 2025, "8.01,9.01", "contract", "capacity"),  # Hut 8-Fluidstack (8.01)
    (1839341, "0001628280-24-026483", "core-20240603.htm", "pr", 2024, "7.01,9.01", "contract", "capacity"),   # Core Scientific-CoreWeave (7.01)
]


class TestGolden(unittest.TestCase):
    def test_known_filings(self):
        n = 0
        for cik, acc, doc, mode, fy, items, lab, cls in GOLDEN:
            p = B.doc_cache(cik, acc, doc)
            if not p.exists():
                continue
            with gzip.open(p, "rb") as fh:
                x = R.classify(R.html_to_text(fh.read()), mode, "", fy, items)
            self.assertEqual(x["label"], lab, f"{acc}: {x['rule']}")
            if cls:
                self.assertEqual(x["cls"], cls, acc)
            n += 1
        if n == 0:
            self.skipTest("local EDGAR cache not present")


class TestOutputs(unittest.TestCase):
    def test_event_file(self):
        if not B.OUT_EV.exists():
            self.skipTest("data/contract_events_us.parquet not built")
        ev = pd.read_parquet(B.OUT_EV)
        for c in ("symbol", "cik", "filed", "accepted", "item", "class", "counterparty", "value_usd_m", "term_years", "confidence", "url"):
            self.assertIn(c, ev.columns)
        self.assertTrue(set(ev["class"].dropna()) <= {"customer", "supply", "capacity", "power", "other"})
        gap = (ev.eff_date - ev.filed).dt.days     # accepted after 17:30 ET on a Friday -> filing date Monday, public at acceptance
        self.assertTrue(gap.between(-4, 1).all())
        self.assertTrue(ev.direction.isin(["seller", "unknown"]).all())

    def test_layer_file(self):
        if not B.OUT_N.exists():
            self.skipTest("data/layer_N_us.parquet not built")
        L = pd.read_parquet(B.OUT_N)
        self.assertFalse(L.duplicated(["fdate", "symbol"]).any())
        feats = [c for c in L.columns if c not in ("fdate", "symbol")]
        self.assertTrue(all(c.startswith("N_") for c in feats))
        self.assertTrue(L[L.N_cov.isna()][[c for c in feats if c != "N_cov"]].isna().all().all())
        both = L.dropna(subset=["N_n_contract_90", "N_n_contract_365"])
        self.assertTrue((both.N_n_contract_90 <= both.N_n_contract_365).all())
        self.assertTrue((L.N_days_since_contract.dropna() >= 0).all())


if __name__ == "__main__":
    unittest.main()
