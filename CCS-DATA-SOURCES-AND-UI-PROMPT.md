# Global Carbon Capture and Storage Monitor — CO2CRC dashboard redesign and three phases of source expansion

## Assignment for Claude Code

This combined prompt supersedes CCS-DATA-SOURCES-THREE-PHASE-PROMPT.md. Implement the design brief and all three data phases in one coherent build. Reuse completed work.

Work in `/Users/matthias/Documents/Claude-Code/01-CCS-Brief`. Implement all three phases below, in order, with working ingestion, evidence checks, publication changes, documentation and tests. Deliver a regenerated local `dashboard/index.html`. Continue through all phases without waiting for approval between them. A list of links, design proposal or collection of empty adapters is insufficient.

The purpose is to help an educated reader establish how much CCS infrastructure exists, how much CO₂ is actually being stored, its scale relative to industrial emissions, what governments and companies have spent, whether storage development is keeping pace with capture, and which technologies have demonstrated results.

### Protect work in progress

Read `CLAUDE.md`, both previous CCS editorial prompts, `dashboard/EDITORIAL_STYLE_GUIDE.md`, `dashboard/METHODOLOGY_APPENDIX.md`, the dashboard README and scope, `dashboard/data/SOURCE_INVENTORY.md` and curation notes. Check Git status and current diffs first. The previous editorial revision may still be in progress. Work from its completed state. Do not revert, stash, overwrite or duplicate another session’s edits. If files are changing concurrently, develop isolated additions first and reconcile against the newest state before integrating.

Inspect:

- `config/authoritative-sources.yml`, `config/feeds.yml`, `scripts/monitor_authoritative_sources.py` and the authoritative monitoring, weekly audit and email workflows.
- Existing IEA, GCCSI and London importers, entity register, baseline comparison, coverage report, reliability model, `scripts/_funding.py`, `scripts/build_dashboard.py`, `scripts/reliability_dashboard.py` and `scripts/dashboard_editorial.py`.
- Current curation tables, especially facility-performance, australia-projects, funding-programmes, funding-decisions, funding-enrichment, source-updates, display-aliases, record-geography, periodic-reports, periodic-record-links, assessment-points and revisions. Reuse their stable IDs, review status and calculation rules.
- The existing test suite, published dashboard, embedded map data, archive filters, CSV and citation generation.

Preserve the eleven sections, existing section links and capabilities, offline single-file HTML, Australian English, reader-accessible captions, keyboard navigation, corrections history and source-specific international comparisons. Use expandable details to avoid overloading the opening page. Leave the daily digest, email recipients and distribution behaviour unchanged. Do not publish, dispatch workflows, commit, push, send emails, overwrite historical snapshots or introduce paid dependencies. Use local temporary output for simulations.

## Shared engineering and editorial requirements

