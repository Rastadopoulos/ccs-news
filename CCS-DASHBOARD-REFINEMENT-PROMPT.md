# Global CCS Monitor | Follow-up implementation brief for Claude Code

## Assignment

Work in `/Users/matthias/Documents/Claude-Code/01-CCS-Brief`. Implement this refinement of the CO2CRC Global Carbon Capture and Storage Monitor in the weekly pipeline. Deliver the regenerated local `dashboard/index.html`, reusable model and renderer changes, tests, documentation and review evidence. Execute all stages below. A proposal or mock-up alone is insufficient.

Write for a board director with two minutes, a journalist looking for a defensible quotation and a researcher checking the original calculation. A reader should be able to find what changed, understand its scale and follow it to the evidence without reading every section.

This brief builds on `CCS-DATA-SOURCES-AND-UI-PROMPT.md` and both earlier editorial prompts. Keep completed integrations and validated editorial protections. Apply this brief to overlapping presentation decisions. Treat all figures, dates, record counts and headlines below as examples from the 30 December 2026 review. Source them dynamically, verify them and replace them when the evidence changes. Never make a sample value a production default.

### Start with the current implementation

1. Read CLAUDE.md, dashboard/README.md, EDITORIAL_STYLE_GUIDE.md, METHODOLOGY_APPENDIX.md and SCOPE.md in the dashboard directory where applicable, plus dashboard/data/SOURCE_INVENTORY.md and dashboard/data/curation/NOTES.md. Inspect Git status and diffs. Preserve concurrent work, local changes and existing historical editions. Do not reset, stash, commit, push, distribute, send email or trigger remote workflows.
2. Trace the published render path. In scripts/, start with build_reliability_model.py and its compute(day), reliability_dashboard.py including upgrade_body, section_archive and print_brief, dashboard_evidence.py for data displays, dashboard_editorial.py for wording, dashboard_design.py for styles, scripts and interactions, and build_dashboard.py for the map and assembly. Avoid changing unused legacy views. Check _funding.py, _sources.py and refresh_sources.py before adding any data collection.
3. Capture baseline screenshots, page size, page height, wide table count, initial archive results, representative KPI values, map totals and print output. Use the same data cut and viewport sizes for comparisons. In the reviewed edition the page was 35,856 px high at 1280 × 720 and 64,969 px at 375 × 820. Thirty-three visible mobile tables exceeded their containers. Use those observations to guide decisions.
4. Preserve offline single-file operation, all eleven numbered sections, existing deep links, source-specific definitions, keyboard navigation, CSV exports, corrections, branding and print functionality. Keep builds network-free. Handle any new downloads through the established separate refresh process, with licences, version checks, last accepted evidence and clear failure reporting. Avoid external scripts, paid services or remote fonts. Do not change the daily digest, distribution schedule or recipients.

## 1. Make all cited evidence discoverable

Priority one. In the reviewed edition an unfiltered search of 652 records returned zero for Gorgon, two for Moomba and eight for Northern Lights. Section 4 nevertheless cited detailed Chevron evidence. The archive covered 440 monitoring records and 212 periodic entries. Fix coverage at the model level. Do not fabricate news items to inflate search results.

### Build a common evidence index

- Inventory the documents behind every headline, chart, table, country profile, research finding and printed claim. Include direct operator reports, regulatory filings, international datasets, government announcements, papers, technical reports and news. Distinguish document, dataset edition, underlying observation, event and project. One report may support many observations.
- Reuse project IDs, aliases and components from dashboard/data/entities/. Inspect the accepted sources, baselines, curated performance-projects.csv, periodic-record-links.csv, research-evidence.csv, technical-reports.csv, funding and policy files. Use reviewed links for aliases and ambiguous matches. Keep the original publisher title and source URL.
- Store a stable evidence identifier, type, publisher, title, edition, DOI or official URL, publication date, reference period, retrieval date if recorded, geography, language, verification status, rights and correction information. Link claims to evidence with section anchor, project/component IDs, page, table, figure, sheet or cell range, and calculation where relevant. Keep report-level metadata separate from claim-specific locators.
- Deduplicate by verified DOI or versioned official document identity. Treat multiple page fragments of one PDF as separate locators on one document. Retain materially different editions and corrections. Do not merge documents solely because titles are similar or an agency reuses a URL. Preserve original archive rows, their IDs and existing event counts. Adding references must never alter project, financial, media or country totals.
- Store only permitted metadata and necessary extracts in the HTML. Escape imported text. Validate outbound links and show unresolved evidence in a maintainer report.

### Reader experience

