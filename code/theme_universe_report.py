"""
theme_universe_report.py - renders docs/THEME_UNIVERSE.md for lane D-U and returns the short console summary.
Called by build_theme_universe.py after the data build; can be re-run offline:
  python3 code/build_theme_universe.py --offline        (cache only: zero network requests)
"""
from __future__ import annotations

import gzip
import json
from datetime import datetime

import numpy as np
import pandas as pd

import build_theme_universe as B

# What each named company's history says its entry should look like (my reading of public company history; windows
# are calendar quarters, +/- 1 quarter tolerance). Theme = the theme that should carry the name.
EXPECT = {
    "NBIS": ("capacity", "2024Q2", "2024Q4", "Yandex N.V. -> Nebius AI cloud (renamed Aug-24, trading resumed Oct-24)"),
    "IREN": ("capacity", "2023Q1", "2024Q1", "Iris Energy (IPO Nov-21) adds AI cloud / HPC in 2023"),
    "VST": ("power", "2023Q4", "2024Q3", "data-centre demand + nuclear (Energy Harbor closed Mar-24)"),
    "CEG": ("power", "2022Q2", "2024Q3", "spun Feb-22; nuclear for data centres 2023-24 (MSFT PPA Sep-24)"),
    "MU": ("memory", "2015Q1", "2015Q4", "DRAM/NAND maker: member from the start"),
    "SNDK": ("memory", "2025Q1", "2025Q2", "spun from WDC Feb-25 (new CIK)"),
    "MRVL": ("ai_buildout", "2016Q1", "2019Q4", "data-centre silicon (Cavium 2018); new CIK Apr-21"),
    "NVDA": ("ai_buildout", "2015Q1", "2015Q4", "data-centre GPUs: member from the start"),
    "AMD": ("ai_buildout", "2015Q1", "2017Q4", "data-centre GPUs/CPUs"),
    "LITE": ("packaging_optics", "2015Q3", "2016Q1", "optical transceivers; spun from JDSU Aug-15"),
    "COHR": ("packaging_optics", "2015Q1", "2019Q4", "II-VI optics (same CIK); Finisar transceivers 2019"),
    "VRT": ("ai_buildout", "2019Q4", "2020Q4", "GSAH SPAC deal Dec-19, listed Feb-20"),
    "BE": ("power", "2018Q3", "2018Q4", "IPO Jul-18; data-centre fuel cells from the start"),
    "OKLO": ("power", "2023Q3", "2024Q2", "AltC SPAC deal Jul-23, closed May-24"),
    "CRWV": ("ai_buildout", "2025Q2", "2025Q2", "IPO Mar-25; first 10-Q May-25"),
    "APLD": ("capacity", "2022Q2", "2023Q2", "crypto hosting -> HPC / AI cloud 2022-23"),
    "CIFR": ("capacity", "2023Q4", "2024Q4", "bitcoin miner; HPC / AI pivot 2024"),
    "WULF": ("capacity", "2023Q4", "2024Q3", "bitcoin miner; HPC / AI (WULF Compute) 2024"),
    "CORZ": ("capacity", "2021Q4", "2024Q3", "SPAC Jan-22 with HPC hosting text; CoreWeave deals Jun-24"),
}
SHORT = {"ai_buildout": "AI", "ai_buildout_core": "AIcore", "power": "Pwr", "memory": "Mem", "packaging_optics": "Pkg/Opt", "cooling": "Cool",
         "capacity": "Cap", "pivot": "Pivot", "crypto_mining_2017": "Crypto17", "memory_pricing_2017": "MemPx17",
         "5g_2019": "5G19", "ev_2019": "EV19", "solar_2019": "Solar19", "semi_shortage_2021": "Short21",
         "supply_constraints_2021": "Supply21"}


def q2m(q: str) -> str:
    return B.qmonth(pd.Period(q, "Q"))


