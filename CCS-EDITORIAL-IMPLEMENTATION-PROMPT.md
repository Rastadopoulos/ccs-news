# GLOBAL CCS MONITOR — PERMANENT EDITORIAL STYLE GUIDE AND IMPLEMENTATION

## 1. Assignment

Act as an experienced international energy journalist, scientific editor,
data journalist and senior Python developer.

Your assignment is to implement a permanent editorial improvement to the
existing CO2CRC Global CCS Dashboard.

Project directory:

/Users/matthias/Documents/Claude-Code/01-CCS-Brief

Primary published output:

dashboard/index.html

This is an implementation task. Read the existing code, configuration,
methodology, source registers, tests and generated dashboard before making
changes.

Implement the improvements in the underlying generation pipeline so that
all subsequent weekly builds automatically follow this editorial style
guide.

Editing dashboard/index.html alone is insufficient because the weekly
build regenerates that file.

The intention is to retain the analytical sophistication, existing
functionality, data integrity, underlying datasets and interactive
features while substantially improving the editorial quality,
accessibility, scientific accuracy and publication readiness of the
dashboard.

Do not undertake an unnecessary visual redesign. Retain the existing
visual identity, responsive layout and interactive functionality.
Improve presentation where required for comprehension, accessibility,
legibility and interpretation.

Do not modify the separate daily CCS briefing generation process,
daily email format or unrelated workflows unless a shared component
requires a narrowly scoped change.

Do not send emails, publish the dashboard, dispatch GitHub Actions,
push changes to GitHub or modify historical board snapshots as part
of this implementation.

Complete and test the implementation locally.

---

## 2. Permanent implementation requirements

Inspect at least the following files and directories before implementing
the changes:

- CLAUDE.md
- dashboard/README.md
- dashboard/SCOPE.md
- dashboard/index.html
- dashboard/data/EXTRACTION_SPEC.md
- dashboard/data/SOURCE_INVENTORY.md
- dashboard/data/curation/
- dashboard/data/entities/
- dashboard/data/baselines/
- dashboard/data/model/
- dashboard/data/coverage/
- scripts/build_dashboard.py
- scripts/reliability_dashboard.py
- scripts/build_reliability_model.py
- scripts/build_entity_register.py
- scripts/build_baseline_comparison.py
- scripts/coverage_report.py
- scripts/weekly_audit.py
- scripts/ingest_london_register.py
- tests/test_build_dashboard.py
- tests/test_reliability_upgrade.py
- .github/workflows/weekly-audit.yml
- .github/workflows/email-dashboard.yml

Inspect any additional files that control dashboard generation,
editorial content, source selection or validation.

Create a permanent style guide at:

dashboard/EDITORIAL_STYLE_GUIDE.md

Add a concise dashboard-specific instruction to the existing CLAUDE.md
requiring future dashboard modifications to comply with this guide.

Preserve all existing unrelated CLAUDE.md instructions.

Implement the editorial rules in the Python generators, HTML templates,
JavaScript-generated content, data presentation functions and applicable
tests.

Where appropriate, introduce a shared editorial or presentation module,
for example:

scripts/dashboard_editorial.py

Use shared functions and dictionaries for:

- Reader-facing terminology
- Acronym definitions
- Financial formatting
- Capacity formatting
- Date formatting
- Source attribution
- Coverage explanations
- Project status descriptions
- Media sentiment classifications
- Project and policy progress classifications
- Map labels and captions
- Data limitations
- Citation generation

Avoid duplicating text across generators where this could cause future
inconsistencies.

The existing weekly GitHub Actions workflow runs Python without requiring
an interactive Claude Code session.

The editorial improvements must therefore work deterministically when
that workflow runs unattended.

Do not introduce a dependency on an external language model, paid API,
new API credentials or an interactive editing step.

Where editorial judgement cannot be reliably automated, provide
transparent, source-based fallback wording and an internal review
mechanism.

Never invent interpretative commentary to fill a template.

---

## 3. Editorial mission

The dashboard should become a credible, independent and internationally
useful reference publication on carbon capture and storage.

The intended reader is an educated person who may have considerable
experience in business, science, economics, government, energy policy or
journalism, but limited specialist knowledge of CCS.

The primary audiences are:

1. International energy, climate and financial journalists.
2. Academics, research students and scientific researchers.
3. Government officials and policy advisers.
4. Company directors and senior executives.
5. Institutional investors and infrastructure analysts.
6. Interested members of the public.
7. CO2CRC and CO2Tech management and board members.

Write at the editorial standard of a high-quality international energy
publication, scientific review or independent economic intelligence
report.

The dashboard should allow an external reader to:

- Understand the current state of global CCS deployment.
- Identify significant developments since the previous edition.
- Distinguish announcements from physical progress.
- Understand the scale and significance of investment.
- Identify limitations in the available evidence.
- Compare countries and technologies appropriately.
- Trace important claims to their original sources.
- Quote individual figures confidently.
- Distinguish externally reported facts from CO2CRC analysis.

The publication should demonstrate scientific independence,
intellectual honesty and analytical discipline.

Avoid advocacy for or against CCS.

Report setbacks, cancellations, cost increases, policy reversals and
underperformance with the same editorial care as successful projects,
new investment and technical achievements.

Do not imply that a development is beneficial merely because it supports
CCS, or detrimental merely because it challenges CCS.

---

## 4. Core editorial principle

Every significant number must independently communicate:

1. What it measures.
2. Which projects, countries, facilities or programmes it covers.
3. The relevant reporting period.
4. The unit of measurement.
5. The original source.
6. Any qualification necessary to prevent misinterpretation.

A journalist should be able to reproduce a single chart, table, caption
or headline statistic without needing to read the rest of the dashboard
to understand its meaning.

Apply the following structure wherever appropriate:

- Finding
- Explanation
- Significance
- Qualification
- Source

Lead with the finding.

Place essential qualifications immediately beside the finding.

Move detailed processing information, audit records and technical
diagnostics into the methodology or internal audit files.

Do not conceal a material limitation inside a tooltip, expandable panel
or distant footnote.

---

## 5. Language and writing style

Use consistent professional Australian English.

Examples:

- organisation
- programme
- utilisation
- modelling
- tonne
- prioritise
- standardise
- commercialisation
- licence as a noun

Use international official names exactly as published.

Use plain, precise and professional English.

Prefer active voice.

Use short paragraphs and direct sentences.

Aim for approximately 15–25 words per sentence where practical.

Avoid bureaucratic, promotional, conversational and software-engineering
language.

Avoid repetitive framing such as:

- It is important to note that
- It should be noted that
- It is worth mentioning that
- This is not X, it is Y
- Never silently added
- Never silently accepted
- This is not new money
- This is not a quiet day
- What is real
- What moved
- So what
- In our wheelhouse
- Game changer
- Groundbreaking
- Transformational
- Exciting development
- Huge opportunity
- Strong signal
- Decision-grade intelligence

Use factual descriptions wherever possible.

Avoid promotional adjectives unless attributed to an identified source.

Do not claim a technology is cheaper, safer, more efficient or superior
without evidence and a defined comparator.

Avoid unnecessary exclamation marks, rhetorical questions, em dashes
and excessive parentheses.

Use sentence case for section headings, chart headings and table labels.

Use absolute dates in published content.

Replace:

- today
- yesterday
- tomorrow
- recently
- last week
- this year
- next year

with a specific date, month, quarter, year or clearly defined reporting
period wherever the meaning depends on time.

Preserve original article headlines in the source archive when required
for source fidelity.

Where a headline contains relative dates, display the original
publication date clearly and use a rewritten, date-specific description
in analytical summaries.

---

## 6. Prohibited backend language and preferred alternatives

No internal processing terminology should appear in the main
reader-facing dashboard.

Implement contextual replacements rather than uncontrolled global string
substitution.

Use the following editorial dictionary.

