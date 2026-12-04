#!/usr/bin/env python3
"""update_tightness_indicators.py - Lane D-T part 2 (judgment layer): validate data/tightness_indicators.csv and print the
monthly tightness scoreboard. No web calls: the CSV is hand-maintained (one row per published print; append, never overwrite).

Run:  python3 code/update_tightness_indicators.py                 validate + scoreboard as of today + 12-month grid
      python3 code/update_tightness_indicators.py --asof 2026-06-30 --months 6
      python3 code/update_tightness_indicators.py --check           validate only; exit 1 on any error

Point in time: a print counts at date D only if publication_date <= D (latest_date is the period the value describes).
Threshold grammar (threshold_confirm / threshold_refute; empty = no rule):
  >=X  >X  <=X  <X     compare the latest print with the number X           (numeric directions)
  =word               the latest print equals the word                     (categorical)
  2x<op>X             the latest TWO prints both satisfy <op>X
  falling / nonfalling / rising / nonrising       latest print vs the previous print
  2x_falling / 2x_nonrising / 2x_rising / 2x_nonfalling   two consecutive moves
Status per indicator: confirmed / refuted / open (neither rule met) / conflict (both) / no data; '(stale)' when the latest
print is older than its cadence allows.
"""
import argparse
import datetime as dt
import os
import re
import sys

import pandas as pd

ROOT = os.path.expanduser("~/Trading View/bottleneck-beneficiary-model")
CSV = f"{ROOT}/data/tightness_indicators.csv"
R1 = f"{ROOT}/research/R1_beneficiaries.csv"
SPEC_COLS = ["indicator", "segment", "source_url", "cadence", "latest_value", "latest_date", "publication_date",
             "threshold_confirm", "threshold_refute", "direction"]
EXTRA_COLS = ["r1_constraint", "unit", "value_kind", "evidence", "claim_status", "note"]
DIRECTIONS = {"higher_is_tighter", "lower_is_tighter", "categorical"}
CADENCE_DAYS = {"monthly": 62, "quarterly": 135, "semiannual": 230, "annual": 430, "irregular": 365, "event": None}
KINDS = {"actual", "forecast", "guidance", "statement", "event"}
TO_COLLECT = "to collect"
CMP = re.compile(r"^(2x)?(>=|<=|>|<|=)\s*(.+)$")
TREND = re.compile(r"^(2x_)?(falling|nonfalling|rising|nonrising)$")
STATUS_CODE = {"confirmed": "C", "refuted": "R", "open": "o", "conflict": "!", "no data": "."}


def parse_rule(s):
    """-> ('cmp', twice, op, value) | ('trend', twice, kind) | None for empty; raises ValueError when unparseable."""
    s = "" if s is None or (isinstance(s, float) and pd.isna(s)) else str(s).strip()
    if not s:
        return None
    m = TREND.match(s)
    if m:
        return ("trend", bool(m.group(1)), m.group(2))
    m = CMP.match(s)
    if m:
        op, raw = m.group(2), m.group(3).strip()
        if op == "=":
            return ("cmp", bool(m.group(1)), op, raw)
        return ("cmp", bool(m.group(1)), op, float(raw))
    raise ValueError(f"unparseable rule {s!r}")


def _cmp(v, op, x):
    if op == "=":
        return str(v).strip().lower() == str(x).strip().lower()
    v = float(v)
    return {">=": v >= x, ">": v > x, "<=": v <= x, "<": v < x}[op]


def _move(a, b, kind):
    a, b = float(a), float(b)
    return {"falling": b < a, "nonfalling": b >= a, "rising": b > a, "nonrising": b <= a}[kind]


def eval_rule(rule, hist):
    """hist: list of values, oldest first (PIT). True / False / None (not enough prints)."""
    if rule is None or not hist:
        return None
    if rule[0] == "cmp":
        _, twice, op, x = rule
        if twice:
            return None if len(hist) < 2 else (_cmp(hist[-1], op, x) and _cmp(hist[-2], op, x))
        return _cmp(hist[-1], op, x)
    _, twice, kind = rule
    if twice:
        return None if len(hist) < 3 else (_move(hist[-3], hist[-2], kind) and _move(hist[-2], hist[-1], kind))
    return None if len(hist) < 2 else _move(hist[-2], hist[-1], kind)


def load(path=CSV):
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _date(s):
    try:
        return dt.date.fromisoformat(str(s).strip())
    except ValueError:
        return None


