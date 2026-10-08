#!/usr/bin/env python3
"""V1 test 3 - survivorship of the universe-selection claim.
(1) share of active-universe member-months whose symbol is in today's panel (expected 100% by construction);
(2) core-theme filers with NO current Cockpit symbol (data/theme_universe_pit_unmapped.parquet) by year, classified with the SEC
    Form-25/15 delisting register (growth-model/data/delist_register.csv, SEC EDGAR metadata, no prices) and the ticker shown in the
    filing's display name; (3) bound on the claim under explicit return scenarios for the missing former members (market leg held as observed).
Writes validation/v1/out/t3_survivorship.json."""
import re
import numpy as np, pandas as pd
from common import ROOT, GM, load_px, expand_spells, dump, CLAIM_START, CLAIM_END, CORE_THEMES, boot_block

px = load_px()
last_fd = px.fdate.max()
listed_today = set(px[px.fdate == last_fd].symbol)
win = (px.m >= CLAIM_START) & (px.m <= CLAIM_END) & px.fwd_ret.notna()
P = px[win]
MK = P[P.floored]; mk = MK.groupby("m").fwd_ret.mean()
act = pd.read_parquet(f"{ROOT}/data/theme_universe_core_union_active.parquet")
U = expand_spells(act[["symbol", "entry_month", "exit_month"]])
Uw = U[(U.m >= CLAIM_START) & (U.m <= CLAIM_END)]
res = {"window": f"{CLAIM_START}..{CLAIM_END}", "panel_last_fdate": str(last_fd.date())}
# (1) survivor share
memP = Uw.merge(P[["symbol", "m", "floored"]], on=["symbol", "m"], how="left")
res["member_months_total"] = int(len(Uw))
res["member_months_with_panel_row"] = int(memP.floored.notna().sum())
res["member_months_without_panel_row"] = int(memP.floored.isna().sum())
used = memP[memP.floored.astype("boolean").fillna(False).astype(bool)]
res["claim_rows_floored"] = int(len(used))
res["share_claim_rows_symbol_listed_today"] = round(float(used.symbol.isin(listed_today).mean()), 4)
res["share_all_member_months_symbol_listed_today"] = round(float(Uw.symbol.isin(listed_today).mean()), 4)
lastrow = px.groupby("symbol").fdate.max()
nl = used[~used.symbol.isin(listed_today)]
res["not_listed_today"] = {"symbols": int(nl.symbol.nunique()), "rows": int(len(nl)),
                           "last_panel_row_min": str(lastrow[nl.symbol.unique()].min().date()) if len(nl) else None,
                           "last_panel_row_max": str(lastrow[nl.symbol.unique()].max().date()) if len(nl) else None}
nopanel = memP[memP.floored.isna()]
res["no_panel_row_examples"] = nopanel.symbol.value_counts().head(8).to_dict()

# (2) unmapped core-theme filers
un = pd.read_parquet(f"{ROOT}/data/theme_universe_pit_unmapped.parquet")
un = un[un.theme.isin(CORE_THEMES)].copy()
reg = pd.read_csv(f"{GM}/data/delist_register.csv")
reg["filed"] = pd.to_datetime(reg.filed); reg = reg.sort_values("filed").drop_duplicates("cik", keep="last")
cinfo = un.sort_values("entry_month").drop_duplicates("cik")[["cik", "display_name", "sic"]].copy()
cinfo["ticker_at_filing"] = cinfo.display_name.str.extract(r"\(([A-Z0-9\.\-]+(?:,\s*[A-Z0-9\.\-]+)*)\)\s+\(CIK")[0]
cinfo = cinfo.merge(reg[["cik", "cause", "filed", "ticker", "exchange"]], on="cik", how="left")
def klass(r):
    if str(r.sic) == "6770": return "spac"
    if isinstance(r.cause, str): return "delisted:" + r.cause
    if isinstance(r.ticker_at_filing, str): return "ticker_not_in_register"
    return "no_ticker"
cinfo["klass"] = cinfo.apply(klass, axis=1)
res["unmapped_core_filers"] = int(cinfo.cik.nunique())
res["unmapped_core_filers_by_class"] = cinfo.klass.value_counts().to_dict()
UM = expand_spells(un[["cik", "entry_month", "exit_month"]])
UM = UM.merge(cinfo[["cik", "klass", "filed", "sic"]], on="cik", how="left")
UM["delist_m"] = UM.filed.dt.to_period("M")
UM["alive"] = UM.delist_m.isna() | (UM.m < UM.delist_m)
UMw = UM[(UM.m >= CLAIM_START) & (UM.m <= CLAIM_END)]
yr = lambda s: [p.year for p in s]
mapped_by_year = Uw.groupby(yr(Uw.m)).symbol.nunique()
floored_by_year = used.groupby(yr(used.m)).symbol.nunique()
tab = {}
for y in range(CLAIM_START.year, CLAIM_END.year + 1):
    g = UMw[[p.year == y for p in UMw.m]]
    dl = g[g.klass.str.startswith("delisted") & g.alive]
    tab[y] = {"mapped_members": int(mapped_by_year.get(y, 0)), "floored_priced_members": int(floored_by_year.get(y, 0)),
              "unmapped_filers_members": int(g.cik.nunique()),
              "of_which_delisted_former_listed": int(dl.cik.nunique()),
              "delisted_acquisition": int(dl[dl.klass == "delisted:acquisition"].cik.nunique()),
              "delisted_failure_or_other": int(dl[dl.klass != "delisted:acquisition"].cik.nunique()),
              "spac": int(g[g.klass == "spac"].cik.nunique()), "ticker_not_in_register": int(g[g.klass == "ticker_not_in_register"].cik.nunique()),
              "no_ticker": int(g[g.klass == "no_ticker"].cik.nunique())}
    t = tab[y]; t["missing_share_upper"] = round(t["of_which_delisted_former_listed"] / max(1, t["of_which_delisted_former_listed"] + t["floored_priced_members"]), 3)
