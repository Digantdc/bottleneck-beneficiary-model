#!/usr/bin/env python3
"""AI takeoff (recursive self-improvement) in 2027 vs 2028: the supply-shock model behind AI_TAKEOFF_2027_vs_2028.html and
the "AI takeoff" board on the Trading Cockpit (All companies). Rule-based scenario, not a forecast and not advice.

    python3 ai_takeoff_model.py                    print every number the page shows
    python3 ai_takeoff_model.py --check FILE...    also compare the layer table and test results inside each page or JS file

Layers x half-years (1H27 to 2H31). Level 3 short (binding), 2 tight, 1 easing, 0 balanced, -1 oversupply. `base` is a
half-year reading of the B27 relief dates (report_data.json, 2026-11-11), with memory moved half a year later on 2026-11-30. Takeoff lands on 1 July, so the first affected
half-year is 2H.
  hungry  savings buy more compute: +pull levels (max 3) until plants ordered at takeoff open (`lead` half-years).
  drop    chip demand drops: -pull levels (min -1) for 4 half-years, starting once signed orders end (`cover` = the first
          half-year not covered by them).
Tests: 20,000 draws, seed 7. hungry varies lead (range), pull 1-2 and relief +/- one half-year. drop varies cover
+/- one half-year, pull and relief. The landing date and the length of the demand drop are not varied."""
import datetime as dt
import json
import math
import random
import re
import sys

HALVES = ['1H27', '2H27', '1H28', '2H28', '1H29', '2H29', '1H30', '2H30', '1H31', '2H31']
LAND = {'2027': 1, '2028': 3}
N = 20000
#      name                             base                             lead  lead range  pull  cover
LAYERS = {
    'T1': ('Glass cloth, ABF, foil',       [3, 2, 2, 1, 1, 1, 0, 0, 0, 0], 5, (3, 6), 2, 2),
    'T2': ('AI power MLCCs',               [3, 2, 1, 1, 0, 0, 0, 0, 0, 0], 3, (2, 4), 1, 2),
    'T3': ('Server CPUs',                  [3, 3, 2, 1, 0, 0, 0, 0, 0, 0], 3, (2, 4), 2, 2),
    'T4': ('InP lasers',                   [3, 3, 2, 2, 2, 2, 1, 1, 0, 0], 3, (2, 4), 1, 4),
    'T5': ('Fab tools, cleanrooms, wafers', [3, 3, 3, 3, 2, 2, 1, 1, 0, 0], 4, (3, 6), 1, 4),
    'T6': ('Nearline hard drives',         [3, 3, 1, 1, 0, 0, 0, 0, 0, 0], 3, (2, 4), 1, 4),
    'T7': ('Turbines, transformers',       [3, 3, 3, 3, 3, 3, 2, 2, 1, 1], 6, (5, 8), 2, 6),
    'T8': ('Memory (HBM, DRAM)',           [3, 3, 3, 2, 1, 1, 0, 0, 0, 0], 4, (3, 5), 2, 2),   # half a year later than the 11-11 read: Micron (30 Sep) sees supply tightening through fiscal 2028
}
NOW, LATER = ('T1', 'T2', 'T3', 'T6', 'T8'), ('T4', 'T5', 'T7')     # "parts short now" / "parts short for longer"


def hungry(b, s, lead, pull):
    return [min(3, x + pull) if s <= i < s + lead else x for i, x in enumerate(b)]


def drop(b, s, pull, cover):
    st = max(s, cover)
    return [max(-1, x - pull) if st <= i < st + 4 else x for i, x in enumerate(b)]


def short(a):
    return sum(x == 3 for x in a)


def glut(a):
    return sum(x == -1 for x in a)


def shift(b, d):                                                    # relief later (+) or earlier (-) by one half-year
    return b[:] if d == 0 else ([b[0]] * d + b[:-d] if d > 0 else b[-d:] + [b[-1]] * -d)


def base_case():
    out = {}
    for y, s in LAND.items():
        h = {k: hungry(b, s, ld, p) for k, (_, b, ld, _, p, _) in LAYERS.items()}
        d = {k: drop(b, s, p, c) for k, (_, b, _, _, p, c) in LAYERS.items()}
        out[y] = {
            'short_before': sum(v[1][s] == 3 for v in LAYERS.values()), 'short_after': sum(a[s] == 3 for a in h.values()),
            'extra': {k: 6 * (short(h[k]) - short(LAYERS[k][1])) for k in LAYERS}, 'glut': {k: 6 * glut(d[k]) for k in LAYERS},
            'glut_peak': max(sum(a[i] < 0 for a in d.values()) for i in range(len(HALVES)))}
    return out


