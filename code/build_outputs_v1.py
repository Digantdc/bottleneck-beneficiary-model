#!/usr/bin/env python3
"""build_outputs_v1.py - Lane H: today's two-layer table for the Bottleneck Beneficiary Model (Model Hub entry M-024).

The product is the one decided in results/MODEL_DECISION_v1.md s2, two layers kept apart:
  QUANTITATIVE (validated use) - the point-in-time core AI universe: US filers whose own filings use a core theme's language
      (data/theme_universe_core_union_active.parquet, open spells; themes from data/theme_universe_pit.parquet), listed in ORDER OF
      COMPANY SIZE: market cap in USD billions (mcap_b), largest first, exact ties by symbol (owner decision D-023, 2026-12-17).
      Until then the order was the older v4/v5 score of the price model M-001 (s150_raw). M-001 moved to v6.1 on 2026-12-11 and the
      two versions order this universe almost oppositely; the registered test of both inside it found NO PROVEN ORDER (IC 0.108 live
      vs 0.029 older over 116 monthly cohorts 2016-2025, difference +0.079 [-0.079, +0.297]; the older order won 2019, 2020, 2024 and
      2025: results/m001_order_2026_12.json). Neither score decides what is read first, so both ranks inside the universe are CONTEXT
      columns: rank_moonshot_v5 (older v4/v5 score) and rank_moonshot_live (the version M-001 serves; growth-model MODEL_CARD.json
      outputs.source), with their raw scores score_moonshot_v5 / score_moonshot_live.
      mcap_b = the Cockpit's market cap carried in M-001's v5 score file (fundamentals feed, one source dated as_of; mcap_src tv);
      SEC point-in-time shares x price (data/mcap_pit_us.parquet, lane D-N trust rule; mcap_src pit) only where that is blank.
  JUDGMENT (information, never a rank) - R1 segment -> section-R constraint and its indicator status (data/tightness_indicators.csv
      through code/update_tightness_indicators.py), verified deals (research/R2_deals.csv) and their value / market cap,
      RPO acceleration (data/booked_demand_us.parquet), 8-K contract recency (data/layer_N_us.parquet when lane D-N has built it)
      and a thesis string per name.
No judgment or context column changes the order: rank_in_universe (by mcap_b) is the only order column.

Writes results/outputs_today_v1.csv (one row per current member) and results/outputs_meta_v1.json, atomically.
Research orders: M024_ORDER=v5 (older Moonshot score) or M024_ORDER=serving (live Moonshot score), or --order, rebuild the same table
in that order and write results/outputs_today_v1_order_<v5|serving>.csv + ..._meta.json beside it, never the published list.
M024_ORDER=size (or unset) is the published default.
Offline: local files only, no network. Paths resolve relative to this repo and its sibling repos (growth-model, sp500-dashboard).
Run:  python3 code/build_outputs_v1.py [--top 15] [--order size|v5|serving]
"""
import argparse
import importlib.util
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROJ = ROOT.parent
SRC = {
    "universe": ROOT / "data/theme_universe_core_union_active.parquet",   # merged core spells, strictly active months
    "spells": ROOT / "data/theme_universe_pit.parquet",                    # per-theme PIT spells (lane D-U)
    "m001": PROJ / "growth-model/results/scores_today_v5.csv",             # M-001 older scores (US rows = v4 model) + market data
    "m001_card": PROJ / "growth-model/MODEL_CARD.json",                    # outputs.source = the scores M-001 serves (live)
    "order_test": ROOT / "results/m001_order_2026_12.json",                # registered test of both Moonshot orders (D-023)
    "r1": ROOT / "research/R1_beneficiaries.csv",
    "r1_map": ROOT / "research/R1_supply_chain_map.md",
    "tightness": ROOT / "data/tightness_indicators.csv",
    "tightness_code": ROOT / "code/update_tightness_indicators.py",
    "deals": ROOT / "research/R2_deals.csv",
    "mcap": ROOT / "data/mcap_pit_us.parquet",
    "booked": ROOT / "data/booked_demand_us.parquet",
    "layer_n": ROOT / "data/layer_N_us.parquet",
    "layer_n_meta": ROOT / "data/layer_N_meta.json",
    "cockpit_universe": PROJ / "sp500-dashboard/data/universe.csv",       # name/sector fallback only
}
OUT_CSV = ROOT / "results/outputs_today_v1.csv"
OUT_META = ROOT / "results/outputs_meta_v1.json"

CORE = ["ai_buildout_core", "power", "memory", "packaging_optics", "cooling", "capacity", "pivot"]   # = build_layer_T_pit.CORE
THEME_LABEL = {"ai_buildout_core": "AI core", "power": "DC power", "memory": "memory", "packaging_optics": "packaging/optics",
               "cooling": "cooling", "capacity": "AI/HPC capacity", "pivot": "mining+HPC"}   # pivot = HPC/AI-cloud language + bitcoin/mining
FLOOR_DVOL_M, FLOOR_PRICE = 10.0, 5.0      # the walk-forward liquidity floor (code/wf_theme.py: exp(log_dv) >= 1e7, exp(log_price) >= 5)
VERIFIED = ("VERIFIED-PRIMARY", "VERIFIED-PRESS")
MCAP_TRUST = ("high", "medium")            # lane D-N's trust rule: high/medium confidence, not a 20-F/40-F/6-K filer, no turnover flag
MCAP_MAX_AGE_DAYS = 45
RECENT_CONTRACT_DAYS = 365                 # the thesis mentions an 8-K contract only when it is this recent
RPO_DECILE_MIN_NAMES = 20
MCAP_DP = 6                                # mcap_b written to $1K: the Hub re-sorts on it, so near-ties must not round together

