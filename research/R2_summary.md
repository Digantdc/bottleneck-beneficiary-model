# R2 summary — where the money is going (lane R2, 2026-10-08)
Files: `R2_deals.csv` (114 rows) · `R2_capex_backlog.md` (capex timeline, RPO series, pivots) · lane note `../state/LANE_R2.md`.
Evidence grades (important): **1 deal row is page-verified** (Nebius-Meta 6-K, quote in CSV) and 1 more is half-verified (Micron release confirms the
agreements exist, not the numbers). **95 rows rest on search summaries** (URL = best candidate from the result list), **17 on my memory** (`NOT-RETRIEVED`).
SEC XBRL series (Oracle, CoreWeave, ServiceNow RPO; 13-company RPO cross-section) ARE verified. Treat every CSV value as a lead to confirm on EDGAR before use.
Call budget used: 55 web calls = 48 WebSearch (many multi-clause) + 7 WebFetch (6 read OK: 4 SEC JSON, Micron 8-K ex99, Nebius 6-K ex99; 1 paywalled/truncated).

## 1. Headline reading (qualitative; no model was fitted)
1. **The big ratios sit in two pockets.** (a) Miner-turned-host / neocloud small caps: one lease or capacity contract is worth ~1-4x the supplier's
   pre-deal market cap (Applied Digital-CoreWeave $7B; TeraWulf, Cipher, Hut 8, IREN, Nebius at ~0.7-1.6x). (b) Amazon warrant-for-purchases deals
   (Applied Optoelectronics up to $4B, Astera up to $6.5B): potential purchases 0.3-4x mcap but non-firm. Mega-caps (Nvidia-Intel, Samsung-Tesla,
   Micron, Corning-Meta) sit at <0.1x: big dollars, no re-rating arithmetic.
2. **Counterparty = hyperscaler or a hyperscaler-backstopped intermediary.** Fluidstack (private) is the lessee at TeraWulf, Cipher and Hut 8 with a
   Google backstop (US$1.8B WULF, US$1.4B CIFR) and equity warrants (~5-14%): credit enhancement + equity kicker is how sub-IG lessors get financed.
   Microsoft ($60B+ across Nebius, IREN, Nscale, Lambda, CoreWeave - press), Meta (CoreWeave $14.2B+$21B, Nebius $3B+$27B) and Amazon (Cipher, Talen) are the direct payers.
3. **Backlog steps happen in one quarter, on a named contract.** Oracle RPO $137.8B (May-25) -> $455.3B (Aug-25) -> $664B (Aug-26); CoreWeave RPO $14.7B (Mar-25)
   -> $103.7B (Jun-26); control ServiceNow only 14.0 -> 29.0 in 3 years. Mid-2026 cross-section: GE Vernova RPO $176B, Broadcom $179B, Sandisk $59.8B, Dell $132B (all XBRL).
4. **Capex guidance has only moved up**: 2026 hyperscaler total ~$725B after July-26 prints (Alphabet $195-205B, Meta $135-145B, Amazon ~$220B,
   Microsoft CY26 $175-190B / FY27 ~$255B, Oracle FY27 up to $95B, TSMC $60-64B). Upgrades in the retrieved path cite component (memory) prices - the bottleneck feeds back into capex.
5. **Customer commitments are now financing instruments**: Sandisk LTAs (~$42B minimum revenue, >$11B guarantees/prepayments), Micron strategic customer agreements,
   Nvidia prepayment to Amkor ($1.5B), Nvidia equity into CoreWeave/Lumentum/Coherent/Marvell/Intel/Nokia/Synopsys, Apple prepay to MP ($200M), IREN 20% prepayment.
   Circularity (supplier funds the buyer that funds the supplier) is visible: Nvidia-OpenAI LOI, Nvidia-CoreWeave $6.3B backstop, AMD warrants to OpenAI/Meta.

## 2. H1 - booked demand (value / market cap)
- Supports H1 directionally: the largest day-moves in the retrieved set are small-cap suppliers with disclosed multi-billion contracts
  (APLD +42%, WULF +50-59%, IREN ~+30%, HUT +17.6% / +30%, MP +22.5%); large caps at 0.03-0.1x moved 9-30% only when the buyer was also an investor (INTC +30%, NOKIA +17%, MRVL +9%).