def validate(df, today=None, r1_path=R1):
    """-> (errors, warnings) as lists of strings."""
    today = today or dt.date.today()
    err, warn = [], []
    cols = list(df.columns)
    if cols[:len(SPEC_COLS)] != SPEC_COLS:
        err.append(f"the first columns must be {SPEC_COLS}; got {cols[:len(SPEC_COLS)]}")
        return err, warn
    missing = [c for c in EXTRA_COLS if c not in cols]
    if missing:
        warn.append(f"trailing columns missing: {missing}")
    segs = set()
    if os.path.exists(r1_path):
        segs = set(pd.read_csv(r1_path, usecols=["segment"]).segment.dropna().str.strip())
    for i, r in df.iterrows():
        tag = f"row {i + 2} ({r.indicator or '?'})"
        if not r.indicator.strip():
            err.append(f"{tag}: empty indicator")
        if r.direction not in DIRECTIONS:
            err.append(f"{tag}: direction {r.direction!r} not in {sorted(DIRECTIONS)}")
        if r.cadence not in CADENCE_DAYS:
            err.append(f"{tag}: cadence {r.cadence!r} not in {sorted(CADENCE_DAYS)}")
        kind = r.get("value_kind", "actual") or "actual"
        if kind not in KINDS:
            err.append(f"{tag}: value_kind {kind!r} not in {sorted(KINDS)}")
        for sg in [x.strip() for x in r.segment.split(";") if x.strip()] or [""]:
            if not sg:
                err.append(f"{tag}: empty segment")
            elif segs and sg not in segs:
                err.append(f"{tag}: segment {sg!r} not in R1_beneficiaries.csv")
        if "r1_constraint" in cols and r.r1_constraint.strip():
            if not r.r1_constraint.strip().isdigit() or not 1 <= int(r.r1_constraint) <= 15:
                err.append(f"{tag}: r1_constraint {r.r1_constraint!r} is not an R1 section-R rank 1-15")
        if not r.source_url.startswith("http"):
            warn.append(f"{tag}: source_url is not a URL")
        rules = {}
        for k in ("threshold_confirm", "threshold_refute"):
            try:
                rules[k] = parse_rule(r[k])
            except ValueError as e:
                err.append(f"{tag}: {k} {e}")
                rules[k] = None
        if rules["threshold_confirm"] is None and rules["threshold_refute"] is None:
            err.append(f"{tag}: no confirm and no refute rule")
        elif rules["threshold_refute"] is None:
            warn.append(f"{tag}: no refute rule (can only confirm)")
        elif rules["threshold_confirm"] is None:
            warn.append(f"{tag}: no confirm rule (can only refute)")
        _check_rule_direction(tag, r.direction, rules["threshold_confirm"], rules["threshold_refute"], err)
        v = r.latest_value.strip()
        if v.lower() == TO_COLLECT:
            if r.latest_date.strip() or r.publication_date.strip():
                warn.append(f"{tag}: 'to collect' row carries dates")
            continue
        if not v:
            err.append(f"{tag}: empty latest_value (use '{TO_COLLECT}')")
            continue
        if r.direction in ("higher_is_tighter", "lower_is_tighter"):
            try:
                float(v)
            except ValueError:
                err.append(f"{tag}: latest_value {v!r} is not numeric for {r.direction}")
        ld, pd_ = _date(r.latest_date), _date(r.publication_date)
        if ld is None:
            err.append(f"{tag}: latest_date {r.latest_date!r} is not YYYY-MM-DD")
        if pd_ is None:
            err.append(f"{tag}: publication_date {r.publication_date!r} is not YYYY-MM-DD")
        if pd_ and pd_ > today:
            err.append(f"{tag}: publication_date {pd_} is in the future")
        if ld and pd_ and kind in ("actual", "statement", "event") and pd_ < ld:
            err.append(f"{tag}: {kind} value published {pd_} before the period it describes ends ({ld})")
    keyed = df[df.latest_value.str.lower() != TO_COLLECT]
    dup = keyed[keyed.duplicated(["indicator", "latest_date", "publication_date"], keep=False)]
    for ind in sorted(set(dup.indicator)):
        err.append(f"{ind}: duplicate print (same latest_date and publication_date)")
    for ind, g in df.groupby("indicator"):
        for c in ("direction", "threshold_confirm", "threshold_refute", "cadence"):
            if g[c].nunique() > 1:
                err.append(f"{ind}: {c} differs between prints ({sorted(g[c].unique())})")
    return err, warn


def _check_rule_direction(tag, direction, conf, ref, err):
    up = {"higher_is_tighter": True, "lower_is_tighter": False}.get(direction)
    for name, rule, want_up in (("threshold_confirm", conf, True), ("threshold_refute", ref, False)):
        if rule is None:
            continue
        if direction == "categorical":
            if rule[0] != "cmp" or rule[2] != "=":
                err.append(f"{tag}: categorical indicators need '=word' rules ({name})")
            continue
        if up is None:
            continue
        tight = up if want_up else not up      # True = the rule must point to 'more of the value'
        if rule[0] == "cmp":
            if rule[2] == "=":
                err.append(f"{tag}: '=' rule on a numeric indicator ({name})")
            elif (rule[2] in (">", ">=")) != tight:
                err.append(f"{tag}: {name} operator {rule[2]} contradicts direction {direction}")
        else:
            if (rule[2] in ("rising", "nonfalling")) != tight:
                err.append(f"{tag}: {name} trend '{rule[2]}' contradicts direction {direction}")
    if conf and ref and conf[0] == ref[0] == "cmp" and conf[2] != "=" and ref[2] != "=" and up is not None:
        if (up and conf[3] < ref[3]) or (not up and conf[3] > ref[3]):
            err.append(f"{tag}: confirm threshold {conf[3]} and refute threshold {ref[3]} overlap for {direction}")


