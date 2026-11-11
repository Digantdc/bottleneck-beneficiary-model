"""Replace live TradingView lists with the generated import files (one list at a time, read back after each).
Usage: python3 push_lists.py <list name> [<list name> ...]   (TradingView must run with CDP on :9222)"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
WL = os.path.normpath(os.path.join(HERE, '../../../watchlist'))

def ev(js):
    return subprocess.run(['node', os.path.join(HERE, 'tv_eval.cjs'), js], capture_output=True, text=True, check=True).stdout

def lists():
    return {l['name']: l for l in json.loads(ev("fetch('/api/v1/symbols_list/custom/',{credentials:'include'}).then(r=>r.text())"))}

live = lists()
for name in sys.argv[1:]:
    want = open(os.path.join(WL, name + '.txt')).read().strip().split(',')
    lid = live[name]['id']
    body = json.dumps(json.dumps(want))
    r = ev(f"fetch('/api/v1/symbols_list/custom/{lid}/replace/?unsafe=true',{{method:'POST',body:{body},credentials:'include',"
           f"headers:{{'Content-Type':'application/json'}}}}).then(r=>String(r.status))")
    got = lists()[name]['symbols']
    print(f"{name}: HTTP {r} | {'MATCH' if got == want else 'MISMATCH'} | {sum(not s.startswith('###') for s in got)} symbols")
