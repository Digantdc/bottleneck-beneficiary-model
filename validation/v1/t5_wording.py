#!/usr/bin/env python3
"""V1 test 5 - could anything in the judgment layer be mistaken for a validated rank? Measures the composition of the evidence the
decision document cites for the judgment layer (scoreboard, deals DB) and scans the decision for numbers with no source file.
Runs code/update_tightness_indicators.py read-only (it only prints). Writes validation/v1/out/t5_wording.json."""
import re, subprocess, glob, os
import pandas as pd
from common import ROOT, dump

res = {}
# --- tightness scoreboard as printed by the lane's own script (read-only) ---
out = subprocess.run(["python3", f"{ROOT}/code/update_tightness_indicators.py", "--months", "1"], capture_output=True, text=True, cwd=ROOT).stdout
rows = []
for ln in out.splitlines():
    m = re.match(r"\s*(\d+)\s(.{1,50}?)\s+(confirmed \(stale\)|confirmed|refuted|open|conflict|no data)\s", ln)
    if m: rows.append({"r1": int(m.group(1)), "indicator_prefix": m.group(2).strip(), "status": m.group(3)})
sb = pd.DataFrame(rows)
ti = pd.read_csv(f"{ROOT}/data/tightness_indicators.csv")
ti["pub"] = pd.to_datetime(ti.publication_date, errors="coerce")
latest = ti.sort_values("pub").groupby("indicator").tail(1)
def match(prefix):
    c = latest[latest.indicator.str.startswith(prefix[:40])]
    return c.iloc[0] if len(c) else None
recs = []
for _, r in sb.iterrows():
    L = match(r.indicator_prefix)
    if L is None: continue
    thr = str(L.threshold_confirm); val = str(L.latest_value)
    at_thr = bool(re.fullmatch(r">=\s*" + re.escape(val), thr)) if thr.startswith(">=") else False
    recs.append({"indicator": L.indicator, "status": r.status, "value_kind": L.value_kind, "grade": str(L.evidence)[:1],
                 "at_threshold": at_thr, "published": str(L.publication_date), "period": str(L.latest_date)})
R = pd.DataFrame(recs)
conf = R[R.status.str.startswith("confirmed")]
res["scoreboard"] = {"counts": R.status.str.replace(" (stale)", "", regex=False).value_counts().to_dict(),
                     "confirmed_n": int(len(conf)), "confirmed_stale": int(conf.status.str.contains("stale").sum()),
                     "confirmed_forecast_or_guidance": int(conf.value_kind.isin(["forecast", "guidance"]).sum()),
                     "confirmed_search_grade_S": int((conf.grade == "S").sum()),
                     "confirmed_exactly_at_threshold": conf[conf.at_threshold].indicator.tolist(),
                     "thresholds_set": "2026-10-08 (lane D-T/R1), after every counted print was published (latest publication "
                                       + str(pd.to_datetime(ti.publication_date, errors='coerce').max().date()) + ")",
                     "detail": recs}
# --- deals database ---
d = pd.read_csv(f"{ROOT}/research/R2_deals.csv")
lvl = d.evidence.astype(str).str.split("|").str[0].str.strip().str.split(" ").str[0]
ver = d.verification.isin(["VERIFIED-PRIMARY", "VERIFIED-PRESS"])
res["deals"] = {"rows": int(len(d)), "by_status": d.verification.value_counts().to_dict(),
                "verified_rows": int(ver.sum()), "verified_read_level": int((ver & lvl.eq("read")).sum()),
                "verified_excerpt_level": int((ver & lvl.eq("excerpt")).sum()),
                "unverified_share": round(float((d.verification == "UNVERIFIED").mean()), 3),
                "rows_with_point_in_time_mcap": int(d.supplier_mcap_at_announcement_usd_m.notna().sum())}
# --- provenance scan: numbers in the decision document not found in any results/research/docs file ---
doc = open(f"{ROOT}/results/MODEL_DECISION_v1.md").read()
corpus = ""
for f in glob.glob(f"{ROOT}/results/*.md") + glob.glob(f"{ROOT}/results/*.json") + glob.glob(f"{ROOT}/research/*") + glob.glob(f"{ROOT}/docs/*.md"):
    if os.path.basename(f) == "MODEL_DECISION_v1.md": continue
    try: corpus += open(f, errors="ignore").read()
    except IsADirectoryError: pass
state = open(f"{ROOT}/PROJECT_STATE.md").read()
nums = sorted(set(re.findall(r"[+\-−]?\d+\.\d+", doc)))
def variants(n):
    b = n.replace("−", "-").lstrip("+-"); return {n, n.replace("−", "-"), "+" + b, "-" + b, b}
missing = [n for n in nums if not any(v in corpus for v in variants(n))]
only_state = [n for n in missing if any(v in state for v in variants(n))]
hits = []
for f in glob.glob(f"{ROOT}/code/*") + glob.glob(f"{ROOT}/results/*") + glob.glob(f"{ROOT}/docs/*"):
    if os.path.basename(f) == "MODEL_DECISION_v1.md" or os.path.isdir(f): continue
    t = open(f, errors="ignore").read()
    if "7.9, 14.4" in t or "+11.0 pp" in t: hits.append(os.path.basename(f))
res["provenance"] = {"universe_claim_strings_found_in": hits + (["PROJECT_STATE.md"] if "7.9, 14.4" in state else []),
                     "universe_claim_script": "none" if not hits else hits,
                     "note": "the decision cites 'PROJECT_STATE.md (computation 2026-10-08 14:35)'; no code/ or results/ file computes or stores the +11.0 pp claim"}
# --- phrases that read as validation ---
flags = []
for pat in [r"validated price model", r"thematic edge", r"validated use", r"confirming indicators", r"15 confirmed", r"verified deals database",
            r"universe-selection excess.*MET", r"strongest within-universe rankers"]:
    for m in re.finditer(pat, doc): flags.append({"phrase": m.group(0), "line": doc[:m.start()].count("\n") + 1})
res["phrases"] = flags
p = dump("t5_wording.json", res)
print(res["scoreboard"]["counts"], {k: v for k, v in res["scoreboard"].items() if k not in ("detail", "counts")})
print(res["deals"]); print(res["provenance"]); print(flags); print("wrote", p)