res["by_year"] = tab
dl_names = cinfo[cinfo.klass.str.startswith("delisted")].copy()
res["delisted_former_members_examples"] = {k: dl_names[dl_names.klass == k].display_name.str.replace(r"\s+\(CIK.*", "", regex=True).head(12).tolist()
                                           for k in dl_names.klass.unique()}

# (3) bound on the claim: missing former members added to the universe EW under return scenarios (market leg as observed)
Ug = used.merge(P[["symbol", "m", "fwd_ret"]], on=["symbol", "m"])
uew = Ug.groupby("m").fwd_ret.mean(); un_n = Ug.groupby("m").size()
miss = UMw[UMw.alive & (UMw.klass.str.startswith("delisted") | (UMw.klass == "spac"))].copy()
miss["months_to_delist"] = [(d - m).n if isinstance(d, pd.Period) else 999 for d, m in zip(miss.delist_m, miss.m)]
miss["in_window"] = miss.months_to_delist <= 12
def scen(name):
    R = []
    for m, g in miss.groupby("m"):
        base = uew.get(m, np.nan)
        r = []
        for k, w in zip(g.klass, g.in_window):
            if k == "spac": r.append(0.0); continue
            fail = k in ("delisted:bankruptcy", "delisted:delisted_noncompliance")
            if name == "worst_all_minus100": r.append(-1.0)
            elif name == "cause_in_window":
                r.append(base if not w else (base if k == "delisted:acquisition" else (-1.0 if fail else -0.5)))
            elif name == "cause_in_window_acq_premium":
                r.append(base if not w else (base + 0.25 if k == "delisted:acquisition" else (-1.0 if fail else -0.5)))
        R.append((m, sum(r), len(r)))
    add = pd.DataFrame(R, columns=["m", "sum", "n"]).set_index("m")
    tot = uew * un_n
    new = (tot.add(add["sum"], fill_value=0)) / (un_n.add(add["n"], fill_value=0))
    D = (new - mk).dropna()
    e = D[[p.year <= 2022 for p in D.index]]
    return {"pooled_pp": round(float(D.mean()) * 100, 2), "ci_block12_pp": [round(c * 100, 2) for c in boot_block(D.values)],
            "years_positive": int((pd.Series(D.values, index=yr(D.index)).groupby(level=0).mean() > 0).sum()),
            "only_2016_2022_pp": round(float(e.mean()) * 100, 2), "only_2016_2022_ci_block12_pp": [round(c * 100, 2) for c in boot_block(e.values)],
            "ex2025_pp": round(float(D[[p.year != 2025 for p in D.index]].mean()) * 100, 2)}
D0 = (uew - mk).dropna()
res["bound"] = {"observed_pp": round(float(D0.mean()) * 100, 2),
                "missing_member_months_alive": int(len(miss)), "missing_member_months_in_12m_before_delisting": int(miss.in_window.sum()),
                "scenarios": {s: scen(s) for s in ("worst_all_minus100", "cause_in_window", "cause_in_window_acq_premium")},
                "assumptions": "missing = core-theme filers delisted per SEC Form 25/15 (or SPACs) while members, before delisting; all assumed to pass the floor; "
                               "worst: every such member-month returns -100% (SPAC 0%); cause: windows ending after delisting get -100% (bankruptcy, "
                               "non-compliance), -50% (deregistration/voluntary/liquidation), acquisition = observed universe EW (premium: +25 pp); market leg unchanged."}
# market-side direction: delisting mix
reg_all = pd.read_csv(f"{GM}/data/delist_register.csv"); reg_all["filed"] = pd.to_datetime(reg_all.filed)
rw = reg_all[(reg_all.filed >= "2016-01-01") & (reg_all.filed <= "2026-09-30")]
spac_mask = rw.sic.fillna(0).astype(int).eq(6770)
res["market_side"] = {"register_delistings_2016_2026": int(len(rw)), "register_non_spac": int((~spac_mask).sum()),
                      "register_cause_share_non_spac": {k: round(float(v), 3) for k, v in rw[~spac_mask].cause.value_counts(normalize=True).items()},
                      "theme_cause_share_non_spac": {k.replace("delisted:", ""): round(float(v), 3) for k, v in
                                                     cinfo[cinfo.klass.str.startswith("delisted")].klass.value_counts(normalize=True).items()},
                      "panel_names_2016": int(px[px.m == pd.Period("2016-01", "M")].symbol.nunique()),
                      "note": "net market-leg bias magnitude is Not measurable (no prices for delisted names in the allowed sources)"}
p = dump("t3_survivorship.json", res)
print({k: res[k] for k in ["member_months_total", "member_months_with_panel_row", "member_months_without_panel_row", "share_claim_rows_symbol_listed_today", "unmapped_core_filers", "unmapped_core_filers_by_class"]})
for y, t in tab.items(): print(y, t)
print("bound", res["bound"]["observed_pp"], res["bound"]["missing_member_months_alive"], res["bound"]["missing_member_months_in_12m_before_delisting"], res["bound"]["scenarios"])
print("market", res["market_side"])
print("examples", {k: v[:8] for k, v in res["delisted_former_members_examples"].items()})
print("wrote", p)
