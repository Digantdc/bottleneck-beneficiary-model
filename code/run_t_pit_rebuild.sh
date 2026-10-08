#!/bin/bash
# Lane D-T2: walk-forward reruns on the point-in-time tightness layer (offline; ~3-6 minutes). Logs: state/dt2_wf_<run>.log
# Usage (detached):  nohup bash code/run_t_pit_rebuild.sh > state/dt2_runs.log 2>&1 &
# Predictions go to validation/theme_preds_dt2/<run>/ (PRED_DIR) so the main session's validation/theme_preds/ is never overwritten.
set -u
cd "$(dirname "$0")/.." || exit 1
ALL=bench_mom,bench_vol,bench_rand,logit_P,logit_T,logit_PT
TONLY=logit_T,logit_PT
CU=data/theme_universe_core_union.parquet
run() {  # name theme_file t_file configs [theme]
  local name=$1 tf=$2 tfile=$3 cfg=$4 theme=${5:-all}
  echo "[$(date +%H:%M:%S)] start $name"
  THEME_FILE=$tf T_FILE=$tfile THEME=$theme CONFIGS=$cfg FORCE=1 WF_OUT=results/$name.json PRED_DIR=validation/theme_preds_dt2/$name \
    python3 code/wf_theme.py > state/dt2_wf_$name.log 2>&1 || echo "FAILED $name (see state/dt2_wf_$name.log)"
  echo "[$(date +%H:%M:%S)] end $name: $(grep -c 'top10 excess' state/dt2_wf_$name.log) configs"
}
python3 code/t_pit_rebuild_eval.py prep || exit 1
run walkforward_theme_v1_oldT_repro   $CU layer_T_symbol.parquet                $ALL
run walkforward_theme_v1_pitT         $CU data/layer_T_symbol_pit.parquet        $ALL
run walkforward_theme_v1_pitT_nocust  $CU data/layer_T_symbol_pit_nocust.parquet $TONLY
run walkforward_theme_v1_pitT_strict  $CU data/layer_T_symbol_pit_strict.parquet $TONLY
run walkforward_theme_v1_pitT_ew      $CU data/layer_T_symbol_pit_ew.parquet     $TONLY
run walkforward_theme_active_pitT     data/theme_universe_core_union_active.parquet data/layer_T_symbol_pit.parquet $ALL
run walkforward_theme_active_pitT_ew  data/theme_universe_core_union_active.parquet data/layer_T_symbol_pit_ew.parquet $TONLY
for th in 5g_2019 ev_2019 solar_2019; do
  run walkforward_cycle_${th}_pitT        data/theme_universe_pit.parquet data/layer_T_symbol_pit_cycles.parquet        $ALL   $th
  run walkforward_cycle_${th}_pitT_nocust data/theme_universe_pit.parquet data/layer_T_symbol_pit_cycles_nocust.parquet $TONLY $th
done
python3 code/t_pit_rebuild_eval.py report && echo "[$(date +%H:%M:%S)] ALL DONE"
