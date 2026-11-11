# B27 Lane L1 notes: memory, foundry, WFE, test, fab inputs (2026-11-11)
Tags: [V] fetched+read, [S] search-result summary only, [U] my inference/memory (cutoff Jun 2026). Most evidence is [S]; 36 web calls used (34 search, 2 fetch).

## 0. Headline
Shortage is NOT peaking in physical terms (every maker says sold out into 2027-28, LTAs/prepayments) but the equity market has already priced a 1H27 downcycle: Goldman's AI-memory basket (Samsung, hynix, Micron, Kioxia, WDC) is -51% from its June peak [V: investinglive.com, 2026-11-09, "JPMorgan says markets are pricing a memory downcycle as early as 1H27"]. So 2026 memory winners are "late" on price-cycle risk, not on physical tightness. The 2027 baton passes to (a) the tool/cleanroom/component layer that gates ALL new capacity, (b) HDD (LTAs to 2028-31), (c) 300mm wafers (price hikes starting), (d) test.

## 1. Memory (HBM, DRAM, NAND, HDD, controllers)
NOW
- SK hynix 3Q26 (10-28): rev KRW104.6T, OP KRW83.3T (80% margin); DRAM/HBM described as sold out far out; LTAs cover >half of 2027-28 output; HBM4 mainstream in 4Q; 2027 capex "significantly" up with Yongin Fab 1 start [S: finsee.ai/earnings/skhy/2026/q3]. M15X ~40k wpm 2H26 -> ~80k 2027; Yongin tool-in pulled to Feb-2027 [S: gizmochina/TrendForce Jan-26].
- Samsung 3Q26 (10-29): HBM4 rev >3x q/q, ~60% of HBM revenue; 2027 HBM sold out; CFO: 2027 demand "far exceed supply"; 2026 capex KRW84.4T (DS 76.8T); part of 2027 capex is land/shell, not bit adds [S: koreaherald.com/article/10919169]. P5 timing not confirmed (POs possibly from 2Q27 [S]).
- Micron FQ4'26 (9-30): ID1 wafers mid-CY27, ID2 late CY28, Japan DRAM late CY28, NY CY2030, Singapore HBM packaging early CY27; FQ1 capex ~$11.5B, 1H ~$25B [S: marketbeat transcript]. => no meaningful Micron bit relief before 2028.
- Nanya 3Q26: ASP +60% q/q, GM 85.7%, rev NT$133.65B; customers want 3-yr contracts, some offer equity; 2027 capex ~$6.2B (4x) for fab 5A = 2028+ supply [S: thenextweb, tomshardware].
- Sandisk FQ1'27 (10-29): rev $11.0B, GM 85.1%; ~50% of FY27 bits and ~2/3 of FY28 under multi-year NBM deals; CY27 bit demand ~+40% [S: marketbeat]. Kioxia: demand > supply in CY27, capex only ~JPY470B/yr; Kitakami 3 in 2029 [S: TrendForce]; SSD rev 5.5x y/y [S: blocksandfiles 11-02].
- TrendForce: 4Q26 conventional DRAM +10-15%, NAND +15-20% q/q (9-30 [S]); 2027: DRAM stays tight (HBM eats wafers; most new DRAM fab output 2H27, big in 2028), NAND loosens in 2H27 [S: udn.com TrendForce]. No 1Q27 contract call found.
- Cooling signs: DDR4 spot -11% from 9-4 peak (11-01) and first monthly spot decline of the rally; NAND spot -4% w/w; Morgan Stanley reportedly "late stage" from 4Q [S, unconfirmed original]; smartphone 2026 units -2% on DRAM cost [S]. Contract still rising, slower.
- FormFactor flagged HBM de-specification chatter (HBM probe revenue fell on mix) [S]. Phison inventory NT$111.8B / 274 days = pre-buying; double-ordering tell [S].
HDD
- Seagate FQ1'27 (10-29): rev $4.2B, nearline mostly allocated under LTAs through CY2028, some to 2030; Mozaic 5 only late CY27; FQ2 guide $4.8B [S: blocksandfiles / finviz]. WDC FQ1'27 (10-22): rev $4.38B (+55%), ASP/TB +28%, LTAs discussed to 2029-31, 40TB ePMR 30% of nearline in FQ2; HAMR volume 1H27 [S]. Nearline lead times reportedly >52 weeks [S: TrendForce Jul-26].
- Components: Resonac platters +31% (160M->210M) from 2027 onward; Hoya HDD plant full contribution ~FY2028; TDK expanding heads/suspensions; JX Metals targets from 2H FY26 [S: TrendForce 07-22]. Component adds land 2027-28 => HDD stays tight through 2027, balanced-ish 2028.
Controllers: Phison secured >70% of 2027 NAND needs, CEO sees imbalance through 2027-28 [S: uanalyze]; Silicon Motion expects client gap worse in 2027 [S].
VERDICT
- HBM/DRAM: binding in 2027 (physical), 75% confidence; stock-cycle risk high. Analogue score 3 (priced).
- Nearline HDD: binding 2027, 70%; analogue 4 (LTA to 2028+, few suppliers, new tech only late-27) but STX/WDC already re-rated; the under-followed leg is components (Resonac, Hoya, TDK, JX, Nitto).
- NAND/eSSD: tight H1, loosening risk 2H27 (TrendForce), 55%; analogue 2.
LATE vs EARLY: late = MU/hynix/Samsung/Kioxia/SNDK/WDC/STX (re-rated; memory basket already -51%, but if LTAs hold, a de-rated basket is no longer "late" on price). Earlier: HDD parts, Phison/SIMO (inventory risk), Nanya/Winbond (small DRAM, capacity-constrained, new fabs 2028+).

