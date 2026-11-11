"""B27: merge lane candidate CSVs + live lists 1-8, map TradingView symbols to Cockpit keys, attach
TradingView-sourced price performance (rotation.json) and valuation (fundamentals.json).
Usage: python3 enrich.py  -> writes merged_candidates.csv and prints unmatched symbols."""
import csv, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
COCKPIT = os.path.normpath(os.path.join(HERE, '../../../sp500-dashboard/web/data'))

SUFFIX = {'TSE': ['.T'], 'TWSE': ['.TW', '.TWO'], 'TPEX': ['.TWO', '.TW'], 'KRX': ['.KS', '.KQ'],
          'KOSDAQ': ['.KQ', '.KS'], 'SSE': ['.SS'], 'SZSE': ['.SZ'], 'NSE': ['.NS'], 'BSE': ['.BO', '.NS'],
          'SGX': ['.SI'], 'TSX': ['.TO'], 'TSXV': ['.V'], 'LSE': ['.L'], 'ASX': ['.AX'], 'XETR': ['.DE'],
          'FWB': ['.DE'], 'EURONEXT': ['.AS', '.PA', '.BR', '.LS'], 'MIL': ['.MI'], 'SIX': ['.SW'],
          'OMXSTO': ['.ST'], 'OMXHEX': ['.HE'], 'OMXCOP': ['.CO'], 'BME': ['.MC'], 'OSL': ['.OL'],
          'GPW': ['.WA'], 'MYX': ['.KL'], 'SET': ['.BK'], 'TASE': ['.TA']}
US = {'NASDAQ', 'NYSE', 'AMEX', 'NYSEARCA', 'OTC', 'CBOE', 'BATS'}


def load():
    rot = json.load(open(os.path.join(COCKPIT, 'rotation.json')))
    rot = {r['symbol']: r for r in rot['rows']}
    fun = json.load(open(os.path.join(COCKPIT, 'fundamentals.json')))
    fun = fun['rows'] if isinstance(fun['rows'], dict) else {r['symbol']: r for r in fun['rows']}
    return rot, fun


ALIAS = {  # lane spellings -> TradingView symbol
    'NSE:HITACHIENER': 'NSE:POWERINDIA', 'EURONEXT:PRY': 'MIL:PRY', 'EURONEXT:PRY? (MIL:PRY)': 'MIL:PRY',
    'CSE? (OMXSTO:MTRS)': 'OMXSTO:MTRS', 'SIX:ALFA? (OMXSTO:ALFA)': 'OMXSTO:ALFA',
    'BMV? / BVMF:WEGE3': 'BMFBOVESPA:WEGE3', 'TSX:HPS.A': 'TSX:HPS.A',
    'KOSDAQ:058470': 'KRX:058470', 'KOSDAQ:095340': 'KRX:095340', 'KOSDAQ:101490': 'KRX:101490',
    'TWSE:6488': 'TPEX:6488', 'TWSE:5536': 'TPEX:5536', 'TWSE:1815': 'TPEX:1815', 'TWSE:6274': 'TPEX:6274',
    'TPEX:6830': 'TWSE:6830', 'NASDAQ:FN': 'NYSE:FN', 'NYSE:FLNC': 'NASDAQ:FLNC', 'NYSE:CEG': 'NASDAQ:CEG',
    'NASDAQ:LEU': 'NYSE:LEU', 'NASDAQ:COHR': 'NYSE:COHR', 'MYX:FRONTKEN': 'MYX:FRONTKN', '5802.T': 'TSE:5802'}


def canon(tv):
    tv = (tv or '').strip()
    return ALIAS.get(tv, tv).upper().rstrip('?').strip()


def keys_for(tv):
    tv = canon(tv)
    if ':' not in tv:
        return [tv]
    ex, t = tv.split(':', 1)
    if ex in US:
        return [t.replace('.', '-'), t]
    if ex == 'HKEX':
        return [t.zfill(4) + '.HK']
    return [t + s for s in SUFFIX.get(ex, [])]


def main():
    rot, fun = load()
    rows = []
    for f in sorted(glob.glob(os.path.join(HERE, 'L*_candidates.csv'))):
        lane = os.path.basename(f).split('_')[0]
        for r in csv.DictReader(open(f, encoding='utf-8')):
            r['lane'] = lane
            rows.append(r)
    lists = json.load(open(os.path.join(HERE, 'live_lists_2026-11-11.json')))
    onlist = {}
    for name, syms in lists.items():
        for s in syms:
            if not s.startswith('###'):
                onlist.setdefault(s.upper(), []).append(name.split('_')[0])
    out, miss = [], []
    for r in rows:
        tv = canon(r.get('tv_symbol'))
        r['tv_symbol'] = tv
        key = next((k for k in keys_for(tv) if k in rot or k in fun), None)
        ro, fu = rot.get(key, {}), fun.get(key, {})
        r.update({'cockpit_key': key or '', 'on_lists': '|'.join(onlist.get(tv.upper().rstrip('?'), [])),
                  'mcap_usd_b': round(ro['mcap'] / 1e9, 1) if ro.get('mcap') else '',
                  'r_1y': ro.get('r_1y', ''), 'ytd': ro.get('ytd', ''), 'r_3m': ro.get('r_3m', ''),
                  'r_1m': ro.get('r_1m', ''), 'from_52w_high': ro.get('from_52w_high', ''),
                  'fwd_pe': fu.get('fwd_pe', ''), 'pe': fu.get('pe', ''), 'ev_s': fu.get('ev_s', ''),
                  'rev_g': fu.get('rev_g', ''), 'op_margin': fu.get('op_margin', '')})
        if not key:
            miss.append(f"{r['lane']} {tv} {r.get('company','')}")
        out.append(r)
    cols = list(out[0].keys())
    with open(os.path.join(HERE, 'merged_candidates.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(out)
    print(f'{len(out)} rows, {len(out) - len(miss)} matched to Cockpit data; unmatched {len(miss)}:')
    print('\n'.join(miss))


if __name__ == '__main__':
    sys.exit(main())
