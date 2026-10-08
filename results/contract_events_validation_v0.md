# Contract events (lane D-N) - validation v0

Built 2026-10-08T06:35:55+00:00 by `code/build_contract_events_us.py validate`. Event set: 228 unique 8-K filings (229 symbol rows); confidence {'low': 97, 'high': 87, 'medium': 44}. Layer-N features count classes customer/supply/capacity/power at confidence high or medium.

## Recall against research/R2_deals.csv (verified deals, US supplier, an 8-K by the supplier within -3..+10 days)

- 54 verified deals map to a US 8-K filer; 42 had an 8-K in the window; 23 found -> recall 55% of deals with any 8-K, 64% of deals with an Item 1.01/7.01/8.01 8-K.
- Customer-contract deal types only (equity investments, JVs, M&A and investment frameworks removed): 21/31 = 68%; also removing deals whose only 8-K was an earnings release (Item 2.02): 21/24 = 88%.

| date | supplier | buyer | deal type | status | detail |
|---|---|---|---|---|---|
| 2024-06-03 | CORZ | CoreWeave | capacity lease | hit | capacity | CoreWeave, Inc. | R2 lead contract |
| 2024-12-18 | OKLO | Switch | master power agreement (non-binding) | miss | 8-K items 5.02 (no 1.01/7.01/8.01) |
| 2024-12-02 | MRVL | Amazon/AWS | contract | hit | supply | None | R1 customer warrant |
| 2025-03-10 | CRWV | OpenAI | contract | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2025-03-13 | AAOI | Amazon/AWS | warrant+purchase | hit | supply | Amazon.com, Inc. | R1 customer warrant |
| 2025-05-14 | CRWV | OpenAI | contract | miss | classified excluded (credit; R3 lead exclusion; direction unknown) - pr |
| 2025-06-02 | APLD | CoreWeave | capacity lease | hit | capacity | CoreWeave, Inc. | R2 lead contract |
| 2025-06-11 | TLN | Amazon/AWS | offtake | hit | power | Amazon Web Services | R2 lead contract |
| 2025-07-10 | MP | US Dept of Defense | equity+offtake | hit | supply | Apple Inc. | R2 lead contract |
| 2025-07-15 | MP | Apple | contract | hit | supply | Apple Inc. | R2 lead contract |
| 2025-08-06 | COHR | Apple | contract | miss | classified unclassified (None; P1 no deal sentence; direction unknown) - pr |
| 2025-08-06 | AMKR | Apple | MoU | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2025-08-14 | WULF | Fluidstack | capacity lease | hit | capacity | Fluidstack USA I Inc. | R2 lead contract |
| 2025-08-14 | WULF | Google | backstop+equity | hit | capacity | Fluidstack USA I Inc. | R2 lead contract |
| 2025-08-18 | INTC | SoftBank | equity investment | miss | classified excluded (securities; R3 lead exclusion; direction unknown) - pr |
| 2025-08-21 | GOOGL | Meta | contract | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2025-08-22 | INTC | US government | equity investment | miss | classified excluded (securities; R3 lead exclusion; direction unknown) - pr |
| 2025-09-08 | NBIS | Microsoft | contract | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2025-09-18 | INTC | Nvidia | equity investment | miss | classified excluded (securities; R3 lead exclusion; direction unknown) - pr |
| 2025-09-22 | NVDA | OpenAI | LOI | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2025-09-25 | CIFR | Fluidstack | capacity lease | hit | capacity | Fluidstack USA II Inc. | R2 lead contract |
| 2025-09-25 | CRWV | OpenAI | contract | hit | capacity | OpenAI OpCo, LLC | R2 lead contract |
| 2025-09-15 | CRWV | Nvidia | capacity backstop | hit | capacity | NVIDIA Corporation | R2 lead contract |
| 2025-09-30 | CRWV | Meta | contract | hit | capacity | Meta Platforms, Inc. | R2 lead contract |
| 2025-10-06 | AMD | OpenAI | supply+warrant | hit | supply | OpenAI OpCo, LLC | R1 customer warrant |
| 2025-10-13 | BE | Brookfield | investment framework | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2025-10-14 | AMD | Oracle | contract | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2025-10-21 | OWL | Meta | JV | miss | classified unclassified (None; P1 no deal sentence; direction unknown) - pr |
| 2025-10-28 | MSFT | OpenAI | contract | miss | classified unclassified (None; P1 no deal sentence; direction unknown) - pr |
| 2025-11-03 | IREN | Microsoft | contract | hit | capacity | Microsoft Corporation | R2 lead contract |
| 2025-11-03 | CIFR | Amazon/AWS | capacity lease | miss | classified excluded (credit; R3 lead exclusion; direction unknown) - pr |
| 2025-11-03 | AMZN | OpenAI | contract | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2025-11-11 | NBIS | Meta | contract | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2025-11-18 | MSFT | Anthropic | contract | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2025-12-01 | SNPS | Nvidia | equity investment | miss | classified excluded (securities; R3 lead exclusion; direction unknown) - pr |
| 2025-12-17 | HUT | Fluidstack (Google backstop; end user An | capacity lease | hit | capacity | Fluidstack | R2 lead contract |
| 2026-01-09 | VST | Meta | offtake | hit | power | Meta Platforms, Inc. | R2 lead contract |
| 2026-01-09 | OKLO | Meta | offtake/prepay | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2026-01-26 | CRWV | Nvidia | equity investment | miss | classified unclassified (None; P1 no deal sentence; direction unknown) - pr |
| 2026-01-27 | GLW | Meta | contract | miss | 8-K items 2.02,9.01 (no 1.01/7.01/8.01) |
| 2026-02-05 | ALAB | Amazon | warrant+purchase | hit | supply | Amazon.com, Inc. | R1 customer warrant |
| 2026-02-24 | AMD | Meta | supply+warrant | hit | supply | Meta Platforms, Inc. | R1 customer warrant |
| 2026-03-16 | NBIS | Meta | contract | no 8-K | no 8-K by the supplier within -3..+10 days (press release / 6-K / 10-Q only) |
| 2026-03-31 | MRVL | Nvidia | equity investment | miss | classified excluded (securities; R3 lead exclusion; direction unknown) - pr |
| 2026-04-09 | CRWV | Meta | contract | hit | capacity | Meta Platforms, Inc. | R2 lead contract |
| 2026-05-06 | HUT | Hyperscaler (unnamed high-investment-gra | capacity lease | miss | 8-K items 2.02,9.01 (no 1.01/7.01/8.01) |
| 2026-07-06 | WULF | Anthropic | capacity lease | hit | capacity | Anthropic PBC | R2 lead contract |
| 2026-07-20 | HUT | Same high-investment-grade tenant as May | capacity lease | hit | capacity | AEP Texas | R2 lead contract |
| 2026-07-20 | IREN | AI developers (named: Microsoft; NVIDIA; | contract | miss | 8-K items 2.02,9.01 (no 1.01/7.01/8.01) |
| 2026-07-27 | APLD | U.S.-based high investment-grade hypersc | capacity lease | miss | 8-K items 2.02,9.01 (no 1.01/7.01/8.01) |
| 2026-07-28 | CORZ | AMD | capacity lease | hit | capacity | Advanced Micro Devices, Inc. | R2 lead contract |
| 2026-06-30 | BE | Brookfield | investment framework (expansion) | miss | classified unclassified (None; P1 no deal sentence; direction unknown) - pr |
| 2026-02-01 | AMZN | OpenAI | contract (expansion) | miss | 8-K items 2.02,9.01 (no 1.01/7.01/8.01) |
| 2026-07-13 | WMB | Blackstone (with Apollo and KKR) | JV equity financing | miss | classified excluded (investment; R3 lead exclusion; direction unknown) - pr |

## Item-code financing rule check: 99 randomly sampled Item 1.01 + 2.03 filings (no 3.02/7.01/8.01) were fetched and classified anyway: {'excluded': 96, 'unclassified': 3} -> contract share 0.0.

## Unique event filings by effective year and class (all confidences)

| eff_date | capacity | customer | other | power | supply |
|---|---|---|---|---|---|
| 2015 | 1 | 2 | 5 | 0 | 4 |
| 2016 | 1 | 1 | 2 | 1 | 0 |
| 2017 | 2 | 0 | 5 | 0 | 3 |
| 2018 | 0 | 6 | 2 | 0 | 2 |
| 2019 | 0 | 1 | 5 | 0 | 2 |
| 2020 | 0 | 2 | 7 | 1 | 1 |
| 2021 | 0 | 2 | 9 | 0 | 1 |
| 2022 | 1 | 3 | 11 | 1 | 3 |
| 2023 | 1 | 2 | 9 | 0 | 7 |
| 2024 | 6 | 2 | 10 | 2 | 5 |
| 2025 | 17 | 9 | 7 | 5 | 6 |
| 2026 | 16 | 5 | 6 | 8 | 18 |

## 20 random event filings with their rule hits (seed 2026, drawn after the rules were frozen) - for human precision review

1. **AAOI** 2025-03-13 item 1.01 | supply | high | dir seller | cp Amazon.com, Inc. | $4000.0m | nany | R1 customer warrant | contract hits: - | exclusion hits: -  
   lead: On March 13, 2025, the Company entered into a Transaction Agreement with Parent (the "Transaction Agreement"), under which, among other things, the Company issued to Warrantholder a warrant (the "Warrant") to purchase up to an aggregate of 7,945,399 shares (th  
   https://www.sec.gov/Archives/edgar/data/1158114/000168316825001580/appliedopto_8k.htm
2. **MU** 2015-09-08 item 1.01 | supply | medium | dir seller | cp Intel Corporation | $nanm | nany | R2 lead contract | contract hits: supply:supply agreement; supply:supply agreement; supply:supply agreement; supply:supply agreement; supply:supply agreement; supply:supply agreement; supply:supply agreement; supply:supply agreement | exclusion hits: -  
   lead: Ltd., a wholly owned subsidiary of MTI ("MSA" and, together with MTI, collectively, "Micron"), and Intel Corporation ("Intel") entered into a (1) supply agreement (the "Amended and Restated Supply Agreement") that amends and restates the existing supply agreem  
   https://www.sec.gov/Archives/edgar/data/723125/000072312515000072/a20158-kintelsupplyagreeme.htm
3. **STDN** 2026-08-27 item 8.01 | supply | high | dir seller | cp Antares Nuclear, Inc. | $nanm | nany | R2 lead contract | contract hits: supply:supply agreement; supply:supply agreement | exclusion hits: -  
   lead: EX-99.1  2  antares_fuelxsupplyxagreem.htm  EX-99.1  Standard Nuclear Announces Fuel Supply Agreement with Antares Nuclear, Inc.   Antares signed a multi-year agreement to purchase TRISO fuel from Standard Nuclear for its microreactor powering fielded systems   
   https://www.sec.gov/Archives/edgar/data/2086716/000162828026059165/antares_fuelxsupplyxagreem.htm
4. **ORN** 2023-09-28 item 1.01 | customer | low | dir unknown | cp None | $121.0m | nany | R2 lead contract | contract hits: customer:contract award | exclusion hits: -  
   lead: On September 22, 2023, Orion Group Holdings, Inc.'s ("the Company") marine segment entered into a design-build contract with an undisclosed customer valued at approximately $120 million. In addition, the Company was recently awarded new contracts in both its c  
   https://www.sec.gov/Archives/edgar/data/1402829/000155837023016121/orn-20230922x8k.htm
5. **ASPI** 2024-10-30 item 8.01 | supply | high | dir seller | cp TerraPower | $nanm | nany | R2 lead contract | contract hits: other:framework / MOU / LOI; other:framework / MOU / LOI; other:framework / MOU / LOI; supply:long-term agreement; supply:supply agreement | exclusion hits: -  
   lead: EX-99.1  2  aspi_ex991.htm  PRESS RELEASE  EXHIBIT 99.1   October 30, 2024   ASP Isotopes Inc. enters into Term Sheet with TerraPower, LLC for Construction of a HALEU Production Facility   - Term sheet contemplates preparation of definitive documentation pursu  
   https://www.sec.gov/Archives/edgar/data/1921865/000147793224006744/aspi_ex991.htm
6. **TXNM** 2015-07-02 item 1.01 | supply | low | dir unknown | cp Westmoreland Coal Company | $nanm | 7.0y | R2 lead contract | contract hits: supply:supply agreement; supply:supply agreement | exclusion hits: -  
   lead: Coal Supply Agreement  On July 1, 2015, Public Service Company of New Mexico ("PNM"), a wholly owned subsidiary of PNM Resources, Inc. ("PNMR"), entered into a Coal Supply Agreement (the "CSA") with Westmoreland Coal Company ("Westmoreland"). The owners of SJG  
   https://www.sec.gov/Archives/edgar/data/1108426/000110842615000093/a07012015sjcccsa8-k.htm
7. **FWDI** 2019-02-04 item 1.01 | other | high | dir seller | cp Mooni International AB | $nanm | 3.0y | R2 lead contract | contract hits: other:distribution / reseller | exclusion hits: -  
   lead: On January 29, 2019, Forward Industries, Inc. (the "Company") entered into a three-year Distribution Agreement (the "Agreement") with Mooni International AB ("Mooni") and its owner, Staffan Bern (the "Owner"). Prior to the Company entering into the Agreement,   
   https://www.sec.gov/Archives/edgar/data/38264/000100329719000004/fi8k020419.htm
8. **SLNH** 2026-02-03 item 7.01 | power | low | dir unknown | cp Cormint Data Systems | $nanm | nany | R2 lead contract | contract hits: supply:supply agreement; supply:supply agreement | exclusion hits: -  
   lead: EX-99.1  2  ex99-1.htm  EX-99.1  Exhibit 99.1   Soluna Executes Equipment Supply Agreement with Cormint for 12 MW Kati 1 Deployment   Agreement is a blueprint for future deployments across pipeline  ALBANY, NY, February 3, 2026 - Soluna Holdings, Inc. ("Soluna  
   https://www.sec.gov/Archives/edgar/data/64463/000149315226004831/ex99-1.htm
9. **APLD** 2025-10-22 item 7.01 | capacity | high | dir seller | cp unnamed u.s. based investment grade hyperscaler | $5000.0m | 15.0y | R2 lead contract | contract hits: capacity:lease of MW / data center; capacity:MW of IT load; capacity:lease of MW / data center | exclusion hits: -  
   lead: EX-99.1  2  ad-harwood_prxfinal102225.htm  EX-99.1  Applied Digital Announces $5 Billion AI Factory Lease with U.S. Based Investment Grade Hyperscaler at Polaris Forge 2 ND Campus  Approximate 15-Year Lease Agreement to Deliver 200MW of Critical IT Capacity at  
   https://www.sec.gov/Archives/edgar/data/1144879/000114487925000076/ad-harwood_prxfinal102225.htm
10. **ASPI** 2026-08-20 item 7.01 | supply | high | dir seller | cp unnamed customers | $27.0m | nany | R2 lead contract | contract hits: supply:take-or-pay | exclusion hits: -  
   lead: Currently the Company has signed take-or-pay contracts with customers for approximately 75% of Phase 1 LNG and 15% of Phase 1 liquid helium.  
   https://www.sec.gov/Archives/edgar/data/1921865/000119312526358072/aspi-ex99_1.htm
11. **IMNM** 2024-01-08 item 1.01 | other | low | dir unknown | cp Zentalis Pharmaceuticals, Inc. | $nanm | nany | R2 lead contract | contract hits: other:license; other:license; other:license; other:license; other:license | exclusion hits: -  
   lead: License Agreement   On January 5, 2024, Immunome, Inc. (the "Company") entered into a license agreement ("License Agreement") with Zentalis Pharmaceuticals, Inc. ("Zentalis"), pursuant to which the Company received an exclusive, worldwide, royalty-bearing, sub  
   https://www.sec.gov/Archives/edgar/data/1472012/000110465924002059/tm242340d1_8k.htm
12. **MARA** 2022-04-05 item 1.01 | power | low | dir unknown | cp None | $nanm | nany | R2 lead contract | contract hits: customer:services agreement; power:energy/electricity supply; power:power purchase agreement | exclusion hits: -  
   lead: Amendment  to Material Definitive Agreements   On  March 31, 2022, Marathon Digital Holdings, Inc. (the "Company") amended its previously announced agreements with affiliates of Beowulf Energy LLC, a Delaware limited liability company (collectively and as appl  
   https://www.sec.gov/Archives/edgar/data/1507605/000149315222009124/form8-k.htm
13. **BTBT** 2025-04-15 item 1.01 | capacity | low | dir unknown | cp Cerebras Systems | $24.24m | 20.0y | R2 lead contract | contract hits: capacity:colocation | exclusion hits: -  
   lead: Entry into a Material Definitive Agreement   On April 11, 2025, Bit Digital, Inc. (the "Company") announced that through an affiliate of its wholly-owned Canadian subsidiary Enovum Data Centers Corp. ("Enovum"), it has secured the rights to a new data center s  
   https://www.sec.gov/Archives/edgar/data/1710350/000121390025032132/ea0238042-8k_bitdigital.htm
14. **PLUG** 2025-11-10 item 7.01 | power | low | dir unknown | cp None | $nanm | nany | R2 lead contract | contract hits: other:framework / MOU / LOI; supply:supply agreement | exclusion hits: -  
   lead: As part of this initiative, Plug has signed a non-binding Letter of Intent to monetize its electricity rights in New York and one other location and collaborate with a U.S. data center developer. The company's recently executed hydrogen supply agreement with a  
   https://www.sec.gov/Archives/edgar/data/1093691/000110465925108809/tm2530722d1_ex99-1.htm
15. **ORA** 2026-02-17 item 7.01 | power | low | dir unknown | cp NV Energy | $nanm | nany | R2 lead contract | contract hits: power:power purchase agreement; power:power purchase agreement; power:energy/electricity supply; power:power purchase agreement; power:power purchase agreement | exclusion hits: -  
   lead: EX-99.1  2  ex_921781.htm  EXHIBIT 99.1  Exhibit 99.1   Ormat Technologies Contact:  Smadar Lavi  VP Head of IR and ESG Planning & Reporting  775-356-9029 (ext. 65726)  slavi@ormat.com  Investor Relations Agency Contact:  Joseph Caminiti or Josh Carroll  Alpha  
   https://www.sec.gov/Archives/edgar/data/1296445/000143774926004369/ex_921781.htm
16. **RR** 2025-06-30 item 1.01 | customer | medium | dir seller | cp Beijing Kaiwu Tongchuang Technology Development Co. | $2.9m | nany | R4 lead conflict (contract first) | contract hits: customer:services agreement | exclusion hits: securities:securities offering  
   lead: On June 24, 2025, a majority owned subsidiary, Boyu Artificial Intelligence (Beijing) Technology Co., Ltd. (" Boyu ") of Richtech Robotics Inc., a Nevada corporation (the " Company ") entered into a Product Sales and Technical Services Agreement (the " Sales A  
   https://www.sec.gov/Archives/edgar/data/1963685/000121390025059641/ea0247585-8k_richtech.htm
17. **PSIX** 2019-10-02 item 1.01 | supply | high | dir seller | cp Doosan Infracore Co., Ltd. | $nanm | 1.0y | R2 lead contract | contract hits: supply:supply agreement; supply:supply agreement; supply:supply agreement | exclusion hits: -  
   lead: On October 1, 2019, Power Solutions International, Inc. (the "Company") and Doosan Infracore Co., Ltd. ("Doosan") entered into an addendum to the Supply Agreement, dated as of December 11, 2007 (the "Supply Agreement"), by and between Doosan and the Company, a  
   https://www.sec.gov/Archives/edgar/data/1137091/000119312519260350/d813946d8k.htm
18. **GOGO** 2016-06-03 item 1.01 | customer | medium | dir seller | cp American Airlines, Inc. | $nanm | nany | R2 lead contract | contract hits: customer:services agreement; customer:services agreement; customer:services agreement | exclusion hits: -  
   lead: On May 27, 2016, Gogo LLC, an indirect wholly-owned subsidiary of Gogo, entered into a letter agreement (the "Letter Agreement") with American, whereby Gogo and American agreed to amend the Third Amended and Restated In Flight Connectivity Services Agreement,   
   https://www.sec.gov/Archives/edgar/data/1537054/000119312516611955/d202580d8k.htm
19. **ATEN** 2026-08-05 item 1.01 | supply | medium | dir seller | cp None | $nanm | nany | R1 customer warrant | contract hits: - | exclusion hits: -  
   lead: The Warrant was issued, and the Warrant Shares may be issued, in reliance on the exemption from registration pursuant to Section 4(a)(2) of the Securities Act of 1933, as amended.  
   https://www.sec.gov/Archives/edgar/data/1580808/000158080826000041/aten-20260803.htm
20. **CC** 2023-06-02 item 1.01 | other | low | dir unknown | cp June 1, 2023, The Chemours Company | $1185.0m | nany | R2 lead contract | contract hits: other:framework / MOU / LOI; other:framework / MOU / LOI; other:framework / MOU / LOI | exclusion hits: -  
   lead: On June 1, 2023, The Chemours Company ("Chemours"), The Chemours Company FC, LLC ("Chemours FC"), DuPont de Nemours, Inc. ("DuPont"), Corteva Inc. ("Corteva") and E. I. du Pont de Nemours and Company n/k/a EIDP, Inc. ("E. I. du Pont" and, collectively with Che  
   https://www.sec.gov/Archives/edgar/data/1627223/000095017023025888/cc-20230601.htm