## 2. WFE and foundry leading edge
NOW
- ASML 3Q26 (10-14): sales EUR11.7B, Q4 guide EUR14.2-15.2B, 2026 EUR44-45B; "supply as planned for 2027 and 2028 will not fully meet demand"; looking to add capacity for 2028 beyond the +30% already planned; customers ask for 2029-30 slots; no bookings figure [S: investinglive]. EUV is a hard cap.
- Lam Sep-q (10-21): rev $8.22B, Dec guide $8.6B; preliminary 2027 WFE >$200B, led by DRAM then foundry/logic then NAND; 2026 WFE mid-$150Bs; "clean-room availability and supply constraints" limit 2027; "10 new Tier 1 fabs in 2027"; some shipments slip to March q; stock -11.8% [V: marketbeat transcript, quoted bits; -11.8% S]. UBS: 2027 WFE ~+35% to ~$200B, cleanroom shortage "gradually easing" [S].
- KLA Sep-q: rev $4.14B; memory share of PC rising to ~40% in Dec q; adv-packaging ~$1.1B CY26 (+70%) [S]. TEL (10-30): first FY3/27 guide rev JPY3.7T, OP JPY1.169T, JPY150B buyback [S]. Lasertec FY6/26 orders JPY237.5B (2.3x), backlog JPY323B [S]. Disco 1H OP est ~JPY110B (+40%) but shares fell [S].
- TSMC 3Q26: N2 family capacity ~2x in 2027, A14 risk production 2027; 2026 capex $60-64B, 2026-28 "significantly higher"; AI demand exceeds supply [S]. Intel 2026 capex $18B -> $20B, 2027 above; no named external 18A/14A customer found [S]. Samsung foundry: not found.
2027 VIEW: bull = DRAM-led WFE >$200B with only ASML/cleanroom/components able to gate it; bear = shipments slip into 2028 (revenue timing, not demand loss), BIS export rules (KLA), memory capex cut if prices roll (Lam stock reaction = market pricing this).
CONSTRAINT: yes, binding on tool delivery and cleanroom shells in 2027. Verdict: tight-to-binding (EUV binding), 70%. Analogue 3 (the "shortage" is capacity-to-add-capacity; stocks mixed: LRCX fell, DISCO fell, so not fully re-rated). Pure plays: Lasertec, Disco, TEL, Kokusai, Screen (no print found), Hanmi (TC bonder; L2 owns hybrid bonding).

## 3. Test
- Advantest (10-28): record quarter; FY3/27 OP guide JPY967B (from 846B), sales JPY1.863T, 2H OPM >50%; says tester demand continues to exceed supply; CY26 tester TAM view unchanged [S]. R1 noted output 3,000->5,000 units in 2026 [S].
- Teradyne 3Q26: rev $1.306B (+~70%), AI >60% of sales, memory and IST at records; Q4 guide $1.25-1.35B (flat) [S]. Aehr: record hyperscale AI order ~$41M, effective backlog ~$100M; HBM burn-in still roadmap [S]. FormFactor: see above; Farmers Branch to ~$400M/yr probe capacity by end-2027 [S]. MJC, Technoprobe, Leeno, ISC, KYEC: no 2026 datapoint found [U].
Verdict: tight (Advantest binding-ish as near sole SoC supplier), 60%. Test is a supply-limited tool market now but capacity added through 2026-27 (Advantest 5,000 units); watch HBM de-spec. Analogue 3 for Advantest (already a winner), 2 for small caps.

