# R3 — Data-source diligence, Bottleneck Beneficiary Model (pages seen 2026-10-08)
For the owner's subscription decision (BRIEF §4 layers P/B/T/N/S/V, §8 decision 1). USD per month; "flat" = fixed fee, not per call.
Tags: [V] verified on a fetched page (URL + quote of at most 15 words, as returned by the fetch tool, not byte-checked) · [U] unverified / not found / blocked / recalled · [C] contradicts the brief.
House tests: R1 market prices only from TradingView/IBKR · R2 no per-call (usage-billed) APIs · R3 point-in-time (PIT): each record carries a publication/filed time and old values are never overwritten.
Terms: RPO = remaining performance obligations (signed revenue not yet recognised); GKG = GDELT Global Knowledge Graph (themes, organisations, tone per article); FTS = EDGAR full-text search; ASC 606 = revenue standard in force since 2018.
Budget used: 40 WebFetch (4 blocked: emp.lbl.gov, fiscal.ai, lightcounting.com, web.archive.org; 3 unusable: Form 8-K PDF, BigQuery pricing, Google Trends blog body) + 10 WebSearch (1 refused: investors.com is not crawlable).

## 0. Decision summary (read first)
1. A FREE-FIRST stack at $0/month covers layers B, T, N, S and most of V: SEC EDGAR (XBRL, 8-K item flags, full-text search), GDELT raw files, LBNL Queued Up, CBRE/JLL releases, TrendForce and Dell'Oro press releases, Wikipedia pageviews, the owner's IBD email archive. Prices stay TV/IBKR.
2. The data build (lane D) needs no subscription. Two optional paid steps, best value first: (A) Fiscal.ai Max $79/mo billed yearly ($99 monthly) for the judgment layer and faster R2 research; (B) Massive Starter $29 + Benzinga news $99 = $128/mo, only if the free Alpaca-Benzinga test fails. A+B = $207/mo ($227 with Fiscal billed monthly).
3. Reject: X API (per-use billing, R2), Hyperliquid (a price venue, R1; under 1 year of equity history), IBD Digital/Leaderboard/MarketSurge as data sources (no API, no verified export, no history), Massive Advanced $199 (duplicates free EDGAR), AlphaSense/Quartr/Dell'Oro/LightCounting reports (no public price, enterprise licences).
4. Corrections to the BRIEF: [C] "Polygon.io" is now Massive.com, and the standard news sample publisher is Investing.com; Benzinga is a separate $99 add-on. [C] BRIEF §4 gives Hyperliquid no equity angle, but it lists single-stock perps via HIP-3 (verdict unchanged). [U] GDELT BigQuery is billed per TiB scanned: use raw files. [V] 8-K Item 1.01 flags are free in the EDGAR Submissions API, no scraping. [U] The RPO tag dates from ASC 606 (FY2018), so layer B cannot cover the 2017-18 cycle (H6) without text mining.
5. Needs the owner: what "EDC" and "Hyperliquid" meant (S15, S13) and the licence questions in section 5.

