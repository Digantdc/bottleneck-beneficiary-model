"""Render REPORT.html from report_data.json + report_template.html (+ market/country constants below)."""
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))

MARKET = {
    'tiles': [
        {'k': 'SMH (semis ETF)', 'v': '-16%', 'sub': '1 month; 25% below its high; still +37% YTD'},
        {'k': 'NVIDIA', 'v': '-24%', 'sub': '1 month; 29% below its high; 14x forward earnings'},
        {'k': 'Your lists 1, 2, 5', 'v': '-54%', 'sub': 'median name vs its 52-week high; 9 in 10 names are 30%+ off'},
        {'k': 'Memory leaders', 'v': '3-4x', 'sub': 'forward P/E (MU 4.1x, SK hynix 3.4x) = market prices the peak'},
    ],
    'lists': [  # Cockpit TradingView data, 10 Nov close: median of names in each live list
        ['1 Packaging & interconnect', 25, -26.1, -33.5, 29.9, -53.5, 92],
        ['2 Fabs, WFE & memory', 23, -26.7, -34.4, 43.4, -53.9, 91],
        ['3 Power & 800V', 36, -18.3, -24.5, 19.9, -50.3, 81],
        ['4 Compute & EDA', 12, -19.2, -22.4, 4.3, -41.8, 75],
        ['5 Datacenter, networking, neocloud', 27, -31.8, -37.1, 1.0, -57.6, 93],
        ['6 Materials & mining', 9, -12.1, -26.0, -27.8, -56.9, 89],
        ['7 Hyperscalers & AI software', 17, -17.9, -8.3, -5.0, -38.0, 53],
        ['8 Physical AI, quantum, space', 34, -9.5, -27.7, -35.7, -57.0, 91],
    ],
    'down': [
        'Memory cycle fear: JPMorgan says the market prices a memory downcycle from 1H27; DDR4 spot is -11% from its Sept peak; Goldman\'s AI-memory basket is -51% from its June peak.',
        'Financing strain: Oracle sold stock and $10B of notes at 7-8.65% coupons with free cash flow of -$24.7B over 12 months; Meta\'s capex now exceeds operating cash flow; CoreWeave\'s interest exceeds adjusted operating income.',
        'A data-centre scare on 4-5 Nov (Vertiv -29% in two days, GE Vernova -9% and -7.5%), linked in press to midterm-election and capex-slowdown worries.',
        'Growth-rate maths: UBS sees hyperscaler capex growth slowing to +25% in 2027 and +6% in 2028 - still a record level, but a slower slope.',
    ],
    'up': [
        'No hyperscaler has cut. 2027 guides point up: Amazon "meaningfully more", Alphabet "significantly" higher; TrendForce has nine cloud providers at >$1.5T in 2027 (+60%).',
        'GPU rental prices rose in October (Nebius H100 $3.85 -> $4.50/hr, B200 $7.15 -> $8.50) - the opposite of a glut.',
        'Suppliers are still sold out: memory into 2027-28, hard drives to 2028+, ASML says 2027 and 2028 supply falls short, Lam sees 2027 equipment spend above $200B.',
        'Part of 2027 capex growth is price, not units (AI server units +36%, revenue +90%) - the dollar guides are themselves a measure of the shortage.',
    ],
    'read': 'Prices say "peak"; the physical data says "still short in 2027". The 2026 memory trade started the same way - a shortage visible in '
            'calls before the stocks moved. So the best 2027 candidates combine three things: a shortage that gets worse in 2027, '
            'capacity that cannot arrive before 2028, and a share price that has not already priced the peak. With 9 in 10 names below '
            'their trend lines, this is a list-building phase; for an EMA-structure approach, the signal to watch is names reclaiming the 21/50-day EMAs first.',
}

