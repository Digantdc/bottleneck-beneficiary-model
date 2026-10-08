# BOTTLENECK BENEFICIARY MODEL — the brief, made precise (iteration 1, 2026-10-08)
Working name: "Which companies are about to be paid by a bottleneck?" (model id to be assigned on the Hub; repo named by use case).
Resume protocol: read this file + PROJECT_STATE.md; lanes write research/*.md|csv and results/*; never replay a transcript.

## 0. What the owner asked (2026-10-08) → how this programme answers it
| # | Ask | Answer / where |
|---|---|---|
| 1 | MU, SNDK, MRVL, NBIS, NVDA, AMD doubled; were they "volatile"? The model is "just a volatility forecaster" | §1 measured answer (lane P: where these names ranked, and what share of +100% winners the volatility rank captures) |
| 2 | Incorporate shortages, news, sector analysis, sentiment | §2 layers T (tightness), N (news/deals), S (sentiment); data feasibility lane R3 |
| 3 | Small/new companies with huge backlog + multi-year, multi-billion agreements with large players (NBIS-type) | layer B (booked demand) + lane R2 deals/backlog database; H1/H3 |
| 4 | Business-model pivots into a bottleneck (IREN miners→AI compute); Nokia; SOFI | layer V (pivot) H4; mechanism is theme-agnostic, AI build-out is the first theme instance |
| 5 | Is +150% the right target? 30/50/100/200%? Which problem statement? | lane P: profit-ranked problem-statement table (label × horizon × universe) — H5 |
| 6 | Read everything about the AI supply chain, bottlenecks next 1–2 years, where big players put money (contracts with smaller players: power, substrates, cooling, compute) | lanes R1 (map + bottleneck forecast) and R2 (deals/capex/backlog) with citations |
| 7 | Sources: Hyperliquid, IBD, Polygon, Fiscal.ai, industry magazines, company sites (Google, Tesla, Meta, AMD, NVDA, MRVL, NBIS, TSMC, SK hynix, Samsung, SNDK, MU, MSFT, STX, LITE, AVGO, NOW, EDC?) | lane R3 diligence (what each provides, point-in-time depth, licence, cost); EDC unresolved — ask |
| 8 | Rebuild the features and the model from scratch; treat this as a starting point and improve on it | §2–§5; the improvements are listed in §6 |

## 1. The decision, the target and why M-001 is not this model
**Decision served.** Once a month (plus event triggers when a qualifying contract lands), pick ≤10 names for the 25% momentum/speculative
sleeve that are positioned to re-rate sharply over the next 6–12 months because (a) a supply-chain bottleneck is about to show up in their
revenue, or (b) booked demand has inflected (multi-year contract/backlog with a large counterparty), or (c) a credible business-model pivot
into a bottleneck has landed its first contracts. Output = ranked list with a written thesis per name (which bottleneck, what is booked,
what the market already prices), consumed as ranks; sizing stays human.
**What M-001 is (measured, not opinion).** A within-market rank of volatility shape: forensics showed +150% winners are the high-volatility,
deep-drawdown barbell; point-in-time fundamentals and events added little; a plain volatility sort ties it inside the top decile in every
market; its only edge is the order of the top 20 in the US. It answers "which names have lottery shape", not "which businesses are about to
inflect". The owner's verdict is accepted: this is a different model, not M-001 v6. M-001 stays as a quantitative candidate generator.
**Target — DECIDED 2026-10-08 by lane P (results/problem_statement_v0.md): problem statement v1 = each month, rank the point-in-time theme
universe by the chance of a TOP-QUINTILE 12-month excess return within the theme (Q5-12m; 20% base rate every month, so boom cohorts cannot
dominate training); +50%/12m reported beside it as the owner-facing label; 6-month Q5 as the early read; US theme first, then China/Japan/
Korea/Taiwan. Bar to beat (US theme, top-10, out of sample): M-001 +12.1 pp, volatility +10.4 pp, momentum +8.7 pp (none with CI > 0) →
clear +10 pp with CI > 0, Q5 precision ≥ 41% vs 27–29% for the free sorts, and hold across 2017–22, not only the AI boom. Retired labels:
+100/+150/+200% (70–86% of hits are top-volatility-tercile names; a volatility or momentum top-10 already hits them at 4–8× base).**
(Original text) Target (to be decided by evidence, lane P). The +150%/12m threshold has a 1–3% base rate and is dominated by volatility. Candidates:
+50% / +100% in 6 or 12 months; top-quintile 12-month excess return within the theme universe; a regression on 12-month excess return.
Chosen by a pre-registered profit-ranked table (precision, mean forward return of the top-10, drawdown, and how much of each label a
volatility sort already captures), before any feature is built.

## 2. Hypotheses (pre-registered positions; each gets a test and a benchmark)
- H0 benchmarks: 12-1 momentum within the theme universe; the M-001 volatility rank; analyst-revision momentum where available. Anything new must beat these out of sample at the top-10 cut.
- H1 booked demand: backlog/RPO growth and announced contracts (value ≥ 10% of market cap, investment-grade or hyperscaler counterparty) predict 6–12-month excess return beyond momentum; the effect scales with contract value / market cap (small suppliers re-rate most).
- H2 tightness: component tightness (price indices rising, lead times extending, "sold out through 20xx" statements, capacity utilisation) leads the beneficiaries' revisions and returns by 1–3 quarters.
- H3 capital flows: when large players sign with smaller counterparties (power, cooling, substrates, compute capacity), the counterparties re-rate within 1–2 quarters of the announcement, and a second leg follows first revenue recognition.
- H4 pivot: business-model pivots re-rate when the first contract lands, not when intent is announced; failed pivots are the wipeout tail.
- H5 target: +150% is the wrong label for this decision; +50–100%/12m or top-quintile excess return is both forecastable and economically better.
- H6 one-boom risk: a model fit on 2023–26 alone is a bet on one regime. Validation must include earlier bottleneck cycles (2017–18 crypto-mining GPUs/memory super-cycle, 2019–21 5G/cloud/EV battery/solar, 2021–22 semiconductor shortage) so the mechanism, not the AI boom, is what is tested.

## 3. Scope
Universe: a PIT theme universe across the 22 Cockpit markets (~300–600 names: compute, memory/HBM/NAND/storage, foundry/packaging/
substrates, optics/networking, power generation (gas turbines, fuel cells, nuclear/SMR, batteries), grid/transformers/switchgear, cooling,
data-centre shells/REITs/builders, neoclouds and pivoting miners, equipment/test/metrology, materials/water/helium, EDA/IP), each name with an
entry date (when it became a theme member) so history is not survivor-selected; plus a theme-agnostic booked-demand screen on every listed
name with filings data (backlog/RPO) so non-AI inflections (Nokia-type, SOFI-type) are not excluded by construction. Out of scope: options,
private companies, anything needing usage-billed or non-verified data. Market data only from TradingView/IBKR.

## 4. Data layers (verified, point-in-time, free-first; paid sources only with owner approval)
- P price/volume (Cockpit panel, TV) — momentum, volatility, drawdown (kept: momentum is a real effect).
- B booked demand — SEC XBRL RevenueRemainingPerformanceObligation / backlog concepts (PIT by filing date), 8-K Item 1.01 material agreements
  (EDGAR full-text search, acceptance timestamps), company press releases/IR; non-US: exchange filings where machine-readable.
- T tightness — memory contract prices (TrendForce/DRAMeXchange public summaries, Micron/SK hynix commentary), CoWoS/HBM sold-out statements,
  transformer/turbine lead times and backlogs (GE Vernova, Siemens Energy, Hitachi), data-centre vacancy/pre-leasing (CBRE/JLL public
  reports), interconnection queues (LBNL "Queued Up"), hyperscaler capex guidance (10-Q/K, calls). Monthly series with publication dates.
- N news/deals — a deals database (counterparty, supplier, date, value, duration, segment, source) from primary sources; GDELT (free, PIT)
  for global coverage; Polygon/Benzinga news and Fiscal.ai KPIs/transcripts if approved.
- S sentiment — IBD archive (owner's emails), earnings-call tone where transcripts exist, GDELT tone; never a stand-alone signal.
- V pivot — segment-mix changes from filings, first-contract events, capex re-direction.
Non-starters: "Hyperliquid" is a crypto derivatives venue (no equity fundamentals; only a BTC/hash-price proxy for miners' economics — confirm what was meant); X API is pay-per-use (rule conflict).

## 5. Success criteria (stated before modelling) and gates
Chronological walk-forward on the theme universe from 2017 (and the earlier cycles where data exists): the top-10 per month (liquidity-floored)
must deliver 12-month excess return over the theme universe > +10 pp with a month-block CI above 0, beat 12-1 momentum AND the M-001
volatility rank, and hit the chosen label at ≥ 2× the theme base rate. Rank-only outputs. Independent validation before any list leaves
SHADOW. Where PIT history is thin (contracts before 2022), the model component is published as a documented scoring framework, labelled
"judgment layer", separate from the validated quantitative layer — never blended silently.

## 6. Improvements on the starting point (assess-then-implement)
1. Mechanism first, theme second: booked demand / tightness / capital flows / pivot are general; the AI build-out is the first instance.
2. Label by evidence (lane P), not by assertion: +150% was never the owner's decision, it was v1's framing.
3. Momentum is kept as a feature and as the benchmark to beat (it beat M-022 in several markets).
4. Multi-cycle validation (H6) against the one-boom fit the owner's six examples invite.
5. Every name gets a thesis string built from the layers (which bottleneck, what is booked, what is priced), not a probability.
6. Free-first data stack with a priced upgrade path; subscriptions are the owner's call.

## 7. Lanes (parallel agents; outputs are files)
R1 supply-chain map + 2027–28 bottleneck forecast (research/R1_*) · R2 deals / backlog / capex database (research/R2_*) · R3 data-source
diligence incl. cost and PIT depth (research/R3_data_sources.md) · P problem-statement analysis on local panels (results/problem_statement_v0.*)
→ then D data build (PIT), F feature dictionary, M model + walk-forward, V independent validation, H Hub outputs + card + monthly job.

## 8. Owner decisions — RESOLVED 2026-10-08 (owner: 1 go ahead · 2 ignore Hyperliquid and EDC · 3 two-layer release accepted)
1. Approve non-TV news/fundamental sources: free (EDGAR, GDELT, IR sites, LBNL, CBRE/JLL summaries) now; paid (Polygon, Fiscal.ai, TrendForce) only after lane R3 prices them.
2. "Hyperliquid" and "EDC": confirm what was meant.
3. Accept the two-layer release (validated quantitative layer + labelled judgment layer) where contract history is thin.
