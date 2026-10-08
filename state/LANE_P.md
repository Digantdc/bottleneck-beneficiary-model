# LANE P — problem-statement analysis (2026-10-08) — DONE
BRIEF.md §1, §2 H0/H5/H6, §5. Local and data-only: column subsets of existing panels, no fetch, no model fitting, no shared files edited.
## Files (all new)
- code/lane_p_problem_statement.py → results/problem_statement_v0.json (24 s; sources [P] dataset_global_v5, [U] universe.csv, [S] scores_today_v5, [W1–W3] stored M-001 OOS walk-forward preds)
- code/lane_p_render.py → results/problem_statement_v0.md (213 lines) and writes verdict/recommendation into the JSON
- tests/test_lane_p_outputs.py: 7 invariant tests (random-10 unbiased, base rates fall with threshold, profit-table identities, md ≤ 220 lines, captions name period and source)
- state/lane_p_run.log (last run)
## Run / test
python3 code/lane_p_problem_statement.py && python3 code/lane_p_render.py && python3 -m pytest -q tests/test_lane_p_outputs.py  → 7 passed
## Findings
- H5 holds. +150%/12m is a volatility label: 82% of US hits sit in the top-vol tercile (28% of names), and the vol top-10 hits it at 6.9x base. Doubling its base is worth +4.0 pp, below free momentum's +17.2 pp (headroom −13 pp/yr).
- US top-10 12m excess, 2017-01..2025-09: vol +14.7 [−4.0, +42.7] (24% of picks lose ≥ 50%), mom +17.2 [+0.6, +41.9], M-001 OOS +26.5 [+13.1, +45.5]. Non-US: +2.3 / +3.9 / +9.3 (2020–25).
- AI-theme (US: 138 floored names/month): no free sort has a CI above 0. Q5-12m headroom is +11 pp/yr. The theme EW beat the market by +14.2 pp/yr, concentrated in 2019–20 and 2024–25 (hindsight plus survivorship).
- Owner's names: upper-tercile volatility at run start (0.70–0.88; only IREN and NBIS top 5%), never in a vol top-10. AMD, MRVL and SOFI started as momentum laggards.
- Recommended target: Q5-12m excess within the PIT theme universe (+50%/12m secondary, Q5-6m early read). Bar within the US theme: M-001 +12.1, vol +10.4, mom +8.7 pp; §5 +10 pp with CI above 0; Q5 precision ≥ 41%.
## Open issues
1. [P] is survivor-built (100% of rows are today's listed names), so every absolute figure is optimistic, volatility sorts most of all. A delisted-inclusive panel is needed (growth-model/results/survivorship_v4.json).
2. The theme uses today's industry strings, not PIT. It misses NBIS, IREN, VST and CEG and includes the broad CN `Electrical Products`. Lane D should build the PIT theme list with entry dates.
3. Momentum = 12m return (no 12-1 field in [P]). M-001 for 2017–19 comes from the 1999-trained long walk-forward [W1]. Non-US M-001 covers 2020–25 only.
4. V@gate assumes average within-class payoffs (conservative). Cross-universe headroom partly reflects top-10 intensity (138 vs 1,594 names). PROJECT_STATE.md was left to the orchestrator.
