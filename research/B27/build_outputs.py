"""B27 outputs: TradingView import files (lists 1-8 updated + 2027_Next_Bottleneck) and report_data.json.
Judgment layer lives here (THEMES, NEW_LIST, LISTS). Inputs: live_lists_2026-11-11.json, candidates_final.csv,
tv_scan_*.json. Run: python3 build_outputs.py  (then python3 render_report.py)."""
import csv, json, os, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WL_DIR = os.path.normpath(os.path.join(HERE, '../../../watchlist'))
ASOF = '2026-11-11'

# ---------------------------------------------------------------- 2027 bottleneck ranking (judgment layer)
# state: binding|tight|balanced ; score = memory-2026 analogue 0-5 ; conf = confidence the state holds in 2027
THEMES = [
    dict(id='T1', name='Glass cloth, ABF substrates and copper foil (the board-materials stack)', short='Substrate materials',
         state='binding', when='Binding 1H27, tight 2H27', conf=70, score=5,
         relief='Nittobo Fukushima plant ships from Jul-2027; capacity 3.6x FY25 only by FY2029; Ibiden 2.5x by 2028',
         why='Every AI GPU, custom ASIC and server CPU sits on an ABF substrate, and high-end substrates need low-CTE '
             'T-glass cloth that essentially one company (Nittobo, ~90%) makes. Cloth is a tiny share of the bill of '
             'materials, so buyers pay whatever it takes; new capacity takes 18-36 months.',
         evidence=['Nittobo H1 FY3/27 (5 Nov): operating profit JPY16.2B, +71.5%; lines at full load; full-year guide raised twice to JPY34B [V]',
                   'Only three makers can produce low-CTE cloth: Nittobo, Taiwan Glass (certified 2026), Taishan (China); Chinese yields still poor [S]',
                   'Taiwan Glass chairman: shortage lasts to end-2027 [S]. ABF supply gap ~10% in 2H26 widening to ~20% in 2027 (Counterpoint) [S]',
                   'Samsung Electro-Mechanics: FC-BGA demand exceeds capacity by more than 50% [S]; Ibiden raised its FY operating-profit guide to JPY133B (+114%) [S]',
                   'HVLP copper foil: Mitsui Kinzoku raised prices 12%; only ~3 suppliers can run the post-treatment step [S]. High-end CCL: EMC Sep sales +169% y/y, four ~10% price hikes in 2026 [V/S]',
                   '2027 demand gets a second engine: server-CPU units +40% (TrendForce) and each CPU needs a large ABF substrate [V]'],
         risks='Nittobo said in Aug it plans no further price hikes, so pricing power sits with second sources; Chinese cloth makers could qualify; '
               'substrate makers are spending heavily (relief 2H27-2028); Taiwan second sources already ran hard (Nan Ya Plastics +617% in 1y, Kinsus +499%).',
         confirm='Taiwan CCL/substrate monthly sales stay above +50% y/y; ABF or cloth price/allocation news in 1Q27; Nittobo Q3 (Feb) keeps full load.',
         refute='A Chinese low-CTE cloth qualified at a tier-1 substrate maker; Unimicron/Ibiden utilisation dips; cloth lead times shorten.'),
    dict(id='T2', name='High-capacitance / high-voltage MLCCs for AI power and 800V racks', short='AI power MLCCs',
         state='binding', when='Binding 1H27, tight after', conf=65, score=4,
         relief='New SEMCO/Murata lines slipped from 4Q26 into 2027',
         why='AI power supplies and the 800V rack (NVIDIA Kyber, 2027) need large numbers of high-capacitance, high-voltage '
             'ceramic capacitors made by four companies. This is the one AI shortage that looks most like memory in early 2026: '
             'price hikes, stock-outs, long-term agreements, and capacity that slipped.',
         evidence=['Samsung Electro-Mechanics raised prices ~30% from 1 Aug; some parts quoted at ~40 weeks; SEMCO, Murata and Yageo out of certain high-cap stock (restock Nov-Jan) [V TrendForce]',
                   'Murata orders-to-backlog 1.27, above the 1.25 seen at the start of the 2018 MLCC shortage [S]',
                   'SEMCO holds ~KRW745B of 2027 long-term agreements; Q3 operating profit ~KRW691B, +165%, a record [S]',
                   '800V power racks ship from late 2026 (Delta, Lite-On), Kyber ramps 2027; Counterpoint flags high-voltage parts as the gating item [V]'],
         risks='MLCC shortages have reversed fast before (2018 boom, 2019 bust); most evidence is trade press; SEMCO already rose ~4x in a year before halving.',
         confirm='Murata orders-to-backlog above 1.2 again in its Jan quarter; another SEMCO/Yageo price rise; distributor lead times stay above 20 weeks.',
         refute='Lead times shorten; Yageo cuts prices; orders-to-backlog falls below 1.0.'),
    dict(id='T3', name='Server CPUs for agentic AI inference', short='Server CPUs',
         state='binding', when='Binding for Intel buyers, tight overall', conf=65, score=3,
         relief='Intel adds substrate and Intel 3 capacity "later in FY27"; Diamond Rapids ramps 2027',
         why='Agentic AI runs a lot of ordinary CPU work around each GPU. The CPU-to-GPU ratio is moving from about 1:8 '
             'toward 1:2, so CPU demand jumps on top of the GPU build-out, and Intel cannot supply it.',
         evidence=['Intel Q3: data-centre revenue $7.32B, +78%; supply constrained through FY27 into FY28 [V]',
                   'TrendForce (22 Oct): server CPU units +40% in 2027; CPU:GPU ratio 1:8 moving to 1:2 or 1:1; Arm to ~30% share [V]',
                   'AMD Q3: server CPU sales more than doubled; wafers, substrates, packaging and memory secured for 2027 [S]',
                   'SemiAnalysis (Apr): CPUs "completely sold out" [V]. Six expert sources now name CPUs as a 2027 constraint (second only to memory)'],
         risks='Intel execution; AMD inventory +35% q/q; the constraint feeds back into ABF substrates (theme 1).',
         confirm='Intel and AMD keep "supply-constrained" language on Jan calls; server ASPs rise.',
         refute='Intel says supply caught up; CPU lead times fall.'),
    dict(id='T4', name='InP lasers, InP substrates and the photonics assembly chain', short='Optical lasers',
         state='binding', when='Binding 2027', conf=65, score=4,
         relief='Coherent doubles InP again in 2027; AXT +2x in 2027; second-source lasers for NVIDIA mostly 2028',
         why='Every 800G/1.6T optical link needs indium-phosphide lasers, and only a few fabs make them. Capacity is doubling '
             'each year, but 1.6T and co-packaged optics add demand just as fast.',
         evidence=['Lumentum FQ1 (Nov): revenue $1.26B, +136%; next quarter guided to $1.575-1.625B; second co-packaged-optics win backed by >$5B purchase commitments [V]',
                   'Coherent doubled InP output one quarter early and still guides to a $3B quarter by FY-end [V]',
                   'AXT: InP backlog >$500M, demand > supply; every InP shipment out of China needs a permit [S]',
                   'McKinsey: EML shortfall ~17% into 2H27; 1.6T modules 30-40% short through 2029 [V via techtimes]. Nomura: 1.6T DSPs short by >20M units in 2027 [S]',
                   'LightCounting (Apr) expected easing by end-2026; no Q3 print shows it [S]'],
         risks='China export permits on InP; Coherent is building with debt; co-packaged optics volume only arrives in 2028; leaders are well known.',
         confirm='Lumentum/Coherent still "sold out" on Feb calls; EML prices up; AXT permit-covered revenue rises.',
         refute='Lead times fall; LightCounting-style easing shows up in prices; NVIDIA stops prepaying.'),
    dict(id='T5', name='Capacity to add capacity: EUV, cleanrooms, test, 300mm wafers', short='Fab build-out gear',
         state='binding', when='EUV/cleanroom binding 2027; 300mm wafers tight 2027, binding 2028', conf=65, score=3,
         relief='ASML +30% capacity already planned; greenfield cleanroom ~2 years; new 300mm wafer capacity needs a ~40-50% price rise first',
         why='Memory makers cannot add bits before 2028 because the tools and cleanroom shells to hold them are short. '
             'Whoever sells the shovels for the 2027-28 fab wave gets paid regardless of memory prices.',
         evidence=['ASML (14 Oct): planned supply for 2027 AND 2028 will not fully meet demand; customers ask for 2029-30 slots [S]',
                   'Lam (21 Oct): preliminary 2027 wafer-fab-equipment spend >$200B, led by DRAM; "clean-room availability and supply constraints" limit 2027; 10 new tier-1 fabs [V]',
                   'Advantest raised its FY operating-profit guide to JPY967B; tester demand still exceeds supply [S]',
                   '300mm wafers: Shin-Etsu has started price rises; UBS sees 12-inch utilisation 84% (2026) -> 99% (2028); GlobalWafers says 12-inch is full [S]'],
         risks='Shipments slip into 2028 (timing, not demand); memory capex cut if prices roll; export rules (KLA, Lam into China).',
         confirm='ASML/TEL Jan orders up; Taiwan cleanroom contractors report record backlog; wafer contract prices rise in 1H27.',
         refute='Memory makers trim 2027 capex; tool push-outs.'),
    dict(id='T6', name='Nearline hard drives (and their components)', short='Nearline HDD',
         state='binding', when='Binding 2027', conf=70, score=4,
         relief='Mozaic 5 / HAMR volume only late 2027; platter, head and glass-substrate adds land 2027-28',
         why='Hard drives still hold most cloud data. Both makers have sold most of their output under multi-year contracts '
             'and price per terabyte is rising - but the stocks already re-rated and then fell with memory.',
         evidence=['Seagate FQ1 (29 Oct): revenue $4.2B; nearline mostly allocated under long-term agreements through CY2028, some to 2030 [S]',
                   'Western Digital FQ1 (22 Oct): revenue $4.38B (+55%), price per TB +28%; agreements discussed to 2029-31 [S]',
                   'Component capacity: Resonac platters +31% from 2027; Hoya and TDK expanding; nearline lead times >52 weeks [S]'],
         risks='Trades like memory (fell 50-60% from highs); NAND could loosen in 2H27 and pull some capacity work back to SSD.',
         confirm='Exabyte shipments >+25% y/y; price per TB keeps rising.', refute='Exabytes flat; eSSD price cuts.'),
    dict(id='T7', name='Heavy power gear: turbines, engines, large transformers', short='Power heavy gear',
         state='binding', when='Binding to 2028-30', conf=75, score=3,
         relief='GEV output 20 GW/yr -> 24 (2028) -> 30 (2030); new US transformer plants 2027-28 add low single digits %',
         why='New gigawatts cannot arrive before 2029 from large turbines, and engines are now sold into 2029 too. '
             'But this is well known, priced, and order growth is slowing - it is your 2028 list, not the next surprise.',
         evidence=['GE Vernova Q3: gas backlog + slot reservations 122 GW (64 GW firm); 5 GW shipped in the quarter = ~6 years of queue [V]; but reservations fell 63 -> 58 GW',
                   'Caterpillar: record $20.5B quarter, backlog ~$78B, taking engine orders into 2029 and turbines into 2030 [S]; Wartsila: engine lead times still increasing [S]',
                   'Large transformers: lead times >160 weeks; Goldman: US capacity +2-4% vs demand +9-12% in 2027-28 [S]; HD Hyundai Electric Q3 orders -19% y/y [S]'],
         risks='Slot reservations are not firm orders; Korean transformer makers missed Q3; the Nov 4-5 data-centre sell-off hit this group hardest.',
         confirm='GEV >=130 GW at year-end; transformer price index still >+10% y/y.', refute='Two flat backlog prints; lead times under 100 weeks.'),
    dict(id='T8', name='Memory (HBM, DRAM, NAND) - still short, but priced as a peak', short='Memory (late)',
         state='binding', when='Physically binding 2027; equities price a 1H27 roll', conf=75, score=3,
         relief='Micron Idaho wafers mid-CY27, new DRAM fabs mostly 2028; NAND loosens 2H27 (TrendForce)',
         why='The 2026 trade. Supply is still sold out, but the market already prices the peak: memory leaders trade at '
             '3-4x forward earnings and are 40-60% below their highs. This is now a cycle-timing trade, not the next bottleneck.',
         evidence=['SK hynix Q3: operating profit KRW83.3T at an 80% margin; long-term agreements cover more than half of 2027-28 output [S]',
                   'Samsung: 2027 HBM sold out; CFO says 2027 demand will "far exceed supply" [S]',
                   'But DDR4 spot -11% from its Sept peak; JPMorgan: market prices a downcycle from 1H27; Goldman AI-memory basket -51% from its June peak [V]'],
         risks='Contract prices turn; HBM de-specification chatter (FormFactor); Phison inventory at 274 days = pre-buying.',
         confirm='DRAM contract prices up again in 1Q27; Micron (Dec) talks about CY2028 sold out.', refute='Two quarters of flat/down contract prices.'),
]