## 1. Matrix (S# = block below)
| S | Source | Layer | PIT? | History from | USD/mo | Verdict |
|---|---|---|---|---|---|---|
| 5 | SEC EDGAR: XBRL, submissions, full-text | B N V | yes (`filed`, acceptance time) | FTS 2001; RPO FY2018+ [U] | 0 | USE FREE |
| 4 | GDELT raw files | N S | yes, 15-min batches [U] | GKG1 2013-04; v2 2015 [U] | 0 (BigQuery per-TiB: no) | USE FREE |
| 7 | LBNL Queued Up | T | annual editions | editions 2020-2026 | 0 | USE FREE |
| 8 | CBRE / JLL (Cushman [U]) | T | release dates | ~2024+ online [U] | 0 | USE FREE |
| 6 | TrendForce / DRAMeXchange | T | press yes; series = snapshot only | no free history | 0; membership price not found | USE FREE; ask quote |
| 9 | Dell'Oro / LightCounting | T | press dated | n/a | 0; reports not found | FREE press only |
| 3 | IBD Digital 34.99 · Leaderboard 69.99 · MarketSurge 149.99 | S | owner's emails, date only | 2026-06-23 | 0 (archive) | KEEP ARCHIVE; buy nothing |
| 1 | Massive (ex-Polygon) news, ticker events | N | yes (`published_utc`) | 2016-06 / 2003-09 | 0 to 29 | FREE tier: events only |
| 1 | Massive Benzinga add-on | N | yes (`published`) | 2009-04 | +99 (base plan [U]) | PAY only if S11 fails, Q1 clear |
| 1 | Massive Financials (Advanced) | B | likely [U] | 20+ y | 199 | NOT SUITABLE |
| 2 | Fiscal.ai Pro / Max | B V S | vintage unproven | fin 15/20 y; KPI 10/15 y | 49 / 99 (yearly 39 / 79) | WORTH PAYING (Max), judgment layer only |
| 2 | Fiscal.ai API | all | unproven | n/a | sales-led, not found | ASK |
| 10 | Quartr / AlphaSense | S | probably | n/a | not found (sales) | NOT NOW |
| 11 | Alpaca news (Benzinga) | N | `created_at` [U] | 2015 | 0 (Basic [U]) | TRY FREE FIRST |
| 12 | X API | S | n/a | n/a | $0.005 per post read, per-use | NOT SUITABLE (R2) |
| 13 | Hyperliquid | none | n/a | equity perps ~2025-10 [U] | 0 API; S3 requester-pays | NOT SUITABLE (R1, R2) |
| 14 | Wikipedia pageviews | S | yes | 2015-07 [U] | 0 | USE FREE |
| 14 | Google Trends | S | weak (normalised, sampled) [U] | alpha API [U] | 0 [U] | LOW PRIORITY |
| 15 | "EDC" | n/a | n/a | n/a | n/a | OWNER TO CONFIRM |

## 2. Source blocks
### S1 Polygon.io (now Massive.com)
- Rebrand to Massive.com 2025-10-30 [U: apicostcalc.com/blog/polygon-massive-rebrand-api-pricing.html]; legal files still say "POLYGON.IO, INC." [U: search title of massive.com/terms/market_data_terms.pdf].
- Provides [V], REST/JSON API: news `GET /v2/reference/news` (title, description, tickers, keywords, per-ticker sentiment `insights`); Benzinga `GET /benzinga/v2/news` (full `body`, `channels`, `tags`, `published`, `last_updated`); ticker-change events `GET /vX/reference/tickers/{id}/events`; "Financials & Ratios" on Advanced only. Prices exist but R1 bars them.
- Depth/PIT [V]: news "Records date back to June 22, 2016" (massive.com/docs/rest/stocks/news); Benzinga "Records date back to April 27, 2009" (massive.com/docs/rest/partners/benzinga/news); events "Records date back to September 10, 2003", only `ticker_change` (massive.com/docs/rest/stocks/corporate-actions/ticker-events). Publication stamps make it PIT. `insights` sentiment is model output that may be re-scored later: test for look-ahead [U].
- Price [V massive.com/pricing]: Basic $0 ("5 API Calls / Minute", 2y) · Starter $29 (5y, 15-min delayed) · Developer $79 (10y) · Advanced $199 ("20+ Years Historical Data") · Benzinga "$99/month per dataset" · "Save 20% with the annual plan". News/events "Included in all Stocks plans". Flat; no per-call overage found [U]; whether Benzinga needs a paid base plan [U].
- Licence: Individuals ToS (updated 2025-07-18) grants use "solely for your own personal, non-commercial, and non-business purposes" (massive.com/legal/individuals-terms-of-service) [V]. Storage and ML-training clauses not found there [U]. A search summary says the Market Data ToS bars giving derived "charts, analytics, research" to third parties [U]. The Cockpit is public: Q1.
- Verdict: free plan only for ticker-change history (EDGAR `formerNames`/`tickers` already free). The Benzinga add-on is the one item worth deciding (PIT, full text, 2009 on) after the S11 test and Q1. Advanced $199 not suitable (same XBRL as free EDGAR).

