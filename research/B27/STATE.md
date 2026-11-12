# B27 state — 2027 AI bottleneck + watchlist refresh (2026-11-11) — DONE (v1)

Owner ask: assess the AI market using TradingView lists 1–8 (ignore VALUE_CORE / VALUE_WATCH), add companies and
countries, read the latest earnings + expert views, find the 2027 bottleneck (the "memory-2026 analogue"), update the
watchlists and ship TradingView import files.

## Result (v1, 2026-11-11)
- Verdict: board-materials stack (low-CTE glass cloth → ABF substrates → HVLP foil/CCL) is the most memory-like 2027
  constraint (binding 1H27, 70%, analogue 5); runner-up high-cap/HV MLCCs (65%, 4); new: server CPUs (65%, 3);
  binding but priced: InP lasers, fab build-out gear (EUV/cleanroom/test/300mm), nearline HDD, heavy power gear, memory.
- Market: AI hardware correction (SMH −16% 1M; median list-1/2/5 name −54% from 52w high); memory at 3–4x fwd P/E.
- Report: REPORT.html (render_report.py ← report_template.html + report_data.json).
- Lists: `Trading View/watchlist/*.txt` (1–8 updated, nothing dropped — off-thesis names moved to REVIEW sections;
  new `2027_Next_Bottleneck`, 42 names) + zip. June WL_0x files moved to watchlist/archive_2026-06/.
  277 symbols validated on the TradingView screener (qa_scan.json).

## Pipeline (rerun order)
lanes → enrich.py (merge + Cockpit fundamentals) → tv_eval.cjs scan (needs TradingView with CDP :9222) →
build_table.py → build_outputs.py (judgment layer: THEMES, NEW_LIST, LISTS; asserts no live symbol dropped) →
render_report.py.

## Open / next
- 2026-11-12: owner approved the push. push_lists.py wrote lists 1-8 (replace/?unsafe=true) and created
  2027_Next_Bottleneck (id 354900686); every list read back as an exact match; the other 13 lists unchanged.
  Pre-push backup of all lists kept outside the repo (it contains the Cockpit positions section).
- 2026-11-12: symbol notes added for all 117 AI-list companies that had none (notes_b27.json via push_notes.py,
  TradingView /textnotes/add/; 559 notes total; idempotent re-run). Same day: the 104 stocks in the other lists (Value, Cockpit, regional) got notes too
  (file kept outside git in Trading View/watchlist/, NOTES_FILE=... push_notes.py); 663 notes; every listed company covered.
- 2026-11-12: new list AI_Chokepoints_Europe_Israel_China (12 names) in TradingView (id 354956194), in
  Trading View/watchlist/ and on markets.digantdc.com (pipeline/watchlists.py registry; selective publish of
  watchlists.json). BESI.AS/SIVE.ST universe region fixed Europe -> Netherlands/Sweden (rows from next close run).
- Evidence mostly [S]; verify before sizing: Nittobo/Taiwan Glass capacity, SEMCO/Murata MLCC data, Sinoma–Taishan link.
- Refresh after: NVIDIA (~11-19), Siemens Energy/Infineon (mid-Nov), Micron (mid-Dec), Taiwan monthly sales (~10th).
