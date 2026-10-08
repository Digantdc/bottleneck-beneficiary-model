# LANE V1 - independent validation of results/MODEL_DECISION_v1.md (2026-10-08) - DONE
Files (new only): validation/v1/{common,t1_universe,t2_wf_replication,t3_survivorship,t4_hindsight,t5_wording,build_report}.py, run_all.sh;
  validation/v1/out/t1..t5*.json; docs/VAL_DECISION_v1.md; results/validation_decision_v1.json; tests/test_validation_v1.py; this note.
Run: bash validation/v1/run_all.sh (offline, ~30 s). Tests: python3 -m pytest -q tests/test_validation_v1.py
RATING: SOUND WITH CONDITIONS (C1-C5 in docs/VAL_DECISION_v1.md; C1-C4 due 2026-10-15, C5 2026-11-30).
Universe claim replicated: +11.0 pp/yr, 8/10 years, iid CI [+7.9, +14.2] (developer [7.9, 14.4]);
  honest 12-month block CI [+3.7, +20.9]; NW t 2.37; 3/12 annual non-overlapping versions significant at 5%.
Stress: cap-weighted +14.3 [+6.6, +23.2] (ex-NVDA +8.7); ex-2025 +6.9; ex-2020 +11.2;
  2016-22 +4.7 [+0.6, +8.6]; sector-matched +6.8 (2016-22 +0.7).
Placebo: same rule, non-AI keyword sets, AI names removed: -3.2..+0.6 pp; requested 'retail'/'oil and gas' sets Not measurable (no hits, network).
Earlier cycles 2019-21: 5G +3.8, EV +4.0, solar +4.5 vs AI +5.7; over 2016-25 only AI stands out.
Walk-forward replicated exactly (bench_vol +0.8, logit_P +2.8, logit_T +8.8, logit_PT EW +17.7, ex-2025 +1.4);
  leak +11.3/-5.3 confirmed; block CIs all include 0; M-001 inside the universe +9.5 [-10.4, +32.5].
Survivorship: 98.3% of claim rows in today's panel; 128 acquired + 52 failed/other former members missing;
  cause-based bound +9.4 [+2.5, +19.0]; worst case -22.3; net sign two-sided.
Hindsight: 2018-writable sets give 2016-22 +7.7 vs all 7 +4.7: hindsight is the theme choice, not the words.
Top findings: F1 (High) M-001 order called validated inside the universe; F2 (High) iid CIs on overlapping windows;
  F3 (High) universe claim = hindsight theme's realised win, ~0 sector-matched before 2023. Others: F4-F10 (docs s6).
Open: term-level vocabulary and the market leg's survivorship size are Not measurable offline; nothing was published or committed.
