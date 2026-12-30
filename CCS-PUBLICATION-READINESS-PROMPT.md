# Global Carbon Capture and Storage Monitor | Publication readiness

## Assignment for Claude Code

Work in `/Users/matthias/Documents/Claude-Code/01-CCS-Brief`. Implement the follow-up to `CCS-DASHBOARD-REFINEMENT-PROMPT.md` throughout the weekly generation pipeline. Deliver a regenerated local dashboard, corrected evidence model, working interactive and print views, reusable tests, updated documentation and a concise handover. Complete all workstreams. If a particular source or test environment is unavailable, continue independent work and report the precise limitation.

The audience includes journalists who need a defensible quotation, scientists checking a comparison and directors reading a short brief. Keep the existing CO2CRC design. The main goal is that readers can reproduce each important claim, identify the original publisher and understand exactly what changed.

### Protect the current build

- Read CLAUDE.md, the previous refinement and editorial prompts, dashboard/README.md, dashboard/EDITORIAL_STYLE_GUIDE.md, dashboard/METHODOLOGY_APPENDIX.md, dashboard/SCOPE.md, dashboard/data/SOURCE_INVENTORY.md, dashboard/data/curation/NOTES.md and docs/refinement-2026-12/HANDOVER.md. Inspect Git status and current changes first. Work from the newest coherent implementation. Preserve all unrelated and concurrent work. Do not reset, stash, commit, push, email, publish, dispatch workflows or replace historical snapshots.
- Reproduce the baseline in an isolated working area. Save before screenshots and quantitative checks before editing. Use 30 December 2026 as a fixed regression fixture, then run the current edition through the normal local build. Never replace a newer live edition with the fixture. Treat dates, counts, amounts and examples below as dated observations, never permanent defaults.
- Keep the eleven sections, offline single HTML file, accessible navigation, map and rankings, historical charts, source links, citations, CSV, RIS, BibTeX, corrections and separate board and weekly periods. Retain Australian English, the logo and the existing CO2CRC theme. Make changes in the source model, templates, curation, refresh and test code. A hand-edited index.html is insufficient.
- Start with scripts/dashboard_library.py, dashboard_charts.py, dashboard_opening.py, dashboard_design.py, dashboard_evidence.py, dashboard_editorial.py, dashboard_explorer.py, reliability_dashboard.py, build_reliability_model.py and build_dashboard.py. Trace current ownership before changing code. Reuse the accepted-source refresh path. Keep the build deterministic and network-free. Use approved public access for metadata retrieval, honour source licences and preserve the last accepted evidence if retrieval fails. Do not add external runtime dependencies or alter distribution.

## 1. Repair attribution before expanding the source library

### 1.1 Establish the baseline and distinguish missing from inapplicable fields

Recalculate the following from dashboard/data/model/evidence-documents.csv, evidence-links.csv and evidence-report.json. In the reviewed build, 826 documents were indexed, 304 had at least one linked claim, 719 claims were linked and the separate monitoring archive contained 652 records. Count cited documents once by stable ID, not once per use.

| Empty field in the reviewed CSV | All 826 | Cited 304 |
| --- | ---: | ---: |
| Original title | 205 | 19 |
| Publication date | 323 | 151 |
| Access date | 611 | 108 |
| Country association | 136 | 51 |
| Source URL | 0 | 0 |

Retain raw missing counts for comparison. Also report unresolved omissions separately from genuinely undated works, international coverage, non-applicable fields and sources known only through another publication. An existing URL does not establish that it opens the cited document.

### 1.2 Separate the original source from the publication that led to it

Audit the 189 records whose publisher contains “Quarterly Update”. All 189 lacked an original title and 13 supported dashboard claims. Check every record individually. Some may legitimately cite a quarterly report. Never replace all publishers with domain-derived names.

