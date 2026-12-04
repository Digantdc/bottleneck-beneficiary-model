#!/usr/bin/env python3
"""
build_theme_universe.py - lane D-U of the Bottleneck Beneficiary Model (BRIEF.md s1, s3, H6).

POINT-IN-TIME theme universe: for every listed name, the month it became a member of the AI build-out themes
(and of the earlier bottleneck cycles used for H6), so back-tests never use hindsight membership.

  US / SEC filers  : SEC EDGAR full-text search (FTS), forms 10-K, 10-Q, 8-K plus the foreign-private-issuer
                     forms 20-F, 40-F, 6-K (NBIS and, until FY2025, IREN file those). A filing counts for a theme
                     when one of its documents matches the theme's phrase query. Membership at a quarter end =
                     >= 2 distinct filings (amendments excluded) in the trailing 4 calendar quarters; entry =
                     the first such quarter end; exit = the first quarter end at which the rule fails again.
  non-US           : industry strings from sp500-dashboard/data/universe.csv (lane P's provisional list), entry =
                     first month in the Cockpit panel (data/ohlcv.parquet). NOT point-in-time (pit = False).
  curated          : research/R1_beneficiaries.csv via merge_curated(); NOT point-in-time (pit = False).

Run (detached-friendly; every FTS response is cached under data/edgar_fts/, so reruns are free):
  cd ~/"Trading View/bottleneck-beneficiary-model"
  source ../sp500-dashboard/pipeline/env.sh            # SEC_CONTACT -> SEC User-Agent (fair-access rule)
  nohup python3 code/build_theme_universe.py > state/du_build.log 2>&1 &
  cat state/du_build.done                               # written last, JSON summary
Flags: --plan (fetch first pages only, print the request estimate) | --offline (cache only) |
       --max-requests N (network budget, default 3000) | --end YYYY-MM-DD (extend; only new windows are fetched)
Outputs: data/theme_universe_pit.parquet (spells), data/theme_evidence_quarterly.parquet (counts panel),
         data/edgar_fts_hits.parquet (document hits), data/theme_universe_pit_unmapped.parquet (CIK spells with
         no current Cockpit symbol: delisted/acquired names, kept for survivorship work), docs/THEME_UNIVERSE.md.
No Yahoo, no paid API, no model fitting. <= 5 requests/second, single thread.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
TVROOT = REPO.parent
CACHE = REPO / "data" / "edgar_fts"
OUT_SPELLS = REPO / "data" / "theme_universe_pit.parquet"
OUT_PANEL = REPO / "data" / "theme_evidence_quarterly.parquet"
OUT_HITS = REPO / "data" / "edgar_fts_hits.parquet"
OUT_UNMAPPED = REPO / "data" / "theme_universe_pit_unmapped.parquet"
DOC = REPO / "docs" / "THEME_UNIVERSE.md"
STATE = REPO / "state"
DONE = STATE / "du_build.done"
PROGRESS = STATE / "du_progress.json"
UNIVERSE = TVROOT / "sp500-dashboard" / "data" / "universe.csv"
OHLCV = TVROOT / "sp500-dashboard" / "data" / "ohlcv.parquet"
SEC_FACTS = TVROOT / "growth-model" / "data" / "sec_facts_wide.parquet"
R1_CSV = REPO / "research" / "R1_beneficiaries.csv"
SUBMISSIONS_ZIP = TVROOT / "growth-model" / "data" / "edgar" / "submissions.zip"   # SEC bulk submissions (local, read-only)

FTS_URL = "https://efts.sec.gov/LATEST/search-index"
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
START, END_DEFAULT = "2015-01-01", "2026-10-07"   # END fixed for cache stability (yesterday at build time)
FORMS = ["10-K", "10-Q", "8-K", "20-F", "40-F", "6-K"]
PAGE = 100                       # FTS page size (fixed by the service)
MAX_WINDOW_HITS = 9000           # service returns at most 10,000 hits per query; split windows above this
MIN_INTERVAL = 0.2               # 5 requests/second (brief cap 8/s, SEC fair-access cap 10/s)
MIN_FILINGS, WINDOW_Q = 2, 4     # membership: >= 2 filings in the trailing 4 quarters
GAP_TOLERANCE = 0.005            # accept (and record) a window up to 0.5% / 2 documents short; refetch above that

# ---------------------------------------------------------------------------------------------------------------
# Keyword sets. FTS facts verified 2026-10-08 (see docs): case-insensitive; NO stemming ("data center" does not match
# "data centers", so plurals are explicit); implicit AND between terms; a capitalised OR joins terms into ONE
# any-of group (a second OR group is merged into the first, so "A OR B C OR D" means any of A,B,C,D); NEAR() does
# not work with phrases. Hence "anchor AND (any of group)" queries, one query per anchor spelling.
# ---------------------------------------------------------------------------------------------------------------
DC_ANCHORS = {"dc": '"data center"', "dcs": '"data centers"', "dcx": '"datacenter"', "dcxs": '"datacenters"'}
AI_BROAD = ['"artificial intelligence"', '"generative AI"']
AI_SPEC = ['"hyperscale"', '"hyperscaler"', '"hyperscalers"', '"GPU"', '"GPUs"', '"accelerated computing"']
POWER = ['"power purchase agreement"', '"power purchase agreements"', '"gas turbine"', '"gas turbines"', '"nuclear"',
         '"fuel cell"', '"fuel cells"', '"transformer"', '"transformers"']
CAPACITY = ['"AI cloud"', '"GPU cloud"', '"high-performance computing"']


def orq(terms):
    return " OR ".join(terms)


THEMES = {  # theme -> (cycle, label, definition as briefed)
    "ai_buildout": ("ai", "AI build-out", '"data center" + ("artificial intelligence" | "generative AI" | "hyperscaler" | "GPU" | "accelerated computing")'),
    "ai_buildout_core": ("ai", "AI build-out, specific co-terms only", 'derived: ai_buildout filings matched by "data center" + ("hyperscale(r)" | "GPU" | "accelerated computing")'),
    "power": ("ai", "Power for data centres", '"data center" + ("power purchase agreement" | "gas turbine" | "nuclear" | "fuel cell" | "transformer")'),
    "memory": ("ai", "Memory", '"HBM" | "high bandwidth memory" | "NAND" | "DRAM"'),
    "packaging_optics": ("ai", "Packaging / optics", '"CoWoS" | "advanced packaging" | "ABF substrate" | "optical transceiver" | "co-packaged optics"'),
    "cooling": ("ai", "Cooling", '"liquid cooling" | "direct-to-chip" | "immersion cooling"'),
    "capacity": ("ai", "AI capacity (cloud/HPC)", '"AI cloud" | "GPU cloud" | "high-performance computing"'),
    "pivot": ("ai", "Pivot (capacity + crypto)", 'capacity phrases + ("bitcoin" | "mining")'),
    "crypto_mining_2017": ("h6", "2017-18 crypto-mining GPUs", '"cryptocurrency mining"'),
    "memory_pricing_2017": ("h6", "2017-18 memory pricing", '"memory pricing" (+ DRAM/NAND/memory price variants)'),
    "5g_2019": ("h6", "2019-21 5G", '"5G"'),
    "ev_2019": ("h6", "2019-21 electric vehicles", '"electric vehicle"'),
    "solar_2019": ("h6", "2019-21 solar", '"solar"'),
    "semi_shortage_2021": ("h6", "2021-22 semiconductor shortage", '"semiconductor shortage" (+ "chip shortage")'),
    "supply_constraints_2021": ("h6", "2021-22 supply-chain constraints", '"supply chain constraints"'),
}
AI_THEMES = [t for t, v in THEMES.items() if v[0] == "ai"]
DERIVED_THEMES = {"ai_buildout_core": ("ai_buildout", "spec")}   # theme -> (parent theme, filing flag); no extra requests
# Recommended default universe (PIT): every AI-era theme except the broad ai_buildout, whose "artificial intelligence" /
# "generative AI" co-terms also admit AI ADOPTERS that run data centres (software, pharma, banks); ai_buildout_core
# (hyperscale(r)/GPU/accelerated-computing co-terms) stands in for it. The broad union stays available.
AI_CORE_THEMES = [t for t in AI_THEMES if t != "ai_buildout"]
H6_THEMES = [t for t, v in THEMES.items() if v[0] == "h6"]

QUERIES: dict[str, dict] = {}


def _add(qid, theme, q):
    QUERIES[qid] = {"theme": theme, "q": q}


for _slug, _anchor in DC_ANCHORS.items():
    _add(f"ai_broad_{_slug}", "ai_buildout", f"{_anchor} {orq(AI_BROAD)}")
    _add(f"ai_spec_{_slug}", "ai_buildout", f"{_anchor} {orq(AI_SPEC)}")
    _add(f"power_{_slug}", "power", f"{_anchor} {orq(POWER)}")
_add("memory", "memory", orq(['"HBM"', '"high bandwidth memory"', '"NAND"', '"DRAM"']))
_add("packaging_optics", "packaging_optics", orq(['"CoWoS"', '"advanced packaging"', '"ABF substrate"', '"ABF substrates"',
                                                  '"optical transceiver"', '"optical transceivers"', '"co-packaged optics"']))
_add("cooling", "cooling", orq(['"liquid cooling"', '"direct-to-chip"', '"immersion cooling"']))
_add("capacity", "capacity", orq(CAPACITY))
_add("pivot_bitcoin", "pivot", f'"bitcoin" {orq(CAPACITY)}')
_add("pivot_mining", "pivot", f'"mining" {orq(CAPACITY)}')
_add("crypto_mining_2017", "crypto_mining_2017", '"cryptocurrency mining"')
_add("memory_pricing_2017", "memory_pricing_2017", orq(['"memory pricing"', '"DRAM pricing"', '"NAND pricing"', '"memory prices"',
                                                        '"DRAM prices"', '"NAND prices"']))
_add("5g_2019", "5g_2019", '"5G"')
_add("ev_2019", "ev_2019", orq(['"electric vehicle"', '"electric vehicles"']))
_add("solar_2019", "solar_2019", '"solar"')
_add("semi_shortage_2021", "semi_shortage_2021", orq(['"semiconductor shortage"', '"semiconductor shortages"', '"chip shortage"',
                                                      '"chip shortages"']))
_add("supply_constraints_2021", "supply_constraints_2021", orq(['"supply chain constraints"', '"supply chain constraint"']))

# Non-US industry strings (lane P's provisional list, verbatim) -> theme
INDUSTRY_GROUPS = {
    "semiconductors": ["Semiconductors"],
    "semi_equipment_materials": ["Semiconductor Equipment & Materials", "Semiconductor Materials & Equipment", "Electronic Production Equipment"],
    "electronic_components": ["Electronic Components", "Electronic Manufacturing Services"],
    "computer_hardware_storage": ["Computer Processing Hardware", "Computer Peripherals", "Computer Hardware", "Technology Hardware, Storage & Peripherals"],
    "communication_equipment": ["Telecommunications Equipment", "Computer Communications", "Communications Equipment", "Communication Equipment"],
    "electrical_equipment": ["Electrical Products", "Electrical Equipment & Parts", "Electrical Components & Equipment", "Heavy Electrical Equipment"],
    "ipp_renewables": ["Alternative Power Generation", "Independent Power Producers & Energy Traders", "Utilities - Independent Power Producers",
                       "Utilities - Renewable", "Solar"],
    "data_centre_reits": ["Data Center REITs"],
    "it_infrastructure_software_hosting": ["Software - Infrastructure", "Systems Software", "Internet Services & Infrastructure", "Data Processing Services"],
}
GROUP_THEME = {g: ("power" if g in ("electrical_equipment", "ipp_renewables") else "ai_buildout") for g in INDUSTRY_GROUPS}
INDUSTRY_THEME = {s: (GROUP_THEME[g], g) for g, ss in INDUSTRY_GROUPS.items() for s in ss}

# Predecessor CIKs: a re-domiciled issuer gets a NEW CIK while its ticker and price history continue, so its earlier
# filings would otherwise map to no symbol. Verified 2026-10-08 in the SEC bulk submissions file (name, first..last filing):
# MRVL: Marvell Technology Group Ltd 1058057 (..2021-05-10) -> Marvell Technology, Inc. 1835632 (2020-12-22..)
# AVGO: Avago Technologies Ltd 1441634 (..2017-02-14) -> Broadcom Ltd/Pte 1649338 (2015-07-29..2019-02-08) -> Broadcom Inc. 1730168 (2018-02-06..)
# HUT : Hut 8 Mining Corp. 1731805 (2018-02-22..2023-12-11) -> Hut 8 Corp. 1964789 (2023-02-07..)
# Further links are added automatically only on an exact normalised-name match with tight succession (see
# predecessor_links); every link is listed in docs/THEME_UNIVERSE.md s7.
MANUAL_PREDECESSORS = {"MRVL": [1058057], "AVGO": [1441634, 1649338], "HUT": [1731805]}
# Name matches that are NOT the same security: today's FUN is ex-Cedar Fair (price history), the old Six Flags was SIX.
NOT_PREDECESSORS = {("FUN", 701374)}
LEGAL_TOKENS = {"INC", "INCORPORATED", "CORP", "CORPORATION", "CO", "COMPANY", "LTD", "LIMITED", "PLC", "LLC", "LP", "NV",
                "SA", "SPA", "AG", "SE", "HOLDINGS", "HOLDING", "GROUP", "PTE", "BV", "AB", "ASA", "OYJ", "KK"}
SUCCESSION_DAYS = 400            # predecessor's last filing within ~13 months of the successor's first filing

# R1 segment (research/R1_beneficiaries.csv) -> theme; first matching prefix wins, default ai_buildout
SEGMENT_THEME = [("memory-", "memory"), ("hbm-", "memory"), ("storage-", "memory"), ("substrate-memory", "memory"),
                 ("substrate-", "packaging_optics"), ("packaging-", "packaging_optics"), ("foundry-packaging", "packaging_optics"),
                 ("optics-", "packaging_optics"), ("cooling", "cooling"), ("power-", "power"), ("grid-", "power"),
                 ("neocloud", "capacity"), ("miner-pivot", "pivot")]

def log(msg):
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)


def segment_theme(seg: str) -> str:
    s = str(seg or "").strip().lower()
    for pre, th in SEGMENT_THEME:
        if s.startswith(pre):
            return th
    return "ai_buildout"


# ---------------------------------------------------------------------------------------------------------------
# FTS client: cached, rate-limited, retrying
# ---------------------------------------------------------------------------------------------------------------
class CacheMiss(Exception):
    pass


class BudgetExceeded(Exception):
    pass


def qdir(qid: str) -> Path:
    h = hashlib.sha1((QUERIES[qid]["q"] + "|" + ",".join(FORMS)).encode()).hexdigest()[:8]
    return CACHE / f"{qid}__{h}"


def cache_path(qid: str, start: str, end: str, frm: int) -> Path:
    return qdir(qid) / f"{start}_{end}_p{frm:05d}.json.gz"


def fts_params(q: str, start: str, end: str, frm: int) -> dict:
    p = {"q": q, "dateRange": "custom", "startdt": start, "enddt": end, "forms": ",".join(FORMS)}
    if frm:
        p["from"] = frm
    return p


class Fetcher:
    def __init__(self, offline=False, budget=3000):
        self.offline, self.budget = offline, budget
        self.n_net = self.n_cache = 0
        self._last = 0.0
        self._ua = None
        self._ctx = None

    def _setup(self):
        if self._ua is None:
            contact = os.environ.get("SEC_CONTACT", "").strip()
            if not contact:
                raise SystemExit("SEC_CONTACT not set - source sp500-dashboard/pipeline/env.sh first (SEC fair-access User-Agent)")
            self._ua = f"bottleneck-beneficiary-model/0.1 ({contact})"
            try:
                import certifi
                self._ctx = ssl.create_default_context(cafile=certifi.where())
            except Exception:  # noqa: BLE001
                self._ctx = ssl.create_default_context()

    def http_json(self, url: str) -> dict:
        if self.offline:
            raise CacheMiss(url)
        if self.n_net >= self.budget:
            raise BudgetExceeded(f"network budget {self.budget} reached")
        self._setup()
        req = urllib.request.Request(url, headers={"User-Agent": self._ua, "Accept-Encoding": "gzip"})
        waits = [2, 5, 10, 20, 40, 60]
        for att in range(len(waits) + 1):
            dt = time.time() - self._last
            if dt < MIN_INTERVAL:
                time.sleep(MIN_INTERVAL - dt)
            self._last = time.time()
            self.n_net += 1
            try:
                with urllib.request.urlopen(req, timeout=90, context=self._ctx) as r:
                    b = r.read()
                    if r.headers.get("Content-Encoding") == "gzip":
                        b = gzip.decompress(b)
                return json.loads(b)
            except urllib.error.HTTPError as ex:
                if ex.code in (403, 429):
                    log(f"HTTP {ex.code} (rate limit?) - pausing 600 s")
                    time.sleep(600)
                elif ex.code < 500:
                    raise
                if att == len(waits):
                    raise
                time.sleep(waits[att])
            except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as ex:
                if att == len(waits):
                    raise
                log(f"network error {type(ex).__name__}: retry in {waits[att]} s")
                time.sleep(waits[att])
        raise RuntimeError("unreachable")

    def page(self, qid: str, start: str, end: str, frm: int, refresh=False) -> dict:
        cp = cache_path(qid, start, end, frm)
        if cp.exists() and not refresh:
            self.n_cache += 1
            with gzip.open(cp, "rt") as fh:
                return json.load(fh)["response"]
        url = FTS_URL + "?" + urllib.parse.urlencode(fts_params(QUERIES[qid]["q"], start, end, frm), quote_via=urllib.parse.quote)
        resp = self.http_json(url)
        if "hits" not in resp:
            raise RuntimeError(f"unexpected FTS response for {qid} {start}..{end} from={frm}: {str(resp)[:200]}")
        cp.parent.mkdir(parents=True, exist_ok=True)
        tmp = cp.with_suffix(".tmp")
        with gzip.open(tmp, "wt") as fh:
            json.dump({"qid": qid, "q": QUERIES[qid]["q"], "forms": FORMS, "start": start, "end": end, "from": frm,
                       "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "response": resp}, fh)
        os.replace(tmp, cp)
        return resp


def year_windows(start: str, end: str):
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    out = []
    for y in range(s.year, e.year + 1):
        a, b = max(s, pd.Timestamp(f"{y}-01-01")), min(e, pd.Timestamp(f"{y}-12-31"))
        if a <= b:
            out.append((a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d")))
    return out


def split_window(start: str, end: str):
    """Year -> calendar quarters -> calendar months -> halves (clipped to [start, end])."""
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    days = (e - s).days
    freq = "QS" if days > 120 else ("MS" if days > 40 else None)
    if freq is None:
        mid = s + (e - s) / 2
        return [(s.strftime("%Y-%m-%d"), mid.strftime("%Y-%m-%d")), ((mid + pd.Timedelta(days=1)).strftime("%Y-%m-%d"), e.strftime("%Y-%m-%d"))]
    starts = [s] + [d for d in pd.date_range(s, e, freq=freq) if d > s]
    out = []
    for i, a in enumerate(starts):
        b = (starts[i + 1] - pd.Timedelta(days=1)) if i + 1 < len(starts) else e
        out.append((a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d")))
    return out


def total_of(resp):
    t = resp["hits"]["total"]
    return int(t["value"]), t.get("relation", "eq")


def resolve_windows(f: Fetcher, qid: str, start: str, end: str, plan: list):
    """Depth-first: fetch page 0; split while the window holds >= MAX_WINDOW_HITS. Appends (start, end, total)."""
    r0 = f.page(qid, start, end, 0)
    n, rel = total_of(r0)
    if n >= MAX_WINDOW_HITS or rel != "eq":
        for a, b in split_window(start, end):
            resolve_windows(f, qid, a, b, plan)
    else:
        plan.append((start, end, n))


def _unique(resps) -> int:
    return len({h["_id"] for r in resps for h in r["hits"]["hits"]})


def fetch_window(f: Fetcher, qid: str, start: str, end: str, n: int, depth: int = 0):
    """All pages of one window, with a completeness check on unique document ids (relevance-sorted deep paging over
    a replicated index can repeat or drop a tied document at a page boundary). A window short by more than
    GAP_TOLERANCE is re-read as calendar sub-windows (quarters, then months): fewer pages each, less drift.
    Returns (responses, n_unique, n_total)."""
    resps = [f.page(qid, start, end, frm) for frm in range(0, max(n, 1), PAGE)]
    k = _unique(resps)
    if k < n and (n - k) > max(2, GAP_TOLERANCE * n) and depth == 0:
        subs = split_window(start, end)
        if len(subs) > 1:
            out = []
            for a, b in subs:
                nn, _ = total_of(f.page(qid, a, b, 0))
                rs, _, _ = fetch_window(f, qid, a, b, nn, depth + 1)
                out.extend(rs)
            k2 = _unique(out)
            log(f"  {qid} {start}..{end}: {k}/{n} unique in one window -> {k2}/{n} via {len(subs)} sub-windows")
            if k2 >= k:
                return out, k2, n
    return resps, k, n


# ---------------------------------------------------------------------------------------------------------------
# Parsing and membership (pure functions, unit-tested)
# ---------------------------------------------------------------------------------------------------------------
CIK_RE = re.compile(r"\(CIK (\d+)\)")
TICK_RE = re.compile(r"\(([A-Z0-9.\-, ]+)\)\s+\(CIK")


def hit_rows(qid: str, theme: str, resp: dict):
    for h in resp["hits"]["hits"]:
        s = h.get("_source", {})
        adsh = s.get("adsh") or h["_id"].split(":")[0]
        names = {}
        for dn in s.get("display_names") or []:
            m = CIK_RE.search(dn)
            if m:
                names[int(m.group(1))] = dn
        sics = s.get("sics") or [None]
        for c in s.get("ciks") or []:
            cik = int(c)
            yield {"qid": qid, "theme": theme, "doc_id": h["_id"], "adsh": adsh, "cik": cik, "form": s.get("form"),
                   "root_form": (s.get("root_forms") or [None])[0], "file_type": s.get("file_type"),
                   "file_date": s.get("file_date"), "sic": sics[0], "display_name": names.get(cik)}


def filings_from_hits(hits: pd.DataFrame) -> pd.DataFrame:
    """Document hits -> distinct (theme, cik, filing). Amendments (form ending /A) are excluded so a 10-K and its
    10-K/A do not count twice. 'spec' marks AI filings matched by the specific co-terms (hyperscaler/GPU/...)."""
    h = hits[~hits["form"].fillna("").str.upper().str.endswith("/A")].copy()
    h["spec"] = h["qid"].str.startswith("ai_spec")
    h["press"] = h["root_form"].isin(["8-K", "6-K"])
    g = h.groupby(["theme", "cik", "adsh"], as_index=False).agg(file_date=("file_date", "min"), form=("root_form", "first"),
                                                                 spec=("spec", "max"), press=("press", "max"))
    g["file_date"] = pd.to_datetime(g["file_date"])
    extra = [g[(g["theme"] == parent) & g[flag]].assign(theme=t) for t, (parent, flag) in DERIVED_THEMES.items()]
    return pd.concat([g] + extra, ignore_index=True)


def quarter_index(start: str, end: str):
    """Calendar quarters from start's quarter to the last quarter that ENDS on or before `end`."""
    q0, q1 = pd.Period(start, "Q"), pd.Period(end, "Q")
    if pd.Timestamp(end).normalize() < q1.end_time.normalize():
        q1 = q1 - 1
    return pd.period_range(q0, q1, freq="Q")


