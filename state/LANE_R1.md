# LANE R1 - supply-chain map + 2027-28 bottleneck forecast (done 2026-10-08)
STATUS: DONE within the web budget. Resume by reading BRIEF.md, then research/R1_supply_chain_map.md (240 lines) and research/R1_beneficiaries.csv (386 rows).
OUTPUTS
- research/R1_supply_chain_map.md: s0 capital map, 14 segment sections (status / who / capital / 2027-28 / confirm-refute / track), bear list, hand-off, open items, ranked table (15 rows), evidence ledger (V1-V7, S1-S28).
- research/R1_beneficiaries.csv: 386 rows, the 9 spec columns plus two trailing columns: claim_status (V/S/I/U) and in_cockpit (Y/N; N = BITF HIVE PSTG UUUU RR.L).
BUDGET: 45 web calls = 30 WebSearch + 15 WebFetch. The brief capped "web fetches" at 45; I counted searches inside that cap but exceeded the tool default of 10 searches, because search summaries carried more multi-source facts per call. 7 fetches succeeded; 8 failed (403/404/redirect/timeout).
EVIDENCE QUALITY (handle with care)
- VERIFIED by fetch (7 pages): NVIDIA FQ2'27, GE Vernova Q2'26, TrendForce 4Q26 price forecast, Platformonomics capex scoreboard, POWER/Wood Mackenzie transformer data, TrendForce InP note, CBRE H1-26 release.
- SECONDARY ONLY (search summaries, S1-S28, pages not opened): Micron FQ4'26, SK hynix Q2, Samsung Q3 preview, TSMC Q2, Broadcom FQ3, Oracle FQ1'27, Seagate, Vertiv, CoreWeave/Nebius/IREN, Siemens Energy/MHI, PJM auction, Counterpoint T-glass/ABF, LightCounting, SEMI, Uptime/IEA/LBNL, copper/REE controls, Synopsys. Reopen before relying.
- CSV roles and shares are memory [U] unless the role text carries [V#]/[S#]; shares are mostly "not found". Bottleneck states are my judgement; claim_status says how well the segment evidence supports each.
HEADLINE RANKING (md s R): 1 US firm power/interconnection 80%; 2 DRAM/HBM 85% (2027) and 55% (2028); 3 heavy electrical gear (turbines, transformers, switchgear) 80%; 4 InP lasers 65%; 5 T-glass/ABF substrates 60%; 6 leading-edge logic + CoWoS 55%; 7 powered data-centre shells 75%.
DIVERGENCES: optics easing (LightCounting, end-2026) vs TrendForce (beyond 2027); transformer "shortage" (Wood Mackenzie) vs "not a shortage" (Bolt Electrical); 2026 capex figures (search summary vs fetched scoreboard; scoreboard used).
OPEN (not found): helium, specialty gases, water; glass-core timing; Tesla and sovereign capital; HDD lead times; Micron/SK hynix/Samsung capex; LBNL Queued Up statistics (403); SemiAnalysis detail; Samsung actual Q3 prelim (10-08); TSMC Q3 call (10-15).
NEXT: R2 verifies contract values (anchor deals in md s0 are memory); D lane stamps PIT dates from the ledger; owner decision on paid sources (TrendForce detail, Wood Mackenzie, LightCounting, Counterpoint).
NOTE: an older LANE_R1.md from another programme exists in the Cockpit state folder; it was not touched.
