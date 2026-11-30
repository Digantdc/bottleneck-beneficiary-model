#!/usr/bin/env python3
"""Build AI_TAKEOFF_2027_vs_2028.html (one offline file) from the live board's own code, so the two can't drift apart.

    python3 build_ai_takeoff_page.py [WEB_DIR] [--date "30 November 2026"]

WEB_DIR is the Trading Cockpit's web/ folder (default: the sibling sp500-dashboard repo). Afterwards run
ai_takeoff_model.py --check on the page."""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'AI_TAKEOFF_2027_vs_2028.html'
PAGE = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>AI takeoff: 2027 or 2028?</title>
<style>
:root{--bg:#f7f7f5;--panel:#ffffff;--border:#dddcd6;--row-border:#eceae4;--text:#0b0b0b;--muted:#5c5b55;--accent:#2563c9;--accent-soft:#e6effc;--amber:#8a5a00;--cvc-orange:#c2570c;--bull:#1a7f37;--bear:#c62828}
@media (prefers-color-scheme:dark){:root{--bg:#121211;--panel:#1c1c1a;--border:#3a3935;--row-border:#2a2926;--text:#f0efec;--muted:#b5b4aa;--accent:#6aa5f5;--accent-soft:#1c2f4a;--amber:#d29922;--cvc-orange:#f08a3c;--bull:#3fb950;--bear:#f2665f}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif}
.wrap{max-width:1180px;margin:0 auto;padding:20px 16px 60px}
h1{font-size:22px;margin:0 0 2px}
.sub{margin:0 0 14px;font-size:13px;color:var(--muted)}
.sub a{color:var(--accent)}
.sheet{background:var(--panel);border:1px solid var(--border);border-radius:12px;padding:16px 18px}
.tko>h4{display:none}
.cv-chip{border:1px solid var(--border);background:var(--panel);color:var(--text);padding:3px 11px;border-radius:999px;font:inherit;font-size:12.5px;cursor:pointer}
.cv-chip:hover{border-color:var(--accent)}
.cv-chip:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.cv-chip.on{background:var(--text);border-color:var(--text);color:var(--panel);font-weight:600}
@@CSS@@
</style>
</head>
<body>
<div class="wrap">
<h1>AI takeoff (recursive self-improvement): 2027 or 2028?</h1>
<p class="sub">Saved on @@DATE@@. Built on the supply layers in the <a href="REPORT.html">B27 report</a>. <a href="https://markets.digantdc.com/#company=MU&amp;sec=market&amp;board=takeoff">See the live version</a>. To re-run the numbers, use ai_takeoff_model.py.</p>
<div class="sheet" id="app"></div>
</div>
<script>window.TKO_STATIC = true;</script>
<script>
@@JS@@
</script>
<script>window.tkoRender(document.getElementById('app'), null);</script>
</body>
</html>
'''


def main(argv):
    date = argv[argv.index('--date') + 1] if '--date' in argv else '30 November 2026'
    pos = [a for i, a in enumerate(argv) if not a.startswith('--') and (i == 0 or argv[i - 1] != '--date')]
    web = Path(pos[0]) if pos else HERE.parents[2] / 'sp500-dashboard' / 'web'
    js, css = ((web / f'ai_takeoff.{ext}').read_text(encoding='utf-8') for ext in ('js', 'css'))
    assert '</script' not in js.lower() and '</style' not in css.lower()
    html = PAGE.replace('@@DATE@@', date).replace('@@CSS@@', css.strip()).replace('@@JS@@', js.strip())
    OUT.write_text(html, encoding='utf-8')
    print(f'wrote {OUT.name} ({len(html) // 1024} KB)')


if __name__ == '__main__':
    main(sys.argv[1:])