| Existing terminology | Preferred reader-facing terminology |
|---|---|
| Canonical entity | Identified project, facility or initiative |
| Canonical project | Related project |
| Canonical geography | Physical project location |
| Canonical region | Region |
| Canonical event history | Recorded project history |
| Curated register | Selected projects and initiatives monitored by CO2CRC |
| Entity crosswalk | Project identification and matching |
| Unmatched / review | Project association unconfirmed |
| Unmapped | Not classified |
| Corpus | Collection of reports and articles |
| Full corpus | Entire archive |
| Baseline | Reference dataset or published statistics |
| Official companion baseline | Published international dataset |
| Authenticated official workbook | Original published dataset |
| Baseline comparison | Comparison of published datasets |
| Stock measure | Total recorded at a specified date |
| Programme stock | Total announced programme funding |
| Funding pool | Funding available under a programme |
| Drawdown fields | Published payment or award information, as applicable |
| Newsflow | Reported developments |
| Newsflow volume | Number of reports or developments recorded |
| Monitoring volume | Number of developments recorded |
| Signal flow | Reported technology developments |
| Technology signal | Technology development |
| Deployment momentum | Progress in project development |
| Overlay | Additional information |
| Additive | Can be included in the combined total |
| Non-additive | Cannot be combined without double counting |
| Additive reported event value | Reported financial value, where economically comparable |
| Capacity basis | Type of capacity |
| Nameplate | Design capacity |
| Annual actual | Actual volume reported for the specified year |
| Actual delivery | Reported capture or storage volume |
| Provenance | Original source |
| Report-level provenance | Source report |
| Deduplicated | Duplicate reports removed |
| Freshness | Date of the latest information |
| Collection impaired | Incomplete monitoring coverage |
| Latest facts file | Latest information included |
| Build date | Publication date or last updated |
| Data not populated | Data unavailable |
| Withheld | Insufficient verified information |
| Reviewable | Available for verification |
| Discovery view | Interactive country comparison |
| Reconciliation | Explanation of differences or calculation of totals |
| Daily_news | Regular news monitoring |
| Periodic_report | Periodic industry report |
| Item-link | Read original source |
| Daily sampler | Scheduled monitoring |
| Direction positive | Development advanced, if supported |
| Direction negative | Development delayed, reduced or cancelled, if supported |
| Tone negative | Critical coverage |
| Tone positive | Supportive coverage |
| Tone neutral | Neutral coverage |

Never expose local file paths, filenames, JSON keys, Python variables,
database enumeration values, failed matching diagnostics or internal
retry instructions in reader-facing content.

Examples of material to remove from the main dashboard include:

- dashboard/data/coverage/retry-candidates.json
- crosswalk-review.csv
- entities/capacities.csv
- Exact normalised IEA↔GCCSI names
- Rule-assisted same-country naming candidates
- Authenticated IEA named rows
- Impaired candidates retained for retry
- Status fields and unprocessed database identifiers

Retain necessary technical details in the repository and internal audit
documentation.

Do not remove the underlying data integrity controls.

---

## 7. Acronyms, definitions and terminology

Spell out important acronyms on their first meaningful appearance.

Provide accessible definitions through inline glossary links,
keyboard-accessible tooltips or expandable explanations.

Each major dashboard section should remain independently intelligible.

Use the following definitions as a starting point.

### CCS

Carbon capture and storage.

The capture of CO₂, its transport and its long-term storage underground.

### CCUS

Carbon capture, utilisation and storage.

Includes the use of captured CO₂ in industrial processes or products.

Explain that utilisation does not automatically provide permanent
storage or an equivalent emissions reduction.

### CO₂

Carbon dioxide.

Use the correct chemical subscript consistently throughout rendered
content, headings, captions and tables.

Preserve official source titles and machine-readable fields as required.

### CO₂e

Carbon dioxide equivalent.

A common unit used to express the climate impact of different greenhouse
gases.

Do not silently substitute CO₂ for CO₂e or vice versa.

### Mt

One million tonnes.

### Mtpa

One million tonnes per year.

Prefer Mt/year in reader-facing charts and captions where this improves
clarity.

Use million tonnes per year in explanatory prose.

### Nameplate capacity

The design capacity of a facility under specified operating conditions.

Actual operating performance may differ.

### FEED

Front-end engineering and design.

Detailed engineering undertaken to establish project scope, technical
requirements and costs before investment approval.

### FID

Final investment decision.

Formal approval by project owners to proceed with investment.

A final investment decision does not establish that construction has
commenced or that the project will enter operation.

### Commissioning

Testing and bringing a facility or system into operation.

### EOR

Enhanced oil recovery.

Injection of CO₂ into an oil reservoir to increase oil production.

Where relevant, distinguish gross injected volumes, recycled CO₂ and
quantities accounted for as permanently stored.

### Dedicated geological storage

Geological storage undertaken primarily to retain CO₂ underground.

### Associated storage or reinjection

Use the definition and classification applied by the source dataset.

Explain the relevant industrial process and purpose of reinjection.

Do not automatically classify all reinjection as dedicated climate
mitigation or enhanced oil recovery.

### MMV

Monitoring, measurement and verification.

Explain its role in assessing storage performance and the behaviour
of injected CO₂.

### MRV

Measurement, reporting and verification.

Explain its role in quantifying and reporting emissions or emissions
reductions.

### DAC

Direct air capture.

Removal of CO₂ directly from ambient air.

### DACCS

Direct air carbon capture and storage.

Direct air capture followed by geological storage.

### BECCS

Bioenergy with carbon capture and storage.

Explain that net removal depends on the full lifecycle emissions,
biomass sourcing and storage performance.

### CDR

Carbon dioxide removal.

Removal of carbon dioxide from the atmosphere followed by durable
storage.

### Capex

Capital expenditure.

The estimated or actual cost of developing physical assets.

### Capacity utilisation

Actual throughput during a defined period divided by the applicable
design capacity for that same period.

Only calculate this when the numerator and denominator are comparable.

### GCCSI

Global CCS Institute.

### IEA

International Energy Agency.

### GSR

Global Status of CCS report.

Avoid combining multiple unexplained acronyms into a single caption.

Example:

BEFORE

GCCSI GSR 2026 · 113 operating facilities · data July 2026 · nameplate

AFTER

The Global CCS Institute reported 113 operating CCS facilities in
July 2026. Their combined annual capture capacity was 68 million tonnes
of CO₂.

---

## 8. Numerical presentation

Preserve full numerical precision in source data, calculations,
audit records and machine-readable exports.

Apply consistent presentation rounding at the display layer.

Use the following defaults.

- Whole numbers for facility and project counts.
- One decimal place for most published capacity figures.
- Two decimal places where necessary to explain a material difference.
- Additional precision only when scientifically justified.
- One decimal place for percentages in analytical tables.
- Whole percentages in narrative headlines where appropriate.
- Thousands separators for numbers of 1,000 or more.
- Australian dollars as A$.
- United States dollars as US$.
- Euros as €.
- British pounds as £.

Examples:

62.534 Mtpa
→ 62.5 Mt/year

52.414 Mtpa
→ 52.4 Mt/year

384.597621 Mt
→ 384.6 million tonnes

33.218509 Mt
→ 33.2 million tonnes

A$127.69bn
→ A$127.7 billion

A$12.41bn
→ At least A$12.4 billion, where information is incomplete

0.422 million tonnes per year
→ 422,000 tonnes per year

0.07 million tonnes per year
→ 70,000 tonnes per year

0.003 million tonnes per year
→ 3,000 tonnes per year

Do not round a positive quantity to zero.

Retain a consistent unit within comparison tables whenever practical.

Avoid false precision where source data are approximate.

Preserve wording such as:

- approximately
- up to
- at least
- estimated
- proposed
- subject to approval

when these qualifications appear in the underlying evidence.

Calculate percentages using unrounded source numbers.

Explain rounding discrepancies where totals differ slightly from the
displayed components.

Distinguish percentage changes from percentage-point changes.

Always provide the comparison period.

Do not calculate a percentage increase from a zero or missing base.

For international funding, retain the original currency wherever
material.

Show the Australian-dollar equivalent where available and disclose the
exchange-rate date and methodology.

Do not imply that a currency conversion represents additional funding.

---

## 9. Publication title and introductory text

Replace the existing heading:

CCS deployment: what is real, what moved, and how reliable is the evidence?

With:

Global Carbon Capture and Storage Monitor

Subtitle:

Projects, investment, policy and storage performance worldwide

Publication line:

Published by CO2CRC | Updated [publication date]

Recommended introductory text:

This weekly publication tracks the development of carbon capture and
storage (CCS) worldwide. It draws on international project databases,
government announcements, company disclosures, scientific research
and industry reporting.

It distinguishes operating facilities from proposed developments,
announced funding from actual expenditure, and the capacity to capture
CO₂ from the quantities reported as stored underground.

Retain CO2CRC branding and correct author attribution.

Remove the expression “Decision-grade CCS intelligence” from the
public-facing header.

Avoid self-congratulatory descriptions of the dashboard's quality.

Include a concise link to:

- About this edition
- Data sources
- How to cite this publication
- Definitions and methodology

Display the publication date prominently.

Distinguish publication date from the reporting dates of underlying
datasets.

---

## 10. Headline indicators

The opening indicators must provide an immediate overview of global
deployment.

Use five clear, independently understandable indicators where supported
by the current datasets.

The following are illustrative examples from the December 2026 edition.

All values, dates and references must be dynamically generated from the
current validated source data.

NEVER hard-code the example values as permanent current statistics.

### Indicator 1

113

Operating CCS facilities worldwide