MANUAL = {  # shortlist rows not produced by a lane
    'SZSE:002080': {'company': 'Sinoma Science & Technology (Taishan Fiberglass)', 'country': 'China', 'bottleneck_2027': 'tight',
                    'analogue': '3', 'tag': 'U', 'why_now': 'Parent of Taishan Fiberglass, one of only three makers able to produce low-CTE glass cloth '
                    '(Nittobo, Taiwan Glass, Taishan) [S, L2]; parent link is my inference [U]. The Chinese second source if yields improve.',
                    'latest_print': 'Not researched this round; verify before relying.'},
}

NOT_BOTTLENECKS = [
    ('Copper cables, AECs, Ethernet switches', 'Balanced. Credo growth slowing (stock -20% after its Sept print); Arista is short of parts, so it consumes the shortage rather than owning it.'),
    ('Hybrid-bonding and TC-bonder tools', 'Balanced. Orders are lumpy and there are several vendors (BESI, Hanmi, ASMPT, AMAT); Hanmi Q3 sales -28% q/q.'),
    ('CoWoS packaging itself', 'Tight but narrowing: TSMC ~130k wafers/month end-2026 -> ~200k in 2027 (+50%) vs NVIDIA units +40%. The cloth and substrate under it bind harder.'),
    ('Glass-core substrates', 'A 2028+ story: Absolics slipped to 2027, SEMCO JV 2H27, LG Innotek 2028.'),
    ('Liquid cooling', 'Tight in 2026, easing in 2027 as Vertiv, Eaton, nVent and Schneider add capacity.'),
    ('Battery storage, SMRs, HALEU', 'Execution-limited (Fluence) or 2030+ (nuclear). No 2027 earnings impact.'),
    ('Humanoid robot parts', 'No shortage in supplier prints: Harmonic Drive H1 sales +4.8%, THK operating income -9.3%.'),
    ('China power and cooling', 'Not scarce: TBEA Q3 profit -57%, Envicool H1 profit -14%, Naura Q3 revenue +1.3%.'),
]