### S2 Fiscal.ai (formerly FinChat [U: title "FINCHAT IS NOW FISCAL.AI", yespress.io/finchat])
- Provides: docs list "Financials & Ratios (as-reported and standardized)", "Segments & KPIs", transcripts with "sentence-level timestamps", news, events calendar, ownership, prices (docs.fiscal.ai) [V]. Estimates and backlog/RPO endpoints are not mentioned there [V absence]. Review: segment/KPI data for 2,500+ companies on every plan, estimate revisions on Pro/Max, Excel/CSV export on Max only [U: matchmybroker.com/tools/fiscal-ai-review, "As of 30 July 2026"].
- Depth/PIT: financials 10/15/20+ y and KPIs 2/10/15+ y for Free/Pro/Max [U, same review]. Whether values are first-published vintages or latest restated: not found [U], so PIT is unproven.
- API: "Integrate clean fundamentals, KPIs, ratios, and filings trusted by leading fintechs and asset managers." (docs.fiscal.ai) [V]. Pricing "Custom, through sales team"; trial reported as 25 companies/250 calls a day (review) vs 100 companies/250 calls (search summary): inconsistent [U].
- Price (flat; AI-usage caps not found [U]): Free $0 · Pro $49 ($39/mo billed yearly = $468) · Max $99 ($79/mo yearly = $948). fiscal.ai/pricing returned 403; figures come from the review and a search summary dated 2026-10-01 [U].
- Licence: terms unreachable [U]; consumer plans usually bar bulk extraction, so model training needs an API licence (Q2).
- Verdict: WORTH PAYING at Max for the judgment layer and to speed R2 (KPIs, estimate revisions, transcripts, export). Not training data until vintage and licence are confirmed in writing.

### S3 IBD (Digital, Leaderboard, MarketSurge)
- Provides: MarketSurge has "Growth 250 stock list uses 30 different screens", "over 70 key technical and fundamental stock data points", industry-group metrics, charts, AI pattern recognition (apps.apple.com/us/app/marketsurge-stock-research/id433822602) [V]. IBD Digital (lists, commentary) and Leaderboard (alerts) [U]. The Composite/EPS/RS ratings are proprietary [U].
- Price (App Store listing; web price may differ; investors.com not crawlable by our tools): MarketSurge Premium "(1 Month): $149.99", intro "$29.99 for the first month" [V]; IBD Digital $34.99/mo or $329.99/yr, Leaderboard $69.99/mo after a 14-day trial [U: search summaries of apps.apple.com/us/app/-/id1132274579 and apps.apple.com/app/id1172574522]. Flat.
- Export/API: no API found; "Export functionality not mentioned" on the MarketSurge listing [V absence]; an Excel export is recalled, unverified [U].
- Owner's archive: sp500-dashboard/data/ibd_emails.json holds 62 dated emails, 2026-06-23 to 2026-10-05, date-only stamps [V local file]. Rating histories are not bulk-exportable [U], so only the forward archive is PIT: about 3.5 months, useless for a 2017+ walk-forward.
- Licence: terms unreachable [U]; assume personal use, no redistribution (Q4).
- Verdict: NOT SUITABLE as training data and not worth buying for it. Keep the email archive as a forward S feature and judgment-layer colour.

### S4 GDELT
- Provides: Events (who/what/where) and GKG (themes, organisations, tone). Events 1.0 from "January 1, 1979", GKG 1.0 from "April 1, 2013", v2 "Every 15 minutes" (gdeltproject.org/data.html) [V]. The v2/GKG-2 start (Feb 2015) is not on that page [U].
- PIT: records are stamped per 15-minute crawl [U]. Organisation strings must be mapped to tickers by us; classifiers and tone change over time; full GKG 2 is TB-scale [U], so filter to theme-universe organisations on ingest.
- Access: raw files (v1 indexes data.gdeltproject.org/events/index.html and /gkg/index.html) [V]; BigQuery "live datasets updated every 15 minutes" [V]. BigQuery on-demand is billed per TiB scanned [U: cloud.google.com/bigquery/pricing truncated in fetch], which fails R2: raw files only.
- Licence [V gdeltproject.org/about.html]: "unlimited and unrestricted use for any academic, commercial, or governmental use"; "You may redistribute, rehost, republish, and mirror any of the GDELT datasets"; a citation "to the GDELT Project" is required.
- Price: $0 flat. Verdict: USE FREE for N (coverage counts) and S (tone) per company-month; never stand-alone; expect noisy entity matching.