# The list's order (M024_ORDER / --order). size = the published default (owner decision D-023, 2026-12-17); v5 and serving are
# research orders by a Moonshot score and write side files (out_paths), never the published list.
DEFAULT_ORDER = "size"
ORDERS = {"size": ("mcap_b", "company size (market cap, largest first)", "size rank", "no market cap"),
          "v5": ("score_moonshot_v5", "older Moonshot score (M-001 v4/v5 s150_raw)", "older-Moonshot rank", "not scored by M-001 v4/v5"),
          "serving": ("score_moonshot_live", "live Moonshot score (the version M-001 serves)", "live-Moonshot rank",
                      "not scored by the live M-001")}          # order -> (order column, label, thesis rank text, why unranked)
CONTEXT_TIP = "context — neither Moonshot score is proven inside this group (D-023)"

# Short labels for research/R1_supply_chain_map.md section R (rows 1-15); test_outputs_v1 checks they stay aligned.
CONSTRAINT_SHORT = {
    1: "firm power + grid interconnection (US)", 2: "DRAM/HBM supply", 3: "gas turbines, transformers, switchgear",
    4: "InP lasers (optics)", 5: "substrates (T-glass/ABF)", 6: "leading-edge logic + CoWoS", 7: "powered DC shells",
    8: "rack power + cooling", 9: "nearline storage (HDD/eSSD)", 10: "back-end test + bonding tools", 11: "electrical labour/EPC",
    12: "copper + cable", 13: "rare-earth/Ga/Ge policy cliff", 14: "financing/credit (demand risk)", 15: "EDA/IP gates (not binding)",
}

# R1 segment -> section-R constraint id. Basis: the section-R rows, the segment lists that data/tightness_indicators.csv ties to each
# r1_constraint, and the R1 section that places the segment's product inside the constraint (s-numbers below). None = R1 ranks no
# constraint for the segment (networking is 'balanced' per R1 s5; gases, water and server PCBs have no 2026 evidence in R1).
# A ticker named in section R's Beneficiaries column overrides this map (see constraint_for).
SEG2CON = {
    # s1 compute: output follows the slowest of HBM, CoWoS, optics and power; section R's gate for compute is #6
    "compute-gpu": 6, "compute-asic": 6, "compute-server": 6, "compute-china": 6, "compute-ip": 15,
    # s2 memory, s6 storage
    "memory-hbm": 2, "memory-dram": 2, "memory-interface": 2, "memory-nor": 2, "hbm-equipment": 2, "substrate-memory": 2,
    "memory-nand": 9, "storage-hdd": 9, "storage-systems": 9, "storage-components": 9,
    # s3 foundry, packaging, substrates
    "foundry-packaging": 6, "foundry-china": 6, "packaging-osat": 6, "wafer-materials": 6, "materials-chemicals": 6,
    "substrate-abf": 5, "substrate-tglass": 5, "substrate-materials": 5, "substrate-glass": 5, "pcb-materials": 5,
    "pcb-server": None,
    # s4 optics: InP lasers gate the optical chain (silicon photonics foundries included)
    "optics-laser": 4, "optics-substrate": 4, "optics-epi": 4, "optics-module": 4, "optics-cpo": 4, "optics-sipho": 4,
    "optics-dsp": 4, "optics-fiber": 4, "optics-test": 4, "foundry-specialty": 4,
    # s5 networking: balanced, no section-R constraint
    "network-switch": None, "network-cable": None, "network-fabric": None,
    # s7 power generation: firm power (#1), large gas turbines (#3), EPC capacity (#11)
    "power-ipp": 1, "power-utility": 1, "power-engine-btm": 1, "power-fuelcell": 1, "power-battery": 1, "power-btm-services": 1,
    "power-gas-supply": 1, "power-nuclear-fuel": 1, "power-nuclear-components": 1, "power-smr": 1, "power-campus": 1,
    "power-gasturbine": 3, "power-epc": 11,
    # s8 grid
    "grid-transformer": 3, "grid-switchgear": 3, "grid-hardware": 1, "grid-epc": 11, "grid-cable": 12, "grid-powerconv": 8,
    # s9 cooling, s10 shells and builders, s11 capacity providers
    "cooling": 8, "cooling-power": 8, "dc-reit": 7, "dc-builder": 11, "miner-pivot": 7, "neocloud": 14,
    # s12 equipment and test
    "equip-wfe": 6, "equip-metrology": 6, "equip-inspection": 6, "equip-photomasks": 6, "equip-subsystems": 6,
    "equip-test": 10, "equip-bonding": 10, "test-handler": 10, "test-consumable": 10, "test-services": 10,
    # s13 materials, s14 EDA/IP
    "materials-copper": 12, "materials-ree": 13, "materials-gases": None, "materials-water": None,
    "eda-ip": 15, "eda-test": 15,
}

QUANT_COLS = ["symbol", "name", "market", "sector", "in_universe", "member_since", "themes", "rank_in_universe", "mcap_b",
              "mcap_src", "floored", "in_universe_floored"]
CONTEXT_RANK_COLS = ["rank_moonshot_v5", "rank_moonshot_live"]   # D-023: both Moonshot ranks inside the universe, context only
JUDGMENT_COLS = ["segment_r1", "constraint", "constraint_id", "constraint_ids_all", "constraint_basis", "constraint_status",
                 "constraint_detail", "deals_verified_n", "deals_value_usd_m", "deals_value_to_mcap", "deals_last", "deals_kinds",
                 "rpo_accel", "rpo_accel_flag", "contract_event_recent", "thesis"]
CONTEXT_COLS = ["dvol_m", "score_moonshot_v5", "score_moonshot_live"]
COLUMNS = QUANT_COLS + CONTEXT_RANK_COLS + JUDGMENT_COLS + CONTEXT_COLS


# ------------------------------------------------------------------ helpers
def _rel(p):
    return os.path.relpath(p, ROOT)


def _mtime(p):
    return datetime.fromtimestamp(os.path.getmtime(p)).strftime("%Y-%m-%d") if os.path.exists(p) else None


def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _atomic_write_text(path, text):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(text)
    os.replace(tmp, path)


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return None if np.isnan(f) else f