EXPERT_TALLY = [('Memory (DRAM/HBM)', 9), ('Server CPUs', 6), ('Leading-edge logic, CoWoS, HBM4 yield', 5), ('Power / grid', 5),
                ('Financing (as a risk)', 4), ('Optical lasers', 3), ('Specialty materials (T-glass, foil)', 2),
                ('Gas turbines', 2), ('Transformers', 1), ('MLCCs', 0)]

# ---------------------------------------------------------------- new focus list
NEW_LIST = ('2027_Next_Bottleneck', [
    ('1 GLASS CLOTH & SUBSTRATE MATERIALS - BINDING', ['TSE:3110', 'TWSE:1802', 'TPEX:1815', 'SZSE:002080', 'TSE:2802', 'TSE:5706', 'TPEX:8358']),
    ('2 ABF SUBSTRATES & HIGH-END CCL', ['TSE:4062', 'TWSE:3037', 'TWSE:3189', 'TWSE:8046', 'TWSE:2383', 'TPEX:6274', 'TWSE:6213']),
    ('3 AI POWER MLCC - BINDING 1H27', ['TSE:6981', 'KRX:009150', 'TSE:6976', 'TWSE:2327']),
    ('4 SERVER CPU - BINDING', ['NASDAQ:AMD', 'NASDAQ:INTC', 'NASDAQ:ARM']),
    ('5 INP LASERS & PHOTONICS - BINDING', ['NASDAQ:LITE', 'NYSE:COHR', 'NASDAQ:AXTI', 'TSE:5802', 'TSE:5016', 'TPEX:3081', 'NASDAQ:TSEM']),
    ('6 CAPACITY TO ADD CAPACITY', ['NASDAQ:ASML', 'TSE:6857', 'TSE:6920', 'TWSE:2404', 'TWSE:6139', 'TSE:3436', 'TPEX:6488']),
    ('7 NEARLINE HDD - LTAS TO 2028', ['NASDAQ:STX', 'NASDAQ:WDC', 'TSE:6762']),
    ('WATCH - BINDING BUT PRICED AS PEAK', ['KRX:000660', 'NASDAQ:MU', 'NYSE:GEV', 'KRX:267260']),
])
SYM_THEME = {'NYSE:GEV': 'T7', 'KRX:267260': 'T7'}  # watch-section names that belong to the power theme
THEME_OF_SECTION = {'1': 'T1', '2': 'T1', '3': 'T2', '4': 'T3', '5': 'T4', '6': 'T5', '7': 'T6', 'W': 'T8'}

