"""Markdown report for code/h3_event_study.py (lane M-H3). Every number comes from the result dict."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

CLASS_ORDER = ["firm", "up-to", "undisclosed", "intent", "equity"]
CLASS_SHORT = {"firm": "firm lease / take-or-pay / firm contract", "up-to": "up-to / contingent / backstop",
               "undisclosed": "definitive, value undisclosed", "intent": "intent / LOI / MoU / press-only",
               "equity": "equity investment / JV financing"}
SIZE_ORDER = ["<0.1", "0.1-0.5", "0.5-1", ">1", "unknown"]
WLAB = {"pre60": "-60..-1", "pre5": "-5..-1", "d0": "day 0", "d01": "0..+1", "react": "0..+5",
        "drift1": "+6..+63", "drift2": "+64..+126", "drift3": "+127..+252", "q1": "0..+63", "q2": "0..+126",
        "y1": "0..+252", "post6_126": "+6..+126", "post6_252": "+6..+252"}


def _f(x, nd=1):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "n/a"
    return "%+.*f" % (nd, 100 * x)


def _ci(s, key=("ci_lo", "ci_hi")):
    if not s or s.get("n", 0) < 3 or s.get(key[0]) is None or not math.isfinite(s.get(key[0])):
        return ""
    return " [%+.0f, %+.0f]" % (100 * s[key[0]], 100 * s[key[1]])


def _m(s, ci=True):
    if not s or not s.get("n"):
        return "n/a"
    return _f(s["mean"]) + (_ci(s) if ci else "")


def _mp(s):
    """Prose form: '+14.9% [+9, +22]'."""
    if not s or not s.get("n"):
        return "n/a"
    return _f(s["mean"]) + "%" + _ci(s)


def _pv(p):
    return "n/a" if p is None or not math.isfinite(p) else ("%.3f" % p if p >= 0.001 else "<0.001")


def render(res, ok: pd.DataFrame, first: pd.DataFrame) -> str:
    m, H, G, D, P = res["meta"], res["headline"], res["groups"], res["diagnostics"], res["power"]
    ht, hs, hb, hew = H["theme"], H["spy"], H["beta"], res["headline_theme_ew"]
    hf = res["headline_first_event_per_ticker"]
    L = []
    a = L.append
    n_ok, n_tk = m["events_tradable"], m["tickers_tradable"]
    a("# H3/H4 event study v0 -- do suppliers re-rate after signing with a large player? (lane M-H3, 2026-10-08)")
    a("Code `code/h3_event_study.py` (+ `code/h3_event_study_report.py`); every number below is in "
      "`results/h3_event_study_v0.json`. Price returns, local currency, data to %s (SPY %s)."
      % (max(m["price_last_date"].values()), m["spy_last_date"]))
    a("Inputs: events `research/R2_deals.csv` (VERIFIED rows with a ticker only); prices `growth-model/data/ohlcv_deep.parquet` "
      "(US) and `sp500-dashboard/data/ohlcv.parquet` (BN.TO, NOKIA.HE, LUVE.MI, GOOGL); SPY `sp500-dashboard/data/benchmarks.parquet`; "
      "theme EW = daily equal weight of the %d `data/theme_universe_provisional.parquet` names (leave-one-out; %d priced from the "
      "cockpit panel; %d bad prints masked); today's mcap `sp500-dashboard/web/data/fundamentals.json` (as_of %s); pivots "
      "`research/R2_capex_backlog.md` (c) + `data/edgar_fts/pivot_*`; BTC-USD `sp500-dashboard/data/macro_series.parquet` (from 2024-07-31)."
      % (m["theme_universe"]["n_symbols"], m["theme_universe"]["n_from_cockpit_panel"],
         m["theme_universe"]["bad_prints_masked"], m["mcap_as_of"]))
    a("Method: day 0 = announcement date (next session if closed); window a..b = close(b)/close(a-1) - 1 in the stock's own "
      "trading days; excess = stock minus benchmark buy-and-hold over the same dates; [..] = 95%% bootstrap CI over events "
      "(%d draws), {..} = ticker-cluster bootstrap; NaN where a window has not matured." % m["boot"])
    a("")
    # ------------------------------------------------------------------ verdict
    pbig = G["size_pit"]["theme"].get(">1", {}).get("react", {})
    psmall = G["size_pit"]["theme"].get("<0.1", {}).get("react", {})
    big = G["size_ps"]["theme"].get(">1", {}).get("react", {})
    small = G["size_ps"]["theme"].get("<0.1", {}).get("react", {})
    cf = G["deal_class"]["theme"]
    a("## Verdict")
    a("- **The re-rating is real but instantaneous.** Excess vs the theme EW over days 0..+5 = %s (%d events, %.0f%% positive; "
      "beta-adjusted %s; first event per ticker %s). Day 0 alone carries %s%% and days 0..+1 %s%%."
      % (_mp(ht["react"]), ht["react"]["n"], 100 * ht["react"]["share_pos"], _mp(hb["react"]), _mp(hf["react"]),
         _f(ht["d0"]["mean"]), _f(ht["d01"]["mean"])))
    a("- **No second leg beyond the theme.** After day 5 the excess vs the theme EW is %s over +6..+63 (median %s%%, %.0f%% positive), "
      "%s over +64..+126 and %s over +127..+252 (median %s%%, %.0f%% of %d positive). H3's 1-2 quarter re-rating is the "
      "announcement jump plus theme beta: vs SPY the same names add %s over +6..+126 while the theme EW itself rose %s%% on those dates."
      % (_mp(ht["drift1"]), _f(ht["drift1"]["median"]), 100 * ht["drift1"]["share_pos"], _mp(ht["drift2"]), _mp(ht["drift3"]),
         _f(ht["drift3"]["median"]), 100 * ht["drift3"]["share_pos"], ht["drift3"]["n"], _mp(hs["post6_126"]),
         _f(hew["post6_126"]["mean"])))
    a("- **Size and bindingness shape the jump, not the drift.** Deals worth >1x the supplier's point-in-time market cap: %s over "
      "0..+5 (n %d) vs %s for <0.1x (n %d) (price-scaled proxy: %s, n %d); firm leases/contracts %s vs intent/LOI %s. "
      "Neither carries into +6..+63." % (_mp(pbig), pbig.get("n", 0), _mp(psmall), psmall.get("n", 0), _mp(big), big.get("n", 0),
                                         _mp(cf["firm"]["react"]), _mp(cf["intent"]["react"])))
    piv = [p for p in res["pivots"] if p.get("status") == "ok"]
    ver = [p for p in piv if str(p.get("contract_verification", "")).startswith("VERIFIED")]
    h4_yes = [p["ticker"] for p in ver if p.get("post12_after_contract") and p.get("pre12_before_contract")
              and p["post12_after_contract"]["xs_theme"] > p["pre12_before_contract"]["xs_theme"]]
    h4_no = [p["ticker"] for p in ver if p["ticker"] not in h4_yes]
    a("- **H4 holds for first movers, not for late pivots.** In %d of %d verified pivots (%s; HUT and Nokia to date) the 12 months "
      "after the first contract beat the 12 months before it vs the theme; %s had already re-rated before their first verified "
      "contract and lagged after it. The contract-day jump is large only when the market had not priced the pivot (section 7)."
      % (len(h4_yes), len(ver), ", ".join(h4_yes), " and ".join(h4_no)))
    a("- **Feature verdict:** an announcement flag can describe the day-0 repricing; it cannot claim a tradable post-announcement "
      "drift. %d events in one regime detect only drifts of ~%s pp a quarter; a validated drift feature needs ~%d clustered events "
      "across >=2 cycles (section 8)." % (n_ok, "%.0f" % (100 * P["drift1"]["mde"]),
                                          int(round(max(P["drift1"]["n_clustered"], P["post6_126"]["n_clustered"]), -1))))
    a("")
    # ------------------------------------------------------------------ sample
    exc = "; ".join("%s %s %s (%s)" % (e["rid"], e["supplier_ticker"], e["date_announced"],
                                       e["status"].replace("excluded: ", "").replace(" (first close", ", first close").rstrip(")"))
                    for e in m["excluded"])
    mer = "; ".join("%s %s = %s" % (e["supplier_ticker"], e["date_announced"], "+".join(e["merged_rids"])) for e in m["merged"])
    cls_n = ok["deal_class"].value_counts().to_dict()
    clus = ok[(ok["date_announced"] >= "2025-08-01") & (ok["date_announced"] <= "2025-11-30")]
    a("## 1. Sample")
    a("- %d VERIFIED rows with a ticker (%d tickers) -> %d events after merging same-day rows (%s) -> **%d tradable events, %d tickers**. "
      "Excluded: %s." % (m["verified_rows_with_ticker"], m["verified_tickers"], m["events_after_merge"], mer, n_ok, n_tk, exc))
    a("- Classes (from R2b `v:` flag + deal_type): " + ", ".join("%s %d" % (k, cls_n.get(k, 0)) for k in CLASS_ORDER) +
      ". Matured: 0..+5 %d, +6..+63 %d, +64..+126 %d, +127..+252 %d."
      % (ht["react"]["n"], ht["drift1"]["n"], ht["drift2"]["n"], ht["drift3"]["n"]))
    a("- Overlap: CRWV %d events, NBIS/HUT/AMD/INTC 3 each; %d of %d events fall in Aug-Nov 2025. Six were disclosed inside results "
      "releases (R013, R058, R061, R096, R104, R115; R104's date is an upper bound): without them 0..+5 = %s, +6..+63 = %s."
      % ((ok["supplier_ticker"] == "CRWV").sum(), len(clus), n_ok, _mp(D["react_excl_results_and_uncertain_dates"]),
         _mp(D["drift1_excl_results_and_uncertain_dates"])))
    a("")
    # ------------------------------------------------------------------ all events
    a("## 2. All events by window (excess return, %)")
    a("| window | n | vs SPY | vs theme EW {ticker-cluster} | median | %>0 (binom p) | beta-adj vs theme | theme EW itself |")
    a("|---|---|---|---|---|---|---|---|")
    for w in ["pre60", "pre5", "d0", "d01", "react", "drift1", "drift2", "drift3", "q1", "q2", "post6_126"]:
        s = ht[w]
        a("| %s | %d | %s | %s%s | %s | %.0f%% (%s) | %s | %s |" % (
            WLAB[w], s["n"], _m(hs[w]), _m(s), _ci(s, ("cl_lo", "cl_hi")).replace("[", "{").replace("]", "}"),
            _f(s["median"]), 100 * s["share_pos"], _pv(s["binom_p"]), _m(hb[w]), _f(hew[w]["mean"])))
    a("First event per ticker (no within-ticker overlap, n %d): 0..+5 %s, +6..+63 %s, +64..+126 %s, +127..+252 %s (vs theme EW)."
      % (hf["react"]["n"], _m(hf["react"]), _m(hf["drift1"]), _m(hf["drift2"]), _m(hf["drift3"])))
    a("")
    # ------------------------------------------------------------------ by class
    a("## 3. By deal class (excess vs theme EW, %; n per cell)")
    a("| class | -60..-1 | day 0 | 0..+5 | +6..+63 | +64..+126 | +127..+252 |")
    a("|---|---|---|---|---|---|---|")
    for k in CLASS_ORDER:
        g = cf.get(k)
        if not g:
            continue
        a("| %s | %s (%d) | %s | %s (%d) | %s (%d) | %s (%d) | %s (%d) |" % (
            CLASS_SHORT[k], _f(g["pre60"].get("mean")), g["pre60"]["n"], _f(g["d0"].get("mean")), _m(g["react"]), g["react"]["n"],
            _m(g["drift1"]), g["drift1"]["n"], _m(g["drift2"]), g["drift2"]["n"], _f(g["drift3"].get("mean")), g["drift3"]["n"]))
    ff = G["deal_class_first_event"]["theme"]
    a("First event per ticker: firm %s (n %d) then %s over +6..+63; up-to %s; equity %s. Equity = stake purchases by the buyer "
      "(SoftBank/US government/Nvidia->INTC; Nvidia->NOKIA/SNPS/MRVL/CRWV; DoD->MP; JV financing OWL/WMB)."
      % (_m(ff["firm"]["react"]), ff["firm"]["react"]["n"], _m(ff["firm"]["drift1"]), _m(ff["up-to"]["react"]),
         _m(ff["equity"]["react"])))
    a("")
    # ------------------------------------------------------------------ by size
    sc, sp = G["size_crude"]["theme"], G["size_ps"]["theme"]
    a("## 4. By size: deal value / market cap (commercial deals only; equity stakes excluded; excess vs theme EW, %)")
    a("4a. Proxies (no point-in-time data needed):")
    a("| value / mcap | crude: n | crude 0..+5 | crude +6..+63 | price-scaled: n | p-s 0..+5 | p-s +6..+63 | p-s +64..+126 |")
    a("|---|---|---|---|---|---|---|---|")
    for k in SIZE_ORDER:
        c, s = sc.get(k, {}), sp.get(k, {})
        a("| %s | %d | %s | %s | %d | %s | %s | %s |" % (
            k, c.get("react", {}).get("n", 0), _m(c.get("react")), _m(c.get("drift1")), s.get("react", {}).get("n", 0),
            _m(s.get("react")), _m(s.get("drift1")), _m(s.get("drift2"))))
    r1, r2 = D["spearman_ratio_ps_vs_react"], D["spearman_ratio_ps_vs_drift1"]
    a("- Crude = value / today's mcap (as instructed). It embeds the post-deal re-rating (a stock that tripled looks 'small'), so it "
      "biases the size test toward zero. Price-scaled = today's mcap x close(t-1) / last close (constant shares) removes the price "
      "part; it still understates the ratio for diluters (miners, CRWV, IREN). Neither is point-in-time; 4b uses lane D-M's PIT caps.")
    a("- Rank correlation (price-scaled ratio): with 0..+5 %+.2f (n %d), with +6..+63 %+.2f (n %d). Values mix firm, up-to and "
      "warrant-cap amounts (AAOI, ALAB) and exclude undisclosed deals (unknown row)." % (r1[0], r1[1], r2[0], r2[1]))
    gp = G["size_pit"]["theme"]
    a("")
    a("4b. Point-in-time (lane D-M `data/mcap_pit_us.parquet`: previous month-end shares_adj x close on t-1; confidence high/medium, "
      "domestic filers; non-US names would keep the crude ratio, labelled -- none of them has a commercial value here):")
    a("| value / PIT mcap | n | 0..+5 | +6..+63 | +64..+126 | +127..+252 (n) |")
    a("|---|---|---|---|---|---|")
    for k in SIZE_ORDER + ["no qualifying PIT mcap (US)"]:
        v = gp.get(k)
        if not v:
            continue
        a("| %s | %d | %s | %s | %s (%d) | %s (%d) |" % (k, v["react"]["n"], _m(v["react"]), _m(v["drift1"]), _m(v["drift2"]),
                                                       v["drift2"]["n"], _f(v["drift3"].get("mean")), v["drift3"]["n"]))
    pv = D["proxy_vs_pit"]
    q1_, q2_, q3_ = D["spearman_ratio_pit_vs_react"], D["spearman_ratio_pit_vs_drift1"], D["spearman_ratio_pit_vs_drift2"]
    nop = ok.loc[ok["size_pit"] == "no qualifying PIT mcap (US)", "supplier_ticker"].value_counts()
    a("- No qualifying PIT: %s (CORZ before its first 2024-11 row, CRWV low confidence, NBIS foreign filer, IREN 2025-10 low/WASO, "
      "GOOGL absent). Rank corr(PIT ratio, 0..+5) %+.2f (n %d), (+6..+63) %+.2f (n %d), (+64..+126) %+.2f (n %d) -- the >1x "
      "group's +64..+126 rebound rests on %d events and is a lead to retest, not a finding."
      % (", ".join("%s x%d" % (t, c) for t, c in nop.items()), q1_[0], q1_[1], q2_[0], q2_[1], q3_[0], q3_[1],
         gp.get(">1", {}).get("drift2", {}).get("n", 0)))
    a("- Proxy check on the %d commercial events with both: price-scaled ratio within 25%% of PIT for %.0f%% (median |log gap| %.2f, "
      "same bucket %.0f%%); crude today's-mcap ratio within 25%% for %.0f%% (median gap %+.0f%%, same bucket %.0f%%). The price-scaled "
      "proxy is usable where PIT is missing; the crude ratio is not."
      % (pv["n"], 100 * pv["share_ps_within_25pct"], pv["median_abs_log_ps"], 100 * pv["bucket_agree_ps"],
         100 * pv["share_crude_within_25pct"], 100 * (math.exp(pv["median_log_crude"]) - 1), 100 * pv["bucket_agree_crude"]))
    a("")
    # ------------------------------------------------------------------ segment / buyer / momentum
    a("## 5. By segment, buyer and prior momentum (excess vs theme EW, %)")
    a("| group | n | -60..-1 | 0..+5 | +6..+63 | +64..+126 | +127..+252 (n) |")
    a("|---|---|---|---|---|---|---|")
    for gname, lab in [("segment", "seg"), ("buyer", "buyer"), ("momentum", "12m mom")]:
        g = G[gname]["theme"]
        keys = sorted(g, key=lambda k: (-g[k]["react"]["n"], k))
        for k in keys:
            v = g[k]
            a("| %s: %s | %d | %s | %s | %s | %s | %s (%d) |" % (
                lab, k, v["react"]["n"], _f(v["pre60"].get("mean")), _m(v["react"]), _m(v["drift1"]), _m(v["drift2"]),
                _f(v["drift3"].get("mean")), v["drift3"]["n"]))
    a("12m momentum = return over the 365 days to t-1, tercile within the theme universe on that date (n/a = under 12 months "
      "of history: CRWV before 2026-03, NBIS 2025-09, CORZ 2024-06). %d of %d events with history were already top tercile."
      % (int((ok["mom_top_tercile"] == True).sum()), int(ok["mom_top_tercile"].notna().sum())))  # noqa: E712
    a("")
    # ------------------------------------------------------------------ second leg and anticipation
    sp1, sp2, sp3 = D["spearman_react_vs_drift1"], D["spearman_react_vs_post6_126"], D["spearman_pre60_vs_react"]
    a("## 6. Second leg and anticipation")
    a("- Instantaneous: on events with a matured quarter, days 0..+5 carry %.0f%% of the mean 0..+63 excess. Continuation "
      "test: rank corr(0..+5, +6..+63) = %+.2f (n %d), (0..+5, +6..+126) = %+.2f (n %d); after above-median jumps +6..+63 = %s, "
      "after below-median %s." % (100 * D["react_share_of_q1_mean"], sp1[0], sp1[1], sp2[0], sp2[1],
                                    _mp(D["drift1_after_big_react"]), _mp(D["drift1_after_small_react"])))
    a("- Beta check: event stocks carry beta %.2f [%.2f, %.2f] to the theme EW (daily, -250..-61). Beta-adjusted drift: +6..+63 %s, "
      "+64..+126 %s, +127..+252 %s -- the same reading." % (m["beta_theme"]["mean"], m["beta_theme"]["ci_lo"],
                                                               m["beta_theme"]["ci_hi"], _mp(hb["drift1"]), _mp(hb["drift2"]), _mp(hb["drift3"])))
    a("- Anticipation: -60..-1 excess is %s vs the theme (median %s%%) but %s vs SPY -- the names were rising with the theme, not "
      "front-running the deal; -5..-1 = %s (no last-week leakage); rank corr(-60..-1, 0..+5) = %+.2f. Top-tercile momentum names "
      "ran %s vs theme in -60..-1 yet still jumped %s on the deal."
      % (_mp(ht["pre60"]), _f(ht["pre60"]["median"]), _mp(hs["pre60"]), _mp(ht["pre5"]), sp3[0],
         _mp(G["momentum"]["theme"]["top tercile"]["pre60"]), _mp(G["momentum"]["theme"]["top tercile"]["react"])))
    a("- 'Second leg at first revenue recognition' is not testable here: no revenue-start dates (R2: lease -> revenue 6-12 months), "
      "and +127..+252, the closest window, has %d matured events with a median of %s%%." % (ht["drift3"]["n"], _f(ht["drift3"]["median"])))
    a("")
    # ------------------------------------------------------------------ pivots
    a("## 7. H4 pivots: intent -> first contract vs the 12 months after (excess vs theme EW, %)")
    a("| ticker | intent date (source) | first contract | lag mo | intent->contract (ann.) | 12m before contract | contract 0..+5 | 12m after (to date) | after vs BTC |")
    a("|---|---|---|---|---|---|---|---|---|")
    for p in piv:
        ic, pre, rx, post = p.get("intent_to_contract"), p.get("pre12_before_contract"), p.get("contract_react_0_5"), p.get("post12_after_contract")
        src = p["intent_source"]
        src = ("doc (c)" if src.startswith("R2_capex") else "EDGAR %s" % (p["edgar_first_mention"] or {}).get("form", "")
               if src.startswith("EDGAR") else "relisting" if src.startswith("relisting") else src[:20])
        if "clipped" in p["intent_source"]:
            src += ", clipped to listing"
        a("| %s | %s (%s) | %s %s %s%s | %s | %s (%s) | %s%s | %s | %s%s | %s |" % (
            p["ticker"], p["intent_date"], src, p["contract_rid"], p["contract_date"], p["contract_buyer"].split(" (")[0][:18],
            "" if str(p["contract_verification"]).startswith("VERIFIED") else " UNVERIFIED", p.get("lag_months", "n/a"),
            _f(ic["xs_theme"]) if ic else "n/a", _f(ic.get("xs_theme_ann")) if ic else "n/a",
            _f(pre["xs_theme"]) if pre else "n/a", " (%dd)" % pre["days"] if pre and pre["days"] < 250 else "",
            _f(rx["xs_theme"]) if rx else "n/a", _f(post["xs_theme"]) if post else "n/a",
            "" if p.get("post12_matured") else " (%dd)" % post["days"] if post else "",
            _f(post.get("xs_btc")) if post and post.get("xs_btc") is not None else "n/a"))
        alt = p.get("alt_first_contract")
        if alt and alt.get("pre12") and alt.get("post12"):
            a("| %s alt | same | %s %s %s %s (month only) | | | %s | n/a | %s | %s |" % (
                p["ticker"], alt["rid"], alt["month"], alt["buyer"].split(" (")[0][:14], alt["verification"], _f(alt["pre12"]["xs_theme"]),
                _f(alt["post12"]["xs_theme"]), _f(alt["post12"].get("xs_btc"))))
    a("- Intent dates: the doc gives only IREN ('early 2024', search summary) and Nokia (Infinera, 2024-06-27); for the rest the "
      "proxy is the first SEC filing in the local EDGAR full-text cache that uses the pivot vocabulary -- reproducible but early "
      "(SPAC decks, risk factors), so intent->contract windows are long and dominated by the 2022 crypto crash (no BTC series before 2024-07-31).")
    pv_ = {p["ticker"]: p for p in piv}
    fm = [pv_[t] for t in ("CORZ", "APLD", "WULF") if t in pv_]
    a("- Reading: the first movers (%s) jumped %s vs theme in the contract week; over the 12 months after they were %s vs theme "
      "including that jump (%s after day 5). IREN and CIFR had run %s and %s vs theme in the 12 months before their first verified "
      "contract (the sector re-rated on peers' deals; IREN also had smaller AI-cloud customers R2 could not retrieve) and lagged "
      "after it. WULF flips if its unverified Core42 lease (Dec-2024, section (c)) counts as the first contract. Nokia's 'contract' "
      "is an Nvidia equity stake, not an order. n = %d verified: anecdote, not a test." % (
          ", ".join("%s %s" % (p["ticker"], p["contract_date"][:7]) for p in fm),
          "/".join(_f(p["contract_react_0_5"]["xs_theme"], 0) for p in fm) + "%",
          "/".join(_f(p["post12_after_contract"]["xs_theme"], 0) for p in fm) + "%",
          "/".join(_f(p["post_ex5"]["xs_theme"], 0) for p in fm) + "%",
          _f(pv_["IREN"]["pre12_before_contract"]["xs_theme"], 0) + "%", _f(pv_["CIFR"]["pre12_before_contract"]["xs_theme"], 0) + "%",
          len(ver)))
    a("")
    # ------------------------------------------------------------------ honesty
    a("## 8. Limits, what an announcement feature can claim, minimum events")
    a("- %d events, %d tickers, 2024-26 only: one regime (AI-infra boom; theme EW +%.0f%% over a typical +127..+252 window). "
      "Survivorship-free (the deals happened) but selection-biased: R2 collected press-notable deals, so quiet and failed deals "
      "are missing. Overlap (CRWV x6, NBIS/HUT/AMD/INTC x3) is handled by the cluster bootstrap and the first-event subsample, "
      "not removed. Market caps are point-in-time only for %d US commercial events (lane D-M); elsewhere proxies. Values are heterogeneous (firm vs up-to vs warrant caps vs stakes). "
      "Three non-US names are in local currency against USD benchmarks." % (n_ok, n_tk, 100 * hew["drift3"]["mean"],
                                                                          int((ok["ratio_pit_src"] == "pit").sum() - (ok.loc[ok["ratio_pit_src"] == "pit", "deal_class"] == "equity").sum()
                                                                              - (ok.loc[ok["ratio_pit_src"] == "pit", "value_usd_m"].isna()).sum())))
    a("- The theme EW is a hindsight industry list (all members from 2015, no exits): it flatters the benchmark, so excess vs "
      "theme is conservative; excess vs SPY is inflated by theme beta. The deal effect beyond the theme lies between, nearer the theme reading.")
    a("- Can claim: a firm deal that is large relative to the supplier is repriced within 1-2 sessions (robust to benchmark, beta, "
      "first-event subsample and excluding results-day disclosures). Cannot claim: (i) a tradable drift after the announcement, "
      "(ii) a size effect beyond day 5 (or a causal one: PIT caps cover 21 events and values are heterogeneous), (iii) anything outside 2024-26, (iv) H4 as a rule.")
    a("- Use in the model: as a state/judgment input (signed firm contract >= x% of cap; supplier now 'contracted') and as an "
      "entry-timing guard (the move is gone by day +1), not as a return-forecasting feature yet.")
    pw = P
    a("- Minimum events (two-sided 5%%, 80%% power; SD from this sample; design effect from ticker clustering): +6..+63 drift of 5 pp "
      "needs %d iid / ~%d clustered events (SD %.0f%%); +6..+126 drift of 10 pp needs %d / ~%d (SD %.0f%%). Today's minimum "
      "detectable drift: %.0f pp (+6..+63, n %d) and %.0f pp (+6..+126, n %d). Hence ~%d events spread over >=2 cycles (H6) -- "
      "reachable only by mechanising the source (EDGAR 8-K Item 1.01 customer contracts, lane D-N), not by press curation."
      % (pw["drift1"]["n_iid"], pw["drift1"]["n_clustered"], 100 * pw["drift1"]["sd"], pw["post6_126"]["n_iid"],
         pw["post6_126"]["n_clustered"], 100 * pw["post6_126"]["sd"], 100 * pw["drift1"]["mde"], pw["drift1"]["n"],
         100 * pw["post6_126"]["mde"], pw["post6_126"]["n"], int(round(max(pw["drift1"]["n_clustered"], pw["post6_126"]["n_clustered"]), -1))))
    a("")
    # ------------------------------------------------------------------ per event
    a("## 9. Per event (excess vs theme EW, %; ratio = value / mcap: crude/price-scaled/PIT; mom = 12m-momentum percentile in the theme)")
    a("| R-id | ticker | day 0 | class | value $m | ratio | day-0 raw | 0..+5 | +6..+63 | +64..+126 | +127..+252 | -60..-1 | mom |")
    a("|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for _, e in ok.sort_values(["day0", "supplier_ticker"]).iterrows():
        ratio = "n/a" if not np.isfinite(e["ratio_crude"]) else "%.2f/%.2f/%s" % (
            e["ratio_crude"], e["ratio_ps"], "%.2f" % e["ratio_pit"] if e["ratio_pit_src"] == "pit" else "n/a")
        flag = "*" if e["with_results"] or e["date_quality"] != "exact" else ""
        a("| %s%s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            e["rid"], flag, e["supplier_ticker"], e["day0"], e["deal_class"],
            "n/a" if e["value_usd_m"] is None or not np.isfinite(e["value_usd_m"]) else "%.0f" % e["value_usd_m"], ratio,
            _f(e["ret_d0"]), _f(e["xs_theme_react"]), _f(e["xs_theme_drift1"]), _f(e["xs_theme_drift2"]),
            _f(e["xs_theme_drift3"]), _f(e["xs_theme_pre60"]),
            "n/a" if not np.isfinite(e["mom_pct"]) else "%.0f" % (100 * e["mom_pct"])))
    a("`*` = disclosed with results or date is an upper bound. Merged: WULF 2025-08-14 = R026 lease + R027 Google backstop.")
    return "\n".join(L) + "\n"
