#!/usr/bin/env python3
"""t_pit_rebuild_eval.py - Lane D-T2 evaluation: does the tightness edge survive point-in-time membership?
  prep    writes data/theme_universe_core_union_active.parquet: the AI-era core union restricted to months a name is ACTIVE in >= 1 core
          theme (merged core spells), a strictly PIT universe (the main session's union keeps names through gaps between spells).
  report  reads the walk-forward JSONs written by code/run_t_pit_rebuild.sh plus the old ones, measures the membership leak, reruns the
          M-H2 stock-level tercile test on the new layer (h2_tightness_lead.stock_level, imported) and writes results/T_PIT_REBUILD.md
          (<= 150 lines) + results/T_PIT_REBUILD.json; prints the old-vs-new table (<= 20 lines).
Offline, pandas/pyarrow only. Run: python3 code/t_pit_rebuild_eval.py prep|report"""
import importlib.util
import json
import os
import sys

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R = lambda *p: os.path.join(ROOT, *p)


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, R(rel))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


tp = _load("tp_dt2", "code/build_layer_T_pit.py")
ACTIVE_U = R("data", "theme_universe_core_union_active.parquet")


def key_to_month(k):
    return None if k >= tp.OPEN else f"{int(k) // 12:04d}-{int(k) % 12 + 1:02d}"


def active_union():
    sp = tp.load_spells(themes=tuple(tp.CORE))
    rows = []
    for sym, g in sp.sort_values(["symbol", "ek"]).groupby("symbol", sort=True):
        iv = sorted(zip(g.ek.tolist(), g.xk.tolist()))
        s0, e0 = iv[0]
        for s, e in iv[1:]:
            if s <= e0:
                e0 = max(e0, e)
            else:
                rows.append((sym, s0, e0))
                s0, e0 = s, e
        rows.append((sym, s0, e0))
    df = pd.DataFrame(rows, columns=["symbol", "ek", "xk"])
    out = pd.DataFrame({"symbol": df.symbol, "market": "US", "theme": "ai_core_union_active",
                        "entry_month": [key_to_month(k) for k in df.ek], "exit_month": [key_to_month(k) for k in df.xk],
                        "source": "fts_union_active"})
    out.to_parquet(ACTIVE_U, index=False)
    print(f"wrote {os.path.relpath(ACTIVE_U, ROOT)}: {len(out):,} spells, {out.symbol.nunique():,} symbols")
    return out


# ------------------------------------------------------------------ report
RUNS = {"old": "walkforward_theme_v1.json", "repro": "walkforward_theme_v1_oldT_repro.json", "new": "walkforward_theme_v1_pitT.json",
        "nocust": "walkforward_theme_v1_pitT_nocust.json", "strict": "walkforward_theme_v1_pitT_strict.json",
        "active": "walkforward_theme_active_pitT.json", "ew": "walkforward_theme_v1_pitT_ew.json",
        "active_ew": "walkforward_theme_active_pitT_ew.json"}
CFG6 = ["bench_mom", "bench_vol", "bench_rand", "logit_P", "logit_T", "logit_PT"]
CYC = ["5g_2019", "ev_2019", "solar_2019"]
PREDS = R("validation", "theme_preds_dt2")
OUT_MD, OUT_JS = R("results", "T_PIT_REBUILD.md"), R("results", "T_PIT_REBUILD.json")
K, NB, SEED = 10, 300, 7                                   # the harness's top-K, bootstrap reps and seed


def jl(name):
    path = R("results", name)
    return json.load(open(path)) if os.path.exists(path) else {}


def preds(run, cfg):
    return pd.read_parquet(os.path.join(PREDS, run, f"{cfg}.parquet"))


def topk(P):
    """Exactly wf_theme.topk_metrics' selection: floored rows, top K by p within (theme, fd), ties by row order."""
    F = P[P.floored].copy()
    F["rk"] = F.groupby(["theme", "fd"]).p.rank(ascending=False, method="first")
    return F, F[F.rk <= K]


def boot(v):
    v = np.asarray(pd.Series(v).dropna(), float)
    if len(v) < 10:
        return [None, None]
    rng = np.random.default_rng(SEED)
    b = [v[rng.choice(len(v), len(v))].mean() for _ in range(NB)]
    return [float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))]


def mstat(s):
    """month-EW mean (pp) and month-bootstrap CI of a per-month series"""
    return {"pp": float(s.mean() * 100), "ci": [None if c is None else c * 100 for c in boot(s)], "months": int(s.notna().sum())}