The Global CCS Institute classified 113 commercial CCS facilities as
operating in July 2026. These include capture, transport and storage
infrastructure.

### Indicator 2

68 million tonnes per year

Global operating CO₂ capture capacity

The combined design capacity of operating capture facilities worldwide,
as reported in July 2026. Actual annual capture may be lower.

### Indicator 3

56 million tonnes per year

Additional capture capacity under construction

The Global CCS Institute identified 59 CCS facilities under construction
in July 2026, with combined annual capture capacity of 56 million tonnes.

Do not suggest that all 59 facilities individually capture CO₂.

### Indicator 4

384.6 million tonnes

CO₂ stored underground since 1996

Cumulative storage recorded across 46 projects in the London Register
through 2024, including storage associated with enhanced oil recovery.

### Indicator 5

A$127.7 billion

Government funding programmes dedicated to CCS

Combined published funding limits over the lifetime of the CCS-specific
government programmes tracked by CO2CRC.

Indicate that programme amounts can extend over many years and may
depend on future conditions.

Provide a visible source and source date for each indicator.

Do not combine government funding ceilings and published awards into a
single slash-separated headline figure.

Do not use technical collection health as a headline indicator.

Provide a short explanation beneath the headline indicators:

One megatonne (Mt) is one million tonnes. Annual capacity describes how
much CO₂ a facility is designed to process in a year. Cumulative storage
describes the total quantity recorded over multiple years.

---

## 11. Dashboard structure and headings

Retain the existing eleven subject areas, improving their headings,
introductions and navigation labels.

Use the following editorial structure.

1. About this edition and its coverage
2. Key developments since the last edition
3. Global CCS deployment and storage performance
4. Australia's position in global CCS deployment
5. Government funding and commercial investment
6. CCS activity around the world
7. Policy commitments, regulation and upcoming deadlines
8. Technology developments and emerging research
9. Media coverage and community perspectives
10. Source library and developments archive
11. Definitions, data sources and methodology

Keep existing anchor IDs where practical to preserve navigation and
links.

Present a compact coverage note near the publication date.

Give editorial priority to headline findings and key developments.

Move lengthy operational coverage explanations and diagnostic detail
to the methodology section.

The following sections provide specific editorial instructions.

---

## 12. Section 1 — About this edition and its coverage

Remove language such as:

Collection is impaired, not quiet.

Latest facts file.

0 calendar days before this build.

Retry candidates are retained in dashboard/data/coverage/...

Replace it with a reader-facing explanation.

Example:

Last updated 29 December 2026

This edition includes developments recorded up to 29 December 2026.
No briefings were scheduled for 25 and 28 December due to Australian
public holidays.

CO2CRC recorded 424 developments through regular monitoring and a
further 213 records from periodic industry reports. International
deployment and storage statistics are updated separately as new
authoritative datasets become available.

Generate the dates and counts dynamically.

Distinguish three coverage conditions:

1. Complete scheduled coverage

All scheduled monitoring activities were completed successfully.

2. Partial coverage

One or more scheduled monitoring activities were unavailable or
incomplete.

Identify the affected dates, source categories and likely implications
for interpretation.

3. Scheduled interruption

Monitoring was intentionally suspended on identified dates, including
recognised public holidays.

Review the existing NO_BRIEFING_DAYS logic and the underlying scheduled
feed requirements.

Ensure dates on which a briefing was intentionally not scheduled do
not generate an alarming public warning solely because the briefing
file is absent.

Do not suppress a genuine feed failure on a holiday where that feed
was scheduled to operate.

Preserve the raw technical coverage report.

Do not equate an absence of collected articles with an absence of
industry activity.

When information is incomplete, state:

Monitoring was incomplete on [dates]. Developments during this period
may be underrepresented.

Avoid:

There was no CCS news.

Use, only when supported:

No relevant developments were identified in the sources monitored
during this period.

Place detailed retrieval failures, retry queues and sampler information
inside internal audit records.

---

## 13. Section 2 — Key developments since the last edition

This should read like an executive briefing prepared by an experienced
international energy correspondent.

Present approximately three to six material developments when supported
by the evidence.

Prioritise significance over article volume.

Select developments such as:

- Commencement of commercial operations.
- Final investment decisions.
- Construction commencement.
- Confirmed project delays or cancellations.
- Major storage permits and approvals.
- Material policy or regulatory changes.
- Government funding awards.
- Material commercial agreements.
- Verified changes to global deployment statistics.
- Significant technical developments supported by evidence.

Avoid selecting multiple reports describing the same underlying event.

Do not treat a company press release and subsequent media articles
about that release as separate developments.

Use the following card structure:

### Specific factual headline

Two or three sentences explaining the development, including location,
organisation, scale, date and current status.

Why it matters

One concise sentence explaining the significance for deployment,
commercial viability, regulation, technology or emissions management.

Source

An identifiable original source with publication date and direct link.

Label analytical interpretation as CO2CRC analysis where appropriate.

Do not infer causes, financial consequences or project completion
without supporting evidence.

### Example 1

BEFORE

Global baseline updated

AFTER

Operating CCS facilities increase by 47%, while capture capacity
grows by 6%

The Global CCS Institute reports that operating CCS facilities
increased from 77 in July 2025 to 113 in July 2026. Over the same
period, annual capture capacity increased from 64 to 68 million tonnes.

Why it matters

The industry is expanding its infrastructure faster than its capture
capacity. The Institute attributes part of this difference to smaller
facilities and additional transport and storage infrastructure.

Include the attribution only when supported by the source.

### Example 2

BEFORE

Germany awards its first CCS contracts

AFTER

Germany awards two industrial CCS contracts worth up to €2.65 billion

Germany has awarded 15-year carbon contracts to two industrial
projects, with combined support of up to €2.65 billion. Payments
depend on verified emissions reductions.

Why it matters

The contracts illustrate how governments can support industrial CCS
through payments linked to demonstrated performance.

Verify the original source, amount, beneficiaries, instrument and
contract duration before publication.

### Example 3

BEFORE

Projects advancing overseas

AFTER

US power project reaches investment decision as the Netherlands
approves offshore CO₂ storage

Prefer separate development cards when the projects are unrelated.

Explain what the investment decision or storage permit authorises.

Do not present a permitted cumulative storage volume as annual injection
capacity.

### Example 4

BEFORE

UK stops funding new clusters

AFTER

UK redirects planned CCS expenditure while retaining existing contracts

Use this wording only if the primary source supports the distinction
between planned expenditure, existing contractual obligations and
withdrawn support.

State which projects or programmes are affected.

### Example 5

BEFORE

Australia

AFTER

Australia advances cross-border CCS cooperation and offshore
storage development

Identify the parties, agreement, development stage, commercial
implications and remaining approvals.

Spell out front-end engineering and design when first mentioning FEED.

### Reporting periods

Inspect the current CHANGES_SINCE and CHANGES_AS_OF implementation.

Remove hard-coded weekly comparison dates where these currently prevent
automatic updates.

Determine the comparison period from the previous successful dated
publication or other verified publication metadata.

Handle:

- Normal weekly publication.
- Missed publication periods.
- Multiple builds on the same date.
- Rebuilding an earlier edition.
- First publication without a prior snapshot.
- Source records arriving late.
- Revisions to historical statistics.

Where the comparison period exceeds seven days, display the actual
dates and identify it as an extended reporting period.

Do not describe an extended period as a single week.

Where no verified material changes are available, provide a concise
transparent explanation without inventing a headline.

If the existing weekly highlights are manually curated or hard-coded,
implement a maintainable mechanism for automatically selecting
source-supported developments from the available structured records.

Provide for dated editorial overrides where necessary.

Ensure that expired editorial overrides cannot reappear as current
weekly developments.

Do not introduce a new external AI dependency.

### Corrections

Move corrections to previous dashboard figures into a separate
Revisions and corrections subsection.

Example:

Previous editions included broader German industrial funding in the
CCS-specific programme total. This edition includes only the amount
attributable to identified CCS awards.

Do not present methodological corrections as external industry news.

---

## 14. Section 3 — Global CCS deployment and storage performance

Organise this section around four reader questions.

1. How many CCS facilities are operating worldwide?
2. How much additional capacity is being developed?
3. How much CO₂ has been stored underground?
4. Why do international CCS databases report different figures?

### 14.1 International datasets

Replace "Official companion baseline" with the full name and edition of
the relevant international publication.

Explain the differences between the IEA and Global CCS Institute.

Recommended wording:

The International Energy Agency and the Global CCS Institute maintain
separate international databases of carbon capture and storage projects.
They apply different inclusion criteria, classify project components
differently and update their information at different times.

A single CCS development may include a capture facility, a transport
network and a geological storage site. These components may be counted
separately depending on the database.