def rolling_counts(C: np.ndarray, window=WINDOW_Q) -> np.ndarray:
    cs = np.cumsum(C, axis=1)
    R = cs.copy()
    R[:, window:] = cs[:, window:] - cs[:, :-window]
    return R


def spells_from_row(member: np.ndarray):
    """Boolean membership by quarter -> list of (entry_idx, exit_idx or None); exit_idx = first non-member quarter."""
    out, i, n = [], 0, len(member)
    while i < n:
        if member[i]:
            j = i
            while j < n and member[j]:
                j += 1
            out.append((i, j if j < n else None))
            i = j
        else:
            i += 1
    return out


def qmonth(p: pd.Period) -> str:
    return p.asfreq("M", "end").strftime("%Y-%m")


def build_membership(filings: pd.DataFrame, quarters: pd.PeriodIndex, min_filings=MIN_FILINGS, window=WINDOW_Q, key="cik"):
    """Membership per (theme, key) where key is 'cik' (one filer) or 'symbol' (current CIK + predecessor CIKs).
    Returns (panel, spells): panel = (theme, key, quarter, quarter_end, n_filings, n_last4q, n_press_last4q,
    n_spec_last4q, member) for quarters with any trailing evidence; spells = (theme, key, entry_q, exit_q,
    entry_month, exit_month, evidence_at_entry, evidence_count_last4q, press_last4q, spec_last4q, left_censored,
    first_hit_date)."""
    f = filings.drop_duplicates(["theme", key, "adsh"]).copy()
    f["q"] = f["file_date"].dt.to_period("Q")
    f = f[f["q"].isin(quarters)]
    panel_parts, spell_rows = [], []
    qpos = {q: i for i, q in enumerate(quarters)}
    warmup_end = quarters[min(window - 1, len(quarters) - 1)]
    for theme, ft in f.groupby("theme", sort=True):
        ciks = np.sort(ft[key].unique())
        cpos = {c: i for i, c in enumerate(ciks)}
        shape = (len(ciks), len(quarters))
        mats = {}
        for col, mask in (("n", None), ("press", "press"), ("spec", "spec")):
            sub = ft if mask is None else ft[ft[mask]]
            cnt = sub.groupby([key, "q"]).size()
            M = np.zeros(shape, dtype=np.int32)
            if len(cnt):
                ri = np.array([cpos[c] for c in cnt.index.get_level_values(0)])
                qi = np.array([qpos[q] for q in cnt.index.get_level_values(1)])
                M[ri, qi] = cnt.to_numpy()
            mats[col] = M
        R = rolling_counts(mats["n"], window)
        Rp, Rs = rolling_counts(mats["press"], window), rolling_counts(mats["spec"], window)
        member = R >= min_filings
        first_hit = ft.groupby(key)["file_date"].min()
        keep = (R > 0)
        ri, qi = np.nonzero(keep)
        panel_parts.append(pd.DataFrame({"theme": theme, key: ciks[ri], "quarter": [str(quarters[j]) for j in qi],
                                         "quarter_end": [qmonth(quarters[j]) for j in qi], "n_filings": mats["n"][ri, qi],
                                         "n_last4q": R[ri, qi], "n_press_last4q": Rp[ri, qi], "n_spec_last4q": Rs[ri, qi],
                                         "member": member[ri, qi]}))
        for r in np.flatnonzero(member.any(axis=1)):
            for a, b in spells_from_row(member[r]):
                last = (b - 1) if b is not None else len(quarters) - 1
                kv = ciks[r].item() if hasattr(ciks[r], "item") else ciks[r]
                spell_rows.append({"theme": theme, key: kv, "entry_q": str(quarters[a]),
                                   "exit_q": (str(quarters[b]) if b is not None else None),
                                   "entry_month": qmonth(quarters[a]), "exit_month": (qmonth(quarters[b]) if b is not None else None),
                                   "evidence_at_entry": int(R[r, a]), "evidence_count_last4q": int(R[r, last]),
                                   "press_last4q": int(Rp[r, last]), "spec_last4q": int(Rs[r, last]),
                                   "left_censored": bool(quarters[a] <= warmup_end),
                                   "first_hit_date": first_hit[ciks[r]].strftime("%Y-%m-%d")})
    panel = pd.concat(panel_parts, ignore_index=True) if panel_parts else pd.DataFrame()
    return panel, pd.DataFrame(spell_rows)


