# LANE M-H3: H3/H4 event study on local prices (2026-10-08), DONE
Files (all new): code/h3_event_study.py (the maths), code/h3_event_study_report.py (the markdown), results/h3_event_study_v0.md (176 lines) + .json (strict), tests/test_h3_event_study.py (14 tests, all pass).
Run: `python3 code/h3_event_study.py [--boot 10000 --seed 7]` (about 3 s, offline). Tests: `python3 -m pytest -q tests/test_h3_event_study.py`.
Sample: 57 VERIFIED rows with a ticker (31 tickers). Merging two same-day WULF rows (R026+R027) gives 56 events, and 54 of them are tradable across 31 tickers. Excluded: R011 (CRWV was not yet listed) and R117 (AMZN, month-only date).
Findings. Excess return is measured against an equal-weight index of the 292 provisional theme names, leaving the event stock out. [..] is a 95% bootstrap range.
- The announcement jump is real. Days 0..+5: +14.9% [+9, +22], with 72% of events positive. Day 0 alone is +9.0% and days 0..+1 are +11.6%. Beta-adjusted it is +12.7%; counting only the first event per ticker it is +21.1%.
- There is no second leg after day 5:
  - +6..+63: -1.7% [-11, +8] (median -8.6%)
  - +64..+126: +5.3% [-6, +17]
  - +127..+252: +9.3% [-16, +39], but the median is -16.7% and only 26% of 23 events are positive.
  Against SPY the names keep rising (+30% over +6..+126), but that is the theme itself (the index rose +33% over the same dates).
- Deal size and bindingness drive only the jump. Deals worth more than 1x point-in-time market cap: +35.0% [+14, +58] (n 7), vs +6.6% below 0.1x (n 6). Firm contracts: +19.2%, vs +6.7% for letters of intent. The >1x group's +53% over +64..+126 rests on 4 events: a lead, not a finding.
- No leakage before announcements. Days -5..-1: +1.0% [-2, +4]. Days -60..-1: +9.9% [-6, +29] vs the theme, +24.6% vs SPY (the theme's own run-up).
- H4 (pivots): 6 of 8 verified pivots did better in the 12 months after the first contract than the 12 months before. The first movers (CORZ, APLD, WULF) rose 71-83% vs the theme in the contract week. IREN and CIFR were already +390% and +309% vs the theme in the 12 months before their first verified contract, then lagged. WULF flips if its unverified Core42 lease (Dec-2024) counts. With n = 8 this is anecdote.
- Point-in-time market cap (lane D-M, added mid-lane): 21 commercial US events qualify. My price-scaled stand-in (today's cap x close(t-1) / latest close) lands within 25% of the point-in-time value for 90% of them and in the same size bucket for 100%. The crude ratio on today's cap does so for only 48% and 62%.
- Feature verdict: an announcement flag describes the day-0 repricing; it carries no tradable drift. The smallest drift detectable today is about 16 pp per quarter. A validated drift feature needs about 470 events across at least two cycles, which means mechanising the source (EDGAR 8-K Item 1.01, lane D-N).
Deviation: point-in-time market cap uses the close on t-1 rather than the announcement-day close, so the jump does not enter the denominator.
Open issues:
- No revenue-start dates, so "a second leg at first revenue" cannot be tested.
- No usable point-in-time market cap for CRWV, NBIS, IREN 2025-11, CORZ 2024-06 or GOOGL.
- Most pivot intent dates are proxies (first EDGAR mention), biased early. The doc dates only IREN and Nokia.
- The theme index is a hindsight list; non-US names are in local currency; deal values mix firm, up-to and warrant caps; only 23 events have matured for +127..+252.
- PROJECT_STATE.md is not edited; the main session should log this lane.