COUNTRIES = [
    ['Netherlands', 'ASML, BESI', 'EUV lithography (sole source; 2027-28 supply short). Hybrid bonding (orders >2x 2025; stock 52% off high).', 'Binding (ASML)'],
    ['Germany', 'Siemens Energy, Infineon, Aixtron, Siltronic, SUSS MicroTec', 'Gas turbines + grid; power semis with multi-year capacity reservations; laser MOCVD (orders >2x); 300mm wafers.', 'Binding / tight'],
    ['Switzerland', 'ABB, VAT Group', 'Electrification orders +40%; vacuum valves (record orders).', 'Tight'],
    ['Denmark, Italy, France', 'NKT, Prysmian, Nexans, Schneider', 'HV cable (NKT new capacity only 2027; Prysmian beat 2028 targets early; Nexans backlog flat); rack electrical.', 'Tight'],
    ['Finland, UK', 'Wartsila, Rolls-Royce (mtu)', 'Gas engines and gensets sold for 2028-30 delivery.', 'Binding'],
    ['Israel', 'Tower, Camtek, Nova', 'Silicon-photonics foundry (capacity 3x by Q3-27); HBM/packaging inspection (Camtek 2027 >$800M).', 'Tight'],
    ['China', 'Innolight, Eoptolink, Shengyi, Sinoma (Taishan), Grace Fabric', 'Optical modules (Innolight Q3 profit +174%); CCL; one of three low-CTE cloth makers. Export-control and US-access risk.', 'Tight (access caveats)'],
    ['India', 'Hitachi Energy India, GE Vernova T&D India, CG Power, Polycab', 'Grid build-out (Hitachi Energy India backlog 3.5x revenue, but ~81x forward P/E). Beneficiaries, not data-centre pure plays.', 'Beneficiary'],
    ['Canada, Brazil, Australia', 'Celestica, Hammond Power, WEG, NextDC', 'Server EMS (2027 guide ~$40B); transformers (WEG ~20% of US orders DC-linked; Hammond backlog -3.8% q/q); DC shells 95% contracted.', 'Beneficiary'],
    ['Malaysia, Singapore', 'ViTrox, Frontken, YTL Power', 'Test/inspection and DC power; ViTrox +180% YTD (late); Inari weak. Singapore names not covered this round.', 'Mixed'],
    ['Middle East', '-', 'Sovereign buyers (Saudi, UAE), not listed suppliers. No pure plays found.', 'n/a'],
]

CATALYSTS = [
    ['Mid-Nov', 'Siemens Energy and Infineon FY results (Infineon to raise its FY27 AI-power target); Applied Materials FQ4', 'T5, T7, 800V'],
    ['~19 Nov', 'NVIDIA FQ3: Rubin timing (HBM4 yield), 800V/Kyber, CPO commentary', 'All'],
    ['27 Nov (verify)', 'China export-control suspension on gallium, germanium, rare earths reported to expire (some sources say 10 Nov)', 'T4, materials'],
    ['~10th monthly', 'Taiwan monthly sales: EMC, TUC, ITEQ, Unimicron, Kinsus, Nan Ya PCB, Taiwan Glass', 'T1 (fastest read)'],
    ['Early Dec', 'Marvell, Ciena, Credo: DSP and optics supply', 'T4'],
    ['Mid-Dec', 'Micron FQ1: does it say CY2028 is sold out?', 'T8'],
    ['Late Dec', 'TrendForce 1Q27 DRAM/NAND contract-price call', 'T8'],
    ['Mid/late Jan', 'TSMC 2027 capex; Meta first 2027 capex number; Murata/SEMCO quarter (MLCC orders-to-backlog)', 'T1, T2'],
    ['Feb', 'Nittobo Q3 (Oct-Dec); Lumentum/Coherent supply language', 'T1, T4'],
]


def main():
    data = json.load(open(os.path.join(HERE, 'report_data.json')))
    data.update({'market': MARKET, 'countries': COUNTRIES, 'catalysts': CATALYSTS})
    tpl = open(os.path.join(HERE, 'report_template.html'), encoding='utf-8').read()
    out = tpl.replace('__DATA__', json.dumps(data, ensure_ascii=False).replace('</', '<\\/'))
    open(os.path.join(HERE, 'REPORT.html'), 'w', encoding='utf-8').write(out)
    print('REPORT.html', len(out) // 1024, 'KB')


if __name__ == '__main__':
    main()
