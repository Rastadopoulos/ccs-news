# Global CCS Monitor | Publication assurance and editorial interpretation

## Implementation brief for Claude Code

Work in `/Users/matthias/Documents/Claude-Code/01-CCS-Brief`. Implement both parts of this brief in the weekly pipeline, regenerate `dashboard/index.html` locally, test the result and provide a handover. This is a follow-up to `CCS-PUBLICATION-READINESS-PROMPT.md` and the two reviews of the 30 December 2026 edition. It is an implementation assignment. Complete the work beyond planning and copy suggestions.

**The purpose is to help a reader make a defensible statement about CCS.** A journalist should be able to quote a chart accurately, a scientist should be able to reproduce the calculation and a board member should be able to explain why it matters. Keep the visual identity and invest in scientific accuracy, accessible interpretation and evidence that survives reuse.

## 1. Start from the current build

1. Read `CLAUDE.md`, `CCS-PUBLICATION-READINESS-PROMPT.md`, `docs/publication-readiness-2026-12/HANDOVER.md` and the relevant earlier editorial and refinement prompts. Inspect `dashboard/README.md`, `EDITORIAL_STYLE_GUIDE.md`, `METHODOLOGY_APPENDIX.md`, `SCOPE.md`, `data/SOURCE_INVENTORY.md` and `data/curation/NOTES.md` under `dashboard/`. Retain prior requirements unless this brief explicitly refines them. In particular, correct the scientific basis of the former “strict comparison” even if an earlier test expects its old aggregate.
2. Check Git status and concurrent edits. Preserve unrelated work, immutable source snapshots, audit history, previous prompts and board editions. Capture baseline outputs, screenshots and counts in a new dated review directory. Work locally. Do not reset, stash, commit, push, email, deploy, publish, create a board snapshot or trigger a remote workflow.
3. Reproduce 30 December 2026 in isolation. All numbers, names, time windows, classifications, examples and proposed copy below refer to that fixture. Verify them against the underlying records. They are regression examples, never permanent content. Run the normal build for the latest coherent edition separately. Never overwrite a newer edition with the fixture.
4. Correct ingestion, curation, evidence links, aggregation, generation, templates, checks, weekly instructions and exports at their source. A change confined to generated HTML is insufficient. Keep the offline single-file dashboard, eleven sections, existing anchors, keyboard navigation, country explorer, filters, citations, source exports and three print products. Retain Australian English, CO2CRC branding, scientific notation and existing accessible colour tokens.
5. Start with `scripts/ingest_london_register.py`, `storage_comparison.py`, `evidence_sources.py`, `refresh_evidence_metadata.py`, `build_reliability_model.py`, `reliability_dashboard.py`, `dashboard_evidence.py`, `dashboard_editorial.py`, `dashboard_opening.py`, `dashboard_charts.py`, `dashboard_explorer.py`, `dashboard_library.py`, `dashboard_design.py`, `dashboard_print.py`, `publication_checks.py` and `build_dashboard.py` under `scripts/`. Follow actual dependencies. Reuse existing structures wherever possible.
6. Prioritise the three publication blockers below. Where evidence remains unavailable, remove the unsupported inference or use a supported narrower statement. Keep valid material and continue independent work. Preserve the original record privately for traceability.

## 2. Resolve three publication blockers before promoting any conclusions

### 2.1 Preserve the difference between missing data and a reported zero

Trace the London Register from the original workbook through annual rows, category totals, stacked bars, labels, data tables, project histories, map records, rankings, accessibility text, citations, downloads and print. Check for blank-to-zero conversions in Python and JavaScript, sums of empty groups, generated year grids, rounding, tooltip defaults and drawing code.

Reproduce the earlier finding of **28 category–year cells** showing zero without underlying numeric observations. Count and list the affected combinations, explain any baseline difference and retain a fixture for each failure mode. Trace Qatar LNG (`london-2026-064`) specifically. The register gives 0.61 Mt in 2024 and no 2025 figure. A real earlier measurement must keep its year. Never create a 2025 zero, assume closure or carry the earlier number forward. Keep genuinely reported zeroes such as Snøhvit in 2021 if supported by the source.

| Source condition | Required treatment |
|---|---|
| No numeric observations | Null in the model. Show “No figure reported” or an explained dash. Leave the CSV numeric field empty and include reporting status. |
| Explicit numeric zero | Preserve 0 and count the observation. Show “Reported zero” where confusion is possible. |
| Positive figure below display precision | Show more precision or convert to tonnes. For example, 0.005 Mt is 5,000 tonnes. Never round it away. |
| Some observations available | Sum only known values. Label the subtotal as reported, show coverage and mark documented incompleteness. |
| Measure inapplicable | State “Not applicable” with a reason, separately from missing evidence. |
| Partial year | Show actual dates and a visible pattern or label. Never extrapolate to a full year. |

Return value, number of numeric observations, coverage status and basis together. Count a denominator only when the expected reporting population is known. Do not treat all historical entries as operating every year. Leave gaps in time series. Where a stack has an unreported component, explicitly mark incomplete coverage in the legend, accessible description and data view. A zero-height drawing coordinate must never become a reported value. Test early years with no reports in a category, an all-null year, a mixed year, a genuine zero and a small positive amount.

### 2.2 Correct the Dutch subsidy claim and every route to it

