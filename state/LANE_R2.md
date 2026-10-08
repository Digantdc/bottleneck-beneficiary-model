# LANE R2 — deals / capex / backlog database (done 2026-10-08; resume from here)
Status: COMPLETE for pass 1; verification pass still open. Outputs in `research/`: `R2_deals.csv` (114 rows), `R2_capex_backlog.md`, `R2_summary.md`.
Budget: 55 web calls = 48 WebSearch (multi-clause) + 7 WebFetch (6 OK). Public pages only; SEC data.sec.gov JSON is free, no key.
Evidence mix in the CSV (cols `verification`, `evidence`): 1 VERIFIED page (Nebius-Meta 6-K), 1 page+search (Micron), 95 search-summary, 17 memory (`source_url=NOT-RETRIEVED`).
Verified outside the CSV: SEC XBRL RPO for Oracle (15 qtrs), CoreWeave (6), ServiceNow (14); frames CY2026Q2I RPO for 13 companies (GEV, IREN, AVGO, SNDK, CEG, VST, EQIX, DELL, SMCI, CIEN, NVDA, MSFT, GOOGL).
House-rule check: no Yahoo/yfinance, no usage-billed APIs; press-quoted market caps/moves are context only (replace with TV/IBKR via Cockpit in lane D).
Key findings: see R2_summary.md sections 1-6 (top ratios: miner/neocloud small caps ~1-4x; Amazon-warrant suppliers; mega-caps <0.1x).
Gaps: 114 < 120 rows; mcap filled for 2 rows; capex history pre-2025 memory-only; quarterly backlog history only for 3 names; no .HK/.NS/.TW contract values; no pivot intent dates.
Next actions (cheapest first):
1. XBRL companyconcept for GE Vernova (CIK0001996810), Bloom (0001664703), IREN (0001878848), Broadcom (0001730168) -> RPO by quarter (tag exists per frames/10-Q).
2. EDGAR full-text (8-K Item 1.01) page reads for the 15 highest-ratio rows in R2_summary section 6; replace memory rows' `NOT-RETRIEVED` with accession URLs.
3. Join each row to Cockpit price/market cap on date_announced (lane D) to compute true value/mcap and t+1/t+21/t+63 returns; replace the approximate mcaps in section 6.
4. Fetch company IR for capex guidance 2023Q1-2024Q4 (Meta, Alphabet, Microsoft, Amazon) and fill (a).
5. Add rows: Galaxy-CoreWeave, Crusoe, Lumen, Fujikura, Schneider/Eaton/Modine/nVent named orders, Taiwan substrate/cooling, HK/India.
Caution: search summaries mix aggregator errors (enkiai, fourweekmba, datacentres.com "Research" looked machine-written) — never ingest CSV values without the verification flag.