### S5 SEC EDGAR (XBRL, submissions, full-text, 8-K)
- Limits [V sec.gov/search-filings/edgar-search-assistance/accessing-edgar-data]: "Current max request rate: 10 requests/second." and "Please declare your user agent in request headers". APIs need no key: "do not require any authentication or API keys" (sec.gov/search-filings/edgar-application-programming-interfaces) [V]; bulk `companyfacts.zip`/`submissions.zip` "recompiled nightly" [V].
- XBRL PIT [V data.sec.gov/api/xbrl/companyconcept/CIK0001769628/us-gaap/RevenueRemainingPerformanceObligation.json]: each fact has `end, val, accn, fy, fp, form, filed, frame`, so the first `filed` per period end is the PIT value. Frames (`.../frames/us-gaap/RevenueRemainingPerformanceObligation/USD/CY2024Q4I.json`) show `"pts": 774` data points for CY2024Q4I; frame rows carry no `filed`, so use companyconcept/companyfacts for PIT.
- Caution [U]: the CoreWeave values the fetch tool returned (Q1-25 $14.7B, Q3-25 $50.0B) disagree with my recollection of its headline backlog ($25.9B, $55.6B); read the raw JSON before relying on any figure, and test whether XBRL RPO differs from press-release "backlog".
- 8-K flags [V data.sec.gov/submissions/CIK0001769628.json]: arrays `acceptanceDateTime`, `form`, `items`; e.g. an 8-K accepted 2026-09-23T00:17:14Z with items "1.01,3.02,8.01,9.01". Top-level `tickers` and `formerNames` give identity history. Free, PIT to the second.
- Full-text search [V sec.gov/edgar/search/efts-faq.html]: "all EDGAR filings submitted electronically since 2001", exhibits included. No documented API [V absence on the APIs page]; use daily-index + `items` first, FTS sparingly.
- Limits of the signal [U]: Item 1.01 needs a "material definitive agreement not made in the ordinary course" and an 8-K within 4 business days (sec.gov/files/form8-k.pdf unreadable by the tool), so many customer contracts surface only as press releases (EX-99). TSMC files 20-F/6-K (no item numbers); SK hynix and Samsung are not SEC registrants; Nebius' form type unchecked. No standard backlog tag was tested; segment facts carry XBRL dimensions that companyfacts omits (use SEC Financial Statement and Notes sets).
- Price/licence: free, flat; SEC filings are public record [U]. Verdict: USE FREE, the backbone of B and the primary-source half of N. Load: 600 names x 2 JSON = 1,200 requests = 2 minutes at the cap.

### S6 TrendForce / DRAMeXchange
- Public [V trendforce.com/price]: DRAM spot (updated 2026-10-07), "DRAM Contract Price" (updated 2026-08-31), module/GDDR spot; no history charts; "Gold+ Members please click here to download the details"; no HBM on that page. No public API found [U].
- Press [V trendforce.com/presscenter/news]: dated releases, e.g. "AI Server Demand Sustains Memory Contract Price Increases in 4Q26" (2026-09-30) and "HBM Supply Constraints Persist, 2027 Price Outlook Revised Upward" (2026-09-29), with QoQ ranges in headlines.
- PIT: release dates are PIT, forecasts only; the realised contract series is a latest snapshot, so start a forward monthly archive now. No free 2017-18 history [V absence]; for that cycle use Micron 10-Q text and SK hynix/Samsung quarterly releases [U].
- Price: membership price not found [V absence]; quote-based [U]. Licence: "© 2026 TrendForce Corp. All rights reserved" [V]; private tabulation vs republishing: Q5.
- Verdict: USE FREE (dated press table + monthly snapshot). Ask for a quote only if a sample shows dated vintages back to 2017.

### S7 LBNL "Queued Up" interconnection data
- Editions [V eta-publications.lbl.gov/research-areas/queued-characteristics-power-plants]: 2026 (data to end-2025), 2025 (end-2024), 2024 (end-2023), 2022, 2021, 2020, each with an XLSX file; "©2026 Energy Technologies Area, Berkeley Lab"; no licence text found. 2026 PDF path is dated 2026-06 [U].
- Content [U, search summary of emp.lbl.gov]: 2025 edition = 7 ISO/RTOs + 49 non-ISO areas (about 97% of US capacity), ~10,300 projects, 1,400 GW generation + ~890 GW storage at end-2024, project-level data + codebook.
- PIT: annual cadence; project rows have queue-entry/status dates but retention of withdrawn rows across editions is unchecked [U]. Use as a regional annual regime variable, not a per-stock signal. emp.lbl.gov gave 403; the eta-publications mirror worked.
- Price $0 flat. Verdict: USE FREE (T, coarse).

