"""B27: one row per company. Joins merged_candidates.csv (lanes + Cockpit fundamentals) with the live
TradingView screener pull (tv_scan_2026-11-11.json, tv_scan2.json). Writes candidates_final.csv."""
import csv, json, os

HERE = os.path.dirname(os.path.abspath(__file__))
STATE_RANK = {'binding': 3, 'tight': 2, 'balanced': 1, 'loose': 0}


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def tv_rows():
    out = {}
    v = json.load(open(os.path.join(HERE, 'tv_scan_2026-11-11.json')))['data']
    v += json.load(open(os.path.join(HERE, 'tv_scan2.json')))
    for d in v:
        s, desc, close, p1m, p3m, ytd, p1y, hi, mcap, cur, pe, sector = d
        out[s] = {'tv_name': desc, 'close': close, 'tv_1m': p1m, 'tv_3m': p3m, 'tv_ytd': ytd, 'tv_1y': p1y,
                  'tv_from_high': (close / hi - 1) * 100 if close and hi else None, 'currency': cur,
                  'pe_ttm': pe}
    return out


def main():
    tv = tv_rows()
    best = {}
    for r in csv.DictReader(open(os.path.join(HERE, 'merged_candidates.csv'), encoding='utf-8')):
        s = r['tv_symbol']
        if not s or ':' not in s:
            continue
        a = num(r.get('analogue_score')) or 0
        cur = best.get(s)
        if cur is None:
            best[s] = dict(r, lanes=r['lane'], analogue=a)
            continue
        cur['lanes'] = '|'.join(sorted(set(cur['lanes'].split('|') + [r['lane']])))
        if a > cur['analogue'] or (a == cur['analogue'] and STATE_RANK.get(r.get('bottleneck_2027'), 0)
                                   > STATE_RANK.get(cur.get('bottleneck_2027'), 0)):
            keep = cur['lanes']
            best[s] = dict(r, lanes=keep, analogue=a)
    cols = ['tv_symbol', 'company', 'country', 'segment', 'bottleneck_2027', 'analogue', 'lanes', 'on_lists',
            'why_now', 'latest_print', 'evidence_url', 'evidence_date', 'tag', 'priced_in_note', 'new_vs_R1',
            'tv_valid', 'mcap_usd_b', 'tv_1m', 'tv_3m', 'tv_ytd', 'tv_1y', 'tv_from_high', 'fwd_pe', 'pe_ttm',
            'rev_g', 'op_margin']
    rows = []
    for s, r in best.items():
        t = tv.get(s, {})
        r.update({k: (round(v, 1) if isinstance(v, float) else v) for k, v in t.items()})
        r['tv_valid'] = 'Y' if t else 'N'
        rows.append(r)
    rows.sort(key=lambda r: (-r['analogue'], -STATE_RANK.get(r.get('bottleneck_2027'), 0)))
    with open(os.path.join(HERE, 'candidates_final.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction='ignore')
        w.writeheader()
        w.writerows(rows)
    print(len(rows), 'companies;', sum(r['tv_valid'] == 'Y' for r in rows), 'valid on TradingView')


if __name__ == '__main__':
    main()