def tests():
    random.seed(7)
    c = dict(pre=0, flip=0, net=0)
    longer = {k: [0, 0] for k in LAYERS}                            # [longer squeeze in the 2027 case, in the 2028 case]
    a, b = LAND.values()
    for _ in range(N):
        P = {k: (shift(v[1], random.choice([-1, 0, 1])), random.randint(*v[3]), random.choice([1, 2])) for k, v in LAYERS.items()}
        e = [{k: short(hungry(x, s, ld, p)) - short(x) for k, (x, ld, p) in P.items()} for s in (a, b)]
        pre = [sum(x[s] == 3 for x, _, _ in P.values()) for s in (a, b)]
        post = [sum(hungry(x, s, ld, p)[s] == 3 for x, ld, p in P.values()) for s in (a, b)]
        c['pre'] += pre[0] > pre[1]
        c['flip'] += post[1] - pre[1] > post[0] - pre[0]
        c['net'] += sum(e[1].values()) > sum(e[0].values())
        for k in LAYERS:
            longer[k][0] += e[0][k] > e[1][k]
            longer[k][1] += e[1][k] > e[0][k]
    random.seed(7)
    g = dict(same=0, tot=0, less=0, T8=0, T3=0, T1=0)
    for _ in range(N):
        P = {k: (shift(v[1], random.choice([-1, 0, 1])), random.choice([1, 2]), max(1, v[5] + random.choice([-1, 0, 1])))
             for k, v in LAYERS.items()}
        q = [{k: glut(drop(x, s, p, cv)) for k, (x, p, cv) in P.items()} for s in (a, b)]
        g['same'] += all(q[0][k] == q[1][k] for k in ('T4', 'T5', 'T6', 'T7'))
        g['tot'] += sum(q[1].values()) > sum(q[0].values())
        g['less'] += any(q[1][k] < q[0][k] for k in LAYERS)
        for k in ('T8', 'T3', 'T1'):
            g[k] += q[1][k] > q[0][k]
    pct = lambda n: round(100 * n / N)
    assert g['less'] == 0                                           # no layer is ever oversupplied for less time in the 2028 case
    return {'h': [pct(c['pre']), pct(longer['T1'][0]), pct(longer['T7'][1]), pct(c['flip']), pct(longer['T5'][1]),
                  pct(longer['T4'][1]), pct(c['net']), pct(longer['T8'][1])],
            's': [pct(g['same']), pct(g['tot']), pct(g['T3']), pct(g['T8']), pct(g['T1'])],
            'lng': {k: [pct(v[0]), pct(v[1])] for k, v in longer.items()}}


def clock():
    """When AI could reliably finish a one-month task: METR's 80% horizon for Claude Mythos Preview (185.9 min, 95% CI
    97.3-398.5, released 2026-04-07), METR's three doubling times, and a 167-hour work-month (our stand-in threshold)."""
    t0, h0, target = dt.date(2026, 4, 7), 185.9 / 60, 167
    when = lambda h, d: t0 + dt.timedelta(days=math.log2(target / h) * d)
    rows = [(n, d, when(h0, d), when(398.5 / 60, d), when(97.3 / 60, d))
            for n, d in (('since 2024', 88.6), ('since 2023', 130.8), ('long run', 196.5))]
    need = {y: round((dt.date(y, 12, 31) - t0).days / math.log2(target / h0)) for y in (2027, 2028)}
    return rows, need


def check(path, res):
    src = open(path, encoding='utf-8').read()
    grab = lambda tag: json.loads(re.search(r'/\*' + tag + r'\*/(.*?)/\*end\*/', src, re.S).group(1))
    bad = []
    for x in grab('layers'):
        n, b, ld, _, p, cv = LAYERS[x['id']]
        for label, got, want in (('name', x['name'], n), ('base', x['base'], b), ('lead', x['lead'], ld), ('pull', x['pull'], p),
                                 ('cover', x['cover'], cv), ('lng', x['lng'], res['lng'][x['id']])):
            if got != want:
                bad.append(f"{x['id']} {label}: page {got} vs model {want}")
    for case, rows in grab('tests').items():
        got = [r[1] for r in rows]
        if got != res[case]:
            bad.append(f'tests {case}: page {got} vs model {res[case]}')
    print(f"check {path.rsplit('/', 1)[-1]}: " + ('MISMATCH\n  ' + '\n  '.join(bad) if bad else 'OK, the page matches the model'))
    return not bad


def main(argv):
    bc, res = base_case(), tests()
    for y, r in bc.items():
        avg = lambda d, ks: sum(d[k] for k in ks) / len(ks)
        print(f"{y}: short at landing {r['short_before']} -> {r['short_after']} of 8 | extra shortage {sum(r['extra'].values())} "
              f"layer-months {r['extra']} | average: short now {avg(r['extra'], NOW):.1f}, short for longer {avg(r['extra'], LATER):.1f}")
        print(f"      demand drop: oversupply {sum(r['glut'].values())} layer-months {r['glut']} | worst point {r['glut_peak']} of 8 | "
              f"average: short now {avg(r['glut'], NOW):.1f}, short for longer {avg(r['glut'], LATER):.1f}")
    print('tests h (more already short 2027 | T1 longer 2027 | longer 2028: T7, more flip back, T5, T4 | total bigger 2028 | T8 longer 2028):', res['h'])
    print('tests s (T4-T7 same | total bigger 2028 | longer oversupply 2028: T3, T8, T1; never shorter):', res['s'])
    print('squeezed longer, % of tests [2027 case, 2028 case]:', res['lng'])
    rows, need = clock()
    for n, d, mid, lo, hi in rows:
        print(f'one-month task, {n} pace ({d} days): {mid:%b %Y} (range {lo:%b %Y} to {hi:%b %Y})')
    print('doubling time needed by year-end (days):', need)
    print('research speed limit if 20% waits on chips: 1x chips', 1 / .2, '| 2x', 2 / .2, '| 2.5x', 2.5 / .2)
    ok = True
    if '--check' in argv:
        for f in argv[argv.index('--check') + 1:]:
            ok &= check(f, res)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