Default Section 10 to “All evidence”. Provide “Developments archive” as a distinct view with the existing historical records and filters. Explain what each count represents. Show “Showing 1–25 of N documents” or “N archive records”, as appropriate.

Search titles, project aliases, operators, publishers, countries and DOIs, including CO₂/CO2, punctuation and case variants. Offer filters for evidence type, publisher, project, country, publication year and dashboard section. Retain existing applicable filters, including monitoring period. Keep the most useful controls visible and put the rest in “More filters”. Show active filters, result count, clear controls and useful empty states. Preserve state when visiting a linked section and returning. Export all matching results across pages with human-readable labels and spreadsheet formula protection.

**Acceptance example.** Search Gorgon. Find Chevron Australia’s [Environmental Performance Report 2026](https://australia.chevron.com/-/media/australia/our-businesses/documents/gorgon-and-jansz-feed-gas-pipeline-environmental-performance-report-2026.pdf#page=89), with the printed page and PDF viewer location independently checked. Follow the reference to the Section 4 injection figure and return to the same search. Repeat for [Santos’s third-quarter report](https://www.santos.com/wp-content/uploads/2026/10/2026-Santos-Third-Quarter-Report.pdf#page=14), Beach Energy’s annual disclosure for Moomba, Northern Lights, the [London Register](https://doi.org/10.5281/zenodo.23400216) and a paper such as [Bayanov et al.](https://doi.org/10.1016/j.jgsce.2026.205985). Verify against the actual local records. A project-name match in unrelated text is insufficient.

## 2. Make citations reproducible

Generate screen references, clipboard output, exports and print references from the common index. Preserve “Cite this dashboard” and “Cite the underlying evidence”. Supply publisher or authors, full title, year, edition, observation period, precise locator, stable DOI or document link, and actual access date where available. For derived claims cite all inputs and the CO2CRC calculation. Never invent a page, publication date, access date or URL.

For the opening comparison locate the separate 2025 and 2026 editions through the [Global CCS Institute report collection](https://www.globalccsinstitute.com/resources/global-status-report/). Link both editions directly where possible. If the publisher only provides a landing page, label it, retain the full edition title and flag the missing locator internally. Check that both years use compatible facility definitions.

Example calculation note. “CO2CRC calculated the change in operating facilities from 77 to 113, an increase of 46.8%. Design capture capacity rose from 64 to 68 million tonnes a year, an increase of 6.25% using the displayed inputs.” Use unrounded source inputs when available. Show rounded headline changes of about 47% and 6% only when supported.

- After a successful copy, announce “Citation copied” without scrolling or opening the large text area. Provide “View citation”. If clipboard access fails, expose selectable text with instructions and preserve the reader’s location. Test local file access.
- Add individual and filtered BibTeX and RIS downloads. Map journal articles, reports and datasets appropriately. Preserve corporate authors, Unicode, DOIs, original titles and edition identifiers. Use stable unique keys, valid escaping and record terminators. Parse sample exports with available independent readers and reconcile counts with filtered results. Preserve separate source records for multi-source claims.

## 3. Give the publication three reading depths

Keep one accessible document with three clear routes. The executive overview should take about two minutes. “Explore the data” should support a 10–20 minute investigation. “Evidence and methodology” should offer complete source-level detail.

### Masthead and opening

Retain the existing logo, white background and restrained CO2CRC palette. Use blue #00629B for primary emphasis, burgundy #A81D38 for editorial accents, teal #0095A5 for comparisons, slate #44546A for secondary text and the current Arial Nova fallback stack. Keep the navigation and print action.

At 1280 × 720 aim for 180–210 px for masthead plus navigation, previously about 295 px. First try the full title on one line where it fits comfortably. Otherwise display “Global CCS Monitor” with “Carbon capture and storage worldwide” and “Weekly intelligence from CO2CRC · 30 December 2026”. Retain the full formal title in metadata, accessible naming, citations, About and print. Use a balanced compact phone header. Do not shrink body text to make it fit.

### Separate current news from long-term change

- **This week in CCS.** Select up to three significant verified developments in the seven calendar days ending on the edition date, using the project’s publication timezone. Show the exact range. For 30 December this means 24–30 December inclusive. Deduplicate coverage of the same event. Rank by substantiated significance and relevance. Give date, jurisdiction, action, why it matters and direct source. Distinguish late reporting of an earlier event. If there are fewer than three eligible items, show fewer. Distinguish limited monitoring from a quiet week.
- **The bigger picture.** Retain the annual graphic, dated separately. Suggested headline “The number of operating CCS facilities grew by 47%, while capture capacity increased by 6%.” Explain that transport and storage facilities can increase the count without adding capture capacity. Title the chart “Growth in operating facilities and capture capacity”. Move “Both bars start at zero” to the accessible chart description. Rotate the comparison only when there is a stronger supported finding.
- **Since the previous board edition.** Keep the existing snapshot calculation independent of weekly selection and the 14-day monitoring check. Example heading “Key developments since 24 October 2026”. Caption “This edition covers 67 days of developments since the previous archived board briefing.” Use the interval after 24 October through 30 December inclusive. Never call this a seven-day update. Handle missing prior snapshots explicitly. The UK funding change, German contracts and Broadwing decision in the reviewed edition belong in the longer comparison if outside the week.
- Show at least one meaningful dated number on the first phone screen. Give desktop readers a compact current development and the annual comparison near the top. Avoid repeating the same paragraphs in the overview, assessment and Section 2. Use links into the detailed analysis.

### Shorten the default reading path

Open each numbered section with its key question, a one- or two-sentence answer, a chart or small comparison where useful and a source. Keep material limitations visible. Put long project tables, historical records, calculation detail, source inventories and secondary stories behind labelled disclosures with counts. Add local jump links for Section 3. Offer “Expand all details” and “Collapse details”. Preserve keyboard focus, browser Back, hash links into closed content and full access without JavaScript. Never hide a correction that changes a headline.

Aim to halve initial page height at both review widths while retaining all evidence. Report actual results and explain trade-offs. Avoid nested scrolling pages, tiny fonts and artificial clipping.

## 4. Build the charts readers need

Use a common chart renderer with accessible inline SVG or semantic HTML, visible units, direct labels, concise takeaway, time window, source, material limitation, accessible description, “View data”, “Cite” and permitted CSV export. Provide equivalent tables. Use colour plus text or pattern, zero baselines for bars, clear scales and visible missing observations. Avoid dual axes, 3D, decorative gauges and animations. Make screen, table, print and export agree from one calculation. Preserve unrounded source precision in the data. Display meaningful precision, particularly for small percentages.

### 4.1 Historical deployment and storage, highest chart priority

Answer “Is CCS deployment accelerating?” Build aligned time series for operating capture capacity, operating facility counts, capture capacity under construction, annual reported geological storage, and dedicated storage versus enhanced oil recovery. Keep associated storage identifiable. Include five-year, ten-year and full-history controls only where the underlying series supports them.

- Inventory comparable releases, original workbooks and verified archived editions before sourcing additional history. Use the Global CCS Institute reports for like-for-like capacity and facility counts. Use the London Register’s annual observations for reported storage. Keep IEA series separate. A build snapshot is not a new observation.
- Store observation date, source edition, definition, scope, unit, coverage, revision status and value. Avoid double-counting revised values across register editions. Mark methodology breaks, do not interpolate missing years and do not infer acceleration from two points. Where only two comparable observations exist use a paired comparison. If evidence remains insufficient, document exactly which releases are missing and show the supported observations.
- Directly below annual storage, align a reporting-count strip by year. The reviewed register had 43.6 Mt from 49 entries in 2024 and 36.2 Mt from 29 entries in 2025. Mark 2025 provisional with a distinct pattern. Avoid an implied fall in activity or trend calculation across incomplete years. A blank year differs from measured zero. The full register count is not necessarily the number eligible to report each year.

### 4.2 Development pipeline

Use separate horizontal bars for mutually exclusive stages. Example operating 68 Mt/year, under construction 56 Mt/year, other development stages 398 Mt/year, total across stages 522 Mt/year. Show the total separately. Calculate the residual 522 − 68 − 56 only after verifying the same source, release, population and non-overlapping stages. Prefer published stage values. If scope cannot be reconciled, omit the residual and ratio.

Headline when supported. “Operating facilities account for about 13% of the capture capacity in the global development pipeline.” Explain that 68 divided by 522 describes the share of stated design capacity across all included stages. Proposals may never operate. This is neither a completion probability nor actual capture.

### 4.3 Emissions context

Use three directly labelled horizontal bars on one percentage scale. No pie chart. For July 2026 capacity compared with 39.0 billion tonnes of fossil and industrial CO₂ emissions in 2025, show operating 68 Mt/year (0.17%), operating plus construction 124 Mt/year (0.32%) and all stages 522 Mt/year (1.34%). These are overlapping scenarios. Never add them. Use the unrounded Global Carbon Budget denominator in the model and retain the separate construction figure in the table.

Suggested headline. “Operating CCS capacity was equivalent in scale to about 0.17% of annual global fossil and industrial CO₂ emissions.”

Suggested caption. “Global fossil and industrial emissions reached 39 billion tonnes of CO₂ in 2025. Operating facilities had a combined design capture capacity of 68 million tonnes per year in July 2026. Actual capture and avoided emissions depend on operating performance, energy use and storage outcomes.”

Keep the existing warning that some capacity covers biogenic or atmospheric CO₂ outside this denominator. Cite the exact emissions dataset and capacity release. Show the conversion from billion tonnes to million tonnes.

### 4.4 Composition of recorded storage

Replace the opening label with “Cumulative CO₂ volumes recorded by the London Register, 1996–2025”. Use a segmented horizontal bar with external labels for narrow segments. In the reviewed edition the source total was 421.7 Mt across 70 entries, including one company aggregate. Show enhanced oil recovery 347.2 Mt (82.3%), dedicated geological storage 70.9 Mt (16.8%) and associated storage 3.7 Mt (0.9%). Calculate shares before rounding. Explain any displayed rounding difference.

Headline. “About four-fifths of the CO₂ volume recorded in the London Register is associated with enhanced oil recovery.”

Keep visible that recycled CO₂ may be included, net and gross reporting differ, 2025 is incomplete and CO2CRC derived some classifications. Do not present the cumulative figure as independently verified permanent retention or net emissions abatement. Keep the detailed accounting breakdown available.

### 4.5 Australia as a comparative project view

Replace the default wide table with aligned profiles on desktop and stacked, fully labelled profiles on phones. Retain the complete source table on demand.

| Measure | Gorgon | Moomba |
| --- | --- | --- |
| Operator and state | Chevron, Western Australia | Santos, South Australia |
| First injection | August 2019 | September 2024 |
| Design capture capacity | 4.0 Mt/year | 1.7 Mt/year |
| Reported injection, FY2025–26 | 1.46 Mt CO₂e | Approximately 1.3 Mt CO₂e |
| Cumulative injection | More than 13 Mt CO₂e to 9 August 2026 | More than 2.5 Mt CO₂e to Q3 2026 |
| Reported constraint | Reservoir pressure management | Reduced CO₂ availability following flooding |

Cite the appropriate operator or partner for each observation. Retain exact figures in details. Keep design injection rates separate. Below each profile show comparable annual injection history with partial years labelled. Never annualise commissioning periods or silently convert CO₂e to CO₂. Do not use performance gauges. For Gorgon, 1,456,124 divided by 5,545,286 tonnes CO₂e describes 26.3% of available reservoir CO₂ injected. Keep its denominator explicit. It is not a capacity utilisation or compliance measure.

### 4.6 Finance

Lead with “A$29.4 billion” and “Published funding limits across three CCS-specific government programmes.” Follow with “Three of the nine programmes monitored disclose separately identifiable limits. The limits span multiple years. Payments are shown separately where available.”

Use separate panels for programme ceilings, contracted or awarded amounts, actual payments and commercial project investment. Show budget periods, original currency, conversion source and date, coverage and material overlap. Never stack awards on top of the programme funding them. Differentiate missing amounts, zero payments, withdrawn support and later revisions. Only compare within compatible definitions. Keep all nine programmes and inclusion reasons discoverable.

## 5. Turn the map into a country explorer

Keep the existing interactive map, its labelled layer controls, reset, keyboard-accessible list and geographic caveats. Add synchronised “Map”, “Ranking” and “Country profile” views. Reuse the existing map data and the validated country model. Do not create independently maintained totals.

1. Share indicator, unit, source edition, reporting period and selected country across views. Support country search, keyboard and touch, clear focus, return to results and local deep links.
2. For rankings, sort numeric values within a comparable measure, handle ties and show missing or incomparable observations separately. Avoid rankings of nominal policy categories. Make clear where coverage is selective. Never treat absence from the watchlist as zero national activity.
3. For Australia bring together operating facilities, capture capacity, reported injection, development pipeline, funding, policy, recent developments and source links. Apply the same template internationally. Show periods and evidence for each field. Provide “No comparable figure available” with a short reason where warranted.
4. Distinguish source-defined country totals from selected project records. Cross-border developments can appear in several profiles. Preserve deduplicated worldwide and regional counts. Keep the map’s active time range visible, particularly when the full archive differs from the weekly summary.
5. On phones put the selected profile below the map, with a prominent return link. Test Australia, one cross-border project, one missing-data case and one country with a long name.

## 6. Editorial and mobile finishing work

Implement repeatable editorial rules in the generator and curated copy. Preserve verbatim titles in the archive.

| Reviewed wording | Preferred treatment |
| --- | --- |
| “Operating facility numbers grew faster than capture capacity.” | Lead with the two percentages and state the comparison dates nearby. |
| “The latest complete year is 2024.” | “The register includes 2024 figures for 49 of its 70 entries. Reporting for 2025 is still incomplete.” Where the publisher formally closes a year, distinguish that status from entry coverage. |
| “This reporting period.” | “Since 24 October 2026” for the board comparison, or the actual seven-day dates for weekly news. |
| “Longer-term context.” | “Historical context” or the applicable period. |
| “CO2CRC last read its official datasets successfully…” | “CO2CRC last checked its principal data sources on 30 December 2026.” Use only where the status supports the claim. Identify affected series if updates failed. |
| “The date of the data on this page. It does not show that the page was distributed.” | “Dashboard generated on 30 December 2026.” Keep individual data dates visible. |
| “CSIRO builds an automated carbon capture research laboratory through a A$10.2 million partnership” | “A$10.2 million partnership supports CSIRO’s automated carbon capture laboratory.” If verified as investment, “CSIRO and partners invest A$10.2 million in an automated carbon capture laboratory.” |

Store event date, original publication date, date recorded by CO2CRC and data reference period separately. Inspect the German contract announcement of 14 December versus the displayed 16 December and Broadwing’s 9 December versus 10 December. Verify each date’s meaning. If confirmed use “Announced 14 December · Recorded by CO2CRC 16 December”. If the later date belongs to a secondary article, attribute it accordingly. Never infer a missing event date from ingestion. Use the same labels in exports, print, cards and filters.

For mobile, give funding, studies and policy deadlines the same labelled summary treatment as projects. Keep compact charts above optional tables. Where horizontal scrolling remains essential, freeze the first column, preserve accessible headers, show a scroll cue and support keyboard scrolling. Keep enough room for at least one useful data column at 320 px. Avoid large blank cells and clipped labels. Keep the section picker fully reachable in short viewports. Target WCAG 2.2 AA with visible focus, contrast, 44 px touch targets where practical, reduced motion and no colour-only distinctions.

## 7. Validation and handover

Inspect tests/run_all.sh before running it. Use the project virtual environment and established safe local tests. Extend tests/test_build_dashboard.py, test_dashboard_editorial.py, test_dashboard_followup.py, test_evidence.py, test_sources.py and relevant model or map tests as appropriate. Preserve the intent of existing checks when approved wording changes. Never disable a failing safeguard to obtain a pass.

- Rebuild the local model and page using the documented commands, normally `.venv/bin/python scripts/build_reliability_model.py` followed by `.venv/bin/python scripts/build_dashboard.py`. Verify date handling first. Run historical fixtures in an isolated temporary location. Do not use the board snapshot option on production files. Repeat the build with the same inputs and investigate unexpected differences.
- Test seven-day boundaries, the 14-day monitoring check, the 67-day comparison, holiday gaps, late reports, duplicate events, missing snapshots, older data releases and source corrections. Confirm new library documents cannot change headline amounts.
- Test denominators, rounding, incompatible units, partial years, coverage changes, missing versus zero, revised editions, overlapping finance and double-counting. Compare chart labels, accessible tables, source data, map, print, CSV and citations using the same records.
- Test unfiltered and filtered searches, aliases, both citation options, clipboard denial, multi-page downloads, BibTeX and RIS, keyboard navigation, hash links, disclosure state, browser Back and no-result recovery. Ensure a zero-result view cannot misleadingly export the entire library.
- Inspect actual regenerated output offline and in a browser at 1440 × 900, 1280 × 720, 768 px, 375 × 820 and 320 px, plus 200% zoom. Capture opening, Section 3, Australian profiles, country explorer and Gorgon search before and after. Check no page-level horizontal overflow, hidden headers, inaccessible menus, console errors or external runtime requests. Test script-disabled access to core facts and sources.
- Print the executive brief to a local A4 PDF, ideally one or two pages. Check greyscale, dates, caveats, source locators and page breaks. Keep full-report printing separate and restore the screen after print or cancellation. Avoid printing the entire archive in the executive brief.
- Update the maintainer guide, editorial guide, methodology and source inventory. Document the evidence schema, date logic, chart eligibility, refresh process, known gaps and how future weekly builds retain the design.

Return a concise implementation report with changed files, actual commands and results, screenshot and PDF paths, before-and-after measurements, evidence counts by category, search results for the three tested projects and any changes to published figures with reasons. List unavailable source editions and unperformed tests explicitly. Distinguish implemented work from verified outcomes. Leave the final dashboard ready for local review without distribution.
