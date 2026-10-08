#!/usr/bin/env python3
"""V1 test 4 - hindsight in the keyword design. Rebuilds the active universe from data/theme_evidence_quarterly.parquet (same rule;
verified identical to the developer's 7-theme file in t1) with subsets of the 7 AI keyword sets, and recomputes universe-vs-market
excess for formation 2016-01..2022-12 (and 2016-2025 for reference). Term-level vocabulary cannot be separated: hits carry the query id,
not the matched any-of term. Writes validation/v1/out/t4_hindsight.json."""
import pandas as pd
from common import ROOT, load_px, quarterly_flags_to_months, summarize, boot_block, dump, CLAIM_START, CLAIM_END, CORE_THEMES

px = load_px()
P = px[(px.m >= CLAIM_START) & (px.m <= CLAIM_END) & px.fwd_ret.notna()]
MK = P[P.floored]; mk = MK.groupby("m").fwd_ret.mean()
q = pd.read_parquet(f"{ROOT}/data/theme_evidence_quarterly.parquet")
END22 = pd.Period("2022-12", "M")
def excess(themes):
    mm = quarterly_flags_to_months(q, themes)
    d = MK.merge(mm, on=["symbol", "m"])
    D = (d.groupby("m").fwd_ret.mean() - mk).dropna()
    n = d.groupby("m").size()
    a = D[D.index <= END22]
    return {"themes": themes, "2016_2022": summarize(a, "+".join(themes) + " 2016-2022"),
            "2016_2025": {"pooled_pp": round(float(D.mean()) * 100, 2), "ci_block12_pp": [round(c * 100, 2) for c in boot_block(D.values)]},
            "ex2025_pp": round(float(D[[p.year != 2025 for p in D.index]].mean()) * 100, 2),
            "members_floored_median_2016_2022": int(n[n.index <= END22].median())}
VOCAB = {  # judgment, documented in docs/VAL_DECISION_v1.md s4
    "ai_buildout_core": "2018-writable: 'data center' + GPU / hyperscale / accelerated computing was the 2016-18 NVDA data-centre story",
    "memory": "2018-writable: DRAM / NAND / HBM (HBM2 shipping 2016; 2017-18 memory super-cycle)",
    "packaging_optics": "mixed: 'advanced packaging', 'optical transceiver' pre-2020; 'CoWoS' bottleneck, 'ABF substrate' shortage, 'co-packaged optics' are 2020-23 vocabulary",
    "capacity": "mixed: 'high-performance computing' generic; 'GPU cloud' 2017+; 'AI cloud' as neocloud language is 2023+",
    "cooling": "words existed; choosing cooling as an AI bottleneck is 2023-24 hindsight (liquid-cooled racks)",
    "power": "words existed; pairing 'data center' with nuclear / gas turbine / transformer is the 2023-24 power-bottleneck narrative",
    "pivot": "hindsight: bitcoin-miner -> HPC/AI-cloud pivots began 2021-24 (CIFR decks 2021, CORZ/IREN/WULF 2023-24)"}
res = {"population": "US floored rows, PIT membership by the developer's rule; excess = members EW minus all floored US names EW",
       "vocab_judgment": VOCAB}
res["full_7"] = excess(CORE_THEMES)
res["pre2020_strict"] = excess(["ai_buildout_core", "memory"])
res["pre2020_lenient"] = excess(["ai_buildout_core", "memory", "packaging_optics", "capacity"])
res["hindsight_only"] = excess(["power", "cooling", "pivot"])
res["single_theme"] = {t: excess([t]) for t in CORE_THEMES}
res["leave_one_theme_out"] = {t: excess([x for x in CORE_THEMES if x != t])["2016_2022"]["pooled_pp"] for t in CORE_THEMES}
# documents per theme per year in the hits file (vocabulary prevalence)
h = pd.read_parquet(f"{ROOT}/data/edgar_fts_hits.parquet", columns=["theme", "qid", "adsh", "file_date"])
h["y"] = pd.to_datetime(h.file_date).dt.year
qmap = {"ai_spec": "ai_buildout_core", "power_": "power"}
def th(qid, theme):
    for k, v in qmap.items():
        if qid.startswith(k): return v
    return theme
h["t"] = [th(a, b) for a, b in zip(h.qid, h.theme)]
pv = h[h.t.isin(CORE_THEMES)].drop_duplicates(["t", "adsh"]).groupby(["t", "y"]).size().unstack(fill_value=0)
res["filings_per_year_by_theme"] = {t: {int(y): int(v) for y, v in pv.loc[t].items() if 2015 <= y <= 2025} for t in pv.index}
p = dump("t4_hindsight.json", res)
for k in ["full_7", "pre2020_strict", "pre2020_lenient", "hindsight_only"]:
    v = res[k]; a = v["2016_2022"]
    print(f"{k:16s} 2016-22 {a['pooled_pp']:6.2f} block {a['ci_block12_pp']} yrs+ {a.get('years_positive')}/{a.get('n_years')} by {a['by_year_pp']} | 16-25 {v['2016_2025']} ex25 {v['ex2025_pp']} n {v['members_floored_median_2016_2022']}")
for t, v in res["single_theme"].items(): print(f"  single {t:18s} 2016-22 {v['2016_2022']['pooled_pp']} {v['2016_2022']['ci_block12_pp']} | 16-25 {v['2016_2025']['pooled_pp']} n {v['members_floored_median_2016_2022']}")
print("LOTO 2016-22", res["leave_one_theme_out"])
print("filings/yr", res["filings_per_year_by_theme"])
print("wrote", p)