# ---------------------------------------------------------------------------------------------------------------
# Symbol mapping, panel first months, non-US industry rows, curated merge
# ---------------------------------------------------------------------------------------------------------------
def load_universe():
    u = pd.read_csv(UNIVERSE, usecols=["symbol", "name", "industry", "region", "lists"]).drop_duplicates("symbol")
    return u


def company_tickers(f: Fetcher) -> pd.DataFrame:
    """SEC company_tickers.json (one request, cached): current ticker -> CIK, used where sec_facts_wide has no CIK."""
    cp = CACHE / "company_tickers.json.gz"
    if cp.exists():
        with gzip.open(cp, "rt") as fh:
            d = json.load(fh)["response"]
    else:
        d = f.http_json(TICKERS_URL)
        cp.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(cp.with_suffix(".tmp"), "wt") as fh:
            json.dump({"url": TICKERS_URL, "fetched_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "response": d}, fh)
        os.replace(cp.with_suffix(".tmp"), cp)
    rows = [{"symbol": str(v["ticker"]).upper(), "cik": int(v["cik_str"])} for v in d.values()]
    return pd.DataFrame(rows)


def symbol_cik_map(universe: pd.DataFrame, tick: pd.DataFrame | None) -> pd.DataFrame:
    """One CIK per Cockpit symbol: growth-model sec_facts_wide first (symbol, cik only), SEC company_tickers.json
    for symbols it lacks. Returns symbol, cik, market, name, industry, map_source."""
    import pyarrow.parquet as pq
    sf = pq.read_table(SEC_FACTS, columns=["symbol", "cik"]).to_pandas().drop_duplicates()
    sf = sf.drop_duplicates("symbol").assign(map_source="sec_facts_wide")
    m = sf[sf["symbol"].isin(universe["symbol"])]
    if tick is not None and len(tick):
        t = tick.drop_duplicates("symbol")
        t = t[t["symbol"].isin(universe["symbol"]) & ~t["symbol"].isin(m["symbol"])].assign(map_source="company_tickers")
        m = pd.concat([m, t], ignore_index=True)
    m = m.merge(universe.rename(columns={"region": "market"})[["symbol", "market", "name", "industry"]], on="symbol", how="left")
    return m


def panel_first_month() -> pd.Series:
    import pyarrow.parquet as pq
    t = pq.read_table(OHLCV, columns=["symbol", "date"])
    g = t.group_by("symbol").aggregate([("date", "min")]).to_pandas()
    return pd.Series(pd.to_datetime(g["date_min"]).dt.strftime("%Y-%m").to_numpy(), index=g["symbol"].to_numpy())


def industry_rows(universe: pd.DataFrame, first_month: pd.Series) -> pd.DataFrame:
    nu = universe[(universe["region"] != "US") & universe["industry"].isin(INDUSTRY_THEME)].copy()
    nu["theme"] = nu["industry"].map(lambda s: INDUSTRY_THEME[s][0])
    nu["detail"] = nu["industry"].map(lambda s: f"industry:{INDUSTRY_THEME[s][1]}:{s}")
    return pd.DataFrame({"symbol": nu["symbol"], "market": nu["region"], "theme": nu["theme"],
                         "entry_month": nu["symbol"].map(first_month), "exit_month": None, "source": "industry",
                         "evidence_count_last4q": pd.NA, "cik": pd.NA, "name": nu["name"], "industry": nu["industry"],
                         "pit": False, "left_censored": True, "evidence_at_entry": pd.NA, "first_hit_date": None,
                         "detail": nu["detail"]})


def merge_curated(spells: pd.DataFrame, path: Path = R1_CSV, first_month: pd.Series | None = None,
                  universe: pd.DataFrame | None = None, asof_month: str | None = None) -> pd.DataFrame:
    """Merge a curated beneficiary list (lane R1 format: ticker, market, company, segment, ...; also accepts
    symbol/theme/entry_month columns) into the spell table as source='curated', pit=False.
    Rules: theme = column `theme` if given, else mapped from `segment` (SEGMENT_THEME). A curated (symbol, theme)
    already present (fts or industry) is not duplicated. Non-US names enter at their first Cockpit panel month (the
    brief's non-US rule). US names, which have the PIT FTS method, are added only when FTS gives them NO AI-era spell,
    and enter at `asof_month` (the curation month), so curated hindsight never leaks into US back-tests.
    Unknown tickers (not in universe.csv) are skipped and reported."""
    if not Path(path).exists():
        log(f"curated list {path} not found - skipped")
        return spells
    c = pd.read_csv(path)
    c = c.rename(columns={"ticker": "symbol"}) if "symbol" not in c.columns else c
    if "theme" not in c.columns:
        c["theme"] = c.get("segment", pd.Series([""] * len(c))).map(segment_theme)
    asof_month = asof_month or datetime.now().strftime("%Y-%m")
    uni = universe.set_index("symbol") if universe is not None else None
    have = set(zip(spells["symbol"], spells["theme"]))
    fts_ai_us = set(spells.loc[(spells["source"] == "fts") & spells["theme"].isin(AI_THEMES), "symbol"])
    rows, skipped = [], []
    for _, r in c.iterrows():
        sym, th = str(r["symbol"]).strip(), r["theme"]
        if uni is not None and sym not in uni.index:
            skipped.append(sym)
            continue
        mkt = (uni.loc[sym, "region"] if uni is not None else r.get("market"))
        if (sym, th) in have:
            continue
        if mkt == "US":
            if sym in fts_ai_us:
                continue
            entry = r["entry_month"] if "entry_month" in c.columns and pd.notna(r.get("entry_month")) else asof_month
        else:
            entry = (r["entry_month"] if "entry_month" in c.columns and pd.notna(r.get("entry_month"))
                     else (first_month.get(sym) if first_month is not None else None))
        have.add((sym, th))
        rows.append({"symbol": sym, "market": mkt, "theme": th, "entry_month": entry, "exit_month": None, "source": "curated",
                     "evidence_count_last4q": pd.NA, "cik": pd.NA, "name": r.get("company", None),
                     "industry": (uni.loc[sym, "industry"] if uni is not None else None), "pit": False,
                     "left_censored": mkt != "US", "evidence_at_entry": pd.NA, "first_hit_date": None,
                     "detail": f"curated:{r.get('segment', '')}"})
    if skipped:
        log(f"curated: {len(skipped)} tickers not in universe.csv skipped: {sorted(set(skipped))}")
    log(f"curated: +{len(rows)} rows from {Path(path).name}")
    return pd.concat([spells, pd.DataFrame(rows)], ignore_index=True) if rows else spells


def cik_spans(ciks, path: Path = SUBMISSIONS_ZIP) -> dict:
    """CIK -> {name, first, last} EDGAR filing dates (any form) from the local SEC bulk submissions zip."""
    import zipfile
    out = {}
    if not Path(path).exists():
        log(f"submissions zip not found ({path}); predecessor detection limited to the manual map")
        return out
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        for c in ciks:
            n = f"CIK{int(c):010d}.json"
            if n not in names:
                continue
            d = json.loads(z.read(n))
            fl = d.get("filings", {})
            rec = list(fl.get("recent", {}).get("filingDate", []))
            firsts = rec + [x.get("filingFrom") for x in fl.get("files", []) if x.get("filingFrom")]
            lasts = rec + [x.get("filingTo") for x in fl.get("files", []) if x.get("filingTo")]
            if firsts:
                out[int(c)] = {"name": d.get("name"), "first": min(firsts), "last": max(lasts)}
    return out


def norm_name(name) -> str:
    """'Marvell Technology, Inc.  (MRVL)  (CIK 0001835632)' and 'MARVELL TECHNOLOGY GROUP LTD' -> 'MARVELL TECHNOLOGY'."""
    s = re.sub(r"\(.*?\)", " ", str(name or "").upper())
    s = s.split("/")[0].replace("&", " AND ")
    s = re.sub(r"[.,']", "", s)
    toks = re.sub(r"[^A-Z0-9 ]", " ", s).split()
    while toks and toks[-1] in LEGAL_TOKENS:
        toks.pop()
    if toks and toks[0] == "THE":
        toks = toks[1:]
    return " ".join(toks)


def predecessor_links(smap: pd.DataFrame, hits: pd.DataFrame, first_month: pd.Series, spans: dict | None = None):
    """Link pre-reorganisation CIKs to today's symbol. A US symbol is FLAGGED when its price history starts > 6 months
    before its current CIK's first EDGAR filing. Links: MANUAL_PREDECESSORS, plus FTS filers with no current symbol
    whose normalised name equals the flagged company's (>= 5 characters) and whose last EDGAR filing falls within
    SUCCESSION_DAYS of the current CIK's first filing (and whose first filing precedes it). Returns (links, flagged)."""
    us = smap[smap["market"] == "US"].copy()
    h = hits.dropna(subset=["file_date"]).copy()
    h["file_date"] = pd.to_datetime(h["file_date"])
    agg = h.groupby("cik").agg(first=("file_date", "min"), last=("file_date", "max"), name=("display_name", "last"))
    unm = agg[~agg.index.isin(smap["cik"])].copy()
    unm["norm"] = unm["name"].map(norm_name)
    manual = {int(c) for v in MANUAL_PREDECESSORS.values() for c in v}
    read_spans = spans is None
    if read_spans:
        spans = cik_spans(set(us["cik"].astype(int)) | manual)
    us["cik_first_filing"] = us["cik"].map(lambda c: spans.get(int(c), {}).get("first"))
    us["panel_first_month"] = us["symbol"].map(first_month)
    pf = pd.to_datetime(us["panel_first_month"], format="%Y-%m", errors="coerce")
    cf = pd.to_datetime(us["cik_first_filing"], errors="coerce")
    flagged = us[(pf.notna() & cf.notna() & (pf < cf - pd.DateOffset(months=6))) | us["symbol"].isin(MANUAL_PREDECESSORS)].copy()
    cur_names = h.sort_values("file_date").groupby("cik")["display_name"].last()
    flagged["norm"] = [norm_name(cur_names.get(c) or spans.get(int(c), {}).get("name") or nm)
                       for c, nm in zip(flagged["cik"], flagged["name"])]
    if read_spans:   # second pass: spans only for unmapped filers whose name matches a flagged company
        spans.update(cik_spans(set(unm[unm["norm"].isin(set(flagged["norm"]))].index.astype(int))))
    by_norm = unm.groupby("norm").groups
    rows = []
    for _, r in flagged.iterrows():
        start = pd.Timestamp(r["cik_first_filing"]) if pd.notna(r["cik_first_filing"]) else None
        cands = {int(pc): "manual (verified in SEC submissions)" for pc in MANUAL_PREDECESSORS.get(r["symbol"], [])}
        nn = r["norm"]
        if len(nn) >= 5 and start is not None:
            for pc in by_norm.get(nn, []):
                sp = spans.get(int(pc))
                if not sp:
                    continue
                last, first = pd.Timestamp(sp["last"]), pd.Timestamp(sp["first"])
                if (r["symbol"], int(pc)) in NOT_PREDECESSORS:
                    continue
                if first < start and abs((last - start).days) <= SUCCESSION_DAYS:
                    cands.setdefault(int(pc), f"same name '{nn}' + succession (last filing {sp['last']})")
        for pc, why in cands.items():
            a = agg.loc[pc] if pc in agg.index else None
            rows.append({"symbol": r["symbol"], "cik": int(r["cik"]), "pred_cik": int(pc),
                         "pred_name": (a["name"] if a is not None else spans.get(pc, {}).get("name")),
                         "pred_first_hit": (a["first"].strftime("%Y-%m-%d") if a is not None else None),
                         "pred_last_hit": (a["last"].strftime("%Y-%m-%d") if a is not None else None), "reason": why})
    return pd.DataFrame(rows, columns=["symbol", "cik", "pred_cik", "pred_name", "pred_first_hit", "pred_last_hit", "reason"]), flagged


def members_at(spells: pd.DataFrame, month: str, themes=None, pit_only=False) -> pd.DataFrame:
    """Rows whose spell covers month 'YYYY-MM': entry_month <= month < exit_month (exit null = still a member)."""
    s = spells
    if themes is not None:
        s = s[s["theme"].isin(themes)]
    if pit_only:
        s = s[s["pit"]]
    ok = s["entry_month"].notna() & (s["entry_month"] <= month) & (s["exit_month"].isna() | (s["exit_month"] > month))
    return s[ok]


# ---------------------------------------------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------------------------------------------
def write_progress(d):
    tmp = PROGRESS.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=1))
    os.replace(tmp, PROGRESS)


