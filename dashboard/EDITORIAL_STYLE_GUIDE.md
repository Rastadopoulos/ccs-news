# Editorial style guide: Global Carbon Capture and Storage Monitor

This guide applies to every change to the published dashboard. The rules are built into
`scripts/dashboard_editorial.py` and checked by `tests/test_dashboard_editorial.py`. If this guide and the code
disagree, fix one of them; do not leave both.

**The standard.** Every number should tell the reader what it measures, why it matters, where it came from
and what can reasonably be concluded from it.

**The reader** is intelligent but may not know CCS terms or CO2CRC's systems: a member, director, policymaker,
journalist, researcher or community representative. They may see one table or screenshot without the rest of the page.

## 1. Language

- Use Australian English and sentence case. Keep official names as published.
- Write short, direct sentences of about 15 to 25 words. Prefer the active voice.
- Use absolute dates. Do not write "today", "recently", "last week" or "this year".
- Avoid promotion, slogans, exclamation marks, rhetorical openers, stacked parentheses and em dashes.
- Do not call a technology cheaper, safer or better without evidence and a named comparator.
- Keep original article titles in the source archive, even when they break these rules. Rewrite them elsewhere.

## 2. Internal terms stay internal

Readers never see field names, file names or terms from the data model. The full list is `PROHIBITED` in the module.

| Internal | Published |
|---|---|
| canonical entity | project, facility or initiative |
| corpus, facts file | source records |
| drawdown | awarded, contracted or paid, whichever the source supports |
| pot, ring-fenced | fund, allocation or dedicated CCS funding |
| unmatched, association unconfirmed | No register link, Outside the selected register or General item |
| daily_news / periodic_report | Regular news monitoring / Periodic industry report |
| unmapped | Not classified, or General item |
| nameplate | design capacity |
| collection impaired | monitoring was incomplete on (dates), affecting (sources) |
| newsflow | number of source records |
| status-weighted value | never published |
| overlay, companion baseline, additive | say what the figure covers and whether it can be added |

Define an abbreviation at first use, and in `GLOSSARY`. Use `term()` to link a word to its definition.

## 3. Numbers

- Use the module's functions (`money`, `tonnes`, `mt`, `percent`, `growth`). They format; they never change stored values.
- Money: "A$29.5 billion", "A$390 million", "A$10.2 million". Drop decimals that say nothing. Name other currencies and give the exchange basis.
- Round once, half up, from the source value. Use one decimal for tonnes and more where a small value would otherwise disappear.
- Exports keep the recorded precision.
- Quantities: "68 million tonnes per year" in text, "68 Mt/year" in tables. Keep CO₂ and CO₂e separate.
- **Blank means unknown.** Show "No published figure" or "Data unavailable". Show 0 only when a source supports zero.
- A percentage needs the same scope, unit and period above and below the line.

These pairs must never be merged, compared as equals or substituted for each other:

- design capacity and actual performance
- capture, transport, injection and utilisation capacity
- one project's figure and a national or world total
- programme limits, awards, payments and private investment
- project cost and a supplier contract inside that project
- a policy target and the capacity of real projects
- media tone and project progress

## 4. What each indicator must show

Definition, unit, geographical and project scope, reporting date, source with a link, and the main limitation. A total from
incomplete records says so: "from 22 projects", "3 of 9 programmes". Do not write "at least" unless every amount in the total is
a signed award or a payment.

### Funding

`scripts/_funding.py` holds the rules. The page, the map, the table and the download all use them.

- Add a limit only when it is published, its CCS share is published and it sits in no other programme. Everything else is
  listed with a reason: also covers other technologies, included in another programme, estimate, not approved, no overall limit.
- If part of a programme overlaps another, give it a parent and do not add it.
- Selections, awards, contracts and payments are different stages. List them. Do not add them together.
- A contract ceiling is not a payment. A budget estimate or CO2CRC's own estimate is never a limit.

### Operator performance

- Use the newest reporting period published by the edition date. Reading an older report again does not make it newer.
- Give the period, the unit, and whether the volume is gross or a company share. Mark a partial year and never scale it up.
- A share needs the same period and unit above and below the line. CO₂ injected as a share of CO₂ available is not use of design capacity.