The figures below should be interpreted within each organisation's
methodology. Combining the datasets without matching individual project
components would introduce double counting.

Present the data side by side where appropriate.

Illustrative example:

| Measure | IEA | Global CCS Institute |
|---|---:|---:|
| Reporting period | February 2026 | July 2026 |
| Operating capture entries or facilities | 77 capture entries | 113 facilities across the CCS chain |
| Operating capture capacity | 62.5 Mt/year | 68 Mt/year |
| Capture capacity under construction | 52.4 Mt/year | 56 Mt/year |

Preserve the distinction between database entries, projects, facilities
and infrastructure components.

Do not imply these counts measure identical populations.

Explain relevant inclusion thresholds where they materially affect
interpretation.

For the current IEA dataset, preserve the specific direct air capture
threshold and any inclusion exceptions documented in the source.

Do not simplify its methodology into a categorical statement that all
projects below 100,000 tonnes per year are excluded.

Move detailed information about normalised names, matching candidates,
unmatched projects and manual project identification into the technical
methodology.

### 14.2 Capacity and progress

Provide a short explanation of the CCS value chain.

Capture

CO₂ is separated from an industrial process, power generation facility
or ambient air.

Transport

CO₂ is moved by pipeline, ship or other transport infrastructure.

Injection

CO₂ is injected into a suitable geological formation.

Storage and monitoring

The behaviour of the injected CO₂ is monitored and assessed.

Explain:

The same tonne of CO₂ may pass through capture, transport and injection
infrastructure. Adding the capacities of these stages would count the
same potential throughput several times.

Use a simple visual value-chain illustration if it improves
comprehension without compromising the existing offline dashboard.

### 14.3 Selected project register

The current register contains 33 entities in the reviewed edition.

These include different project components, initiatives and policy
instruments.

Do not call all 33 entries operating projects, flagship projects or
high-priority commercial projects.

Use:

Development stages of selected CCS projects monitored by CO2CRC

Recommended introduction:

CO2CRC maintains a separate register of selected projects, infrastructure
developments and policy initiatives for detailed monitoring. It currently
contains [N] entries.

The following figures describe the selected developments for which
capacity information is available. The register covers only part of the
global industry and is not a statistically representative sample.

Make the limited coverage immediately apparent in the table heading
and adjacent caption.

Explicitly explain why the selected register produces much lower figures
than the international datasets.

Example:

The selected operating capture projects in CO2CRC's register have a
combined design capacity of 422,000 tonnes per year. The Global CCS
Institute reports 68 million tonnes per year across its worldwide
operating facilities.

The two figures describe different project populations.

Replace repetitive sentences such as:

Capture projects at the FEED design stage could capture a combined
1.685 million tonnes per year.

With a concise table.

Suggested columns:

- Development stage
- Number of contributing capture facilities
- Annual capture capacity
- Number of contributing storage sites
- Annual injection capacity
- Project details or source links

Suggested stage ordering:

- Feasibility
- Development before investment approval
- Front-end engineering and design
- Permit application
- Permitted
- Final investment decision or financial close
- Under construction
- Commissioning
- Operating
- Suspended
- Cancelled

Retain the actual source classifications where they do not fit a
strictly sequential development model.

Permitting and engineering stages may overlap. Avoid implying that
they form a universal linear sequence.

Keep utilisation, transport, removal purchases, policy targets and
cumulative geological resources separate.

Remove policy targets from tables representing project capacity.

The European Union's 2030 CO₂ injection target belongs in the policy
section with its jurisdiction, source and legal status.

### 14.4 Actual geological storage

Replace:

Actual storage delivery — current London Register

With:

How much CO₂ has been stored underground?

Use a clear description of the source, annual data coverage and storage
classifications.

Example based on the current 2025 London Register:

The 2025 edition of the London Register of Subsurface CO₂ Storage
records a cumulative 384.6 million tonnes of CO₂ stored across 46
projects between 1996 and 2024.

Approximately 85% of this volume is associated with enhanced oil
recovery, where CO₂ is injected into oil reservoirs to increase
production. Dedicated geological storage accounts for approximately
14%.

Present the following breakdown dynamically:

| Storage category | Projects | Cumulative storage | Share |
|---|---:|---:|---:|
| Enhanced oil recovery | 31 | 326.52 Mt | 84.9% |
| Dedicated geological storage | 14 | 54.39 Mt | 14.1% |
| Associated storage | 1 | 3.69 Mt | 1.0% |
| Total | 46 | 384.60 Mt | 100% |

Use full precision for calculations, with display rounding appropriate
to the comparison.

Explain that the categories reflect the classifications used in the
dashboard and source dataset.

Distinguish source-supplied classifications from classifications
derived by CO2CRC.

Explain any uncertainty in derived classifications.

### 14.5 Annual storage coverage

The reviewed edition contains 46 London Register projects.

Only 22 have populated annual storage values in the 2024 annual-storage
table, totalling approximately 33.22 Mt.

Replace any wording implying that all 46 projects reported annual
storage in 2024.

Use:

For 2024, the register contains annual storage figures for 22 projects,
totalling 33.2 million tonnes. Annual information is incomplete, and
some historical values are derived from cumulative disclosures.

Calculate the reporting count dynamically from the annual records.

Count populated values rather than using the total register population.

Distinguish:

- Number of projects in the register.
- Number of projects operating during the reporting year, if known.
- Number with a reported or derived annual value.
- Number with missing annual information.
- Number reporting verified zero activity, where applicable.

Do not automatically interpret a missing value as an operating project
that failed to report. The project may have ceased operation, commenced
later or have another relevant status.

Review whether any ingestion or aggregation logic converts missing
annual values to 0.0.

Preserve missing values as missing in the relevant analytical fields.

Do not describe an estimated annual average as a directly measured
annual injection volume.

Do not calculate global capacity utilisation by dividing 2024 storage
figures by 2026 operating capture capacity.

The reporting years, measurement bases and project populations differ.

Explain that tonnes captured, tonnes injected, tonnes retained and net
emissions avoided are distinct measures.

### 14.6 Historical corrections

Move the current storage correction ledger into a collapsible
Revisions and corrections panel within Section 11.

Retain the historical figures, reasons for revision, source dates
and replacement methodology.

Do not allow obsolete figures such as previous incomplete storage
estimates to compete with current headline statistics.

---

## 15. Section 4 — Australia's position in global CCS deployment

Replace:

Authoritative stock measures lead; recent Australian news is an
overlay only.

With a meaningful introduction.

Example:

Australia operates two commercial CCS facilities, Gorgon in Western
Australia and Moomba in South Australia. Together, they account for
approximately 5.7 million tonnes of annual design capture capacity,
equivalent to around 8.4% of the global operating capture capacity
reported by the Global CCS Institute in July 2026.

Calculate Australia's percentage only when the Australian and global
figures use matching source definitions and reporting dates.

Do not use injection capacity as a substitute for capture capacity.

Where both values happen to be identical, explain why they are shown
separately.

Use an individual project table.

Suggested columns:

- Facility
- Operator
- State or territory
- Operating since
- Design capture capacity
- Design injection capacity
- Latest reported annual injection
- Reporting period
- Cumulative injection
- Source

### Critical Moomba correction

Inspect:

dashboard/data/curation/entity-seed.csv

dashboard/data/entities/capacities.csv

dashboard/data/entities/projects.csv

The reviewed version records 1.7 for both Moomba's design injection
capacity and actual annual storage.

Verify the original operator disclosure.

Santos has described 1.7 million tonnes per year as Phase 1 design
capacity, subject to CO₂ availability.

Santos separately reported a cumulative milestone of two million
tonnes of CO₂e stored since commencement in September 2024.

Relevant source examples:

https://www.santos.com/news/moomba-ccs-project-achieves-historic-emissions-reduction-milestone/

https://www.santos.com/news/2026-second-quarter-report/

Do not retain a design capacity value as actual annual performance
unless a separate, period-specific disclosure supports that volume.

If no such disclosure is available:

- Preserve 1.7 Mt/year as design capacity.
- Set unsupported actual annual volume to missing.
- Correct the appropriate upstream curated input.
- Preserve the original evidence and correction history.
- Regenerate the derived registers.
- Avoid reintroducing the error during subsequent builds.

Apply the same verification principle to Gorgon and other projects.

The absence of a value in the local dashboard register does not
establish that an operator has never publicly disclosed a figure.

Use:

A comparable annual injection figure is unavailable in the current
dataset.

Avoid:

Gorgon does not disclose annual injection.

unless independently established for the stated period.

Where comparable annual Australian data are unavailable, use:

Australia's two operating commercial CCS facilities have a combined
design injection capacity of approximately 5.7 million tonnes per year.
Comparable annual injection data for both facilities are unavailable
in the current dataset. Australia's combined annual storage performance
cannot therefore be calculated from these figures.

