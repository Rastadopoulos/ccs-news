# Global CCS Monitor — follow-up implementation prompt for Claude Code

## 1. Implement the second editorial and evidence review

Work in `/Users/matthias/Documents/Claude-Code/01-CCS-Brief`. Implement and test the changes below locally. This is a follow-up to `CCS-EDITORIAL-IMPLEMENTATION-PROMPT.md`. Preserve that document. Read `CLAUDE.md`, `dashboard/EDITORIAL_STYLE_GUIDE.md`, `dashboard/README.md`, `dashboard/SCOPE.md` and the published `dashboard/index.html`. Where this prompt refines earlier editorial advice, use the refinement. Update the permanent guide and relevant documentation so the new rules survive unattended builds.

The baseline for this review is the 30 December 2026 edition. All dates, amounts, counts and example sentences below are review evidence or test cases. Reconcile them with the current files and original sources. Never hard-code them as current facts, overwrite newer evidence, or remove a legitimate record just to reproduce an example total.

Keep the 11 sections, navigation, visual identity, offline single-file HTML, accessible interactions, source archive, copyable citations, CSV export and revisions register. Preserve the improvements to holiday reporting, the distinction between the international datasets and selected register, the 22-project reporting explanation, the removal of the obsolete global map total, and the explicit limits on interpreting media sentiment.

Inspect the working tree first. Preserve unrelated edits and original source workbooks, raw reports and historical snapshots. Make durable changes upstream in curated inputs, calculation logic, generators, map payloads, JavaScript and tests. Do not patch only the HTML. Do not change the daily briefing or email distribution, introduce a paid service or require live AI or network calls during ordinary Saturday builds. Do not commit, push, distribute, dispatch workflows or send emails. Complete the local implementation and validation, then report the changes.

### Starting points

- `scripts/build_dashboard.py`, `scripts/reliability_dashboard.py`, `scripts/dashboard_editorial.py` and their map, archive, citation and summary functions.
- `scripts/build_reliability_model.py`, `scripts/build_entity_register.py`, `scripts/build_baseline_comparison.py`, `scripts/ingest_london_register.py`, `scripts/coverage_report.py`, `scripts/weekly_audit.py` and the authoritative source monitor and configuration.
- `dashboard/data/curation/` including funding-programmes, funding-enrichment, facility-performance, entity-seed, project-locations, edition-briefs, technology-briefs, policy-milestones, stage-changes and revisions CSVs.
- Generated funding programmes and commitments, regional tables, project and event registers, coverage, source metadata, quarterly records and exchange rates under `dashboard/data/`.
- `tests/test_dashboard_editorial.py`, existing dashboard and reliability tests and `.github/workflows/weekly-audit.yml`. Trace the real dependencies before editing.

## 2. First priority — reconcile funding before republishing the headline

The current A$127.7 billion headline is the rounded sum of A$127,686,053,600 in the reviewed model. Arithmetic alone cannot establish that these amounts are independent, exclusively attributable to CCS or equally certain. A$12.4 billion described as a minimum of published awards also requires reclassification.

Build a reproducible reconciliation from the original currency to every published aggregate. Classify programme limits, individual announcements and actual payments separately. Apply the same rules to indicators, tables, summaries, country cards, regional figures, downloadable records and citations.

### A. Identify overlapping programmes

The US Bipartisan Infrastructure Law carbon management entry is US$12.5 billion (A$19.125 billion). The Regional Direct Air Capture Hubs entry is US$3.5 billion (A$5.355 billion). The US Department of Energy describes regional hubs as part of the broader carbon management package.

Check the exact scope of the US$12.5 billion appropriation against the original statutory or agency breakdown. DOE's approximate US$12 billion description does not settle every boundary of the US$12.5 billion figure. Establish the overlap and document its basis.

- Give programmes stable IDs, parent IDs and scope relationships. Resolve partial overlaps, repeated announcements, phases and revised allocations. Reject cycles and duplicate inclusion.
- If the hubs are included in the parent, count their limit once within the parent. Display the hubs underneath as “Included in the US carbon management allocation”. Preserve the individual hub awards in a separate awards view.
- Do the same reconciliation independently for awards and payments. Avoid adding a programme-wide award total and its component awards.
- If overlap is unresolved, disclose it and withhold the affected aggregate or report a clearly defined subtotal of independent amounts. Do not subtract a suspected overlap automatically.