# ------------------------------------------------------------------ quantitative layer
def covers(df, month):
    """Spells covering 'YYYY-MM': entry_month <= month < exit_month (exit null = still a member) - build_theme_universe.members_at."""
    return df[df.entry_month.notna() & (df.entry_month <= month) & (df.exit_month.isna() | (df.exit_month > month))]


def current_members(active, spells, month):
    """-> DataFrame symbol, member_since, themes for the names active in >= 1 core theme in `month`, plus the set of symbols whose
    per-theme spells disagree with the merged universe file (should be empty)."""
    a = covers(active, month).groupby("symbol", as_index=False).entry_month.min().rename(columns={"entry_month": "member_since"})
    s = spells[(spells.market == "US") & spells.pit.astype(bool) & spells.theme.isin(CORE)]
    s = covers(s, month)
    th = s.groupby("symbol").theme.apply(lambda t: "|".join(x for x in CORE if x in set(t)))
    a["themes"] = a.symbol.map(th).fillna("")
    mismatch = sorted(set(a.symbol) ^ set(th.index))
    return a, mismatch


def rank_within(scores):
    """1 = highest score; NaN scores get no rank; ties broken by symbol (scores is indexed by symbol)."""
    s = pd.to_numeric(scores, errors="coerce").dropna()
    order = sorted(s.index, key=lambda k: (-s[k], k))
    r = pd.Series(np.arange(1, len(order) + 1), index=order)
    return r.reindex(scores.index).astype("Int64")


# ------------------------------------------------------------------ judgment layer
def parse_section_r(md_text):
    """research/R1_supply_chain_map.md section R -> {id: {"label": str, "tickers": [..]}}."""
    out, on = {}, False
    for line in md_text.splitlines():
        if line.startswith("## "):
            on = line.startswith("## R.")
            continue
        if not on or not re.match(r"^\|\s*\d+\s*\|", line):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        cid = int(cells[0])
        toks = re.split(r"[\s,;]+", cells[-1])
        out[cid] = {"label": cells[1], "tickers": [t for t in toks if re.fullmatch(r"[A-Z0-9]{1,6}(?:[.\-][A-Z0-9]{1,4})?", t)]}
    return out


def named_constraints(section_r):
    named = {}
    for cid, row in section_r.items():
        for t in row["tickers"]:
            named.setdefault(t, set()).add(cid)
    return {t: sorted(v) for t, v in named.items()}


def constraint_for(ticker, segment, named, seg2con=SEG2CON):
    """-> (primary id or None, all ids, basis). A ticker named in section R keeps the segment's constraint when that is one of its
    named rows, else its highest-ranked named row; otherwise the segment map decides."""
    seg = segment if isinstance(segment, str) and segment else None
    seg_id = seg2con.get(seg) if seg else None
    ids = named.get(ticker, [])
    if ids:
        primary = seg_id if seg_id in ids else min(ids)
        return primary, sorted(set(ids) | ({seg_id} if seg_id else set())), "named in R1 section R"
    if seg_id:
        return seg_id, [seg_id], "R1 segment map"
    if seg:
        return None, [], "segment has no section-R constraint"
    return None, [], "not in R1 map"


def aggregate_status(statuses, stale=None):
    """Indicator statuses of one constraint (update_tightness_indicators.status_asof vocabulary) -> (status, detail).
    confirmed: >= half of the indicators with data confirm and none refutes; refuted: the mirror; conflict: confirm and refute
    both present; open: anything else with data; no data: no indicator or no print."""
    st = list(statuses)
    n_stale = int(sum(bool(x) for x in (stale or [])))
    if not st:
        return "no data", "no indicator in data/tightness_indicators.csv"
    c, r, o = st.count("confirmed"), st.count("refuted"), st.count("open")
    cf, nd = st.count("conflict"), st.count("no data")
    with_data = len(st) - nd
    if with_data == 0:
        status = "no data"
    elif cf or (c and r):
        status = "conflict"
    elif c and 2 * c >= with_data:
        status = "confirmed"
    elif r and 2 * r >= with_data:
        status = "refuted"
    else:
        status = "open"
    bits = [f"{c}/{len(st)} confirmed"] + [f"{k} {v}" for k, v in (("open", o), ("refuted", r), ("conflict", cf), ("no data", nd)) if v]
    return status, ", ".join(bits) + (f"; {n_stale} stale" if n_stale else "")


def constraint_status_table(ind):
    """ind = update_tightness_indicators.status_asof(...) -> {id: (status, detail, n_indicators, n_confirmed, n_stale)}."""
    r1 = ind["r1"].astype(str).str.strip()
    out = {}
    for cid in CONSTRAINT_SHORT:
        g = ind[r1 == str(cid)]
        status, detail = aggregate_status(list(g.status), list(g.stale))
        out[cid] = (status, detail, int(len(g)), int((g.status == "confirmed").sum()), int(g.stale.sum()) if len(g) else 0)
    return out


def _deal_date(s):
    s = str(s).strip()
    if re.fullmatch(r"\d{4}-\d{2}", s):                       # month only: dated at month end (conservative for PIT)
        return pd.Timestamp(s + "-01") + pd.offsets.MonthEnd(0)
    return pd.to_datetime(s, errors="coerce")


def deals_summary(r2, as_of):
    """Verified rows (primary or press) per supplier ticker, announced on or before as_of."""
    d = r2[r2.verification.isin(VERIFIED) & r2.supplier_ticker.notna()].copy()
    d["date"] = d.date_announced.map(_deal_date)
    d = d[d.date.notna() & (d.date <= pd.Timestamp(as_of))]
    d["kind"] = d.evidence.astype(str).str.extract(r"v:([A-Za-z\-]+)")[0]
    d["value"] = pd.to_numeric(d.value_usd_m, errors="coerce")
    g = d.groupby("supplier_ticker")
    return pd.DataFrame({
        "deals_verified_n": g.size(),
        "deals_valued_n": g.value.apply(lambda s: int(s.notna().sum())),
        "deals_value_usd_m": g.value.sum(min_count=1),
        "deals_last": g.date.max().dt.strftime("%Y-%m-%d"),
        "deals_kinds": g.kind.apply(lambda s: "|".join(sorted(set(s.dropna())))),
    })