def year_months(quarters):
    """Year -> the month we read membership at: December, or the last complete quarter for the current year."""
    last = B.qmonth(quarters[-1])
    out = {}
    for y in range(quarters[0].year, quarters[-1].year + 1):
        out[y] = min(f"{y}-12", last)
    return out


def counts_table(sp: pd.DataFrame, themes, ym: dict, key="symbol") -> pd.DataFrame:
    rows = {}
    for t in themes:
        st = sp[sp["theme"] == t]
        rows[t] = {y: int(B.members_at(st, m)[key].nunique()) for y, m in ym.items()}
    return pd.DataFrame(rows).T


def md_table(df: pd.DataFrame, index_name="") -> list[str]:
    cols = [str(c) for c in df.columns]
    out = ["| " + index_name + " | " + " | ".join(cols) + " |", "|---|" + "---:|" * len(cols)]
    for i, r in df.iterrows():
        out.append(f"| {i} | " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else str(v) for v in r.tolist()) + " |")
    return out


def named_table(out: pd.DataFrame, last_month: str):
    fts = out[(out["source"] == "fts")]
    rows, lines = [], []
    for sym, (th, lo, hi, note) in EXPECT.items():
        s = fts[fts["symbol"] == sym]
        cell = {}
        for t in B.AI_THEMES:
            st = s[s["theme"] == t].sort_values("entry_month")
            if st.empty:
                cell[t] = "-"
                continue
            now = not B.members_at(st, last_month).empty
            cell[t] = st["entry_month"].iloc[0] + ("" if now else "x") + (f"+{len(st) - 1}" if len(st) > 1 else "")
        core_first = s[s["theme"].isin(B.AI_CORE_THEMES)]["entry_month"].min()
        cell["core"] = core_first if isinstance(core_first, str) else "-"
        st = s[s["theme"] == th].sort_values("entry_month")
        lo_m, hi_m = q2m(str(pd.Period(lo, "Q") - 1)), q2m(str(pd.Period(hi, "Q") + 1))
        if st.empty:
            verdict = "NOT CAPTURED"
            got = None
        else:
            got = st["entry_month"].iloc[0]
            verdict = "as expected" if lo_m <= got <= hi_m else ("EARLIER" if got < lo_m else "LATER")
        rows.append({"symbol": sym, **cell, "expected": f"{SHORT[th]} {lo}-{hi}", "entry": got or "-", "verdict": verdict, "note": note})
    return pd.DataFrame(rows)


def query_check(plans) -> pd.DataFrame:
    rows = []
    for qid, spec in B.QUERIES.items():
        pl = plans.get(qid, [])
        parsed = ""
        if pl:
            cp = B.cache_path(qid, pl[0][0], pl[0][1], 0)
            if cp.exists():
                with gzip.open(cp, "rt") as fh:
                    resp = json.load(fh)["response"]
                b = resp.get("query", {}).get("query", {}).get("bool", {})
                parsed = f"must {len(b.get('must', []))} / any-of {len(b.get('should', []))}"
        rows.append({"qid": qid, "theme": spec["theme"], "query": spec["q"].replace("|", "/"),
                     "docs": sum(n for *_, n in pl), "windows": len(pl), "parsed": parsed})
    return pd.DataFrame(rows)