Do not calculate an unsupported national capacity utilisation rate.

Replace:

1 observed recent stage advance

With an identified development.

Example:

Bonaparte CCS entered front-end engineering and design in [month and
year], following [verified development].

Include the project name, previous stage, new stage, date and source.

If the information is insufficient, omit the indicator.

Explain the Australian policy environment in plain English.

Cover relevant commercial incentives, storage approvals, environmental
requirements and cross-border arrangements where supported by current
sources.

---

## 16. Section 5 — Government funding and commercial investment

Organise this section around four practical questions.

1. How much government support has been announced?
2. How much has been awarded or contracted?
3. How much has actually been paid?
4. What commercial investment has been reported?

Use the following examples.

| Funding measure | Reported amount | Explanation |
|---|---:|---|
| Government programmes dedicated to CCS | A$127.7 billion | Maximum published support over the lifetime of the programmes tracked |
| Broader programmes open to CCS | A$16.9 billion | Funding available to several technologies. The CCS share is unknown |
| Publicly disclosed CCS awards | At least A$12.4 billion | Awards identified across five programmes with available disclosures |
| Actual government expenditure | Incomplete data | Comparable payment information is unavailable across all programmes |

Generate all values and counts dynamically.

Recommended interpretation:

Government funding programmes often extend over many years. Published
funding limits may depend on project completion, operating performance
or verified emissions reductions. Contracted amounts may subsequently
be paid in instalments.

Do not call all funding allocations grants.

Distinguish:

- Proposed funding
- Announced programme ceilings
- Budget appropriations
- Allocations
- Conditional awards
- Signed contracts
- Actual payments
- Tax credits
- Guarantees
- Loans
- Contracts for difference
- Operating subsidies
- Private investment
- Estimated capital expenditure
- Supplier contracts
- Withdrawn public funding
- Cancelled project expenditure

Use the terminology supported by the source.

Do not calculate an awards-to-programme percentage when awards
information is incomplete across programmes.

For example, A$12.41 billion of awards divided by A$127.69 billion of
programme ceilings would produce a misleading apparent utilisation
rate if only five of fifteen programmes disclose awards.

Explain coverage directly:

Award information is available for five of the fifteen programmes
tracked. The disclosed total is therefore a lower bound.

Do not classify unknown amounts as zero.

### Project expenditure

Replace:

Unique event commitments

With:

Amounts reported in individual announcements

only where that accurately describes the information.

Replace:

Project capex

With:

Estimated project development costs

Identify mixed projects where CCS forms only part of a larger
industrial or energy development.

Example:

The approximately US$7 billion Tangguh development includes gas
production and carbon capture infrastructure. The cost attributable
specifically to CCS has not been separately identified in the available
information.

Do not attribute the full project value to CCS investment.

Avoid adding supplier contracts to the capital cost of the parent project.

Keep withdrawn funding separate from cancelled project expenditure.

### Status-weighted scenario

The current dashboard includes an illustrative weighted value of
approximately A$39.42 billion.

The world map labels this figure Money committed.

Correct this contradiction at its source.

Remove this figure from public headline indicators and the main map.

Retain the calculation in a separately labelled analytical scenario
within the methodology or executive analysis.

Suggested heading:

Illustrative funding scenario based on project status

Suggested wording:

CO2CRC applies different illustrative weights to financial announcements
according to their reported status. This shows how the aggregate changes
when early-stage announcements receive less weight than completed
commitments.

The reviewed methodology uses:

- Announced amounts: 25%
- Allocated amounts: 75%
- Committed or spent amounts: 100%
- Cancelled or inapplicable amounts: 0%

Read the actual weights from the model.

Explain that the weights are analytical assumptions.

Do not describe the result as:

- Money committed
- Actual investment
- Confirmed expenditure
- Expected spending
- Likely spending
- A statistically calibrated forecast

unless appropriate independent validation establishes that meaning.

Explain the population of transactions included and any remaining
limitations on financial comparability.

---

## 17. Section 6 — CCS activity around the world

Review all map controls, legends, introductory text, default cards,
country cards, hover content, pinned country content, JavaScript
templates and explanatory captions.

The map is generated through multiple layers.

Inspect both scripts/build_dashboard.py and
scripts/reliability_dashboard.py.

Pay particular attention to:

- _extract_map()
- upgrade_body()
- Default worldwide summary cards
- Dynamic country card generation
- JavaScript row labels
- Source-specific map legends
- Financial values and missing-data handling
- Map reset behaviour

Changing only the visible default HTML is insufficient.

Use the following control labels.

| Current label | Replacement |
|---|---|
| Total committed | Announced government programme funding |
| Awarded to date | Publicly disclosed funding awards |
| Facilities operating | Operating CCS facilities |
| Capture capacity | Annual operating capture capacity |
| National CCS policy | National CCS policy status, with source year |
| Legacy named-project subset | Historical storage data for selected sites |
| Named-subset cumulative | Cumulative storage at selected sites |
| Tracked developments | Developments recorded during the reporting period |
| Public funding events | Government funding announcements |
| Private investment / capex events | Private investment and project cost announcements |

Recommended introduction:

Select an indicator to compare countries. The map uses separate
international datasets for operating facilities, capture capacity,
geological storage and government support. The source and reporting
period are shown for each selection.

Cross-border developments may appear under several participating
countries. Regional totals count each development once.

Explain the shading in the active legend.

Example:

Darker shading indicates higher annual capture capacity among the
countries included in this dataset.

Distinguish clearly between:

- Recorded zero
- No published information
- Outside the dataset's geographical coverage
- Inapplicable measure

Use visually distinguishable map states and accessible text.

Do not interpret a missing amount as zero through JavaScript fallback
expressions such as value || 0.

Audit these expressions in the map code.

### Historical storage subset

The reviewed world map displays:

23 named storage projects
111.6 Mt measured stored

The current London Register headline displays:

46 projects
384.6 Mt cumulative storage

These figures have different coverage and source histories.

The older 23-project dataset must never appear to represent worldwide
cumulative storage.

Prefer replacing the historical storage map with the current London
Register when reliable project-level matching and coordinates are
available.

Do not invent coordinates, infer unsupported project matches or claim
complete coverage.

Until the map is reconciled, use:

Selected historical storage sites

This map displays [N] individually identified storage sites from an
earlier dataset. Its coverage differs from the current London Register,
which contains [M] projects.

Do not say that the historical 23 projects are a verified subset of the
current 46 projects unless project-level reconciliation establishes
that relationship.

Where coordinates are approximate, label them:

Indicative project locations

Avoid:

Verified storage site coordinates

or:

Exact project locations

Remove the incomplete 111.6 Mt figure from the global summary card.

If retained within a selected historical layer, label the source,
reporting period, project count and limitations immediately beside it.

### Worldwide financial summary

Remove:

Money committed — A$39.42 billion

Never display the weighted scenario under committed investment.

### Regional totals

Replace:

Exact regional/global reconciliation

With:

Geographical distribution of recorded CCS developments

Replace:

Canonical region | Unique events | Additive reported event value

With:

Region | Recorded developments | Reported financial value

Only retain the financial column when amounts are economically
comparable and double counting has been addressed.

The existing geographical assignment prevents duplicate country
allocation. It does not establish that different categories of financial
information can be added together.

Review the current A$69.18 billion global event total.

Where the figure combines different economic concepts, separate the
categories or suppress the aggregate from the main presentation.

Preserve regional assignment to physical project locations.

Keep European Union-wide funding programmes at bloc level.

Do not allocate EU funding arbitrarily to individual member states.

---

## 18. Section 7 — Policy commitments, regulation and upcoming deadlines

Recommended introduction:

Governments and companies announce CCS commitments with varying degrees
of legal and commercial certainty. This section distinguishes binding
regulatory requirements from government objectives, corporate
development plans and commercial deadlines.

Use the following classifications.

Legally binding requirement

An obligation established through legislation or regulation.

Government target

A stated government objective, with its legal status separately
identified.

Corporate milestone

A company's intended development, investment or operating milestone.

Commercial deadline

A contractual, tender or procurement deadline.

Distinguish an enacted legal obligation from:

- A proposed law
- A consultation
- A policy announcement
- A political commitment
- A non-binding memorandum
- A company ambition
- A commercial forecast

Do not classify an arbitrary future date in a news article as a
legislated mandate.

Use a table containing:

- Relevant date
- Jurisdiction
- Responsible authority or organisation
- Instrument or project
- Requirement or intended milestone
- Legal or commercial status
- Source

Replace article headlines with a concise description of the actual
obligation or milestone.

Example of unsuitable wording:

California SB 614 State Fire Marshal deadline for CO₂ pipeline safety
regulations falls today.

