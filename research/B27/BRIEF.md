# B27 — Which AI bottleneck binds in 2027, and who gets paid (research brief, 2026-11-11)

## The question
Memory and storage (MU, SK hynix, Samsung, SNDK, Kioxia, STX, WDC) re-rated in 2026 because demand ran into a
physical shortage that was visible in earnings calls, contract prices and lead times *before* most of the move.
Find the constraint(s) most likely to play that role in **2027**: tightness evident now (Q3-2026 season, Oct–Nov
2026) or building, capacity that cannot be added inside ~12–18 months, pricing power, and stocks that have NOT yet
fully re-rated. Also say which 2026 winners look late (priced, capacity coming, double-ordering).

## Starting point (read first, do not redo)
`research/R1_supply_chain_map.md` (2026-10-08) — 14-segment map, ranked constraint table, evidence ledger.
`research/R1_beneficiaries.csv` — 386 names. Your job is to UPDATE it with the Oct–Nov 2026 earnings season and
expert commentary, deepen your segment, and find names it missed.

## Rules
- Evidence tags on every number/claim: [V] page fetched and read (give URL + ≤15-word quote); [S] seen only in a
  search-result summary (URL); [U] your memory/inference (knowledge cutoff ~Jun 2026 — label it). Never invent a
  figure; write "not found".
- Prefer primary sources: company earnings releases/transcripts/IR decks, SEC/EDGAR, TWSE MOPS, DART, TDnet, exchange
  filings; then TrendForce, SEMI, Counterpoint, Yole, LightCounting, Dell'Oro, Omdia, Wood Mackenzie, SemiAnalysis
  free posts, IEA/LBNL/EIA, Reuters/Bloomberg/Nikkei/DigiTimes/FT/WSJ/Korea Economic Daily/The Elec headlines.
- Do NOT use Yahoo Finance or any price feed for market data (owner rule). No paywalled/login pages. No paid APIs.
- Budget: ≤ 45 web calls (search + fetch) per lane. Stop when the budget is spent; write what you have.
- Today is 2026-11-11. Weight the most recent quarter most heavily; date every datapoint.
- Copyright: no long quotes; summarise in your own words.

## TradingView symbols (required for every company)
Format `EXCHANGE:TICKER` as TradingView uses it, e.g. NASDAQ:MU, NYSE:GEV, TWSE:2330, TPEX:3324, KRX:000660,
KOSDAQ:058470 (KRX for KOSPI names), TSE:6857, HKEX:522, SSE:688256, SZSE:300308, NSE:POWERINDIA, SGX:AJBU,
MYX:..., ASX:NXT, TSX:CLS, LSE:RR., XETR:IFX, EURONEXT:BESI (Amsterdam/Paris/Brussels), MIL:PRY, SIX:ABBN,
OMXSTO:..., OMXHEX:WRT1V, OMXCOP:NKT, BME:..., TASE:..., SET:..., BMV:... Mark a symbol "?" if unsure.

## Output (write both files into research/B27/, named by your lane id)
1. `<LANE>_notes.md` (≤ 250 lines): per sub-segment — NOW (latest datapoints, dated, tagged), 2027 outlook
   (bull/bear, named expert views), capacity math where possible (supply growth vs demand growth, lead times,
   price trend), verdict: binding / tight / balanced / loose in 2027, confidence %, and the "memory-2026 analogue
   score" 0–5 (5 = shortage evident in calls + price hikes + capacity can't respond before 2028 + few suppliers +
   stocks not yet re-rated). Then an evidence ledger.
2. `<LANE>_candidates.csv` with header:
   `tv_symbol,company,country,segment,role,bottleneck_2027,analogue_score,why_now,latest_print,evidence_url,evidence_date,tag,priced_in_note,new_vs_R1`
   - bottleneck_2027 ∈ binding|tight|balanced|loose ; analogue_score 0–5 ; tag ∈ V|S|U
   - why_now: one line (the specific shortage/pricing/backlog fact); latest_print: the latest quarter's key number
   - priced_in_note: what you saw about re-rating (e.g. "+300% 2026, at 40x fwd" from news) or "unknown"
   - new_vs_R1: Y if not in R1_beneficiaries.csv
   - 15–60 rows; pure plays and under-followed names (small/mid caps, Japan/Korea/Taiwan suppliers) matter most.
Return to the caller a ≤ 25-line summary: top 3 constraints for 2027 in your scope with confidence, top 10 names,
and anything that contradicts R1.