## 5. Sources

- Prefer, in order: official statistics and law; regulators; peer-reviewed research; company disclosures;
  established industry reports; news media. Say when a claim rests on a company or a press report alone.
- Do not guess a web address. If there is no public link, name the source without one.
- Call a link "Read original source" only when it opens the item. A list of reports is the "Publisher's publications index".
- Never use the end of a quarter, or the day CO2CRC recorded something, as a publication date. Write "Publication date not recorded".
- Each figure has two citations: this publication, and every source behind the figure.
- Name the body that published a document. A report that mentions an article is not its publisher. Where the article could not be read, cite the report and mark the article's address as not read.
- Name a client, partner or site only when the source names it. A project in the same basin is not enough.
- Read edition names and dates from the metadata. Label every figure taken from an older edition.
- Do not combine datasets with different definitions. Show them side by side and explain the difference.

## 6. Fact and interpretation

- Facts, company claims and CO2CRC analysis are labelled separately. Analysis appears as "CO2CRC analysis".
- State only the consequence the evidence supports. Leave "Why it matters" blank rather than fill it with a general remark. The build adds no comment of its own to an unreviewed record.
- A plan is not a decision, a final investment decision is not construction, and a passed date is not a completed milestone.
- Say whose statement it is. A source's claim is written “The operator reports…” or “A trade article describes…”. A conclusion of CO2CRC is labelled as its analysis or calculation. A link to a source does not turn a CO2CRC reading into the source's statement.
- Two countries do not show a worldwide trend, and one criticised project does not show opposition to CCS.
- Report model scores as the source defines them. An R² of 0.94 is not 94% accuracy.
- An article count measures what was published and monitored. It does not measure industry activity or public opinion.

### Statements that need confirmation

`dashboard/data/curation/claim-reviews.csv` gives one state to each reviewed statement.

| State | What the page may say |
|---|---|
| Directly supported | The statement, with its source |
| Calculated | The result, with the inputs, population and formula |
| Reported through another source | Only as a statement of that source, never in a total, a ranking or the opening |
| Unavailable | That the source could not be read |
| Conflicting | Nothing, until the conflict is resolved |

- A page that was found, or whose title and date were read, does not support an amount. Somebody must have read the passage.
- An amount that is not confirmed is withheld from every total, map, table and export. A warning elsewhere on the page does not excuse it.
- “Approved”, “selected”, “awarded”, “contracted” and “paid” are different stages. Use the one that the source gives.
- Give the scope of a funding round. A round for several technologies is not CCS funding.

## 7. Coverage notes

`coverage_note()` chooses between four cases: complete; interrupted by a public holiday; incomplete because a source failed;
or both. State the dates and the sources affected. An interruption is never evidence that nothing happened.

## 8. Weekly publication

The weekly build runs without a person or a language model, so wording is either fixed, calculated from the data, or
written in advance in `dashboard/data/curation/` with a source, a review date and an expiry date.

0. Follow `docs/routine-prompts/weekly-dashboard-review.md`, whether a person or an AI assistant prepares the rows.
1. Write or renew rows in `edition-briefs.csv`, `technology-briefs.csv`, `assessment-points.csv` and `policy-milestones.csv` as events occur.
   Add public wording for short lists in `reader-headlines.csv`. An original title is never used outside the source library.
2. Without a valid row, a card shows the recorded summary and says that it had no separate review. It gives no opinion.
3. Read the `! editorial review` and `! publication check` lines the build prints. A `PUBLICATION ERROR` stops the build until the claim is corrected. They list expired text, passed dates and unusual reporting periods.
4. Record corrections to earlier editions in `revisions.csv`, and data caveats in `NOTES.md`. Give `event_ids` when an archived title
   is now misleading, so that the archive links to the correction.
5. Review a new record's place in `record-geography.csv`: the project site, or the responsible country for policy. A headline,
   a shareholder or a head office is not enough. Leave uncertain cases as `unresolved`.
6. Tag new media records in `media-review.csv`. Untagged records are counted as "Subject not established".

**Always use the latest available data, without exception** (standing instruction, 30 December 2026).