def mcap_table(mc, tv_mcap_b, symbols, as_of):
    """Market cap, USD billions. First the Cockpit's market cap carried in the M-001 file (mcap_src 'tv': one source, dated as_of,
    and ADR ratios and dual share classes are already handled there, where SEC share counts break); else the latest
    data/mcap_pit_us.parquet value at or before as_of when trusted (lane D-N rule: high/medium confidence, not a 20-F/40-F/6-K filer,
    no turnover flag, <= 45 days old; mcap_src 'pit'); else blank. The SEC value led until D-023 (2026-12-17); now that size orders
    the list, the single dated source leads (the SEC value was up to 45 days older and missed share classes, e.g. BX)."""
    as_of = pd.Timestamp(as_of)
    m = mc[(mc.fdate <= as_of) & mc.mcap_pit_usd.notna() & mc.symbol.isin(symbols)]
    m = m.sort_values("fdate").groupby("symbol").tail(1).set_index("symbol")
    ok = (m.confidence.isin(MCAP_TRUST) & ~m.foreign_form.fillna(False).astype(bool) & (m.mcap_flag.fillna("") != "turnover")
          & ((as_of - m.fdate).dt.days <= MCAP_MAX_AGE_DAYS))
    rows = []
    for s in symbols:
        tv = _num(tv_mcap_b.get(s))
        if tv is not None and tv > 0:
            rows.append((s, tv, "tv"))
        elif s in m.index and bool(ok.get(s, False)):
            rows.append((s, float(m.at[s, "mcap_pit_usd"]) / 1e9, "pit"))
        else:
            rows.append((s, np.nan, ""))
    return pd.DataFrame(rows, columns=["symbol", "mcap_b", "mcap_src"]).set_index("symbol")


def rpo_table(bd, floored_us, as_of):
    """RPO acceleration at the latest grid date <= as_of; flag = top decile among floored US names with the feature (the H1
    decile population). -> (frame indexed by symbol: rpo_tag, rpo_accel, rpo_accel_flag), info dict."""
    fd = bd.fdate[bd.fdate <= pd.Timestamp(as_of)].max()
    last = bd[bd.fdate == fd].set_index("symbol")
    pool = last.loc[last.index.isin(floored_us), "rpo_accel"].dropna()
    thr = float(pool.quantile(0.9)) if len(pool) >= RPO_DECILE_MIN_NAMES else np.nan
    out = pd.DataFrame({"rpo_tag": last.rpo.notna(), "rpo_accel": last.rpo_accel})
    flag = pd.Series(pd.NA, index=out.index, dtype="object")
    have = out.rpo_accel.notna()
    if not np.isnan(thr):
        flag[have] = (out.rpo_accel[have] >= thr).astype(bool)
    out["rpo_accel_flag"] = flag
    return out, {"fdate": str(pd.Timestamp(fd).date()), "decile_pool": int(len(pool)),
                 "top_decile_threshold": None if np.isnan(thr) else round(thr, 4)}


def layer_n_table(path, as_of):
    """N_days_since_contract at the latest grid date <= as_of, or None when lane D-N has not built data/layer_N_us.parquet."""
    if not os.path.exists(path):
        return None, None
    n = pd.read_parquet(path, columns=["fdate", "symbol", "N_days_since_contract"])
    fd = n.fdate[n.fdate <= pd.Timestamp(as_of)].max()
    last = n[n.fdate == fd].set_index("symbol").N_days_since_contract
    return last, str(pd.Timestamp(fd).date())


# ------------------------------------------------------------------ thesis
def _fmt_ratio(x):
    return "<0.01x" if x < 0.005 else f"{x:.2f}x"


def _fmt_cap(b):
    return f"${b / 1000:.2f}T" if b >= 1000 else f"${b:.0f}B" if b >= 10 else f"${b:.1f}B" if b >= 0.1 else f"${b * 1000:.0f}M"


def thesis_for(r, n_ranked, order=DEFAULT_ORDER):
    themes = [t for t in str(r.get("themes") or "").split("|") if t]
    parts = [(" + ".join(THEME_LABEL.get(t, t) for t in themes) or "themes n/a") + f" (member since {r.get('member_since')})"]
    cid = r.get("constraint_id")
    if pd.notna(cid):
        stat = r.get("constraint_status")
        st_short = r.get("_status_short") or ""
        parts.append(f"constraint {r.get('constraint')}: {stat}" + (f" {st_short}" if st_short else ""))
    elif isinstance(r.get("segment_r1"), str) and r.get("segment_r1"):
        parts.append(f"constraint none ranked for {r['segment_r1']}: no data")
    else:
        parts.append("constraint none (not in R1 map): no data")
    if not bool(r.get("rpo_tag")):
        bd = "no backlog tag"
    elif _num(r.get("rpo_accel")) is None:
        bd = "RPO tagged, acceleration n/a"
    else:
        pp = 100 * float(r["rpo_accel"])
        txt = f"{pp:+.0f} pp" if abs(pp) <= 100 else (">+100 pp" if pp > 0 else "<-100 pp")      # tiny RPO bases swing by 1000s of pp
        bd = f"RPO accel {txt}" + (" (top decile)" if r.get("rpo_accel_flag") is True else "")
    parts.append("booked demand: " + bd)
    n = int(r.get("deals_verified_n") or 0)
    if n == 0:
        dl = "none verified"
    elif _num(r.get("deals_value_to_mcap")) is not None:
        dl = f"{n} verified, {_fmt_ratio(float(r['deals_value_to_mcap']))} mcap"
    elif _num(r.get("deals_value_usd_m")) is not None:
        dl = f"{n} verified, ${float(r['deals_value_usd_m']) / 1000:.1f}B (mcap n/a)"
    else:
        dl = f"{n} verified, value not stated"
    parts.append("deals: " + dl)
    days = _num(r.get("contract_event_recent"))
    if days is not None and days <= RECENT_CONTRACT_DAYS:
        parts.append(f"contract 8-K {int(days)}d ago")
    _, _, rank_txt, why_na = ORDERS[order]
    rk = r.get("rank_in_universe")
    if pd.notna(rk):
        q = f"{rank_txt} {int(rk)} of {n_ranked}"
        cap = _num(r.get("mcap_b"))
        if order == "size" and cap is not None:
            q += f" (mcap {_fmt_cap(cap)})"
        if not bool(r.get("floored")):
            q += ", below the liquidity floor"
    else:
        q = f"{rank_txt} n/a ({why_na})"
    parts.append(q)
    ctx = [(lab, r.get(k)) for lab, k in (("older", "rank_moonshot_v5"), ("live", "rank_moonshot_live"))]
    parts.append("Moonshot ranks (context, unproven in this group): "
                 + ", ".join(f"{lab} {int(v) if pd.notna(v) else 'n/a'}" for lab, v in ctx))
    return "; ".join(parts)