def leak_diag():
    r1 = set(pd.read_csv(tp.SRC["R1"]).query("market == 'US'").ticker)
    oldS = pd.read_parquet(tp.lt.OUT_S, columns=["fdate", "symbol", "T_comp"]).rename(columns={"fdate": "fd", "T_comp": "old_T"})
    newS = pd.read_parquet(tp.OUT_S["main"], columns=["fdate", "symbol", "T_theme", "T_n_themes", "T_active"]).rename(columns={"fdate": "fd"})
    tag = lambda D: D.merge(oldS, on=["fd", "symbol"], how="left").merge(newS, on=["fd", "symbol"], how="left").assign(
        hasT=lambda d: d.old_T.notna(), r1=lambda d: d.symbol.isin(r1), gap=lambda d: d.T_active.eq(0), multi=lambda d: d.T_n_themes.gt(1))
    out = {}
    F, _ = topk(preds("walkforward_theme_v1_pitT", "logit_T"))
    F = tag(F)
    g = F.groupby("fd")
    out["floored_all"] = mstat(g.excess.mean())
    out["floored_oldT"] = mstat(F[F.hasT].groupby("fd").excess.mean())
    out["floored_noT"] = mstat(F[~F.hasT].groupby("fd").excess.mean())
    out["floored_gap"] = mstat(F[F.gap].groupby("fd").excess.mean())
    out["floored_active"] = mstat(F[~F.gap].groupby("fd").excess.mean())
    out["base_share"] = {"oldT": float(F.hasT.mean()), "r1": float(F.r1.mean()), "gap": float(F.gap.mean()), "multi": float(F.multi.mean())}
    picks = {}
    for lab, run, cfg in (("old logit_T", "walkforward_theme_v1_oldT_repro", "logit_T"), ("old logit_PT", "walkforward_theme_v1_oldT_repro", "logit_PT"),
                          ("new logit_T", "walkforward_theme_v1_pitT", "logit_T"), ("new logit_PT", "walkforward_theme_v1_pitT", "logit_PT"),
                          ("bench_vol", "walkforward_theme_v1_pitT", "bench_vol"), ("logit_P", "walkforward_theme_v1_pitT", "logit_P"),
                          ("active logit_T", "walkforward_theme_active_pitT", "logit_T"), ("ew logit_T", "walkforward_theme_v1_pitT_ew", "logit_T"),
                          ("ew logit_PT", "walkforward_theme_v1_pitT_ew", "logit_PT"), ("active bench_vol", "walkforward_theme_active_pitT", "bench_vol"),
                          ("active logit_P", "walkforward_theme_active_pitT", "logit_P"), ("active logit_PT", "walkforward_theme_active_pitT", "logit_PT"),
                          ("active logit_T EW", "walkforward_theme_active_pitT_ew", "logit_T"),
                          ("active logit_PT EW", "walkforward_theme_active_pitT_ew", "logit_PT")):
        P = preds(run, cfg)
        FF, T = topk(P)
        T = tag(T)
        thr = T.groupby(["theme", "fd"]).p.min()
        FF = FF.assign(thr=FF.set_index(["theme", "fd"]).index.map(thr))
        ties = FF[FF.p >= FF.thr]
        ex = T[T.year != 2025]
        picks[lab] = {"top10_month_ew": mstat(T.groupby("fd").excess.mean()), "ties_expanded": mstat(ties.groupby("fd").excess.mean()),
                      "ties_months": int((ties.groupby("fd").size() > K).sum()), "ex2025": mstat(ex.groupby("fd").excess.mean()),
                      "share_oldT": float(T.hasT.mean()), "share_r1": float(T.r1.mean()), "share_gap": float(T.gap.mean()),
                      "share_multi": float(T.multi.mean()), "gap_pick_excess_pp": float(T[T.gap].excess.mean() * 100) if T.gap.any() else None,
                      "by_year_ties": {int(y): float(v * 100) for y, v in ties.groupby(ties.fd.dt.year).excess.mean().items()}}
        if lab == "new logit_T":
            ct = T.groupby([T.fd.dt.year, "T_theme"]).size().unstack(fill_value=0)
            picks[lab]["themes_by_year"] = {int(y): {k: int(v) for k, v in row[row > 0].sort_values(ascending=False).items()} for y, row in ct.iterrows()}
    out["picks"] = picks
    return out


def cycle_panel(theme):
    tu = pd.read_parquet(tp.SRC["TU"])
    return tp.union_panel(tu[tu.theme == theme])        # wf_theme.py with THEME=<theme>: all rows of that theme


def coverage_diag():
    old = pd.read_parquet(tp.lt.OUT_S, columns=["fdate", "symbol", "T_comp"])
    files = {k: pd.read_parquet(v, columns=["fdate", "symbol", "T_comp"]) for k, v in tp.OUT_S.items()}
    r1 = set(pd.read_csv(tp.SRC["R1"]).query("market == 'US'").ticker)
    out = {}
    for lab, panel in [("core_union", tp.union_panel()), ("core_active", tp.union_panel(ACTIVE_U))] + [(t, cycle_panel(t)) for t in CYC]:
        isr = panel.symbol.isin(r1).to_numpy()
        row = {"rows": int(len(panel)), "share_r1": float(isr.mean())}
        for k, S in [("old", old)] + list(files.items()):
            c = tp.coverage(panel, S)
            row[k] = float(c.mean())
            row[k + "_r1"], row[k + "_other"] = float(c[isr].mean()), float(c[~isr].mean())
        out[lab] = row
    return out


