# B27 L3 notes — optical + electrical interconnect + networking (2026-11-11)
Tags: [V] fetched+read, [S] search summary only, [U] memory/inference. 40 web calls used. No price feeds used. Prices/multiples: only what news pages said.
Not found: Q3 prints for Marvell (due ~early Dec), Ciena (early Dec), Credo FQ2 (Dec), Fujikura/Sumitomo/Furukawa Jul-Sep quarter (Japanese Q2, ~Nov 10-14), Innolight/Eoptolink Q3 numbers, any LightCounting update after April.

## 1. InP lasers / EML / CW (Lumentum, Coherent, AXT, substrates)
NOW
- Lumentum FQ1'27 (to 26-Sep-26, rel. ~4-Nov): rev $1,262.6M, +136.5% y/y, +25.5% q/q; non-GAAP GM 53.2%, op margin 42.3%, EPS $4.57; FQ2 guide $1.575-1.625B, EPS $5.90-6.20. CEO: pump lasers and OCS lead; "second major NPO/CPO win, backed by purchase commitments exceeding $5 billion"; OCS to be "multi-billion" a year [V investor.lumentum.com release, 2026-11]. Release has no explicit supply commentary; Greensboro NC fab ramping (qualification costs) [V].
- Prior call (Aug): pump lasers sold out; ultra-high-power laser volume for scale-up starts 2H CY27 for 2028 deployments; EML+CW demand growing through 2027 [S marketbeat/zacks 2026-08-11].
- Coherent FQ1'27 (to 30-Sep, rel. 2026-11-04): rev $2.37B +50%; DC&Comms $1.95B +79%; EPS $2.09; guide $2.55-2.75B; FY27 >60% growth; first $3B quarter by FY-end [V futurumgroup.com/?p=97623]. InP output doubled y/y one quarter early; 6-inch lines (Texas, Sweden) out-yield 3-inch; second PhotonLink anchor customer 5-yr deal ~$20B, revenue from early CY2028, built around a 400 mW laser; PhotonLink >$100M in Mar-27 qtr, >$250M/qtr before end CY27 [V]. Negative operating cash flow and debt-funded build (S, 247wallst).
- AXT Q3'26 (2026-10-29): rev $73.4M, InP $54.3M; InP backlog >$500M; demand > supply; capacity 2.75-3x YE25 by YE26, another 2x in 2027; ~$90M of Q4 revenue covered by existing China export permits; every InP shipment out of China needs a permit [S finviz/zacks].
- China export control: licence flow a trickle (~4,000 substrates cleared late May [S borecraft 2026-06-22]); 6-inch wafer price +250% to ~$5,000 [S startupfortune, single source, uncorroborated].
- Sumitomo Electric: InP substrate capacity to 3.1x FY24 by FY28 for JPY18B [S trendforce]. Sumitomo and JX hold dominant substrate share ex-China.
- NVIDIA put $2B each into Lumentum and Coherent (2026-03-02), multi-year non-exclusive, purchase commitments plus capacity rights; also $300M to Corning, small stakes in Scintil and Ayar Labs [V techtimes 2026-05-27].
- Prices: analysts expected double-digit 200G EML price rises in 2026, no second source [V techtimes]. EML lead times beyond 2027 for non-NVIDIA buyers [V techtimes].
THE DISPUTE (Key Q1)
- LightCounting (Apr-26): demand ~30% above supply, shortage resolves by end-2026 / easing mid-2026 [S]. Not refreshed; I found no later LightCounting view.
- Against it: Coherent doubled capacity but still guides sequential growth and sells out; Lumentum guides +$350M q/q; AXT says demand > supply at Q3; TrendForce (Aug-26) says imbalance beyond 2027 [R1 V6]; McKinsey: InP-EML shortfall ~17% running into 2H27 [S borecraft]; 800G modules 40-60% short through 2027, 1.6T 30-40% short through 2029 [V techtimes, via McKinsey]; Jefferies ~30% 1.6T module shortfall 2026 and 2027 [S cnyes].
- My read [U]: LightCounting's end-2026 easing is not visible in Q3 prints. Capacity (Coherent 2x/yr, AXT 2.75-3x) is growing fast but demand is growing as fast (CPO and scale-up add new laser demand in 2028 at the earliest). Yole's point: the binding item is moving from raw InP wafer to EML chip capacity -> CW laser -> SiPho yield/KGD test/coupling [V yolegroup search summary]. Substrates themselves may ease before lasers.
2027: binding for EML/CW lasers (conf 65%); substrate tight (China permits are the swing, conf 60%).
Capacity math: Coherent InP +100% 2026, ">2x again 2027" [S Substack]; AXT +~180% 2026, +100% 2027; demand: Ethernet+CPO transceivers $16.5B->$26B 2026 (+58%) [R1 S11]; 1.6T units ramping from small base. Supply growth >= demand growth in units is plausible by 2H27 for substrates, not for high-power CW (new 2H27 ramp).
Analogue score 4. Names: LITE, COHR (priced hard), AXTI, TSE:5802, TSE:5016, TPEX:3081, TWSE:2455.