- Rank by value / mcap, not value alone (section 6; only 2 mcaps were retrieved, the rest are order-of-magnitude memory).
- Caveat: announcement-day moves only; subsequent drift was not measured (no price panel available to the lane). Post-deal weakness exists: Cipher "sells off as AI lease ramp stays distant"
  (Q2-26 coverage), Oklo down ~65% YTD 2026 (tikr headline) despite Meta/Switch frameworks. Booked demand without delivery is not protection.

## 3. H3 - lag from announcement to revenue (datable cases)
| Segment | Announcement -> first revenue | Evidence |
|---|---|---|
| Neocloud / host leases | ~6-12 months to first revenue, 12-24 months to run-rate | Core Scientific: contract 2024-06 -> colocation revenue $10.6M (Q2-25) -> $136.7M (Q2-26); TeraWulf Fluidstack 2025-08 -> HPC lease revenue $31.9M Q2-26; Cipher 2025-09/11 -> Q2-26 revenue only ~$25M, AWS 300MW "in 2026"; Nebius-Meta tranches from early 2027 |
| Custom silicon / GPUs | ~9-12 months | OpenAI-AMD and OpenAI-Broadcom first GW / racks 2H-26; Broadcom AI semis $16.7B in FQ3-26, FQ4 guide $21.7B |
| Memory / storage LTAs | 0-6 months (prepay + price floors) | Sandisk 3 LTAs FQ3-26 -> RPO $59.8B by Jul-26; Micron FQ4-26 revenue $54.2B |
| Fuel cells / turbines | 6-18 months | Bloom H1-26 orders >$8B vs 2026 revenue guide $3.9-4.2B; GE Vernova slot reservations 116GW, output ramp to 24GW/yr by 2028 |
| Nuclear (existing plants) | 1-4 years | Meta-Constellation Clinton from 2027; Google-NextEra Duane Arnold ~2029 |
| Nuclear (new build) / SMR | 4-10+ years | Oklo-Meta first power ~2030; TerraPower from 2032; NuScale-TVA still no definitive PPA a year on |
A "second leg at first revenue recognition" (H3) is plausible for leases and memory; for power it is a decade-scale option - do not treat power MoUs as near-term revenue in feature design.

## 4. Take-or-pay vs MoU by segment
- **Firm multi-year (take-or-pay-like):** compute-capacity leases/contracts (5-20y; prepayments; hyperscaler credit); memory/storage LTAs (3-5y, prepay, guarantees);
  existing-asset power PPAs (Talen 17y, Constellation 20y, Vistra 20y); grid-equipment orders with delivery dates (LS Electric 2027-29); Bloom firm tranches.
- **MoU / LOI / framework (non-binding or option):** OpenAI-Nvidia ($100B LOI), OpenAI-Samsung/SK hynix LOI, OpenAI-NEXTDC and OpenAI-Hitachi MoUs, Oklo-Switch 12GW and Equinix 500MW LOI,
  ENTRA1/NuScale-TVA 6GW, Brookfield-Bloom "up to $5B", Meta-TerraPower option units, Apple AMP partners. Value/mcap on these overstates booked demand.
- **Equity-kicker purchase commitments:** AAOI and Astera warrants vest only as Amazon buys - contingent, not take-or-pay.
- **Model implication:** carry a firmness flag (firm / option / LOI) and a counterparty tier; naive "announced value / mcap" mixes all three.

## 5. H4 - pivots
- Every datable large move came on the first **contract** day, not the intent day; Bitfarms (pivot announced, no contract found) fell on the announcement.
  Intent-to-contract lag where datable: IREN ~21 months (early-2024 intent -> Microsoft 2025-11), Nokia ~16 months (Infinera 2024-06-27 -> Nvidia 2025-10-28).
- Winners by mid-2026 are those with grid power + shell ready (Applied Digital $36B contracted, Hut 8 $26.6B, TeraWulf, Cipher $11.4B, Core Scientific >$24B potential, IREN).
  Failed / pending pivots were not enumerated - no wipeout rate can be stated from this lane.