def _spread(h2, d, col):
    """M-H2's tercile spread (top minus bottom, month by month) summarised for 2017-25: mean, ex-2025 mean, by year (pp)."""
    d = d.copy()
    d["tq"] = h2.terciles(d, col, "k")
    mt = d.groupby(["k", "tq"]).x12.mean().unstack()
    if 3.0 not in mt or 1.0 not in mt:
        return {"pp": None, "ex2025": None, "years": {}}
    s = (mt[3.0] - mt[1.0]).dropna()
    s = s[(s.index // 12 >= 2017) & (s.index // 12 <= 2025)]
    return {"pp": float(s.mean() * 100), "ex2025": float(s[s.index // 12 < 2025].mean() * 100),
            "years": {int(y): float(v * 100) for y, v in s.groupby(s.index // 12).mean().items()}}


def stock_level_diag():
    import warnings
    h2 = _load("h2_mh2", "code/h2_tightness_lead.py")
    P = h2.load_panel()
    univ = set(pd.read_parquet(h2.SRC["U"]).symbol)
    X = h2.excess(P, univ)
    S = pd.read_parquet(tp.OUT_S["main"])
    S = S[(S.T_active == 1) & (S.fdate <= h2.LAST)].copy()
    S["k"] = h2.mk(S.fdate)
    S["T_segment"] = S.T_theme
    T = pd.read_parquet(tp.OUT_T)
    th = T[T.level == "theme"].copy()
    seg_size = th.groupby("theme").n_members.max()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", category=RuntimeWarning)       # h2's segment bootstrap on years with an empty tercile
        res = h2.stock_level(S, P, X, seg_size)
    D = S[["symbol", "k", "T_comp", "T_n_themes"]].merge(P.loc[P.floored, ["symbol", "k"]], on=["symbol", "k"]) \
        .merge(X[["symbol", "k", "x12"]], on=["symbol", "k"])
    D = D[D.x12.notna() & D.T_comp.notna()]
    extra = {"single_theme": _spread(h2, D[D.T_n_themes == 1], "T_comp"), "multi_theme": _spread(h2, D[D.T_n_themes > 1], "T_comp")}
    # theme level: each month rank the core themes by tight_comp; EW floored member excess, top third minus bottom third; rank IC
    sp = tp.load_spells(themes=tuple(tp.CORE))
    pr = tp.active_pairs(sp, sorted(S.fdate.unique()), baseline=False)
    pr["k"] = h2.mk(pr.fdate)
    M = pr.merge(P.loc[P.floored, ["symbol", "k"]], on=["symbol", "k"]).merge(X[["symbol", "k", "x12"]], on=["symbol", "k"]).dropna(subset=["x12"])
    th["k"] = h2.mk(th.fdate)
    te = M.groupby(["theme", "k"]).x12.agg(["mean", "size"]).reset_index().merge(th[["theme", "k", "tight_comp"]], on=["theme", "k"])
    te = te[(te["size"] >= 3) & te.tight_comp.notna()].copy()
    te["rk"] = te.groupby("k").tight_comp.rank(pct=True)
    s = (te[te.rk > 2 / 3].groupby("k")["mean"].mean() - te[te.rk <= 1 / 3].groupby("k")["mean"].mean()).dropna()
    s = s[(s.index // 12 >= 2017) & (s.index // 12 <= 2025)]
    ic = te.groupby("k")[["tight_comp", "mean"]].apply(lambda g: g.tight_comp.rank().corr(g["mean"].rank()) if len(g) >= 4 else np.nan).dropna()
    ic = ic[(ic.index // 12 >= 2017) & (ic.index // 12 <= 2025)]
    extra["theme_level"] = {"pp": float(s.mean() * 100), "ex2025": float(s[s.index // 12 < 2025].mean() * 100),
                            "years": {int(y): float(v * 100) for y, v in s.groupby(s.index // 12).mean().items()},
                            "ic": float(ic.mean()), "ic_years": {int(y): float(v) for y, v in ic.groupby(ic.index // 12).mean().items()}}
    old = json.load(open(R("results", "h2_tightness_lead_v0.json")))["test3"]
    return {"new": res, "old": old, "extra": extra}


def gap_picks():
    """Union picks in gap months (names kept by the union only because they re-enter a core theme later) vs active months."""
    S = pd.read_parquet(tp.OUT_S["main"], columns=["fdate", "symbol", "T_active"]).rename(columns={"fdate": "fd"})
    out = {}
    for cfg in ("bench_vol", "logit_P", "logit_T"):
        _, T = topk(preds("walkforward_theme_v1_pitT", cfg))
        T = T.merge(S, on=["fd", "symbol"], how="left")
        gap = T.T_active.eq(0)
        top = T[gap].groupby("symbol").excess.agg(["size", "mean"]).sort_values("size", ascending=False).head(4)
        out[cfg] = {"share_gap": float(gap.mean()), "gap_pp": float(T[gap].excess.mean() * 100), "active_pp": float(T[~gap].excess.mean() * 100),
                    "top_gap_names": {k: [int(r["size"]), float(r["mean"] * 100)] for k, r in top.iterrows()}}
    return out


def top_members(themes=("memory", "power", "pivot", "solar_2019")):
    T = pd.read_parquet(tp.OUT_T, columns=["fdate", "theme", "top_member", "top_share"])
    last = T[T.fdate == T.fdate.max()].set_index("theme")
    return [(t, last.loc[t, "top_member"], float(last.loc[t, "top_share"])) for t in themes if t in last.index]


def cell(r, ci=True):
    if not r:
        return "-"
    c = r.get("top10_excess_ci_pp") or [None, None]
    s = f"{r['top10_excess_pp']:+.1f}"
    return s + (f" [{c[0]:+.1f}, {c[1]:+.1f}]" if ci and c[0] is not None else "")


def pooled(run, cfg):
    return run.get(cfg, {}).get("pooled", {})


def f1(x, d=1, pct=False, sign=True):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "-"
    x = x * 100 if pct else x
    return f"{x:+.{d}f}" if sign else f"{x:.{d}f}"


def fy(v):
    """whole-pp cell without a '-0' for small negatives"""
    return "-" if v is None or not np.isfinite(v) else ("+0" if abs(v) < 0.5 else f"{v:+.0f}")


def ms(m):
    c = m["ci"]
    return f"{m['pp']:+.1f}" + (f" [{c[0]:+.1f}, {c[1]:+.1f}]" if c[0] is not None else "")


def render(W, C, Lk, Cov, SL, G):
    o, n, nc, st, ac = W["old"], W["new"], W["nocust"], W["strict"], W["active"]
    pk = Lk["picks"]
    L = ["# T_PIT_REBUILD - does the tightness edge survive point-in-time membership? (lane D-T2, 2026-10-08)",
         "Code: `code/build_layer_T_pit.py` (layer), `code/run_t_pit_rebuild.sh` (walk-forward reruns), `code/t_pit_rebuild_eval.py` (this report; "
         "numbers in `results/T_PIT_REBUILD.json`). Layer doc: `docs/FEATURES_T_pit.md`. Old = `results/walkforward_theme_v1.json` (T from R1's "
         "hindsight list, lane D-T); new = `results/walkforward_theme_v1_pitT.json` (T from lane D-U's PIT themes). Same universe "
         "(`data/theme_universe_core_union.parquet`), same harness, same seeds: every benchmark reproduces to the digit.", "",
         "## Verdict", verdict_text(W, C, Lk, Cov, SL, G), "",
         "## 1. What was rebuilt",
         "- Segments = D-U's EDGAR full-text themes (US, `pit` = True): core pool ai_buildout_core, power, memory, packaging_optics, cooling, "
         "capacity, pivot; cycle pool adds 5g_2019, ev_2019, solar_2019, semi_shortage_2021, crypto_mining_2017. A name enters a theme's Sum/Sum "
         "only in months entry_month <= m < exit_month; theme composites and features otherwise follow lane D-T exactly (D-B fact engine, matched "
         "Sum/Sum, expanding percentiles of strictly earlier months). Spells starting 2015-03 (first evaluable FTS quarter) also form the 2010-15 "
         "percentile baseline (theme rows flagged `baseline`; no symbol row before its own entry).",
         "- Symbol files (keyed fdate, symbol; T_ names as the harness): several themes -> max composite (`T_theme`, `T_themes`); "
         "`T_grp_comp` = mean composite over the name's themes. Gap months inside the core union carry the last active theme set "
         "(`T_active` = 0) so missingness says nothing; `_strict` drops them; `_nocust` removes the hyperscaler capex component and T_cust_*/T_cb_*; "
         "`_cycles` uses the cycle pool (the core-pool file leaves 5G/EV/solar members outside AI themes without T, i.e. the shortcut again).",
         "- Harness: `code/wf_theme.py` gained env overrides `T_FILE` (default `layer_T_symbol.parquet`, unchanged) and `PRED_DIR` (so reruns do "
         "not overwrite `validation/theme_preds/`); snapshot `state/snapshots/wf_theme.py.20261008-134545.bak`.", "",
         "## 2. Coverage: share of walk-forward member-months with T_comp",
         "| universe (rows) | old D-T: all / R1 names / others | new main | new strict | new no-cust | new cycle pool |", "|---|---|---|---|---|---|"]
    for lab in ["core_union", "core_active"] + CYC:
        c = Cov[lab]
        L.append(f"| {lab} ({c['rows']:,}) | {c['old']:.2f} / {c['old_r1']:.2f} / {c['old_other']:.2f} | {c['main']:.3f} | {c['strict']:.2f} | "
                 f"{c['nocust']:.3f} | {c['cycles']:.3f} |")
    L += ["Old T existed for 96% of R1 names' member-months and 0% of the others: inside the union 'has T' = 'is on today's R1 list'. "
          "New main: 99.9% (tested >= 95% overall and for both groups in `tests/test_layer_T_pit.py`).", "",
          "## 3. Walk-forward, AI-era core union (OOS 2019-25, floored top-10 per month, 12m excess vs the union EW)",
          "| config | old excess pp [CI] | new excess pp [CI] | Q5 prec old / new (base 0.183) | hit50 old / new | median pick old / new | lose>50% old / new |",
          "|---|---|---|---|---|---|---|"]
    for c in CFG6:
        a, b = pooled(o, c), pooled(n, c)
        L.append(f"| {c} | {cell(a)} | {cell(b)} | {a.get('q5_precision', 0):.3f} / {b.get('q5_precision', 0):.3f} | {a.get('hit50', 0):.3f} / "
                 f"{b.get('hit50', 0):.3f} | {f1(a.get('median_pick_ret'), 0, True)}% / {f1(b.get('median_pick_ret'), 0, True)}% | "
                 f"{f1(a.get('share_lose_half'), 1, True, False)}% / {f1(b.get('share_lose_half'), 1, True, False)}% |")
    for lab, run in (("no-cust", nc), ("strict (NaN in gaps)", st), ("EW member-median composite", W["ew"])):
        for c in ("logit_T", "logit_PT"):
            b = pooled(run, c)
            L.append(f"| {c} {lab} | | {cell(b)} | - / {b.get('q5_precision', 0):.3f} | - / {b.get('hit50', 0):.3f} | - / "
                     f"{f1(b.get('median_pick_ret'), 0, True)}% | - / {f1(b.get('share_lose_half'), 1, True, False)}% |")
    yrs = sorted(set(o["logit_T"]["by_year"]) | set(n["logit_T"]["by_year"]))
    L += ["", "By year, top-10 excess pp (old / new; T rows identical in a theme, so 'ties' = top-10 with every name tied at the cut-off included):",
          "| config | " + " | ".join(yrs) + " | ex-2025 (month-EW) |", "|---" * (len(yrs) + 2) + "|"]
    for c, lab in (("logit_T", "logit_T"), ("logit_PT", "logit_PT")):
        L.append(f"| {lab} old / new | " + " | ".join(f"{o[c]['by_year'].get(y, {}).get('top10_excess_pp', float('nan')):+.0f} / "
                                                   f"{n[c]['by_year'].get(y, {}).get('top10_excess_pp', float('nan')):+.0f}" for y in yrs)
                 + f" | {pk['old ' + c]['ex2025']['pp']:+.1f} / {pk['new ' + c]['ex2025']['pp']:+.1f} |")
    L.append("| logit_T ties old / new | " + " | ".join(f"{pk['old logit_T']['by_year_ties'].get(int(y), float('nan')):+.0f} / "
                                                     f"{pk['new logit_T']['by_year_ties'].get(int(y), float('nan')):+.0f}" for y in yrs)
             + f" | pooled {pk['old logit_T']['ties_expanded']['pp']:+.1f} / {pk['new logit_T']['ties_expanded']['pp']:+.1f} |")
    for c in ("logit_T", "logit_PT"):
        L.append(f"| {c} EW new | " + " | ".join(fy(W['ew'][c]['by_year'].get(y, {}).get('top10_excess_pp', float('nan'))) for y in yrs)
                 + f" | {pk['ew ' + c]['ex2025']['pp']:+.1f} |")
    for c in ("bench_vol", "logit_P"):
        L.append(f"| {c} | " + " | ".join(f"{n[c]['by_year'].get(y, {}).get('top10_excess_pp', float('nan')):+.0f}" for y in yrs)
                 + f" | {pk[c]['ex2025']['pp']:+.1f} |")
    tb = pk["new logit_T"]["themes_by_year"]
    L += ["New logit_T picks by theme (count of top-10 slots): " + "; ".join(
        f"{y} " + ", ".join(f"{k} {v}" for k, v in list(d.items())[:2]) for y, d in tb.items()) + ".", "",
          "## 4. How much was the membership leak (core union, OOS months, floored names, month-EW 12m excess pp)",
          f"- Any floored name: {ms(Lk['floored_all'])}. Names WITH old T (R1 list): {ms(Lk['floored_oldT'])}. Names without: "
          f"{ms(Lk['floored_noT'])}. A random pick from the R1 names alone beats a random floored pick by "
          f"{Lk['floored_oldT']['pp'] - Lk['floored_all']['pp']:+.1f} pp.",
          f"- Old logit_T {pk['old logit_T']['top10_month_ew']['pp']:+.1f} = {Lk['floored_all']['pp']:+.1f} (random floored) + "
          f"{Lk['floored_oldT']['pp'] - Lk['floored_all']['pp']:.1f} (membership) + "
          f"{pk['old logit_T']['top10_month_ew']['pp'] - Lk['floored_oldT']['pp']:.1f} (T values within the R1 list): the leak is "
          f"{(Lk['floored_oldT']['pp'] - Lk['floored_all']['pp']) / (pk['old logit_T']['top10_month_ew']['pp'] - Lk['floored_all']['pp']) * 100:.0f}% "
          f"of its margin over a random floored pick. {pk['old logit_T']['share_r1'] * 100:.1f}% of old logit_T picks were R1 names "
          f"(base {Lk['base_share']['r1'] * 100:.0f}%).",
          f"- New logit_T: {pk['new logit_T']['share_r1'] * 100:.0f}% R1 names (PIT theme membership, e.g. power names in 2019-22), "
          f"{pk['new logit_T']['share_multi'] * 100:.0f}% multi-theme names (base {Lk['base_share']['multi'] * 100:.0f}%: the max rule lifts "
          f"them), {pk['new logit_T']['share_gap'] * 100:.0f}% gap-month rows (base {Lk['base_share']['gap'] * 100:.0f}%). Ties at the cut-off in "
          f"{pk['new logit_T']['ties_months']} of 81 months; ties expanded {ms(pk['new logit_T']['ties_expanded'])} vs "
          f"{ms(pk['old logit_T']['ties_expanded'])} old.", "",
          "## 5. The walk-forward universe leaks too: core-union gap months",
          f"`theme_universe_core_union.parquet` keeps a name from its first core entry to its final exit, so months between spells "
          f"({Lk['base_share']['gap'] * 100:.0f}% of floored OOS rows) are in the universe only because the name re-enters a core theme LATER. "
          f"On average gap rows earn {ms(Lk['floored_gap'])} vs active {ms(Lk['floored_active'])}, but the volatile ones are later re-entrants "
          f"in their boom years: bench_vol's gap picks ({G['bench_vol']['share_gap'] * 100:.0f}% of its picks; "
          + ", ".join(f"{k} {v[0]}" for k, v in G['bench_vol']['top_gap_names'].items())
          + f") earned {G['bench_vol']['gap_pp']:+.1f} pp vs {G['bench_vol']['active_pp']:+.1f} for its active picks; logit_P "
          f"{G['logit_P']['gap_pp']:+.1f} vs {G['logit_P']['active_pp']:+.1f}; new logit_T {G['logit_T']['gap_pp']:+.1f} vs "
          f"{G['logit_T']['active_pp']:+.1f}. Rerun on strictly active months (`data/theme_universe_core_union_active.parquet` = merged core "
          "spells; `results/walkforward_theme_active_pitT.json`; first OOS year 2020, too few training rows for 2019):",
          "| config | union (main session) | active-only (PIT) | Q5 prec union / active |", "|---|---|---|---|"]
    for c in CFG6:
        a, b = pooled(n, c), pooled(ac, c)
        L.append(f"| {c} | {cell(a)} | {cell(b)} | {a.get('q5_precision', 0):.3f} / {b.get('q5_precision', 0):.3f} |")
    for c in ("logit_T", "logit_PT"):
        a, b = pooled(W["ew"], c), pooled(W["active_ew"], c)
        L.append(f"| {c} EW | {cell(a)} | {cell(b)} | {a.get('q5_precision', 0):.3f} / {b.get('q5_precision', 0):.3f} |")
    ay = [str(y) for y in range(2020, 2026)]
    L += ["", "Active-only universe by year (top-10 excess pp; ex-2025 and ties-expanded are month-EW):",
          "| config | " + " | ".join(ay) + " | ex-2025 | ties expanded |", "|---" * (len(ay) + 3) + "|"]
    for lab, run, c in (("bench_vol", ac, "bench_vol"), ("logit_P", ac, "logit_P"), ("logit_T", ac, "logit_T"), ("logit_T EW", W["active_ew"], "logit_T"),
                        ("logit_PT", ac, "logit_PT"), ("logit_PT EW", W["active_ew"], "logit_PT")):
        d = pk["active " + lab]
        L.append(f"| {lab} | " + " | ".join(fy(run[c]['by_year'].get(y, {}).get('top10_excess_pp', float('nan'))) for y in ay)
                 + f" | {d['ex2025']['pp']:+.1f} | {d['ties_expanded']['pp']:+.1f} |")
    L += ["", "## 6. Earlier cycles (H6), PIT universe per theme, T from the cycle pool (`results/walkforward_cycle_<theme>_pitT.json`)",
          "| theme | config | old (R1 T) | new PIT T | new no-cust | Q5 prec old / new |", "|---|---|---|---|---|---|"]
    for t in CYC:
        oc, nn, nnc = C[t]["old"], C[t]["new"], C[t]["nocust"]
        for c in CFG6:
            a, b, d = pooled(oc, c), pooled(nn, c), pooled(nnc, c)
            if c in ("bench_mom", "bench_vol", "bench_rand", "logit_P") and a and b:
                same = abs(a["top10_excess_pp"] - b["top10_excess_pp"]) < 1e-9
                L.append(f"| {t} | {c} | {cell(a, False)} | {cell(b)}{'' if same else ' (differs!)'} | | {a.get('q5_precision', 0):.3f} / "
                         f"{b.get('q5_precision', 0):.3f} |")
            elif c in ("bench_mom", "bench_vol", "bench_rand", "logit_P"):
                L.append(f"| {t} | {c} | - | {cell(b)} | | - / {b.get('q5_precision', 0):.3f} |")
            else:
                L.append(f"| {t} | {c} | {cell(a)} | {cell(b)} | {cell(d)} | {a.get('q5_precision', 0):.3f} / {b.get('q5_precision', 0):.3f} |")
    nw, od = SL["new"]["L0"], SL["old"]["L0"]
    L += ["", "## 7. Stock level (M-H2 test 3): top-minus-bottom T_comp tercile, 12m excess pp, floored, lag 0",
          f"Old = R1 US names with D-T's T (`results/h2_tightness_lead_v0.json`); new = PIT core-theme members in their active months "
          f"({SL['new']['n_symbols']} symbols) with T from `data/layer_T_symbol_pit.parquet`, run through `h2_tightness_lead.stock_level` unchanged "
          "(CI resamples segments/themes; only 7 themes now, so CIs are coarse).",
          "| year | " + " | ".join(str(y) for y in range(2017, 2026)) + " | 2017-25 [CI] | within momentum | FM slope (t) | lose>50% top / bottom |",
          "|---" * 14 + "|"]
    for lab, d in (("old", od), ("new", nw)):
        p = d["2017-2025"]
        L.append(f"| {lab} | " + " | ".join(f1(d['years'][str(y)]['spread'], 0, True) for y in range(2017, 2026))
                 + f" | {f1(p['spread'], 1, True)} [{f1(p['ci'][0], 1, True)}, {f1(p['ci'][1], 1, True)}] | {f1(p['cond'], 1, True)} | "
                   f"{f1(p['fm_T'][0], 1, True)} ({f1(p['fm_T'][1], 1)}) | {f1(p['lose50_top'], 1, True, False)}% / {f1(p['lose50_bot'], 1, True, False)}% |")
    ex = SL["extra"]
    exo = lambda d: np.mean([d["years"][str(y)]["spread"] for y in range(2017, 2025)]) * 100
    L += [f"Ex-2025 (2017-24 mean): old {exo(od):+.1f}, new {exo(nw):+.1f}. Where the new spread comes from (same sort, 12m excess pp):",
          "| variant | " + " | ".join(str(y) for y in range(2017, 2026)) + " | 2017-25 | ex-2025 |", "|---" * 12 + "|"]
    for lab, d in (("single-theme names only", ex["single_theme"]), ("multi-theme names only", ex["multi_theme"]),
                   ("theme level: EW members, top third minus bottom third of themes", ex["theme_level"])):
        L.append(f"| {lab} | " + " | ".join(f"{d['years'].get(y, float('nan')):+.0f}" for y in range(2017, 2026)) + f" | {d['pp']:+.1f} | {d['ex2025']:+.1f} |")
    L.append(f"Theme-level rank IC of tight_comp vs next-12m member excess: mean {ex['theme_level']['ic']:+.2f}; by year "
             + ", ".join(f"{y} {v:+.2f}" for y, v in ex["theme_level"]["ic_years"].items())
             + ". The max-composite rule ranks multi-theme names (in several AI theme vocabularies at once) above single-theme names, so the "
               "pooled sort mixes tightness with theme breadth.")
    L += ["", "## 8. Files, runs, open issues",
          "- Data: `data/layer_T_pit.parquet` (fdate, theme), `data/layer_T_symbol_pit.parquet` (+ `_nocust`, `_strict`, `_ew`, `_cycles`, `_cycles_nocust`), "
          "`data/layer_T_pit_meta.json`, `data/theme_universe_core_union_active.parquet`. Results: `results/walkforward_theme_v1_pitT*.json`, "
          "`results/walkforward_theme_active_pitT[_ew].json`, `results/walkforward_cycle_{5g,ev,solar}_2019_pitT[_nocust].json`, "
          "`results/walkforward_theme_v1_oldT_repro.json` (old run reproduced for the pick diagnostics). Predictions: `validation/theme_preds_dt2/`.",
          "- Run: `python3 code/build_layer_T_pit.py > state/lane_dt2_build.log 2>&1` (12 s) then `bash code/run_t_pit_rebuild.sh` (~40 s, logs "
          "`state/dt2_wf_*.log`, ends with this report). Tests: `python3 -m pytest -q tests/test_layer_T_pit.py`.",
          "- Open: (1) PIT themes are broad and their Sum/Sum is led by mega-caps and text false positives (largest member's share of theme "
          "revenue at the last fdate: " + ", ".join(f"{t} {m} {sh * 100:.0f}%" for t, m, sh in top_members()) + "; docs/FEATURES_T_pit.md), so T is "
          "a coarse theme-rotation signal; the equal-weight variant removes the weighting (`_ew`), a cleaner PIT segment set (SIC- or "
          "revenue-filtered membership) is untested. "
          "(2) The core union's gap months are a look-ahead (section 5) - the main session should switch the walk-forward universe to "
          "`theme_universe_core_union_active.parquet` or document why not. (3) The harness's within-month tie-break is alphabetical; theme-level "
          "features tie often, so report ties-expanded numbers for T configs. (4) T_cb_* still use R1's compute-buyer list (market-level, "
          "rank-inert)."]
    return "\n".join(L) + "\n"


def verdict_text(W, C, Lk, Cov, SL, G):
    o, n, ac = W["old"], W["new"], W["active"]
    pk = Lk["picks"]
    nl, ol = pooled(n, "logit_T"), pooled(o, "logit_T")
    cy = {t: (pooled(C[t]["old"], "logit_T"), pooled(C[t]["new"], "logit_T"), pooled(C[t]["new"], "logit_P")) for t in CYC}
    sl, ex = SL["new"]["L0"]["2017-2025"], SL["extra"]
    lk = Lk["floored_oldT"]["pp"] - Lk["floored_all"]["pp"]
    marg = pk["old logit_T"]["top10_month_ew"]["pp"] - Lk["floored_all"]["pp"]
    y25 = [r["logit_T"]["by_year"]["2025"]["top10_excess_pp"] for r in (n, W["nocust"], W["strict"], W["ew"], ac, W["active_ew"])]
    return (f"**No: the tightness edge does not survive point-in-time membership as a consistent signal.** With T defined for "
            f"{Cov['core_union']['main'] * 100:.1f}% of core-union member-months (old {Cov['core_union']['old'] * 100:.0f}%, R1 names only), logit_T "
            f"drops from {cell(ol)} to {cell(nl)}; Q5 precision {ol['q5_precision']:.3f} -> {nl['q5_precision']:.3f}, hit50 {ol['hit50']:.2f} -> "
            f"{nl['hit50']:.2f}, level with bench_vol ({cell(pooled(n, 'bench_vol'), False)}) and logit_P ({cell(pooled(n, 'logit_P'), False)}). "
            f"Every PIT variant keeps a positive pooled figure (no-cust {cell(pooled(W['nocust'], 'logit_T'), False)}, strict "
            f"{cell(pooled(W['strict'], 'logit_T'), False)}, equal-weight member-median composite {cell(pooled(W['ew'], 'logit_T'), False)}, its "
            f"logit_PT {cell(pooled(W['ew'], 'logit_PT'), False)}), but that figure is one year: in 2025 the T models rotated into packaging/optics "
            f"names and earned {min(y25):+.0f} to {max(y25):+.0f} pp, while 2019-24 averaged {pk['new logit_T']['ex2025']['pp']:+.1f} (Sum/Sum) and "
            f"{pk['ew logit_T']['ex2025']['pp']:+.1f} (EW) pp a year, against {pk['old logit_T']['ex2025']['pp']:+.1f} for the leaky old layer. The "
            f"leak was most of the old result: today's R1 names alone out-earned a random floored name by {lk:.1f} pp, {lk / marg * 100:.0f}% of old "
            f"logit_T's {marg:.1f} pp margin ({pk['old logit_T']['share_r1'] * 100:.0f}% of its picks were R1 names; the T values added "
            f"~{marg - lk:.1f} pp). The hyperscaler capex pulse carries nothing (logit_T with / without it {cell(nl, False)} / "
            f"{cell(pooled(W['nocust'], 'logit_T'), False)}; it is the same number for every name in a month). The earlier-cycle wins were leak too: "
            f"EV {cell(cy['ev_2019'][0], False)} -> {cell(cy['ev_2019'][1])}, solar {cell(cy['solar_2019'][0], False)} -> {cell(cy['solar_2019'][1])}; "
            f"5G {cell(cy['5g_2019'][0], False)} -> {cell(cy['5g_2019'][1], False)}, below logit_P ({cell(cy['5g_2019'][2], False)}). The stock-level "
            f"T_comp tercile sort on PIT members is {sl['spread'] * 100:+.1f} pp [{sl['ci'][0] * 100:+.1f}, {sl['ci'][1] * 100:+.1f}] (old list "
            f"+0.1), but single-theme names give {ex['single_theme']['pp']:+.1f} and the theme-level rank IC ({ex['theme_level']['ic']:+.2f}) is positive "
            f"only in {', '.join(str(y) for y, v in ex['theme_level']['ic_years'].items() if v > 0)}: theme breadth under the max rule plus the "
            f"2023-25 boom. Separately, the walk-forward universe leaks: the core union keeps names in gap months because they re-enter later "
            f"(bench_vol's gap picks {G['bench_vol']['gap_pp']:+.0f} pp vs {G['bench_vol']['active_pp']:+.0f}); on strictly active months bench_vol is "
            f"{cell(pooled(ac, 'bench_vol'), False)} and logit_P {cell(pooled(ac, 'logit_P'), False)}, so the benchmark bar of +12 pp was itself "
            f"inflated. Drop the 'tightness +15 pp' claim. The only thread worth carrying is the equal-weight T as context next to P (active "
            f"months: logit_PT EW {cell(pooled(W['active_ew'], 'logit_PT'), False)}, ex-2025 {pk['active logit_PT EW']['ex2025']['pp']:+.1f} vs logit_P "
            f"{pk['active logit_P']['ex2025']['pp']:+.1f}), to be re-tested on the active universe as 2026 cohorts mature.")


def console(W, C, Lk):
    o, n, nc = W["old"], W["new"], W["nocust"]
    out = ["config     | old (R1 T)            | new (PIT T)           | no-cust | Q5 old/new",
           "-----------+-----------------------+-----------------------+---------+-----------"]
    for c in CFG6:
        a, b, d = pooled(o, c), pooled(n, c), pooled(nc, c)
        out.append(f"{c:10s} | {cell(a):21s} | {cell(b):21s} | {cell(d, False) if d else '':7s} | {a.get('q5_precision', 0):.3f}/{b.get('q5_precision', 0):.3f}")
    for t in CYC:
        for c in ("logit_T", "logit_PT"):
            a, b, d = pooled(C[t]["old"], c), pooled(C[t]["new"], c), pooled(C[t]["nocust"], c)
            out.append(f"{(t.split('_')[0] + ' ' + c[6:]):10s} | {cell(a):21s} | {cell(b):21s} | {cell(d, False):7s} | {a.get('q5_precision', 0):.3f}/{b.get('q5_precision', 0):.3f}")
    for lab, run in (("T EW", W["ew"]), ("PT EW", W["ew"])):
        c = "logit_" + lab.split()[0]
        out.append(f"{lab:10s} | {'':21s} | {cell(pooled(run, c)):21s} | {'':7s} | -/{pooled(run, c).get('q5_precision', 0):.3f}")
    out.append("active-only universe: " + ", ".join(f"{c} {cell(pooled(W['active'], c), False)}" for c in ("bench_vol", "logit_P", "logit_T"))
               + f", logit_T EW {cell(pooled(W['active_ew'], 'logit_T'), False)}, logit_PT EW {cell(pooled(W['active_ew'], 'logit_PT'), False)}")
    pk = Lk["picks"]
    out.append(f"leak: R1-only random {Lk['floored_oldT']['pp']:+.1f} vs any floored {Lk['floored_all']['pp']:+.1f}; old picks R1 "
               f"{pk['old logit_T']['share_r1'] * 100:.0f}%; new logit_T ex-2025 {pk['new logit_T']['ex2025']['pp']:+.1f}, ties-expanded "
               f"{pk['new logit_T']['ties_expanded']['pp']:+.1f}")
    return out


def report():
    W = {k: jl(v) for k, v in RUNS.items()}
    C = {t: {"old": jl(f"walkforward_cycle_{t}.json"), "new": jl(f"walkforward_cycle_{t}_pitT.json"),
             "nocust": jl(f"walkforward_cycle_{t}_pitT_nocust.json")} for t in CYC}
    for c in CFG6:   # the reproduction must match the archived old run exactly
        a, b = pooled(W["old"], c), pooled(W["repro"], c)
        assert a.get("top10_excess_pp") == b.get("top10_excess_pp"), (c, a.get("top10_excess_pp"), b.get("top10_excess_pp"))
    Lk = leak_diag()
    Cov = coverage_diag()
    SL = stock_level_diag()
    G = gap_picks()
    md = render(W, C, Lk, Cov, SL, G)
    with open(OUT_MD, "w") as fh:
        fh.write(md)
    js = {"coverage": Cov, "leak": Lk, "stock_level_new": SL["new"], "stock_level_extra": SL["extra"], "gap_picks": G, "runs": RUNS,
          "cycles": {t: {k: {c: pooled(v, c) for c in CFG6} for k, v in d.items()} for t, d in C.items()},
          "core": {k: {c: pooled(v, c) for c in CFG6} for k, v in W.items()}}
    with open(OUT_JS, "w") as fh:
        json.dump(js, fh, indent=1, default=lambda x: None if isinstance(x, float) and not np.isfinite(x) else str(x))
    for line in console(W, C, Lk):
        print(line)
    print(f"wrote {os.path.relpath(OUT_MD, ROOT)} ({md.count(chr(10))} lines) and {os.path.relpath(OUT_JS, ROOT)}")


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd == "prep":
        active_union()
    elif cmd == "report":
        report()
    else:
        sys.exit("usage: t_pit_rebuild_eval.py prep|report")