## 2. 1.6T/3.2T DSP, TIA, drivers
- Nomura expert call 23-Sep: 1.6T DSP short 3-4M units 2026, >20M in 2027, lasting at least to 2H27 [S stockfeel, Chinese-language relay]. Another source: 2026 demand >20M vs ~16-17M shipped, relief 2H27 [S cnyes]. Constrained by TSMC 3nm [S].
- AAOI (Q3 call, Nov): 1.6T ramp delayed by DSP/TIA shortage; Q4 1.6T revenue $50-70M vs $70-80M earlier; Q4 guide $385-420M (was >$500M); target 500k 800G/1.6T units/mo YE26 (was 650k), >1M by YE27 [S zacks/parameter].
- Broadcom 400G/lane DSP production-ready 1H27; its OFC list of bottlenecks: laser capacity, wafers, PCB [S technews 2026-03-24]. One expert said Marvell DSP quality problems delayed some China modules [S cnyes, single source, unverified].
2027: tight (conf 55%). Score 3. Names: MRVL, AVGO, MTSI, SMTC. Gap in evidence: no first-party DSP supply statement.

## 3. Transceivers/EMS
- Fabrinet FQ1'27 (2026-11-02): rev $1.474B +51%; data centre $777M +78%; guide $1.6-1.65B; capacity target ~$10B/yr by Jan-27 from $5.8B; Thai Bldg 11 ops late FY28 [S marketbeat/zacks].
- Innolight H1'26 rev +182%, Eoptolink +100% (profit +91%, RMB7.5B) [S]. SCMP headline: China optical suppliers "extend sell-off" on slower-AI fears despite upbeat earnings (page 403, date unread). Innolight ~60% with Eoptolink of NVIDIA 800G [V techtimes]. FCC reportedly drafting limits on Chinese-made DC transceivers [S taiwannews] -> Taiwan/US module makers.
- Loose-to-tight: module assembly capacity is being added; module margin set by laser access. Verdict tight 2027 (conf 55%), score 2.

## 4. CPO / scale-up optics / fibre connectivity
- NVIDIA Spectrum-X Photonics in mass production per Taiwan press 25-Aug-26 (several Taiwan optical stocks limit-up) [S]. CPO penetration of AI modules ~0.5% in 2026 [S taiwannews]. Lumentum provides CPO lasers; Coherent SiPho; Foxconn integration; Sumitomo Electric fibre/connector; Corning, SENKO, TSMC partners [S nand-research]. Single-source risk cited: Lumentum EMLs and Corning fibre [S].
- Lumentum: second NPO/CPO win >$5B [V]. Coherent: ~$20B 5-yr, revenue CY28 [V]. So 2027 is the qualification/ramp year; volume 2028. Arista: scale-up trials 2027, production 2028, immaterial 2027 [S tikr]. => CPO is a 2028 constraint on lasers/FAU; in 2027 it takes laser capacity from pluggables (adds to laser binding).
- FAU/photonic assembly: Taiwan press (Sep-26): FAU, miniature guides and SiPho inspection equipment are short; Hiwin positioning platforms 9-month visibility, SiPho inspection orders "hundreds of systems" Q3, Chieftek ~30x last year's component volume [V remio/Economic Daily 2026-09-07]. Largan got FAU mass-production specs; volume ~mid-27 [S]. Suppliers named: Browave, LuxNet, 光聖, 上詮 (FAU into NVIDIA/Broadcom per press) [S]. No US Conec/MPO supply evidence found. Tower: SiPho ~$240M Q3 (≈$1B run-rate), capacity 3x by Q3-27, supports >$2.8B run-rate [S finviz]. Verdict: assembly/test equipment tight; not binding at wafer level (Tower expanding).
2027: tight (conf 50%), score 3 for FAU/test/SiPho tooling (Taiwan, under-followed).

## 5. Fibre
- Corning Q3'26 (2026-10-27): optical comms $2.38B +44%; Gen-AI products >100%; Enterprise +84%; Q4 core sales guide $5.2-5.3B [S 247wallst/finviz]. Meta up to $6B deal; NVIDIA $300M for 3 NC/TX plants [V techtimes]. Early-2026 ribbon fibre lead time >60 weeks; loose-tube backordered; BABA-compliant fibre sold out for 2026 [S hengtong, trade]. Fibre preform expansion 18-24 months; relief late 2027 at earliest [V techtimes]. Corning CEO said enough fibre in world (lightwave, page 403 — unread) [S]. Fujikura JPY300B to triple SWR/WTC output, but "no meaningful new capacity until 2028" [S]. Hollow-core: Microsoft scaling with Corning/Heraeus; standardisation unfinished [S].
- Verdict 2027: tight for high-fibre-count/ribbon/specialty (conf 55%), balanced for commodity SMF; score 3. Fujikura, Corning already re-rated; Furukawa/Sumitomo/Seikoh cheaper-looking [U].

