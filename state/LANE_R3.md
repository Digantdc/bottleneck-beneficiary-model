# LANE R3 — DONE (2026-10-08) — data-source diligence
Report: research/R3_data_sources.md (about 170 lines). No code, commits, sign-ups or purchases.
Budget: 40/40 WebFetch (4 blocked, 3 unusable) + 10/10 WebSearch (1 refused: investors.com not crawlable). Quotes are as returned by the fetch tool.

**Verdicts.** USE FREE: SEC EDGAR (XBRL RPO with `filed`, submissions `items` + `acceptanceDateTime`, FTS from 2001; 10 req/s cap),
GDELT raw files, LBNL Queued Up, CBRE/JLL, TrendForce + Dell'Oro press releases, Wikipedia pageviews. TRY FREE FIRST: Alpaca (Benzinga news 2015+).
WORTH PAYING (optional): Fiscal.ai Max $79/mo yearly ($99 monthly), judgment layer only; Massive Starter $29 + Benzinga $99 only if Alpaca fails.
NOT SUITABLE: X API (pay-per-use $0.005/post), Hyperliquid (price venue, equity perps under 1 year), IBD as data, Massive Advanced $199, AlphaSense/Quartr/Dell'Oro/LightCounting reports (no public price).
**Cost.** Free-first $0/mo; +Fiscal Max $79-99; +Massive/Benzinga $128; all paid $207-227/mo.

**BRIEF corrections.** Polygon = Massive.com and Benzinga is a separate $99 add-on; GDELT BigQuery is per-TiB billed (use raw files);
Hyperliquid does list equity perps (HIP-3) but fails R1/R2; Item 1.01 flags are free in EDGAR submissions `items`; RPO starts FY2018 (H6 gap).
**Caution.** Fetch-tool CoreWeave RPO values disagree with remembered published backlog: read raw JSON before trusting (S5).
**IBD archive.** sp500-dashboard/data/ibd_emails.json = 62 emails, 2026-06-23 to 2026-10-05, date-only: too short to train on.

**Open for owner.** EDC (S15: EcoDataCenter is the candidate that fits the list; others are tickers/shorthand), Hyperliquid meaning,
licence Q1-Q10 (above all: Massive derived data on the public Cockpit; Fiscal.ai vintage + storage rights; Alpaca news on Basic).
**Unchecked.** Cushman, LightCounting, Fiscal.ai ToS, investors.com, Google Trends API terms, Wikimedia limits, SEC FSN sets, other backlog tags.
**Next.** Lane D: EDGAR PIT loader behind one shared 10 req/s limiter; start monthly TrendForce/CBRE snapshot archive; owner answers Q1-Q3 before any purchase.