def _us_rows(path):
    d = pd.read_csv(path)
    us = d[d.market == "US"].drop_duplicates("symbol").set_index("symbol").copy()
    for c in ("serving_model", "validation"):
        if c not in us: us[c] = ""
    return us


def _labels(us, col):
    return sorted(str(v) for v in us[col].dropna().unique() if str(v))


def m001_scores(src=SRC):
    """Both M-001 score files, US rows indexed by symbol -> (base, live, info).
    base = the older v4/v5 file (growth-model/results/scores_today_v5.csv): names, sectors, $ volume, price, the Cockpit's market
           cap and the score date (as_of) for the whole list, plus the older score s150_raw;
    live = the scores M-001 serves (growth-model/MODEL_CARD.json outputs.source, column `score`); None when the card or the file
           cannot be read, or it points at the base file. A live file dated other than as_of is not used (its rank stays blank)."""
    base = _us_rows(src["m001"])
    as_of = str(pd.to_datetime(base.fdate).max().date())
    info = {"v5": {"path": src["m001"], "version": "v4/v5", "column": "s150_raw", "as_of": as_of,
                   "serving_model": _labels(base, "serving_model"), "validation": _labels(base, "validation"), "status": "ok"},
            "live": {"path": None, "version": None, "column": "score", "as_of": None, "serving_model": [], "validation": [],
                     "status": "not read"}}
    live = None
    try:
        card = json.load(open(src["m001_card"]))
        feed = Path(src["m001_card"]).parent / card["outputs"]["source"]
        if not feed.exists() or feed.name == Path(src["m001"]).name:
            raise FileNotFoundError(f"live feed {feed.name} missing or the same file as the v4/v5 scores")
        live = _us_rows(feed)
        l_asof = str(pd.to_datetime(live.fdate).max().date()) if "fdate" in live else None
        info["live"].update(path=feed, version=str(card.get("version")), as_of=l_asof,
                            serving_model=_labels(live, "serving_model"), validation=_labels(live, "validation"), status="ok")
        if l_asof != as_of:
            info["live"]["status"] = f"not used: live scores dated {l_asof}, the list's market data {as_of}"
            live = None
    except Exception as e:                                   # the list still builds; the live context rank stays blank and the meta says why
        info["live"]["status"] = f"not read ({type(e).__name__}: {str(e)[:120]})"
    if info["live"]["status"] != "ok":
        print(f"WARN live M-001 scores {info['live']['status']}; rank_moonshot_live left blank")
    return base, live, info


def order_evidence(path):
    """The registered test of both Moonshot orders inside this universe (results/m001_order_2026_12.json), for the meta."""
    try:
        d = json.load(open(path))
    except Exception:
        return None
    keep = ("cohorts", "first", "last", "ic_new", "ic_old", "d_ic", "verdict")
    yrs = d.get("by_year") or {}
    return {**{k: d.get(k) for k in keep}, "older_order_won": sorted(y for y, v in yrs.items() if v.get("ic_old", 0) > v.get("ic_new", 0)),
            "path": _rel(path)}


def out_paths(order):
    """The published list for the default order; side files for a research order (never the published list)."""
    if order == DEFAULT_ORDER:
        return OUT_CSV, OUT_META
    return ROOT / f"results/outputs_today_v1_order_{order}.csv", ROOT / f"results/outputs_today_v1_order_{order}_meta.json"