def status_asof(df, asof):
    """One row per indicator: status, latest value and dates as known at asof (publication_date <= asof)."""
    asof = pd.Timestamp(asof)
    out = []
    for ind, g in df.groupby("indicator", sort=False):
        first = g.iloc[0]
        have = g[(g.latest_value.str.lower() != TO_COLLECT) & (g.latest_value.str.strip() != "")].copy()
        have["pub"] = pd.to_datetime(have.publication_date, errors="coerce")
        have["per"] = pd.to_datetime(have.latest_date, errors="coerce")
        have = have[have.pub <= asof].sort_values(["pub", "per"], kind="mergesort")
        row = {"indicator": ind, "r1": first.get("r1_constraint", ""), "segment": first.segment, "unit": first.get("unit", ""),
               "status": "no data", "value": "", "period": "", "published": "", "stale": False, "prints": len(have)}
        if len(have):
            hist = list(have.latest_value)
            c = eval_rule(parse_rule(first.threshold_confirm), hist)
            r = eval_rule(parse_rule(first.threshold_refute), hist)
            row["status"] = "conflict" if (c and r) else "confirmed" if c else "refuted" if r else "open"
            last = have.iloc[-1]
            lim = CADENCE_DAYS.get(first.cadence)
            row.update(value=last.latest_value, period=last.latest_date, published=last.publication_date,
                       stale=bool(lim is not None and (asof - last.pub).days > lim))
        out.append(row)
    return pd.DataFrame(out)


def month_ends(asof, n):
    end = pd.Timestamp(asof)
    me = pd.date_range(end=end, periods=n + 1, freq="ME")
    me = [d for d in me if d <= end][-n:]
    return me if (me and me[-1].normalize() == end.normalize()) else (me + [end])[-n:]


def scoreboard(df, asof, months=12, out=print):
    s = status_asof(df, asof)
    out(f"TIGHTNESS SCOREBOARD as of {pd.Timestamp(asof).date()} (PIT on publication_date; {len(s)} indicators, "
        f"{int((df.latest_value.str.lower() != TO_COLLECT).sum())} prints)")
    out(f"{'R1':>2} {'indicator':<50} {'status':<17} {'value':>11} {'unit':<11} {'period':<10} {'published':<10}")
    for r in s.sort_values(["r1", "indicator"], key=lambda c: c.astype(str).str.zfill(2) if c.name == "r1" else c).itertuples():
        flag = " (stale)" if r.stale else ""
        out(f"{str(r.r1):>2} {r.indicator[:50]:<50} {r.status + flag:<17} {str(r.value):>11} {str(r.unit)[:11]:<11} "
            f"{str(r.period):<10} {str(r.published):<10}")
    cnt = s.status.value_counts()
    out("counts: " + ", ".join(f"{k} {int(cnt.get(k, 0))}" for k in ("confirmed", "refuted", "open", "conflict", "no data")))
    if months:
        me = month_ends(asof, months)
        grid = {d: status_asof(df, d).set_index("indicator").status for d in me}
        out(f"monthly grid ({' '.join(STATUS_CODE[k] + '=' + k for k in STATUS_CODE)}); columns = month-ends")
        out(f"{'':<50} " + " ".join(d.strftime('%y%m') for d in me))
        for ind in s.indicator:
            out(f"{ind[:50]:<50} " + " ".join(f"{STATUS_CODE[grid[d].get(ind, 'no data')]:>4}" for d in me))
        out(f"{'confirmed / refuted':<50} " + " ".join(f"{int((grid[d] == 'confirmed').sum())}/{int((grid[d] == 'refuted').sum())}".rjust(4) for d in me))
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--csv", default=CSV)
    ap.add_argument("--asof", default=str(dt.date.today()))
    ap.add_argument("--months", type=int, default=12)
    ap.add_argument("--check", action="store_true", help="validate only")
    a = ap.parse_args(argv)
    df = load(a.csv)
    err, warn = validate(df)
    print(f"validate {a.csv}: {len(df)} rows, {df.indicator.nunique()} indicators, {len(err)} errors, {len(warn)} warnings")
    for e in err:
        print("  ERROR " + e)
    for w in warn:
        print("  warn  " + w)
    if a.check or err:
        return 1 if err else 0
    scoreboard(df, a.asof, a.months)
    return 0


if __name__ == "__main__":
    sys.exit(main())