### S8 CBRE / JLL / Cushman & Wakefield data-centre reports
- CBRE H1 2026, released 2026-08-27 [V cbre.com/press-releases/north-american-data-center-demand-continues-to-outpace-supply-despite-record-construction-activity]: vacancy 1.4%, 7,481 MW under construction, "more than 80% of all capacity under construction is already preleased", absorption 1,456 MW, "power constraints are extending completion timelines". Series is semi-annual (H1 2024 to H1 2026 pages seen) [U].
- JLL midyear 2025, released 2025-08-18 [V jll.com/en-us/newsroom/data-center-availability-crisis-deepens-as-vacancy-hits-historic-low]: vacancy 2.3%, 15.5 GW inventory, 7.8 GW under construction, "73% of all capacity under construction is already preleased", "The average wait time for a grid connection across the U.S. is now four years". No JLL midyear-2026 page seen [U]. Cushman & Wakefield not fetched [U].
- PIT: release dates explicit; later editions may revise, so keep first-published numbers; broker definitions differ (CBRE vs JLL vacancy), never splice. No API; full reports sit behind "Read the Report" links, registration unchecked [U].
- Price $0. Licence: copyright reports; private tabulation of facts vs public re-display: Q6. Verdict: USE FREE (6-8 numbers per release into a dated table).

### S9 Dell'Oro and LightCounting
- Dell'Oro [V delloro.com]: public press releases with numbers, e.g. "Data Center Capex Grew 92 Percent in 2Q 2026, Driven by Surging AI Demand"; coverage includes AI back-end switches, liquid cooling, high-density power; detailed reports only via "How to Buy"; no prices shown; "©2026 Dell'Oro. All rights reserved". No public API or export found [U].
- LightCounting: lightcounting.com returned 403, so public content and prices are not found [U].
- PIT: dated press releases only; report-forecast vintages are not accessible. Price: not found for either.
- Verdict: USE FREE for Dell'Oro press numbers (hyperscaler capex growth). Paid reports NOT SUITABLE: no public price, per-report licences, no vintage history.

### S10 Earnings-call transcripts
- Free: company IR webcasts, transcript availability varies [U]. Earnings releases (8-K Item 2.02, EX-99) are on EDGAR with PIT stamps and carry backlog/guidance language but no Q&A [U]. Fiscal.ai's Free plan reportedly includes transcripts [U: matchmybroker review].
- Paid: Fiscal.ai API transcripts have "speaker mapping, paragraphs, sentence-level timestamps, and Q&A section timing" (docs.fiscal.ai) [V]. Quartr: plan prices not on the page; "Quartr API" via "Enterprise & bundle options", contact sales; lists "Export custom datasets" (quartr.com/pricing) [V]. AlphaSense: "Connect with our sales team for scalable pricing"; annual subscriptions "ranging from enterprise packages to per-seat options" (alpha-sense.com/pricing/) [V]. FinChat = Fiscal.ai (S2).
- Verdict: no paid transcript source is worth buying for the quantitative layer now (prices not public, enterprise-oriented). Fiscal.ai Max, if bought, covers human reading.

### S11 Alpaca news (Benzinga content)
- [V docs.alpaca.markets/docs/historical-news-data]: "All news data is currently provided directly by Benzinga."; history from 2015. Plans [V docs.alpaca.markets/docs/about-market-data-api]: Basic free; Algo Trader Plus "$99 / month"; historical call limit "200 / min" (Basic) vs "10,000 / min".
- Not found on those pages [U]: whether News is on Basic, the field list and which timestamp is publication time (recalled: `created_at` vs `updated_at`), storage/redistribution terms. An API key needs an Alpaca account (owner action; none made here). Flat, no per-call billing found.
- Verdict: TRY FREE FIRST. It is the cheapest route to a timestamped Benzinga archive from 2015 and would replace Massive's $99 add-on if Basic includes news and the terms allow private storage (Q3). Alpaca prices are never used (R1).

### S12 X (Twitter) API
- [V docs.x.com/x-api/getting-started/pricing]: "The X API uses pay-per-usage pricing. No subscriptions—pay only for what you use."; posts read "$0.005 per resource", user read "$0.010 per resource"; prepaid credits and a per-cycle spending cap. Fixed tiers for new sign-ups: not found. Storage/derived-data terms: not found there [U].
- Worked number: 1,000,000 posts read = $5,000. Confirmed pay-per-use.
- Verdict: NOT SUITABLE. A spending cap does not change per-use billing (R2); archive coverage for PIT is also unproven [U].