Verify the underlying law, effective date, original publication date
and applicable deadline.

Replace with:

California's State Fire Marshal is required to [verified obligation]
by [verified date], under [identified legislation].

Do not invent the date or legal interpretation.

Investigate the current example where a July 2026 archive record
containing "today" appears under a 2027 milestone.

Distinguish:

- Publication date
- Announcement date
- Legislative commencement date
- Compliance deadline
- Commercial target date
- Expected commissioning date

Do not describe classified news records as unique laws or mandates
without appropriate deduplication.

For example:

24 records concerning regulatory requirements

is appropriate when the records have not been consolidated into
distinct legal instruments.

Remove simplistic positive and negative labels from the main regulatory
table where they convey an editorial judgement.

Where useful, use factual status labels:

- Proposed
- Under consultation
- Adopted
- In force
- Pending implementation
- Completed
- Deferred
- Withdrawn
- Deadline passed
- Outcome unconfirmed

Do not automatically label a passed deadline as completed.

---

## 19. Section 8 — Technology developments and emerging research

Replace the heading:

Technology, MMV/MRV and CO2Tech signals

With:

Technology developments and emerging research

Remove internal promotional wording such as:

- So what for CO2CRC / CO2Tech
- Squarely in CO2CRC's Otway monitoring wheelhouse
- Core CO2CRC territory
- Home-jurisdiction, first-of-a-kind deployment
- A marker of federal appetite
- Directly and highly relevant
- Technology signal flow

Present each development using the following structure.

1. Technology or research development.
2. What has been demonstrated or announced.
3. Technical or industry significance.
4. Remaining uncertainty or development stage.
5. Original source and publication date.
6. Optional relevance to CO2CRC and CO2Tech.

Keep organisational implications clearly separated from neutral
scientific reporting.

### Example 1

BEFORE

Compact, low-impact seismic source advances monitoring of offshore CO₂
storage. A lower-cost, continuous offshore MMV technology is directly
and highly relevant to CO2CRC's core monitoring, measurement and
verification research agenda.

AFTER

Compact seismic sources for offshore CO₂ monitoring

Researchers are investigating smaller seismic sources that could
enable more frequent monitoring of offshore geological storage sites.

Technical significance

Conventional offshore seismic surveys can be expensive and are often
conducted at intervals. Smaller sources could improve the frequency
of observations and reduce monitoring costs, subject to field
validation.

Relevance to CO2CRC

The technology complements research into continuous monitoring and
the detection of subsurface CO₂ movement at the Otway International
Test Centre.

### Example 2

BEFORE

A home-country national-science-agency capability build directly
adjacent to CO2CRC's capture-R&D remit; a potential collaboration
and materials-pipeline partner.

AFTER

CSIRO invests approximately A$10 million in automated carbon capture
research

CSIRO has begun developing an automated laboratory to accelerate the
testing of materials used to capture CO₂.

Technical significance

Automated testing could allow researchers to evaluate more candidate
materials and identify those with lower energy requirements or greater
operating stability.

Relevance to CO2CRC

The facility may provide opportunities for collaborative research and
subsequent testing under representative operating conditions.

### Example 3

BEFORE

A positive appraisal-well storage-characterisation result is directly
relevant to CO2CRC's own storage-site characterisation and MMV expertise.

AFTER

Appraisal well provides additional evidence about offshore CO₂ storage

The operator reports that its appraisal well encountered geological
conditions considered favourable for further storage assessment.

Technical significance

Appraisal wells provide information about reservoir properties,
injectivity and containment. Further testing and regulatory assessment
may be required before a storage site can enter commercial operation.

### Example 4

BEFORE

Australian offshore storage characterisation and a 4D MMV baseline —
squarely in CO2CRC's Otway monitoring wheelhouse.

AFTER

New seismic survey supports assessment of offshore Australian
storage resources

The survey will collect subsurface information to help characterise
potential CO₂ storage formations.

Technical significance

A suitable baseline survey can support later comparisons of subsurface
conditions and assist in monitoring the movement of injected CO₂.

Use only interpretations supported by the described survey scope.

### Research maturity

Where evidence permits, indicate the development stage:

- Conceptual study
- Numerical modelling
- Laboratory experiment
- Pilot-scale demonstration
- Field trial
- Commercial demonstration
- Commercial operation

Do not infer a formal technology readiness level without supporting
evidence.

Distinguish laboratory performance from commercial performance.

Distinguish a research announcement from peer-reviewed findings.

Identify whether a source is a company release, scientific paper,
conference contribution or government announcement.

Replace unexplained classifications such as:

2026-06-30 · high

With an explicitly named assessment where appropriate:

Relevance to CO2CRC research: High

or:

Evidence confidence: High

Only use the label matching the underlying classification.

If its meaning cannot be established, omit it from the reader-facing
presentation.

---

## 20. Section 9 — Media coverage and community perspectives

Replace the heading:

Social licence

With:

Media coverage and community perspectives

Media sentiment alone cannot establish community acceptance, public
opinion or social licence.

Provide an explicit description of the selection and classification
method.

Example based on the reviewed edition:

Of the 64 media, opinion and community-related records selected for
this analysis, 54 were classified as predominantly critical of CCS,
five as neutral and five as supportive.

These results describe the material captured by CO2CRC's monitoring
process. The selection is influenced by the sources monitored, search
terms, publication practices and the availability of relevant reporting.

The results cannot be used to estimate worldwide public opinion,
community acceptance or the overall balance of international media
coverage.

Present the statistics as:

| Classification | Records | Share of selected records |
|---|---:|---:|
| Critical | 54 | 84.4% |
| Neutral | 5 | 7.8% |
| Supportive | 5 | 7.8% |
| Total | 64 | 100% |

Generate the counts and proportions dynamically.

Include the reporting period and eligible population.

Review whether each classification concerns:

- The industry generally.
- A particular project.
- A government policy.
- An economic assumption.
- The technical feasibility of CCS.
- A company's performance.
- Community impacts.

A critical assessment of one project does not automatically establish
opposition to CCS generally.

### Project progress versus media tone

Add a clear legend wherever both classifications are used.

Project or policy progress describes what happened to the development.

Media tone describes how the source presents or evaluates the subject.

Example:

A company cancels a CCS project.

Project progress: Cancelled.

Media tone: Neutral, if the article reports the cancellation factually.

Example:

A project receives regulatory approval, while an editorial questions
its financial viability.

Project progress: Approval granted.

Media tone: Critical.

Example:

A proposed project attracts supportive community commentary but its
investment decision is postponed.

Project progress: Delayed.

Media tone: Supportive.

Do not infer tone from the direction of the underlying event.

Do not infer project progress from editorial sentiment.

Where data permit, separate the following evidence:

1. Media coverage and commentary.
2. Documented community responses.
3. Representative public opinion research.

Do not populate missing categories with fabricated proxies.

Only describe representative public opinion where an appropriate survey
or peer-reviewed study supports the conclusion.

---

## 21. Section 10 — Source library and developments archive

Replace the heading:

Detailed evidence and event archive

With:

Source library and developments archive

Recommended introductory text:

Search the developments recorded by CO2CRC and follow the links to
their original sources. Multiple developments may relate to the same
project. Entries from periodic industry reports are identified
separately.

Improve every filter, dropdown, table heading, source label, tooltip,
empty state and dynamically generated record.

Use reader-facing labels consistently.

Examples:

daily_news → Regular news monitoring

periodic_report → Periodic industry report

quarterly_report → Quarterly industry report

unmatched / review → Project association unconfirmed

unmapped → Not classified

item-link → Read original source

report-level provenance → Read source report

Full corpus → Entire archive

Canonical project → Related project or initiative

Direction positive → Project advanced, where supported

Direction negative → Project delayed, reduced or cancelled, where supported

Tone negative → Critical coverage

Tone not applicable → Omit when irrelevant

Avoid translating all periodic reports into quarterly reports unless
their publication frequency is confirmed.

Keep internal enumeration values unchanged where needed for filtering
and processing.

Display appropriate human-readable labels.

Where source information permits, expose:

- Original publication date
- Date recorded by CO2CRC
- Publication or issuing organisation
- Source type
- Country or jurisdiction
- Related project or initiative
- Development stage
- Original source title
- Direct source link
- Source verification status

Distinguish a general policy item with no associated project from an
item whose project association remains unresolved.

Avoid displaying hundreds of unnecessary “unmatched” warnings for
articles that legitimately concern an industry, region or policy.

Use descriptive source links.

Examples:

Santos — Company announcement

European Commission — Official publication

Global CCS Institute — Quarterly report

Nature Energy — Peer-reviewed research

Avoid presenting every source merely as “item-link”.

Preserve existing archive filters, sorting and interactive behaviour.