The 2025 SDE++ claim (`2026-Q3#50`) says four Dutch CCS projects received €1.999 billion. The [Dutch parliamentary letter](https://www.tweedekamer.nl/kamerstukken/brieven_regering/detail?id=2026Z15735&did=2026D35280) inspected in the last implementation did not substantiate that exact amount and count. The page still pairs the amount with “Read original source”. A private warning in the handover cannot protect the public reader.

- Check the decision, annexes and authoritative project-level award records. Capture a document identifier, exact page or table, award stage, number of projects, maximum versus payment, period and currency. If calculated, retain the constituent rows and formula.
- If only the quarterly report supports it, cite that report with its locator, clearly qualify the statement and keep the government letter only as separate background. Example, conditional on inspecting the report — “The Global CCS Institute’s quarterly report puts the maximum support for four Dutch CCS projects at about €2.0 billion. CO2CRC has not confirmed the amount from individual award decisions.”
- If even that passage cannot be located, withhold the figure and count from public claims. Keep an internal exception. Exclude unresolved amounts from verified aggregates, comparisons, executive findings and unqualified headlines.
- Test Section 5, the Netherlands card and rankings, Sections 10 and 11, award summaries, search snippets, exported claims, copied references and every print view. Neither the exact nor rounded amount or its Australian-dollar equivalent may be attributed to an unsupported original.

### 2.3 Rebuild the matched-project comparison on compatible measurements

Inspect `dashboard/data/curation/storage-comparability.csv`, `dashboard/data/model/storage-comparison.csv` and the [London Register, 2026 edition](https://doi.org/10.5281/zenodo.23400216). Verify the [Shell Quest annual status report, p. 16](https://static.aer.ca/prd/documents/by-topic/ccus/2025-ShellQuest-Annual-Report.pdf#page=16) and [p. 17](https://static.aer.ca/prd/documents/by-topic/ccus/2025-ShellQuest-Annual-Report.pdf#page=17) and the linked North Dakota monthly records for Blue Flint and Red Trail Energy. Avoid two identical link labels pointing at different pages. Describe what each locator supports.

Apply **two different tests**. First, does each project report the same quantity over two complete and compatible years, with consistent boundaries, gas basis, units and method? Second, are the quantities equivalent across projects so that they may be added? Passing the first does not establish the second.

- Quest reports injected mass. Blue Flint and Red Trail report stored mass on a single-pass basis. Separate them by measure. Keep individual changes and any genuinely compatible subtotal. Do not label a mixed sum “CO₂ stored”, “strictly comparable” or a global trend. Require explicit evidence before treating injection and storage as equivalent.
- Resolve Quest’s 2024 operator value of 1,036 kt versus the rounded register value of 1.04 Mt. Its 2025 operator figure of 886 kt was marked unverified. For an operator series, calculate from 1,036 and 886 kt, giving a decrease of 150 kt, about 14.5%. For a register reproduction retain 1.04 and 0.886 Mt and disclose its precision. Do not silently switch sources, compute a falsely precise difference or call provisional evidence verified. Carry the qualification into every Quest appearance, including the nine charts, Canada card, data downloads and citations.
- Preserve the old 1.39 to 1.26 Mt, −9.3% calculation as a regression case for misleading aggregation. Quest provided about 70% of the later mixed amount. Without it, the other two rose about 7.1% on the previous inputs. Recalculate that result before using it and identify both projects. Treat the old 3.2% and 3.5% coverage ratios as diagnostic only unless their basis is defensible. The hypothetical +34% from adding Petrobras Santos Basin is a sensitivity warning about incompatible scope. Remove that figure from the main narrative.
- Maintain the eligibility table with entry identifiers, years, exact measures, full/partial flags, precision, quality status, operator or regulator locator, register value, change where valid and plain-language exclusion reason. Identify company totals separately to avoid double counting. A partial first year at Moomba, a changed method at Sleipner and an uncertain basin-wide measure in Brazil are useful concrete examples. No qualifying pair means an explicit explanation and no invented rate.

**Suggested replacement for “What changed at projects reporting in both years?”**

> **Only three projects had comparable figures over two full years.** Of 23 entries with figures in both 2024 and 2025, three met the checks for tracking the same measure within each project. Quest reported lower injection in Canada. Its 2025 figure is provisional. The two US projects reported a different measure of storage, so we show their results separately. These records cannot establish the direction of global storage.

Use “marked unverified by the operator” in place of “provisional” if that is the precise source wording. Update the headline if further checks change eligibility.

## 3. Make evidence reliable at the level of each statement

### 3.1 Correct misleading headlines wherever reused

Do not generate current headlines from historical archive titles. Store the original title verbatim when known, the contemporary monitoring description, a corrected reader headline, evidence locator and any correction separately. Reuse the corrected claim everywhere, including table cells, search results, map data, citations, exports and PDF references. Preserve the source’s actual title in bibliographies with appropriate context.

| Case | Correct reader copy and treatment |
|---|---|
| Germany | “Germany awards two industrial CCS contracts worth up to €2.65 billion.” Verify the two ceilings from the ministry list. The wider multi-technology round had a €5 billion limit. Cite its €4.92 billion across 13 projects only if confirmed. Explain that payments depend on verified reductions. Eliminate the old “Germany commits €5 billion to carbon capture push” as a current assertion. Use the same meaningful precision throughout. |
| Switzerland | “Switzerland approves up to CHF 41.7 million for the Otelfingen carbon capture project.” Recheck the award terms and cite the supporting article or primary decision. Remove €41.7 million from active claims. Give A$73.9 million only if supported by the edition’s exchange rate. Keep the currency correction visible in Section 11. |
| Netherlands | Apply Section 2.2 even if the original headline or an earlier summary sounds authoritative. No link labelled “Read original source” should suggest that the letter verifies the amount. |
| Sweden | Preserve the recorded CO2CRC decision to use the Commission’s €3 billion limit. Explain the parallel SEK 36 billion legal notice, C/2025/353, with its source and exchange-rate sensitivity in methods. Count once. |
| Norway | Check [the unavailable trade article](https://cyprusshippingnews.com/2026/11/12/norway-consolidating-lead-role-for-co2-storage/) (`2026-11-13#04`). Locate a verified new address, accessible archived copy or independent primary support for a narrower claim. Otherwise flag “Original article unavailable” in the archive, remove direct-verification language and withhold unsupported conclusions. |

### 3.2 Reconcile publication dates, revisions and duplicates

Audit `dashboard/data/model/evidence-documents.csv` against `dashboard/data/evidence/page-metadata.csv` and the underlying record and curation tables. Include one-day differences. The publication review flagged about 85 discrepancies. A fresh exact-URL comparison of populated publication dates found 86 mismatching document rows, including 23 with linked claims. Reproduce both scopes, record the matching rules and publish the resolved and remaining counts internally. Neither count is a target. Differences may reflect legitimate revision history, time zones or redirects.

- Distinguish event date, first publication, revision, observation period, monitored/recorded, retrieved, last successfully checked and dashboard build. Never promote a monitoring date, inferred URL date or build date to publication. Avoid “Updated today” for an older dataset just checked today.
- Prioritise cited material, financial and scientific claims, current news, substantive revisions, redirect duplicates and large discrepancies. Compare visible dates, reliable metadata and original reporting. Record evidence for each override. Do not blindly prefer the monitoring record or the most recent timestamp. If genuinely unresolved, disclose uncertainty and avoid using that date to qualify for a weekly window.
- Reconcile the [September Euronews URL](https://www.euronews.com/2026/09/09/delay-tactic-or-genuine-solution-carbon-capture-under-fire-again-as-eu-invests-in-unproven) and its [November destination](https://www.euronews.com/2026/11/24/delay-tactic-or-genuine-solution-carbon-capture-under-fire-again-as-eu-invests-in-unproven). Cached metadata identifies first publication on 9 September 2026 and modification on 24 November. The November record gives 25 November and monitoring occurred on 26 November. Check `rec-2026-09-10-02` and `rec-2026-11-26-05`. Retain both monitoring events. Link to one canonical article with versions unless separate works are established. Do not double-count it as independent coverage or attach a November title to a September version without qualification. Recalculate Section 9 if the analytical unit changes.
- Suggested wording after confirmation — “First published 9 September 2026. Updated 24 November. CO2CRC recorded the update on 26 November.” Use the original publication date in the citation and preserve revision history. Test both searches and back-navigation.

### 3.3 Separate verification of a document from support for a claim

Use the existing evidence model. Give each material assertion a stable ID, defined population, measure, period, scope, source IDs, exact locators, evaluation date, verification state, calculation or reasoning, applicable qualification and permitted use. A document can support one statement and leave another unresolved. A working URL and a checked title establish very little about the number in a table.

| Evidence state | Reader treatment |
|---|---|
| Directly supported | Name the original publisher and link to the relevant page, data row or table. |
| Calculated by CO2CRC | Label the derivation. Show inputs, scope, formula, source precision and rounding. |
| CO2CRC assessment | Identify the judgement and link to the observations behind it. |
| Reported through another source | Say “Reported by …” and cite the source actually read, including the locator. |
| Metadata checked only | Show bibliographic status in the library. Do not grant the claim verified status. |
| Conflicting, inaccessible or unsupported | State the specific uncertainty, restrict reuse, or omit. Preserve the issue and next action internally. |

Review the prior baseline of 832 library documents, 309 cited documents, 756 linked claims and 652 monitoring records. Explain the distinction near Section 10. Reconcile missing titles, dates, access details and countries, including the 64 records known through periodic reports and 134 recorded-only documents. Report counts by **claim** as well as document. Prioritise executive, funding, comparative and chart claims. Prevent indirect evidence being silently promoted by search snippets, copied citations or exports. Do not fabricate original titles, human sign-off or missing metadata.

## 4. Establish a consistent editorial standard

Every substantive section, figure and table must answer four questions within its immediate context.

1. What am I looking at? Identify the measure, unit, place, population and period.
2. What does it tell me? Lead with one specific finding and the most useful number.
3. Why does it matter? Explain the implication for deployment, operations, investment, policy or climate mitigation.
4. How confident can I be? Give the limitation that materially changes interpretation. State what remains unknown.

Use this as a writing test. Avoid four repeated boxes and generic “Why it matters” boilerplate. A useful conclusion can be that a trend cannot yet be measured. Write for educated non-specialists. Define acronyms at first meaningful use and provide accessible definitions when arriving by deep link. Distinguish capture, transport, injection, storage and net emissions avoided. Use Mt for million tonnes, Mt/year for a yearly rate and the correct gas basis for each observation. A rate can be measured or designed. Never define the unit itself as proof of design capacity. Use ordinary language for investment decisions, engineering design, monitoring, enhanced oil recovery and government finance.

### Standard chart layout

| Position | Treatment | Example |
|---|---|---|
| Finding | One prominent sentence in CO2CRC dark blue | “Three-quarters of identified capture capacity had yet to reach construction.” |
| Descriptive subtitle | Quiet, high-contrast text | “Worldwide annual design capture capacity by development stage, July 2026.” |
| Graphic | Label values and units directly, use consistent scales for like measures | Four stages, starting at zero. |
| Interpretation | One or two concise sentences adjacent to the plot | “Of 522 million tonnes per year identified, 398 million remained in development. Delivery depends on investment, approvals and infrastructure.” |
| Essential qualification | Keep in the visible figure | “Proposed capacity can change or be cancelled.” |
| Evidence | Publisher, edition, locator and linked calculation | “Global CCS Institute, Global Status of CCS 2026, executive summary, p. 1. Calculation by CO2CRC.” |
| Actions | Secondary, keyboard accessible | View data · Download CSV · Download chart · Cite · Methodology |

Aim for a short finding and roughly 25–55 words of explanation per major graphic. Give small multiples one shared introduction and one short observation per project. Retain extra space where uncertainty is consequential. Prefer replacement and consolidation over appending paragraphs. Move restatements, detailed formulae and lengthy reconciliations into accessible disclosure panels. Keep key warnings visible when collapsed. Use restrained green accents for assessment and amber for material uncertainty. Never rely on colour alone. Place the figure, caption and source in a semantic group. Generate accessible descriptions from the same values. Test a chart on its own, away from the surrounding page.

## 5. Rework the opening, About and Sections 1–2

### Masthead and permanent About section

Add a short introduction below the title and an **About this Monitor** link. Use a permanent, linkable subsection at the start of Section 1, distinct from **About this edition**. Retain the eleven-section navigation and direct access to current news. Keep the detailed methods in Section 11.

> A weekly assessment by CO2CRC of global carbon capture and storage deployment, operating performance, investment and policy, drawing on international databases, government records, scientific research and project disclosures.

Suggested permanent copy, adapting only to documented practice:

> **About the Global CCS Monitor**
>
> The Global CCS Monitor brings together public evidence about the development and performance of carbon capture and storage (CCS) worldwide. It examines how quickly projects are progressing, how much carbon dioxide facilities actually capture and inject, how governments and industry are investing, and what constrains delivery.
>
> **Why this Monitor exists**
>
> A proposed project, an operating facility and a measured quantity of CO₂ stored underground describe different stages of delivery. The Monitor brings them together so readers can distinguish planned capacity from operating results and assess what the evidence tells us about climate mitigation.
>
> **How we choose projects**
>
> International datasets provide the global picture. CO2CRC examines selected projects in more detail for the lessons they offer about technology, operations, infrastructure and commercial development. Each featured project explains why it was selected.
>
> **Why figures may be incomplete**
>
> Reporting requirements and publication schedules differ. Some operators disclose annual performance. Others publish only design capacity or cumulative results. Where a comparable figure is unavailable, we explain what is missing and how that affects interpretation.
>
> **When information changes**
>
> CO2CRC updates the Monitor weekly. Individual datasets follow their publishers’ release schedules. Each major figure identifies the period it describes and the evidence behind it.

Publish the selection statement only after the new process is implemented. Add concise links for editorial and scientific oversight, the actual role of AI and human review, evidence selection and verification, CO2CRC’s industry role and material interests, corrections and feedback, and citation guidance. Base them on documented practice. Do not assert independence, scientific approval, peer review or a contact address without evidence. Record any needed governance text in the handover.

### Headline indicators and what the evidence tells us

Retain four linked indicators with units and scope immediately visible. Use “113 operating CCS facilities”, “68 Mt CO₂/year of operating design capture capacity”, “56 Mt CO₂/year of design capture capacity under construction” and “421.7 Mt CO₂ recorded cumulatively by the London Register, 1996–2025”. Give July 2026 on the first three. The last tile must carry “2025 reporting incomplete” and a short warning about oil recovery and recycled volumes. Avoid implying all 113 capture CO₂, that 59 construction sites each add capture capacity, or that 421.7 Mt is verified permanent storage. Explain that annual capacity cannot be divided into a cumulative volume to measure utilisation. Keep definitions, citations and cross-links close.

Elevate **What the evidence tells us** as the clearly attributed CO2CRC assessment. Merge repetitive overview text. Keep the weekly news and the longer-term evidence distinct. Adapt these five dated examples, linking to the supporting sections and calculations.

- **Facility numbers grew faster than capture capacity.** Between July 2025 and July 2026, the reported number of operating CCS facilities rose 47%, while annual design capture capacity rose 6%.
- **Most proposed capacity remains in development.** About 76% of all identified capture capacity had yet to reach construction in July 2026.
- **The global storage trend remains uncertain.** Fewer entries reported 2025 volumes, preventing a reliable conclusion about whether worldwide storage rose or fell.
- **Local conditions affect delivery.** At Gorgon, pressure management constrains injection. At Moomba, flooding affected supplies of CO₂ from gas processing.
- **US commitments exceed recorded payments.** For 26 selected federal awards with both figures, payments to date equalled 8.8% of commitments. Award timing and reporting delays affect this comparison.

Use fewer findings when necessary. Avoid repeating the same paragraph in the overview, chart and assessment. Never elevate an unsupported figure just to fill a slot.

### Edition coverage, weekly news and board comparison

Consolidate the repeated edition dates. Separate the seven-day news window, 14-day monitoring check, changes since the last board edition, release year, data period and last successful check. Example — “This edition covers 24–30 December 2026. No briefings were scheduled on 25 or 28 December because of Australian public holidays. All other scheduled checks were completed.” Only use that wording when the log confirms it. Distinguish a missed scan, a scheduled holiday and a completed search with no qualifying developments. An earlier report discovered this week belongs in its proper period. For an older dataset, use wording such as “2023 emissions data · checked 30 December 2026”.

Section 2 should reconcile “since 24 October” with the inclusive 25 October–30 December window. Give a short reason for selecting the leading developments. Preserve material recent events from outside Australia and maintain specific implications.

- Japan’s post-injection guidance affects the duration of monitoring responsibilities and closure costs. Verify the conditions and link to the relevant pages.
- China’s proposed mineralisation credits could create a revenue source if adopted. State the consultation deadline and status.
- Contrast the UK’s redirection of planned spending while retaining existing contracts with Germany’s conditional awards. Two jurisdictions cannot establish a worldwide policy trend.

## 6. Section 3 — Turn the bar charts into a coherent account of deployment

Use [Global Status of CCS 2026, executive summary, p. 1](https://www.globalccsinstitute.com/wp-content/uploads/2026/10/Global-CCS-2026-Executive-Summary.pdf) and the prior editions and original/restated observations in `dashboard/data/curation/gccsi-history.csv`. Use the Global Carbon Project’s Global Carbon Budget release specified in the project for the emissions denominator. Validate version, date and scope of each source. Provide direct primary links alongside the chart rather than a general organisation home page.

### Caption bank for the 30 December fixture

**A. CCS facility numbers grew much faster than capture capacity.**

*Operating facilities and annual design capture capacity worldwide, July 2025 to July 2026.*

> The number of operating facilities rose from 77 to 113, an increase of 47%. Design capture capacity grew 6%, from 64 to 68 million tonnes per year. Facilities that transport or store CO₂ can increase the count without adding capture capacity.

Keep the two percentage bars on one scale. Show the original values too. Do not infer the number of openings from changes in reported counts.

**B. Annual additions to operating capture capacity slowed in 2026.**

*Global CCS facilities and design capture capacity, July observations in 2024, 2025 and 2026.*

> Operating capacity increased by 13 million tonnes per year between 2024 and 2025, then by 4 million tonnes per year between 2025 and 2026. Capacity under construction rose from 44 to 56 million tonnes per year in the latest interval. Three observations cannot establish a lasting trend.

Use all three panels. Check the sequences 50/77/113 operating facilities, 51/64/68 Mt/year operating capacity and 51/44/56 Mt/year under construction. Explain net changes, revisions or breaks in coverage. Keep methods behind the plot.

**C. Three-quarters of identified capture capacity had yet to reach construction.**

*Worldwide design capture capacity by development stage, July 2026.*

> Of 522 million tonnes of annual capacity identified by the Global CCS Institute, 398 million tonnes were still in early or advanced development. Turning these plans into operating capacity depends on approvals, investment decisions, infrastructure and commercial agreements.

The four mutually exclusive stages are operating 68, under construction 56, advanced development 253 and early development 145 Mt/year. Calculate (253 + 145) / 522 = 76.2% from inputs before rounding. Retain the 13% operating share in the detail. Do not imply a completion probability. For the separate 2010–2026 all-stage chart, use a finding such as “Capacity across all stages rose from 513 to 522 million tonnes per year in the latest year.” Explain why this series includes proposals and cannot show how much entered operation.

**D. Operating CCS capacity remains small relative to global CO₂ emissions.**

*July 2026 design capacity as a share of 2025 fossil and industrial CO₂ emissions.*

> Operating capacity of 68 million tonnes per year was equivalent in scale to 0.17% of annual emissions. Including construction raises the comparison to 0.32%. Including all proposed capacity gives about 1.34%. The figures illustrate scale and cannot measure actual emissions avoided.

Show the nested numerators 68, 124 and 522 Mt/year against 38,995 Mt for 2025, subject to the applicable release. State “Each bar includes the stages above it”. Do not silently switch to mutually exclusive rows in the chart data or CSV. Explain differences in gas sources and why no equivalent Australian percentage is calculated where denominators differ.

**E. Enhanced oil recovery accounts for about four-fifths of historical recorded volumes.**

*London Register, cumulative reported CO₂ volumes by storage category, 1996–2025.*

> The register records 421.7 million tonnes of CO₂. About 82% is associated with enhanced oil recovery, where CO₂ is injected to assist oil production. Some volumes may include recycled CO₂. This limits what the total can tell us about permanent storage or climate mitigation.

Define dedicated storage, storage associated with processing and enhanced oil recovery according to the register. Retain the incomplete final-year qualifier. Distinguish the register’s selected entries from a census. Never infer permanent abatement by subtracting one category.

**F. Fewer entries reported storage for 2025, obscuring the global trend.**

*Annual volumes by storage category and number of entries with a figure, London Register, 1996–2025.*

> The register records 36.2 million tonnes from 29 entries for 2025, compared with 43.6 million tonnes from 49 entries for 2024. Three US entries with no 2025 figure alone accounted for 10.9 million tonnes in 2024. This exceeds the 7.4 million tonne gap between the reported totals. We cannot establish whether global storage rose or fell.

Show the coverage strip aligned to the years, a visibly incomplete final bar, and **How complete are these data?** Keep the key message on screen and in exported charts. In the detail, explain the following using stable IDs and a year-to-year join.

| Check | Dated example |
|---|---|
| Earlier and later totals | 43.58 Mt and 36.17 Mt. Difference approximately 7.4 Mt. |
| Both years | 23 entries, comprising 22 projects and one company aggregate. |
| Earlier year only | 26 entries, of which 17 were in the US. |
| Later year only | Six entries. The net change of 20 hides turnover. |
| Three largest earlier-only US entries | Denver Unit / Wasson San Andres Field, 6.7660926 Mt. Hobbs Field, 2.1472404 Mt. Seminole San Andres Unit, 1.9812187 Mt. Combined 10.8945517 Mt. |

Recompute the ranking, comparison and wording each week. Test that these are the three largest under the stated selection rule before using that description. Do not impute their later volumes, assume closure, add them back or claim that they caused the entire change. Distinguish the reason the comparison is unreliable from the reason a particular entry is missing. Check any proposed explanation involving US reporting deadlines directly. A separate agency’s timetable cannot establish the cause of an individual register omission.

Under **Why is information missing?** use a definite explanation only with supporting evidence.

| Circumstance | Example reader copy |
|---|---|
| Documented reporting delay | “The reporting year has ended. The regulator expects to release results in [verified month].” |
| Limited disclosure | “The operator publishes design capacity. We found no annual operating figure for this period.” |
| Different reporting periods | “The operator reports by financial year. The register comparison uses calendar years.” |
| Different measurements | “One source reports capture at the plant. The other reports injection underground.” |
| Partial operation | “Injection began in September 2024. The first figure covers only part of the year.” |
| Unknown | “We found no comparable figure for this year. The reason is unknown.” |

For example, a missing 2025 calendar-year register value for Gorgon can coexist with a 2025–26 operator disclosure in CO₂e. Keep the two series separate. Link to the operator evidence without filling the register gap.

**G. Storage infrastructure, permitting and database differences.** Answer the existing EU and Norway questions in the lead. A target of 50 Mt/year by 2030 and applications exceeding 80 Mt/year measure different things. Never infer a 30 Mt/year shortfall or surplus. Separate announced, permitted, operational and measured amounts. For the International Energy Agency and Global CCS Institute explain the documented coverage, facility versus project unit, cut-off dates and thresholds behind differences. Avoid invented causes, merging totals or showing unresolved matching diagnostics to readers.

## 7. Make the selection of projects defensible

### Explain the different populations

Give readers a compact **Which projects are included?** explanation near the first project chart. The register’s 70 historical entries, 23 with two annual observations and three passing within-project checks form one sequence. The 16 performance profiles, nine featured charts and 33 watchlist entries, of which 29 have stated capacities, serve other purposes. Some overlap. They are neither additive nor one continuous funnel.

Replace the first-nine rule (`if int(p["order"]) <= 9` in `scripts/dashboard_evidence.py`) with explicit editorial selection. Extend existing curation with stable ID, purpose, reason for inclusion, relevant evidence and dates, featured flag, display order, key constraint or lesson, evidence status, latest substantiated change, next milestone where available and review date. Selection should consider Australian relevance, operating history, technical significance, infrastructure model, commercial scale and a distinct lesson supported by usable evidence. For performance charts require actual observations. Record why the other profiles are in the extended table rather than plotted. Distinguish those from projects lacking usable data altogether.

Do not invent motives retrospectively or imply a statistically representative sample. Document the new rules and apply them consistently. Preserve historical records. If a reason cannot be substantiated, keep the profile available with the limitation visible and omit it from the featured set pending review. Reordering the data file must not alter membership.

### Suggested introduction

> **Nine projects illustrate different challenges in operating CCS infrastructure.** The case studies cover several capture technologies, storage settings and infrastructure models. Read each chart as the operating history of one project. Boundary Dam reports capture, while Gorgon reports injection. Differences in the measurements prevent a simple ranking of performance.

> **Only one of these nine projects currently supports a direct comparison with its design rate.** Boundary Dam reports annual capture on a basis that matches its published design capture rate. For the others, the quantity, unit, operating period or design basis differs or is unavailable.

Recalculate the eligibility count after resolving Quest and other measurement issues. Provide **Why we follow this project**, one observation, source and a concise explanation for unavailable design ratios. Verify each suggested rationale and any cause independently. Do not attribute the direction of a bar to a specific cause solely because a constraint is known.

| Project | Proposed selection rationale | Suggested chart observation |
|---|---|---|
| Gorgon | Reservoir pressure management at industrial scale | “Injection rose to 1.46 million tonnes CO₂e in 2025–26, remaining below 2.2 million tonnes in 2020–21.” |
| Moomba | Supply from the host gas-processing operation and start-up | “Moomba injected about 1.3 million tonnes CO₂e in 2025–26. The preceding year included start-up in September 2024.” |
| Quest | Multi-year hydrogen production and dedicated injection history | “Shell reports 1.036 million tonnes injected in 2024 and 0.886 million in 2025. It marks the later figure as unverified.” Use this only with the operator series. |
| Alberta Carbon Trunk Line | Shared transport linking industrial sources and oil recovery | “The register records about 1.38 million tonnes in 2025. This is a volume associated with the system and cannot establish pipeline utilisation.” Confirm the exact measure. |
| Boundary Dam Unit 3 | Capture at a coal-fired power unit with a compatible design comparator | “The unit captured about 720,000 tonnes of CO₂ in 2025, equivalent to 72% of its design capture rate.” |
| Sleipner | Long offshore operating history and changes in data quality | “The register records substantially lower volumes than in 2020. A change in the evidence source limits interpretation of the latest figure.” Flag interim records. |
| Snøhvit | Offshore injection and operating interruptions | “The series includes a reported zero in 2021 and about 0.46 million tonnes recorded for 2025.” Verify source changes before inferring a trend. |
| Northern Lights, phase 1 | Shared cross-border shipping and storage infrastructure | “About 210,000 tonnes were injected from January to November 2026. The figures cover part of the year.” |
| Illinois Industrial CCS, Decatur | Geological storage associated with ethanol production | “The latest annual figure in this series is about 330,000 tonnes for 2024. No comparable 2025 figure appears in this edition.” |

Use clear financial versus calendar year labels, visible partial-year patterns, truthful precision and separate descriptions for different measurements. Ensure all 16 profiles, chart text, tables and sources reconcile. For Brevik and Uthmaniyah, distinguish missing annual measurements from a repeated design rate. Explain which evidence would enable a future comparison.

### Replace the watchlist capacity headline with “Projects to watch”

Remove the implied comparison of 422,000 tonnes/year from two selected capture projects with 68 million tonnes/year worldwide. It does not establish market share or performance. Retain the capacity table as supporting data and explain why entries without a published capacity remain on the watchlist.

> CO2CRC follows selected projects and initiatives for what they can tell us about technology, commercial scale, shared infrastructure and Australian development. The watchlist highlights significant milestones and the evidence still needed to assess progress.

Use columns **Project · Why we follow it · Current verified stage · What changed and when · Next documented milestone · Source**. Start with changes in the edition window. If none are confirmed, say so without implying no activity. Examples include CarbonNet for shared Australian storage, Northern Endurance Partnership for offshore infrastructure serving UK clusters, and Stockholm Exergi for commercial-scale bioenergy with CCS. Verify the stages, approvals, commissioning or first-capture dates before display. Give “No date announced” where supported or “No date found” otherwise. Do not manufacture a schedule. Explain why Gorgon and Moomba may be classified by injection in this register and by capture elsewhere.

## 8. Section 4 — Make Australia an operating case study

Lead with the explanation currently below the profiles.

> **Australia’s two operating commercial CCS projects illustrate different constraints on storage performance.** At Gorgon, reservoir pressure management limits injection. At Moomba, flooding has affected the supply of CO₂ from gas processing. Annual storage depends on the host facility, CO₂ supply, capture equipment, transport and the storage reservoir.

Verify the period and scope against the operator statements in `dashboard/data/curation/australia-projects.csv`, Chevron Australia’s Environmental Performance Report 2026, sections 7.1–7.2, p. 83, and Santos’s third-quarter reporting and relevant partner disclosures. Keep the operator’s stated explanation separate from CO2CRC interpretation. Avoid attributing a whole annual change to an isolated disruption.

**Add a proportional bar for Gorgon.**

> **Gorgon injected about one-quarter of the reservoir CO₂ available for injection in 2025–26.** Chevron reported that 5.55 million tonnes CO₂e were removed from produced gas and available for injection. Of this amount, 1.46 million tonnes were injected underground. Reservoir pressure management constrained injection.

Calculate 1,456,124 / 5,545,286 = 26.3% rounded. Label the bar “Injected” and the balance “Remainder of available reservoir CO₂”. Verify the denominator against Chevron’s definition. Never label the remainder as emissions without tracing its disposition. This ratio measures neither regulatory compliance nor utilisation of design capacity. Keep the undivided amounts in accessible data. Do not calculate an analogous ratio for Moomba without a matching denominator.

Explain the Institute’s combined 5.7 Mt CO₂/year design capture figure separately from annual CO₂e injection. Identify Moomba’s partial first year. Retain actual units, operator, period and exact source. Caption the Safeguard table so readers understand that host-facility emissions, credits and CCS project performance cover different quantities. Keep proposed Australian projects and their evidence dates separate from operating results.

## 9. Section 5 — Follow the money without conflating stages

### Programme ceilings

> **Three programmes disclose separate CCS funding limits totalling A$29.4 billion.** CO2CRC monitors 15 programmes and funding measures. Nine are classified as CCS-specific. Three have published, separately identifiable limits that can be added without overlap. Other measures include broader industrial programmes, tax incentives, estimates and funding already counted within a larger programme.
>
> These are multi-year ceilings. The total cannot establish how much funding remains available or how much has reached projects.

Show 15 → 9 → 3 only after testing the classification and inclusion logic. Identify the three contributing programmes by name, original currency, period, conversion date and basis. Explain the US carbon management appropriation, Sweden’s bioenergy support and Denmark’s CCS Fund. Count US direct air capture hubs within the parent envelope once. Explain subsequent reallocations or cancellations. Keep Japan’s indicative share out of published limits, the UK’s mixed envelope separate, and the uncapped US 45Q tax incentive outside the sum. Do not add German contract ceilings or other awards to programme totals. Preserve exchange-rate provenance.

Keep stages distinct — proposed, selected for negotiation, allocated, obligated, contracted with conditions and paid. Separate commercial project cost from public support. Label any status-weighted value as a scenario calculation and publish its weights and basis. Never infer a probability of spending from an editorial weight. In the EU Innovation Fund view, explain which project purposes were selected and identify the boundaries of the total.

### A new US payment comparison

Resolve the apparent contradiction between “payments were found only for Norway” and subsequent US payments. Example, after verification — “Programme-level expenditure was identified for Norway. US federal records also show payments on selected individual awards. These records do not establish total programme spending.”

Join `dashboard/data/curation/us-award-scope.csv` to `dashboard/data/sources/accepted/us-awards.csv` by unique award ID. Use [USAspending](https://www.usaspending.gov/) and link directly to the individual award URLs stored in the accepted file. Reconcile the 28 curated IDs with the 27 matched records. Specifically investigate Pelican storage hub, California, `DEFE0032624`, absent from the accepted snapshot. Document its disposition and refresh only through the established process. Never silently discard an unmatched ID or treat it as zero.

| Fixture check | Result to reproduce before any newly verified change |
|---|---:|
| Matched awards | 27 |
| Matched awards with both figures | 26 |
| Positive outlays | 23 |
| Explicit zero outlays | 3 |
| Matched award with unknown payment | 1 |
| Obligations for the same 26 | US$1,458,408,893 |
| Outlays for those 26 | US$128,498,948.08 |
| Ratio of total outlays to total obligations | 8.8% |

Use the latest coherent award balances, not repeated snapshots or the arithmetic mean of award percentages. Include reported zeroes. Exclude both sides of the Decatur record with unavailable payment data from the ratio. Distinguish “US$0 recorded as paid” for Mitchell from “Payment amount unavailable” for Decatur. Validate currencies, duplicates, negative adjustments and denominator integrity. Never clip real overpayments or draw a proportion where the denominator is zero or invalid.

> **US federal records show payments equal to 8.8% of commitments across 26 selected CCS awards.** For awards with both figures, the government had committed US$1.46 billion and recorded payments of US$128.5 million. Payments can occur over several years and reporting can lag. The percentage covers only these awards.

Add a labelled horizontal proportional bar and accessible data table. Show the effective date or clearly identified retrieval date. Avoid calling the balance unspent, overdue or available. Explain the concentration in large demonstration awards and timing only where supported. Include the exact sample definition, coverage count, formula and source IDs in the download and citation.

## 10. Sections 6–9 — Interpret geography, policy, technology and public debate

### Country explorer

Generate the relevant question and a supported interpretation when the reader selects a layer, geography or time period. Preserve the default global overview. Make scope and unknowns follow the state in the map, country card, legend, ranked table, mobile layout, copied citation and download.

| Layer | Reader question |
|---|---|
| Operating facilities | Where has commercial CCS infrastructure entered operation? |
| Capture capacity | Where is the largest installed capacity to capture CO₂? |
| Recorded storage | Where are measured injection or storage volumes publicly available? |
| Development pipeline | Which countries have the largest identified volumes of proposed additional capacity? |
| Government funding | Where have governments published identifiable CCS commitments or limits? |
| Recent developments | Where has CO2CRC identified significant recent activity? |

Distinguish no data, zero, no eligible record and an unselected country. Separate national statistics from mapped project subsets and the watchlist. Describe funding populations and overlapping cross-border records. Indicate when country totals cannot be added. Explain selected site coverage and ranking exclusions. A lack of monitored stories is not a measure of industrial activity.

> **Decatur is close to a substantial concentration of industrial CO₂ sources.** Within 200 km, 52 qualifying facilities reported 73.2 million tonnes of direct CO₂ emissions in 2023. The geographical concentration suggests a potential role for shared infrastructure. Assessing feasible capture would require analysis of technology, cost, transport and commercial participation.

Verify the source, annual threshold of at least 100,000 tonnes per facility and distance definition. At 50 km the selection changes to two in the reviewed snapshot. Recompute all fields on every radius change. Make clear that proximity cannot establish demand or capturable volume.

### Policy

Lead with the substantiated implication. Example — “Germany has awarded contracts linked to verified emissions reductions. The UK has redirected some planned expenditure while retaining existing commitments. The distinction between announced support and enforceable contracts matters for projects seeking finance.”

Label proposals, consultations, enacted requirements, funding decisions and implementation milestones separately. For example, distinguish a government request for an investment decision at Abadi from a statutory deadline. Show the date, responsible institution, affected parties, what changes next and original source. Explain any distinction between event direction and the tone of media coverage.

### Technology and research

Answer **What problem does this address? What was demonstrated? What still needs to happen?** Apply a documented evidence label, such as Simulation, Laboratory experiment, Pilot demonstration, Field trial or Commercial operation. Use a separate classification for guidance, research funding or standards. Do not infer commercial readiness from a paper, announcement or favourable result.

> **Machine learning could help screen storage scenarios.** The model explained much of the variation in its test data, with R² values around 0.92–0.94. A value of 1 represents a perfect fit on that measure. Independent field validation would help establish its usefulness for commercial decisions.

Check the actual validation design and what was predicted. Never translate R² into percentage accuracy. For the Quebec molten-borate demonstration distinguish the operating conditions shown at the mill from any unmeasured long-term cost, durability or energy use. Apply the same standard to offshore monitoring, microbubble injection, ship capture and other items. Disclose CO2CRC involvement where relevant and avoid promotional wording.

### Media and community

> **Critical views dominate the commentary selected for this analysis.** CO2CRC classified 53 of 63 selected media, opinion and community-related records from May to December 2026 as critical. The analysis describes how the selected items presented their subjects. It cannot establish public support for or opposition to CCS.

Recalculate 53 critical, five neutral and five supportive after the Euronews and duplication checks. Define the unit of analysis, inclusion rules, treatment of routine news, geography, period, selection bias, duplicate versions and how mixed views are handled. State who or what coded tone and what review occurred. Avoid equating criticism of one policy with opposition to CCS. Explain **Direction** as the change in project or policy status and **Tone** as the article’s treatment of the subject.

Add **What concerns are being raised?** using evidence-linked theme coding. Consider public expenditure and value for money, continued fossil fuel production, storage integrity and environmental risk, delivery and operating performance, consultation and consent, and climate effectiveness. Retain uncoded or uncertain cases. Publish counts with representative linked examples only after validation. Explain overlaps for multi-label records. Do not present a poll, invent counts or force items into a category. If the evidence cannot support a distribution yet, provide a clearly qualified qualitative summary and a review queue.

## 11. Sections 10–11, exports, print and accessibility

- Make the library explain the difference between all documents, cited documents, claims and monitored developments. Preserve claim-level geography, original versus indirect sources, revised dates, country and project filters, pagination, match-first sorting and return to search position. Test Gorgon, Quest, Netherlands, Euronews, Germany, Switzerland, Norway, Abadi, the UK licences and Saskatchewan. Distinguish general items, outside the watchlist and unresolved links. Never imply a report is unverified merely because its project has no watchlist match.
- Put **How to cite**, direct underlying evidence, CO2CRC calculations, measurement definitions, selection rules, known limitations and a dated revisions log within easy reach. Give publication name, edition, section or figure title, source and locator. A revision must change the live claim, not only the ledger. Never use local file paths, internal identifiers or fabricated public URLs in citations.
- Offer a **Download chart** action on substantive graphics, including individual case studies. Support a high-resolution PNG suitable for a board slide and scalable SVG where technically feasible. Include the finding, units, axes, legend, dates, population, critical qualification, source, attribution and CO2CRC edition in the asset. Use local assets and preserve text, CO₂ glyphs and contrast. If canvas or clipboard restrictions intervene, offer a working offline save or print alternative. Provide CSV for the actual visible values and coverage flags. Use clear filenames containing subject, scope and date. Verify downloads by inspecting the files. Do not export hidden global values for a filtered chart.
- Keep the compact publication appearance. Maintain large, readable, keyboard-operable controls. Increase the mobile “Definitions, sources and citations” target from the recorded 32 px to approximately 40–44 px. Test focus visibility, skip links, sticky navigation, disclosures, map controls, table headings on stacked rows, accessible names and live updates. Avoid sideways page scrolling and reliance on hover. Compare before/after page length. Remove redundant text and reserve details for secondary calculations.
- Retain **Executive brief** (two A4 pages), **Analytical report** (target 10–15 A4 pages, default browser print) and **Full technical appendix** (complete, potentially very long). Clarify the third option in the menu, page header, document title and suggested filename. If it reproduces the whole dashboard plus all evidence, use **Full report and technical appendix** consistently. Warn that it includes all unfiltered records and may exceed 170 pages, without hard-coding the current length. Never let a current filter truncate it.
- References must be self-contained. Give each material brief claim an identifiable source marker. Use compact numbered references matched to the exact claims, readable publisher, title, date/edition, page or table and resolvable link or DOI. Separate underlying sources from calculated interpretation. Avoid generic “Source”, “here”, repeated identical labels, orphaned numerals or long raw URLs in running text. Include essential details in hard copy. Keep the main report bibliography limited to cited evidence and the complete library in the appendix.
- Keep figures, findings, legends, limitations and short source lines together across page breaks. Fix isolated headings at the bottom of Firefox pages. Check page two of the brief for empty space, crowding, clipping, units and traceable references. Verify all three outputs with and without an active filter, repeatedly, including cancel and restoration of the interactive state. Inspect the PDFs visually. Retain the full appendix locally for inspection or provide its exact reproducible path and creation command if unsuitable for version control.

## 12. Make the improvements survive every weekly build

Implement shared, deterministic calculations with evidence-linked editorial templates and dated overrides. Update the instructions used by the weekly AI process as well as the Python generator. Do not depend on an external model or a network fetch to render the local file. Build captions, chart data, accessibility text, citations, summaries and print from the same structured findings. For each finding record the applicable population, dimensions, inputs, source version, calculation, evidence status, period, limitation, selection rationale where applicable and a neutral fallback.

Apply these checks on every run.

1. Select the strongest substantive finding supported by the current data. No stale headline, outdated period, unreviewed causal claim or invented “why it matters”. When a comparison is unavailable, report the supported level and explain the obstacle.
2. Recompute coverage, changes, ratios and significant exclusions from unrounded figures. Use consistent decimal rounding, units and precision across all formats. Do not infer a direction from display-rounded values. When a count changes, recalculate pluralisation and all dependent copy.
3. Verify population and measurement compatibility. Test differences between CO₂ and CO₂e, design and measured quantities, fiscal and calendar periods, capture and storage, aggregate and individual rows, gross and net flows, and stocks and payments.
4. For small or concentrated samples, calculate project contribution and leave-one-out sensitivity where the aggregation is valid. Disclose a dominant record or reversal. Never use a sensitivity result to legitimise an invalid aggregate.
5. Resolve claim provenance, current title, amount, currency, funding stage, date and qualification before rendering. Prevent unconfirmed or contradicted claims entering executive copy. Surface legitimate evidence gaps as warnings. Do not publish a known false claim merely because a warning exists internally.
6. Regenerate on filter changes, data releases, expiry of an override, corrected evidence or changed selection. Active-year and 5-year, 10-year and since-inception controls must update labels, data, accessible text, citations and exported chart scope together. Handle no rows, one year, changed definitions, delayed releases, flat results and reversals gracefully.
7. Extend `scripts/publication_checks.py` beyond global string matching. Test each structured claim and each rendered occurrence in context, including dynamic data, hidden rows, copied text, generated assets, the matched-project subsection and all print products. A caveat elsewhere on the page cannot excuse an unsupported sentence. Preserve useful existing checks when changing markup.
8. Distinguish a blocking error, an omitted unsupported claim and a disclosed uncertainty. An invalid claim must be removed or corrected before rendering. Fail the publication check if a prohibited claim survives, preserve the last valid local edition and report affected claim IDs, locations, evidence and remedy internally. Continue building independent verified content where safe.
9. Maintain historical source versions and corrections. If the latest report structure is unknown, retain the last supported figures with their period and a clear update note. Never roll a date forward on stale data. Never hard-code the fixture’s number of projects, featured items, chart maxima or selection results.

## 13. Acceptance tests and evidence of completion

Use the documented environment and current weekly workflow. Inspect `.github/workflows/weekly-audit.yml`. Run the relevant steps locally in an isolated copy, excluding commits, publishing and messaging. Confirm paths first. The previous baseline used the following sequence.

```sh
export BUILD_DATE=2026-12-30 PYTHONDONTWRITEBYTECODE=1
.venv/bin/python scripts/build_entity_register.py
.venv/bin/python scripts/build_baseline_comparison.py
.venv/bin/python scripts/coverage_report.py --date 2026-12-30 --window 14
.venv/bin/python scripts/build_reliability_model.py
.venv/bin/python scripts/build_dashboard.py
.venv/bin/python -m pytest -q -p no:cacheprovider tests/test_publication_readiness.py
.venv/bin/python -m pytest -q -p no:cacheprovider tests/
```

Run the normal current-date build separately without the fixture override. Extend the publication-readiness, library, evidence, editorial, chart, source and weekly-audit tests. Use the project interpreter and Python 3.12 where available. The previous 568 passing tests are a reference, never a quota. Demonstrate the new tests catch the previous faults. Do not weaken tests simply to preserve old wording.

| Test family | Required demonstration |
|---|---|
| Missing values | Correct every empty category–year combination. Qatar 2025 remains missing, genuine zeroes survive, small positives remain visible. Same semantics on screen, in accessible data, CSV and PDF. |
| Verification | A metadata-only document cannot validate an award. Dutch amount, German scope, Swiss currency, Swedish decision and unavailable Norwegian article behave as specified in every output. |
| Dates | Resolve or flag every disagreement, including one-day gaps. Deduplicate revised Euronews coverage without deleting monitoring history. Show counts before and after by cause. |
| Scientific comparison | Trace 49/29/23/26/6, the three US omissions and the 10.9 Mt diagnostic. Assert the trend cannot be inferred. Separate within-project from cross-project eligibility and reconcile Quest precision and evidence. |
| Selection | Reorder inputs, add a profile, remove a measurement, change eligibility and verify the resulting selection, explanations, counts and charts. |
| Finance | Verify 15/9/3, parent–child exclusions, missing versus zero payments, unmatched Pelican, 26 paired awards and 8.8%. Test duplicate balances, a changed rate and missing denominator. |
| Future editions | Test a later weekly window, no new qualifying items, fewer facilities, stable capacity, reversed growth, a new register year with improved coverage, an unknown report layout and a stale curated caption. Retain the synthetic 120 facilities / 65 Mt per year case only in tests. |
| Reader experience | Check at 1440, 1280, 768, 375 and 320 px and 200% zoom. Inspect actual text wrapping, tables, captions, chart baselines, controls and map. Test local file and local preview, no unintended network requests, no broken anchors, duplicate IDs or script errors. |
| Cross-platform | Run Chromium, Firefox and WebKit. Where available test actual Safari print and offline use, VoiceOver, a physical phone and tablet. Report emulation separately. Do not change personal device settings to force automation. |
| Citations and exports | Follow a source from claim to supporting passage and back. Test multi-page and empty search, keyboard navigation, clipboard fallback, non-ASCII titles, DOI, corporate authors, undated and revised records, filtered CSV, PNG/SVG, RIS and BibTeX. Parse exports independently. Where installed, test actual import in an isolated Zotero, EndNote or Mendeley collection. Parser success alone does not verify import. |
| Print and repeatability | Inspect all three A4 versions, reference correspondence, chart page breaks, active filters, repeat prints and restoration. Rebuild twice with identical inputs, compare files and explain any changes. |

### Final reader test

Export or crop each principal chart with its caption and attribution. Can an unfamiliar reader identify the subject, period, unit, population, principal finding, limitation and source without opening another section? Could a director use it in a board paper without changing what it means? If either answer is no, revise the chart before handover.

### Deliverables

- Regenerated local dashboard, maintainable source changes, reviewed curation and reusable automated checks integrated with the weekly pipeline.
- Updated editorial guide, methods, source inventory, curation notes and operating instructions, including the reason for each project selection, AI and human responsibilities, and the distinction between a source statement and a CO2CRC interpretation.
- A new dated directory under `docs/` with before/after examples, principal screen and mobile views, downloaded chart samples, print outputs, scientific reconciliation, source and date exceptions, award inclusion table, corrected claims and test results. Preserve the preceding handover.
- A concise handover mapping **each requirement to the implementation, test or artefact, status and remaining limitation**. Give the path to the current HTML, changes in headline values, all intentionally withheld claims, sources still requiring confirmation, checks not run and any editorial decisions requiring CO2CRC review. Report the evidence for each unresolved item and what would resolve it.
- Finish with a recommendation on readiness for **supervised external release**. Separate evidence issues affecting a specific quotation from residual platform testing. Keep the work local for review. Passing tests alone is insufficient grounds for public release.
