# R1 - AI build-out supply-chain map and 2027-28 bottleneck forecast (as of 2026-10-08)
Lane R1 of the Bottleneck Beneficiary Model (BRIEF.md s0-s4). Companion file: R1_beneficiaries.csv (one row per listed beneficiary, 386 rows).
EVIDENCE TAGS - every claim carries one:
- [V#] VERIFIED: I fetched and read the page; ledger L gives the URL and a quote of at most 15 words.
- [S#] SECONDARY: appeared only inside a web-search result summary; the page was NOT opened. Treat as "reported" and reopen before relying.
- [U] UNVERIFIED: my memory (cut-off Jun-2026) or my inference. No figure is invented; missing facts say "not found".
- [C] DIVERGENT: sources disagree; both are shown.
Budget used: 45 web calls = 30 search + 15 fetch (7 pages read; 8 fetches failed with 403/404/redirect/timeout, listed in L). No paywalled or login-gated page touched. Nothing here is market-price data.
CSV guide: bottleneck_now / bottleneck_2027_28 (binding > tight > balanced > loose; n/a = not assessed) = my judgement of the constraint the company SELLS INTO, not a statement about the company.
 evidence_url supports the SEGMENT state. claim_status (extra column): V = state stated on a page I fetched; S = stated only in a search summary; I = my inference from related evidence (URL is context only); U = nothing found (state n/a).
 A role is sourced only if its text carries [V#]/[S#]; otherwise it is [U] (memory). in_cockpit (extra column): Y/N = symbol present in the Cockpit universe list (checked 2026-10-08).
 Thresholds in CONFIRM/REFUTE lines are my proposed trip-wires, not sourced values. URLs in TRACK lines come from memory unless tagged [V#]/[S#]; check before wiring. free/paid stated where known. No per-use-billed API is proposed.

## 0. Demand envelope and capital map (feeds every segment)
- NVIDIA FQ2'27 (2026-08-26): revenue $96.2B (+106% y/y), data center $89.0B (+117%), next-quarter guide $108.0B +/-2% (= +12% q/q, mine) [V1]. No order-visibility figure in that release [V1]; in Oct-2025 NVIDIA cited ~$500B of Blackwell+Rubin visibility through CY2026 [U].
- Hyperscaler capex guidance for 2026 (Platformonomics, 2026-07-31): Amazon $220B; Google $195-205B; Meta $130-145B; Microsoft $175B (after an accounting reclassification); total $735-750B [V4].
  Q2-26 actual capex: Amazon 54.8, Google 44.9, Meta 31.1, Microsoft 41.0 = $171.8B in one quarter (sum mine) [V4].
- 2027: Google "continue to expect our CapEx to increase significantly in 2027"; Amazon says the capacity shortage "will also be true in 2027"; Microsoft says FY27 capex will grow [V4]. Analyst estimates (not guidance): Citi $801B for Alphabet+Amazon+Meta in 2027 (2026-07-16); Evercore/BofA > $1T for big tech [S6].
- [C] The search summary gave Alphabet $180-190B and Microsoft $190B for 2026; the fetched scoreboard says $195-205B and $175B. V4 is used.
- Oracle FQ1'27 (2026-09-10): RPO $664B (+$209B y/y), > $30B of new AI contracts in the quarter, OCI revenue +121% to $7.4B, 850 MW added [S8]. Broadcom: see s1.
- AI labs [S9, tracker as of Jun-2026]: OpenAI has contracted ~10 GW (target had been 2029) and plans ~$50B compute spend in 2026; AMD-OpenAI 6 GW (~$90B cumulative); Meta Hyperion scalable to 5 GW; Anthropic-SpaceX 300 MW (~220k GPUs).
  xAI appears to sit inside SpaceX ("SpaceX AI" is an NVIDIA partner name in V1) [U inference]. Tesla and sovereign programmes: not found in this lane (R2 scope).
- Anchor commitments from 2025 (memory, [U], dates approximate, for R2 to verify): OpenAI-NVIDIA up to 10 GW with up to $100B NVIDIA investment (Sep); OpenAI-Broadcom 10 GW (Oct); OpenAI-Oracle ~$300B from 2027 (Sep); OpenAI-AWS $38B (Nov);
  Anthropic-Google up to 1M TPUs (Oct); Anthropic-Microsoft-NVIDIA $30B Azure compute with NVIDIA up to $10B and Microsoft up to $5B investment (Nov); Meta-CoreWeave $14.2B (Sep); Microsoft-Nebius $17.4B (Sep) and Microsoft-IREN $9.7B (Nov) [last two match S18].
- Financing flags [V4]: Meta-BlackRock off-balance-sheet data-centre vehicle; Microsoft shifting ~$15B from finance to operating leases. Unopened headline "Data center power use below last year's forecasts" (2026-06-30) [S25] is the main bear counter-signal on power demand.
- Dated catalysts (Cockpit calendar, may be estimates): ASML 10-14, TSMC 10-15, ASE/GUC 10-22, MediaTek 10-23, SK hynix 10-27, Unimicron 10-27, Advantest 10-28, Samsung 10-29, Ibiden 10-29, TEL/Lasertec 10-30, Delta 11-03; China export-control suspension expires 2026-11-27 [S22].

## 1. Compute: GPUs, custom ASICs, CPUs, servers
NOW: Vera Rubin "now in full production"; "demand is accelerating" (NVIDIA, 2026-08-26) [V1]. Broadcom FQ3'26 (reported ~2026-09-02): revenue $29.6B (+86%), AI semis $16.7B (+221% y/y, +54% q/q); FQ4 guide AI $21.7B (+236%; +30% q/q, mine), revenue ~$34.8B [S7].
  TSMC CEO, Q2 call (Jul-2026): supply-demand gap in advanced chips "very big" [S5]. Accelerator output is gated upstream (HBM s2, CoWoS/substrates s3, optics s4, power s7-8), not by logic-die count [U inference; no "supply constrained" line in V1].
WHO: NVDA (merchant GPU + NVLink + Ethernet); AMD (MI-series; 6 GW OpenAI deal [S9]); AVGO, MRVL (custom XPU, switch and optical DSP); 2454.TW MediaTek, 3443.TW GUC, 3661.TW Alchip (ASIC design services); ARM (CPU IP);
  688256.SS Cambricon, 688041.SS Hygon, 0981.HK SMIC (China substitution); servers/racks 2317.TW, 2382.TW, 3231.TW, 6669.TW, 2356.TW, 601138.SS, SMCI, DELL, HPE, CLS, NETWEB.NS; scale-up fabric ALAB, CRDO. Shares: not found.
CAPITAL: see s0 ($735-750B 2026 hyperscaler capex; OpenAI ~10 GW; Oracle RPO $664B).
2027-28: compute follows the slowest of HBM, CoWoS, optics and power. Named views: NVIDIA "AI infrastructure buildout is at full steam" [V1]; SemiAnalysis founder: the bottleneck is "whack-a-mole" and keeps moving [S27]. SemiAnalysis detailed numbers: not found (paywalled/unread).
CONFIRM: NVDA and AVGO guides keep rising q/q through FQ4'27-FQ2'28. REFUTE: guide flat q/q with "supply improving" language; customer capex cuts.
TRACK: NVDA/AVGO/AMD/MRVL quarterly guides (EDGAR 8-K; free); Taiwan ODM monthly revenue (https://mops.twse.com.tw, free, ~10th of month); global chip sales (https://www.wsts.org, https://www.semiconductors.org; free, monthly).

## 2. Memory: HBM, DRAM, NAND/eSSD
NOW: Micron FQ4'26 (reported 2026-09-30): revenue $54.23B (+379% y/y); FQ1'27 guide $61.5B +/-$1.5B (+13% q/q, mine); HBM3E and HBM4 sold out through calendar 2027; > 75% of 2027 output already committed;
  CEO Mehrotra: no "line of sight" to supply-demand balance, conditions "much tighter in fiscal 2027 and 2028" [S2] (fetch of Micron IR blocked: 404; secondary pages 403).
  SK hynix Q2'26 (2026-07-29/30): revenue KRW 79.3T (+257% y/y), operating profit KRW 60.5T (+557%); HBM4 mass shipments began; long-term agreements with ~10 customers; shares fell on "growth doubts" [S4].
  Samsung Q3'26 (pre-announcement estimates, 2026-10-05): operating profit ~KRW 108T on revenue ~KRW 196T; HBM share 33% in Q2 vs 21% in Q1 [S1]; actual prelim (due 10-08) not retrieved.
  TrendForce 4Q26 (2026-09-24): NAND contract +15-20% q/q, enterprise SSD +23-28%; "Capacity favors server DRAM and HBM, squeezing consumer" [V3]; conventional DRAM +10-15% q/q [S3].
  TrendForce (2026-06-02 headline): HBM contract prices "expected to surge multiples higher in 2027" [S3]; same summary: HBM share of DRAM wafer input 22% (2026) -> 30% (2027) [S3, source unclear].
WHO: HBM 000660.KS (largest supplier [U]), 005930.KS (33% of Q2 [S1]), MU (sold out [S2]); NAND SNDK, 285A.T, 005930.KS, 000660.KS (Solidigm), MU; commodity DRAM 2408.TW Nanya, 2344.TW Winbond; controllers 8299.TWO Phison, SIMO;
  interface chips RMBS, 688008.SS; HBM tools 042700.KS Hanmi (TC bonder), BESI.AS (hybrid bonder), 0522.HK ASMPT, 6146.T Disco, 6857.T Advantest, 095340.KS ISC, 058470.KS Leeno, 089030.KS Techwing; materials 011790.KS, 357780.KS, 222800.KS.
CAPITAL: customers pre-commit (> 75% of Micron 2027 output [S2]; SK hynix long-term deals [S4]); OpenAI memory letters of intent (Oct-2025, up to 900k DRAM wafers/month) [U]. Micron FY27 capex: not found.
2027-28: BULL - Micron (above); TrendForce related-report title "2027 DRAM Structural Tightness and NAND Flash Oversupply" [V3, title only] = DRAM tight, NAND not. BEAR - consumer demand destruction ("cost pass-through cuts NB and phone shipments" [V3]);
  Samsung regaining HBM share erodes pricing power [S1]; new-fab output lands 2027-28 [U]. My read: DRAM/HBM binding through 2027, tight in 2028; NAND balanced by 2027.
CONFIRM: DRAM contract q/q > 0 through 2Q27; CY2028 sold-out language on Micron FQ1'27 call (Dec-2026); HBM 2027 price resets up. REFUTE: two straight quarters of contract q/q <= 0; spot below contract; customer inventory rising.
TRACK: TrendForce press centre and DRAMeXchange (https://www.trendforce.com/presscenter/news, https://www.dramexchange.com; summaries free, detail paid; history to 2000s); Korea export data (https://www.kita.net; free, monthly); Micron/SK hynix/Samsung quarterlies.

## 3. Foundry, advanced packaging (CoWoS/SoIC) and substrates (ABF, T-glass, glass cores)
NOW: TSMC Q2'26 (Jul-2026): 2026 capex raised to $60-64B from $52-56B; 2026 growth guide > 40% in USD; CoWoS capacity +~70% y/y in 2026 yet demand exceeds supply by 15-20% (secondary blog; low confidence) [S5].
  Substrates: top-tier low-CTE T-glass has effectively one qualified supplier (Nittobo), new capacity end-2026 with shipments in 2027; T-glass gap > 10% in 2026; Counterpoint: ABF supply gap ~10% in 2H26 widening to 20% in 2027;
  substrate price hikes 3-5% q/q in H1'26; Chinese entrants take T-glass suppliers from one to > five; Ibiden capacity index 1.8 by 2026 and 2.5 by 2028 with new tools from FY2027 [S14].
  Compile (2026-06-09): Taiwanese substrate makers expect a 10-20% T-glass gap in 2026 and > 40% for high-end glass cloth in 2H [S14]. Glass-core substrate timing: not found.
WHO: 2330.TW TSMC (CoWoS/SoIC; sole volume source for leading AI accelerators [U]); back-end 3711.TW ASE (ASX), AMKR, INTC (EMIB), 2449.TW KYEC (test); ABF substrates 4062.T Ibiden, 3037.TW Unimicron, 3189.TW Kinsus, 8046.TW Nan Ya PCB, 011070.KS LG Innotek, 009150.KS Samsung Electro-Mechanics, 353200.KS Daeduck;
  T-glass 3110.T Nittobo (sole top-tier [S14]), 1802.TW Taiwan Glass (candidate [U]); ABF film 2802.T Ajinomoto [U]; laminates 2383.TW EMC, 6274.TWO TUC, 4004.T Resonac, 4182.T MGC; wafers 3436.T Sumco, 4063.T Shin-Etsu, WAF.DE, 6488.TWO; glass cores 011790.KS SKC (Absolics), GLW [U].
CAPITAL: TSMC capex $60-64B [S5]; Ibiden capacity plan [S14]; Amkor/ASE/Nittobo capex: not found.
2027-28: Counterpoint "multi-year substrate shortage" [S14]; BEAR - Chinese T-glass entrants, Ibiden 2.5x capacity by 2028. TSMC's 2026-10-15 call is the next hard data point. My read: substrates binding in 2027, easing 2028; CoWoS itself tight.
CONFIRM: ABF gap >= 15% in 2027 reports; Ibiden/Unimicron raise prices again; TSMC CoWoS growth guide holds. REFUTE: gap < 5%; Chinese T-glass qualified at tier-1 substrate makers.
TRACK: TSMC monthly revenue (https://investor.tsmc.com/english/monthly-revenue; free); Unimicron/Kinsus/ASE monthly revenue (https://mops.twse.com.tw; free); Ibiden and Nittobo quarterly IR; Counterpoint (paid).

## 4. Optics: InP lasers, transceivers, CPO
NOW: TrendForce News (2026-08-06): "supply-demand gap for indium phosphide (InP) has now surpassed that of DRAM and NAND"; NVIDIA committed $2B each to two key suppliers (unnamed on the page) in Mar-2026 with long-term supply agreements; one supplier doubled 6-inch capacity, another expansion by end-2027, a second supplier's upgraded line mass-produces in 2028;
  China ~70% of refined indium; customers pay deposits and order far ahead [V6]. Lumentum CEO Hurlston (2026): shipments short of demand by > 30% despite doubling laser shipments y/y; shortage "worse than memory" (headline); Lumentum and Coherent hold most InP capacity; AXT reserves InP substrate for Lumentum through 2031-12-31 [S10].
  LightCounting: Ethernet optical transceivers + CPO for AI clusters $16.5B (2025) -> $26B (2026); InP EML/laser demand exceeds supply by ~30% but "shortages expected to ease by end of 2026" [S11] [C vs V6: TrendForce says imbalance persists beyond 2027].
WHO: lasers LITE, COHR (most InP capacity [S10]; they are the likely recipients of the two NVIDIA stakes [U]), 6503.T Mitsubishi Electric, 5802.T Sumitomo Electric, 5801.T Furukawa [U]; InP substrates AXTI [S10], 5802.T, 5016.T; epi 2455.TW VPEC, 3081.TWO Landmark [U]; modules 300308.SZ Innolight, 300502.SZ Eoptolink, 300394.SZ Tianfu, AAOI, COHR, contract maker FN;
  DSP/drivers MRVL, MTSI, SMTC; silicon photonics TSEM, GFS; fibre GLW, 5803.T, 601869.SS, 600487.SS, 600522.SS; CPO/photonic POET, LWLG; test VIAV; Infinera InP fab now inside NOK [U]. Shares: not found.
CAPITAL: NVIDIA $2B x 2 [V6]; Lumentum US fab and Coherent 6-inch InP expansion in Texas [S10]; hyperscaler deposits [V6].
2027-28: TrendForce: imbalance "beyond 2027" [V6]; Lumentum CEO: worse than memory [S10]; LightCounting: easing by end-2026 [S11] (newsletter fetch 403, so its latest view is unread). My read: binding through 2027, tight 2028 once the second source (2028) arrives.
CONFIRM: Lumentum/Coherent still "supply constrained" on Nov-Feb calls; InP substrate/EML prices up; module makers' inventory low. REFUTE: LightCounting-type easing visible as falling lead times/ASPs; NVIDIA stops prepaying.
TRACK: LightCounting newsletters (https://www.lightcounting.com/newsletter; partly free); Lumentum/Coherent/AXT 10-Qs (EDGAR; free); Innolight/Eoptolink semiannual filings (SZSE; free); China customs indium exports (http://english.customs.gov.cn; free, monthly).

## 5. Networking and switching
NOW: Dell'Oro: cumulative spend on AI back-end switches to approach $1T over 2026-2030; scale-up > half of the market by 2030; Ethernet passed InfiniBand in 2025; 1.6T switches ship from 2H26 [S12] (page date not found). Switch/AEC shortage evidence: not found; the scarce inputs sit in optics (s4) and packaging (s3).
WHO: ANET, AVGO, NVDA (Spectrum-X), CSCO, HPE, NOK, CIEN, CLS, CRDO, ALAB; cabling/connectors APH, TEL, 3665.TW Bizlink, 3533.TW Lotes, 002475.SZ Luxshare; white-box 2345.TW Accton; China 000063.SZ ZTE, 301165.SZ Ruijie. Shares: not found.
CAPITAL: market forecast, not committed capital: ~$1T over five years [S12].
2027-28: Dell'Oro sees scale-up as the growth driver [S12]; I see no switch-silicon shortage, so the binding piece is optics. CONFIRM (if wrong): switch lead times reported > 26 weeks by ANET/CSCO. REFUTE: none needed; state = balanced.
TRACK: Dell'Oro quarterly releases (https://www.delloro.com/news/; summaries free); Arista/Cisco quarterly backlog and lead-time remarks (EDGAR); Accton and Bizlink monthly revenue (MOPS).

## 6. Storage: HDD (and NAND cross-reference s2)
NOW: Seagate FQ4'26 (2026-07-28): revenue $3.6B (+48% y/y), non-GAAP gross margin 52.7%, 218 EB shipped (+34% y/y; 89% data centre), FY26 789 EB, FY27 revenue growth guided above FY26's 34% [S13]. Enterprise SSD contract +23-28% q/q in 4Q26 [V3]. HDD "sold out"/lead-time statements: not found.
WHO: STX, WDC (HDD); components 6762.T TDK (heads), 6594.T Nidec (motors), 4004.T Resonac (media), 7741.T HOYA (glass substrates) [all U]; flash SNDK, 285A.T, MU, 000660.KS; NTAP.
CAPITAL: Seagate FY26 free cash flow $3.1B [S13]; cloud long-term agreements: not found.
2027-28: HDD capacity adds are incremental [U]; TrendForce's "NAND Flash Oversupply" in 2027 [V3 title] would cap eSSD price pull and HDD pricing. My read: tight 2027, balanced 2028.
CONFIRM: EB shipments > +25% y/y for 4 quarters; HDD ASP up. REFUTE: EB flat y/y; eSSD price q/q < 5%.
TRACK: Seagate/WDC 8-K exabytes (EDGAR); TrendForce eSSD/NAND price (as s2); TDK/Nidec quarterly.

## 7. Power generation: gas turbines, engines, fuel cells, nuclear/SMR, batteries, behind-the-meter
NOW: GE Vernova Q2'26 (2026-07-22): gas equipment backlog + slot reservations 100 -> 116 GW in one quarter, >= 125 GW targeted by YE26; output 20 GW/yr in Q3'26 -> 24 GW in 2028 -> 30 GW in 2030; backlog $176B; orders $24.2B (+88% organic); data-centre orders > $5B YTD, more than double all of 2025 [V2].
  Years of backlog at current output = 116/20 = 5.8 (mine; slots are reservations, not firm orders). Siemens Energy Q3 FY26 (Aug-2026): 15 GW turbine orders in the quarter, backlog 69 GW (~4.4 years of 15-16 GW deliveries, mine); ~30 medium-turbine capacity units added since 2025, 15 more planned;
  Mitsubishi Heavy large-frame backlog 35 GW and plans to double capacity in two years; wait ~3 years; an executive says "a lot of other applications have pushed out decision-making" [S15].
  Engines/fuel cells: Caterpillar first $20B-revenue quarter, Power Generation +72%, backlog $72B (date not found); AEP up to 1 GW of Bloom; Oracle 2.8 GW of Bloom as of Apr-2026 [S16]. Nuclear: Meta (2026-01-09) up to 6.6 GW by 2035 = Vistra 2.2 GW existing + 433 MW uprates, Oklo 1.2 GW, TerraPower up to 2.6 GW; Meta+Amazon+Google > 12 GW; SMR power lands 2030-35 [S17]. Batteries: not found.
WHO: GEV; ENR.DE; 7011.T MHI; 034020.KS Doosan Enerbility; BKR; CAT; CMI; GNRC; WRT1V.HE; 7012.T; fuel cells BE, FCEL; IPPs CEG, VST, TLN, NRG; nuclear OKLO, SMR, NNE, BWXT, CCJ (CCO.TO), LEU, NXE, DNN, UEC; behind-the-meter services SEI, LBRT, PUMP, AESI, BW, AGX;
  gas supply EQT, EXE, WMB, KMI, ET; storage TSLA, FLNC, 373220.KS, 006400.KS, 300750.SZ; utilities AEP, ETR, NEE, SO, D, SSE.L; China 1072.HK, 2727.HK, 1133.HK; Rolls-Royce (RR.L) is not in the Cockpit universe. Roles/shares other than above: [U].
CAPITAL: Meta nuclear 6.6 GW [S17]; Oracle/AEP-Bloom [S16]; GEV capacity to 24 GW [V2]; hyperscaler PPAs: not itemised.
2027-28: large frames are sold into 2029-30 (my extrapolation from 5.8 years of backlog), so growth in MW online must come from engines, aeroderivatives and fuel cells, which then queue too (Caterpillar backlog $72B [S16]); SMRs do not help before 2030.
  BEAR: slot reservations can be cancelled; "decision-making pushed out" for non-DC buyers [S15] may reverse. CONFIRM: GEV gas backlog+slots >= 125 GW at YE26; Siemens Energy backlog > 69 GW. REFUTE: two prints flat/down; reservations converted slowly into orders.
TRACK: GEV/Siemens Energy/MHI quarterly GW (IR; free); EIA-860M planned additions (https://www.eia.gov/electricity/data/eia860m/; free, monthly); Global Energy Monitor gas plant tracker (https://globalenergymonitor.org/projects/global-oil-gas-plant-tracker/; free); NRC new reactors (https://www.nrc.gov/reactors/new-reactors.html).

## 8. Grid: transformers, switchgear, cables, interconnection, capacity markets
NOW: Wood Mackenzie data via POWER (page dated 2026-01-02; lead times at Q2-25): power transformers 128 weeks, generator step-up 144 weeks, switchgear 44 weeks; 2025 US deficit 30% (power) and 10% (distribution); prices since 2019: power +77%, GSU +45%, distribution up to +95%; breakers +47% (since 2021), MV switchgear +50%;
  ~$1.8B of new US factory capacity announced: Hitachi Energy $1B+ (to 2028), Siemens Energy $150M (early 2027), Eaton $340M (2027), Prolec GE $300M+ [V5]. [C] Bolt Electrical's Tarver: "There is not a shortage" - a procurement-structure problem, 12-14 months achievable for standard units [V5].
  GSU lead times > 160 weeks by Q1-26 vs 143 in 2024; up to four years for large units (pv magazine, 2026-05-11) [S26].
  PJM 2028/29 auction (2026-07-14): 138,318 MW cleared (+10,864 MW FRR) at the $325/MW-day cap ($16.4B for the delivery year; uncapped $554.72); 6,831 MW short of the reliability requirement (= ~4.4%, mine) [S24]. Queue > 2,100 GW and "30-50% of planned 2026 data-centre capacity slips to 2028" (compile 2026-06-09) [S14]. LBNL Queued Up page: fetch blocked (403).
  Uptime Institute 2026 survey (Jul-2026): 76% concerned about capacity forecasting, 72% supply-chain disruption, 64% power availability [S25]. IEA: data-centre demand ~485 TWh (2025) -> ~945 TWh (2030), +17% in 2025; LBNL (as reported): 4.7% of US electricity in 2024 -> 11.8% in 2030 (9.5-15.3%) [S25].
WHO: transformers/switchgear 6501.T Hitachi (Hitachi Energy), GEV (Prolec GE), ENR.DE, ABBN.SW, SIE.DE, SU.PA, ETN, HUBB, POWL, 6503.T, 6504.T, 6508.T, 267260.KS HD Hyundai Electric, 298040.KS Hyosung Heavy, 010120.KS LS Electric, 1519.TW, 1503.TW, 1513.TW, 600089.SS, 601179.SS, 002028.SZ,
  POWERINDIA.NS, GVT&D.NS, VOLTAMP.NS; cables PRY.MI, NEX.PA, NKT.CO, 5802.T, 006260.KS, 001440.KS; power conversion/800V 2308.TW Delta, 2301.TW Lite-On, 6412.TW, 6282.TW, AEIS, VICR, MPWR, IFX.DE, STMPA.PA, ON, NVTS; IPPs and utilities as s7. Shares: not found.
CAPITAL: ~$1.8B announced transformer plants [V5]; utility capex: not found; 2028/29 PJM capacity cost $16.4B [S24].
2027-28: WoodMac: "extended lead times and elevated costs will become the new normal" [V5]; Uptime: power availability and supply chain are top concerns [S25]; counter-signal: realised data-centre load running below last year's forecasts (headline, unopened) [S25]. My read: transformers binding to 2028 (new US plants only 2027-28); interconnection the single widest constraint.
CONFIRM: next PJM auction at cap with shortfall > 0; transformer PPI y/y > +10% and lead times >= 120 weeks; queue growth. REFUTE: lead times < 100 weeks; PJM shortfall closes; load growth undershoots.
TRACK: FRED PPI transformers (https://fred.stlouisfed.org/series/PCU335311335311) and switchgear (https://fred.stlouisfed.org/series/PCU335313335313), free monthly; US transformer imports (https://dataweb.usitc.gov, HS 8504.23); LBNL Queued Up (https://emp.lbl.gov/queues; annual); PJM results (https://www.pjm.com/markets-and-operations/rpm); ERCOT large-load queue (https://www.ercot.com); Wood Mackenzie (paid).

## 9. Cooling and thermal
NOW: Vertiv Q2'26 (2026-07-29): sales $3,274M (+24%, organic +18%); backlog > $15B (> +100% y/y; = ~4.6 quarters of sales, mine); full-year guide raised; closed ThermoKey and Strategic Thermal Labs [S19]. Omdia (undated): CDU revenue $150M (2023) -> $1B (2027), cold plates < $200M -> ~$1.4B; one major vendor quotes 12-month CDU lead times; quick-couplers $40 -> $60 [S20].
  Uptime 2026: more sites report peak rack density >= 30 kW [S25].
WHO: VRT; SU.PA (Motivair); ETN (Boyd, Nov-2025 [U]); MOD; NVT; CARR; TT; JCI; SPXC; AAON; PH; 3017.TW AVC; 3324.TWO Auras; 8996.TW Kaori; 2421.TW Sunon; 2308.TW Delta; MTRS.ST; ALFA.ST; 6367.T Daikin; water XYL, ECL. Shares: not found.
CAPITAL: Vertiv acquisitions [S19]; Schneider bought Motivair in early 2025 [S20]; Eaton-Boyd: [U].
2027-28: Vertiv "continual capacity expansions" [S19] point to easing in 2027-28; the residual choke points are couplers, CDUs and cold plates (Omdia, date unknown [S20]). My read: tight 2027, balanced 2028 (CSV carries the conservative "tight").
CONFIRM: Vertiv backlog > $15B with book-to-bill > 1.2. REFUTE: backlog down two quarters.
TRACK: Vertiv, Schneider, Modine, nVent backlog and book-to-bill (IR/EDGAR; free); AVC/Auras/Delta monthly revenue (MOPS; free); Dell'Oro thermal (paid).

## 10. Data-centre shells, REITs, construction
NOW: CBRE H1-26 (2026-09-08): primary-market vacancy 1.4% (flat vs YE25); net absorption +~12% to 1,456 MW; 7,481 MW under construction (a record), > 80% preleased; asking rents up in every size band (+8.3% for 3-10 MW); "Power constraints are extending completion timelines" [V7].
  Unleased pipeline < 1,500 MW = ~6 months of demand (CBRE, via search) [S28]; my check: 7,481 x (1 - 0.804) = ~1,466 MW. CBRE 2027 supply forecast: not found [V7].
WHO: EQIX, DLR, IRM, AMT, PLD, DBRG; AJBU.SI, DCRU.SI, NXT.AX, GMG.AX, MAQ.AX, 9698.HK (GDS); builders/electrical PWR, EME, FIX, STRL, PRIM, MTZ, DY, IESC, AGX, FLR, J, ACM, GVA, 1801.T, 1803.T, 1812.T, 1944.T, DG.PA, SKA-B.ST, LT.NS. Roles/shares: [U].
CAPITAL: hyperscaler capex (s0); Meta-BlackRock vehicle [V4]; Fermi, Crusoe-type powered-land developers: [U].
2027-28: delivery, not demand, is the limit: completions slip with power [V7]; Uptime lists staffing alongside power as constraints [S25]. My read: binding through 2027; 2028 depends on s8.
CONFIRM: vacancy <= 2% and preleased share >= 75% in H2-26 and H1-27 CBRE/JLL reports. REFUTE: vacancy > 3%; preleased share < 60%.
TRACK: CBRE (https://www.cbre.com/insights/books/north-america-data-center-trends-h1-2026; semiannual, free summaries), JLL and Cushman (semiannual); US Census construction spending (https://www.census.gov/construction/c30/c30index.html; data-centre line to be confirmed); Equinix/Digital Realty backlog (EDGAR).

## 11. Neoclouds and capacity providers (including miners pivoting)
NOW: CoreWeave Q2'26: revenue $2.575B (+112% y/y); backlog ~$104B excluding > $25B of new commitments added early Q3 (= ~10x annualised revenue, mine); active power 1.5 GW, contracted ~3.7 GW at 2026-06-30; first Vera Rubin NVL72 bring-up [S18].
  Nebius-Microsoft $17.4-19.4B and Nebius Q2'26 revenue ~$575-582M (> 450% y/y); IREN-Microsoft 5-year $9.7B; CoreWeave-Meta up to ~$21B (summary ambiguous) [S18]. NVIDIA names CoreWeave, Nebius, Oracle among partners [V1]. Oracle RPO $664B [S8].
  Miner pivots: IREN, CIFR, WULF, HUT, GLXY, APLD, CORZ, CLSK, RIOT, MARA, BTDR, WYFI - 2025 contract list (Cipher-AWS, TeraWulf and Hut 8 with Fluidstack-backed leases, Applied Digital-CoreWeave, Galaxy-CoreWeave) is from memory [U]; the 2026 list belongs to R2.
WHO: CRWV, NBIS, IREN, APLD, CORZ, CIFR, WULF, HUT, GLXY, CLSK, RIOT, MARA, BTDR, WYFI, DOCN, SLNH, FRMI, ORCL, 9984.T (SoftBank); not in Cockpit: BITF, HIVE. Counterparty quality: [U].
CAPITAL: Microsoft, Meta, OpenAI and Oracle contracts above; financing structures not itemised (R2).
2027-28: the scarce asset is energised powered land plus a creditworthy offtaker; the risk is financing, not hardware. CONFIRM: backlog/contracted-MW growth continues; new 8-K Item 1.01 contracts >= 10% of market cap. REFUTE: contract cancellations, rising spreads on data-centre debt, falling GPU rental rates (series: not found).
TRACK: quarterly backlog/RPO (EDGAR); SEC full-text search for 8-K Item 1.01 (https://www.sec.gov/edgar/search/; free; acceptance timestamps are PIT-safe); contracted/active MW disclosures.

## 12. Equipment, test, inspection, metrology
NOW: SEMI (2025-12-16): total equipment sales to a record $156B in 2027; wafer-fab equipment ~$126B in 2026 (+9%) -> $135B in 2027 (+7.3%); foundry/logic WFE $75.2B in 2027; test equipment $11.2B in 2025 (+48.1%), +12.0% in 2026, +7.1% in 2027 [S21]. A mid-2026 SEMI update: not found.
  Teradyne Q2 FY26: semiconductor test revenue roughly doubled on AI compute and memory; Advantest plans to lift test-system output from 3,000 to 5,000 units in 2026 [S21].
WHO: ASML (also ASML.AS; EUV sole source [U]); AMAT; LRCX; KLAC; 8035.T TEL; 6857.T Advantest (SoC test leader [U]); TER; 6146.T Disco; 6920.T Lasertec (EUV mask inspection [U]); 7735.T Screen; 6525.T Kokusai; 7729.T Tokyo Seimitsu; FORM, 6871.T MJC, TPRO.MI (probe cards); CAMT, NVMI, ONTO (inspection/metrology);
  COHU, AEHR, 089030.KS (handlers/burn-in); KLIC, BESI.AS, ASM.AS, 0522.HK, 042700.KS (bonding); AIXA.DE, VECO, ACLS, ACMR, SOI.PA; UCTT, ICHR, MKSI, ENTG, PLAB (subsystems/consumables); China 002371.SZ Naura, 688012.SS AMEC, 688072.SS Piotech; Taiwan 2360.TW, 3583.TW, 6196.TW, 2404.TW.
CAPITAL: TSMC $60-64B [S5]; memory makers' capex rising with sold-out HBM [S2, S4]; Micron FY27 capex: not found.
2027-28: SEMI sees WFE growth continuing into 2027 [S21]; memory and packaging tools are the tightest sub-segments [U inference]. CONFIRM: ASML (10-14), TEL, Advantest orders/backlog rising; REFUTE: order push-outs from memory customers.
TRACK: SEAJ monthly billings (https://www.seaj.or.jp/english/; free); SEMI market data (https://www.semi.org; partly paid); company backlog (ASML, AMAT, LRCX, TEL).

## 13. Materials: copper, rare earths, indium/gallium/germanium, helium, gases, water
NOW: Copper: record > $13,000/t; Morgan Stanley sees a 2026 deficit of 590 kt, the largest in 22 years (2026-01-23) [S22]. China controls: the suspension covering US-specific gallium/germanium licensing and five rare earths expires 2026-11-27; April-2025 heavy-rare-earth controls and permanent controls on tungsten, tellurium, bismuth, molybdenum and indium remain [S22].
  Indium: China ~70% of refined indium and tightening InP-related exports [V6] - the link to s4. Helium, neon/NF3/WF6 gases, water: not found (no 2026 evidence retrieved; Uptime's concern list names power and supply chain, not water [S25]).
WHO: copper FCX, SCCO, TECK, ANTO.L, GLEN.L, RIO.L, IVN.TO, LUN.TO, FM.TO, BHP.AX, 5713.T, 5711.T, 2899.HK, 0358.HK, 601899.SS; rare earths/magnets MP, LYC.AX, ILU.AX, ARU.AX, NEO.TO, 600111.SS, 300748.SZ, 6680.HK, 4063.T;
  InP/indium AXTI, 5802.T, 5016.T; gases/chemicals LIN, APD, AI.PA, 4091.T, MRK.DE, 357780.KS, ENTG, 4186.T; water XYL, VIE.PA, PNR, AWK, ECL. Roles/shares: [U].
CAPITAL: not found (mine-capex and stockpile programmes not retrieved).
2027-28: copper is a cost bottleneck more than a volume one for racks/cables [U]; the rare-earth/Ga/Ge cliff on 2026-11-27 is a binary event. CONFIRM: LME copper > $12k; MOFCOM does not extend. REFUTE: copper < $9k; suspension extended.
TRACK: IMF copper (https://fred.stlouisfed.org/series/PCOPPUSDM); USGS Mineral Commodity Summaries (https://www.usgs.gov/centers/national-minerals-information-center/mineral-commodity-summaries); China customs (http://english.customs.gov.cn); MOFCOM notices (https://english.mofcom.gov.cn).

## 14. EDA, IP and software layers
NOW: Synopsys Q3 FY26 (Aug-2026): revenue $2.477B vs $1.740B a year earlier (includes Ansys), design IP $473.8M (+11% y/y), full-year guide raised [S23]. No evidence found that EDA, IP or cluster software gates deployment; the gates I can name are export-control licensing and NVIDIA's software stack [U].
WHO: SNPS, CDNS, KEYS, SIE.DE (EDA), ARM, RMBS, CEVA (IP); design services 3443.TW, 3661.TW, 3035.TW Faraday; IP 3529.TWO eMemory; China EDA 301269.SZ Empyrean (all in Cockpit). Roles/shares: [U].
CAPITAL: n/a. 2027-28: loose; not a constraint (state = loose). CONFIRM (if wrong): design-start capacity or licence-seat shortages cited on calls. TRACK: ESD Alliance EDA revenue (https://www.esdalliance.org; quarterly, free summary); Arm royalty disclosures.

## B. Bear-case watch list (what would break the thesis)
1. Power demand overshoot: realised data-centre load below prior forecasts (headline 2026-06-30, unopened [S25]); IEA/LBNL ranges are wide (LBNL 9.5-15.3% by 2030 [S25]).
2. Memory demand destruction in consumer devices [V3] and Samsung share gains in HBM [S1]; SK hynix shares fell after record Q2 [S4].
3. Financing: off-balance-sheet vehicles and lease reclassification at Meta and Microsoft [V4]; Oracle RPO $664B needs funding [S8].
4. "Not a shortage" view on transformers (procurement structure) [V5]; slot reservations are not firm orders [V2].
5. Optics: LightCounting expects InP easing by end-2026 [S11] against TrendForce's "beyond 2027" [V6].
6. One-boom risk (H6): every tightness series here is evidenced for 2026 only; multi-cycle series with long history are flagged in TRACK (DRAM contract prices, PPI, PJM auctions, SEAJ, EDGAR backlog).

## H. Hand-off to the model (layer T features, hypotheses, PIT notes)
- Candidate monthly tightness features: DRAM/NAND contract q/q (TrendForce); gas-turbine backlog+slots in GW (GEV, Siemens Energy, MHI); transformer/switchgear PPI y/y; PJM clearing price and shortfall; CBRE vacancy and preleased share; hyperscaler capex guidance revisions; NVDA/AVGO guide q/q; RPO/backlog growth (Oracle, CoreWeave, Vertiv); InP supply commentary (text count); Seagate EB y/y.
- PIT rule: stamp each value with its publication date (press release, filing acceptance time), never the period it describes; TrendForce, CBRE and PJM dates are explicit; Wood Mackenzie/Counterpoint/LightCounting are paid or partly paid and need owner approval (BRIEF s8.1).
- Multi-cycle usable (2017-18 memory, 2021-22 shortage): DRAM contract prices, PPI, PJM, SEAJ, WSTS, EDGAR backlogs. Short history only (2024+): GEV slot reservations, CBRE data-centre vacancy, neocloud backlogs, InP commentary.
- H1/H3 test cases visible now: small counterparties with large booked contracts - NBIS, IREN, CRWV (neoclouds), AXTI (InP substrate reservation through 2031), OKLO (Meta 1.2 GW), BE (Oracle 2.8 GW), VST/CEG (nuclear PPAs). H4 test cases: IREN, CIFR, WULF, HUT (miners to AI hosting) - first-contract dates are R2 work.
- H2 reading: memory and gas-turbine series are the cleanest leaders (explicit sold-out/backlog statements, quarterly dates); optics and substrates are tight but thinly documented; power-grid series lag by design (auction and queue cycles).

## O. Open items (not found in this budget)
Micron FY27 capex and new-fab dates; SK hynix/Samsung capex; HDD lead times and sold-out horizon; helium, specialty-gas and water evidence; glass-core substrate timing; Tesla and sovereign capital; LBNL Queued Up statistics (403); SemiAnalysis detailed arguments; LightCounting's latest optics view; Samsung's actual Q3 prelim (10-08); TSMC Q3 call (10-15) for CoWoS numbers.

## R. Ranked table: most likely binding constraints 2027-28
| # | Constraint | Window | Conf. | Confirming indicator (threshold) | Refuting indicator | Beneficiaries (tickers) |
|---|---|---|---|---|---|---|
| 1 | Firm power and grid interconnection (US) | 2027-28 | 80% | PJM next auction at cap with shortfall > 0 (2028/29: $325, 6,831 MW short [S24]); CBRE vacancy <= 2% (1.4% [V7]) | vacancy > 3%; load below forecasts [S25] | CEG VST TLN NRG; ETN POWL PWR; EQIX DLR |
| 2 | DRAM / HBM supply | 2027 high; 2028 medium | 85% / 55% | DRAM contract q/q > 0 to 2Q27 (4Q26 +10-15% [S3]); CY2028 sold-out language by Dec-2026 [S2] | two quarters q/q <= 0; spot < contract | MU 000660.KS 005930.KS 2408.TW 042700.KS BESI.AS |
| 3 | Heavy electrical gear: gas turbines, large transformers, switchgear | 2027-28 | 80% | GEV gas backlog+slots >= 125 GW YE26 (116 [V2]); transformer lead time >= 120 wk (128 [V5]) | backlog flat two prints; lead time < 100 wk | GEV ENR.DE 7011.T 6501.T 267260.KS 298040.KS 010120.KS HUBB |
| 4 | InP lasers for optical interconnect | 2027 binding; 2028 tight | 65% | Lumentum/Coherent "supply constrained"; imbalance "beyond 2027" [V6] | easing per LightCounting [S11] shows in lead times | LITE COHR AXTI 5802.T 300308.SZ 300502.SZ FN |
| 5 | Substrate inputs (T-glass, ABF) gating CoWoS output | 2027 | 60% | ABF gap 10% -> 20% [S14]; substrate price hikes continue | gap < 5%; Chinese T-glass qualified | 3110.T 4062.T 3037.TW 2802.T 3189.TW |
| 6 | Leading-edge logic and CoWoS capacity | 2027-28 | 55% | TSMC capex >= $60B and CoWoS growth guide on 2026-10-15 [S5] | capex cut; CoWoS utilisation < 90% | 2330.TW 3711.TW AMKR |
| 7 | Powered, completed data-centre shells | 2027 | 75% | preleased share >= 75% (80.4% [V7]); completions slip | preleased < 60% | EQIX DLR NXT.AX AJBU.SI APLD IREN |
| 8 | Rack power and cooling (CDU, couplers, busway) | 2027 | 50% | Vertiv backlog > $15B, book-to-bill > 1.2 [S19] | backlog down two quarters | VRT SU.PA NVT 3017.TW 3324.TWO 2308.TW |
| 9 | Nearline storage (HDD, eSSD) | 2027 | 50% | Seagate EB > +25% y/y [S13]; eSSD +20% q/q [V3] | EB flat; NAND oversupply per TrendForce [V3] | STX WDC SNDK 285A.T |
| 10 | Back-end test and bonding tools | 2027 | 40% | Advantest/Teradyne orders; 3,000 -> 5,000 units [S21] | order push-outs | 6857.T TER 042700.KS COHU AEHR |
| 11 | Electrical labour and EPC capacity | 2027-28 | 40% | Uptime staffing + supply-chain concerns [S25]; PWR/EME/FIX backlog up | backlog decline | PWR EME FIX STRL IESC |
| 12 | Copper and cable | 2027-28 | 35% | copper > $12k/t; deficit [S22] | copper < $9k | FCX SCCO PRY.MI NEX.PA |
| 13 | Rare-earth / Ga / Ge policy cliff (event) | 2026-11-27 | 30% | MOFCOM lets suspension lapse [S22] | extension | MP LYC.AX 600111.SS |
| 14 | Financing / credit (risk to demand, not a supply bottleneck) | 2027 | n/a | off-balance-sheet growth [V4]; RPO $664B vs capex [S8] | spreads tighten; capex raised | ORCL CRWV NBIS |
| 15 | EDA / IP / software gates | - | 10% | none found [S23] | - | not binding |

## L. Evidence ledger
V1 NVIDIA FQ2'27 release 2026-08-26 - https://nvidianews.nvidia.com/news/nvidia-announces-financial-results-for-second-quarter-fiscal-2027 - "Revenue is expected to be $108.0 billion, plus or minus 2%"; "The AI infrastructure buildout is at full steam"
V2 GE Vernova Q2'26 2026-07-22 - https://www.gevernova.com/news/articles/ge-vernova-releases-second-quarter-2026-financial-results - "Gas Power equipment backlog and slot reservation agreements grew from 100 to 116 GW"; "24 GW in 2028"
V3 TrendForce 4Q26 Memory Price Forecast 2026-09-24 - https://www.trendforce.com/research/download/RP260924PL - "Overall NAND Flash Up 15-20% QoQ"; "Capacity favors server DRAM and HBM, squeezing consumer."
V4 Platformonomics Q2-26 capex scoreboard 2026-07-31 - https://platformonomics.com/2026/07/follow-the-capex-q2-2026-scoreboard/ - Google: "continue to expect our CapEx to increase significantly in 2027"; Amazon: "this dynamic will also be true in 2027, too"
V5 POWER magazine (Wood Mackenzie data) page dated 2026-01-02 - https://www.powermag.com/transformers-in-2026-shortage-scramble-or-self-inflicted-crisis - "There is not a shortage." (Tarver); "extended lead times and elevated costs will become the new normal"
V6 TrendForce News 2026-08-06 - https://trendforce.com/news/2026/08/06/news-inp-shortage-emerges-as-ai-optical-interconnect-bottleneck/ - "supply-demand gap for indium phosphide (InP) has now surpassed that of DRAM and NAND"
V7 CBRE press release 2026-09-08 - https://www.cbre.com/press-releases/north-american-data-center-demand-continues-to-outpace-supply-despite-record-construction - "Vacancy held steady at 1.4% compared with year-end 2025."; "More than 80% of all capacity under construction is already preleased."
S-sources (search-listed, NOT opened; the quote is the search summary's wording):
S1 Samsung Q3 preview 2026-10-05 https://www.newkerala.com/news/a/samsung-poised-historic-usd-734-billion-quarterly-operating-728.htm ; HBM share https://razomua.media/en/news/biznes/samsung-zarobyv-za-kvartal-bilshe-nizh-za-ves-mynulyy-rik-i-tse-lyshe-5-vid-hbm-rynku - "33 per cent during the second quarter from 21 per cent"
S2 Micron FQ4'26 2026-09-30 https://247wallst.com/investing/2026/10/01/micron-blew-past-estimates-and-says-it-cant-see-when-the-memory-shortage-ends/ ; https://thenextweb.com/news/micron-record-quarter-memory-shortage-2028 - "more than 75% of our output is already committed for 2027"
S3 TrendForce HBM 2027 2026-06-02 https://borecraft.com/2026/06/02/tight-dram-supply-gives-suppliers-greater-pricing-power-in-hbm-with-hbm-contract-prices-expected-to-surge-multiples-higher-in-2027-says-trendforce/ ; DRAM +10-15% from the summary of the V3 page
S4 SK hynix Q2'26 2026-07-30 https://www.storagenewsletter.com/2026/07/30/sk-hynix-fiscal-2q26-financial-results/ - "long-term agreements with around 10 customers"
S5 TSMC Q2'26 call Jul-2026 https://www.vaneck.com/pe/en/news-and-insights/blogs/thematic-investing/tsmc-q2-earnings-call-what-it-means-for-smh/ ; https://en.macromicro.me/blog/n2-arrives-capex-climbs-tsmc-doubles-down-on-ai-investment - "raised its 2026 capital expenditure guidance to $60 to $64 billion"
S6 Big-tech 2027 estimates 2026-07-16 https://www.borsaitaliana.it/borsa/notizie/teleborsa/finanza/big-tech-citi-prevede-801-miliardi-di-dollari-di-capex-combinato-nel-2027-per-alphabet-amazon-e-meta-127_2026-07-16_TLB.html - "Citi ... $801 billion ... 2027"
S7 Broadcom FQ3'26 ~2026-09-02 https://www.sec.gov/Archives/edgar/data/0001730168/000173016826000076/avgo-08022026x8kxex99.htm ; https://pulse2.com/broadcom-q3-fiscal-2026-revenue-jumps-86-to-29-6-billion-as-ai-semiconductor-revenue-reaches-16-7-billion/amp/ - "AI semiconductor revenue of $16.7 billion grew 221%"
S8 Oracle FQ1'27 2026-09-10 https://www.sec.gov/Archives/edgar/data/0001341439/000119312526389274/orcl-20260831.htm ; https://cryptobriefing.com/oracle-shares-climb-strong-quarterly-results/ - "remaining performance obligations hit a record $664 billion"
S9 AI-lab compute tracker Jun-2026 https://presenc.ai/research/ai-compute-commitments-tracker-2026 ; https://news.bloomberglaw.com/artificial-intelligence/openai-meets-key-ai-computing-capacity-goal-ahead-of-schedule - "contracts for 10 gigawatts"
S10 Lumentum/InP 2026 https://www.tomshardware.com/tech-industry/semiconductors/lumentum-ceo-says-the-indium-phosphide-shortage-will-become-worse-than-memory - "more than 30%" gap; AXT reservation "through December 31, 2031"
S11 LightCounting 2026 https://lightcounting.com/newsletter/en/april-2026-market-forecast-379 ; https://www.lightcounting.com/newsletter/en/may-2026-silicon-photonics-lpolro-and-npocpo-377 - "$26 billion in 2026"
S12 Dell'Oro (date not found) https://www.delloro.com/news/ai-back-end-switch-sales-to-approach-1-trillion-over-the-next-five-years/ - "approach $1 trillion over the next five years"
S13 Seagate FQ4'26 2026-07-28 https://secure.businesswire.com/news/home/20260728962365/en/Seagate-Technology-Reports-Fiscal-Fourth-Quarter-and-Fiscal-Year-2026-Financial-Results - "218 exabytes during the June quarter"
S14 Counterpoint T-glass/ABF (date not found) https://counterpointresearch.com/de/reports/From-T-Glass-Crisis-Capacity-Erosion-The-Multi-Year-Substrate-Shortage ; compile 2026-06-09 https://borecraft.com/2026/06/09/the-ai-bottleneck-is-spreading-from-chips-to-substrates-glass-and-power/ - "about 10% in the second half of 2026, widening to 20% in 2027"
S15 Siemens Energy Q3 FY26 / MHI Aug-2026 https://www.gurufocus.com/news/9006525/siemens-energy-ag-smegf-q3-2026-earnings-call-highlights-record-orders-and-margins-signal-strong-momentum ; https://www.powermag.com/mitsubishi-will-double-gas-turbine-production-as-demand-grows/ - "backlog to 69 GW"
S16 Caterpillar/Bloom (dates not found) https://nacleanenergy.com/energy-storage/morningstar-equity-analyst-bloom-energy-data-center-demand-comes-to-fruition-raising-fair-value-estimate-50 - "Power Generation segment growing 72%"
S17 Meta nuclear 2026-01-09 https://introl.com/blog/meta-nuclear-power-deal-oklo-terrapower-vistra-6gw-2026 - "up to 6.6 GW of nuclear power by 2035"
S18 CoreWeave/Nebius/IREN Q2'26 https://pulse2.com/coreweave-revenue-backlog-reaches-104-billion-before-another-25-billion-of-new-commitments/ - "revenue backlog of roughly $104 billion"
S19 Vertiv Q2'26 2026-07-29 https://www.sec.gov/Archives/edgar/data/0001674101/000162828026050323/q22026exhibit991vrt07292026.htm ; https://www.marketbeat.com/articles/vertivs-15-billion-backlog-is-the-loudest-ai-signal-in-2026/ - "backlog was above $15 billion"
S20 Omdia liquid-cooling lead times (date not found) https://www.upsite.com/blog/in-the-absence-of-a-liquid-cooling-supply-chain-air-cooling-becomes-all-the-more-vital - "one-year lead times on CDUs"
S21 SEMI 2025-12-16 https://semi.org/en/semi-press-release/global-semiconductor-equipment-sales-projected-to-reach-a-record-of-156-billion-dollars-in-2027-semi-reports ; Teradyne https://futurumgroup.com/insights/teradyne-q2-fy-2026-doubles-semiconductor-test-revenue-on-ai-compute-and-memory-demand/ ; Advantest https://www.rcrwireless.com/?p=427980
S22 Copper 2026-01-23 https://fintech.global/2026/01/23/aluminium-and-copper-rally-faces-2026-supply-crunch/ ; China controls https://www.skillings.net/chinas-export-controls-whats/ ; https://evertiq.com/news/2025-11-10-china-suspends-ban-on-gallium-and-germanium-exports-to-the-us - "expires November 27, 2026"
S23 Synopsys Q3 FY26 Aug-2026 https://futurumgroup.com/insights/synopsys-q3-fy-2026-ai-design-demand-drives-eda-growth/ - "Design IP revenue was $473.8 million, up 11%"
S24 PJM 2028/29 BRA 2026-07-14 https://www.pjm.com/-/media/DotCom/about-pjm/newsroom/2026-releases/20260714-pjm-capacity-auction-procures-138318-mw-of-generation-resources.pdf ; https://www.opis.com/resources/energy-market-news-from-opis/pjms-2028-2029-capacity-auction-clears-at-price-cap-for-third-time/ - "short ... by 6,831 MW"
S25 Uptime 2026 survey Jul-2026 https://www.datacenterknowledge.com/ai-data-centers/ai-drives-data-center-uncertainty-in-uptime-s-2026-survey ; IEA https://www.spglobal.com/commodity-insights/en/news-research/latest-news/electric-power/041025-global-data-center-power-demand-to-double-by-2030-on-ai-surge-iea ; LBNL https://datacenters.lbl.gov/modeling-forecasting ; headline https://www.independentwomen.com/2026/06/30/data-center-power-use-below-last-years-forecasts/
S26 Transformers 2026-05-11 https://pv-magazine-usa.com/2026/05/11/u-s-transformer-market-faces-severe-supply-constraints-as-lead-times-extend-to-four-years/ - "surpassed 160 weeks by the first quarter of 2026"
S27 SemiAnalysis "whack-a-mole" (compile; underlying piece not opened) https://borecraft.com/2026/06/09/the-ai-bottleneck-is-spreading-from-chips-to-substrates-glass-and-power/ ; https://semianalysis.substack.com/p/ai-expansion-supply-chain-analysis
S28 CBRE H1-26 coverage https://letsdatascience.com/news/data-center-demand-outruns-record-north-american-constructio-c00300ba - "roughly six months of demand at the current absorption rate"
FAILED FETCHES (no data used): Micron IR (404), Broadcom IR (timeout), GE Vernova press page (404), thenextweb Micron (403), VanEck TSMC blog (redirect loop), LBNL queues (403), 247wallst Micron (403), LightCounting Jul-2026 newsletter (403).