Add a useful result count after filtering.

Example:

Showing 28 of 637 recorded developments.

Where practical, provide an offline-compatible CSV export of the
currently filtered archive.

Include provenance, dates, units and source links.

Export clean, human-readable column headings.

Preserve numerical precision in exported data.

Keep CSV output safe for spreadsheet applications by handling
untrusted text fields appropriately.

Do not export confidential internal notes, credentials or local paths.

---

## 22. Section 11 — Definitions, data sources and methodology

Organise this section into accessible expandable subsections.

1. Definitions and abbreviations.
2. International data sources and reporting periods.
3. How projects and facilities are counted.
4. How capacity and actual storage are calculated.
5. How government funding and investment are classified.
6. How developments are assigned geographically.
7. Media classification and monitoring coverage.
8. Limitations and uncertainty.
9. Revisions and corrections.
10. How to cite this publication.

Use plain English for the primary methodology.

Example:

BEFORE

Stable project IDs link aliases, components, physical geography and
status history. Only entities/capacities.csv is additive.

AFTER

CO2CRC identifies individual projects and their associated facilities
to avoid counting the same development more than once. Repeated
announcements about a project are retained as evidence, while the
latest verified capacity is used in the relevant project total.

BEFORE

Policy-target capacity is non-project and non-additive.

AFTER

Government capacity targets describe intended future outcomes. They
are presented separately from the capacity of identified projects.

BEFORE

Candidate matches are never silently accepted.

AFTER

Potential matches between project names are reviewed before they are
included in combined statistics.

BEFORE

No zero is inferred from missing drawdown data.

AFTER

Where payment information is unavailable, expenditure is recorded
as unknown.

BEFORE

Recall uses adjudicated relevant candidates and treats Chapman
capture–recapture as experimental because independence and
equal-catchability assumptions are violated.

AFTER

CO2CRC reviews selected developments from additional information
sources to assess whether important items were missed. These checks
provide an indication of monitoring coverage. They cannot establish
that every relevant CCS development worldwide has been identified.

Retain the detailed statistical methodology in an internal technical
appendix or supporting repository documentation.

Preserve all existing audit controls and scientific limitations.

---

## 23. Source hierarchy and attribution

Every material factual claim should be traceable to an identified
source.

Use sources appropriate to the type of claim.

### Government and regulatory information

- Legislation
- Regulators
- Government departments
- Official budgets
- Official regulatory decisions

Use for legal requirements, approvals, policy commitments and public
funding.

### International reference datasets

- International Energy Agency
- Global CCS Institute
- London Register of Subsurface CO₂ Storage

Use for deployment statistics and international comparisons within
their respective methodologies.

### Primary commercial disclosures

- Stock exchange announcements
- Audited reports
- Quarterly reports
- Operator disclosures
- Published commercial announcements

Use for company decisions, investment announcements and operating
performance.

Attribute company claims to the company where independent verification
is unavailable.

### Scientific and technical research

- Peer-reviewed scientific publications
- Research institutions
- Technical reports
- Conference papers

Identify the research maturity and publication status.

### Independent reporting

- Established international news organisations
- Financial publications
- Specialist energy and industry media

Use for reported developments, independent context and verification
where primary sources are unavailable.

### Commentary and advocacy

- Opinion articles
- Think tanks
- Industry associations
- Campaign organisations
- Stakeholder submissions

Use for perspectives and analysis.

Identify the organisation and the context of the claim.

Do not automatically treat commentary as a verified factual source
for quantitative claims.

A primary source is authoritative evidence of what its author
announced or reported. Independent confirmation may still be necessary
for claims about performance, causation or comparative benefits.

Prefer direct links to the original source.

Never generate, guess or reconstruct a URL that has not been verified
or supplied in the underlying source material.

Preserve report-level attribution where an individual article URL is
unavailable.

Do not use the word “verified” merely because a record was successfully
processed by the dashboard.

Distinguish:

- Source identified
- Source reviewed
- Operator-reported
- Independently verified
- Calculated by CO2CRC
- Estimated
- Awaiting confirmation

Use only classifications supported by documented evidence.

---

## 24. Citation and publication functionality

Add an accessible, compact “How to cite this publication” section.

Provide a copyable citation generated from the current edition.

Example:

CO2CRC (2026). Global Carbon Capture and Storage Monitor.
29 December 2026 edition. Melbourne, Australia.

For individual statistics, provide a more specific citation where
practical.

Example:

CO2CRC (2026). Global Carbon Capture and Storage Monitor.
29 December 2026 edition. Global operating CO₂ capture capacity.
Based on Global CCS Institute, Global Status of CCS 2026,
July 2026 data.

Include:

- Publishing organisation
- Publication title
- Edition date
- Relevant indicator or section
- Underlying source
- Source edition
- Data reporting period
- Original source URL or DOI, where available
- Permanent publication URL, only if one exists

Use the existing dated snapshot structure for publication versioning.

Do not invent public URLs for local files.

Where practical, add a Copy citation button to major source sections
and indicators.

Ensure copying is usable in an offline HTML file.

Provide a selectable plain-text fallback where browser clipboard
permissions are unavailable.

Provide appropriate source attribution and preserve applicable
licensing information.

Do not describe CO2CRC as the original compiler of statistics that
originate from another organisation.

---

## 25. Separate factual reporting from CO2CRC interpretation

Maintain three clearly differentiated categories.

### Reported development

A factual description of what a government, company, research
organisation or other source has disclosed.

### CO2CRC analysis

An interpretation supported by the available evidence.

Explain the basis for the interpretation.

### Implications for CO2CRC and CO2Tech

Potential research priorities, business opportunities, commercial
considerations and strategic implications for the organisations.

Keep the third category separate from neutral external reporting.

Provide an optional executive or CO2CRC perspective where appropriate.

The default reader-facing experience should be suitable for external
journalists, academics, policymakers and board members.

If implementing a public and executive toggle in the same offline HTML
file, recognise that hidden content remains accessible in the source.

Do not embed confidential strategic information in a document intended
for external distribution.

Where confidential executive commentary exists, generate a separate
executive output or keep that commentary in an internal document.

Do not create additional distribution workflows without explicit
authorisation.

---

## 26. Rules for interpretation and analytical commentary

The dashboard should explain why developments matter while remaining
scientifically and commercially defensible.

Use comparative analysis when the data permit it.

Example:

Operating CCS facilities increased from 77 to 113 between July 2025
and July 2026, representing growth of approximately 47%.

Operating capture capacity increased from 64 to 68 million tonnes per
year, representing growth of approximately 6%.

Why it matters

Facility numbers and capture capacity describe different aspects of
industry development. The addition of transport and storage
infrastructure can increase the facility count without a corresponding
increase in capture capacity.

Generate this analysis only when comparable figures and appropriate
source context are available.

Do not assume a causal relationship from two correlated statistics.

Do not claim a trend from a single reporting period.

Do not describe a percentage change as acceleration without comparing
growth rates over multiple periods.

Do not extrapolate a short monitoring window to a full year without
a clearly identified and justified methodology.

Do not compare countries using different reporting years without an
explicit warning.

Do not infer commercial maturity solely from announced project numbers.

Do not interpret a large announced capacity pipeline as a forecast of
future operating capacity.

Do not interpret annual injection as equivalent to net emissions
avoided.

Do not interpret an announced storage resource as proven injectable
capacity.

Do not equate a regulatory permit with an investment decision.

Do not equate a memorandum of understanding with a binding contract.

Do not equate a funding ceiling with actual expenditure.

Do not equate a planned commissioning date with operational status.

Where a conclusion cannot be supported, describe the observed facts
and the remaining uncertainty.

---

## 27. Automated editorial quality assurance

Create automated editorial regression tests.

Suggested location:

tests/test_dashboard_editorial.py

Integrate them with the existing pytest suite so they run automatically
during the weekly GitHub Actions workflow.

Retain the existing tests for numerical accuracy, project matching,
funding integrity, geographical reconciliation and source validation.

Where an existing test explicitly checks wording that this guide
replaces, update its expectation while preserving the underlying
integrity requirement.

Do not weaken tests merely to obtain a passing build.

### Test group A — Backend terminology

Check reader-facing rendered content for prohibited internal terms.

Examples:

- canonical entity
- canonical entities
- latest facts file
- retry-candidates.json
- exact normalised
- rule-assisted same-country
- drawdown fields
- authenticated official workbook
- daily_news
- periodic_report
- unmatched / review
- collection is impaired, not quiet
- in CO2CRC's wheelhouse
- core CO2CRC territory

Perform checks on reader-facing text rather than indiscriminately
searching internal JavaScript variables, machine-readable attributes,
technical data structures or original source titles.

Check dynamically generated content where feasible.

### Test group B — Source identification

