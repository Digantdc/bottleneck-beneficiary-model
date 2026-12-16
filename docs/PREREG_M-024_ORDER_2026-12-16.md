# Which M-001 version should order the AI build-out universe? (written before any result was computed, 2026-12-16)
Found: the universe is ordered by `scores_today_v5.csv`, the M-001 version replaced on 2026-12-11. The serving v6.1 order is nearly
its inverse inside this universe (rank correlation −0.79 on the 2026-11-30 cohort), so the switch is material, not plumbing.
- Data: point-in-time AI universe months × stored out-of-sample walk-forward scores of both versions (no refit), 252-session forward return.
- Cohorts: every month-end where both versions scored ≥ 30 universe members; same names for both.
- Primary: mean rank IC inside the universe, v6 minus old, 12-month block bootstrap (2,000 draws).
- Secondary: mean and median forward return of the top 10 floored names (≥ $10M/day) by each order, and of the whole floored universe.
- Rule: SWITCH if the IC difference has a 95% interval above 0. KEEP if it lies below 0. Otherwise NO PROVEN ORDER: show the
  universe alphabetically or by size and carry both ranks as context (an owner decision either way; the model is in shadow).
- Limits stated now: few non-overlapping years; the panel keeps few dead names, so return levels are upper bounds.

## Result (run 2026-12-16, code/eval_m001_order_2026_12.py, results/m001_order_2026_12.json)
116 month-ends 2016-01..2025-08, median 92 names. Mean rank IC inside the universe: v6.1 +0.108 [+0.018, +0.201], old +0.029 [−0.098, +0.113];
difference +0.079 [−0.079, +0.297]. Top-10 mean 12-month return: v6.1 +34%, old +49%, whole universe +25% (medians 22%, 22%, 14%).
v6.1 wins in 2016–18 and 2021–23, the old order in 2019, 2020, 2024 and 2025. **NO PROVEN ORDER** → nothing switched; owner decision.