Sources to check include the US DOE [Heartland Regional Report, p. 8](https://www.energy.gov/sites/default/files/2024-10/Heartland%20Regional%20Report_10.29.24%20FINAL.pdf#page=8), [Midwest Regional Report, p. 8](https://www.energy.gov/sites/default/files/2024-10/The%20Midwest%20Regional%20Report_10.29.24%20FINAL.pdf#page=8) and Global CCS Institute, Global Status of CCS 2024, pp. 21 and 33, as cited in the programme register.

### B. Separate Japan's estimate from published limits

The Japan record derives US$26 billion (A$39.78 billion) from an expected 20% share of a US$130 billion ten-year climate transition bond programme. This represents about 31.2% of the reviewed headline. Check Global Status of CCS 2024, p. 41, and Japanese government documentation. Verify whether the expectation refers to the whole programme or a particular tranche.

Unless supported by a separately published allocation, classify it as an indicative estimate and exclude it from published CCS-specific limits and committed funding. Retain the calculation and uncertainty.

Example if the basis checks out:

> CO2CRC estimates that a 20% share of Japan’s US$130 billion climate transition bond programme would represent US$26 billion for CCS. The allocation remains unconfirmed.

Review-only sensitivity check: removing the potential US overlap alone gives approximately A$122.3 billion. Also setting aside the Japanese estimate leaves approximately A$82.6 billion. Neither figure is an approved replacement headline. Verify all remaining rows before publishing a new subtotal.

### C. Rebuild the awards and payments classification

Use distinct fields for the financial instrument, decision stage, conditionality, payment status, coverage period and evidence. Preserve “up to”, “approximately”, “pending approval” and similar qualifiers. Distinguish proposed, announced, appropriated, allocated, selected for negotiation, contracted, paid, withdrawn and cancelled amounts. A contract may have a conditional ceiling and several payments. Avoid counting transitions as new money.

Review all five contributors to the former A$12.4 billion “at least” claim:

| Programme | Reviewed amount | Question to resolve |
|---|---:|---|
| US carbon management | A$3.366bn | How much was awarded and how much was still in negotiation? |
| US regional direct air capture hubs | A$1.836bn | Was “up to US$1.2bn” selected, signed or paid? Does it overlap the parent? |
| Norway Longship | A$2.486bn | Distinguish the state contribution from executed contracts and documented payments. |
| German carbon contracts | A$4.393bn | Separate conditional ceilings, required approvals and verified payments. |
| Flanders | A$332m | Distinguish pre-allocation from a final award. |

Also check Denmark's ACCSION contract. The register describes a signed contract and missing awards information. Future payments and a contract ceiling are separate facts. Check India's approval stage and all other entries for similar mismatches.

Use “at least” only for a documented non-overlapping minimum. Incomplete coverage alone does not establish a lower bound when conditional maxima are included. If figures cannot be reconciled, use:

> Published decisions include allocations, projects selected for negotiations and contracts with conditional payment limits. The available disclosures do not support a consistent total for signed awards or payments.

### D. Reassess individual announcements and cancellations

Audit the A$26.9 billion across 28 government funding announcements. Five examples, about A$8.54 billion or 31.8% of that reviewed total, warrant closer inspection. They are candidates for investigation, not automatic exclusions.

| Reviewed announcement | Amount to check |
|---|---:|
| California industrial incentives under cap-and-invest reforms | A$6.12bn |
| European energy infrastructure call | A$996m |
| EU Innovation Fund industrial heat auction | A$664m |
| US coal modernisation projects evaluating CCUS | A$535.5m |
| NSW Net Zero Manufacturing round | A$225m |

For each, identify the eligible technologies, the amount specifically attributable to CCS, award stage, transaction identity and primary source. Show the whole programme separately when the CCS share is unknown. Apply this to multinational, mixed-purpose and private project costs too. Keep Tangguh’s approximately US$7 billion whole development separate from any identified CCS cost.

Distinguish withdrawn committed support from redirected future spending plans and cancelled project costs. Explain why the UK announcement of about £20 billion of future spending redirected to housing may be outside the A$673 million withdrawal figure. Verify the relationship to the existing UK £21.7 billion cluster programme, the £200 million grant change and Viking support. Do not assume they are the same funding. Provide a short reconciliation beside the table.

Change “Payments to contractors” to “Reported supplier contract values” unless payment is evidenced. Do not add supplier contracts to parent project costs. Keep loans, grants, uncapped tax credits, conditional carbon contracts and equity separately identifiable.

Remove the A$39.4 billion status-weighted illustration from public reporting, including the main funding section, map payload and public exports. Preserve it in internal analytical documentation with its weights and limitations. It mixes financial concepts and has no demonstrated forecasting interpretation.

### E. Show how the total was calculated

Provide an expandable table and reproducible CSV containing country or bloc, programme, parent, original amount and currency, applicable period, amount attributable to CCS, classification, status, exchange rate and date, AUD equivalent, inclusion or exclusion reason, source document, date, page and link. Include a subtotal by comparable category. Keep the records for excluded and uncapped instruments visible.

Example wording, with counts recalculated for each build:

> CO2CRC tracks [N] CCS-specific programmes. [M] have separate published limits that can be added without overlap. Together these limits total [amount] over the programmes’ lifetimes. Uncapped tax credits, estimated allocations and funding open to other technologies are shown separately.

The reviewed count of 11 includes uncapped US 45Q. Show tracked and contributing populations separately. Do not present the tracked selection as exhaustive worldwide funding. Until reconciled, use a coverage indicator instead of a questionable dollar headline.

Relevant starting sources include the [UK Government announcement of 17 December 2026](https://www.gov.uk/government/news/pm-announces-60bn-fund-for-biggest-council-house-building-revolution-in-40-years-17-december-2026), [German ministry announcement of 14 December 2026](https://www.bundeswirtschaftsministerium.de/Redaktion/DE/Pressemitteilungen/2026/12/20261214-co2-differenzvertraege.html), linked project sheets and the source pages recorded in the funding register. Confirm each source supports the exact claim before citing it.

---

## 3. Australia — use the most recent comparable operator disclosures

Extend the performance register and source monitor. Keep historical observations with source, publication and retrieval dates, reporting start/end, unit, gross or equity basis, actual or design status, qualifiers, verification status and precise locator. Choose the latest eligible reporting period available by the edition date. Do not let the latest retrieval of an older record displace newer evidence. Preserve the London Register's historical series unchanged.

### Gorgon

Check Chevron Australia's [Environmental Performance Report 2026, sections 7.1–7.5, p. 83](https://australia.chevron.com/-/media/australia/our-businesses/documents/gorgon-and-jansz-feed-gas-pipeline-environmental-performance-report-2026.pdf#page=83), revision 9 November 2026, and [the report summary](https://australia.chevron.com/-/media/australia/our-businesses/documents/gorgon-and-jansz-feed-gas-pipeline-environmental-performance-report-2026.pdf#page=10).

- Financial year 1 July 2025 to 30 June 2026: 5,545,286 tonnes CO₂e removed and available for injection and 1,456,124 tonnes CO₂e injected.
- The resulting 26.3% is the share of available reservoir CO₂ injected. It is neither design capacity utilisation nor a regulatory compliance assessment.
- The summary covers 10 August 2025 to 9 August 2026 and reports cumulative injection exceeding 13 million tonnes CO₂e. Keep the two time windows distinct.
- Replace the stale 2023 annual figure and March 2026 cumulative figure in the current Australian comparison when verified. Retain them as dated historical records. Link to the sections discussing pressure management constraints and planned improvements.

### Moomba

Check [Santos, Third Quarter Report 2026, p. 14](https://www.santos.com/wp-content/uploads/2026/10/2026-Santos-Third-Quarter-Report.pdf?emulatemode=2#page=14) for more than 2.5 million tonnes CO₂e stored on a gross basis since September 2024 and the impact of Cooper Basin flooding on CO₂ availability. Retain the [earlier milestone disclosure](https://www.santos.com/news/moomba-ccs-project-achieves-historic-emissions-reduction-milestone/) with its own date.

Look for a newer comparable annual disclosure. If none is available, label approximately 1 Mt CO₂e in FY2024–25 as a partial operating year from September 2024. Never annualise it silently, infer annual injection from a cumulative milestone or substitute the 1.7 Mt/year design figure.

In the Australian table show facility, operator, commissioning date or first injection, design capture and injection separately, actual volume and period, cumulative figure and date, operating constraints and source links. Avoid combined injection capacity across CO₂ and CO₂e labels unless the physical basis and conversion are documented. Keep the 8.4% Australian share only when numerator and denominator are comparable capture capacity from the same source edition.

Example analysis, subject to current evidence:

> Chevron identifies reservoir pressure management as a constraint at Gorgon. Santos reports that flooding reduced the CO₂ available for capture at Moomba. These different operating conditions help explain why design capacity alone cannot establish how much CO₂ a project stores.

Schedule a quarterly evidence review through existing monitoring mechanisms for Gorgon, Moomba, Bonaparte, CarbonNet, Angel, Cliff Head and other material Australian projects. Record status, evidence date, next milestone and outstanding approvals. Identify stale sources and newer report candidates for review. Continue using the last verified dated observation when necessary and visibly qualify it. Do not treat a missing local observation as proof that no disclosure exists.

## 4. Opening, weekly developments and scientific interpretation

- Rename “CO₂ stored underground since 1996” to “Recorded geological CO₂ storage, 1996–2024” for the reviewed edition. Generate both years from the London Register metadata. Keep the project count and enhanced oil recovery qualification adjacent.
- Show one short coverage line near the date. Keep holiday details in Section 1 only. Distinguish the 14-day monitoring assessment from the editorial comparison period and the full archive.
- Separate last generated preview, last archived board edition and confirmed distribution date. Prefer “This edition covers developments recorded since the previous archived board edition of 24 October 2026” when supported. Do not infer distribution from file creation. Preserve extended interval handling and same-day repeatability.
- Count records separately from unique underlying developments and distinct projects. In the reviewed edition use “652 source records, comprising 440 from regular monitoring and 212 entries from periodic reports”. Explain that multiple records can describe one event. Use consistent nouns in the archive, map, regional totals, filters and exports. Count unique events only when a documented matching rule supports it.
- Apply the main editorial standards to secondary lists including “Also recorded in this period”, policy and technology summaries, Australian fallback cards and map text. Inspect `also_recorded()`, `select_developments()` and date fallbacks. Keep verbatim titles in the archive. Elsewhere use reviewed or conservative evidence-based summaries, define abbreviations, and avoid attributing a recording date to the original publisher.

Examples:

| Current shorthand | Suggested public wording |
|---|---|
| Ozona and Marubeni reach FID on Pawnee | Ozona and Marubeni approve investment in the Pawnee CO₂ storage project in Texas |
| Acorn CCS cluster left in funding limbo | Future financing remains uncertain for Scotland’s Acorn CCS project |
| Malaysia launches CCUS Roadmap 2050 | Malaysia publishes its long-term strategy for carbon capture, utilisation and storage |
| JOGMEC | Use the full verified agency name and explain its role at first use |
| £200m grant | £200 million grant |

For Quest, cite [Schultz et al., Geophysical Research Letters, DOI 10.1029/2026GL126186](https://doi.org/10.1029/2026GL126186) rather than relying solely on ScienceAlert. Preserve the researchers’ attribution and modelling uncertainty. Identify the magnitude scale if quoting the April and May earthquakes. Distinguish observations, model results and general implications.

> **CO2CRC analysis** — The study highlights the importance of assessing faults and pressure changes beyond the immediate injection area. The authors identify uncertainty in modelling pressure changes at considerable distances from the wells. The findings warrant further investigation of regional pressure propagation and seismic monitoring requirements.

### Add a short CO2CRC assessment below the indicators

Aim for 150–250 words and three or four linked conclusions when evidence supports them. Allow a shorter assessment or omit it when evidence is insufficient. Distinguish the latest week’s developments from longer-term context. Cite the underlying section and original evidence for each statement. Use reviewed, dated, expiring commentary or deterministic comparisons with explicit eligibility conditions. Do not repeat stale commentary merely to fill space.

Illustrative themes for the reviewed edition:

1. **Infrastructure expanded faster than capture capacity.** From July 2025 to July 2026 the Global CCS Institute’s operating facility count grew by about 47%, compared with roughly 6% growth in annual capture capacity. New transport and storage facilities can increase the count without adding capture capacity.
2. **Government support is changing.** Contrast Germany’s conditional industrial contracts with the UK’s redirection of planned support for additional clusters. Avoid inferring a global funding trend from two countries.
3. **Operating constraints differ.** Use the Gorgon and Moomba evidence above to explain why installed capacity does not establish actual storage.
4. **Reported storage remains incomplete.** The London Register contains 2024 values for 22 of 46 projects. Differences in period, scope and measurement prevent a direct comparison with 2026 capture capacity.

## 5. Deployment, technical language and precision

Explain the selection of the 33-entry register using only documented selection criteria. Investigate relevance to Australia or CO2CRC, technical significance, materiality and available evidence. If selection is discretionary, say so. Distinguish all entries from facilities contributing to each row and provide a route to those records.

Verify [London Register 2025, DOI 10.5281/zenodo.18016847](https://doi.org/10.5281/zenodo.18016847) and project notes before making claims about recycled CO₂. Distinguish gross injection, fresh supply, recirculation, estimated retention and verified net emissions avoided. Clarify whether enhanced oil recovery accounting varies by site or remains unknown. Do not imply the 326.52 Mt attributed to enhanced oil recovery is independently verified net climate abatement. Separate the register's classifications from CO2CRC's own derivations.

Use common presentation functions and units across prose, cards, charts, hover text and tables. Keep exact source precision in calculations and exports. Round once, using a documented decimal rounding rule. Proposed defaults:

- London Register summary and prose use one decimal place, e.g. 384.6 Mt and 33.2 Mt. Keep detailed figures available. Explain any difference caused by rounding component values independently.
- For the selected project comparison use a consistent Mt/year column, normally one decimal, with precision increased for materially small rates. Examples: 16.0, 1.3 and 1.7 for 16, 1.25 and 1.685 under half-up rounding. Preserve 0.07 as 0.07. Where rounding would materially distort a comparison, prefer a consistent, more precise column or a clearly identified detailed view. In prose use 422,000 and 70,000 tonnes per year. Do not round a positive value to zero or convert missing data to zero.
- Drop unnecessary monetary decimals: A$673 million and A$390 million. Preserve meaningful amounts such as A$10.2 million. Recalculate percentages before display rounding.

## 6. Map, archive and geographical accuracy

### Funding and mapping

Separate CCS-specific programme limits, broader eligible programmes, documented awards or contracts and actual payments where supported. Align each layer with the corresponding worldwide measure, dates, conversion basis and exclusions. The reviewed map includes multi-technology programmes in its country funding layer while the headline excludes them. Label why country totals can differ from worldwide totals, including EU-wide measures. Preserve the distinction between discovery tags and single-location accounting.

Give zero, unavailable amount, no tracked programme, outside coverage and inapplicable measures distinct text and appropriate visual treatment. Replace “Hatching means that no figure has been published” with a legend generated for the selected measure. Keep country selection, pinning, touch, keyboard access and reset consistent.

Label the older 23-site layer “Historical project locations — incomplete coverage”. Keep coordinates indicative. Retire the older layer only when the current register can replace it reliably. Never promote a historical subset to a world total or invent coordinates.

Inspect `#ccs-map-data` separately from displayed text. The reviewed HTML embeds internal notes that the current card code does not appear to render. Treat the complete distributed HTML as public. Use an allowlist of fields required by the interface. Keep curator notes, raw quotes, review IDs and superseded commentary in local source files. Remove unused internal narrative and weighted scenario fields from the public JSON. Preserve necessary source attribution and public caveats.

| Example in embedded data | Public treatment |
|---|---|
| UK “corpus record 2026-07-16#01”, “drawdown” | Omit the ID. If verified, explain that the Viking grant draws on the existing programme. |
| Japan “DERIVED FIGURE, not a stated one” | Use the conditional estimate wording above. |
| Germany “This row previously carried the whole €5bn…” | Keep the history in Revisions and corrections only. |
| “pot”, “ring-fenced CCS pot” | Use fund, allocation or dedicated CCS funding as appropriate. |

Normalise repeated whitespace in display labels for ShengLi Oilfield and Core Energy Otsego County EOR Operations. Verify the correct project name for “CO2 EOR Project Crotia” before displaying “CO₂ EOR Project Croatia”. Keep a documented display alias and the original source string. Never mutate source documents, remove identity keys or create duplicates through spelling corrections.

### Project association and country filters

The phrase “Project association unconfirmed” can undermine confidence in the news itself. The reviewed HTML contains it 156 times. Separate identification of a project mentioned in the article from membership of the detailed register and from verification of the report.

- Display the source-supported project name even if no detailed register link exists. Where helpful add “Outside the selected register” only for confirmed non-membership.
- For uncertain matching use “No register link” or a dash with a legend, never an unsupported claim of exclusion. Use “General item” only for genuinely non-project news.
- Test Abadi (Masela) LNG, Northern Lights Phase 2, Broadwing Energy and Acorn CCS. Do not add them to the capacity register simply to improve the archive label.

Correct geographies upstream after checking the evidence. Use the physical site for developments and the responsible jurisdiction for national policy or licensing. Keep genuinely multinational and unresolved items distinct. Preserve multi-country searchability without duplicating financial totals. Check these cases in the rendered filters, map, regional summary and CSV:

| Record and source | Expected geography |
|---|---|
| [Abadi (Masela) investment decision request](https://economy.okezone.com/read/2026/12/18/320/3260766/proyek-lng-masela-dikebut-bahlil-siapkan-jalan-bagi-fid), recorded 21 December | Indonesia |
| [Five UK North Sea storage licences](https://www.upstreamonline.com/carbon-capture/uk-awards-5-new-carbon-storage-licences/2-1-2082763), 3 December | United Kingdom |
| [Fluor and Federated Co-operatives, Saskatchewan](https://carbonherald.com/fluor-wins-new-carbon-capture-deal-with-federated-co-operatives-in-canada/), 10 December | Canada |
| Acorn CCS ownership, 7 December and 24 November | United Kingdom |
| [Northern Lights Phase 2](https://new.abb.com/news/detail/141144/abb-awarded-additional-contracts-for-expansion-of-northern-lights-ccs-project) | Norway |
| [Broadwing Energy, Illinois](https://carbonherald.com/google-backed-illinois-power-plant-advances-with-carbon-capture/) | United States |

Check the remaining global or unallocated records for similar omissions. Use reviewed aliases and exceptions, with ambiguous cases queued for review. A headline mentioning a country, shareholder or headquarters alone is insufficient evidence of project location.

---

## 7. Policy, science and media

### Regulatory certainty

Use legislation, regulator publications, ministerial guidance or gazetted instruments for precise legal claims. Verify the Japanese 10-year handover and 30-year management provisions, scope, exemptions, legal instrument and effective date. Where only industry reporting is available, write “Industry reporting indicates that the new guidelines require …” and mark primary-source confirmation as outstanding. Avoid presenting a secondary account as a confirmed legal obligation.

Use distinct, accessible text labels for statutory deadline, government request, corporate target, scheduled start and contractual deadline. Indonesia’s January 2027 request is a useful example. A passed date does not establish completion. Keep EU capacity targets separate from producer obligations.

### Technology and research

Separate “Research developments during this reporting period” from “Selected technologies under continuing observation”. Give dates for background material. Use Australian English except in formal names and original titles.

- Replace “CSIRO builds a A$10.2 million automated laboratory” with “CSIRO builds an automated carbon capture research laboratory worth A$10.2 million”. In the body use “through a partnership with the Western Australian Government valued at A$10.2 million”. Verify against [CSIRO’s project announcement](https://www.csiro.au/en/news/All/Articles/2026/October/CCMAC).
- Otway: use CO2CRC project evidence. Verify planned volume, actual start, measured cumulative injection, completion and current status separately. Do not infer active injection on the publication date from a quarterly summary. Remove “This is CO2CRC’s own research”. Use “research programme” in ordinary prose.
- Suggested copy: “CO2CRC and Japan’s Research Institute of Innovative Technology for the Earth (RITE) are testing whether injecting CO₂ as very small bubbles can improve injection efficiency and the use of reservoir pore space.” State the approximately 10,000-tonne planned volume only if verified. Add the latest dated operational fact separately. Start with [Otway International Test Centre](https://co2crc.com.au/otway-international-test-centre/) and [CO2CRC Annual Report 2024–25, p. 40](https://co2crc.com.au/wp-content/uploads/2026/07/CO2CRC_Annual_Report_2024_2025.pdf#page=40). A project description alone is insufficient for a live operating claim.
- Machine learning: verify [Bayanov et al., Gas Science and Engineering, DOI 10.1016/j.jgsce.2026.205985](https://doi.org/10.1016/j.jgsce.2026.205985) against the [research summary](https://phys.org/news/2026-12-screens-storage-scenarios-faster-full.html). Suggested copy: “On test cases held back from training, the model closely reproduced the simulated trapping results. Its R² scores ranged from about 0.92 to 0.94, where 1.0 indicates a perfect fit to those test values. Agreement with a simulation does not establish performance at a real storage site.” Never translate R² into percentage accuracy, storage efficiency or a probability of success.

### Media and community

Keep the existing selection-bias and public-opinion limitations. Explain the actual inclusion rule. In the reviewed code it selects the media category or titles containing “opinion”, “letters:” or “community”. Generate the explanation from the implemented rule so it stays accurate.

Add a subject breakdown for CCS generally, project economics, government support, storage risk, individual projects and community or environmental effects. Show critical, neutral, supportive and unclassified counts with denominators. Use reviewed subject tags, allow unknowns and explain how multiple subjects are counted. Avoid inferring attitudes towards the industry from a single project criticism. Keep project progress, editorial tone, community responses and representative surveys distinct. If evidence is insufficient for a cross-tabulation, give the coverage limitation and queue records for review.

## 8. Make the publication reproducible

The reviewed archive has 212 periodic records pointing to the same [general Institute publications page](https://www.globalccsinstitute.com/resources/publications-reports-research/). Of these, 187 lack an individual publication date. These are separate issues. Preserve unavailable dates as unknown and never substitute a quarter-end or the CO2CRC recording date as an article publication date.

Create report-level metadata keyed by report ID and link records to the relevant edition, page, section, publisher, publication date where known, official URL or DOI and primary evidence where available. Backfill the Q2, Q3 and China update records from authorised source materials. Verify page numbers, edition titles and links. Where access is restricted, name the document and mark it “Members only” if confirmed. Label a directory as “Publisher’s publications index”, never “Read original source”. Report unresolved references rather than inventing locators.

Add two citation options to major measures:

1. **Cite this dashboard** — CO2CRC, title, edition date, section or indicator, and stable edition link only if one exists.
2. **Cite the underlying evidence** — all contributing sources, authors or issuers, edition, date, page, table or section, DOI or URL, and calculation or conversion notes for derived results. A multi-source comparison must cite both datasets. A funding aggregate must link to its supporting programme table. Australian performance needs the relevant individual operator reports.

Retain selectable plain text and offline copy fallback. Preserve attribution in CSV exports. Include records’ original publication and recording dates, project name, country, register link status and correction reference. Keep formula protection and full precision.

Preserve original headlines in the archive. Attach “Subsequent clarification available” to superseded records and link to a stable entry in Revisions and corrections. Example: the 26 October Bonaparte headline suggests full control. Link it to the 29 December correction about the proposed 74% holding subject to approval, with a dated [source for the ownership change](https://www.offshore-mag.com/energy-transition/news/55415216/inpex-bonaparte-ccs-project-offshore-australia-enters-feed-as-inpex-moves-to-increase-stake). Verify later outcomes before claiming current ownership. Add revision entries for every material figure or classification changed in this implementation.

## 9. Prove the changes survive future editions

Run the existing suite before and after, using the repository environment and actual workflow order. The previous review saw 67 passing editorial tests, including a standard fixture dated 29 December 2026. Preserve historical fixtures and add coverage of the actual current build, the generated HTML and unattended future builds. Avoid tests limited to matching fixed wording or figures. Use isolated temporary inputs, output folders and snapshot histories for simulations. Exclude future evidence from as-of builds.

### Required regression cases

1. Funding hierarchy and overlap: parent plus child, partially overlapping programmes, changed names, multiple articles, an unknown amount and an uncapped tax credit. Check limits, awards and payments independently.
2. An estimated share cannot enter a published limit. A conditional maximum, selection or negotiation cannot be labelled paid or counted as a minimum executed award. Confirm mixed-purpose amounts stay out of dedicated totals. Validate the UK future-plan distinction.
3. Recalculate contributing counts, exchange conversions, currency basis and totals from the displayed funding evidence. Reconcile each corresponding headline, map, table, CSV, citation and summary. Require an explicit reason for scope differences.
4. Test newer and superseded operator disclosures, partial years, mismatched reporting periods, gross versus equity volumes, CO₂ versus CO₂e and denominators. Check the Gorgon availability ratio separately from design utilisation. Protect Moomba’s capacity/actual distinction.
5. Verify zero, unknown, outside coverage and inapplicable states. Check rounding boundaries, very small positive quantities, consistent units, whole monetary amounts and exact export precision.
6. Confirm named archive examples appear under the intended country filters and are counted once in regional totals. Test unresolved and multinational records, display aliases, raw-title preservation, project linkage and correction links.
7. Inspect rendered text, dynamic map content and parsed public JSON separately. Prevent internal metadata from shipping in the file. Verify labels on map selection, keyboard navigation, pinning and reset. Exercise all funding layers and historical storage layers.
8. Check direct evidence links versus directory links, missing item dates, report editions, multiple-source citations, offline copy fallback and filtered CSV. Check source-specific claims without inventing dates or page numbers.
9. Test automatic secondary summaries for unexpanded abbreviations, relative dates, loaded phrases and recycled raw titles outside the archive. Check the R² explanation, media sample rules, topic denominators and independent progress/tone labels.
10. Confirm expired summaries, stale present-tense claims and unsupported generic analysis cannot reappear. Preserve readable output when no dated editorial override is available.

### Simulate the following unattended builds

| Case | Expected result |
|---|---|
| Saturday 2 January 2027 with a prior weekly fixture | Correct year rollover, holidays and actual interval |
| First build after January editorial expiry | Fresh summaries or conservative, attributed fallback |
| No material investment decision | No invented headline or trend |
| Monitoring interrupted | Specific dates and affected coverage, no claim of a quiet week |
| New international edition | Updated metadata, reporting periods, comparisons and citations |
| Late quarterly report | Original event and publication periods distinct from ingestion |
| Reversal of a cancellation | New status linked to prior announcement with both dates |
| All technology briefs expired | No obsolete live claims, no unedited headline dump |
| Rebuild on the same date and historical rebuild | Stable comparisons with no future evidence |

Inspect the current and simulated editions in a browser where possible, including a 375-pixel viewport and offline mode. Check headings, secondary lists, table overflow, keyboard operation, filters, source links, citations, CSV and map behaviour. Record which interactions were actually exercised. Do not claim browser validation based on string tests alone.

## 10. Deliverables and completion report

Rebuild the local current dashboard from verified inputs using the existing project workflow. Confirm reproducibility, preserve the working tree outside intended changes and leave all historical board snapshots untouched. Update documentation and the permanent guide with the new classifications and review procedure.

Report:

- Files changed and the reasons, with the local path of the rebuilt dashboard.
- A programme-by-programme bridge from the old A$127.7bn and A$12.4bn figures to any new defensible subtotals, including exclusions, overlap, status, uncertainty and sources. If a total is withheld, state why.
- Corrected operator data with reporting periods, exact references and any missing evidence.
- Before-and-after examples for archive geography, map labels, scientific explanations, citations and automatic summaries.
- Counts of resolved and unresolved country assignments, incomplete links, unknown dates, expired briefs and source checks requiring human review.
- Test results before and after, future-scenario outcomes, browser checks and remaining limitations. Separate pre-existing failures from new failures.
- Any issues that still make an individual indicator unsuitable for external quotation. Confirm no publication, email, push or workflow dispatch took place.

Proceed with implementation and testing. If a source cannot be verified, preserve the evidence, qualify or withhold the affected claim and continue with the independent work. Do not stop after producing a plan.