# ------------------------------------------------------------------ build
def build(src=SRC, order=None):
    order = order or os.environ.get("M024_ORDER") or DEFAULT_ORDER
    if order not in ORDERS:
        raise SystemExit(f"M024_ORDER/--order {order!r}: use one of {', '.join(ORDERS)}")
    us, live, m001 = m001_scores(src)
    as_of = m001["v5"]["as_of"]
    month = as_of[:7]

    active = pd.read_parquet(src["universe"])
    spells = pd.read_parquet(src["spells"], columns=["symbol", "market", "theme", "entry_month", "exit_month", "pit", "name"])
    mem, mismatch = current_members(active, spells, month)
    syms = list(mem.symbol)
    df = mem.set_index("symbol")
    df["market"] = "US"
    df["in_universe"] = True

    # names and sectors: M-001 file, else the Cockpit universe, else the SEC filer name
    names = us["name"].to_dict()
    sectors = us["sector"].to_dict()
    if os.path.exists(src["cockpit_universe"]):
        cu = pd.read_csv(src["cockpit_universe"], usecols=["symbol", "name", "sector"]).drop_duplicates("symbol").set_index("symbol")
        names = {**cu["name"].dropna().to_dict(), **names}
        sectors = {**cu["sector"].dropna().to_dict(), **sectors}
    sec_names = spells.dropna(subset=["name"]).drop_duplicates("symbol").set_index("symbol")["name"].to_dict()
    df["name"] = [names.get(s) or sec_names.get(s) or "" for s in syms]
    df["sector"] = [sectors.get(s) or "" for s in syms]

    # market cap: the order (D-023). Rounded before ranking, so sorting the file by mcap_b (desc) then symbol gives rank_in_universe.
    mc = pd.read_parquet(src["mcap"], columns=["fdate", "symbol", "mcap_pit_usd", "confidence", "foreign_form", "mcap_flag"])
    mct = mcap_table(mc, pd.to_numeric(us.mcap_b, errors="coerce").to_dict(), syms, as_of)
    df["mcap_b"] = mct.mcap_b.reindex(syms).round(MCAP_DP).values
    df["mcap_src"] = mct.mcap_src.reindex(syms).values

    # context: both Moonshot scores and their ranks inside the universe (1 = highest; ties by symbol). Never the order (D-023).
    df["score_moonshot_v5"] = pd.to_numeric(us.s150_raw.reindex(syms), errors="coerce").values
    df["score_moonshot_live"] = (pd.to_numeric(live["score"].reindex(syms), errors="coerce").values if live is not None
                                 else np.full(len(syms), np.nan))
    df["rank_moonshot_v5"] = rank_within(df["score_moonshot_v5"])
    df["rank_moonshot_live"] = rank_within(df["score_moonshot_live"])

    # quantitative layer: the order (company size by default) and the liquidity floor behind the Hub screen
    order_col = ORDERS[order][0]
    df["rank_in_universe"] = rank_within(df[order_col])
    df["dvol_m"] = pd.to_numeric(us.dvol_m.reindex(syms), errors="coerce").values
    price = pd.to_numeric(us.price_usd.reindex(syms), errors="coerce").values
    df["floored"] = ((df.dvol_m.fillna(0).values >= FLOOR_DVOL_M) & (np.nan_to_num(price) >= FLOOR_PRICE)
                     & df[order_col].notna().values)              # a screened name always has an order value
    df["in_universe_floored"] = df.in_universe & df.floored
    n_ranked = int(df.rank_in_universe.notna().sum())

    # judgment layer: segment -> constraint -> status
    r1 = pd.read_csv(src["r1"])
    r1us = r1[r1.market == "US"].drop_duplicates("ticker").set_index("ticker")
    df["segment_r1"] = r1us.segment.reindex(syms).fillna("").values
    sec_r = parse_section_r(Path(src["r1_map"]).read_text())
    named = named_constraints(sec_r)
    tu = _load_module("update_tightness_indicators_h", src["tightness_code"])
    ind = tu.status_asof(tu.load(str(src["tightness"])), as_of)
    cst = constraint_status_table(ind)
    rows = [constraint_for(s, df.at[s, "segment_r1"], named) for s in syms]
    df["constraint_id"] = pd.array([p for p, _, _ in rows], dtype="Int64")
    df["constraint_ids_all"] = ["|".join(str(i) for i in a) for _, a, _ in rows]
    df["constraint_basis"] = [b for _, _, b in rows]
    df["constraint"] = [f"#{p} {CONSTRAINT_SHORT[p]}" if p else "" for p, _, _ in rows]
    df["constraint_status"] = [cst[p][0] if p else "no data" for p, _, _ in rows]
    df["constraint_detail"] = [cst[p][1] if p else "" for p, _, _ in rows]
    df["_status_short"] = [(f"{cst[p][3]}/{cst[p][2]}" + (f", {cst[p][4]} stale" if cst[p][4] else ""))
                           if p and cst[p][2] and cst[p][0] != "no data" else ""
                           for p, _, _ in rows]

    # deals against market cap
    dl = deals_summary(pd.read_csv(src["deals"]), as_of).reindex(syms)
    df["deals_verified_n"] = dl.deals_verified_n.fillna(0).astype(int).values
    df["deals_value_usd_m"] = dl.deals_value_usd_m.values
    df["deals_last"] = dl.deals_last.fillna("").values
    df["deals_kinds"] = dl.deals_kinds.fillna("").values
    df["deals_value_to_mcap"] = np.where((df.deals_verified_n > 0) & df.deals_value_usd_m.notna() & (df.mcap_b > 0),
                                         df.deals_value_usd_m / (df.mcap_b * 1000.0), np.nan)

    # booked demand (RPO) and 8-K contract recency
    floored_us = set(us.index[(pd.to_numeric(us.dvol_m, errors="coerce") >= FLOOR_DVOL_M)
                              & (pd.to_numeric(us.price_usd, errors="coerce") >= FLOOR_PRICE)])
    bd = pd.read_parquet(src["booked"], columns=["fdate", "symbol", "rpo", "rpo_accel"])
    rpo, rpo_info = rpo_table(bd, floored_us, as_of)
    rpo = rpo.reindex(syms)
    df["rpo_tag"] = rpo.rpo_tag.eq(True).values
    df["rpo_accel"] = rpo.rpo_accel.values
    df["rpo_accel_flag"] = rpo.rpo_accel_flag.values
    ln, ln_fdate = layer_n_table(src["layer_n"], as_of)
    df["contract_event_recent"] = (pd.array(ln.reindex(syms).round().values, dtype="Int64") if ln is not None
                                   else pd.array([pd.NA] * len(syms), dtype="Int64"))

    # thesis, order, rounding
    df = df.reset_index()
    df["thesis"] = [thesis_for(r, n_ranked, order) for r in df.to_dict("records")]
    df = df.sort_values(["rank_in_universe", "symbol"], na_position="last").reset_index(drop=True)
    # mcap_b is already rounded (MCAP_DP) and the Moonshot scores are written exactly as M-001 gives them: rounding an order
    # column creates near-ties that flip the order against rank_in_universe
    for c, nd in (("dvol_m", 2), ("deals_value_usd_m", 1), ("deals_value_to_mcap", 3), ("rpo_accel", 4)):
        df[c] = pd.to_numeric(df[c], errors="coerce").round(nd)
    out = df[COLUMNS].copy()

    meta = make_meta(src, out, as_of, month, us, mismatch, cst, ind, rpo_info, ln_fdate, sec_r, n_ranked, m001, order)
    return out, meta