1. Keep the [IEA CCUS Projects Database](https://www.iea.org/data-and-statistics/data-product/ccus-projects-database), [Global CCS Institute Global Status of CCS](https://www.globalccsinstitute.com/global-status-of-ccs/) and [London Register](https://doi.org/10.5281/zenodo.18016847) as separate reference series. New sources provide additional measurements, cross-checks and context. Never add duplicate project volumes from two datasets.
2. Inspect `source-updates.csv` immediately. The 30 December working tree flags a candidate [2026 London Register release](https://doi.org/10.5281/zenodo.23400216). Verify DOI resolution, authors, title, release, actual workbook, coverage, licence and definitions before importing. Treat the local note as a lead. If validated, reconcile overlapping years project by project, document revisions separately from new activity, update all dependent tables, map, captions and tests, and preserve the previous edition. Flag incomplete recent years. If unavailable, retain the validated edition and a dated review notice. Never load figures from a note alone.
3. Use the existing registry for source monitoring. Document each source’s owner, stable ID, primary URL, actual data endpoint or release document, data and publication periods, retrieval timestamp, version, checksum, licence, permitted reuse, update cadence, parser, units, geographic coverage, transformations, fallback and review owner. Distinguish a source introduced for discovery from one supporting a published number.
4. Separate network refresh from deterministic local compilation. Implement a documented, repeatable refresh command with source selection and dry-run support. Prefer official CSV, Excel, JSON or APIs. Use timeouts, bounded retries, rate limits, conditional requests and change detection on substantive content. Never scrape around access controls. For protected, registration-only or difficult PDF material, provide a validated local import route and precise review instructions. Never expose credentials, private notes or restricted raw data in the HTML, exports, repository or logs.
5. Stage candidate releases, validate schema, units, record keys, totals and coverage before promotion. Preserve the last accepted version on failure. Distinguish no change, delayed release, access failure, invalid schema and unavailable observations. Record review warnings with the affected indicator. Prevent unsupported figures from appearing. Keep unrelated sections working. Never replace absent values with zero.
6. Track observation period, reporting entity, facility/component, country, measure, source value and unit, normalised value, numerator and denominator where relevant, gross/equity basis, source date, reporting date, retrieval date, page/table/DOI, derivation, original data provider and revision history. Avoid parallel incompatible registers. Use physical geography for totals and additional country tags for discovery.
7. For every new source implement the strongest feasible integration: validated dataset, reviewed document extraction or monitored evidence queue. Where access is blocked, finish the importer and fixture tests where possible, disclose the exact limitation and continue other work. Never pass off a fixture or example as live evidence.
8. Every published figure needs a clear measure, unit, population, period, original source and material qualification. Provide “Cite this dashboard” and “Cite the underlying evidence” where applicable. Provide human-readable exports with precision, attribution and spreadsheet formula protection. Keep large datasets outside the offline HTML, embedding only the required permitted summaries.

---

## CO2CRC design and usability brief for all three phases

Implement the following in the weekly generator, shared styles, chart functions, client interactions and tests. A manual edit to the generated page will disappear next week. First take baseline screenshots of the latest completed build. Set up the common components before Phase 1, apply them as each phase lands, then review the complete publication. If the source expansion has already begun, audit what is complete and implement only the outstanding work. Preserve the evidence model, approved editorial changes and section anchors.

### Give the opening screen a clear editorial purpose

An editor should be able to identify the main finding, its period and its source in ten seconds. A researcher should be able to reproduce it. A board member should be able to print it.

The reviewed edition put two introductory paragraphs, four utility links, a coverage note and a long navigation row ahead of the figures. On a 375 × 820 screen the first number was below the fold. At 1440 px the title left “Monitor” alone on a line and five narrow cards presented ten citation buttons before the assessment. Resolve these problems in this order.

1. **Masthead.** Place an approved CO2CRC logo at left, with edition date and “Print brief” at right. Keep the full title “Global Carbon Capture and Storage Monitor” in a balanced heading. Use CSS text balancing with a sensible fallback. Remove duplicate attribution and move general background into About. Keep the reporting window separate from each dataset’s observation date.
2. **Lead story.** Put the most decision-relevant verified finding beside a directly labelled graphic in a roughly 55/45 split on desktop. Stack headline, evidence and graphic on phones. Use a two-line takeaway, a sentence explaining its significance, a source line and a link to the relevant section. Label interpretation “CO2CRC assessment”. Give priority to material developments this week. Label an annual comparison “Year in review” with both dates. If coverage is incomplete show the limitation beside the affected claim. Keep routine monitoring information in About with a short coverage link.
3. **Key figures.** Use a single band with light vertical rules for three related operating or construction measures. Below, give cumulative storage and public funding separate labelled rows with their own periods. Let numbers dominate, units sit beside them in smaller type and short labels explain scope. On mobile use compact stacked rows with aligned values. Avoid five paragraph-length cards, carousels and tiny units. Put a clear definition of Mt (million tonnes) and Mt/year (million tonnes per year) beside the first figures. Keep annual rates and cumulative tonnes distinguishable in every screenshot.
4. **Evidence.** Keep publisher and date visible. Offer one “Cite” disclosure per figure with both existing citation actions inside. Preserve one-click access to the source itself. Provide accessible names such as “Cite operating capture capacity”, clipboard confirmation via a polite live region and selectable text if copying fails offline. Move secondary explanation into “How this is measured”. Keep qualifications that change the meaning visible.
5. **Navigation.** Replace the clipped eleven-link strip with a compact sticky bar showing current section, “All sections”, “Australia”, “Source library” and “Methods” as space permits. On phones keep the section picker and current location. Group all eleven numbered links under Overview, Deployment, Policy and research, and Evidence. Preserve deep links, opening enclosing details on hash navigation. Provide a skip link, visible focus, Escape to dismiss, focus return and scroll offsets. No floating control may cover content.

### Visual identity and layout

Use the named CO2CRC theme shared by the local July 2026 presentation template and master template. The colour roles below are design recommendations for this dashboard. Follow any newer approved corporate brand guide if available and document deviations.

- `/Users/matthias/Documents/CO2CRC/Powerpoint_Template_July_2026.pptx`
- `/Users/matthias/Documents/CO2CRC/Template generation folder/CO2CRC-Master-Template.pptx`

| Theme colour | Recommended use |
| --- | --- |
| Blue `#00629B` | Primary actions, underlined links, key numbers, first series and masthead rule |
| Burgundy `#A81D38` | A single editorial accent or labelled exception. Avoid assigning the same colour to an unrelated series in that view |
| Teal `#0095A5` | Second series, with distinct markers or patterns and dark direct labels |
| Coral `#F3776C` | Occasional highlight with dark text and contrasting outline where needed |
| Slate `#44546A` | Secondary text, captions and axes |
| Grey `#97989A` and pale grey `#F2F2F2` | Dividers and soft table backgrounds |
| White `#FFFFFF` | Main canvas, with near-black ink such as `#172632` for body text |

Centralise these as CSS variables shared by HTML, SVG, map, legends and print. Retire competing green and blue overrides at source. Use the unmodified approved logo with clear space if locally available and permitted. Otherwise typeset CO2CRC plainly. Embed no proprietary font files or remote assets. Use the theme font stack `"Arial Nova", Arial, Helvetica, sans-serif` and tabular numerals. Check fallback fonts on narrow displays.

Set body copy around 16–18 px at 1.5 line height, supporting text 14 px or larger, desktop title 36–44 px, mobile title 26–30 px, section heads 24–30 px and key values 30–40 px. Use responsive sizes in rem. Start with a 1200 px content width, 65–75 characters per prose line, 16 px phone gutters and an 8 px spacing rhythm. Use 32–48 px between major sections. Prefer whitespace, crisp rules and restrained corner radii. Reserve coloured surfaces for information that needs attention. Avoid gradients, stock imagery, ornamental icons, heavy shadows, nested cards, auto-animation and gauges.

### Worked example for the lead graphic

Recheck these illustrative figures against the dated editions and inclusion criteria before use. Never hard-code them. If comparable, use the headline **“Operating facility numbers grew faster than capture capacity.”**

> Between July 2025 and July 2026, the Global CCS Institute’s count of operating facilities rose by 47%. Their reported annual capture capacity rose by about 6%. The count includes facilities that transport or store CO₂, so it can grow without a corresponding increase in capture capacity.

Draw two horizontal bars on one zero-based percentage-change scale. Directly label “Operating facilities   77 → 113   +47%” and “Annual capture capacity   64 → 68 Mt/year   +6%”. Compute from unrounded inputs and display the exact source periods. Label each bar independently of colour. Include the original values in a text table and cite both editions. Do not attribute the difference to specific projects without evidence. If definitions changed materially, display separate dated observations and explain the break. If the baseline is zero or missing, suppress percentage growth. Accommodate declines with a visible zero line. Never infer a weekly change from an annual release.

### Section-by-section implementation

| Section | Reader task and presentation |
| --- | --- |
| 1 · About | Show edition, monitoring window, last successful update and material gaps. Collapse collection notes. Use a short glossary with return links. |
| 2 · Key developments | Lead with up to three sourced changes ranked by significance. Give event date, jurisdiction, action, why it matters and a direct source. Keep remaining stories available. Avoid duplicating the lead paragraph. |
| 3 · Deployment and storage | Keep Global CCS Institute and IEA estimates in separate dated rows with scope notes. Distinguish operating, construction and proposal stages. Give the watchlist a distinct heading and count. Use annual bars for reported storage only where coverage is comparable. Give cumulative storage its own panel. Show gaps explicitly. |
| 4 · Australia | Align Gorgon and Moomba by metric with individual periods, units and sources. Separate design rate, reported annual injection and cumulative injection. Show “No comparable annual figure” where necessary. Keep a reservoir injection percentage out of a capacity utilisation chart. |
| 5 · Funding | Show programme limits, awards and payments in separate columns. Use a common-scale horizontal comparison only for compatible currencies, dates and definitions. Show original currency, conversion date and overlap. Avoid stacked bars that add awards to the budget funding them. |
| 6 · World map | Use a labelled layer selector, visible legend, reset, country search and equivalent sortable list. State the active measure, date and mapped subset beside the legend. Distinguish missing from zero by pattern and text. Show selected country beside the map on desktop and directly below on mobile. Support keyboard selection, touch and a clear return to results. Preserve page scrolling. |
| 7 · Policy | Use a dated list with jurisdiction and explicit stage such as proposed, adopted or in force. Separate announcement and effective dates. |
| 8 · Technology | Give each finding an evidence label such as simulation, laboratory or field trial. Pair one plain-language result with scale, limitation and paper link. Avoid maturity scores inferred from press coverage. |
| 9 · Media and community | Give event direction and article tone separate text labels with a short key. Show coverage and sample size near any chart. Article tone cannot establish public opinion. |
| 10 · Source library | Put search, country, date, source type, active filters, result count, reset and CSV export together. Paginate long results with 25 or 50 per page. Export all filtered results. Preserve state on return. On phones show title, date, publisher and country first, then expandable metadata. Provide a useful empty state and “Clear filters”. |
| 11 · Methods | Link definitions, calculations, source editions, revisions and citation instructions to stable anchors. Make corrections searchable and show which figures changed. |

### Apply the graphic rules to the new data

- **Phase 1** — Show observed project performance as dated points or columns with missing periods blank and labelled. Distinguish operator data from regulator data without counting a repeated observation twice. Show a reference line for design capacity only when the measure and time basis match.
- **Phase 2** — Give the emissions comparison a visible numerator, denominator, year and geography. For a hypothetical 2 Mt stored and 400 Mt emitted, write “Reported storage was equivalent in scale to 0.5% of those emissions.” State coverage and avoid implying avoided emissions. Compare proposed capture and storage readiness in separate aligned panels by region, stage and target year. Avoid claiming a supply gap from unmatched projects.
- **Phase 3** — Use an evidence table grouped by technology and demonstration scale, linked to studies and corrections. Distinguish estimated geological resources, permitted injection rates and observed injection with separate headings and units.
- Give every graphic a takeaway title, dated scope, unit, direct labels, source link, accessible description and equivalent HTML data. Use inline SVG or semantic HTML with no external runtime. Generate every view, citation and export from the same validated records. Use zero baselines for bars. Avoid dual axes, invented interpolation and trend lines through missing periods. Prefer a short table when it answers the question more clearly.

### Print, accessibility and acceptance tests

Build a dedicated “Print brief” action targeting one or two A4 pages with masthead, date, main assessment, key figures, lead graphic, selected developments, material caveats and numbered sources. Preserve normal full-report printing separately. Exclude interactive controls and prevent the full source archive from expanding into the short brief. Repeat table headers, avoid clipped charts, test greyscale, and restore the live view after print or cancellation.

Target [WCAG 2.2 AA](https://www.w3.org/TR/WCAG22/). Check normal text at 4.5:1, large text and essential graphical boundaries at 3:1. Avoid small white text on teal, coral or grey. Use visible keyboard focus, labelled inputs, semantic headings, table captions and header associations. Aim for 44 px touch targets. Respect reduced motion. No essential information may rely on hover or colour alone.

Before handover, run and document these checks on regenerated output.

1. Capture before and after screenshots at 1440 × 900 and 375 × 820. Also inspect 1280 × 800, 768 px, 320 px and 200% zoom. At default size show a dated finding and at least one meaningful number on the first phone screen. Check title wrapping, sticky navigation, the longest source title, wide currencies and map controls. No page-level horizontal scroll. Allow labelled, keyboard-scrollable regions for genuinely wide tables.
2. From the top, locate an annual storage figure, distinguish it from capacity, open its source and copy both citations. Find Australian project data, select a map country by keyboard, filter the library and compare CSV rows with the full filtered count. Test deep links, Back, resetting filters and no results.
3. Test offline opening from disk, blocked clipboard, absent data, revised releases, partial coverage, long translations of source names and no chartable history. Confirm no unnecessary network requests, console errors or duplicate IDs. Keep core content readable if scripting fails.
4. Compare every changed headline against source records and check the same rounding and qualifiers across screen, map, print and citations. Verify the original values in exports. Run the established editorial and numerical checks after a second build.
5. Supply local screenshot paths, a sample A4 print preview or PDF, test outcomes and any unverified constraints. Record reusable design rules in the dashboard documentation so future weekly editions inherit them. Report visual changes alongside the three phase results.

## Phase 1 — Operating performance, government money and commercial conditions

### 1. US Environmental Protection Agency

Keep the existing Class VI permit monitor. Add [Subpart RR — geological sequestration](https://www.epa.gov/ghgreporting/subpart-rr-geologic-sequestration-carbon-dioxide), [GHGRP data downloads](https://www.epa.gov/ghgreporting/data-sets), [reporting rule updates](https://www.epa.gov/ghgreporting/rulemaking-notices-ghg-reporting) and [citation requirements](https://www.epa.gov/ghgreporting/ghgrp-data-citation). Locate the current official Subpart UU data and definitions through EPA.

Track the distinct questions: permitting status, quantities received, injected, produced or recycled, and quantities accounted for as geologically sequestered. Use only fields available for that facility and year. A permit does not establish injection. UU injection alone cannot establish permanent storage. Check changes in reporting deadlines and applicable reporting requirements. Preserve facility IDs and well/project relationships. Pilot Illinois Industrial CCS at Decatur and verify the specific reporting entity and period before joining.

### 2. Alberta and Canadian operators

Use [Alberta’s CCS knowledge-sharing programme](https://www.alberta.ca/carbon-capture-utilization-and-storage-development-and-innovation) and its linked annual reports for Quest and the Alberta Carbon Trunk Line (ACTL). Capture annual injection, stated storage basis, funding documentation and operating context. Distinguish ACTL’s pipeline throughput capacity from injection at receiving sites and identify enhanced oil recovery.

Historical extraction fixture for Quest, in million tonnes injected, to verify against the source:

| Year | 2015 | 2016 | 2017 | 2018 | 2019 | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Mt | 0.371 | 1.108 | 1.138 | 1.066 | 1.128 | 0.941 | 1.055 | 0.971 | 1.003 | 1.036 |

Compare the 2024 Alberta value of 1.036 Mt with 1.04 Mt in the 2025 London Register. Explain agreement within rounding and possible shared operator provenance. Treat an empty later year as unavailable. Seek the newest project report before calling a year “latest”.

Add [SaskPower Boundary Dam Unit 3 reporting](https://www.saskpower.com/about-us/our-company/blog/2026/bd3-status-update-q3-2026) as an operator series. Isolate capture from subsequent storage. Never add year-to-date amounts to overlapping quarters.

### 3. Australia’s Clean Energy Regulator and operators

Integrate [Safeguard data](https://cer.gov.au/markets/reports-and-data/safeguard-data), [2024–25 facility baselines and emissions](https://cer.gov.au/markets/reports-and-data/safeguard-data/2024-25-baselines-and-emissions-data) and the [ACCU project and contract register](https://cer.gov.au/markets/reports-and-data/accu-project-and-contract-register). Discover subsequent releases. Record facility identifiers, covered emissions, baselines, net emissions, production where available, credit type and issuance period separately. Preserve confidentiality flags. Australian Carbon Credit Units, Safeguard Mechanism Credits and gross physical CO₂ injection are distinct. Do not infer storage from credits issued.

Cross-check existing Gorgon and Moomba records with [Chevron’s 2026 environmental report, section 7](https://australia.chevron.com/-/media/australia/our-businesses/documents/gorgon-and-jansz-feed-gas-pipeline-environmental-performance-report-2026.pdf#page=83) and [Santos’s Q3 2026 report, p. 14](https://www.santos.com/wp-content/uploads/2026/10/2026-Santos-Third-Quarter-Report.pdf?emulatemode=2#page=14). Use newer verified disclosures when available. Gorgon’s FY2025–26 ratio of 1,456,124 to 5,545,286 tonnes CO₂e describes the share of available reservoir CO₂ injected. Never label it capacity utilisation. Distinguish Moomba’s cumulative milestone of over 2.5 Mt CO₂e from its design rate and annual performance.

### 4. International operating-performance table

Add an expandable table in Section 3, linked to Section 4. Start with Gorgon, Moomba, Quest, ACTL, Sleipner, Snøhvit, Northern Lights, Illinois Industrial CCS and Boundary Dam. Extend towards 10–20 well-documented projects as evidence permits. Include a gap list for projects lacking verified data.

Show country, project component, design capture and injection rates, actual capture, actual injection, retained storage where reported, period, full/partial year, cumulative volume, constraints, source and history. Provide a time-series view for comparable observations. Only calculate utilisation for matching measure, period, unit, operational boundary and applicable capacity. Flag mid-year capacity changes. Do not cap observed ratios at 100%. Investigate outliers. Do not imply the selected projects constitute a global total.

### 5. USAspending and EU funding evidence

Use [USAspending](https://www.usaspending.gov/), [API](https://api.usaspending.gov/), [Department of Energy profile](https://www.usaspending.gov/agency/department-of-energy), [award search](https://www.usaspending.gov/search) and the [outlay definition](https://www.usaspending.gov/?glossary=outlay). Map awards using federal award IDs, recipients, assistance listings and verified project scope. Distinguish appropriations, announced limits, selections, signed awards, obligations, negative adjustments and outlays. Keep transaction changes separate from cumulative award balances. Never sum prime awards and their subawards. Check availability and lag of award-level payments.

Reconcile the US carbon management appropriation and regional direct air capture hubs against the [DOE funding breakdown, p. 8](https://www.energy.gov/sites/default/files/2024-10/Heartland%20Regional%20Report_10.29.24%20FINAL.pdf#page=8). Keep the US$3.5 billion hubs visible as a component where confirmed. Avoid double counting in limits, awards and payments independently. Preserve previous corrections.

For Europe, use the [Innovation Fund project portfolio](https://cinea.ec.europa.eu/programmes/innovation-fund/innovation-fund-project-portfolio_en), linked project sheets and agreements. Record call, project, beneficiary, country, amount, instrument, stage, dates and coverage. Distinguish requested, selected, contracted, paid and cancelled amounts. Report a mixed project's whole value separately from documented CCS expenditure. Keep EU-wide programme limits at bloc level. Link projects to parents without adding them twice. Show the original currency and dated exchange basis. Do not infer private investment by subtracting a grant ceiling from project costs.

Add drill-down and downloadable evidence to Section 5. For each reconciled programme explain which amounts can be added, what remains unknown and whether later decisions supersede earlier ones.

### 6. World Bank Carbon Pricing Dashboard

Use the [dashboard](https://carbonpricingdashboard.worldbank.org/dashboard), [methodology and provider information](https://carbonpricingdashboard.worldbank.org/about-us) and official downloads. Update older carbon-price context in country cards while preserving historical vintages. Show instrument, jurisdiction, tax or emissions trading system, price date, unit, currency, regulated coverage and source. Support several instruments per country and cross-border schemes. Do not sum overlapping coverage or collapse regional prices into an invented national figure.

Use local law or regulator guidance to establish geological storage eligibility, free allocations and CCS-specific incentives. Mark unknowns. Explain that a US$100/t carbon price does not establish US$100/t in project revenue. Do not infer viability without comparable costs, policy eligibility, crediting rules, transport and storage charges and utilisation.

**Phase 1 acceptance:** demonstrate a reconciled project-year, a genuine missing observation, a programme hierarchy, an obligation versus payment distinction, and a country with multiple pricing instruments. Document any unavailable live evidence.


---

## Phase 2 — Emissions context, industrial demand and storage readiness

### 7. Our World in Data and 8. Global Carbon Project

Use the [Global Carbon Budget](https://globalcarbonbudget.org/gcb-2026/) and [official data hub](https://globalcarbonbudget.org/the-data-hub-2026/the-latest-gcb-data-2026/) as scientific references. Use [Our World in Data](https://ourworldindata.org/co2-and-greenhouse-gas-emissions), [methods](https://ourworldindata.org/co2-dataset-sources), [machine-readable repository and codebook](https://github.com/owid/co2-data), [annual emissions](https://ourworldindata.org/grapher/annual-co2-emissions-per-country), [per capita](https://ourworldindata.org/grapher/co-emissions-per-capita), [cumulative emissions](https://ourworldindata.org/grapher/cumulative-co-emissions) and [CCS patents](https://ourworldindata.org/grapher/patents-ccs). Verify current editions and original suppliers. Pin the release or commit when possible. Treat OWID transformations and Global Carbon Project data as one evidence lineage where applicable.

Start with annual territorial fossil and industrial CO₂ excluding land-use change. Explicitly define treatment of international transport, cement process emissions, carbonation and other adjustments. Prefer the provider’s world aggregate. Never sum aggregate regions alongside countries. Verify tonnes, Mt, Gt and carbon versus CO₂ units. Keep consumption-based, land-use, per-capita and cumulative series separate. Show per-capita and cumulative context on demand. Preserve the patents series as historical innovation evidence with its last available year, provider and counting method.

Provide optional carbon-cycle context for land-use change, atmospheric growth, ocean and terrestrial sinks and remaining carbon budgets. Show uncertainty, temperature threshold, likelihood, reference date and assumptions for any remaining budget. Keep these separate from annual industrial emissions and from geological storage. Suppress unsupported comparisons.

**Worked fixture for “How large is CCS compared with global emissions?”** Use an illustrative denominator of 38,000 Mt CO₂/year, never a production constant. Replace with cited data of comparable vintage.

| Scope | Capture design capacity, Mt/year | Illustrative scale |
|---|---:|---:|
| Operating | 68 | 0.18% |
| Under construction | 56 | 0.15% |
| Operating and under construction | 124 | 0.33% |
| All stages including operating | 522 | 1.37% |

Compute 100 × annual design capture capacity / annual fossil and industrial CO₂ emissions. Only add mutually exclusive stages from the same release. Verify whether the all-stage total already contains the other rows. Assess coverage of biogenic capture, direct air capture and other non-matching sources. Restrict to matched emissions categories for any sector share. Where the numerator is all-source capacity, label the comparison explicitly as a scale illustration. Show both dates and never silently combine unmatched years. If a matched comparison is unavailable, display the two quantities separately or label the illustrative comparison without claiming a realised share.

> The operating facilities in this comparison have a combined annual capture capacity equivalent in scale to about 0.18% of the illustrative annual emissions total. Actual capture and net emissions reductions depend on operating performance, energy requirements and storage outcomes.

Keep construction and pipeline scenarios separate from current operation. Never use this calculation as “emissions eliminated by CCS” or a forecast.

### 9. European Commission EDGAR

Use the [Joint Research Centre EDGAR portal](https://edgar.jrc.ec.europa.eu/) and [2026 release](https://edgar.jrc.ec.europa.eu/report_2026). Inspect the country and sector workbook, including `GHG_by_sector_and_country` where available, and the more detailed sector releases. Verify the latest supported year, gas, unit, inventory boundary and sector codes. Do not infer missing subsectors from larger categories.

Create a versioned, reviewed mapping between source sectors and eligible capture components. Investigate cement and lime, iron and steel, chemicals and fertilisers, petroleum refining, gas processing, fossil electricity and waste incineration. Check process versus combustion emissions, biogenic fractions and duplicated energy emissions.

Pilot Australia, United States, Canada, Norway, China, Japan and Germany. For each show matched year, sector, territorial fossil CO₂, operating capacity at corresponding sources, share, coverage notes and links. Use 100 × operating capture capacity for matched sectors / annual CO₂ emissions for the same sectors. Assign capture to the emitting country even where storage is offshore or abroad. Exclude transport-only and storage-only sites. Never compare gas processing capacity against cement emissions. Do not assume the entire industrial inventory is technically capturable.

If the available numerator covers only the selected register, do not rank countries or claim a national percentage. Withhold misleading ratios where definitions, dates or coverage do not align, including zero denominators. Explain whether the inventory already reflects capture. Keep this measure distinct from capacity utilisation.

### 10. Global Energy Monitor

Investigate [Global Energy Monitor](https://globalenergymonitor.org/), the [Global Cement and Concrete Tracker](https://globalenergymonitor.org/projects/global-cement-concrete-tracker) and [Global Oil and Gas Plant Tracker](https://globalenergymonitor.org/projects/global-oil-gas-plant-tracker). Locate current trackers for steel, coal power and other relevant industrial sites. Verify source coverage for refineries, pipelines, terminals and storage. Do not assume an oil or gas pipeline can transport CO₂.

Pilot one region with good data, preferably Australia or the North Sea. Join licensed facility locations to documented CO₂ infrastructure and storage locations. Preserve component type, stage, source year, coordinate precision and duplicate-resolution decisions. Identify potential nearby sources using documented great-circle distances with transparent configurable bands. Never use country centroids as facility locations. Suppress unreliable results when location uncertainty dominates the distance.

Label as “Industrial facilities near identified CO₂ infrastructure”. Distance alone cannot establish pipeline routing, available capacity, cost, commercial demand, storage suitability or permitting. Production capacity is not an emissions estimate. Where redistribution is restricted, provide permitted summaries and original links only. Do not bundle a worldwide raw geospatial dataset into the HTML.

### 11. European Commission industrial carbon management

Use the [2026 Industrial Carbon Management progress report](https://climate.ec.europa.eu/areas-action/climate-strategies-targets/progress-climate-action/eu-climate-action-progress-report-2026/chapter-6-industrial-carbon-management_en), linked annual progress reports and the existing Net-Zero Industry Act monitor. Verify legal provisions from primary instruments. Cross-reference Innovation Fund projects and the Phase 3 storage tracker.

Add “Is geological storage infrastructure keeping pace with capture development?” with separate rows for policy, prospective demand, permits, construction and operational delivery. Review-period examples to verify:

| Measure | Example | Interpretation |
|---|---:|---|
| EU injection capacity objective for 2030 | At least 50 Mt/year | Policy target |
| Producers subject to contribution requirements | 44 | Count of obligated parties |
| Expected capture for permanent storage from supported projects | Over 25 Mt/year | Expected project capacity |
| Potential demand associated with applications | Over 80 Mt/year | Applicant population, not contracted demand |
| Injection capacity expected to be permitted in coming years | Over 19 Mt/year | Prospective permits, not operating capacity |

Show source dates, scope and stage. Do not subtract 19 from 80 and report a 61 Mt/year shortfall. Distinguish EU members from wider Europe, cross-border access, timing, transport constraints and duplicated project phases. Quantify a gap only for comparable portfolios with an explicit method.

**Phase 2 acceptance:** reproduce the illustrative ratios in tests, publish only defensible observed comparisons, demonstrate one rejected sector mismatch, one geography check and a European policy-versus-delivery table with traceable sources.

---

## Phase 3 — Scientific evidence and international storage intelligence

### 12. OpenAlex

Use [OpenAlex](https://openalex.org/), [current developer documentation](https://developers.openalex.org/) and the [works endpoint](https://api.openalex.org/works). Check current API access, limits, authentication and licence terms. Read credentials only from configured secrets. Provide a documented local metadata import option when access is unavailable. Keep live queries outside the weekly HTML build.

Search weekly with a configurable overlapping lookback to catch late indexing. Record original publication, first-seen and revision dates. Combine a CO₂ storage or capture context with these research themes:

| Theme | Example terms |
|---|---|
| Geological storage | saline aquifers, storage efficiency, reservoir characterisation |
| Monitoring | fibre-optic sensing, distributed acoustic sensing, time-lapse seismic |
| Reservoir engineering | injectivity, pressure management, brine extraction |
| Storage security | fault reactivation, induced seismicity, caprock integrity |
| Enhanced storage | microbubble injection, surfactants, residual trapping |
| Computational methods | machine learning, reservoir simulation, seismic inversion |
| Containment | well integrity, leakage detection, post-injection monitoring |
| Commercial performance | CCS operating costs, capacity utilisation, project economics |

Normalise DOI, retain OpenAlex ID and publisher record, resolve versions and connect news coverage to the paper. Distinguish preprints, conference papers, peer-reviewed work, corrections and retractions. An index entry alone does not prove peer review. Verify claims against the original paper or a clearly identified abstract. Never invent unavailable findings. Keep licensed abstracts only where permitted.

For each accepted item show title, authors, relevant affiliations, journal, DOI, date, study method, main finding, uncertainty, maturity and optional CO2CRC relevance. Prioritise evidence quality and relevance over citation count. Explain that publication and patent counts measure research activity.

Use [Schultz et al. on Quest](https://doi.org/10.1029/2026GL126186) to test DOI matching and the distinction between observed seismicity and pressure modelling. Use [Bayanov et al. on CO₂ trapping](https://doi.org/10.1016/j.jgsce.2026.205985) for a simulation example. An R² of 0.92–0.94 describes agreement with held-out simulated results. A perfect fit scores 1.0. Avoid equating this with percentage accuracy or field validation.

### 13. IEAGHG

Monitor [IEAGHG](https://ieaghg.org/) technical reports, reviews and publicly available research outputs. Index report number, authors, sponsor, publication date, methods, technology, scale, geography and stable document link. Separate original evidence from summaries and statements by vendors. For cost comparisons preserve currency year, plant scope, retrofit assumptions, energy prices, capture rate, transport and storage boundary, and cost per tonne captured versus avoided. Do not republish restricted material.

### 14. Norwegian Offshore Directorate

Start with the [Directorate’s CO₂ storage portal](https://www.sodir.no/en/facts/co2-storage/) and [official shelf reporting](https://www.sodir.no/en/whats-new/publications/reports/the-shelf/the-shelf-in-2025/new-industries-on-the-shelf/). Find current licence, appraisal and injection records for Sleipner, Snøhvit and Northern Lights. Use operator reporting when regulatory series are unavailable, with explicit attribution. Separate approved resources, permitted annual rates, physical injection, terminal throughput and contracted capacity. Track Northern Lights expansion separately from existing capacity and distinguish source country from storage country.

### 15. Clean Air Task Force and additional national sources

Use the [European storage capacity tracker](https://www.catf.us/carbon-capture/storage-project-capacity-europe/) and [European overview](https://www.catf.us/carbon-capture/europe/) for announced annual injection and cumulative resource estimates. Identify CATF as a non-governmental source. Check licences and operation against national regulators and operators, including existing UK North Sea Transition Authority records. Keep European and EU boundaries explicit.

Reconcile aliases, phase expansions, shared hubs and overlapping reservoir estimates against the IEA, Institute and London series without merging incompatible totals. Report differences in stage, dates and units. Extend the same evidence template to other national geological storage registers as coverage permits. Record gaps and next reviews.

**Phase 3 acceptance:** demonstrate a paper linked to its media coverage, a technical report with a precise locator, and a storage project with distinct announced, permitted and measured fields. Missing states remain explicit. Demonstrate that a revised publication or renamed project cannot inflate totals.

## Refresh schedule and weekly integration

| Source group | Recommended check | Publication rule |
|---|---|---|
| Permits, regulatory changes, project awards | Weekly | Only changes with attributable evidence |
| Operator disclosures | Weekly discovery, quarterly reconciliation | Newest comparable period |
| Scientific literature and specialist reports | Weekly | Reviewed evidence or clearly labelled discovery record |
| Carbon pricing, government payment databases | Monthly and on release | Show observation date and lag |
| Facility inventories and emissions series | On release, usually annual | Use provider edition and revisions |
| International CCS datasets and storage registers | Monitor weekly for new releases | Promote only after reconciliation |

These are monitoring recommendations. Record the provider’s actual publication schedule separately. Keep technical polling out of news counts. Add restricted or uncertain changes to existing review queues. Do not require all feeds to be online simultaneously. Avoid modifications to delivery triggers.

## Validation and final handover

Run the existing tests before changing code. After each phase run targeted tests, rebuild derived data in dependency order and repeat the full suite before final handover. Use the established environment, for example `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest tests/ -q`. Follow the current weekly workflow to determine actual build commands. Run an offline rebuild from accepted inputs with the correct Melbourne edition date. No real board snapshot or external distribution.

Add fixtures covering all 15 sources, source schema changes, release revisions, missing credentials, empty data, duplicate records, conflicting periods, partial-year volumes, zero versus missing, CO₂ versus CO₂e, annual versus cumulative, tonne conversion, gross versus equity, shared source lineage, financial overlap, revised transactions, delayed EPA releases, geography, licence restrictions and scientific corrections. Test historical builds without future data, an interrupted refresh and two successive identical builds. Assert no false current-week activity when only metadata changed.

Inspect the actual regenerated dashboard, map, citations, exports, filters, keyboard and 375-pixel mobile layout when available. Check offline operation and compare file size before and after. Verify desktop and mobile access to qualifications. Report tests actually run, separating browser checks from source inspections.

Return a concise handover with:

1. Changed files, local dashboard path and reproducible refresh/build commands.
2. A 15-row source matrix with working endpoint, edition, latest observation, licence, integration status, last successful refresh, unresolved limitations and next action. Distinguish live import, reviewed import, monitoring only, fixture only and blocked.
3. Before-and-after examples for the three phases, values changed and reasons, major discrepancies, rejected comparisons and unresolved evidence gaps.
4. Regression results, offline verification, source freshness, publication-readiness issues and confirmation that original work and historical snapshots were preserved.
5. Confirmation that no commit, push, email, external publication or workflow dispatch occurred.

Implement now. If a source cannot be validated, leave the affected statistic out of public totals, preserve the previous supported observation with its date, and complete all remaining independent work.
