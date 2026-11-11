# B27 Lane L5 - demand envelope, expert tally, compute, physical AI (2026-11-11)
Tags: [V] page fetched, [S] search summary only, [U] my memory/inference. Budget used ~38 of 45 calls. Many fetches 403'd; most figures are [S].
Honest gaps: Meta/MSFT/AMZN/Alphabet primary transcripts, CoreWeave/Nebius/IREN Q3-26 actuals, NVIDIA GTC-DC Oct-26, Broadcom/Marvell latest, Quanta Oct sales, sovereign deals (Humain/UAE/India/Japan/EU): NOT FOUND.

## 1. Demand envelope (Q3-26 season)
- Alphabet (10-28): Q3 capex $51.4B; 2026 guide $195-205B; one outlet says 2027 capex "top $300B" - uncorroborated [V aiweekly, fetched: "signaled 2027 capex will top $300B"]. July call: 2027 up "significantly" [S]. Using third-party compute as a bridge from end-Q3 [S].
- Amazon (10-29): Q3 capex ~$75.9B; 2026 ~$220B; Jassy: 2027 "meaningfully more", "We can fund this plan"; AWS +39%; >40% AWS growth projected 2027 and 2028; Trainium/Graviton commitments >20x y/y; Trainium sold outside AWS from late 2027 [S]. Fierce headline ties $20B of capex raise to memory prices [S, page 403].
- Microsoft (10-28, FQ1-27): capex $45.2B, ~3/4 short-lived (CPU/GPU); Azure +48%; FQ2 capex >$50B; CY26 forecast cut to $170B from $175B because some third-party GPU-as-a-service deliveries slipped; demand > supply [S]. Note: this is a delay-driven trim, not demand softness. FY27 figure conflicts ($170B vs $175B). Earlier: ~$25B of budget attributed to memory chip costs [S, Tom's Hardware headline].
- Meta (10-21): Q3 capex $34.91B (+80%), FCF -$2.1B, 2026 capex $135-145B; NO 2027 number, due on Q4 call; "continue investing aggressively" [V useluminix fetched]. Debt $83.7B. Capex now exceeds operating cash flow.
- Oracle: FY27 raise ~$40B debt+equity; 11-03 sold 86.2M shares at $116 plus $10B notes at 7-8.65% [S]. Abilene 42% delivered [S]. CoreWeave: Q3 report was due 11-10; actuals not found. Q2: backlog $104B + >$25B, capex 2026 $35-39B [S].
- Aggregates: TrendForce (10-14) nine CSPs capex 2026 $957B (+106%), 2027 >$1.5T (+60%, revised up from +50% because of higher component prices and prepayments); AI server shipments +36%, revenue +90% to ~$920B [V trendforce.com 20261014]. UBS: $1.0T 2026, $1.4T 2027, but growth slows to 25% in 2027, 6% in 2028 [S]. Citi/Evercore/BofA >$1T [R1].
- AI labs: Anthropic-Google-Broadcom 3.5-5 GW TPU from 2027, AWS up to 5 GW (Apr-26) [S]; nothing new found for Sep-Nov 26.
- Important read: 2027 capex growth is increasingly PRICE (memory, components, ASP +15%) not units (+36%). Dollar guides rising partly measures the shortage.

## 2. Compute
- AMD (11-03): rev $13.4B +45%, DC $8.5B +97%, Q4 guide $17.0B; server CPU "more than doubled"; secured wafers/substrates/packaging/memory for 2027; 2027 revenue >80% growth; passing HBM/component costs to customers; warns PC units fall double-digit in 2027 on memory cost [S]. Inventory +35% q/q (watch).
- Server CPU: Intel Q3 DCAI $7.32B +78%; supply constrained through FY27 into FY28; added substrate and Intel 3 capacity only "later in FY27"; Diamond Rapids ramps 2027 [V futurum]. TrendForce (10-22): server CPU units +40% in 2027, CPU:GPU ratio 1:8 -> 1:2 or 1:1, Intel "limited supply", Arm to ~30% share [V]. Patel (Apr-26): CPUs "completely sold out" [V wallstreetcn]. VERDICT: server CPU is a real 2027 constraint (binding for Intel-dependent buyers; AMD/Arm are the relief valve and beneficiaries).
- NVIDIA: TrendForce (Sep-26) Rubin ramp slips into 2027 on HBM4 yield; Rubin Ultra moves to 8-Hi HBM4 in 2Q27 and cuts per-GPU bandwidth (~13%); HBM suppliers keep pricing power through 2027; HBM bits +50-60% 2027 [S]. GTC DC Oct-26 not found (the $1T Blackwell+Rubin through 2027 figure is from GTC San Jose Mar-26 [S]). FQ3 due ~11-19.
- ODMs Oct-26 y/y (secondary arithmetic) [S]: Wistron +117.6%, Wiwynn +80.9% (other source +62.9%), Inventec +46.0%, Hon Hai +45.7%; Quanta not found.
- Custom ASIC: Trainium 3, MTIA, OpenAI-Broadcom ramps: not found beyond Amazon Trainium commentary.

## 3. EXPERT TALLY - constraint named for 2027 (main output)
Counts = distinct credible sources naming it as a 2027 constraint; (+) strong evidence, (~) hedged.
| Constraint | # | Who |
| Memory (DRAM/HBM) | 9 (+) | Samsung memory chief (shortage through >=2027), Dell CEO ("gets worse in 2027"), Micron (R1: sold out thru 2027), TrendForce (Aug/Oct), Patel (no incremental DRAM before 2028), Gartner (May: HBM+packaging set economics), AMD Su, Microsoft+Amazon (memory inflating capex), Jon Peddie |
| Server CPU (x86/Arm) | 6 (+) | Intel, TrendForce, Patel/SemiAnalysis ("CPUs are Back"), AMD, Futurum, FactSet/IEEE commentary |
| Leading-edge logic + advanced packaging (TSMC, CoWoS, HBM4 yield) | 5 (~) | Patel (TSMC bottleneck returns 2027), Gartner, TrendForce (Rubin slip), R1 Counterpoint ABF gap 20% 2027, TSMC CEO (R1) |
| Power / grid | 5 (~) | Morgan Stanley (32-49 GW US shortfall through 2028; Oct-26 32 GW net), IEA via Introl (~20% projects grid-delayed), Microsoft Hood (Feb: power/space not chips), TrendForce (AI = >40% of DC power in 2027), Patel (50 GW under construction; "workarounds" exist so less binding) |
| Financing / cash flow | 4 (risk) | Patel (financing limits to 2028), TrendForce (cash flow watch), Jefferies (2027 capex may fall short), Fitch (correction = credit risk) |
| Optics lasers (EML/InP) | 3 (~) | Lumentum (Feb-26, committed thru 2027), Coherent, TrendForce Dec-25; evidence stale - recheck FQ1-27 prints |
| Specialty materials (T-glass, copper foil, laser, ASML/Zeiss) | 2 | Patel (prepayments), R1 Nittobo |
| Turbines | 2 | GE Vernova (122 GW incl. slots, reservations to 2032, price +~50%), (new GW adds slowed to 6 in Q3) |
| Transformers | 1 [S, weak] | Introl: ~128-week lead times |
| Labour, cooling | 0 found | - |
Read: memory still wins the tally (it is the 2026 story and extends through 2027). The NEW entrants for 2027 are server CPUs and substrate/glass cloth. Power is widely cited but SemiAnalysis argues it has workarounds, so silicon (TSMC, CPUs) re-binds in 2027.

## 4. Bear signals / what makes 2027 a digestion year
- No hyperscaler capex cut found; only Microsoft's -$5B trim (delivery slippage). Guides all up. No "double ordering" report found [S].
- GPU rental prices RISING in Oct-26: H100 median $4.20/hr (Oct 7); Nebius H100 $3.85->$4.50 and B200 $7.15->$8.50 (Oct 1); RunPod H100 $2.99->$3.99 since July; H200 +160% YTD [S]. Contradicts any "glut" thesis; Patel: Hopper clusters renewing (useful life 7-8 yrs) [V].
- Stress points: Oracle (FCF -$24.7B TTM, 7-8.65% coupons, equity raise), Meta FCF negative and off-balance-sheet SPV (BlackRock/PIMCO ~$27B) [S], Microsoft shifting to operating leases (R1), CoreWeave interest > adj op income [S]. Citrini note: capex growth peaked [S]; Jefferies: 2027 capex could undershoot [S].
- Digestion triggers: (1) a hyperscaler FCF negative + debt spreads blow out; (2) Nov-27 China export-control suspension lapse; (3) GPU rental prices falling two months; (4) memory contract q/q <=0; (5) UBS-type deceleration: +25% in 2027 is still ~$1.0-1.4T.
- My view: 2027 is a supply-limited, not demand-limited, year; the risk is financing-driven and arrives 2028.

## 5. Physical AI 2027
- Harmonic reducers: one analysis says 2028 base demand ~3x current global capacity, bull 13x; capacity takes 24-36 months to add [S]. Roller screws flagged acute by McKinsey [S]. Rare earth magnets: Tesla says Optimus limited by China controls; suspension expiry date reported as 11-10 (status unverified) [S].
- But listed suppliers show no shortage in prints: Harmonic Drive H1 sales +4.8%, FY27 guide depends on humanoid orders not yet booked; Nabtesco profit +55% on falling revenue; THK op income -9.3% [S]; Chinese entrants (Leaderdrive, Green Harmonic at 40-60% of Japanese price) add capacity.
- VERDICT: balanced to tight in niche parts, nothing like memory in 2026; thesis is demand-optional (unit volumes tiny). Analogue score 1.
- Quantum: out of scope.

## Verdicts (2027)
| Segment | Verdict | Conf | Analogue 0-5 |
| Memory (DRAM/HBM) | binding | 80% | 5 but late (largely re-rated) |
| Server CPU | binding (Intel), tight overall | 65% | 3 |
| Substrate/T-glass | binding | 55% | 4 (from R1) |
| Power equipment (turbines) | binding | 60% | 3, well followed |
| Optics lasers | tight | 50% (stale) | 3 |
| Physical AI parts | balanced | 55% | 1 |
Contradiction vs R1: R1 rated NAND balanced and treated GPUs/ASICs as tight; I add server CPUs as a standalone 2027 binding constraint, and note Rubin timing risk (HBM4) which delays rather than expands GPU supply.

## Evidence ledger (URLs)
- https://aiweekly.co/alerts/alphabet-posts-1276b-q3-with-google-cloud-up-103-to-307b-as-2027-capex-set-to [V]
- https://www.useluminix.com/reports/industry-analysis/hyperscaler-capex-q3-2026/source/3 [V Meta]
- https://www.trendforce.com/presscenter/news/20261014-13269.html [V]; /20261022-13279.html [V]
- https://futurumgroup.com/?p=97382 [V]; https://wallstreetcn.com/articles/3770809 [V, Patel, 2026-04-24]
- [S] Amazon: thenextweb.com/news/amazon-q3-earnings-aws-39-free-cash-flow-2027-capex (403); Microsoft: neoteo.com, investinglive.com; AMD: jonpeddie.com AMD Q3; ODMs: fourweekmba.com; MS power: benzinga.com/node/62174172; GEV: utilitydive.com; GPU prices: usagepricing.com, uvik.net; Oracle: tikr.com; UBS/Jefferies/Fitch: search summaries; Rubin: trendforce.com/research/download/RP260921NC3; humanoid: mckinsey.com, jpstock-reports.pages.dev, humanoid.guide.