def ranking_block(src, out, as_of, n_ranked, m001, order):
    """meta.ranking: what orders the list, the market-cap field and date behind it, and the two context ranks (D-023)."""
    col, label, _, why_na = ORDERS[order]
    ctx = {}
    for key, ver in (("rank_moonshot_v5", "v5"), ("rank_moonshot_live", "live")):
        i = m001[ver]
        ctx[key] = {"score_column": key.replace("rank_", "score_"), "source": f"M-001 {i['version'] or ver} {i['column']} (US rows)",
                    "path": _rel(i["path"]) if i["path"] else None, "as_of": i["as_of"], "serving_model": i["serving_model"],
                    "validation": i["validation"], "ranked_in_universe": int(out[key].notna().sum()), "status": i["status"]}
    blk = {"order": order, "order_label": label, "column": col, "direction": "descending", "tiebreak": "symbol A-Z",
           "rank_column": "rank_in_universe", "ranked": n_ranked, "unranked_reason": why_na, "screen_column": "in_universe_floored",
           "decision": "D-023 (owner, 2026-12-17): the list is ordered by company size; both Moonshot ranks are shown as context",
           "context_ranks": ctx, "context_note": CONTEXT_TIP, "order_test": order_evidence(src["order_test"]),
           "research_orders": "M024_ORDER=v5|serving (or --order) writes results/outputs_today_v1_order_<order>.csv + _meta.json, "
                              "never the published list",
           "note": "rank_in_universe is the only order column; the Moonshot ranks and scores are context and every other column is "
                   "information (JUDGMENT) or context"}
    if order == "size":
        blk["cap_field"] = ("mcap_b = market cap, USD billions: the Cockpit's market cap carried in M-001's v5 score file "
                            "(mcap_src tv, dated as_of); SEC point-in-time shares x price where that is blank (mcap_src pit; "
                            "data/mcap_pit_us.parquet, <= 45 days old, high/medium confidence, not a foreign filer)")
        blk["cap_date"] = as_of
        blk["cap_sources"] = out.mcap_src.replace("", "none").value_counts().to_dict()
    return blk


def make_meta(src, out, as_of, month, us, mismatch, cst, ind, rpo_info, ln_fdate, sec_r, n_ranked, m001, order=DEFAULT_ORDER):
    active = pd.read_parquet(src["universe"])
    last_eval = max(str(active.entry_month.max()), str(active.exit_month.dropna().max()))
    r2 = pd.read_csv(src["deals"])
    r2v = r2[r2.verification.isin(VERIFIED)]
    r1 = pd.read_csv(src["r1"])
    r1_dates = pd.to_datetime(r1.evidence_date, errors="coerce", format="%Y-%m-%d")
    first = Path(src["r1_map"]).read_text().splitlines()[0]
    map_asof = (re.search(r"as of (\d{4}-\d{2}-\d{2})", first) or [None, None])[1]
    mc_max = pd.read_parquet(src["mcap"], columns=["fdate"]).fdate.max()
    ti = pd.read_csv(src["tightness"], dtype=str, keep_default_na=False)
    pubs = pd.to_datetime(ti.publication_date, errors="coerce")
    ln_meta = json.load(open(src["layer_n_meta"])) if os.path.exists(src["layer_n_meta"]) else None
    themes_now = pd.Series([t for s in out.themes for t in s.split("|") if t]).value_counts().to_dict()
    status_counts = ind.status.value_counts().to_dict()
    return {
        "as_of": as_of,
        "built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "model": "M-024 Bottleneck Beneficiaries (AI build-out)",
        "decision": "results/MODEL_DECISION_v1.md s2 (two layers kept apart)",
        "universe": {
            "rule": "US filers active in >= 1 core AI theme in the month (merged PIT spells, data/theme_universe_core_union_active.parquet)",
            "month": month, "last_evaluated_quarter_end": last_eval, "members": int(len(out)),
            "ranked": n_ranked, "unranked": int(len(out) - n_ranked),
            "scored_by_m001_v5": int(out.score_moonshot_v5.notna().sum()), "scored_by_m001_live": int(out.score_moonshot_live.notna().sum()),
            "floored": int(out.floored.sum()), "liquidity_floor": {"dvol_usd_m_per_day": FLOOR_DVOL_M, "price_usd": FLOOR_PRICE},
            "themes": {t: int(themes_now.get(t, 0)) for t in CORE},
            "theme_spell_mismatch": mismatch,
        },
        "ranking": ranking_block(src, out, as_of, n_ranked, m001, order),
        "counts": {
            "r1_segment": int((out.segment_r1 != "").sum()),
            "constraint_mapped": int(out.constraint_id.notna().sum()),
            "constraint_status": out.constraint_status.value_counts().to_dict(),
            "deals_verified_names": int((out.deals_verified_n > 0).sum()),
            "deals_verified_rows": int(out.deals_verified_n.sum()),
            "rpo_accel_value": int(out.rpo_accel.notna().sum()),
            "rpo_accel_flag": int((out.rpo_accel_flag == True).sum()),          # noqa: E712 (object column)
            "contract_event_recent_365d": int((pd.to_numeric(out.contract_event_recent, errors="coerce") <= RECENT_CONTRACT_DAYS).sum()),
            "mcap_src": out.mcap_src.replace("", "none").value_counts().to_dict(),
        },
        "constraints": {str(k): {"label": CONSTRAINT_SHORT[k], "status": v[0], "detail": v[1],
                                 "section_r_tickers_us_in_universe": sorted(set(sec_r.get(k, {}).get("tickers", [])) & set(out.symbol))}
                        for k, v in cst.items()},
        "tightness_scoreboard": {"indicators": int(len(ind)), "status_counts": {k: int(v) for k, v in status_counts.items()}},
        "rpo": rpo_info,
        "sources": [
            {"name": "PIT core AI universe (merged spells)", "path": _rel(src["universe"]), "data_through": last_eval, "file_date": _mtime(src["universe"])},
            {"name": "PIT theme spells (lane D-U, EDGAR full text)", "path": _rel(src["spells"]), "file_date": _mtime(src["spells"])},
            {"name": "M-001 v4/v5 scores (US rows: market data, market cap, older Moonshot score)", "path": _rel(m001["v5"]["path"]),
             "data_date": as_of, "file_date": _mtime(m001["v5"]["path"])},
            {"name": f"M-001 live scores (US rows: live Moonshot score, {m001['live']['version'] or 'n/a'})",
             "path": _rel(m001["live"]["path"]) if m001["live"]["path"] else _rel(src["m001_card"]),
             "data_date": m001["live"]["as_of"], "status": m001["live"]["status"],
             "file_date": _mtime(m001["live"]["path"] or src["m001_card"])},
            {"name": "R1 beneficiaries", "path": _rel(src["r1"]), "latest_evidence_date": str(r1_dates.max().date()) if r1_dates.notna().any() else None,
             "file_date": _mtime(src["r1"])},
            {"name": "R1 supply-chain map, section R", "path": _rel(src["r1_map"]), "as_of": map_asof, "file_date": _mtime(src["r1_map"])},
            {"name": "Tightness indicators", "path": _rel(src["tightness"]), "latest_publication": str(pubs.max().date()) if pubs.notna().any() else None,
             "evaluated_as_of": as_of, "file_date": _mtime(src["tightness"])},
            {"name": "R2 deals (verified rows)", "path": _rel(src["deals"]), "verified_rows": int(len(r2v)), "rows": int(len(r2)),
             "latest_verified_announcement": str(r2v.date_announced.max()), "file_date": _mtime(src["deals"])},
            {"name": "PIT market cap", "path": _rel(src["mcap"]), "data_date": str(mc_max.date()), "file_date": _mtime(src["mcap"])},
            {"name": "Booked demand (XBRL RPO)", "path": _rel(src["booked"]), "data_date": rpo_info["fdate"], "file_date": _mtime(src["booked"])},
            {"name": "8-K contract events (lane D-N layer N)", "path": _rel(src["layer_n"]), "data_date": ln_fdate,
             "built_utc": (ln_meta or {}).get("built_utc"), "events_counted": (ln_meta or {}).get("events_counted"),
             "status": "built" if ln_fdate else "not built - contract_event_recent blank", "file_date": _mtime(src["layer_n"])},
            {"name": "Cockpit universe (name/sector fallback)", "path": _rel(src["cockpit_universe"]), "file_date": _mtime(src["cockpit_universe"])},
        ],
        "layers": {"quantitative": QUANT_COLS, "context_ranks": CONTEXT_RANK_COLS, "judgment": JUDGMENT_COLS, "context": CONTEXT_COLS},
    }