def render(res: dict, plans: dict, wmeta: list, f, end: str) -> list[str]:
    out, quarters, universe = res["out"], res["quarters"], res["universe"]
    sp_unm, links, flagged = res["sp_unm"], res["links"], res["flagged"]
    last_month = B.qmonth(quarters[-1])
    ym = year_months(quarters)
    fts = out[out["source"] == "fts"]
    us_fts = fts[fts["market"] == "US"]
    # ---------------- counts
    c_sym = counts_table(us_fts, list(B.THEMES), ym)
    allf = pd.concat([fts[["symbol", "theme", "entry_month", "exit_month"]].rename(columns={"symbol": "ent"}),
                      sp_unm.assign(ent=lambda d: "CIK" + d["cik"].astype(str))[["ent", "theme", "entry_month", "exit_month"]]])
    c_all = counts_table(allf, list(B.THEMES), ym, key="ent")
    ai_union_now = B.members_at(us_fts, last_month, themes=B.AI_THEMES)
    ai_syms_now = set(ai_union_now["symbol"])
    union_by_year = {y: B.members_at(us_fts, m, themes=B.AI_THEMES)["symbol"].nunique() for y, m in ym.items()}
    core_syms_now = set(B.members_at(us_fts, last_month, themes=B.AI_CORE_THEMES)["symbol"])
    core_by_year = {y: B.members_at(us_fts, m, themes=B.AI_CORE_THEMES)["symbol"].nunique() for y, m in ym.items()}
    broad_only = ai_syms_now - core_syms_now
    # ---------------- diagnostics
    prov_strings = {s for ss in B.INDUSTRY_GROUPS.values() for s in ss}
    u_us = universe[universe["region"] == "US"]
    prov_us = set(u_us[u_us["industry"].isin(prov_strings)]["symbol"])
    in_prov = len(ai_syms_now & prov_us)
    r1 = pd.read_csv(B.R1_CSV) if B.R1_CSV.exists() else pd.DataFrame(columns=["ticker", "market"])
    r1_us = set(r1[(r1["market"] == "US")]["ticker"]) & set(u_us["symbol"])
    r1_hit = r1_us & ai_syms_now
    r1_ever = r1_us & set(us_fts[us_fts["theme"].isin(B.AI_THEMES)]["symbol"])
    wl = set(u_us[u_us["lists"].notna()]["symbol"])
    wl_hit = wl & ai_syms_now
    r1_core, wl_core = r1_us & core_syms_now, wl & core_syms_now
    core_out_prov = core_syms_now - prov_us
    bo_ind = u_us.set_index("symbol")["industry"].reindex(sorted(broad_only)).value_counts().head(8)
    showcase = [x for x in ("NBIS", "IREN", "VST", "CEG", "OKLO", "BE", "CRWV", "APLD", "CIFR", "WULF", "CORZ") if x in core_out_prov]
    sic = ai_union_now["detail"].str.extract(r"sic=([0-9]*)")[0].replace("", np.nan)
    sic_top = ai_union_now.assign(sic=sic).drop_duplicates("symbol")["sic"].value_counts().head(12)
    named = named_table(out, last_month)
    nverd = named["verdict"].value_counts().to_dict()
    qc = query_check(plans)
    incomplete = [w for w in wmeta if w["unique"] < w["total"]]
    gap_docs = sum(w["total"] - w["unique"] for w in incomplete)
    tot_docs = sum(w["total"] for w in wmeta)
    est_total = sum(max(1, -(-n // B.PAGE)) for p in plans.values() for *_, n in p)
    ind = out[out["source"] == "industry"]
    cur = out[out["source"] == "curated"]
    # ---------------- document
    L = []
    L.append("# Point-in-time theme universe (lane D-U)")
    L.append(f"Bottleneck Beneficiary Model, BRIEF.md s1/s3/H6. Generated by `code/build_theme_universe.py` on "
             f"{datetime.now().strftime('%Y-%m-%d %H:%M')}; EDGAR full-text window 2015-01-01..{end}; last evaluated quarter end "
             f"{last_month}. Data: `data/theme_universe_pit.parquet` (spells), `data/theme_evidence_quarterly.parquet` "
             f"(trailing counts), `data/edgar_fts_hits.parquet` (document hits), `data/theme_universe_pit_unmapped.parquet` "
             f"(filers with no current Cockpit symbol). Cache: `data/edgar_fts/` (gzipped JSON, one file per request).")
    L.append("")
    L.append(f"**Verdict.** Every SEC filer now has point-in-time theme membership. The recommended **AI-era core union** (power, memory, "
             f"packaging/optics, cooling, capacity, pivot, and the AI core = data centre + hyperscale/GPU/accelerated computing) holds "
             f"**{len(core_syms_now)} US symbols at {last_month}** ({core_by_year.get(2017, 0)} at end-2017, {core_by_year.get(2020, 0)} at end-2020, "
             f"{core_by_year.get(2023, 0)} at end-2023); each enters only once its own filings use the theme language. The briefed broad AI rule "
             f"(co-term `artificial intelligence` / `generative AI`) adds {len(broad_only)} more ({len(ai_syms_now)} in all), mostly AI adopters that run "
             f"data centres (" + ", ".join(f"{k} {v}" for k, v in bo_ind.head(4).items()) + "), so it is kept as an inclusive alternative, "
             f"not the default. {len(core_out_prov)} core names sit outside lane P's provisional industry strings, including "
             f"{', '.join(showcase)}. Recall against hindsight lists (checks, not inputs): R1 US beneficiaries {len(r1_core)}/{len(r1_us)} in the core "
             f"union ({len(r1_hit)} broad); owner watchlist US names {len(wl_core)}/{len(wl)} ({len(wl_hit)} broad). Named-company check: "
             f"{nverd.get('as expected', 0)} of {len(named)} enter their expected theme in the expected window; {nverd.get('LATER', 0)} later "
             f"(COHR: its filings rarely say `optical transceiver`, though it is in the AI theme from 2018-12), {nverd.get('EARLIER', 0)} earlier (CIFR: "
             f"its 2021 SPAC decks already pitched HPC; a mention is intent, not a contract - the H4 point). Non-US rows are industry/curated "
             f"and NOT point-in-time (`pit` = False).")
    L.append("")
    L.append("## 1. Method")
    L.append(f"- **Source**: SEC EDGAR full-text search (`{B.FTS_URL}`; public FAQ read 2026-10-08: \"all EDGAR filings submitted "
             "electronically since 2001\", exhibits included). Free, no key; User-Agent carries the owner's SEC contact (fair-access rule); "
             f"single thread at <= {1 / B.MIN_INTERVAL:.0f} requests/s; every response cached as gzipped JSON under `data/edgar_fts/<query>__<hash>/`.")
    L.append(f"- **Forms**: {', '.join(B.FORMS)} (`root_forms` filter, so 10-K405/10-KT-type variants ride along). The brief named 10-K/10-Q/8-K; "
             "20-F/40-F/6-K were added because NBIS (Nebius, ex-Yandex N.V.) and IREN (until FY2025) are foreign private issuers that never file 10-Qs.")
    L.append("- **Query semantics, verified by probes and by the query echo the service returns**: case-insensitive; NO stemming "
             "(`\"data center\"` 710 vs `\"data centers\"` 1,193 10-K documents in 2024Q1; `\"hyperscaler\"` 15 vs `\"hyperscalers\"` 36), so plural/adjective "
             "variants are listed explicitly; terms are ANDed; a capitalised OR builds ONE any-of group, and a second OR group is merged into the first "
             "(`A OR B C OR D` = any of A,B,C,D), so every theme is run as `anchor AND (any of group)`, one query per anchor spelling; NEAR() does not work with phrases.")
    L.append(f"- **Fetch windows**: calendar years (split to quarters/months only if a window reaches {B.MAX_WINDOW_HITS:,} hits; the service caps a query at "
             "10,000), all pages of 100 hits, completeness checked on unique document ids per window (a window short by > 0.5% is re-read as "
             "quarter windows). Aggregation is by the "
             "exact `file_date` of each hit, so fetching by year loses nothing against quarter-by-quarter queries and costs far fewer requests.")
    L.append(f"- **Membership rule (brief)**: a filing counts for a theme when any of its documents matches; distinct filings per filer per calendar quarter "
             f"(amendments `/A` excluded; co-registrant CIKs each credited); member at a quarter end when >= {B.MIN_FILINGS} filings fall in the trailing "
             f"{B.WINDOW_Q} quarters; `entry_month` = that quarter-end month; `exit_month` = first quarter end where the rule fails (null = still a member at "
             f"{last_month}). A name can have several spells. Entries in 2015 are `left_censored` (the trailing window is incomplete until 2015Q4). "
             "Use `members_at(spells, 'YYYY-MM')`: member when entry_month <= month < exit_month.")
    L.append(f"- **Symbols**: CIK -> Cockpit symbol via growth-model `sec_facts_wide.parquet` (symbol, cik), then SEC `company_tickers.json` "
             f"(one cached request) for universe symbols it lacks. Re-domiciled issuers get a new CIK while ticker and price history continue; "
             f"{len(flagged)} US symbols have a CIK younger than their price history by > 6 months, and {len(links)} predecessor CIKs are linked "
             "(manual verified map + name/succession rule; list in s7). Filers with no current symbol (delisted, acquired, private debt issuers) keep "
             f"their spells in the unmapped file ({len(sp_unm):,} spells) for survivorship work.")
    L.append(f"- **Non-US (no EDGAR)**: industry strings from `universe.csv` (lane P's list, verbatim below) -> `ai_buildout` or `power`, entry = first month "
             f"in the Cockpit panel (`sp500-dashboard/data/ohlcv.parquet`), exit null, `source = industry`, `pit = False` ({len(ind):,} rows). "
             f"Curated rows from `research/R1_beneficiaries.csv` via `merge_curated()` (`source = curated`, `pit = False`, {len(cur):,} rows): segment -> theme by "
             "prefix; non-US names enter at their first panel month (the brief's non-US rule); US names are added only when FTS gives them no AI-era spell, "
             "and then enter at the curation month, so curated hindsight never leaks into US back-tests.")
    for g, ss in B.INDUSTRY_GROUPS.items():
        L.append(f"  - `{g}` -> `{B.GROUP_THEME[g]}`: " + " · ".join(f"`{x}`" for x in ss))
    L.append("")
    L.append("## 2. Keyword sets (exact query strings) and the service's parse")
    L.append("| qid | theme | query | docs 2015-.. | windows | parsed |")
    L.append("|---|---|---|---:|---:|---|")
    for _, r in qc.iterrows():
        L.append(f"| {r.qid} | {r.theme} | `{r.query}` | {r.docs:,} | {r.windows} | {r.parsed} |")
    L.append("Theme definitions as briefed: " + "; ".join(f"**{t}** = {v[2]}" for t, v in B.THEMES.items()) + ". Added variants: plurals, "
             "`datacenter(s)`, `hyperscale` (adjective; Vertiv/Equinix usage), memory-pricing variants (the single phrase `\"memory pricing\"` has 41 hits "
             "in 11 years), `chip shortage(s)`. Pivot = capacity phrases AND (`bitcoin` or `mining`), run as two anchored queries.")
    L.append("")
    L.append("## 3. Requests and completeness")
    L.append(f"- Estimate before the full run (`--plan`, first pages only): {est_total:,} requests (< 3,000, so quarterly aggregation and the full "
             f"2015-today window were kept; no coarsening). This build: {f.n_net:,} network requests, {f.n_cache:,} cache reads; "
             f"{len(wmeta)} windows; {len(incomplete)} windows short of their total by {gap_docs:,} documents in all ({gap_docs / max(tot_docs, 1):.3%} of "
             f"{tot_docs:,}); gaps <= 0.5% are accepted, a larger one is re-read as quarter windows (solar 2021: 5,225 -> 5,252 of 5,258). The gap is "
             "paging drift (a tied document repeated or skipped at a page boundary), not missing coverage.")
    L.append(f"- Rerun cost: zero (cache). Extending: `--end YYYY-MM-DD` refetches only the windows of the current year.")
    L.append("")
    L.append(f"## 4. Members per theme per year (December quarter end; {quarters[-1].year} = {last_month})")
    L.append("US Cockpit symbols (FTS, point-in-time):")
    L.extend(md_table(c_sym.rename(index=lambda t: f"{t}"), "theme"))
    L.append(f"| **AI-era core union (default)** | " + " | ".join(str(core_by_year[y]) for y in c_sym.columns) + " |")
    L.append(f"| AI-era union (broad, incl. ai_buildout) | " + " | ".join(str(union_by_year[y]) for y in c_sym.columns) + " |")
    L.append("")
    L.append("All SEC filers with theme evidence (mapped symbols + filers with no current symbol; survivorship view):")
    L.extend(md_table(c_all, "theme"))
    L.append("")
    L.append("## 5. Named-company check (first entry month per AI-era theme; `x` = not a member at the last quarter; `+n` = further spells)")
    L.append("| symbol | " + " | ".join(SHORT[t] for t in B.AI_THEMES) + " | core union | expected | first entry | verdict | history |")
    L.append("|---|" + "---|" * len(B.AI_THEMES) + "---|---|---|---|---|")
    for _, r in named.iterrows():
        L.append(f"| {r.symbol} | " + " | ".join(str(r[t]) for t in B.AI_THEMES) + f" | {r.core} | {r.expected} | {r.entry} | {r.verdict} | {r.note} |")
    L.append("- Deviations, checked in the hits: COHR (II-VI CIK) used the phrase `optical transceiver(s)` in only two filings before the 2023 "
             "Coherent rebrand (2017-08, 2021-05), so packaging/optics starts 2023-09, while the AI theme has it from 2018-12. CIFR's capacity/pivot "
             "evidence starts with 8-K investor decks in 2021-03 (Good Works SPAC) that already pitched HPC; the real HPC contracts came in 2024-25. "
             "Text membership times intent; the booked-demand layer (8-K Item 1.01, RPO) must time the contract.")
    L.append("- Expected windows are my reading of each company's public history (+/- 1 quarter tolerance), written before looking at the table, "
             "except that the MRVL/AVGO/HUT predecessor links were added after seeing their CIK changes.")
    L.append("")
    L.append("## 6. Precision and recall diagnostics")
    L.append(f"- Core union at {last_month}: {len(core_syms_now)} US symbols, {len(core_syms_now & prov_us)} in lane P's provisional industry strings "
             f"and {len(core_out_prov)} outside them; broad union {len(ai_syms_now)} ({in_prov} in the provisional strings). Provisional US names that are "
             f"members now: core {len(prov_us & core_syms_now)}/{len(prov_us)}, broad {len(prov_us & ai_syms_now)}/{len(prov_us)}.")
    L.append(f"- Broad-only names ({len(broad_only)}: in the AI theme only through `artificial intelligence` / `generative AI`) by Cockpit industry: "
             + ", ".join(f"{k} {v}" for k, v in bo_ind.items()) + ". R1 US beneficiaries lost by using the core union: "
             + ", ".join(sorted(r1_hit - r1_core)) + ".")
    L.append(f"- Recall vs hindsight lists (checks only, never inputs): R1 US beneficiaries in the universe {len(r1_hit)}/{len(r1_us)} members now, "
             f"{len(r1_ever)} ever; missing now: {', '.join(sorted(r1_us - ai_syms_now)[:40])}. Owner watchlist US names {len(wl_hit)}/{len(wl)}.")
    L.append("- SEC SIC codes of the AI-era union now (top 12; 3674 semis, 7372 software, 6199 finance services = bitcoin miners, 4911 electric "
             "utilities, 3576/3577 networking/peripherals, 6798 REITs): " + ", ".join(f"{k}: {v}" for k, v in sic_top.items()) + ".")
    L.append("- Known noise: the broad co-terms (`artificial intelligence`, `generative AI`) also catch adopters that run data centres "
             "(software, pharma, banks). `spec4q` / `press4q` in `detail` (filings in the last 4 quarters matched by the specific co-terms / filed as 8-K or 6-K) "
             "let a model lane down-weight them without refetching; `data/theme_evidence_quarterly.parquet` carries the same counts by quarter.")
    L.append("")
    L.append("## 7. Predecessor CIKs linked to today's symbols")
    if len(links):
        L.append("| symbol | current CIK | predecessor CIK | predecessor name | its first..last theme hit | reason |")
        L.append("|---|---:|---:|---|---|---|")
        for _, r in links.iterrows():
            L.append(f"| {r.symbol} | {r.cik} | {r.pred_cik} | {r.pred_name} | {r.pred_first_hit}..{r.pred_last_hit} | {r.reason} |")
    unlinked = flagged[~flagged["symbol"].isin(links["symbol"])] if len(flagged) else flagged
    if len(unlinked):
        L.append(f"Flagged but not linked ({len(unlinked)}; CIK younger than the price history, no predecessor found - usually IPO/SPAC/spin "
                 "listings whose TradingView history includes when-issued or predecessor quotes): "
                 + ", ".join(f"{r.symbol} ({r.panel_first_month} vs {r.cik_first_filing})" for _, r in unlinked.head(40).iterrows()) + ".")
    L.append("")
    L.append("## 8. Non-US and curated rows")
    if len(ind):
        t = ind.groupby(["market", "theme"]).size().unstack(fill_value=0)
        L.append("Industry rows by market (`pit` = False; entry = first panel month):")
        L.extend(md_table(t, "market"))
    if len(cur):
        L.append(f"Curated rows (R1): {len(cur)}; by theme: " + ", ".join(f"{k} {v}" for k, v in cur["theme"].value_counts().items())
                 + f"; US names added at the curation month: {', '.join(sorted(cur[cur['market'] == 'US']['symbol'])[:40])}.")
    L.append("")
    L.append("## 9. Use and limits")
    L.append("- Back-tests (US, PIT): `members_at(spells, month, themes=AI_CORE_THEMES, pit_only=True)` is the default universe; "
             "`themes=AI_THEMES` gives the broad union (adds AI adopters). `detail` carries `spec4q`/`press4q` and the quarterly panel the trailing "
             "counts, usable as an intensity feature. Non-US rows are hindsight membership "
             "(industry today, R1 today) and must be labelled as such in any non-US result. H6 earlier cycles: use the `*_2017/2019/2021` themes "
             "(US, PIT); they include victims as well as beneficiaries (automakers mention the chip shortage), which is the point of a mechanism test.")
    L.append("- Limits: keyword evidence is a mention, not revenue; foreign private issuers file one 20-F a year, so they qualify only when 6-K "
             "releases also use the theme words; S-1/F-1 prospectuses are excluded, so IPOs enter after their first periodic filings (never before "
             "listing); the curated and industry layers are not PIT; FTS indexes documents as filed, so text inside exhibits counts like the main document.")
    B.DOC.parent.mkdir(exist_ok=True)
    B.DOC.write_text("\n".join(L) + "\n")
    # ---------------- console summary (<= 30 lines)
    yrs = [y for y in (2015, 2017, 2019, 2021, 2023, 2024, 2025) if y in c_sym.columns] + [c_sym.columns[-1]]
    yrs = list(dict.fromkeys(yrs))
    C = ["US members (FTS, PIT) by year-end: theme | " + " ".join(f"{('Q3-' if y == quarters[-1].year else '') + str(y):>7}" for y in yrs)]
    for t in B.THEMES:
        C.append(f"  {t:24s}| " + " ".join(f"{int(c_sym.loc[t, y]):>7}" for y in yrs))
    C.append(f"  {'AI core union (default)':24s}| " + " ".join(f"{core_by_year[y]:>7}" for y in yrs))
    C.append(f"  {'AI union (broad)':24s}| " + " ".join(f"{union_by_year[y]:>7}" for y in yrs))
    C.append("Named names: first entry in the expected theme (verdict)")
    cells = [f"{r.symbol:5s} {SHORT[EXPECT[r.symbol][0]]:7s} {r.entry:7s} {r.verdict}" for _, r in named.iterrows()]
    for i in range(0, len(cells), 2):
        C.append("  " + " | ".join(f"{c:34s}" for c in cells[i:i + 2]))
    return C