Confirm that major indicators include:

- A visible definition
- Unit
- Source
- Reporting date
- Scope or population
- Essential qualification where required

Confirm that source dates are read from the corresponding metadata.

### Test group C — Measurement integrity

Verify that:

- Capture capacity and injection capacity remain separate.
- Design capacity and actual injection remain separate.
- Annual values and cumulative values remain separate.
- Policy targets do not enter project capacity totals.
- CO₂ and CO₂e units are preserved.
- Missing annual values remain missing.
- Unsupported annual performance figures are excluded.
- Annual reporting counts reflect populated annual records.
- Current selected-register totals are clearly identified as partial
  coverage.
- Historical map subsets cannot be presented as global storage.
- Percentages use compatible denominators.

Add a regression test for the Moomba design-capacity issue.

Add a regression test for London Register annual reporting coverage.

Use fixtures or edition-aware assertions so future source updates do
not fail solely because legitimate figures change.

### Test group D — Financial integrity

Verify that:

- Weighted scenarios cannot be labelled committed money.
- Programme ceilings are separate from published awards.
- Awards are separate from expenditure.
- Incomplete disclosure does not become zero.
- Partial award coverage cannot generate a misleading funding
  utilisation ratio.
- Mixed-project expenditure is appropriately identified.
- Supplier contracts do not inflate parent project capital costs.
- Cancelled or withdrawn funding is treated consistently.
- Map financial labels match the figures supplied by the model.

### Test group E — Coverage status

Test at least four scenarios:

1. All scheduled monitoring completed.
2. Scheduled public holidays only.
3. Genuine technical failure on a scheduled monitoring date.
4. A combination of holidays and genuine technical failures.

Ensure scheduled interruptions are explained accurately.

Ensure technical failures remain visible when relevant.

Ensure missing coverage cannot produce an unsupported claim of no news.

### Test group F — Reporting dates

Verify that:

- Publication dates update correctly.
- Comparison periods are not permanently hard-coded.
- The previous successful publication is identified correctly.
- Extended intervals are labelled correctly.
- A repeated same-day build does not corrupt the comparison period.
- A historical rebuild does not use a future edition.
- Source data dates remain distinct from dashboard publication dates.
- Expired editorial overrides are excluded.
- Analytical summaries do not contain ambiguous relative dates.

### Test group G — Map consistency

Verify the initial worldwide summary and dynamic country cards.

Check that:

- Zero and missing data are differentiated.
- Funding labels match funding classifications.
- Storage subsets are correctly identified.
- The historical storage total is absent from current global headlines.
- Map sources and reporting periods change with the selected metric.
- Resetting the map restores an accurate default card.
- Financial scenarios cannot reappear as committed funds through
  JavaScript templates.

### Test group H — Media and evidence classification

Verify that:

- Media tone and project progress remain independent.
- Public opinion is not inferred from media coverage.
- The selected record count and denominator are visible.
- Unknown classifications are presented appropriately.
- Source dates and recording dates are not confused.
- Archive filters retain their functionality.
- Internal enumeration values are translated for readers.

### Test group I — Presentation and accessibility

Verify that:

- All eleven subject areas remain available.
- Existing navigation links work.
- Glossary definitions are accessible.
- Source links remain functional.
- Tables have meaningful headings.
- Important qualifications remain visible without hover.
- The dashboard remains self-contained and usable offline.
- Copyable citation text remains accessible without clipboard access.
- No unintended dependency on external stylesheets or scripts is added.

Use deterministic tests for objectively verifiable requirements.

Do not create brittle tests for subjective writing quality or require
identical wording where multiple formulations are accurate.

Where human editorial judgement remains necessary, produce an internal
review warning with enough context to resolve it.

---

## 28. Implementation and validation procedure

Proceed in the following order.

### Phase 1 — Inspect

Read the existing project instructions, generator code, data model,
curated inputs, dashboard output and tests.

Identify every source of visible dashboard text.

Identify hard-coded dates, figures, labels and editorial commentary.

Identify contradictions between the main dashboard, legacy dashboard
generation layer, extracted map and JavaScript output.

Check the working tree for existing user changes.

Preserve unrelated and pre-existing work.

### Phase 2 — Establish the permanent editorial system

Create the permanent editorial guide.

Update CLAUDE.md with dashboard-specific instructions.

Implement shared editorial functions and terminology.

Update the generators and applicable upstream curated inputs.

Preserve source evidence, retrieval dates and calculation precision.

Document material corrections.

### Phase 3 — Apply section-specific improvements

Implement all applicable changes described in this instruction.

Retain the dashboard's analytical capabilities and working features.

Ensure that each change survives a complete regeneration.

Avoid one-off search-and-replace patches applied solely to index.html.

### Phase 4 — Rebuild locally

Use the project's existing virtual environment and established build
sequence.

Review the actual weekly workflow before choosing command arguments.

Use the correct Melbourne publication date or the explicitly selected
historical test date.

Rebuild relevant generated inputs before generating the dashboard.

The current build sequence includes:

- scripts/build_entity_register.py
- scripts/build_baseline_comparison.py
- scripts/coverage_report.py
- scripts/build_reliability_model.py
- scripts/build_dashboard.py

Respect existing dependencies and source validation.

Do not replace authenticated source datasets with older fallback data.

Do not unnecessarily re-ingest source workbooks if the existing
validated versions remain current.

Rebuild dashboard/index.html locally.

Do not overwrite historical snapshots.

Where snapshot testing is required, use an isolated temporary output or
fixture.

### Phase 5 — Run tests

Run the existing applicable test suite before and after rebuilding.

Use the existing project environment.

For example:

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest tests/ -q

Run the new editorial regression tests.

Investigate failures and correct their underlying causes.

Distinguish pre-existing failures from changes introduced by this
implementation.

Do not suppress genuine data-integrity failures.

### Phase 6 — Inspect the rendered dashboard

Open the regenerated dashboard locally in a browser where available.

Inspect:

- Header and headline indicators
- Coverage status
- Weekly developments
- International deployment comparison
- Selected project register
- Actual storage reporting
- Australia section
- Funding section
- Default worldwide map card
- Individual country cards
- Every map metric
- Policy deadlines
- Technology commentary
- Media classifications
- Archive filters
- Glossary and methodology
- Citation functions
- Narrow-screen layout
- Offline behaviour

Verify that no text is clipped, obscured or excessively dense.

Review the final dashboard as a non-specialist reader.

Check the source code for dynamically generated captions that may
remain hidden during an initial page inspection.

### Phase 7 — Final editorial review

Ask the following questions of every significant indicator.

- Could a journalist quote this number accurately?
- Is its geographical and project coverage obvious?
- Is the reporting period visible?
- Is the unit unambiguous?
- Is the source identifiable?
- Could it be confused with a different economic or physical measure?
- Are important limitations visible?
- Does the wording imply greater confidence than the evidence supports?
- Would a non-executive director understand the implications?
- Does the text sound like a professionally edited publication?

Correct any remaining issues.

### Phase 8 — Report

Provide a concise implementation report containing:

1. Files created.
2. Files modified.
3. Permanent editorial rules implemented.
4. Material data and caption corrections.
5. Changes to automatic weekly generation.
6. Examples of before-and-after wording.
7. Tests executed and results.
8. Remaining source or data limitations.
9. Any items requiring human editorial judgement.
10. Confirmation that the rebuilt dashboard remains self-contained.
11. Confirmation that future unattended weekly builds inherit the
    editorial improvements.
12. Confirmation that no emails were sent, no GitHub workflows were
    dispatched and no historical snapshots were overwritten.

Clearly identify anything that could not be verified.

Do not describe the implementation as complete if known material
contradictions remain unresolved.

---

## 29. Non-negotiable safeguards

Throughout the implementation:

- Preserve the existing analytical integrity of the dashboard.
- Preserve original source data and source attribution.
- Preserve source-specific methodology and reporting periods.
- Preserve numerical calculation precision.
- Preserve distinctions between projects, components and announcements.
- Preserve geographical deduplication.
- Preserve existing funding category separation.
- Preserve existing collection and coverage diagnostics.
- Preserve the project's automated validation architecture.
- Preserve the offline HTML publication model.
- Preserve all unrelated user changes.
- Avoid inventing data, sources, dates or interpretations.
- Avoid changing the meaning of source information for stylistic reasons.
- Avoid removing important qualifications merely to shorten the text.

Where the current data cannot support an accurate reader-facing claim,
correct the data classification, qualify the claim or omit the
unsupported assertion.

Never manufacture certainty.

The guiding editorial standard is:

Every number should tell the reader what it measures, why it matters,
where it came from and what conclusions can reasonably be drawn from it.

Proceed with the complete local implementation and validation.
Do not stop after producing a plan.