## 6. Copper / AEC / scale-up cable
- Amphenol Q3'26: sales $10.23B +65%, orders $12.17B (book-to-bill 1.19), datacom +117%, ~3/4 AI [S]. Credo FQ1'27 rev ~$479M; FQ2 guide $525-535M; FY27 >85% growth; CEO said AEC growth slower than optics; 2 customers 61% [S]; stock fell ~20% 2-Sep. No copper-cable shortage found; Wing VC claim "most interconnect booked 2+ years" is a weak secondary source [S]. Copper stays dominant for in-rack through 2028 [S iconnect007]; Rubin Ultra/Feynman may move scale-up to optics [S trendforce].
- Verdict 2027: balanced (conf 60%); score 1. Copper is the loose side of the copper/optics tradeoff; optics pull is a mild negative for AEC vendors.

## 7. Switching, DCI, test
- Arista Q3'26 rev ~$3.66B +58.5%; FY26 ~$13.3B; 2027 guide +38-40% (~$18.5B); "industry-wide supply chain constraints and shortages", $11.4B supplier commitments, earlier lead times >52 weeks [S tikr/DCD]. Arista is a victim of component shortages, not the bottleneck.
- Ciena: backlog >$8.5B, supply is the limiter, component LTAs to 2029, balance not until FY28 [S zacks]; Nokia optical supply-constrained, Pennsylvania plant 10x [S]. Both stocks fell ~40% from Jun peak by mid-Jul after +400%/+141% year [V photoncap]; no later price data.
- Test: Viavi/Keysight/Unitest — SiPho and KGD test capacity needed; evidence thin.
Verdict switches balanced; DCI tight (supply of pump lasers/coherent optics).

## 8. Re-rated vs cheap [priced-in is from news only]
Re-rated: Fujikura (mkt cap ~JPY7.5-8T, +370% 1y, P/E ~47 in June [S stockanalysis/stockopedia]), Lumentum, Coherent, Ciena, Innolight/Eoptolink, Tower (+45% on print), Taiwan CPO names (limit-ups Aug).
Possibly under-followed: Seikoh Giken (TSE:6834; but late-Oct relative strength weak), Furukawa, Sumitomo Electric (conglomerate discount), AXT (permit-gated), Taiwan FAU/test chain (Browave, 上詮, 光聖, Hiwin, Unitest), InP epi (VPEC, Landmark), Hamamatsu/Santec (thin evidence). Cheapness not verified for any.
Late/risky: Coherent (debt-funded, margin 40%), AAOI (guide cut), Fabrinet (capacity doubling ends its moat), Credo (growth slowing).

## Verdict table
| segment | 2027 | conf | analogue |
| InP EML/CW lasers | binding | 65% | 4 |
| InP substrates | tight | 60% | 4 |
| 1.6T DSP/TIA | tight | 55% | 3 |
| FAU/SiPho assembly+test tooling | tight | 50% | 3 |
| high-fibre-count/ribbon fibre | tight | 55% | 3 |
| copper/AEC | balanced | 60% | 1 |
| switches | balanced | 60% | 1 |
Contradictions with R1: R1 had Corning/Fujikura/Credo as n/a — now tight/tight/balanced. R1's read "InP binding through 2027" holds; LightCounting's end-2026 easing is unconfirmed (stale April). New R1 gaps: DSP shortage, FAU/test tooling, SiPho foundry, Taiwan FAU names, China laser makers.

## Evidence ledger
V: investor.lumentum.com FQ1'27 release ("pump lasers and optical circuit switches... leading contributors" paraphrased); futurumgroup.com/?p=97623 (Coherent doubled InP output); techtimes.com/articles/317281/20260527 (NVIDIA $2B each; 800G 40-60% short); remio.ai/post/cpo-equipment-shortage... (Hiwin lead times, 2026-09-07); statementdog.com/news/17507 (Taiwan limit-ups 2026-08-26); photoncap.net/p/down-40-40... (Ciena -40%).
S: finviz AXT Q3 (2026-10-29); finviz AAOI Q3; marketbeat Fabrinet 2026-11-02; finviz Corning Q3 (2026-10-27); finviz/panabee Tower Q3 (2026-11-02); tikr Arista; fool.com Credo 2026-09-02; zacks Ciena; stockfeel/cnyes Nomura DSP; trendforce.com/news/?p=62169, ledinside TrendForce InP; yolegroup opinion; borecraft 2026-06-22; hengtong blogs; quartr Seikoh; stockanalysis Fujikura; newswitch.jp Sumitomo/Furukawa Aug.
Open: Q2 results of Sumitomo/Furukawa/Fujikura (Nov), Marvell/Ciena (Dec), Innolight Q3, NVIDIA 17-Nov, any LightCounting Q3 update, Lumentum call transcript on lead times/ASP, US Conec/MPO capacity.