## 4. Fab inputs
- 300mm wafers: SEMI Q3-26 shipments +13.4% y/y [S]; Shin-Etsu (10-27): price increases begun for some customers; LTAs expire unevenly (some end-2027) [S]. UBS: 12-inch utilization 84% (2026) -> 99% (2028); expansion needs ~40-50% price rise; Micron funds $500M for GlobalWafers Texas (7-09) [S]. GlobalWafers says existing 12-inch full. Siltronic lifted 2026 rev outlook (11-04); SUMCO loss-making on depreciation peak [S]. China adds supply (buyers' leverage). Verdict: tight 2027, binding 2028; 60%; analogue 3 and mostly NOT re-rated => best candidate here (SUMCO, GlobalWafers, Siltronic, Shin-Etsu).
- Resist/mask blanks: solvent (PGME/PGMEA) strain from Hormuz/naphtha (Apr-26); chipmakers hold weeks-months of buffer; requalification ~1 yr; JSR/TOK/Shin-Etsu/Merck ~76% share (2023); Hoya+AGC make volume EUV blanks [S]. No price hikes found. Verdict: balanced, event risk; analogue 1-2.
- Helium: Qatar LNG halt (Mar-26) removed ~1/3 of supply; Korea ~65-70% Qatar-dependent; China helium export ban (Jul-26) [S]. Buffers months; Qatar recovery up to ~5 yrs by some [S]. Listed plays are gas majors (not pure). Verdict: tight, event-driven.
- Quartz: only Sibelco + The Quartz Corp make premium HPQ; no confirmed 2026 crucible shortage or price rise [S]. Balanced/unknown. Not found: CMP slurry/pads 2026 data, pellicles.

## 5. Cleanroom and fab builders
- Micron says cleanroom construction lead times are stretching; greenfield cleanroom ~2 yrs [S]. Lam cites cleanroom limit [V]. Taiwan contractors: UIS backlog NT$132B, L&K NT$208B, Acter NT$46B+ (all mid-2025, stale); TSMC 1.4nm site steel phase ahead of schedule (Jul-26) [S]. Korea/Japan/Exyte: not found.
Verdict: fab-build capacity is a genuine 2027 gate (tight, 65%); it caps memory bit adds before 2028. Contractors are backlog plays, analogue 3, mostly unfollowed outside Taiwan. Need fresh 2026 backlog prints (not found).

## 6. Contradictions / cautions vs R1
- R1 said "NAND balanced by 2027" - consistent with TrendForce 2H27 loosening, but Kioxia/Sandisk/Phison all say tight through CY27; keep tight 1H27, risk 2H27.
- R1 treated HDD sold-out as "not found": now found (LTAs to 2028-31). Raise HDD from "tight 2027" to binding.
- R1 "memory winners": now a -51% drawdown since June, so R1 prices are stale.
- WFE 2027: R1 used SEMI $135B (Dec-25); Lam now >$200B. SEMI figure is stale.

## 7. Evidence ledger
1 finsee.ai/earnings/skhy/2026/q3/en/ (S, 10-28) 2 koreaherald.com/article/10919169 (S, 10-29) 3 marketbeat Micron transcript 2026-09-30 (S) 4 marketbeat Sandisk 10-29 (S) 5 blocksandfiles Seagate 10-29 / finviz STX (S) 6 westerndigital.com press release 2026-10-22 (S) 7 investinglive ASML (S) 8 marketbeat Lam transcript 2026-10-21 (V) 9 securities.io KLA (S) 10 advantest.com review page (S) 11 247wallst Teradyne (S) 12 seekingalpha FormFactor PR (S) 13 investinglive Goldman basket 2026-11-09 (V) 14 thenextweb Nanya (S) 15 uanalyze Phison (S) 16 TrendForce Kioxia 07-31, HDD components 07-22, resist 04 (S) 17 xenospectrum Shin-Etsu/GlobalWafers; kucoin UBS wafer (S) 18 semi.org Q3 wafer shipments (S) 19 gizmochina SK hynix fabs (S) 20 TrendForce helium Mar/Apr-26 (S) 21 tribuneindia Taiwan cleanroom (S, 2025 data).
Not found: Micron FY27 capex guide; TrendForce 1Q27 price call; AMAT FQ4 (reports mid-Nov); Samsung foundry/P5 official timing; Screen/Kokusai/Disco actual prints; SK Siltron; CMP; Korean/Japanese cleanroom contractors.