- Import a new edition of any source as soon as it is known. Read editions, dates and figures from the source's metadata, never type them into page text.
- When the latest report leaves something out, look for a newer source that publishes it before keeping an older edition.
- If nothing newer exists, keep the older figure, show its year beside it, and record in `NOTES.md` when you last checked.
- When a source's last year is incomplete, say so, and use the latest complete year for annual comparisons.
- Record every changed figure in `revisions.csv`.
- Exchange rates are refreshed each Friday by a workflow. Never type them in. The page explains their effect on the funding total, so they need no entry in `revisions.csv`.

Each quarter, review `australia-projects.csv`, `facility-performance.csv` and `carbon-prices.csv` (see `docs/reliability-operations.md`).

### Periods and dates

- **This week** is the seven days ending on the edition date. **Key developments** cover the time since the previous archived board briefing. Name the dates. Do not write "this reporting period".
- An event belongs to the week by its own date. A report recorded this week about an earlier event is mentioned as a late report.
- Four dates are kept apart: the event, the publication, the day CO2CRC recorded it and the period the data describe. Write "Announced 14 December · Recorded by CO2CRC 17 December". Write "Reported" when only the article's date is known. Never work out an event date from the day it was recorded.
- "Quiet week" needs complete monitoring. When a source failed, say that monitoring was incomplete.
- Write one to three reviewed items for the week in `weekly-developments.csv`. Fewer than three is acceptable.
- Reviewed items come first. Other eligible events of the week fill the places that are left, up to three. To leave one out, add a row with `decision` set to `exclude` and a reason.

## 9. Map and country explorer

- Name the measure, period and source in every legend. "Darker shading indicates…" states what increases.
- Give zero, unpublished, no programme or not covered, and not applicable different patterns and different words. The legend is written for the selected measure.
- Say why country amounts add up to less than the worldwide figure.
- The data inside the page is public too. Only fields named in `PUBLIC_COUNTRY` and `PUBLIC_PROGRAMME` may be written to it.
- Storage figures and dots come only from the current London Register. Say how many entries have a dot.
- Colour is never the only signal. Values are also available in the country card and the selector.

- The map, the ranking and the country profile share one indicator and one country. They read the same data.
- Rank only quantities. Equal values share a rank, and countries without a value are listed apart. Categories are grouped.
- A cross-border project appears in the profile of every country named by the source, marked as shared. It is never divided or added to a total.
- Where nothing comparable exists, write "No comparable figure available." and the reason. Never show zero.
- List every carbon price that applies in a country. Never average or add them. Say that a price is not the income of a CCS project.

## 10. Layout and access

Keep the 11 sections, their anchors and the visual identity. Every table has column headings, and controls work from a keyboard.
The page must work offline from one file, with no outside scripts, fonts or images, and on a 320-pixel screen.
All styles, colours and the page script are in `scripts/dashboard_design.py`. Change them there and nowhere else.

### Colour and type

| Name | Value | Use |
|---|---|---|
| Blue | `#00629B` | Links, key numbers, first series, rules above sections |
| Burgundy | `#A81D38` | The one accent: the lead label and the keyboard focus |
| Teal | `#0095A5` | Second series |
| Coral | `#F3776C` | Occasional third category, always with a visible label |
| Slate | `#44546A` | Secondary text |
| Grey, pale grey | `#97989A`, `#F2F2F2` | Rules and quiet backgrounds |
| Ink | `#172632` | Text |

- Body text is 17px and supporting text is never below 14px. Lines of text stay under 75 characters.
- Use rules and space to group content. Do not use shadows, gradients, icons, gauges or cards inside cards. Stripes and dots are reserved for partial and missing data.
- The logo is `dashboard/assets/co2crc-logo.svg`, unmodified.

### The opening