# ---------------------------------------------------------------- updated lists 1-8 (every live symbol must survive)
LISTS = {
    '1_Daily_Packaging_Interconnect': [
        ('SUBSTRATE MATERIALS - BINDING 2027', ['TSE:3110', 'TWSE:1802', 'TPEX:1815', 'TSE:2802', 'TSE:5706', 'TPEX:8358', 'TSE:4182']),
        ('ABF SUBSTRATES & AI PCB', ['TSE:4062', 'TWSE:3037', 'TWSE:3189', 'TWSE:8046', 'KRX:353200', 'NASDAQ:TTMI', 'TWSE:2368', 'KRX:007660', 'TWSE:2383', 'TPEX:6274']),
        ('OSAT & PACKAGE TEST', ['NYSE:ASX', 'NASDAQ:AMKR', 'NASDAQ:FORM', 'NASDAQ:COHU', 'NASDAQ:AEHR', 'TPEX:6510']),
        ('INSPECTION & METROLOGY', ['NYSE:ONTO', 'NASDAQ:NVMI', 'NASDAQ:CAMT']),
        ('BONDING TOOLS - BALANCED', ['NASDAQ:KLIC', 'EURONEXT:BESI', 'NASDAQ:VECO']),
        ('INP LASERS & PHOTONICS - BINDING 2027', ['NASDAQ:LITE', 'NYSE:COHR', 'NASDAQ:AAOI', 'NASDAQ:AXTI', 'TSE:5802', 'TPEX:3081', 'TWSE:2455', 'NASDAQ:POET']),
        ('OPTICAL MODULES FIBER & DCI', ['NYSE:FN', 'NYSE:GLW', 'TSE:5803', 'NYSE:CIEN', 'NASDAQ:MTSI']),
        ('COPPER & AEC - BALANCED', ['NASDAQ:ALAB', 'NASDAQ:CRDO', 'NASDAQ:MXL']),
        ('FAB MATERIALS', ['NASDAQ:MKSI', 'NASDAQ:ENTG']),
        ('REVIEW - WEAK 2027 LINK', ['NASDAQ:IPGP']),
    ],
    '2_2027_Fabs_WFE_Memory': [
        ('EUV & LITHO - BINDING', ['NASDAQ:ASML', 'TSE:6920']),
        ('ETCH DEPO & WFE', ['NASDAQ:AMAT', 'NASDAQ:LRCX', 'TSE:8035', 'NASDAQ:ACMR', 'NASDAQ:ATOM']),
        ('SUBSYSTEMS', ['NASDAQ:ICHR', 'NASDAQ:UCTT']),
        ('CLEANROOM & FAB BUILD - TIGHT', ['TWSE:2404', 'TWSE:6139', 'TPEX:5536']),
        ('TEST & METROLOGY', ['NASDAQ:KLAC', 'TSE:6857', 'NASDAQ:TER', 'NASDAQ:AEHR', 'TSE:6146']),
        ('300MM WAFERS - 2028 NEXT', ['TSE:4063', 'TSE:3436', 'TPEX:6488', 'XETR:WAF']),
        ('FOUNDRIES & IDM', ['NYSE:TSM', 'NASDAQ:INTC', 'NASDAQ:GFS', 'NASDAQ:TSEM', 'NYSE:UMC']),
        ('MEMORY - BINDING BUT PRICED AS PEAK', ['NASDAQ:SKHY', 'KRX:000660', 'KRX:005930', 'NASDAQ:MU', 'NASDAQ:SNDK', 'TSE:285A', 'TWSE:2408']),
        ('NEARLINE HDD & PARTS - LTAS TO 2028', ['NASDAQ:STX', 'NASDAQ:WDC', 'TSE:6762', 'TSE:7741', 'TSE:4004']),
        ('CONTROLLERS & EMERGING MEMORY', ['NASDAQ:SIMO', 'TPEX:8299', 'NASDAQ:NVEC', 'NASDAQ:GSIT', 'NASDAQ:MRAM']),
    ],
    '3_2028_Power_800V': [
        ('POWER PASSIVES MLCC - BINDING 1H27', ['TSE:6981', 'KRX:009150', 'TSE:6976', 'TWSE:2327']),
        ('800V DC POWER SHELVES & SEMIS', ['TWSE:2308', 'TWSE:2301', 'XETR:IFX', 'OTC:IFNNY', 'NASDAQ:VICR', 'NASDAQ:MPWR', 'NASDAQ:NVTS', 'NASDAQ:ON',
                                          'NASDAQ:POWI', 'NYSE:STM', 'NYSE:WOLF', 'NASDAQ:AOSL', 'NASDAQ:ADI', 'NASDAQ:TXN', 'EURONEXT:SOI']),
        ('GAS TURBINES & ENGINES - BINDING TO 2029', ['NYSE:GEV', 'XETR:ENR', 'TSE:7011', 'NYSE:CAT', 'OMXHEX:WRT1V', 'LSE:RR.', 'NASDAQ:PSIX', 'NYSE:BE']),
        ('TRANSFORMERS & SWITCHGEAR - BINDING TO 2028', ['KRX:010120', 'KRX:267260', 'KRX:298040', 'TWSE:1519', 'TWSE:1503', 'NSE:POWERINDIA',
                                                         'NASDAQ:POWL', 'NYSE:ETN', 'NYSE:NVT', 'NYSE:CLF']),
        ('HV CABLE', ['MIL:PRY', 'OMXCOP:NKT']),
        ('GRID BUILDERS & EPC', ['NYSE:PWR', 'NASDAQ:STRL', 'NYSE:FPS', 'NYSE:PUMP']),
        ('IPPS NUCLEAR & GAS', ['NASDAQ:CEG', 'NYSE:VST', 'NYSE:EQT', 'NYSE:OKLO', 'NYSE:SMR', 'TSX:CCO', 'AMEX:UUUU', 'MYX:YTLPOWR']),
        ('COOLING & THERMAL - EASING 2027', ['NYSE:VRT', 'NYSE:MOD']),
        ('ENERGY STORAGE', ['NASDAQ:EOSE']),
        ('REVIEW - WEAK 2027-28 LINK', ['NASDAQ:ENPH', 'AMEX:HYLN', 'NASDAQ:FCEL', 'NYSE:TE', 'NASDAQ:NXT', 'NASDAQ:CLSK']),
    ],
    '4_Compute_Designers_EDA': [
        ('GPU & ACCELERATORS', ['NASDAQ:NVDA', 'NASDAQ:AMD', 'NASDAQ:AVGO', 'NASDAQ:MRVL']),
        ('SERVER CPU - BINDING 2027', ['NASDAQ:INTC', 'NASDAQ:ARM']),
        ('ASIC DESIGN SERVICES', ['TWSE:3443', 'TWSE:3661', 'TWSE:2454']),
        ('OTHER DESIGNERS', ['NYSE:AMBQ', 'NASDAQ:QCOM', 'NASDAQ:HIMX', 'OMXSTO:SIVE']),
        ('IP & LICENSING', ['NASDAQ:RMBS', 'NASDAQ:ADEA']),
        ('EDA - NOT A CONSTRAINT', ['NASDAQ:CDNS', 'NASDAQ:SNPS']),
    ],
    '5_Daily_Datacenter_Networking_Neocloud': [
        ('NETWORKING SYSTEMS', ['NYSE:ANET', 'NYSE:NOK', 'NASDAQ:CSCO', 'TWSE:2345']),
        ('CONNECTORS & CABLES', ['NYSE:APH', 'TWSE:3665']),
        ('SERVER ODM & INTEGRATORS', ['NASDAQ:SMCI', 'NYSE:DELL', 'NYSE:HPE', 'NASDAQ:FLEX', 'NYSE:CLS', 'TWSE:6669', 'TWSE:3231', 'TWSE:2382',
                                     'TWSE:2317', 'NASDAQ:OSS']),
        ('NEOCLOUD & GPU CAPACITY', ['NASDAQ:CRWV', 'NASDAQ:NBIS', 'NASDAQ:IREN', 'NASDAQ:WYFI', 'NASDAQ:CORZ', 'NASDAQ:RXT']),
        ('MINERS PIVOTING TO AI DC', ['NASDAQ:CLSK', 'NASDAQ:BTDR', 'NASDAQ:MARA', 'NASDAQ:RIOT', 'NASDAQ:CIFR', 'TSX:HIVE', 'NYSE:BW', 'NASDAQ:HUT',
                                     'NASDAQ:WULF', 'LSX:A2PMY9']),
        ('DC SHELLS & REITS', ['ASX:NXT']),
        ('SMALL CLOUD & OTHER', ['NYSE:DOCN', 'NASDAQ:ASST', 'NASDAQ:BRUN', 'NASDAQ:HLIT']),
    ],
    '6_Weekly_Upstream_Materials_Mining': [
        ('INP & INDIUM - OPTICS INPUT', ['NASDAQ:AXTI', 'TSE:5016']),
        ('GLASS FIBER & CLOTH', ['SZSE:002080', 'SSE:603256']),
        ('ELECTRICAL STEEL GOES', ['NYSE:CLF']),
        ('RARE EARTHS & CRITICAL MINERALS', ['NYSE:MP', 'NASDAQ:USAR', 'NASDAQ:TMC', 'ASX:LYC', 'OTC:LYSCF', 'TSXV:FAN', 'NASDAQ:IPX']),
        ('INDUSTRIAL METALS', ['NYSE:FCX', 'NYSE:AA']),
        ('BATTERY & LITHIUM', ['NYSE:ALB']),
    ],
    '7_Weekly_Hyperscalers_AI_Software': [
        ('CAPEX PAYERS - DEMAND GAUGE', ['NASDAQ:MSFT', 'NASDAQ:GOOGL', 'NASDAQ:AMZN', 'NASDAQ:META', 'NYSE:ORCL']),
        ('HYPERSCALE & AI CLOUD', ['NYSE:IBM', 'OTC:TCEHY']),
        ('AI-NATIVE SOFTWARE', ['NYSE:RDDT', 'NASDAQ:PLTR', 'NYSE:NOW', 'NASDAQ:DDOG', 'NYSE:CRM', 'NASDAQ:CRWD', 'NASDAQ:TEAM', 'NYSE:ZETA',
                               'NYSE:SNOW', 'NASDAQ:NTNX']),
        ('AI SERVICES & SMALLCAP', ['NASDAQ:INOD', 'NASDAQ:PENG', 'NASDAQ:MITK']),
        ('REVIEW - MISFILED TEST EQUIPMENT ALSO ON LIST 2', ['NASDAQ:TER']),
    ],
    '8_Weekly_Frontier_PhysicalAI_Quantum': None,  # keep live sections; append one section below
}
LIST8_APPEND = ('HUMANOID COMPONENTS - WATCH NOT SCARCE YET', ['TSE:6324', 'TSE:6268', 'TSE:6481', 'SSE:688017', 'SZSE:002050', 'TWSE:2049'])