## 6. 15 largest value / market-cap ratios found (evidence grade in brackets)
Only two market caps were retrieved from sources (Nebius ~$28B press; Nokia ~$34.5B derived from 166.4M shares = 2.9%). All others are my order-of-magnitude
recollection of pre-announcement caps (UNVERIFIED) - the D lane must replace them with Cockpit/TV caps on the announcement date.
| # | Deal (date) | Value $B | ~mcap $B | ~ratio | Grade |
|---|---|---|---|---|---|
| 1 | CoreWeave-Applied Digital (2025-06-02) | 7.0 | 1.5-2 | 3.5-4.5x | mcap memory |
| 2 | Amazon-Applied Optoelectronics warrant, purchases up to (2025-03-13) | 4.0 | ~1 | ~4x (contingent) | mcap memory |
| 3 | Nebius cumulative Microsoft+Meta (2025-09 / 2026-03) | 46 | 28 | 1.6x | press mcap |
| 4 | Fluidstack/Anthropic-Hut 8 (2025-12-17) | 7.0 | 4-5 | 1.4-1.7x | mcap memory |
| 5 | Fluidstack-TeraWulf (2025-08-14), +$1.8B Google backstop | 3.7 | ~3 | ~1.2x (1.8x with backstop) | mcap memory |
| 6 | Microsoft-Nebius (2025-09-08) | 17.4 | 17-18 | ~1.0x | mcap memory |
| 7 | Fluidstack-Cipher (2025-09-25) | 3.0 | ~3 | ~1.0x | mcap memory |
| 8 | Meta-Nebius (2026-03-16, VERIFIED value) | 27 | 28 | 0.96x | press mcap |
| 9 | AWS-Cipher (2025-11-03) | 5.5 | 6-7 | ~0.8x | mcap memory |
| 10 | Microsoft-IREN (2025-11-03) | 9.7 | 13-15 | ~0.7x | mcap memory |
| 11 | Amazon-Astera warrant, purchases up to (2026-02-05) | 6.5 | ~24 | ~0.27x | mcap memory |
| 12 | Brookfield-Bloom, up to (2025-10-13) | 5.0 | 23-25 | ~0.2x | mcap memory |
| 13 | Meta-Corning, up to (2026-01-27) | 6.0 | ~70 | ~0.09x | mcap memory |
| 14 | Apple-MP Materials (2025-07-15) | 0.5 | 8-10 | ~0.05-0.06x | mcap memory |
| 15 | Nvidia-Nokia equity (2025-10-28) | 1.0 | 34.5 | 0.029x | derived |
Unranked for lack of 2026 caps but probably top-10 on arithmetic: TeraWulf-Anthropic $19B (2026-07-06), Hut 8 two $9.8B leases (2026-05-06, 2026-07-20), Applied Digital +$20.2B leases (FQ4-26), Core Scientific >$24B potential.

## 7. Gaps I could not fill
- Verification: ~110 of 114 deal rows still need a page-level read (EDGAR 8-K Item 1.01 / 6-K / IR PR); the budget allowed 6 page reads.
- Market caps at announcement (2 of 114 filled) and any price path beyond announcement-day press figures; no Cockpit panel access.
- Capex guidance before 2025 and several 2025 interim steps are memory-only; backlog history by quarter exists only for Oracle, CoreWeave, ServiceNow (XBRL) and latest-print for the other ~25 names.
- Undisclosed values: Microsoft-Lambda, OpenAI-Samsung/SK, Meta-Nvidia, Anthropic-Google/Broadcom, Meta-Vistra/Oklo/TerraPower, Constellation/Google/Amazon PPAs, Caterpillar/AIP.
- Not searched: HK/India counterparties (.HK, .NS), Taiwan substrate/cooling contract values (.TW), Delta/AVC/Wiwynn, Schneider/Eaton/nVent/Modine/Trane named-hyperscaler orders,
  Seagate/WDC dollar backlog, Galaxy-CoreWeave Helios value, Crusoe, Lumen/Fujikura order values, SoFi. Row count (114) is below the 120-200 target for this reason.
- Source quality: enkiai.com, fourweekmba.com, datacentres.com "Research", beancount.io pages looked machine-written; one claim (Amazon buying Vantage for $8.2B, Feb-26) conflicts with scale and was excluded.
  SK hynix Q2-26 net profit (KRW93.9T) above operating profit (KRW60.5T) in one summary looks odd - check non-operating items before use.
- House rules: no Yahoo/yfinance or billed APIs used; web search and SEC public JSON only; press market caps are context, not model inputs.