Inspect Library._records() in scripts/dashboard_library.py. In the reviewed code, an article linked by a periodic report can inherit the monitoring record's source as publisher and be classified through the daily news path. Preserve the reason the code left the original title blank. A summary written by an intermediary is not an original headline.

Model four linked objects using stable identifiers.

1. Original document, including verified publisher or author, exact title, type, canonical link, DOI, language, edition, dates and rights.
2. Discovery source, including intermediary publication, edition, page, section, original outbound link and evidence of the relationship.
3. Observation or claim, including measure, location, period, unit, calculation, locator and which document actually supports it.
4. Monitoring record, preserving the original text, event ID and recording date for audit and archive counts.

**Worked case.** Follow `rec-2026-q2-109` via `2026-Q2#109` in dashboard/data/curation/periodic-record-links.csv. That row points to page 52, Policy – Europe, of the Global CCS Institute CCS Quarterly Update Q2 2026 and a [European Commission agency announcement](https://cinea.ec.europa.eu/news-events/news/cef-energy-launches-eu600-million-call-energy-infrastructure-projects-2026-04-30_en).

| Field | Required treatment |
| --- | --- |
| Original publisher | Verify the European Climate, Infrastructure and Environment Executive Agency attribution on the original document |
| Title and date | Retrieve the exact original heading and verify 30 April 2026 against the publication itself |
| Type | Government or agency announcement if confirmed |
| Discovered through | Global CCS Institute, CCS Quarterly Update Q2 2026, p. 52 |
| Locator | Keep p. 52 attached to the quarterly report. Link the original announcement separately |
| Verification | Distinguish original reviewed, metadata verified only and secondary account only |

Where the original is unavailable, cite the secondary document actually consulted with its locator and say “Reported by the Global CCS Institute, citing [source if known]”. Keep an unverified original link clearly labelled. Never attach a secondary publisher to the original URL in a bibliographic export. If an original is independently verified, make it the primary citation and preserve the discovery chain. Verify common examples from GOV.UK, US EPA, JOGMEC, Gasworld and Carbon Herald. Audit periodic and regular records for the same defect.

Preserve version-specific IDs, page fragments and corrections. Merge duplicate identities only with evidence. Log old-to-new IDs and reconcile affected references. Two links to different pages of one PDF may be one document with two locators. Different editions on a reused landing page remain distinct. Do not double-count discoveries as events or grants.

### 1.3 Implement responsible, repeatable metadata enrichment

Start with cited documents, then government and regulatory material, operators, research and remaining archive items. Prioritise the cited CSIRO, INPEX, Singapore Economic Development Board and ministry records. Inspect dashboard/data/curation/evidence-documents.csv before adding another source of overrides.

- Use the original page heading, structured publication metadata, official catalogues, PDF title pages, publisher records and DOI metadata. Retain the original-language title. Put a translation in a separate labelled field. Never manufacture a title from a slug, an article summary or a search result.
- Store publication date, revision date, reference period, retrieval/access date, verification date and CO2CRC recording date independently. Preserve year-only precision. Do not turn a year into 1 January. Use “n.d.” where an item is genuinely undated and “Publication date not recorded” where it remains unknown. Never backfill access dates from the build date. Record actual successful retrievals prospectively.
- Keep field-level provenance and the evidence behind manual decisions. Prefer verified curated values over automated candidates. Stage conflicts for review. A successful HTTP request or metadata lookup does not imply that someone reviewed the substantive claim.
- Provide a dry-run diff and a resumable, rate-limited refresh with sensible timeouts, caching and redirects. Reject error pages, unrelated landing pages and invalid document types. Process only permitted public sources. Do not bypass restrictions. Preserve previous accepted records and document unresolved cases.
- Update the website, accessible text, copy citations, “Used in” links, CSV, BibTeX, RIS and print from the same evidence model. Keep bibliographic authors separate from publishers. Provide a non-public exception list with document ID, reason, affected claims and next action.

**Acceptance.** Reconcile all 189 reviewed cases and prioritise the 13 cited cases for substantive review. For each unresolved original, expose an honest secondary citation or withhold the unsupported claim. Report remaining gaps by reason. Do not meet a completeness target with placeholder facts. No unexplained change to the monitoring archive, original figures or dates.

## 2. Make evidence search match what readers mean

### 2.1 Use claim geography in addition to document coverage

In the reviewed edition “Gorgon” returned six documents. “Gorgon CCS” returned four. Applying Australia to “Gorgon” returned three. The missing results were Global Status of CCS 2026, the ACCU project register and Safeguard facility data.

Separate publisher country, document scope and claim geography. Map claim-level project IDs to verified country IDs, including cross-border projects. Treat publisher location as a separate attribute. In the country filter include documents whose verified scope or linked claims concern that country. A global document must have relevant evidence for the selected country. Avoid matching unrelated project and country references from different claims within the same large report.

Index verified names, project IDs, operators, aliases and common variants. Prefer strong exact matches, then reviewed aliases. Account for accents, punctuation, CO₂/CO2 and meaningful suffixes such as CCS. Avoid indiscriminate removal of search terms. Keep genuine differences in meaning. An Australian agency's register can support Gorgon without naming it in the document title.

### 2.2 Search every claim and present matching evidence first

In scripts/dashboard_library.py inspect document_row(). Remove the first-twelve-claims limit from the search index. Also inspect the first-four-uses-per-anchor presentation limit. All valid matches must remain reachable even when grouped. Use compact indexed references and progressive rendering to keep the offline file responsive. Do not expose private maintenance notes.

For the Global CCS Institute report the current “Used in 86 places” opens a large list beginning with unrelated overview links. With a Gorgon search, show the relevant linked claims first, for example:

> **Relevant to your search**
>
> - Gorgon CCS — injection and operating profile
> - Australia — operating commercial CCS facilities
> - Australia — country profile
>
> View all 86 references

Only show true matches. Derive counts from actual links. Where a report supports design capacity only, label the specific measure instead of implying it verifies annual injection. Link to the exact supporting row or field, open enclosing details, and preserve the query, filters, page, focus and return position.

**Tests.** Confirm both Gorgon queries surface every relevant source with and without Australia selected, including the three previously lost results. Test the [Chevron 2026 report, printed p. 83, PDF p. 89](https://australia.chevron.com/-/media/australia/our-businesses/documents/gorgon-and-jansz-feed-gas-pipeline-environmental-performance-report-2026.pdf#page=89) and return to search. Test a phrase found only in claim 13, one in the final claim, Moomba (previously 10 results), Northern Lights (13), a DOI, a cross-border project, an unrelated country and a no-result query. Assert expected document identities, not just counts. All filtered exports must contain the same document set across pagination. Verify reporting totals are unaffected.

## 3. Strengthen scientific interpretation and add a reproducible comparison

### 3.1 Correct the interpretation of incomplete storage reporting

Remove “That is not a fall in activity” from scripts/dashboard_charts.py and equivalent narrative, accessible descriptions, summaries and print. A smaller published total does not establish the direction of actual activity when the reporting population changes.

Use this pattern for the reviewed edition:

> The register currently records 36.2 million tonnes from 29 entries for 2025, compared with 43.6 million tonnes from 49 entries for 2024. Reporting for 2025 remains incomplete, so the apparent decline cannot yet be interpreted as a change in actual storage activity.

Keep reporting counts aligned with the storage chart and clearly mark provisional years. At higher precision the two totals are 43.58 and 36.17 Mt. The reported total was about 17% lower and the number of reporting entries about 41% lower. Neither percentage measures the change in actual global storage. Distinguish blank values from genuine reported zero, partial operations and projects outside the reporting population.

### 3.2 Add “What changed at projects reporting in both years?”

Use the [London Register, 2026 edition](https://doi.org/10.5281/zenodo.23400216), dashboard/data/baselines/london-register/annual-storage.csv and projects.csv. Join by source_project_id within one source vintage. Keep the calculation in the model. Use a reviewed crosswalk across editions and preserve restated observations. Never match by display name alone.

**Reconciliation fixture.** The following values were recalculated from the local 2026 edition using nonblank actual_stored_mt for each year. These are intermediate checks, not an approved like-for-like estimate.

| Reporting population | 2024 count | 2024 Mt | 2025 count | 2025 Mt |
| --- | ---: | ---: | ---: | ---: |
| All entries with an annual value | 49 | 43.583408880 | 29 | 36.165611531 |
| Same entry IDs in both years | 23 | 24.961307480 | 23 | 35.716320531 |
| Project IDs in both years after removing one company aggregate | 22 | 21.388666880 | 22 | 28.716320531 |
| Fully comparable projects | Calculate | Calculate | Calculate | Calculate |

1. Verify one observation per ID, year, vintage and measure. Report duplicates or overlapping boundaries. Reconcile 23 shared IDs, 26 with a value only in 2024 and six only in 2025. Do not call missing reporters closures or new reporters newly commissioned facilities.
2. Exclude the ExxonMobil company aggregate from a project comparison. Check for double-counting, boundary changes, inconsistent units, gross injection versus net retention, recycled CO₂, accounting changes, annual versus cumulative measures, calendar versus financial years and partial operations. Verify actual coverage. A nonblank number alone cannot establish comparability. Moomba began injection in September 2024, so its first year is particularly important. Never scale it up to a full year.
3. Document the eligibility decision for each project and year with source, reason and period. Require evidence of consistent scope, units, measurement definition and full comparable operating periods for the strict comparison. Keep unknown cases separate. Where evidence is insufficient, show the reporting overlap and explain why a defensible comparison is unavailable.
4. For the same eligible set in each year, sum unrounded quantities separately. Calculate percentage change as 100 × (later total − earlier total) / earlier total. Do not average project growth rates. Suppress percentages for a zero or missing baseline. Report eligible count, exclusions, both totals, absolute difference, percentage change when meaningful and coverage of each year's reported total. Show dedicated, associated and enhanced oil recovery separately when supported. Do not combine incompatible measures.
5. Inspect whether one project dominates the result, including the Petrobras Santos Basin entry. Provide a contribution breakdown or sensitivity calculation where it changes interpretation. Explain selection bias. This cohort cannot establish a worldwide trend.
6. Present a concise comparison next to the existing chart, with “All reporting entries” and “Comparable projects” clearly separated. Add an accessible table, eligibility notes, source links, reproducible calculation and permitted CSV with inclusion flags. Keep full precision in exports and round only for display. Recalculate when the register changes.

Test this fixture, a partial first year, a corrected source vintage, empty and zero values, aggregation overlap, changed accounting, a zero baseline and an empty eligible set. Never hard-code an eligible-project count.

### 3.3 Describe deployment changes more precisely

Replace “More facilities are opening” with “The number of facilities classified as operating has increased.” A net change in reported counts may reflect commissioning, closures, revised classifications or newly recorded sites. Distinguish net increases from physical openings. Avoid attributing causes unless the evidence identifies them.

Replace “facility numbers grew 2.3 times” with:

> Between 2024 and 2026, the reported number of operating CCS facilities more than doubled, rising from 50 to 113. Over the same period, annual design capture capacity increased by 33%, from 51 to 68 million tonnes.

The count increased by 126%. Make clear that the 2024 values in this series were restated in the 2025 report. Label the three observations and intervals, retain the actual observation dates and cite the precise edition and locator. Include this comparison in Section 3.

| Indicator | 2024–25 | 2025–26 |
| --- | ---: | ---: |
| Net change in reported operating facilities | +27 | +36 |
| Growth in reported facility count | 54% | 47% |
| Net change in operating design capture capacity | +13 Mt/year | +4 Mt/year |
| Growth in operating design capture capacity | 25.5% | 6.3% |

These examples use the displayed source inputs 50, 77 and 113 facilities and 51, 64 and 68 Mt/year. Use source precision and a documented rounding rule. In particular, 6.25% rounds to 6.3% at one decimal using decimal half-up and to 6% at whole precision. Keep precision consistent within each series.

> The reported number of operating facilities continued to increase between 2025 and 2026, while the annual addition to capture capacity slowed from 13 to 4 million tonnes per year. Three annual observations are insufficient to determine whether this represents a sustained trend.

For the heading “Is CCS deployment accelerating?” give the descriptive answer above. Distinguish a larger absolute increase in facility count from a smaller percentage increase. Do not infer acceleration from three counts or treat unequal periods as years.

Maintain separate, traceable series for “As originally published” and “Restated on a consistent basis”. Preserve original observations, restatement source, change in definition and reason. Offer both only where evidence supports both. Show gaps or a break in series where definitions differ. Do not infer missing older observations. Search for original reports through the [Global CCS Institute collection](https://www.globalccsinstitute.com/resources/global-status-report/) during source refresh. Record unavailable editions and unresolved comparability.

## 4. Make the executive overview consistent across formats

### 4.1 Centralise the measures

Start with key_figures(c) and print_brief(c) in scripts/reliability_dashboard.py. Sections 3 and 5 already use improved descriptions while the opening indicators and printed brief retain older wording. Define each measure once with its value, unit, period, population, status, short and long labels, essential qualifications, links and calculation. Reuse it in the overview, detailed sections, applicable map views, source citations, exports and both report formats. Preserve country-specific scope and mapped subsets.

**Government funding**

> **A$29.4 billion**  
> Published CCS-specific programme limits  
> Three of the nine government programmes monitored disclose separately identifiable funding limits. These are multi-year ceilings. Actual payments are reported separately where available.

Lead with the value. Retain “3 of 9” as coverage. Cite the underlying programmes, inclusion rules, currency basis, conversion date and calculation directly in print. Keep ceilings, commitments, awards, payments and private investment separate.

**Recorded CO₂ volumes**

> **421.7 million tonnes**  
> Cumulative CO₂ volumes recorded by the London Register, 1996–2025  
> Approximately 82% is associated with enhanced oil recovery. Some reported volumes may include recycled CO₂. Reporting for 2025 remains incomplete.

Ensure this cannot be mistaken for verified permanent net retention or avoided emissions. Keep the scope and incomplete year visible wherever a figure can be quoted on its own.

### 4.2 Replace the introductory single-number line with four linked indicators

Use this order: compact masthead and navigation, global indicators, This week in CCS, The bigger picture, CO2CRC assessment, detailed sections. Retain the existing CO2CRC colours, typography and restrained styling. Remove duplicated full-size indicators further down. Keep the funding measure prominent in the overview without overloading the four-item strip.

| Operating facilities | Operating design capture capacity | Capture capacity under construction | Cumulative volumes recorded by the London Register |
| --- | --- | --- | --- |
| **113** | **68 Mt/year** | **56 Mt/year** | **421.7 Mt** |
| July 2026 | July 2026 | July 2026 | 1996–2025, incomplete |

Use four columns on desktop and two by two on phones. Define Mt and Mt/year within easy reach. Keep a shared visible source and qualification line where appropriate. Link each to the correct chart, including source date, and retain accessible manual and clipboard citations. Prevent the figures from pushing all weekly intelligence off the first screen. Verify at 1280 × 720 and 375 × 820. Preserve the roughly 140 px desktop masthead and the compact mobile title.

### 4.3 Australian operating profiles

Preserve the two profiles. Display Gorgon as “1.46 Mt CO₂e” and Moomba as “Approximately 1.3 Mt CO₂e” for FY2025–26 where the reported approximation supports that precision. Avoid “Approximately 1.30”. Keep unrounded source values, units, date ranges, separate capture and injection measures, and explicit qualifications. Never equate a reservoir injection share with capacity utilisation.

Suggested conclusion under the profiles:

> **What explains the difference?**  
> Gorgon and Moomba illustrate two constraints on CCS performance. At Gorgon, reservoir pressure management limits injection. At Moomba, flooding affected the availability of CO₂ from gas processing. Both factors influence how much CO₂ can be injected in a given year.

Attribute these explanations to verified operator disclosures and include reporting dates. Do not imply that either factor fully explains the difference between facilities. Cite Chevron's environmental report, Beach Energy's 2026 annual report p. 23 for the annual Moomba figure, and the [Santos third-quarter report](https://www.santos.com/wp-content/uploads/2026/10/2026-Santos-Third-Quarter-Report.pdf#page=14) for its own claims. Confirm each locator separately.

## 5. Improve weekly intelligence and the reading experience

### 5.1 Make every “Why it matters” specific

Review scripts/dashboard_opening.py, dashboard/data/curation/weekly-developments.csv, edition-briefs.csv and assessment-points.csv. Apply the same evidence standard to curated and automatically selected stories. Preserve the seven calendar days ending on the edition date in the publication timezone, the separate monitoring check and the comparison since the previous board snapshot. The reviewed week was 24–30 December 2026. The board comparison ran for 67 days after 24 October. Neither is the 14-day monitoring check.

For each story identify what changed, who is affected, the event and publication dates, the direct source, its status and the operational, financial or scientific consequence. Separate CO2CRC analysis from sourced facts. Distinguish proposals, consultations, awards, enacted requirements, construction and measured outcomes. Do not imply a legal obligation from a draft or infer Australian equivalence without cited Australian evidence. Label late coverage of an earlier event. Avoid repeated generic commentary about the event category.

**Japan.** The existing “They can be compared with the closure rules for offshore storage in Australia” leaves the analysis to the reader. Verify the [Japanese ministry announcement and linked guidelines](https://www.env.go.jp/press/press_05995.html), including pp. 58–66, original terminology and exceptions. Use a supported implication such as:

> The monitoring period affects how long operators must fund surveillance and retain responsibility following injection. This has implications for project closure costs and long-term financial provisioning.

Distinguish eligibility to apply for closure, formal approval and transfer of liability. Do not suggest they occur automatically after ten years. If adding an Australian comparison, cite the relevant legislation or regulator, jurisdiction and effective date for both countries. Otherwise omit the comparison.

**China.** Check the [ministry consultation notice](https://www.mee.gov.cn/xxgk2018/xxgk/xxgk06/202612/t20261228_1192240.html). Suggested headline:

> China consults on carbon credits for CO₂ mineralisation in industrial waste

Explain that the draft concerns binding CO₂ in solid materials such as steel slag or fly ash. Distinguish this from conventional geological storage. Show the closing date only when verified, and update the tense for later editions without assuming adoption.

Select up to three significant distinct developments. Two strong items are sufficient. Test a week with three major events, a week with only two eligible stories, duplicate articles, incomplete curated coverage, late reporting, a quiet monitored week, interrupted collection and a week without separately reviewed rows. A partial list of curated items should not silently suppress an important eligible development. Preserve any deliberate editorial exclusions. If evidence is insufficient, omit or qualify the item. Explain selection and coverage in the appropriate reader or maintainer note.

### 5.2 Mobile and accessibility

- Keep the edition date together. Use “30 Dec 2026” on its own line if needed. Retain full dates in citations and print.
- Replace the default wide “Current Innovation Fund projects” table with a labelled mobile summary, followed by optional details and a full accessible table. Keep the first column visible where horizontal scrolling is genuinely necessary. Verify layout at 320 px and 375 px.
- Inspect the initial matchMedia check and saved size in scripts/dashboard_design.py. Listen for breakpoint changes. Default to 10 results on narrow screens and 25 on desktop when no explicit choice exists. Track whether a size was manually selected, independently of restored filters. Respect manual choices. Preserve the first visible record, valid page, keyboard focus, filters, sort and return location. Do not lose the search or change the exported set on rotation.
- Test fresh phone load, desktop-to-phone-to-desktop resizing, tablet rotation, returning from a citation, page greater than one, zero results, cleared filters, manual page size and restored session. Recheck the 375 px discrepancy observed in review: about 40,368 px after resizing versus 33,660 px on a fresh load. Compare identical filter, disclosure and pagination states before attributing changes to layout.
- Maintain readable contrast, visible focus, descriptive labels, keyboard-accessible menus, touch targets, screen-reader announcements, reduced motion, direct chart labels and HTML alternatives. Check the library’s compact “Cite” and “Used in” controls. Avoid excessive spacing and page-level overflow. Measure visible tables separately from those hidden in closed disclosures.

## 6. Provide three separate print choices

The last handover reported a two-page executive brief and a full print increasing from 41 to 99 pages. Preserve the short option and add a useful middle choice. Reuse source data and chart components. Do not maintain three independent versions of the facts.

| Print choice | Target | Required content |
| --- | --- | --- |
| Executive brief | 2 A4 pages | Weekly intelligence, compact figures, lead comparison, CO2CRC assessment, selected board developments, material qualifications and numbered sources |
| Analytical report | 10–15 A4 pages | Principal findings, deployment and storage charts, reporting counts, Australian projects, government support, selected country and technology analysis, key policy issues, methods and source references |
| Full technical appendix | As required | Supporting tables, comparison eligibility, detailed calculations, revisions, references and complete evidence where appropriate |

- Make the choices clear at the masthead. Keep the executive action easy to reach. Make the default ordinary print behaviour predictable and document it. Avoid unintentionally printing the exhaustive appendix when a reader expects a short report.
- In the executive brief, separate “This week in CCS · 24–30 December 2026” from “Since the previous board edition · 25 October–30 December 2026”. Use the two corrected KPIs. Add direct, numbered references for the Gorgon and Moomba statements and the funding calculation. A direction to look in an online section alone is insufficient for a standalone PDF.
- The analytical report should omit exhaustive archive rows, search controls and long raw tables. Include chart legends, dates, scope, source locators, limitations and actionable links. Keep a usable static alternative to the interactive map. The full appendix must not truncate information to the current archive page or silently inherit search filters.
- Check real A4 PDF output for every mode. Inspect page breaks, heading orphans, clipped labels, multi-line URLs, Asian-language glyphs, page numbers, reference numbering, qualifications, contrast and greyscale. Preserve legible type. Do not hit page targets through microscopic text. Restore the prior screen state, scroll, selections, focus and disclosure state after printing or cancellation. Test successive choices.

## 7. Future-proof the weekly build

Audit scripts/dashboard_charts.py, especially deployment_history(), where source labels in the reviewed build are zipped to fixed years 2025 and 2026. Inspect scripts/dashboard_opening.py, the model, citations, map, print and tests for comparable assumptions. Fixed historical facts and test fixtures may retain dates. Rolling comparisons must derive labels and commentary from the accepted records.

- Use dashboard/data/curation/gccsi-history.csv and source metadata. Carry observation date, publication year, report edition, source ID, revision and locator for each value. A 2024 observation restated in the 2025 edition must identify both. Several years may share one source. Do not zip a hard-coded list of years to deduplicated URLs.
- Derive comparison periods, observation counts, compatible years, stage labels, units, coverage, partial-year warnings, reporting counts and sources from the selected records. Handle flat, positive, negative, missing and zero values. Avoid phrases such as “grew by −5%”. Distinguish a change to the underlying measure from a change in population, definition or source.
- Simulate an isolated synthetic 2027 release, for example 120 operating facilities and 65 Mt/year versus 113 and 68 in 2026. With comparable scope the count rises by seven (about 6.2%) and capacity falls by three Mt/year (about 4.4%). Verify independent directions, signed charts, valid axes and dynamic year labels in the opening, Section 3, profile data where applicable, copy citations, downloadable tables, printed summaries and accessible text. Never introduce these synthetic values into the accepted data.
- Test a year rollover without a new source, a delayed release, a revised earlier year, a different stage definition, an older missing report, a fully reported latest storage year, one comparable observation, equal observations and a percentage with a zero baseline. A calendar change alone must not promote an emissions projection, change an observation date or turn a provisional year into a complete year.
- Reuse the weekly audit path. Add actionable checks for unsupported publisher attribution, broken document links, missing claim geography, mismatched chart and citation periods, unsupported interpretation of incomplete data and differences between KPI displays. Distinguish a blocking error in a claim from a warning about a legitimate undated document. Retain unrelated sections when one source fails.

## 8. Acceptance, evidence and handover

Use the documented local project environment. Inspect .github/workflows/weekly-audit.yml, which specifies Python 3.12, and reproduce its dependency and build sequence locally in isolation without executing mailing, publishing or deployment steps. Run the focused tests and full suite with the normal local interpreter and with Python 3.12 where available. Report the versions and outcomes separately. The prior handover reported 488 passing tests and the review reran 68 focused tests. Do not hard-code those totals or weaken tests to preserve them.

Suggested starting commands from the repository root, after checking the active environment and fixture paths:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_library_and_explorer.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/
```

Extend relevant tests in tests/test_library_and_explorer.py, test_dashboard_editorial.py, test_dashboard_followup.py, test_evidence.py, test_sources.py and test_weekly_audit.py. Add browser checks for behaviours that static HTML tests cannot establish.

1. Repeat the offline build using identical inputs. Explain any nondeterministic differences. Check the output directly from disk as well as in a local preview. Confirm no external requests during ordinary rendering, unexpected console errors, broken fragments or duplicate IDs.
2. Compare Chromium, Safari and Firefox where available. Prioritise Safari for offline use. Distinguish emulated viewports, WebKit automation and actual Safari. Test physical phone and tablet layouts where available, keyboard-only use and a screen reader such as VoiceOver. Check 1440 × 900, 1280 × 720, 768 px, 375 × 820, 320 px and 200% zoom.
3. Verify the evidence path from search to claim, precise source and back. Test empty and multi-page searches, citation copying, blocked clipboard fallback and file exports with non-ASCII titles, corporate authors, undated entries, DOI and missing metadata. Parse RIS and BibTeX independently. Where available, test actual imports into Zotero, EndNote or Mendeley using a disposable collection or isolated test library, without changing the user's live library. Do not equate parser success with a verified application import.
4. Produce before/after screenshots of the opening, charts, Australia, Innovation Fund, country explorer and Gorgon search. Save all three print samples and inspect them. Keep review artefacts under a new dated subdirectory of docs/ without overwriting the previous handover.
5. Update dashboard/README.md, EDITORIAL_STYLE_GUIDE.md, METHODOLOGY_APPENDIX.md, data/SOURCE_INVENTORY.md and data/curation/NOTES.md under dashboard/ as relevant. Document enrichment, curation precedence, secondary citations, eligibility logic, source revisions, chart fallbacks, weekly selection, printing and test commands. Record material corrections through the existing revisions process.
6. Return the path to the regenerated HTML, changed files, test commands and outcomes, before/after counts, evidence reconciliation, matched-project inclusion and exclusion table, actual publication changes, screen and PDF artefact paths, unresolved source gaps and checks that could not be run. Distinguish completed, tested, partially verified and blocked work. State any remaining reason to withhold a particular claim from public citation. Leave the publication local for review.
