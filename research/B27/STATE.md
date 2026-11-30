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

## AI takeoff (recursive self-improvement) scenario, 2027 vs 2028 (added 2026-11-30)
- Page: AI_TAKEOFF_2027_vs_2028.html (one offline file). Live: markets.digantdc.com, Competitor Analysis > All companies >
  AI takeoff (#company=MU&sec=market&board=takeoff). It's never called "RSI" on the site, where RSI is the chart indicator.
- Numbers: ai_takeoff_model.py prints them all. After editing the site's web/ai_takeoff.js: run `ai_takeoff_model.py
  --check <that file>`, rebuild this page with build_ai_takeoff_page.py, --check it too, and bump ?v= in index.html.
- Baseline = a half-year reading of this folder's relief dates, with one change since 11-11: memory stays short to
  mid-2028. Micron's CEO said on 30 Sep that supply could tighten further in fiscal 2027 and 2028, and the next big
  wave of plants comes from 2028 (TrendForce, 6 Oct). That turned "memory squeezed longer in 2027" into a toss-up.
- Result (base case; % = share of 20,000 tests): layers short at takeoff go 6 -> 8 of 8 (2027) and 2 -> 6 (2028). The total
  extra shortage is similar (84 vs 90 layer-months), but it moves. Longer in the 2027 case: glass cloth 84%, MLCCs 72%,
  CPUs 61% (flips if Intel's shortage lasts to mid-2028). Longer in the 2028 case: power gear 75%, fab tools 70%, lasers 61%.
  No clear lean: memory, hard drives. If chip demand drops instead, 2028 has more oversupply (96%, never less).
- Source checks on 11-30 that correct this folder's notes: the MLCC capacity slip names no company (ETNews via TrendForce).
  Large transformers take "as long as four years"; ">160 weeks" is not on the cited page. GE Vernova's 122 GW (64 GW of
  backlog plus 58 GW of slot reservations) is confirmed in its SEC-filed Q3 release, which gives no output in GW a year. The page cited for AMD's
  "secured 2027 supply" was blocked (403), so it's unverified. Confirmed: Nittobo July 2027 and 3.6x by FY2029 (to
  Mar 2030), Taiwan Glass to end-2027, Intel into fiscal 2028, ASML 2027-28, Seagate through 2028, Samsung's 2027 HBM sold out.
- Next: Anthropic's next figure for the Claude-led share of its R&D (26% in August); refresh after Micron (mid-Dec).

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