### S13 Hyperliquid
- What it is [V hyperliquid.gitbook.io/hyperliquid-docs]: "A performant blockchain built with the vision of a fully onchain open financial system." and "HyperCore includes fully onchain perpetual futures and spot order books." Plainly: a crypto derivatives exchange chain (HYPE token), traded from wallets. It is a venue, not a data vendor.
- Equity angle [C vs BRIEF §4]: "permissionless builder-deployed perps (HIP-3)" (.../hip-3-builder-deployed-perpetuals) [V]. Deployers such as TradeXYZ list single-stock perps (NVDA, TSLA, AAPL, MSFT, GOOGL, AMZN) with "24/7 markets. Traditional stock markets close. Stock perps do not.", leverage "capped around 10x to 20x", and "HIP-3 markets depend on the deployer's price feed quality." (nansen.ai/post/how-to-trade-stock-perps-hyperliquid) [V]. HIP-3 mainnet since 2025-10 [U], so under 1 year of history.
- Data/billing: S3 archives of order books, fills, asset contexts: "The requester of the data must pay for transfer costs." (.../historical-data) [V]. That is usage-billed (R2).
- Relevance: no fundamentals, no news; perp prices are a non-TV/IBKR price source (R1); the only conceivable use is a weekend sentiment gauge for mega-caps, not a model input. BTC for miners' economics is already a TradingView series [U].
- Verdict: NOT SUITABLE. Owner to confirm what was meant.

### S14 Attention proxies: Wikipedia pageviews and Google Trends
- Wikipedia [V doc.wikimedia.org/generated-data-platform/aqs/analytics-api/documentation/getting-started.html]: endpoint `.../metrics/pageviews/aggregate/[project]/[access]/[agents]/[granularity]/[start]/[end]`; that page's footer says "Content: CC BY-SA 4.0" (docs licence, not data). Per-article daily series from 2015-07, bulk dumps, CC0 data, rate limits: not found [U]. Counts are not revised, so PIT-friendly [U]. Free, flat.
- Google Trends [V title only]: "Introducing the Google Trends API (alpha): a new way to access Search Trends data" (developers.google.com/search/blog/2025/07/trends-api); body not retrievable, so window, access, cost and limits are [U]. Website indices are normalised 0-100 per query and sampled, so repeated pulls differ; unofficial scrapers risk ToS [U].
- Verdict: Wikipedia USE FREE (about 600 company pages, S layer, never stand-alone). Google Trends LOW PRIORITY unless the official API is open to the owner.

### S15 "EDC" — candidates only (not guessing; owner to say)
1. EcoDataCenter (EDC): Swedish AI/colocation data-centre builder, CoreWeave partner, private (Areim-owned), reported raise of ~EUR 450M in Mar 2025 [U: search summary of techcrunch.com/2025/03/04/coreweave-partner-ecodatacenter-racks-up-half-a-billion-dollars-to-build-more-sustainable-buildings-for-ai]. Fits the list's context, but is unlisted: an R2 counterparty record, not a tradable name.
2. Ticker EDC on NYSE Arca = Direxion Daily MSCI Emerging Markets Bull 3X Shares (leveraged ETF) [U, recalled].
3. Energy Development Corporation (Philippine geothermal power, PSE: EDC) [U, recalled].
4. Generic "edge/enterprise data centre" shorthand, no issuer [U].
5. Other private developers shortened to EDC, e.g. EdgeCore or EdgeConneX [U, recalled]. Possible ticker typos are not listed: any would be a guess.

