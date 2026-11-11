"""Add TradingView symbol notes from notes_b27.json for symbols that have NO note yet (idempotent).
Usage: [NOTES_FILE=path] python3 push_notes.py [SYMBOL ...]   (no args = all). TradingView must run with CDP on :9222."""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))

def ev(js):
    return subprocess.run(['node', os.path.join(HERE, 'tv_eval.cjs'), js], capture_output=True, text=True, check=True).stdout

def existing():
    return {n['symbol'] for n in json.loads(ev("fetch('/textnotes/getall/',{credentials:'include'}).then(r=>r.text())"))}

notes = json.load(open(os.environ.get('NOTES_FILE') or os.path.join(HERE, 'notes_b27.json')))
want = sys.argv[1:] or list(notes)
have = existing()
todo = [[s, notes[s]] for s in want if s not in have]
print(f'{len(todo)} to add ({len(want) - len(todo)} already have a note)')
if todo:
    js = ("(async()=>{const items=%s;const out=[];for(const [s,d] of items){const f=new FormData();f.set('symbol',s);f.set('symbol_full',s);"
          "f.set('description',d);f.set('title','');const r=await fetch('/textnotes/add/',{method:'POST',body:f,credentials:'include'});"
          "out.push([s,r.status]);await new Promise(z=>setTimeout(z,150));}return JSON.stringify(out);})()") % json.dumps(todo)
    res = json.loads(ev(js))
    bad = [r for r in res if r[1] not in (200, 201)]
    print('HTTP not OK:', bad)
after = existing()
print('now missing:', [s for s in want if s not in after])