def write(out, meta, csv_path=OUT_CSV, meta_path=OUT_META):
    tmp = Path(str(csv_path) + ".tmp")
    out.to_csv(tmp, index=False)
    os.replace(tmp, csv_path)
    _atomic_write_text(meta_path, json.dumps(meta, indent=1, default=str) + "\n")


def print_top(out, k):
    rk = lambda v: f"{int(v)}" if pd.notna(v) else "-"
    print(f"{'#':>3} {'symbol':<6} {'mcap $B':>9} {'src':<3} {'old':>4} {'live':>4} {'screen':<6} {'themes':<30} status")
    for r in out.head(k).itertuples():
        th = "|".join(THEME_LABEL.get(t, t).replace(" ", "") for t in r.themes.split("|"))
        cap = f"{r.mcap_b:,.1f}" if pd.notna(r.mcap_b) else "-"
        print(f"{rk(r.rank_in_universe):>3} {r.symbol:<6} {cap:>9} {r.mcap_src or '-':<3} {rk(r.rank_moonshot_v5):>4} "
              f"{rk(r.rank_moonshot_live):>4} {'yes' if r.in_universe_floored else 'no':<6} {th[:30]:<30} {r.constraint_status}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--top", type=int, default=0, help="print the first N rows")
    ap.add_argument("--order", choices=list(ORDERS), default=None,
                    help="research order (default: M024_ORDER, else size); v5/serving write side files, never the published list")
    a = ap.parse_args(argv)
    order = a.order or os.environ.get("M024_ORDER") or DEFAULT_ORDER
    out, meta = build(order=order)
    csv_path, meta_path = out_paths(order)
    write(out, meta, csv_path, meta_path)
    u, c = meta["universe"], meta["counts"]
    print(f"wrote {_rel(csv_path)} ({len(out)} rows) + {_rel(meta_path)}; as_of {meta['as_of']}; universe {u['members']} members, "
          f"{u['ranked']} ranked by {ORDERS[order][1]}, {u['floored']} floored (screen)")
    lv = meta["ranking"]["context_ranks"]["rank_moonshot_live"]
    print(f"context: Moonshot ranks older v4/v5 {u['scored_by_m001_v5']} names, live {u['scored_by_m001_live']} names "
          f"({lv['status']}); order test {(meta['ranking']['order_test'] or {}).get('verdict', 'n/a')}")
    print(f"judgment: R1 segment {c['r1_segment']}, constraint mapped {c['constraint_mapped']} {c['constraint_status']}; "
          f"deals {c['deals_verified_names']} names; RPO flag {c['rpo_accel_flag']}; 8-K contract <=365d {c['contract_event_recent_365d']}")
    if u["theme_spell_mismatch"]:
        print(f"WARN theme spells disagree with the universe file for {len(u['theme_spell_mismatch'])} symbols")
    if a.top:
        print_top(out, a.top)
    return 0


if __name__ == "__main__":
    sys.exit(main())