## 3. Recommended FREE-FIRST stack ($0/month; engineering time only)
- P price/volume: TradingView/IBKR panel, unchanged. Identity history: EDGAR `tickers`/`formerNames` [V].
- B booked demand: EDGAR RPO via companyconcept/companyfacts (first `filed` per period = PIT, FY2018 on); submissions `items` containing 1.01 (plus 2.02/7.01/8.01 for press-release exhibits) with `acceptanceDateTime`; FTS phrase queries ("backlog", "remaining performance obligations", "multi-year", "take-or-pay") back to 2001; IR/exchange sites for non-SEC names via R2 hand curation.
- T tightness: dated tables from public releases, first-published value kept: TrendForce QoQ contract forecasts + monthly DRAM snapshot, CBRE/JLL vacancy/MW/preleased, LBNL annual queue GW, Dell'Oro capex growth, hyperscaler capex from 10-Q/K cash-flow lines and EX-99 commentary [U].
- N news/deals: R2 deals database from 8-K Item 1.01/EX-10/EX-99 and company releases; GDELT GKG filtered to theme-universe organisations; Alpaca-Benzinga archive if the S11 test passes.
- S sentiment: IBD email archive (forward only), Wikipedia pageviews, GDELT tone; never stand-alone.
- V pivot: EDGAR segment tables (SEC Financial Statement and Notes sets [U]) and FTS for first-contract or segment-change text.
- Known gaps: pre-2018 history (no RPO tag, no free TrendForce vintages) limits H6; the fix is Micron 10-Q text and SK hynix/Samsung releases first, then a priced option (Fiscal.ai KPIs 15+ y, TrendForce quote) after lane D reports coverage.

## 4. PAID upgrade path (owner's call; flat fees only)
| Step | Item | USD/mo | Adds | Condition |
|---|---|---|---|---|
| A1 | Fiscal.ai Pro | 49 (39 yearly) | 10 y KPIs, 15 y financials, estimate revisions; no export | only if Max is too much |
| A2 | Fiscal.ai Max | 99 (79 yearly) | 15+ y KPIs, 20+ y financials, Excel/CSV export, transcripts | judgment layer; confirm vintage + licence first (Q2) |
| B | Massive Starter + Benzinga news | 29 + 99 = 128 | PIT full-body Benzinga archive from 2009; Massive news from 2016 | only if S11 fails and Q1 clears |
| C | Quote needed, price not found | n/a | TrendForce membership; Fiscal.ai/Quartr/AlphaSense API; Dell'Oro/LightCounting reports | ask for a sample with dated vintages first |
- Totals: free-first $0 · +A2 $79 (yearly billing) or $99 (monthly) · +A2+B $207 or $227. Cash per year: A2 $948 yearly-billed; A2+B $2,484.
- Not in totals: step C (no public price), IBD (already owned), X, Hyperliquid. Not recommended: Massive Advanced $199, MarketSurge $149.99 (about $1,800 a year), IBD Leaderboard $69.99, IBD Digital $34.99.

## 5. Open licence questions (answer before any purchase or public use)
- Q1 Massive: does "Market Data" in the Individuals ToS cover news/Benzinga? May derived scores appear on the public Cockpit, or is a Business licence needed (price not found)? Any bar on storing or ML-training use?
- Q2 Fiscal.ai: written right to store KPIs/transcripts locally and derive signals; API licence terms; are values first-published vintages (PIT) or restated?
- Q3 Alpaca: is News on Basic? May Benzinga articles be stored and used for model training privately? Which timestamp is publication time?
- Q4 IBD: may the archived emails be machine-parsed for private features, and may derived ranks be shown publicly?
- Q5 TrendForce: may public QoQ forecasts and snapshots be tabulated privately and cited publicly? Quote for membership with dated history?
- Q6 CBRE/JLL/Cushman/Dell'Oro: terms for extracting numbers into a private dataset and citing them on the public site.
- Q7 GDELT: the only duty is citation; add a GDELT credit on any public page that uses it.
- Q8 EDGAR: User-Agent with contact; the 10 requests/second cap applies across all our processes, so one shared limiter is needed (like the IBKR 100-request cap).
- Q9 Public site: every third-party-derived number shown on markets.digantdc.com needs its own source check under the publish rules.
- Q10 Google Trends / Wikimedia: access terms for the alpha API; Wikimedia user-agent and rate policy.

## 6. Not checked (budget or blocked)
Cushman & Wakefield, LightCounting, Fiscal.ai terms and first-party pricing, investors.com pages, Massive Market Data ToS text, Google Trends API terms, Wikimedia rate limits, SEC Financial Statement and Notes sets, backlog-type XBRL tags other than RPO, company IR transcript coverage, the 2017-18 TrendForce archive depth, Financial Modeling Prep / Finnhub transcript APIs, Hyperliquid info-API limits.