def live_sections(syms):
    out, cur = [], None
    for s in syms:
        if s.startswith('###'):
            cur = (s[3:], [])
            out.append(cur)
        else:
            cur[1].append(s)
    return out


def flat(sections):
    return [s for _, ss in sections for s in ss]


def to_tv(sections):
    parts = []
    for name, syms in sections:
        parts.append('###' + name)
        parts.extend(syms)
    return ','.join(parts)


def main():
    live = json.load(open(os.path.join(HERE, 'live_lists_2026-11-11.json')))
    LISTS['8_Weekly_Frontier_PhysicalAI_Quantum'] = live_sections(live['8_Weekly_Frontier_PhysicalAI_Quantum']) + [LIST8_APPEND]
    all_new = {name: secs for name, secs in LISTS.items()}
    all_new[NEW_LIST[0]] = NEW_LIST[1]
    # QA: nothing from a live list is dropped; no duplicate inside one list
    diffs = {}
    for name, secs in LISTS.items():
        new_syms = flat(secs)
        assert len(new_syms) == len(set(new_syms)), f'duplicate inside {name}'
        old = [s for s in live[name] if not s.startswith('###')]
        lost = [s for s in old if s not in new_syms]
        assert not lost, f'{name} would drop {lost}'
        review = [s for n, ss in secs if n.startswith('REVIEW') for s in ss]
        diffs[name] = {'before': len(old), 'after': len(new_syms), 'added': [s for s in new_syms if s not in old], 'review': review}
    os.makedirs(WL_DIR, exist_ok=True)
    files = []
    for name, secs in all_new.items():
        p = os.path.join(WL_DIR, f'{name}.txt')
        open(p, 'w').write(to_tv(secs) + '\n')
        files.append(p)
    with zipfile.ZipFile(os.path.join(WL_DIR, f'AI_bottleneck_watchlists_{ASOF}.zip'), 'w', zipfile.ZIP_DEFLATED) as z:
        for p in files:
            z.write(p, os.path.basename(p))
    # data for the report
    cand = {r['tv_symbol']: r for r in csv.DictReader(open(os.path.join(HERE, 'candidates_final.csv'), encoding='utf-8'))}
    tv = {}
    for f in ('tv_scan_2026-11-11.json', 'tv_scan2.json'):
        v = json.load(open(os.path.join(HERE, f)))
        for d in (v['data'] if isinstance(v, dict) else v):
            tv[d[0]] = d
    def row(sym, theme):
        c, t = cand.get(sym, {}), tv.get(sym)
        if sym in MANUAL:
            c = dict(c, **MANUAL[sym])
        num = lambda x: (round(float(x), 1) if x not in (None, '') else None)
        return {'sym': sym, 'name': (c.get('company') or (t[1] if t else sym))[:40], 'country': c.get('country', ''), 'theme': theme,
                'state': c.get('bottleneck_2027', ''), 'score': num(c.get('analogue')), 'why': (c.get('why_now') or '')[:220],
                'print': (c.get('latest_print') or '')[:160], 'tag': c.get('tag', ''), 'url': c.get('evidence_url', ''),
                'r1m': num(t[3]) if t else None, 'ytd': num(t[5]) if t else None, 'r1y': num(t[6]) if t else None,
                'hi': num((t[2] / t[7] - 1) * 100) if t and t[2] and t[7] else None, 'fpe': num(c.get('fwd_pe')),
                'mcap': num(c.get('mcap_usd_b')), 'lists': c.get('on_lists', ''), 'new': c.get('new_vs_R1', '')}
    short = []
    for sec, syms in NEW_LIST[1]:
        th = THEME_OF_SECTION[sec[0]]
        short += [row(s, SYM_THEME.get(s, th)) for s in syms]
    data = {'asof': ASOF, 'themes': THEMES, 'not': NOT_BOTTLENECKS, 'tally': EXPERT_TALLY, 'short': short,
            'diffs': diffs, 'new_list': {'name': NEW_LIST[0], 'sections': NEW_LIST[1]},
            'names': {s: (cand.get(s, {}).get('company') or (tv[s][1] if s in tv else s))[:34] for s in set(sum((flat(v) for v in all_new.values()), []))}}
    json.dump(data, open(os.path.join(HERE, 'report_data.json'), 'w'), indent=0)
    for name, d in diffs.items():
        print(f"{name}: {d['before']} -> {d['after']} (+{len(d['added'])}, review {len(d['review'])})")
    print(NEW_LIST[0], len(flat(NEW_LIST[1])))
    missing = [s for s in data['names'] if s not in tv]
    print('symbols not in TV scans (validate):', missing)


if __name__ == '__main__':
    main()