def fetch_all(f: Fetcher, end: str, plan_only=False):
    plans, windows_meta, all_rows = {}, [], []
    t0 = time.time()
    for k, (qid, spec) in enumerate(QUERIES.items()):
        plan = []
        for a, b in year_windows(START, end):
            resolve_windows(f, qid, a, b, plan)
        plans[qid] = plan
        est = sum(max(1, -(-n // PAGE)) for _, _, n in plan)
        log(f"[{k + 1}/{len(QUERIES)}] {qid}: {len(plan)} windows, {sum(n for *_, n in plan):,} docs, ~{est} pages "
            f"(net so far {f.n_net}, cached {f.n_cache})")
        write_progress({"stage": "plan" if plan_only else "fetch", "query": qid, "k": k + 1, "of": len(QUERIES),
                        "net_requests": f.n_net, "cached_reads": f.n_cache, "elapsed_s": round(time.time() - t0)})
        if plan_only:
            continue
        for a, b, n in plan:
            resps, k_unique, n = fetch_window(f, qid, a, b, n)
            windows_meta.append({"qid": qid, "start": a, "end": b, "total": n, "unique": k_unique})
            for r in resps:
                all_rows.extend(hit_rows(qid, spec["theme"], r))
    return plans, windows_meta, all_rows


def cik_names(hits: pd.DataFrame) -> pd.DataFrame:
    h = hits.dropna(subset=["display_name"]).sort_values("file_date")
    return h.groupby("cik").agg(display_name=("display_name", "last"), sic=("sic", "last"))


def assemble(hits: pd.DataFrame, end: str, f: Fetcher, curated=True) -> dict:
    """Document hits -> symbol-level spells (current + predecessor CIKs), unmapped CIK spells, industry and curated
    rows. Writes OUT_SPELLS, OUT_PANEL, OUT_UNMAPPED. No network except company_tickers.json once (cached)."""
    filings = filings_from_hits(hits)
    quarters = quarter_index(START, end)
    universe = load_universe()
    try:
        tick = company_tickers(f)
    except (CacheMiss, BudgetExceeded) as ex:
        log(f"company_tickers.json unavailable ({ex}); sec_facts_wide only")
        tick = None
    smap = symbol_cik_map(universe, tick)
    first_month = panel_first_month()
    links, flagged = predecessor_links(smap, hits, first_month)
    ent = pd.concat([smap[["cik", "symbol"]].assign(link="current"),
                     pd.DataFrame({"cik": links["pred_cik"].astype("int64"), "symbol": links["symbol"], "link": "predecessor"})],
                    ignore_index=True).drop_duplicates(["cik", "symbol"])
    fs = filings.merge(ent[["cik", "symbol"]], on="cik", how="inner")
    panel_s, sp_s = build_membership(fs, quarters, key="symbol")
    fu = filings[~filings["cik"].isin(ent["cik"])]
    _, sp_u = build_membership(fu, quarters, key="cik")
    nm = cik_names(hits)
    sp_u = sp_u.merge(nm, left_on="cik", right_index=True, how="left")
    sp_u.to_parquet(OUT_UNMAPPED, index=False)
    sp_s = sp_s.merge(smap[["symbol", "cik", "market", "name", "industry", "map_source"]], on="symbol", how="left")
    sp_s = sp_s.merge(nm[["sic"]], left_on="cik", right_index=True, how="left")
    pred = links.groupby("symbol")["pred_cik"].apply(lambda x: "+".join(str(int(v)) for v in x)) if len(links) else pd.Series(dtype=str)
    detail = ("fts:sic=" + sp_s["sic"].fillna("").astype(str) + ";press4q=" + sp_s["press_last4q"].astype(str)
              + ";spec4q=" + sp_s["spec_last4q"].astype(str) + ";map=" + sp_s["map_source"].fillna("")
              + sp_s["symbol"].map(pred).fillna("").map(lambda v: f";pred_cik={v}" if v else ""))
    fts = pd.DataFrame({"symbol": sp_s["symbol"], "market": sp_s["market"], "theme": sp_s["theme"],
                        "entry_month": sp_s["entry_month"], "exit_month": sp_s["exit_month"], "source": "fts",
                        "evidence_count_last4q": sp_s["evidence_count_last4q"], "cik": sp_s["cik"], "name": sp_s["name"],
                        "industry": sp_s["industry"], "pit": True, "left_censored": sp_s["left_censored"],
                        "evidence_at_entry": sp_s["evidence_at_entry"], "first_hit_date": sp_s["first_hit_date"],
                        "detail": detail})
    out = pd.concat([fts, industry_rows(universe, first_month)], ignore_index=True)
    if curated:
        out = merge_curated(out, R1_CSV, first_month, universe, asof_month=pd.Timestamp(end).strftime("%Y-%m"))
    for c in ("evidence_count_last4q", "evidence_at_entry", "cik"):
        out[c] = pd.to_numeric(out[c], errors="coerce").astype("Int64")
    out["pit"] = out["pit"].astype(bool)
    out["left_censored"] = out["left_censored"].astype(bool)
    out["cycle"] = out["theme"].map(lambda t: THEMES[t][0])
    out = out.sort_values(["theme", "symbol", "entry_month"], na_position="last").reset_index(drop=True)
    out.to_parquet(OUT_SPELLS, index=False)
    panel_s = panel_s.merge(smap[["symbol", "cik"]], on="symbol", how="left")
    panel_s.to_parquet(OUT_PANEL, index=False)
    log(f"spells: {len(out):,} rows ({(out.source == 'fts').sum():,} fts, {(out.source == 'industry').sum():,} industry, "
        f"{(out.source == 'curated').sum():,} curated); unmapped CIK spells {len(sp_u):,}; predecessor links {len(links)}")
    return {"out": out, "panel": panel_s, "sp_unm": sp_u, "smap": smap, "links": links, "flagged": flagged, "hits": hits,
            "filings": filings, "quarters": quarters, "universe": universe, "first_month": first_month}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--plan", action="store_true", help="fetch first pages only and print the request estimate")
    ap.add_argument("--offline", action="store_true", help="cache only (fail on a cache miss)")
    ap.add_argument("--max-requests", type=int, default=3000)
    ap.add_argument("--end", default=END_DEFAULT)
    ap.add_argument("--no-curated", action="store_true")
    a = ap.parse_args(argv)
    STATE.mkdir(exist_ok=True)
    if DONE.exists() and not a.plan:
        DONE.unlink()
    f = Fetcher(offline=a.offline, budget=a.max_requests)
    t0 = time.time()
    plans, wmeta, rows = fetch_all(f, a.end, plan_only=a.plan)
    est_total = sum(max(1, -(-n // PAGE)) for p in plans.values() for *_, n in p)
    log(f"request estimate (all pages, all windows): {est_total:,}; network so far {f.n_net}, cached {f.n_cache}")
    if a.plan:
        return 0
    hits = pd.DataFrame(rows)
    hits.to_parquet(OUT_HITS, index=False)
    log(f"hits: {len(hits):,} document-cik rows, {hits['adsh'].nunique():,} filings, {hits['cik'].nunique():,} CIKs")
    res = assemble(hits, a.end, f, curated=not a.no_curated)
    incomplete = [w for w in wmeta if w["unique"] < w["total"]]
    from theme_universe_report import render
    lines = render(res, plans, wmeta, f, a.end)
    out = res["out"]
    summary = {"finished_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "end": a.end,
               "net_requests": f.n_net, "cached_reads": f.n_cache, "request_estimate": est_total,
               "windows": len(wmeta), "incomplete_windows": incomplete[:20], "n_incomplete": len(incomplete),
               "hits_rows": int(len(hits)), "filings": int(hits["adsh"].nunique()), "spell_rows": int(len(out)),
               "unmapped_cik_spells": int(len(res["sp_unm"])), "predecessor_links": int(len(res["links"])),
               "elapsed_s": round(time.time() - t0, 1)}
    DONE.write_text(json.dumps(summary, indent=1))
    print("\n".join(lines), flush=True)
    log(f"DONE {json.dumps(summary)}")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.exit(main())
