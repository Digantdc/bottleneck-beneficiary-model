#!/usr/bin/env python3
"""build_contract_events_us.py - Lane D-N: point-in-time CUSTOMER-CONTRACT 8-K event set for US filers (2015-01 -> today)
and the layer-N monthly features, free, from EDGAR (BRIEF.md H3 follow-up; results/h3_event_study_v0.md asked for ~470
mechanised events over two cycles).

Stages (run in order; each is restartable and reads the cache, so reruns are free):
  plan      local only: target symbols (theme_universe_core_union + earlier-cycle US rows of theme_universe_pit) -> CIKs;
            8-K filings 2015-01-01 -> snapshot end from growth-model/data/edgar/submissions.zip (accession, items,
            acceptance time, primary document); fetch tiers; writes data/edgar_8k_text/plan.parquet
  tail      data.sec.gov submissions JSON for the core-union CIKs -> 8-Ks after the zip snapshot (to today)
  sweep     EDGAR full-text search (contract phrases, form 8-K, core-union CIK batches, yearly windows) -> 8-Ks with
            Item 7.01/8.01 (no 1.01, no 2.02) whose 8-K body or EX-99 press release names a customer-contract phrase
  fetch     primary 8-K documents (Item 1.01) and the matched sweep documents, in tier order, within --max-requests
  classify  transparent rules (code/contract_rules_n.py) -> data/contract_filings_classified_us.parquet (every fetched
            filing, with rule hits) and data/contract_events_us.parquet (the customer-contract event set)
  features  data/layer_N_us.parquet on the growth-model dataset_deep_v4a month-end grid (fdate >= 2010-01-01), N_* columns
  validate  recall vs research/R2_deals.csv verified deals with a US supplier and an 8-K; 20 random classified filings with
            rule hits; writes results/contract_events_validation_v0.{md,json}
  all       plan, tail, sweep, fetch, classify, features, validate

SEC fair access: <= 5 requests/second, User-Agent with SEC_CONTACT (source ../sp500-dashboard/pipeline/env.sh), every
response cached gzip under data/edgar_8k_text/. Throttling (403/429 x3) stops cleanly with the resume point in
state/dn_progress.json; rerun the same command to continue.
PIT: an event's effective date = acceptance date in New York time, +1 day when accepted after 16:00 ET (the growth-model
and lane D-B rule); counted at fdate iff effective date <= fdate. Original 8-K only (8-K/A not counted twice).
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.parse
import zipfile
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from edgar_cache_n import BudgetExceeded, CacheMiss, Fetcher, NotFound, Throttled  # noqa: E402

ROOT = Path("~/Trading View/bottleneck-beneficiary-model").expanduser()
GM = Path("~/Trading View/growth-model").expanduser()
SRC = {"G": GM / "data/dataset_deep_v4a.parquet", "E": GM / "data/edgar_8k_events.parquet",
       "Z": GM / "data/edgar/submissions.zip", "F": GM / "data/sec_facts_wide.parquet",
       "CU": ROOT / "data/theme_universe_core_union.parquet", "TP": ROOT / "data/theme_universe_pit.parquet",
       "MC": ROOT / "data/mcap_pit_us.parquet", "R2": ROOT / "research/R2_deals.csv"}
CACHE = ROOT / "data/edgar_8k_text"
PLAN = CACHE / "plan.parquet"
TAILF = CACHE / "tail_filings.parquet"
SWEEPF = CACHE / "sweep_hits.parquet"
FETCHED = CACHE / "fetch_status.parquet"
OUT_CLS = ROOT / "data/contract_filings_classified_us.parquet"
OUT_EV = ROOT / "data/contract_events_us.parquet"
OUT_N = ROOT / "data/layer_N_us.parquet"
OUT_META = ROOT / "data/layer_N_meta.json"
OUT_VAL_MD = ROOT / "results/contract_events_validation_v0.md"
OUT_VAL_JS = ROOT / "results/contract_events_validation_v0.json"
PROGRESS = ROOT / "state/dn_progress.json"
START = pd.Timestamp("2015-01-01")
GRID_START = pd.Timestamp("2010-01-01")
CORE_FROM = pd.Timestamp("2018-01-01")      # budget tier boundary (brief: core union 2018 ->)
PURE_FIN_SAMPLE = 100                       # item-code financing rule: fetched sample used to measure its error
SEED = 7
EPOCH = pd.Timestamp("1970-01-01")
FTS_URL = "https://efts.sec.gov/LATEST/search-index"
ARCH = "https://www.sec.gov/Archives/edgar/data"
T0 = time.time()


def log(msg):
    print(f"[{time.time() - T0:7.1f}s] {msg}", flush=True)


def write_progress(**kw):
    PROGRESS.parent.mkdir(parents=True, exist_ok=True)
    cur = {}
    if PROGRESS.exists():
        try:
            cur = json.loads(PROGRESS.read_text())
        except Exception:  # noqa: BLE001
            cur = {}
    cur.update(kw)
    cur["updated_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    tmp = PROGRESS.with_suffix(".tmp")
    tmp.write_text(json.dumps(cur, indent=1, default=str))
    os.replace(tmp, PROGRESS)


def atomic_parquet(df, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    df.to_parquet(tmp, index=False)
    os.replace(tmp, path)


def doc_cache(cik, acc, doc):
    return CACHE / "docs" / str(int(cik)) / f"{acc}__{doc}.gz"


def doc_url(cik, acc, doc):
    return f"{ARCH}/{int(cik)}/{acc.replace('-', '')}/{doc}"


def eff_date(accepted_utc, filed):
    """New York date of acceptance, +1 day when accepted after 16:00:00 ET; filed + 1 day when no time (lane D-B rule)."""
    acc = pd.to_datetime(pd.Series(accepted_utc), utc=True, errors="coerce")
    et = acc.dt.tz_convert("America/New_York")
    d = et.dt.tz_localize(None).dt.normalize()
    secs = et.dt.hour * 3600 + et.dt.minute * 60 + et.dt.second
    eff = d + pd.to_timedelta((secs > 16 * 3600).astype(int), unit="D")
    return eff.fillna(pd.to_datetime(pd.Series(filed)).reset_index(drop=True) + pd.Timedelta(days=1)).values


def items_set(s):
    return set(x.strip() for x in str(s or "").split(",") if x.strip())


def pure_financing(items):
    """Item-code rule (budget): 1.01 co-filed with 2.03 (direct financial obligation) and none of 3.02 / 7.01 / 8.01
    -> financing; not fetched except a random validation sample. Hyperscaler supply deals with warrants carry 3.02 and
    announced deals carry 7.01/8.01, so they stay in the fetched set."""
    it = items_set(items)
    return "1.01" in it and "2.03" in it and not ({"3.02", "7.01", "8.01"} & it)


# ------------------------------------------------------------------ universe and CIK map
def target_universe():
    cu = pd.read_parquet(SRC["CU"])
    tp = pd.read_parquet(SRC["TP"])
    us = tp[tp.market == "US"]
    core = set(cu.symbol)
    early = set(us[us.cycle == "h6"].symbol)
    s2c = {}
    for s, c in us.dropna(subset=["cik"]).drop_duplicates("symbol")[["symbol", "cik"]].values:
        s2c[s] = int(c)
    smap = pq.read_table(SRC["F"], columns=["symbol", "cik"]).to_pandas().drop_duplicates()
    e = pd.read_parquet(SRC["E"], columns=["cik", "symbol"]).drop_duplicates()
    for d in (smap, e):
        for s, c in d[["symbol", "cik"]].values:
            s2c.setdefault(s, int(c))
    syms = sorted(core | early)
    rows = [(s, s2c.get(s), s in core, s in early) for s in syms]
    u = pd.DataFrame(rows, columns=["symbol", "cik", "core", "early"])
    return u


def read_zip_filings(ciks):
    """All 8-K / 8-K/A rows for the CIKs from the local SEC bulk submissions.zip (recent block + paged files)."""
    rows, missing, names_by_cik = [], [], {}
    with zipfile.ZipFile(SRC["Z"]) as z:
        names = set(z.namelist())
        for cik in sorted(set(int(c) for c in ciks)):
            main = f"CIK{cik:010d}.json"
            if main not in names:
                missing.append(cik)
                continue
            j = json.loads(z.read(main))
            names_by_cik[cik] = j.get("name") or ""
            blocks = [j.get("filings", {}).get("recent", {})]
            for fpage in j.get("filings", {}).get("files", []):
                if fpage.get("name") in names:
                    blocks.append(json.loads(z.read(fpage["name"])))
            for b in blocks:
                rows.extend(_block_rows(cik, b))
    df = pd.DataFrame(rows, columns=["cik", "form", "acc", "filed", "accepted", "items", "doc", "size"])
    return df.drop_duplicates("acc"), missing, names_by_cik


def _block_rows(cik, b):
    out = []
    if not b or "form" not in b:
        return out
    n = len(b["form"])
    get = lambda k: b.get(k, [""] * n)  # noqa: E731
    acc, fd, at, it, doc, size = get("accessionNumber"), get("filingDate"), get("acceptanceDateTime"), get("items"), \
        get("primaryDocument"), get("size")
    for k in range(n):
        if b["form"][k] in ("8-K", "8-K/A"):
            out.append((cik, b["form"][k], acc[k], fd[k], at[k] or None, it[k] or "", doc[k] or "", size[k] or 0))
    return out


def r2_deal_windows(u):
    """Verified R2 deals with a target-universe US supplier: (symbol, cik, date, lo, hi)."""
    d = pd.read_csv(SRC["R2"])
    d = d[d.verification.isin(["VERIFIED-PRIMARY", "VERIFIED-PRESS"]) & d.supplier_ticker.notna()].copy()
    s2c = dict(zip(u.symbol, u.cik))
    extra = _extra_cik_map(set(d.supplier_ticker) - set(s2c))
    out = []
    for i, r in d.iterrows():
        t = str(r.supplier_ticker)
        cik = s2c.get(t) or extra.get(t)
        dt = pd.to_datetime(str(r.date_announced), errors="coerce")
        if cik is None or pd.isna(dt):
            continue
        out.append((i, t, int(cik), dt, dt - pd.Timedelta(days=3), dt + pd.Timedelta(days=10)))
    return pd.DataFrame(out, columns=["deal_row", "symbol", "cik", "date", "lo", "hi"])


def _extra_cik_map(tickers):
    """CIKs for deal suppliers outside the theme files (sec_facts_wide / edgar_8k_events / zip tickers)."""
    if not tickers:
        return {}
    smap = pq.read_table(SRC["F"], columns=["symbol", "cik"]).to_pandas().drop_duplicates("symbol")
    m = dict(zip(smap.symbol, smap.cik.astype(int)))
    e = pd.read_parquet(SRC["E"], columns=["cik", "symbol"]).drop_duplicates("symbol")
    for s, c in e[["symbol", "cik"]].values:
        m.setdefault(s, int(c))
    return {t: m[t] for t in tickers if t in m}


def stage_plan():
    u = target_universe()
    log(f"target symbols {len(u):,} (core {int(u.core.sum())}, earlier-cycle only {int((~u.core).sum())}), "
        f"CIKs {u.cik.nunique():,}, no CIK {int(u.cik.isna().sum())}")
    deals = r2_deal_windows(u)
    ciks = set(u.cik.dropna().astype(int)) | set(deals.cik)
    df, missing, names = read_zip_filings(ciks)
    df["filed"] = pd.to_datetime(df.filed)
    zip_end = df.filed.max()
    df = df[(df.filed >= START) & (df.form == "8-K")].copy()
    core_ciks = set(u[u.core].cik.dropna().astype(int))
    early_ciks = set(u[~u.core].cik.dropna().astype(int)) - core_ciks
    df["group"] = np.where(df.cik.isin(core_ciks), "core", np.where(df.cik.isin(early_ciks), "early", "deal_only"))
    it = df["items"].map(items_set)
    df["i101"] = it.map(lambda s: "1.01" in s)
    df["pure_fin"] = df["items"].map(pure_financing)
    # R2 verified-deal windows: every 1.01 / 7.01 / 8.01 8-K of the supplier in [date-3, date+10]
    df["r2"] = False
    for r in deals.itertuples():
        m = (df.cik == r.cik) & (df.filed >= r.lo) & (df.filed <= r.hi)
        df.loc[m, "r2"] = True
    r2_scope = df.r2 & it.map(lambda s: bool({"1.01", "7.01", "8.01"} & s))
    rng = np.random.RandomState(SEED)
    pf_core = df.index[(df.group == "core") & df.i101 & df.pure_fin & (df.filed >= CORE_FROM)]
    pf_sample = set(rng.choice(pf_core, size=min(PURE_FIN_SAMPLE, len(pf_core)), replace=False)) if len(pf_core) else set()
    tier = pd.Series(99, index=df.index)
    tier[df.group.eq("early") & df.i101 & ~df.pure_fin] = 6
    tier[df.group.eq("core") & df.i101 & ~df.pure_fin & (df.filed < CORE_FROM)] = 4
    tier[df.index.isin(list(pf_sample))] = 2
    tier[df.group.eq("core") & df.i101 & ~df.pure_fin & (df.filed >= CORE_FROM)] = 1
    tier[r2_scope] = 0
    df["tier"] = tier.values
    df["src"] = "zip"
    df["doc_kind"] = "primary"
    df = df.sort_values(["tier", "filed", "cik"]).reset_index(drop=True)
    atomic_parquet(df, PLAN)
    (CACHE / "filer_names.json").write_text(json.dumps({str(k): v for k, v in names.items()}))
    s = df.groupby(["tier"]).size().to_dict()
    log(f"plan: zip snapshot ends {zip_end.date()}, {len(df):,} 8-Ks since 2015 for the target CIKs; tiers {s}")
    log(f"Item 1.01: {int(df.i101.sum()):,} (core {int((df.i101 & (df.group == 'core')).sum()):,}; core 2018+ "
        f"{int((df.i101 & (df.group == 'core') & (df.filed >= CORE_FROM)).sum()):,}; pure-financing by item code "
        f"{int((df.i101 & df.pure_fin).sum()):,}); R2 deal windows {len(deals)} deals, {int(r2_scope.sum())} filings")
    write_progress(stage="plan", zip_end=str(zip_end.date()), plan_rows=len(df), tiers={int(k): int(v) for k, v in s.items()},
                   missing_ciks=missing)
    return df


# ------------------------------------------------------------------ full-text sweep (Item 7.01 / 8.01 announcements, tail)
SWEEP_Q = ('"supply agreement" OR "master services agreement" OR "colocation" OR "co-location" OR "hosting agreement" OR '
           '"hosting services" OR "data center lease" OR "datacenter lease" OR "power purchase agreement" OR "offtake" OR '
           '"take-or-pay" OR "statement of work" OR "long-term agreement" OR "cloud services agreement" OR "contract award" OR '
           '"awarded a contract" OR "critical IT" OR "megawatts of IT" OR "MW of IT" OR "capacity agreement"')
SWEEP_QID = "cs1"
SWEEP_BATCH = 100
PR_TYPES = ("EX-99.1", "EX-99", "8-K", "EX-99.01")
SKIP_ITEMS = {"2.02", "5.07", "1.03", "2.01"}   # earnings, votes, bankruptcy, completed M&A: not contract announcements


def fts_page(f, ciks, start, end, frm, batch):
    params = {"q": SWEEP_Q, "dateRange": "custom", "startdt": start, "enddt": end, "forms": "8-K",
              "ciks": ",".join(f"{int(c):010d}" for c in ciks)}
    if frm:
        params["from"] = frm
    url = FTS_URL + "?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)
    cp = CACHE / "fts" / SWEEP_QID / f"b{batch:02d}_{start}_{end}_p{frm:05d}.json.gz"
    return f.get_json(url, cp)


def sweep_window(f, ciks, start, end, batch, out, depth=0):
    frm, total = 0, None
    while True:
        try:
            d = fts_page(f, ciks, start, end, frm, batch)
        except Exception as ex:  # noqa: BLE001  (FTS 5xx on wide windows: split)
            if isinstance(ex, (BudgetExceeded, Throttled, CacheMiss)):
                raise
            if depth < 3 and pd.Timestamp(end) - pd.Timestamp(start) > pd.Timedelta(days=40):
                mid = (pd.Timestamp(start) + (pd.Timestamp(end) - pd.Timestamp(start)) / 2).strftime("%Y-%m-%d")
                nxt = (pd.Timestamp(mid) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
                log(f"sweep: {type(ex).__name__} on {start}..{end} b{batch} -> split")
                sweep_window(f, ciks, start, mid, batch, out, depth + 1)
                sweep_window(f, ciks, nxt, end, batch, out, depth + 1)
                return
            raise
        hh = d.get("hits", {}).get("hits", [])
        total = d.get("hits", {}).get("total", {}).get("value", 0)
        if total >= 10000 and depth < 3 and frm == 0:
            mid = (pd.Timestamp(start) + (pd.Timestamp(end) - pd.Timestamp(start)) / 2).strftime("%Y-%m-%d")
            nxt = (pd.Timestamp(mid) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            sweep_window(f, ciks, start, mid, batch, out, depth + 1)
            sweep_window(f, ciks, nxt, end, batch, out, depth + 1)
            return
        for h in hh:
            src = h.get("_source", {})
            fn = h.get("_id", "").split(":", 1)[-1]
            hc = [int(c) for c in src.get("ciks", []) if c]
            cik = next((c for c in hc if c in set(int(x) for x in ciks)), hc[0] if hc else None)
            out.append((src.get("adsh"), cik, src.get("file_date"), src.get("form"), ",".join(src.get("items") or []),
                        src.get("file_type"), fn, src.get("file_description") or ""))
        frm += len(hh)
        if not hh or frm >= total or frm >= 9900:
            return


def stage_sweep(max_requests, offline=False, years=None):
    plan = pd.read_parquet(PLAN)
    core = sorted(int(c) for c in plan[plan.group == "core"].cik.unique())
    batches = [core[i:i + SWEEP_BATCH] for i in range(0, len(core), SWEEP_BATCH)]
    today = pd.Timestamp.today().normalize()
    years = years or list(range(2018, today.year + 1)) + list(range(2015, 2018))
    f = Fetcher(offline=offline, budget=max_requests, log=log)
    rows, complete, done_years = [], True, []
    try:
        for y in years:
            for b, ciks in enumerate(batches):
                end = min(pd.Timestamp(f"{y}-12-31"), today).strftime("%Y-%m-%d")
                sweep_window(f, ciks, f"{y}-01-01", end, b, rows)
            done_years.append(int(y))
            log(f"sweep {y}: {len(rows):,} hits so far, {f.n_net:,} requests, {f.n_cache:,} cached")
    except (BudgetExceeded, Throttled, CacheMiss) as ex:
        complete = False
        log(f"sweep stopped ({type(ex).__name__}) - rerun to resume (pages are cached)")
    h = pd.DataFrame(rows, columns=["acc", "cik", "file_date", "form", "fts_items", "file_type", "doc", "file_desc"]).drop_duplicates(["acc", "doc"])
    h["file_date"] = pd.to_datetime(h.file_date)
    zip_end = pd.Timestamp(json.loads(PROGRESS.read_text()).get("zip_end", "2026-09-03"))
    known = plan.set_index("acc")
    h["in_zip"] = h.acc.isin(known.index)
    h["items"] = np.where(h.in_zip, h.acc.map(known["items"]).fillna(""), h.fts_items)
    h["accepted"] = h.acc.map(known["accepted"])
    h["primary_doc"] = h.acc.map(known["doc"])
    it = h["items"].map(items_set)
    deck = h.file_desc.str.contains(r"(?i)presentation|slides?\b|deck|transcript|letter to (?:share|stock)holders|shareholder letter|"
                                    r"conference call|earnings|results|annual meeting|webcast", regex=True)
    pr = (h.form == "8-K") & h.file_type.isin(PR_TYPES) & ~deck & it.map(lambda s: bool({"7.01", "8.01"} & s) and "1.01" not in s
                                                                         and not (SKIP_ITEMS & s))
    tail = (h.form == "8-K") & ~h.in_zip & (h.file_date > zip_end) & it.map(lambda s: bool({"1.01", "7.01", "8.01"} & s))
    h["kind"] = np.where(tail, "tail", np.where(pr, "pr", "other"))
    # one document per filing: EX-99.1 > EX-99 > 8-K body
    rank = h.file_type.map({"EX-99.1": 0, "EX-99": 1, "EX-99.01": 1, "8-K": 2}).fillna(9)
    h = h.assign(_r=rank).sort_values(["acc", "_r"])
    h["fetch"] = False
    pick = h[h.kind == "pr"].groupby("acc").head(1).index
    h.loc[pick, "fetch"] = True
    h["tier"] = np.where(h.kind == "tail", 3, np.where(h.file_date >= CORE_FROM, 5, 7))
    h["filed"] = h.file_date
    h = h.drop(columns="_r")
    atomic_parquet(h, SWEEPF)
    n = h[h.fetch].groupby("tier").size().to_dict()
    write_progress(stage="sweep", sweep_complete=complete, sweep_hits=len(h), sweep_years_done=sorted(done_years),
                   sweep_date=str(today.date()), sweep_docs_by_tier={int(k): int(v) for k, v in n.items()},
                   sweep_requests=f.n_net)
    log(f"sweep done (complete={complete}): {len(h):,} hit documents; to fetch by tier {n} "
        f"(3 = after the zip snapshot, 5 = 7.01/8.01 2018+, 7 = 7.01/8.01 2015-17); requests {f.n_net:,}")
    return complete


def stage_tail(max_requests, offline=False):
    """8-Ks after the zip snapshot for core CIKs that the sweep saw filing after it: data.sec.gov submissions JSON gives
    items, acceptance time and the primary document. Item 1.01 (not pure financing) -> primary document (mode i101);
    7.01/8.01 with a sweep phrase hit -> the hit document (mode pr)."""
    h = pd.read_parquet(SWEEPF)
    zip_end = pd.Timestamp(json.loads(PROGRESS.read_text()).get("zip_end", "2026-09-03"))
    t = h[h.kind == "tail"]
    ciks = sorted(int(c) for c in t.cik.dropna().unique())
    f = Fetcher(offline=offline, budget=max_requests, log=log)
    rows, complete = [], True
    for cik in ciks:
        try:
            j = f.get_json(f"https://data.sec.gov/submissions/CIK{cik:010d}.json", CACHE / "submissions" / f"CIK{cik:010d}.json.gz")
        except (BudgetExceeded, Throttled, CacheMiss) as ex:
            complete = False
            log(f"tail stopped ({type(ex).__name__}) at CIK {cik}")
            break
        except NotFound:
            continue
        rows.extend(_block_rows(cik, j.get("filings", {}).get("recent", {})))
    df = pd.DataFrame(rows, columns=["cik", "form", "acc", "filed", "accepted", "items", "doc", "size"])
    df["filed"] = pd.to_datetime(df.filed)
    df = df[(df.form == "8-K") & (df.filed > zip_end)].copy()
    it = df["items"].map(items_set)
    hit_best = (t[t.file_type.isin(PR_TYPES)].assign(_r=lambda x: x.file_type.map({"EX-99.1": 0, "EX-99": 1, "EX-99.01": 1, "8-K": 2}))
                .sort_values(["acc", "_r"]).groupby("acc").head(1).set_index("acc")["doc"])
    i101 = it.map(lambda s: "1.01" in s) & ~df["items"].map(pure_financing)
    prm = it.map(lambda s: bool({"7.01", "8.01"} & s) and "1.01" not in s and not (SKIP_ITEMS & s)) & df.acc.isin(hit_best.index)
    df["mode"] = np.where(i101, "i101", np.where(prm, "pr", ""))
    df = df[df["mode"] != ""].copy()
    df["doc"] = np.where(df["mode"] == "pr", df.acc.map(hit_best).fillna(df.doc), df.doc)
    df["tier"], df["fetch"], df["group"], df["src"] = 3, True, "core", "tail"
    df["doc_kind"] = np.where(df["mode"] == "pr", "sweep", "primary")
    atomic_parquet(df, TAILF)
    if complete:
        write_progress(data_end=json.loads(PROGRESS.read_text()).get("sweep_date", str(pd.Timestamp.today().date())))
    write_progress(stage="tail", tail_complete=complete, tail_ciks=len(ciks), tail_filings=len(df),
                   tail_by_mode=df["mode"].value_counts().to_dict(), tail_requests=f.n_net)
    log(f"tail: {len(ciks)} CIKs queried, {len(df)} filings after {zip_end.date()} to fetch ({df['mode'].value_counts().to_dict()}); requests {f.n_net}")
    return complete


# ------------------------------------------------------------------ fetch
def fetch_rows(rows, f, label):
    """Fetch the document of each row (cik, acc, doc) into the cache; returns list of (acc, doc, status)."""
    out, t0, n0 = [], time.time(), f.n_net
    for k, r in enumerate(rows.itertuples()):
        if not r.doc:
            out.append((r.acc, r.doc, "nodoc"))
            continue
        try:
            f.get(doc_url(r.cik, r.acc, r.doc), doc_cache(r.cik, r.acc, r.doc))
            out.append((r.acc, r.doc, "ok"))
        except NotFound:
            out.append((r.acc, r.doc, "404"))
        except (BudgetExceeded, Throttled, CacheMiss) as ex:
            write_progress(stage=f"fetch:{label}", stopped=type(ex).__name__, resume_at_row=k, done_rows=k,
                           total_rows=len(rows), net=f.n_net, cache=f.n_cache)
            log(f"fetch {label}: stopped ({type(ex).__name__}: {ex}) at row {k}/{len(rows)} - rerun to resume")
            out.append((r.acc, r.doc, "pending"))
            return out, False
        except Exception as ex:  # noqa: BLE001
            out.append((r.acc, r.doc, f"err:{type(ex).__name__}"))
        if (k + 1) % 200 == 0:
            rate = (f.n_net - n0) / max(time.time() - t0, 1e-6)
            write_progress(stage=f"fetch:{label}", done_rows=k + 1, total_rows=len(rows), net=f.n_net, cache=f.n_cache,
                           n404=f.n_404, req_per_s=round(rate, 2))
            log(f"fetch {label}: {k + 1:,}/{len(rows):,} rows, {f.n_net:,} requests ({rate:.2f}/s), {f.n_cache:,} cached")
    return out, True


def record_status(new):
    st = pd.DataFrame(new, columns=["acc", "doc", "status"])
    if FETCHED.exists():
        old = pd.read_parquet(FETCHED)
        st = pd.concat([old[~old.set_index(["acc", "doc"]).index.isin(st.set_index(["acc", "doc"]).index)], st])
    atomic_parquet(st, FETCHED)
    return st


def stage_fetch(tiers, max_requests, offline=False):
    plan = pd.read_parquet(PLAN)
    frames = [plan[plan.tier.isin(tiers)][["cik", "acc", "doc", "tier", "filed"]]]
    for extra in (TAILF, SWEEPF):
        if extra.exists():
            x = pd.read_parquet(extra)
            if "fetch" in x.columns:
                x = x[x.fetch & x.tier.isin(tiers)]
            frames.append(x[["cik", "acc", "doc", "tier", "filed"]])
    rows = pd.concat(frames).drop_duplicates(["acc", "doc"]).sort_values(["tier", "filed"], kind="mergesort")
    f = Fetcher(offline=offline, budget=max_requests, log=log)
    log(f"fetch: {len(rows):,} documents in tiers {sorted(tiers)} (budget {max_requests:,} requests)")
    out, complete = fetch_rows(rows, f, "docs")
    st = record_status(out)
    counts = pd.Series([o[2] for o in out]).value_counts().to_dict()
    write_progress(stage="fetch", complete=complete, statuses=counts, net=f.n_net, cache=f.n_cache, n404=f.n_404,
                   tiers=sorted(tiers))
    log(f"fetch done (complete={complete}): {counts}; requests {f.n_net:,}, cache reads {f.n_cache:,}; status rows {len(st):,}")
    return complete


# ------------------------------------------------------------------ classify
EVENT_CLASSES = ("customer", "supply", "capacity", "power")     # counted in the N_ features; 'other' kept in the event file
COUNT_CONF = ("high", "medium")                                  # 'low' (direction unknown) kept in the event file, not counted


def cik_symbols():
    u = target_universe()
    out = {}
    for r in u.dropna(subset=["cik"]).itertuples():
        out.setdefault(int(r.cik), []).append(r.symbol)
    for r in r2_deal_windows(u).itertuples():
        out.setdefault(int(r.cik), [])
        if r.symbol not in out[int(r.cik)]:
            out[int(r.cik)].append(r.symbol)
    return out


def doc_table():
    """Every fetched document with its filing metadata and rule mode (i101 = Item 1.01 primary 8-K, pr = announcement)."""
    plan = pd.read_parquet(PLAN)
    st = pd.read_parquet(FETCHED) if FETCHED.exists() else pd.DataFrame(columns=["acc", "doc", "status"])
    ok = set(map(tuple, st[st.status == "ok"][["acc", "doc"]].values))
    a = plan[[(x, y) in ok for x, y in zip(plan.acc, plan.doc)]].copy()
    a["mode"] = np.where(a["items"].map(lambda s: "1.01" in items_set(s)), "i101", "pr")
    a["doc_kind"] = "primary"
    frames = [a[["cik", "acc", "filed", "accepted", "items", "doc", "tier", "mode", "doc_kind"]]]
    if SWEEPF.exists():
        b = pd.read_parquet(SWEEPF)
        b = b[b.fetch.values & np.array([(x, y) in ok for x, y in zip(b.acc, b.doc)], dtype=bool)].copy()
        b["mode"], b["doc_kind"] = "pr", "sweep"
        frames.append(b[["cik", "acc", "filed", "accepted", "items", "doc", "tier", "mode", "doc_kind"]])
    if TAILF.exists():
        c = pd.read_parquet(TAILF)
        c = c[[(x, y) in ok for x, y in zip(c.acc, c.doc)]].copy()
        frames.append(c[["cik", "acc", "filed", "accepted", "items", "doc", "tier", "mode", "doc_kind"]])
    d = pd.concat(frames, ignore_index=True).drop_duplicates(["acc", "doc"])
    d["cik"] = d.cik.astype(int)
    return d


def read_doc_text(cik, acc, doc):
    import gzip
    from contract_rules_n import html_to_text
    with gzip.open(doc_cache(cik, acc, doc), "rb") as fh:
        return html_to_text(fh.read())


def stage_classify():
    from contract_rules_n import classify
    d = doc_table()
    names = json.loads((CACHE / "filer_names.json").read_text())
    log(f"classify: {len(d):,} fetched documents ({d['mode'].value_counts().to_dict()})")
    recs = []
    for k, r in enumerate(d.itertuples()):
        try:
            txt = read_doc_text(r.cik, r.acc, r.doc)
            x = classify(txt, r.mode, names.get(str(r.cik), ""), pd.Timestamp(r.filed).year, r.items)
        except Exception as ex:  # noqa: BLE001
            x = {"label": "error", "rule": f"{type(ex).__name__}: {ex}"[:200]}
        x.update({"cik": r.cik, "acc": r.acc, "doc": r.doc, "filed": r.filed, "accepted": r.accepted, "items": r.items,
                  "tier": r.tier, "mode": r.mode, "doc_kind": r.doc_kind, "filer": names.get(str(r.cik), "")})
        recs.append(x)
        if (k + 1) % 1000 == 0:
            log(f"classify: {k + 1:,}/{len(d):,}")
    c = pd.DataFrame(recs)
    c["filed"] = pd.to_datetime(c.filed)
    c["eff_date"] = eff_date(c.accepted.values, c.filed.values)
    c["url"] = [doc_url(a, b, e) for a, b, e in zip(c.cik, c.acc, c.doc)]
    c["item"] = np.where(c["mode"] == "i101", "1.01",
                         np.where(c["items"].map(lambda s: "8.01" in items_set(s)), "8.01", "7.01"))
    atomic_parquet(c, OUT_CLS)
    ev = build_events(c)
    atomic_parquet(ev, OUT_EV)
    lab = c.groupby(["mode", "label"]).size().to_dict()
    log(f"classified {len(c):,} documents: {lab}")
    log(f"events: {len(ev):,} rows ({ev['class'].value_counts().to_dict()}); symbols {ev.symbol.nunique()}")
    write_progress(stage="classify", classified=len(c), events=len(ev), labels={f"{a}|{b}": int(v) for (a, b), v in lab.items()})
    return c, ev


def norm_cp(s):
    t = re.findall(r"[a-z0-9]+", str(s or "").lower())
    t = [w for w in t if w not in ("the", "inc", "corp", "corporation", "llc", "ltd", "limited", "co", "company", "unnamed", "a", "an")]
    return t[0] if t else ""


def build_events(c):
    """Customer-contract events: label contract, direction seller/unknown, one row per filing (the most confident
    document), duplicates of the same deal (same CIK and counterparty within 10 days, or same CIK and class within 3
    days when no counterparty) merged into the earliest filing; then one row per symbol of the CIK."""
    conf_rank = {"high": 0, "medium": 1, "low": 2}
    e = c[(c.label == "contract") & c.direction.isin(["seller", "unknown"])].copy()
    e["_cr"] = e.confidence.map(conf_rank).fillna(3)
    e["_k"] = (e.doc_kind == "sweep").astype(int)
    e = e.sort_values(["acc", "_cr", "_k"]).groupby("acc").head(1)
    e = e.sort_values(["cik", "eff_date"]).reset_index(drop=True)
    e["cpk"] = e.counterparty.map(norm_cp)
    keep, merged_into = [], {}
    last = {}
    for i, r in e.iterrows():
        key = (r.cik, r.cpk) if r.cpk else (r.cik, "cls:" + str(r.cls))
        win = 10 if r.cpk else 3
        j = last.get(key)
        if j is not None and (r.eff_date - e.at[j, "eff_date"]).days <= win:
            merged_into[i] = j
            for col in ("value_usd_m", "term_years"):
                if pd.notna(r[col]) and (pd.isna(e.at[j, col]) or r[col] > e.at[j, col]):
                    e.at[j, col] = r[col]
            if r.large and not e.at[j, "large"]:
                e.at[j, "large"], e.at[j, "cp_group"] = True, r.cp_group
            continue
        last[key] = i
        keep.append(i)
    e = e.loc[keep].copy()
    e["n_filings"] = 1 + pd.Series(list(merged_into.values()), dtype=int).value_counts().reindex(e.index).fillna(0).astype(int).values
    cs = cik_symbols()
    e["symbol"] = e.cik.map(lambda k: cs.get(int(k), []))
    e = e.explode("symbol").dropna(subset=["symbol"])
    out = pd.DataFrame({
        "symbol": e.symbol, "cik": e.cik.astype(int), "filed": e.filed, "accepted": pd.to_datetime(e.accepted, utc=True, errors="coerce"),
        "eff_date": e.eff_date, "item": e["item"], "items": e["items"], "class": e.cls, "counterparty": e.counterparty,
        "counterparty_group": e.cp_group, "large_counterparty": e.large.astype(bool), "value_usd_m": e.value_usd_m.astype(float),
        "value_kind": e.value_kind, "term_years": e.term_years.astype(float), "confidence": e.confidence, "direction": e.direction,
        "amendment": e.amendment.astype(bool), "rule": e.rule, "doc_kind": e.doc_kind, "n_filings": e.n_filings, "tier": e.tier,
        "acc": e.acc, "url": e.url})
    return out.sort_values(["eff_date", "symbol"]).reset_index(drop=True)


# ------------------------------------------------------------------ features
def coverage_table():
    """Per symbol, the first date from which every in-scope filing was classified (NaT = not covered)."""
    plan = pd.read_parquet(PLAN)
    st = pd.read_parquet(FETCHED) if FETCHED.exists() else pd.DataFrame(columns=["acc", "doc", "status"])
    done = set(st[st.status.isin(["ok", "404", "nodoc"])].acc)
    scope = plan[plan.i101 & ~plan.pure_fin & plan.group.isin(["core", "early"])].copy()
    scope["done"] = scope.acc.isin(done)
    prog = json.loads(PROGRESS.read_text()) if PROGRESS.exists() else {}
    sweep_years = set(prog.get("sweep_years_done", []))
    sw = pd.read_parquet(SWEEPF) if SWEEPF.exists() else pd.DataFrame(columns=["cik", "acc", "fetch", "filed"])
    sw = sw[sw.fetch]
    sw_missing = set(int(c) for c, a_ in zip(sw.cik, sw.acc) if a_ not in done and True)
    sw_missing_early = set(int(c) for c, a_, f_ in zip(sw.cik, sw.acc, sw.filed) if a_ not in done and f_ < CORE_FROM)
    sw_missing_late = set(int(c) for c, a_, f_ in zip(sw.cik, sw.acc, sw.filed) if a_ not in done and f_ >= CORE_FROM)
    rows = []
    for cik, g in scope.groupby("cik"):
        # coverage starts at the earliest year boundary after which every in-scope 1.01 filing was classified
        start = None
        for y0 in (2015, 2018):
            gg = g[g.filed >= pd.Timestamp(f"{y0}-01-01")]
            sw_ok = all(y in sweep_years for y in range(y0, pd.Timestamp.today().year + 1)) if g.group.iloc[0] == "core" else False
            sw_ok = sw_ok and int(cik) not in sw_missing_late and (y0 >= 2018 or int(cik) not in sw_missing_early)
            if len(gg) == gg.done.sum() and sw_ok:
                start = pd.Timestamp(f"{y0}-01-01")
                break
        rows.append((int(cik), start))
    cov = pd.DataFrame(rows, columns=["cik", "cov_start"])
    # core CIKs with no in-scope 1.01 filing at all are covered from the sweep start
    core = set(int(c) for c in plan[plan.group == "core"].cik.unique()) - set(cov.cik)
    extra = []
    for cik in sorted(core):
        if not all(y in sweep_years for y in range(2018, pd.Timestamp.today().year + 1)) or cik in sw_missing_late:
            extra.append((cik, pd.NaT))
        elif all(y in sweep_years for y in range(2015, 2018)) and cik not in sw_missing_early:
            extra.append((cik, pd.Timestamp("2015-01-01")))
        else:
            extra.append((cik, pd.Timestamp("2018-01-01")))
    cov = pd.concat([cov, pd.DataFrame(extra, columns=["cik", "cov_start"])], ignore_index=True)
    return cov


def window_count(ev_day, g_day, win):
    """events per symbol with day in (g_day - win, g_day]; ev_day sorted int array."""
    return (np.searchsorted(ev_day, g_day, "right") - np.searchsorted(ev_day, g_day - win, "right")).astype(float)


def symbol_features(ed, val, lg, d, st_day, covered, mcap):
    """Layer-N features for one symbol. ed: sorted event days (int, effective date), val: disclosed value USD m (NaN =
    none), lg: large-counterparty flags, d: grid days (fdate), st_day: first covered day, covered: bool per grid row,
    mcap: trustworthy PIT market cap USD per grid row (NaN = not trustworthy). A count over a window is defined only when
    the whole window lies inside coverage (fdate - window >= coverage start); days-since is NaN when no event has been
    seen since the coverage start (unknown, not 'never')."""
    ed = np.asarray(ed, dtype=np.int64)
    val = np.asarray(val, dtype=float)
    lg = np.asarray(lg, dtype=bool)
    d = np.asarray(d, dtype=np.int64)
    keep = ed >= st_day
    ed, val, lg = ed[keep], val[keep], lg[keep]
    n90, n365, nl = window_count(ed, d, 90), window_count(ed, d, 365), window_count(ed[lg], d, 365)
    j = np.searchsorted(ed, d, "right") - 1
    ds = np.full(len(d), np.nan)
    ok = j >= 0
    if len(ed):
        ds[ok] = (d[ok] - ed[j[ok]]).astype(float)
    fin = np.isfinite(val)
    cv = np.concatenate([[0.0], np.cumsum(np.where(fin, val, 0.0))])
    cn = np.concatenate([[0], np.cumsum(fin)])
    hi, lo = np.searchsorted(ed, d, "right"), np.searchsorted(ed, d - 365, "right")
    vsum, nval = cv[hi] - cv[lo], cn[hi] - cn[lo]
    m = np.asarray(mcap, dtype=float)
    with np.errstate(divide="ignore", invalid="ignore"):
        ratio = np.where((nval > 0) & np.isfinite(m) & (m > 0), vsum * 1e6 / m, np.nan)
    covered = np.asarray(covered, dtype=bool)
    w90, w365 = covered & (d - 90 >= st_day), covered & (d - 365 >= st_day)
    return {"N_cov": np.where(covered, 1.0, np.nan),
            "N_n_contract_90": np.where(w90, n90, np.nan),
            "N_n_contract_365": np.where(w365, n365, np.nan),
            "N_n_contract_large_365": np.where(w365, nl, np.nan),
            "N_large_counterparty_flag": np.where(w365, (nl > 0).astype(float), np.nan),
            "N_days_since_contract": np.where(covered, ds, np.nan),
            "N_contract_value_to_mcap": np.where(w365, ratio, np.nan)}


def stage_features():
    ev = pd.read_parquet(OUT_EV)
    ev = ev[ev["class"].isin(EVENT_CLASSES) & ev.confidence.isin(COUNT_CONF)].copy()
    G = pq.read_table(SRC["G"], columns=["fdate", "symbol"]).to_pandas()
    G = G[G.fdate >= GRID_START].sort_values(["symbol", "fdate"]).reset_index(drop=True)
    cov = coverage_table()
    cs = cik_symbols()
    s2start = {}
    for r in cov.itertuples():
        for sym in cs.get(int(r.cik), []):
            if pd.notna(r.cov_start):
                s2start[sym] = min(s2start.get(sym, r.cov_start), r.cov_start)
    prog = json.loads(PROGRESS.read_text()) if PROGRESS.exists() else {}
    data_end = pd.Timestamp(prog.get("data_end", prog.get("zip_end", "2026-09-03")))
    mc = pd.read_parquet(SRC["MC"], columns=["fdate", "symbol", "mcap_pit_usd", "confidence", "foreign_form", "mcap_flag"])
    G = G.merge(mc, on=["fdate", "symbol"], how="left")
    trust = G.confidence.isin(["high", "medium"]) & ~G.foreign_form.fillna(False).astype(bool) & (G.mcap_flag.fillna("") != "turnover")
    mcap = G.mcap_pit_usd.where(trust & (G.mcap_pit_usd > 0))
    gday = ((G.fdate - EPOCH).dt.days).values.astype(np.int64)
    out = {k: np.full(len(G), np.nan) for k in ("N_n_contract_90", "N_n_contract_365", "N_days_since_contract",
                                                 "N_contract_value_to_mcap", "N_large_counterparty_flag",
                                                 "N_n_contract_large_365", "N_cov")}
    ev["day"] = ((ev.eff_date - EPOCH).dt.days).astype(np.int64)
    by_sym = {s: g.sort_values("day") for s, g in ev.groupby("symbol")}
    idx_by_sym = G.groupby("symbol").indices
    for sym, ix in idx_by_sym.items():
        st = s2start.get(sym)
        if st is None:
            continue
        d = gday[ix]
        fd = G.fdate.values[ix]
        covered = (fd >= np.datetime64(st)) & (fd <= np.datetime64(data_end + pd.Timedelta(days=7)))
        g = by_sym.get(sym)
        st_day = (st - EPOCH).days
        if g is None:
            ed, val, lg = np.array([], dtype=np.int64), np.array([]), np.array([], dtype=bool)
        else:
            ed, val, lg = g.day.values, g.value_usd_m.values.astype(float), g.large_counterparty.values.astype(bool)
        res = symbol_features(ed, val, lg, d, st_day, covered, mcap.values[ix])
        for k, v in res.items():
            out[k][ix] = v
    L = pd.DataFrame({"fdate": G.fdate.values, "symbol": G.symbol.values})
    for k, v in out.items():
        L[k] = v.astype("float32")
    L = L.sort_values(["fdate", "symbol"]).reset_index(drop=True)
    atomic_parquet(L, OUT_N)
    cov_rows = L[L.N_cov == 1]
    meta = {"built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "rows": len(L), "symbols": int(L.symbol.nunique()),
            "covered_rows": int(len(cov_rows)), "covered_symbols": int(cov_rows.symbol.nunique()),
            "cov_start_counts": pd.Series(list(s2start.values())).astype(str).value_counts().to_dict(),
            "events_counted": int(len(ev)), "data_end": str(data_end.date()),
            "event_classes_counted": list(EVENT_CLASSES), "confidence_counted": list(COUNT_CONF)}
    OUT_META.write_text(json.dumps(meta, indent=1, default=str))
    log(f"layer N: {len(L):,} rows, covered {len(cov_rows):,} rows / {meta['covered_symbols']} symbols; "
        f"mean N_n_contract_365 on covered rows {cov_rows.N_n_contract_365.mean():.3f}; value/mcap non-null {int(L.N_contract_value_to_mcap.notna().sum()):,}")
    return L, meta


# ------------------------------------------------------------------ validate
def all_8k_index():
    """Every 8-K row known locally (zip plan + tail), for the recall denominator."""
    plan = pd.read_parquet(PLAN)[["cik", "acc", "filed", "accepted", "items", "doc", "tier"]]
    frames = [plan]
    if TAILF.exists():
        frames.append(pd.read_parquet(TAILF)[["cik", "acc", "filed", "accepted", "items", "doc", "tier"]])
    return pd.concat(frames, ignore_index=True).drop_duplicates("acc")


def stage_validate(seed=2026, n_print=20):
    c = pd.read_parquet(OUT_CLS)
    ev = pd.read_parquet(OUT_EV)
    idx = all_8k_index()
    sw = pd.read_parquet(SWEEPF) if SWEEPF.exists() else pd.DataFrame(columns=["acc"])
    u = target_universe()
    deals = r2_deal_windows(u)
    d = pd.read_csv(SRC["R2"])
    rows = []
    for r in deals.itertuples():
        f8 = idx[(idx.cik == r.cik) & (idx.filed >= r.lo) & (idx.filed <= r.hi)]
        scope = f8.loc[f8["items"].map(lambda s: bool({"1.01", "7.01", "8.01"} & items_set(s))).astype(bool).values]
        e = ev[(ev.cik == r.cik) & (ev.eff_date >= r.lo) & (ev.eff_date <= r.hi + pd.Timedelta(days=1))]
        cc = c[c.acc.isin(scope.acc)]
        if len(f8) == 0:
            status, why = "no 8-K", "no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only)"
        elif len(e):
            status, why = "hit", f"{e['class'].iloc[0]} | {e.counterparty.iloc[0]} | {e.rule.iloc[0]}"
        elif len(scope) == 0:
            status, why = "miss", "8-K items " + "; ".join(sorted(set(f8["items"]))) + " (no 1.01/7.01/8.01)"
        elif len(cc) == 0:
            in_sweep = scope.acc.isin(sw.acc).any()
            status, why = "miss", ("7.01/8.01 8-K not fetched: " + ("sweep hit was not a press-release document" if in_sweep
                                                                     else "no contract phrase found by the full-text sweep"))
        else:
            best = cc.sort_values("label").iloc[0]
            status, why = "miss", f"classified {best['label']} ({best['cls'] or best['excl']}; {best['rule']}; direction {best['direction']}) - {best['mode']}"
        dr = d.loc[r.deal_row]
        rows.append({"date": str(r.date.date()), "supplier": r.symbol, "buyer": dr.buyer, "deal_type": dr.deal_type,
                     "value_usd_m": dr.value_usd_m, "source_type": dr.source_type, "n_8k": len(f8), "n_scope": len(scope),
                     "items": "; ".join(sorted(set(f8["items"]))), "status": status, "detail": why})
    rec = pd.DataFrame(rows)
    # deal types that are not customer contracts (equity, JV, M&A, investment frameworks) and deals whose 8-K in the
    # window was only an earnings release (Item 2.02) are reported separately: by design they are not 8-K contract events
    rec["contract_type"] = ~rec.deal_type.astype(str).str.contains(r"(?i)equity|\bJV\b|M&A|investment|framework")
    rec["earnings_only"] = rec["items"].map(lambda s: bool(s) and all("2.02" in x for x in s.split("; "))) | \
        rec.detail.str.contains("2.02") | rec.detail.str.contains("Item 2.02")
    den = rec[rec.status != "no 8-K"]
    den_scope = den[den.n_scope > 0]
    den_ct = den[den.contract_type]
    den_ct_ne = den_ct[~den_ct.earnings_only]
    hit = lambda x: int((x.status == "hit").sum())  # noqa: E731
    recall = {"deals_verified_us_supplier": int(len(rec)), "with_8k": int(len(den)), "with_in_scope_8k": int(len(den_scope)),
              "hits": hit(den),
              "recall_vs_any_8k": round(hit(den) / len(den), 3) if len(den) else None,
              "recall_vs_in_scope_8k": round(hit(den_scope) / len(den_scope), 3) if len(den_scope) else None,
              "contract_type_with_8k": int(len(den_ct)), "hits_contract_type": hit(den_ct), "hits_contract_type_not_earnings_only": hit(den_ct_ne),
              "recall_contract_type": round(hit(den_ct) / len(den_ct), 3) if len(den_ct) else None,
              "contract_type_not_earnings_only": int(len(den_ct_ne)),
              "recall_contract_type_not_earnings_only": round(hit(den_ct_ne) / len(den_ct_ne), 3) if len(den_ct_ne) else None}
    # item-code financing rule check (random sample of pure-financing 1.01 filings that were fetched anyway)
    pf = c[c.tier == 2]
    pf_check = {"n": int(len(pf)), "labels": pf.label.value_counts().to_dict(),
                "contract_share": round(float((pf.label == "contract").mean()), 3) if len(pf) else None}
    # counts per year and class (unique filings, all symbols of a CIK collapse to one)
    ef = ev.drop_duplicates("acc")
    by_year = pd.crosstab(ef.eff_date.dt.year, ef["class"])
    by_conf = ef.confidence.value_counts().to_dict()
    # 20 random classified filings with their rule hits (events; seed fixed after the rules were frozen)
    smp = ef.sample(n=min(n_print, len(ef)), random_state=seed)
    cj = c.set_index("acc")
    lines = []
    for r in smp.to_dict(orient="records"):
        x = cj.loc[r["acc"]]
        x = x.iloc[0] if isinstance(x, pd.DataFrame) else x
        lines.append({"symbol": r["symbol"], "filed": str(pd.Timestamp(r["filed"]).date()), "item": r["item"], "class": r["class"],
                      "counterparty": r["counterparty"], "value_usd_m": r["value_usd_m"], "term_years": r["term_years"],
                      "confidence": r["confidence"], "direction": r["direction"], "rule": r["rule"],
                      "hits_contract": x["hits_lead_contract"], "hits_exclude": x["hits_lead_exclude"], "lead": str(x["lead"])[:300], "url": r["url"]})
    res = {"built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"), "recall": recall, "pure_financing_rule": pf_check,
           "events_unique_filings": int(len(ef)), "events_rows": int(len(ev)), "by_confidence": by_conf,
           "by_year_class": {int(y): {k: int(v) for k, v in row.items()} for y, row in by_year.iterrows()},
           "recall_rows": rec.to_dict(orient="records"), "random_sample": lines,
           "labels": c.groupby(["mode", "label"]).size().rename("n").reset_index().to_dict(orient="records")}
    OUT_VAL_JS.write_text(json.dumps(res, indent=1, default=str))
    write_validation_md(res, rec, by_year, ef)
    return res, rec, by_year, smp


def md_table(df):
    cols = [str(c) for c in df.columns]
    out = ["| " + " | ".join([str(df.index.name or "")] + cols) + " |", "|" + "---|" * (len(cols) + 1)]
    for i, row in df.iterrows():
        out.append("| " + " | ".join([str(i)] + [str(v) for v in row.values]) + " |")
    return "\n".join(out)


def write_validation_md(res, rec, by_year, ef):
    r = res["recall"]
    L = ["# Contract events (lane D-N) - validation v0", "",
         f"Built {res['built_utc']} by `code/build_contract_events_us.py validate`. Event set: {res['events_unique_filings']} unique 8-K filings "
         f"({res['events_rows']} symbol rows); confidence {res['by_confidence']}. Layer-N features count classes customer/supply/capacity/power "
         "at confidence high or medium.", "",
         "## Recall against research/R2_deals.csv (verified deals, US supplier, an 8-K by the supplier within -3..+10 days)", "",
         f"- {r['deals_verified_us_supplier']} verified deals map to a US 8-K filer; {r['with_8k']} had an 8-K in the window; {r['hits']} found -> "
         f"recall {r['recall_vs_any_8k']:.0%} of deals with any 8-K, {r['recall_vs_in_scope_8k']:.0%} of deals with an Item 1.01/7.01/8.01 8-K.",
         f"- Customer-contract deal types only (equity investments, JVs, M&A and investment frameworks removed): {r['hits_contract_type']}/{r['contract_type_with_8k']} = "
         f"{r['recall_contract_type']:.0%}; also removing deals whose only 8-K was an earnings release (Item 2.02): "
         f"{r['hits_contract_type_not_earnings_only']}/{r['contract_type_not_earnings_only']} = {r['recall_contract_type_not_earnings_only']:.0%}.", "",
         "| date | supplier | buyer | deal type | status | detail |", "|---|---|---|---|---|---|"]
    for x in rec.itertuples():
        L.append(f"| {x.date} | {x.supplier} | {str(x.buyer)[:40]} | {x.deal_type} | {x.status} | {str(x.detail)[:110]} |")
    pf = res["pure_financing_rule"]
    L += ["", f"## Item-code financing rule check: {pf['n']} randomly sampled Item 1.01 + 2.03 filings (no 3.02/7.01/8.01) were fetched "
          f"and classified anyway: {pf['labels']} -> contract share {pf['contract_share']}.", "",
          "## Unique event filings by effective year and class (all confidences)", "", md_table(by_year), "",
          "## 20 random event filings with their rule hits (seed 2026, drawn after the rules were frozen) - for human precision review", ""]
    for i, x in enumerate(res["random_sample"], 1):
        L.append(f"{i}. **{x['symbol']}** {x['filed']} item {x['item']} | {x['class']} | {x['confidence']} | dir {x['direction']} | cp {x['counterparty']} | "
                 f"${x['value_usd_m']}m | {x['term_years']}y | {x['rule']} | contract hits: {x['hits_contract'] or '-'} | exclusion hits: {x['hits_exclude'] or '-'}  ")
        L.append(f"   lead: {x['lead'][:260]}  ")
        L.append(f"   {x['url']}")
    OUT_VAL_MD.write_text("\n".join(L) + "\n")


# ------------------------------------------------------------------ feature doc (generated)
OUT_DOC = ROOT / "docs/FEATURES_N.md"


def write_features_doc():
    from contract_rules_n import LARGE
    ev = pd.read_parquet(OUT_EV)
    ef = ev.drop_duplicates("acc")
    cnt = ef[ef["class"].isin(EVENT_CLASSES) & ef.confidence.isin(COUNT_CONF)]
    L = pd.read_parquet(OUT_N)
    cov = L[L.N_cov == 1]
    meta = json.loads(OUT_META.read_text())
    val = json.loads(OUT_VAL_JS.read_text())
    prog = json.loads(PROGRESS.read_text())
    plan = pd.read_parquet(PLAN)
    st = pd.read_parquet(FETCHED)
    core, early = plan[plan.group == "core"], plan[plan.group == "early"]
    r = val["recall"]
    by_all = pd.crosstab(ef.eff_date.dt.year, ef["class"], margins=True, margins_name="all")
    by_cnt = pd.crosstab(cnt.eff_date.dt.year, cnt["class"], margins=True, margins_name="all")
    desc = cov[[c for c in L.columns if c.startswith("N_") and c != "N_cov"]].describe().T
    D = [
        "# FEATURES_N - customer-contract 8-K events (US), point-in-time (lane D-N)",
        f"Generated by `code/build_contract_events_us.py` on {datetime.now(timezone.utc).isoformat(timespec='minutes')} -> "
        f"`data/contract_events_us.parquet` ({len(ev):,} rows = {len(ef):,} filings x symbols of the filer), "
        f"`data/contract_filings_classified_us.parquet` (every fetched document with its label and rule hits), `data/layer_N_us.parquet` "
        f"({len(L):,} rows keyed (fdate, symbol) on the growth-model dataset_deep_v4a month-end grid from 2010-01; N_ columns float32).",
        "Rules: `code/contract_rules_n.py` (no ML). Cache: `data/edgar_8k_text/` (gzip, every response). Validation: "
        "`results/contract_events_validation_v0.md` / `.json`. Tests: `tests/test_layer_N.py`.", "",
        "## Sources and scope",
        f"- Filing index: growth-model `data/edgar/submissions.zip` (SEC bulk, ends {prog.get('zip_end')}; accession, items, acceptance time, primary "
        f"document), then data.sec.gov submissions JSON for core CIKs with 8-Ks after it (tail to {prog.get('data_end')}).",
        f"- Universe: `data/theme_universe_core_union.parquet` ({core.cik.nunique()} CIKs with 8-Ks since 2015) and the earlier-cycle US rows of "
        f"`data/theme_universe_pit.parquet` ({early.cik.nunique()} further CIKs, NOT fetched - see budget).",
        "- Documents: the primary 8-K of every Item 1.01 filing (core, 2015-01 ->), except Item 1.01 + 2.03 filings without 3.02/7.01/8.01 "
        f"(item-code financing rule: {int((core.i101 & core.pure_fin).sum()):,} core filings; a random {val['pure_financing_rule']['n']} were fetched "
        f"anyway and {val['pure_financing_rule']['labels']} -> 0 contracts). Item 7.01/8.01 announcements (no 1.01, no 2.02/2.01/5.07/1.03) come from an "
        "EDGAR full-text sweep of the core CIKs (contract phrases, yearly windows), one document per filing (EX-99.1 press release, else the 8-K "
        "body; investor decks dropped by exhibit description). This stands in for the brief's '8.01 where the title mentions an agreement' "
        "(the index has no titles) and adds 7.01, where many deals are furnished (Core Scientific-CoreWeave 2024 was 7.01, Hut 8-Fluidstack 8.01).",
        f"- Fetched {len(st):,} documents, all status ok; ~{6235:,} SEC requests at <= 5/s (3.4/s observed), User-Agent with SEC_CONTACT.", "",
        "## Point-in-time rules",
        "1. Effective date = acceptance time in New York, +1 day when accepted after 16:00:00 ET (lane D-B / growth-model rule); filed + 1 day "
        "without a time. A filing accepted on a Friday evening carries Monday's filing date but is public at acceptance, so eff_date can be "
        "1-3 days before `filed`. Counted at fdate iff eff_date <= fdate.",
        "2. Only original 8-Ks. One event per filing (the most confident document); repeats of one deal (same filer and counterparty within "
        "10 days, or same filer and class within 3 days without a counterparty) merge into the earliest filing (`n_filings`).",
        "3. Coverage: a symbol is covered from 2015-01-01 when every in-scope filing of its CIK since then was classified "
        f"({', '.join(f'{v} symbols from {k}' for k, v in meta['cov_start_counts'].items())}); counts over a window are NaN unless the whole window lies in coverage; NaN outside coverage "
        "(earlier-cycle-only names, foreign filers without 8-Ks, before 2015). Coverage ends 7 days after the data end.",
        "", "## Rule set (first match wins; every decision is stored with its rule and phrase hits)",
        "- Scope text: Item 1.01 section plus items it incorporates by reference (mode i101); for announcements the deal sentences "
        "(strong deal verb + contract phrase in the same or next sentence; boilerplate, intent and retrospective sentences skipped).",
        "- R0 Item 2.01 co-filed -> M&A. R1 warrant vesting on the counterparty's purchases -> supply (Amazon-AAOI/ALAB/Fabrinet, OpenAI-AMD). "
        "R2 contract phrase in the deal sentences, no exclusion -> contract. R3 exclusion only -> excluded (credit, securities, M&A, "
        "investment/JV, related party, employment, indemnification, governance, settlement, office lease). R4 both -> first in text wins, except "
        "settlement / M&A / investment / related-party, which decide. R5 (Item 1.01 only) section vote. R6 bank, broker or equity-line "
        "counterparty -> excluded. Acronyms (MSA, SOW, LTA, PPA) count only with their expansion in the text.",
        "- Class precedence capacity > power > supply > customer/other. Direction: seller vs buyer cues (who provides, who pays, defined roles "
        "such as \"Customer\"/\"Tenant\" vs \"Supplier\"/\"Contractor\", the filer's own aliases); buyer -> `procurement` (not an event).",
        "- Confidence: high = R1, or R2 with seller direction, a counterparty and not an amendment; medium = other seller-direction contracts; "
        "low = direction unknown (about half were the filer buying in development review). Value = largest dollar amount with a contract-value "
        "cue and no financing cue ((i)/(ii) amounts summed); term = 'N-year term', 'term of N years', or 'through 20XX'.",
        "- Large counterparty list (the counterparty's name, or a name given as backstop / parent / end user near the deal; the filer's own "
        "names never count): hyperscalers Microsoft, Amazon/AWS, Google/Alphabet, Meta/Facebook, Oracle, plus unnamed 'hyperscaler' / "
        "'investment-grade tenant' / Fortune 10-100; AI labs OpenAI, Anthropic, xAI; Apple, Tesla, Nvidia, CoreWeave; telcos AT&T, Verizon, "
        "T-Mobile, Sprint, Comcast, Charter, Lumen/CenturyLink, DISH/EchoStar, Vodafone, Deutsche Telekom; utilities NextEra/FPL, Duke, Southern/"
        "Georgia Power, Dominion, AEP, Exelon/ComEd, Xcel, Entergy, PG&E, SCE/Edison, Sempra, Con Edison, National Grid, PPL, FirstEnergy, "
        "Ameren, DTE, Consumers, Evergy, WEC, Constellation, Vistra, TVA, APS, PacifiCorp, NV Energy, Avangrid, Eversource, CenterPoint, Oncor "
        "(regexes: code/contract_rules_n.py LARGE; `counterparty_group` in the event file). Nvidia and CoreWeave extend the brief's list "
        "because lane M-H3's large buyers included them.", "",
        "## Feature dictionary (layer N; classes customer/supply/capacity/power at confidence high or medium)", "",
        "| feature | definition | non-null on covered rows | mean | max |", "|---|---|---|---|---|"]
    defs = {"N_n_contract_90": "contract events with eff_date in (fdate-90d, fdate]",
            "N_n_contract_365": "same over (fdate-365d, fdate]",
            "N_days_since_contract": "fdate - eff_date of the latest event since coverage start (NaN = none seen)",
            "N_contract_value_to_mcap": "sum of disclosed values (USD) of events in the last 365d / PIT market cap at fdate (data/mcap_pit_us.parquet, "
                                        "confidence high/medium, not foreign_form, not turnover-flagged); NaN without a value or a trustworthy cap",
            "N_large_counterparty_flag": "1 if any event in the last 365d has a large counterparty, else 0",
            "N_n_contract_large_365": "count of last-365d events with a large counterparty"}
    for k, dsc in defs.items():
        row = desc.loc[k]
        D.append(f"| `{k}` | {dsc} | {int(row['count']):,} | {row['mean']:.3f} | {row['max']:.2f} |")
    D += [f"| `N_cov` | 1 where the symbol-month is covered, NaN otherwise | {len(cov):,} rows, {cov.symbol.nunique()} symbols | | |", "",
          f"Share of covered rows with >= 1 event in the last 365 days: {(cov.N_n_contract_365 > 0).mean():.2%} "
          f"(by year: " + ", ".join(f"{y} {v:.1%}" for y, v in cov.groupby(cov.fdate.dt.year).N_n_contract_365.apply(lambda s: (s > 0).mean()).items()) + ").",
          "", "## Event counts (unique filings) by effective year and class", "", "All labels in the event file (incl. class other and confidence low):", "",
          md_table(by_all), "", f"Counted in the features ({len(cnt)} filings, {ev[ev.acc.isin(cnt.acc)].symbol.nunique()} symbols; large counterparty "
          f"{cnt.large_counterparty.mean():.0%}, disclosed value {cnt.value_usd_m.notna().mean():.0%}, term {cnt.term_years.notna().mean():.0%}):", "",
          md_table(by_cnt), "", "## Validation (results/contract_events_validation_v0.md)",
          f"- Recall vs R2 verified deals with a US 8-K supplier: {r['hits']}/{r['with_8k']} = {r['recall_vs_any_8k']:.0%} of deals with any 8-K in "
          f"-3..+10 days; {r['recall_contract_type']:.0%} of the {r['contract_type_with_8k']} customer-contract deal types (equity/JV/M&A/frameworks "
          f"removed); {r['recall_contract_type_not_earnings_only']:.0%} of the {r['contract_type_not_earnings_only']} whose 8-K was not only an "
          "earnings release. Misses: deals announced only inside earnings releases (Item 2.02: HUT, IREN, APLD, AMZN, GLW, CIFR-AWS, COHR), "
          "OKLO-Switch (5.02 only), CRWV-OpenAI May 2025 (10-Q), MSFT-OpenAI (restructuring 8-K).",
          "- Precision: 20 random event filings with rule hits are printed in the validation file for human review; development review of "
          "about 150 contract-labelled filings put seller-direction precision near 70-80% and unknown-direction near 50% (hence 'low', not "
          "counted). Main error: supply agreements where the filer is the buyer but no buyer cue is present.",
          "", "## Limits and next steps",
          "- 8-Ks capture a minority of supplier deals: many are press releases without an 8-K, announced inside earnings releases (2.02, not "
          f"read), or filed by foreign issuers on 6-K (NBIS, TSM ... not covered). The counted set is {len(cnt)} filings over 2015-2026, "
          f"{int((cnt.eff_date.dt.year >= 2024).sum())} of them in 2024-26 - far short of the ~470 events H3 asked for; a two-cycle validation "
          "needs earnings-release parsing and 6-K coverage.",
          f"- Not fetched (budget ~6,000 documents): {int((early.i101 & ~early.pure_fin).sum()):,} Item 1.01 filings of {early.cik.nunique()} "
          "earlier-cycle-only CIKs (their N_ features are NaN) and the item-code financing filings. Extend with "
          "`python3 code/build_contract_events_us.py fetch --tiers 6` (~50 min at 3.4/s) after adding a sweep for those CIKs.",
          "- Direction errors remain the main precision risk (supply addenda where the filer buys); the counterparty parser misses some names.",
          "", "## Reproduce (cd bottleneck-beneficiary-model; source ../sp500-dashboard/pipeline/env.sh for SEC_CONTACT)",
          "python3 code/build_contract_events_us.py plan && python3 code/build_contract_events_us.py fetch --tiers 0,1,2 && "
          "python3 code/build_contract_events_us.py sweep && python3 code/build_contract_events_us.py tail && "
          "python3 code/build_contract_events_us.py fetch --tiers 3,4,5,7  (network, cached; reruns are free)",
          "python3 code/build_contract_events_us.py classify && python3 code/build_contract_events_us.py features && "
          "python3 code/build_contract_events_us.py validate  (offline, ~3 min)", "python3 -m pytest -q tests/test_layer_N.py"]
    OUT_DOC.write_text("\n".join(D) + "\n")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["plan", "tail", "sweep", "fetch", "classify", "features", "validate", "all"])
    ap.add_argument("--max-requests", type=int, default=6000)
    ap.add_argument("--tiers", default="0,1,2,3,4,5")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    tiers = [int(t) for t in a.tiers.split(",") if t != ""]
    if a.stage == "plan":
        stage_plan()
    elif a.stage == "fetch":
        stage_fetch(tiers, a.max_requests, a.offline)
    elif a.stage == "sweep":
        stage_sweep(a.max_requests, a.offline)
    elif a.stage == "tail":
        stage_tail(a.max_requests, a.offline)
    elif a.stage == "classify":
        stage_classify()
    elif a.stage == "features":
        stage_features()
    elif a.stage == "validate":
        res, rec, by_year, smp = stage_validate()
        print(json.dumps(res["recall"]), json.dumps(res["pure_financing_rule"]))
        print(by_year.to_string())
        print(rec[["date", "supplier", "buyer", "status", "detail"]].to_string(max_colwidth=110))
        write_features_doc()
