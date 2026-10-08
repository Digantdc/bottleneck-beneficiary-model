#!/bin/zsh
# M-024 Bottleneck Beneficiaries — monthly rebuild (launchd com.digant.m024.monthly, 1st of the month 11:30 SGT, after M-001's 10:30 job).
# Each step is logged and non-fatal except the outputs build; the engine refresh runs on every exit path. Log: state/monthly.log
set -uo pipefail
DIR="$(cd "$(dirname "$0")/.." && pwd)"; cd "$DIR"; PY="${PYTHON:-/Library/Frameworks/Python.framework/Versions/3.13/bin/python3}"; export PYTHONWARNINGS=ignore
DASH="${COCKPIT_DIR:-$DIR/../sp500-dashboard}"; export COCKPIT_DIR="$DASH"; [ -f "$DASH/pipeline/env.sh" ] && source "$DASH/pipeline/env.sh"; RC=0
ts() { date '+%F %H:%M:%S'; }
finish() { "$PY" "$DASH/pipeline/engine_models.py" >/dev/null 2>&1 || echo "$(ts) WARN engine"; echo "$(ts) end rc=$RC"; }
trap finish EXIT
echo "$(ts) start M-024 monthly"
# dependency: growth-model's SEC facts store (data/sec_facts_wide.parquet) and 8-K index are snapshots; refresh them in growth-model first when they are older than 45 days
"$PY" - <<'PYEOF'
import os, time, pandas as pd
p = os.path.join(os.path.dirname(os.getcwd()), "growth-model", "data", "sec_facts_wide.parquet"); age = (time.time() - os.path.getmtime(p)) / 86400 if os.path.exists(p) else 999
print(f"sec_facts_wide age {age:.0f} days" + (" — STALE: run growth-model/code/fetch_sec_facts_wide.py" if age > 45 else ""))
PYEOF
"$PY" code/build_theme_universe.py --offline > state/monthly_universe.log 2>&1 || { "$PY" code/build_theme_universe.py > state/monthly_universe.log 2>&1 || echo "$(ts) WARN universe build failed"; }
"$PY" code/build_booked_demand_us.py > state/monthly_b.log 2>&1 || echo "$(ts) WARN booked-demand build failed"
"$PY" code/build_split_register_us.py > state/monthly_m.log 2>&1 || echo "$(ts) WARN split register failed"
"$PY" code/build_layer_T_pit.py > state/monthly_t.log 2>&1 || echo "$(ts) WARN tightness layer failed"
"$PY" code/build_outputs_v1.py > state/monthly_outputs.log 2>&1 || { echo "$(ts) outputs build FAILED"; RC=1; exit 1; }
echo "$(ts) outputs: $(tail -1 state/monthly_outputs.log)"
