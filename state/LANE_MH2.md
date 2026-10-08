# LANE M-H2 - H2 tightness lead-lag test (DONE 2026-10-08)
Files (new only): code/h2_tightness_lead.py · tests/test_h2_tightness_lead.py · results/h2_tightness_lead_v0.md (164 lines) + .json · this note.
Run: `python3 code/h2_tightness_lead.py` (~3 s, offline; prints pooled lag table + memory timeline) · tests: `python3 -m pytest -q tests/test_h2_tightness_lead.py` -> 10 passed.
Population: 17 R1 US segments (>=3 priced members, >=60 months), member EW excess vs the 292-name provisional universe, cohorts 2011-09..2025-09 (12m).
VERDICT: LAGGING, not leading. H2 ("leads by 1-3 quarters") rejected for layer T part 1 (filings composite).
- Tradeable lags 0-12: 14/15 pooled slopes negative, none t>2 (DK t, month-block CI); 12m lag 0 -14.1 pp per +0.5 tight_comp (t -2.8, CI [-25,-5]).
- Timing profile: 3m returns line up with composite levels published 6-12 months LATER (t 2.3-2.6) and with its change published in the same window
  (t 3.4) -> returns lead the published composite ~6-12 months (~3-9 physical, 91-day reporting lag); no post-filing drift.
- Negative lag-0 sign holds in 8/8 variants (t<-2 in 4) but fades on floored names (t -0.6) and >=2-member segments (t -0.6): weak late-cycle tilt.
- Stock level (R1 US floored, T_comp terciles): +0.1 pp 2017-25 [-9,+7], 4/9 years positive; same within momentum; FM t -0.1; lose>50% 3.5% top vs 2.8% bottom.
- Events: up-cross 0.7 -> 12m -2.9 pp vs all [-9,+3] (>=3 members -7.8 [-16,-1]); crossings add nothing beyond the level.
- Pockets: grp:memory positive at 3-12m lags (12m lag 6 +70, NW t 2.7; to 2024-06 +36, t 3.0; one series); grp:equip lag 12 +39 (t 2.4);
  power-equipment +48 (t 2.3) only via fuel cells (without: +8, t 0.7); grp:cooling negative (t -3.2).
- Memory: both up-cycles flagged after MU had doubled (2017-03 +176% off trough, next 12m +78%; 2024-03 +104%, next 12m -25%; re-cross 2025-10 at $224
  before the 2026 run to $1,154). grp:memory never reached 0.7 in 2016-18 (max 0.699).
Feature form for lane M: not level-as-positive, not crossing, not monthly change. At most a sign-free late-cycle context feature (x momentum),
  lagged 0 and 6-12 months, hardware/memory-specific, PIT universe only, kept only if it beats momentum out of sample.
OPEN ISSUES
1. MEMBERSHIP LEAK in the theme walk-forward: inside [U] 2018-25 the 87 R1 names earned +11.3% mean / -3.2% median 12m excess vs -15.1% / -16.1%
   for the other names; T_* are non-missing only for R1 names -> provisional logit_T +8.9 pp is suspect until rerun on D-U PIT universe / T for all names.
2. A genuine lead needs indicators published before filings (data/tightness_indicators.csv part 2: contract prices, lead times) - needs PIT history.
3. R1 = today's list (40/175 entered the panel 2019+); 20 single-member segments; M&A inflates Sum/Sum revenue (MU-Elpida grp:memory +118% 2014-03).
4. 2026 memory/storage move (MU $338 -> $1,154 Mar-Jun 2026, consistent across MU/SNDK/WDC/STX/SIMO in the panel) dominates any memory fit.