- The order is fixed: one sentence on what the Monitor is, four linked figures, the week, what the evidence tells us, funding limits and the edition's coverage.
- Each of the four figures states its period and its scope in the box. Definitions and sources follow in one disclosure.
- Every place that shows a headline figure takes it from `measures()` in `scripts/reliability_dashboard.py`. Never write one of these values or labels anywhere else.
- The lead story is the first finding. It normally compares two successive GCCSI reports, and its heading and percentages are worked out from the unrounded figures. It is left out when the earlier figure is zero or missing.
- To lead with a development of the week, give an assessment point `order` 0. It leads only while its event is in the reporting period, and it has no chart.
- A finding in the lead is not repeated in the assessment or in section 2.
- Section 2 opens with at most three reviewed developments. The others are one click away.
- Each section opens with a question and a short answer. Detail follows in labelled disclosures, such as "All 16 projects: design rates, quantities, limits and sources". Never label one "More".
- A caution, a correction or a missing source that changes the meaning of a headline stays outside the disclosure.
- The full title is used in the page title, citations, print and exports. "Global CCS Monitor" is only the short form in the phone header.

### Charts

- The title gives the finding, in one sentence that the values support. The line below gives the measure, the population, the period and the unit. Values are written beside the marks.
- Below the chart, in this order: what the values show, the limitation that matters most, the source. Aim for no more than 45 words before the source.
- A caption that names a direction, a number or a period is worked out from the rows. When the data no longer support the finding, the neutral title is used.
- A chart must be understood on its own. Its download contains the finding, unit, period, population, limitation, source and edition.
- Show the reason for choosing a project beside its chart. A selected project is an example and not a sample of the industry.
- Bars start at zero and share one scale. Never use two axes, and never fill a gap with an estimate.
- A period without a figure keeps its place and is labelled. A partial year is striped and is never scaled up.
- Draw a design rate beside actual figures only when measure, unit and period match.
- Every chart has a table with the same values, a download and a citation, all from the same rows.
- Join points over time only when the series has one definition. Reports that use other stages are described in words.
- State the denominator beside every share, and calculate it from unrounded figures.
- Operating capacity as a share of the pipeline is not a completion rate. Recorded storage is not proof of permanent storage.

### Citations and method notes

- Each figure has one “Cite” control with both citations inside. Its accessible name says what is cited.
- The library shows documents. The developments archive shows recorded events. Give each its own count.
- A blank title or date is stated as not recorded, on the page and in every export.
- Put secondary explanation under “How this is measured”. A qualification that changes the meaning stays visible.

- Describe a fall as a fall. Take the wording from `moved()` and `multiple()`, which never give “increased by −4%”.
- Injected, stored and captured CO₂ are different measures. Never add or join them, even at one project.
- For a small group, state what happens without the largest member. Never do this to justify a sum of unlike amounts.
- Two totals from different sets of projects show a change in reporting. Compare only projects with the same measure, unit and full years, and say how small that group is.

### Print

| Form | How to print it | Contents |
|---|---|---|
| Executive brief | “Print brief” | Two A4 pages at most: the week, the change since last year, key figures, developments since the board edition, assessment, cautions and numbered sources |
| Analytical report | “Other formats”, or the browser's own print command | Main text, charts and main tables, with a country table in place of the map, and numbered references |
| Technical appendix | “Other formats” | Every table and the whole source library, whatever search is on the screen |

All three use the same functions as the page, so the values cannot differ. The page returns to its earlier state after printing.

### Length of the source library

The library shows 25 documents a page, or 10 at 48rem and narrower. The length follows the width of the screen until the reader chooses one. The first record stays in view when it changes.

### Evidence from the data sources

- A share of design rate needs the same measure, unit and full year on both sides. Otherwise give the reason. Never cap it at 100%.
- Capacity compared with emissions illustrates scale. Never write that emissions were captured, avoided or eliminated.
- A sector comparison needs a `match` row in `sector-mapping.csv`. Show the comparisons that were rejected.
- Name the evidence type of each paper. An R² value is agreement with another set of results, not accuracy.
- Never subtract expected permits from applications, or an obligation from an outlay, to create a shortfall.

## 11. Before publishing

- Could a journalist quote the number accurately from the table alone?
- Are its scope, period, unit and source visible?
- Could it be mistaken for a different measure?
- Does the wording claim more than the evidence supports?
- Would a non-executive director understand what it means?
- Crop each main chart with its caption. Can a stranger name the subject, period, unit, population, finding, limitation and source?
- Has a person at CO2CRC read the reviewed rows? A review date written by an AI assistant is not an approval.
