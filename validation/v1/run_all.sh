#!/bin/bash
# Independent validation V1 of results/MODEL_DECISION_v1.md - offline, ~30 s. Outputs: validation/v1/out/*.json,
# results/validation_decision_v1.json, docs/VAL_DECISION_v1.md, state/LANE_V1.md. Tests: python3 -m pytest -q tests/test_validation_v1.py
set -eu
cd "$(dirname "$0")"
python3 t1_universe.py > out/t1_stdout.txt 2>&1
python3 t2_wf_replication.py > out/t2_stdout.txt 2>&1
python3 t3_survivorship.py > out/t3_stdout.txt 2>&1
python3 t4_hindsight.py > out/t4_stdout.txt 2>&1
python3 t5_wording.py > out/t5_stdout.txt 2>&1
python3 build_report.py
