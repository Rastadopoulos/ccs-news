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
- Read edition names and dates from the metadata. Label every figure taken from an older edition.
- Do not combine datasets with different definitions. Show them side by side and explain the difference.

## 6. Fact and interpretation

- Facts, company claims and CO2CRC analysis are labelled separately. Analysis appears as "CO2CRC analysis".
- State only the consequence the evidence supports. Leave "Why it matters" blank rather than fill it with a general remark.
- A plan is not a decision, a final investment decision is not construction, and a passed date is not a completed milestone.
- Two countries do not show a worldwide trend, and one criticised project does not show opposition to CCS.
- Report model scores as the source defines them. An R² of 0.94 is not 94% accuracy.
- An article count measures what was published and monitored. It does not measure industry activity or public opinion.

## 7. Coverage notes

`coverage_note()` chooses between four cases: complete; interrupted by a public holiday; incomplete because a source failed;
or both. State the dates and the sources affected. An interruption is never evidence that nothing happened.

## 8. Weekly publication

The weekly build runs without a person or a language model, so wording is either fixed, calculated from the data, or
written in advance in `dashboard/data/curation/` with a source, a review date and an expiry date.

1. Write or renew rows in `edition-briefs.csv`, `technology-briefs.csv`, `assessment-points.csv` and `policy-milestones.csv` as events occur.
   Add public wording for short lists in `reader-headlines.csv`. An original title is never used outside the source library.
2. Without a valid row, a card shows the recorded summary, with a fixed explanation of that type of event.
3. Read the `! editorial review` lines the build prints. They list expired text, passed dates and unusual reporting periods.
4. Record corrections to earlier editions in `revisions.csv`, and data caveats in `NOTES.md`. Give `event_ids` when an archived title
   is now misleading, so that the archive links to the correction.
5. Review a new record's place in `record-geography.csv`: the project site, or the responsible country for policy. A headline,
   a shareholder or a head office is not enough. Leave uncertain cases as `unresolved`.
6. Tag new media records in `media-review.csv`. Untagged records are counted as "Subject not established".

Each quarter, review `australia-projects.csv` and `facility-performance.csv` (see `docs/reliability-operations.md`).

## 9. Map

- Name the measure, period and source in every legend. "Darker shading indicates…" states what increases.
- Give zero, unpublished, no programme or not covered, and not applicable different patterns and different words. The legend is written for the selected measure.
- Say why country amounts add up to less than the worldwide figure.
- The data inside the page is public too. Only fields named in `PUBLIC_COUNTRY`, `PUBLIC_SITE` and `PUBLIC_PROGRAMME` may be written to it.
- The older 23-site layer is always labelled "Historical project locations — incomplete coverage".
- Do not repeat a figure from the older set of selected storage sites as a national or world total.
- Colour is never the only signal. Values are also available in the country card and the selector.

## 10. Layout and access

Keep the 11 sections, their anchors and the visual identity. Every table has column headings, and controls work from a keyboard.
The page must work offline from one file, with no outside scripts, fonts or images, and on a 375-pixel screen.

## 11. Before publishing

- Could a journalist quote the number accurately from the table alone?
- Are its scope, period, unit and source visible?
- Could it be mistaken for a different measure?
- Does the wording claim more than the evidence supports?
- Would a non-executive director understand what it means?
