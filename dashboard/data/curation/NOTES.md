# Curated datasets — what they are and how to read them

The CSVs in this folder are the **source of truth** for everything on the dashboard that is
curated rather than extracted from the news corpus. The dashboard build reads them directly; there
is no JSON copy to keep in sync.

They are maintained programmatically. This file holds the part that cannot fit in a spreadsheet
row — what each column means, where the numbers came from, and what is knowingly missing. **When a
dataset changes in a way that changes what its numbers mean, update the relevant section here in the
same commit.** A figure without its caveat is worse than no figure.

Two datasets deliberately stay as JSON in the parent folder: `storage-baseline.json` (a
reconciliation waterfall and two labelled series — not a table) and `reference-baseline.json`
(nested global and regional blocks). Their caveats are rendered into the dashboard itself rather
than being maintainer notes.

**A blank cell means "not stated by the source", never zero.** The dashboard depends on this
distinction throughout: a country with no published drawdown figure must not render as having drawn
down nothing.

## Reliability v2 entity and baseline conventions (2026-08-03)

- `entity-seed.csv` is the curator-owned identity layer. Stable IDs and exact aliases control event
  crosswalking. Add an alias only with source support; ambiguous matches stay in
  `dashboard/data/entities/crosswalk-review.csv`.
- `dashboard/data/entities/capacities.csv` is the only additive local project-capacity table. Article
  values remain evidence. Capture, transport, storage injection, utilisation, removal purchase,
  policy target and cumulative resource bases are incompatible unless explicitly compared.
- The London Register 2026 edition (15 October 2026) is in use: 70 entries, 421.712714 Mt for 1996–2025. The last year is
  incomplete, so annual performance is shown for 2024: 43.583409 Mt from 49 entries. The other 21 are blank in the workbook and stay blank.
- `storage-baseline.json` no longer feeds the page. It is kept as the record of the July 2026 reconciliation.
- The authenticated IEA 2026 workbook is the primary companion baseline: 1,110 named project/component
  rows with announcements through February 2026. Exact curated aliases may map automatically; substring
  and same-country candidates stay in `baselines/iea/crosswalk-review.csv`. Never infer identities from
  country/stage/capacity alone. The 422-row explorer JSON is retained only as a fallback source.
- GSR 2026 provides the global totals and complete operating and construction lists, which feed the map.
  National strategy status is from GSR 2025, the newest report that maps it, and is labelled with its year.
  Projects in development come from the IEA database and carbon prices from `carbon-prices.csv`.
- Physical project geography controls additive regional totals. Organisation headquarters is not a
  substitute. EU-wide records occupy an explicit bloc bucket.
- A blank payment or drawdown means unpublished, not zero. No total of awards is made.

---

## funding-programmes.csv

Standing government programmes that can support CCS. It exists because the news records are a rolling window, so a commitment made
earlier is invisible to them. The UK's £21.7bn programme of October 2024 once showed as A$8.8m for that reason.

Rebuilt on 2026-12-30 from primary documents where they could be read. `scripts/_funding.py` checks and adds the rows.

| Column | Meaning |
|---|---|
| `programme_id`, `parent_id` | Permanent identity. A new name keeps its ID. A programme that sits in another, wholly or partly, has a parent and is never added. |
| `amount`, `qualifier` | The published whole-of-programme amount in its own currency. **Not annual.** |
| `amount_basis` | `published limit`, `budget estimate`, `indicative estimate`, `proposed` or `no published limit`. |
| `ccs_amount`, `ccs_share_basis` | The part for CCS, filled in only when a source publishes it. |
| `limit_group`, `limit_reason` | Whether it is added, and the reason readers see. Only `dedicated` is in the CCS total. |
| `scope` | `ccs-specific` or `ccs-eligible`. It counts programmes. It does not decide what is added. |
| `public_note` / `note`, `quote` | The first is printed on the page. The others never leave this folder. |

### What changed on 2026-12-30

The published A$127.7bn (11 programmes) and "at least A$12.4bn" of awards were withdrawn. Old rows in A$ billion:

| Programme | Old limit | Old award | Now |
|---|---|---|---|
| UK Track 1 | 42.3 | – | Listed, not in the CCS total: it also covers hydrogen |
| Japan transition bond | 39.8 | – | Not added: CO2CRC's estimate (20% of US$130bn); the report says no proceeds had gone to CCS |
| US carbon management | 19.1 | 3.4 | 18.2 in the CCS total, from Public Law 117-58. Awards include projects in negotiation |
| US air capture hubs | 5.4 | 1.8 | Not added: inside the row above, so it had been counted twice |
| Sweden | 5.0 | – | 5.0 in the CCS total |
| Germany | 4.4 | 4.4 | Two award ceilings, now in `funding-decisions.csv`. The €5bn round is a separate, mixed row |
| Denmark | 3.7 | – | 6.4 in the CCS total: the fund, not the one contract within it |
| India | 3.6 | – | Not added: no Cabinet approval found |
| Norway | 2.5 | 2.5 | Not added: a budget estimate. Documented payments are listed separately |
| Flanders | 2.0 | 0.3 | Not added: an intention that depends on a 2028 call |
| 45Q | – | – | No overall limit |

### Known gaps

- **US**: the appropriations are the 2021 amounts. Later cancellations and redirected money are not published as one figure, so what remains for
  CCS is unknown. The origin of the earlier US$12.5bn could not be found.
- **UK**: the £20bn moved to housing in December 2026 was planned future spending and is separate from the £21.7bn. See `funding-notes.csv`.
- **Norway**: payments for 2022–2025 come from two documents with different accounting bases; 2021 and 2026 are missing.
- **Sweden**: the national limit is SEK 36bn. The €3bn that the Commission published is used, which is slightly lower at current rates. Since 30 December 2026 the source is the Commission’s own release (IP/24/3583, 2 July 2024). It replaced a link to a Swedish Energy Agency page that does not state the €3bn. Official Journal C/2025/353 (SA.107009) gives the budget as SEK 36bn. Using it would raise the published total from A$29.4bn to A$29.8bn at the rates of 29 December 2026. CO2CRC decided on 30 December 2026 to keep €3bn.
- **Germany**: it is not confirmed whether each award needs its own European Commission approval.
- **Coverage follows available sources, not a survey.** A country absent here may still have public CCS funding.
- **One day's exchange rates apply to every amount** (see "Exchange rates" below). They order amounts against each other and are not budgeting figures.

## funding-decisions.csv

Selections, awards, contracts and payments, one row each. `stage` is `allocated`, `selected or negotiating`, `awarded`, `contracted` or `paid`.
`amount_type` is `ceiling`, `payment` and so on; the build rejects a ceiling marked as paid. `included_in` points to a wider decision. The rows are
never added together.

## funding-notes.csv

How the four UK figures relate. Shown under the funding table.

---

## funding-enrichment.csv

One row per money-carrying record in the news corpus, answering three questions the extraction
schema never asked: **who is paying**, **what the figure actually measures**, and **over what
period**. Keyed by `record_id`.

Without this, figures that are not CCS funding reach the funding totals. All of the following were
found in the live corpus.

| `basis` | Meaning |
|---|---|
| `government-funding` | A public grant, subsidy, contract-for-difference or tax-credit pot. The default meaning of "funding". |
| `private-investment` | Corporate capex, venture rounds, bank facilities, corporate programmes. |
| `project-capex` | Total build cost of a named project. Real CCS money, but a cost, not an award. |
| `supplier-contract` | Payment for goods or services *inside* a project. Already in that project's capex — counting it separately double-counts. |
| `market-aggregate` | An economy-wide or sector-wide total. Not a CCS commitment. |
| `not-ccs-funding` | A lawsuit value, an emissions budget, a merger synergy target. |
| `cancelled` | Money withdrawn or redirected. A negative signal, never summed into positive totals. |

`ccs_scope` applies to `government-funding`: `dedicated` (for CCS), `mixed` (open to other uses, whole amount, never in a CCS total) or
`proposed` (not approved). `programme_id` names the programme it belongs to. `decision_stage` is the latest stage the source supports.
**`public_note` is printed on the page; `note` never is.**

`funder_type` is `government` / `private` / `mixed` / `none`. **Do not infer it from `org_types`** —
a government can announce money a company will spend.

`duplicate_of` links a record to the commitment it re-reports. Its amount is removed from all totals
while the record itself stays, because the news did happen.

### Four briefing days restored, 2026-12-30

- The facts files for 3 and 7 August and 7 and 16 September 2026 had stayed on routine branches. They are now in
  `audit/`, unchanged, and add 10 news items.
- 4 June 2026 never had a facts file. One was written on 2026-12-30 from the published briefing text, with four of
  its six stories. The other two were already held: the Northern Lights carrier (`2026-06-05#01`) and the State of
  CDR report (`2026-06-03#04`). Item numbers follow the briefing, so #01 and #03 are missing on purpose.
- `2026-09-16#03` (Dotz Nano, €600,000) is a `supplier-contract`, so it is not counted as CCS funding.
- `2026-Q3#42` was removed from the Q3 quarterly file: `2026-09-16#01` reports the same Alfa Laval contract, with
  a date and a link.
- `2026-06-25#02` was removed from `facts-backfill.jsonl` by curator decision (2026-12-30). It repeated the State of
  Carbon Dioxide Removal report, 3rd Edition, already recorded as `2026-06-03#04`. The 25 June briefing keeps the
  item, including its figures of about US$11.5bn committed and 18.1 Mt CO2e a year of capacity.
- An earlier `radar` mention no longer hides a later fresh record of the same story. That rule had hidden the June
  2026 Drax permit consultation (`2026-06-24#01`).

### Known gaps

- **The overlay only covers records reviewed to date.** Money arriving afterwards is counted in full
  until classified. Every build prints the backlog, the dashboard shows a banner while any exists,
  and a test fails if the queue is non-empty.
- **Duplicate detection is manual.** The daily corpus and the GCCSI quarterlies describe the same
  events in different words, so automatic headline dedup catches none of them. Confirmed live cases:
  the Pathways Alliance network (C$16.5bn / C$16bn, now re-reported a **third** time in Aug 2026 as
  the group set a mid-November fiscal-terms target), India's CCUS scheme (₹20,000cr / ₹19,700cr), and
  Spain's PERTE round where a €119m award is a *subset* of a €319m total.
  The UK government's Climeworks DAC credit purchase was also reported twice (£783,749 on 30 Sep,
  ~US$1m on 12 Oct 2026); counted once, at the earlier record.
  Enfinium's £200m Parc Adfer retrofit was reported three times (5 Oct, 2 Nov, 6 Nov 2026).
- **One duplicate link is a judgement, not a stated fact.** Captura's "over US$20m" (3 Dec 2026) is read
  as including its US$12.5m June round, so up to ~US$7.5m of new money goes uncounted.
- **German carbon contracts are counted once among announcements, at `2026-05-28#03`.** That record now carries the €2.65bn
  awarded to Holcim and Schwenk instead of the €5bn round budget it was reported at, and Holcim's own
  record (17 Dec 2026) is its duplicate. `duplicate_of` also removes the record's capacity, so
  Lägerdorf's 1.2 Mtpa is missing from the news-derived capacity totals.
- **Periods are only recorded where the source states one**, which is the minority of records.
- **CDR adjacent to geological storage is carried, not excluded.** Biochar, mineralisation and
  enhanced-weathering venture rounds and CDR offtakes (NoviqTech, Captura, Mafix, Vaulted Deep, 44.01, Arca) sit in the totals as
  `private-investment`, because the corpus collects them and `not-ccs-funding` is reserved for money
  that is not carbon funding at all. The consequence is that the private-investment total is a
  carbon-management figure, slightly wider than geological CCS. Say so in the row's note.
- **`project-capex` sometimes covers more than the CCS.** BP's Tangguh Ubadari is carried at its
  US$7bn whole-scheme cost, but that pairs a gas development with enhanced gas recovery and CO₂
  storage — the CCS-specific share is not broken out and the figure therefore overstates it. Where a
  capex figure bundles CCS into a larger development, say so in the row's note. Where CO₂ handling is
  only incidental, the figure is excluded as `not-ccs-funding`: Papua LNG's US$13.85bn covers a whole
  LNG project with one reservoir-CO₂ reinjection well.

---

## project-locations.csv

Map coordinates for the CO₂ storage projects in `storage-baseline.json`. The `project` column must
match a project name in that file **exactly**. The map now uses `register-sites.csv`; this file still supplies the place names in section 4.

**Coordinates are indicative, not surveyed.** They locate the storage site (or, where noted, the
capture plant) to roughly the nearest field or town. The map renders about 40 km per pixel at the
equator, so errors of a few tens of kilometres are sub-pixel and do not affect what the map shows.
**Do not reuse these for anything needing real positional accuracy.**

---

## gccsi-countries.csv

Per-country CCS facility counts, capture capacity, national strategy status and headline carbon
price. **Generated** — rerun `scripts/gen_gccsi_countries.py` against the report PDF rather than
editing by hand.

The map no longer uses this file's operating, construction or `capacity_mtpa` columns: those come from the
latest report in `baselines/gccsi/`. Since 30 December 2026 it supplies only the strategy status. Its counts of projects in
development and its carbon prices are from 2024 and are not shown. `edition`, `policy_edition` and `carbon_price_edition` say which report each came from, and the
dashboard prints them wherever they are older than the latest report.

Counts and capacity in this file are parsed from the Global Status of CCS 2024 Section 5.0 Facilities List
(pp.57-79), the report's only full-coverage country-level dataset. The parser locates that table by
its column header rather than by page number, so a repaginated edition still works.

`capacity_mtpa` is **nameplate capture capacity as designed**, not tonnes captured or stored. For
measured injection see the Imperial College series in `storage-baseline.json`. The two must never be
added together or used interchangeably.

### Validation

Parsed totals are checked against Figure 3.1-4 (p.15), where the report states its own top-five
country counts: United States 276, United Kingdom 65, Canada 58, China 25 all reconcile exactly.
A facility is counted for its first-listed country.

### Known gaps

- **Norway parses to 27 against a stated 26.** The difference is in the source: Norway carries both
  a "Havstjerne Storage" entry and a "Wintershall Dea Havstjerne" entry at different stages, which
  the summary figure appears to treat as one project. Left visible rather than adjusted to match.
- **The source spells the United Kingdom two ways** — "United Kingdom" and, on p.70, "United
  kingdom". They are folded together; without that the UK total comes out one short.
- **Values in the Country column that are regions** ("Northern Europe") are excluded rather than
  rendered as a country.
- **Capacity is missing for facilities listed as "Under Evaluation" or as transport-and-storage
  only** (which have no capture capacity by definition). A country's capacity therefore understates
  its facility count; do not divide one into the other to infer an average project size.
- **Nameplate vs actual.** The report lists Chevron Gorgon at 4 Mtpa capture capacity (p.57) while
  its own regional chapter says ~1.6 Mtpa is actually stored (p.42). Both are the source's figures.
- **Internal inconsistency in the source.** Qatar's Ras Laffan is 2.1 Mtpa in the regional chapter
  (p.54) and 2.2 Mtpa in the facilities list (p.57). The facilities-list figure is used throughout.
- **Petrobras Santos Basin** is listed at 10.6 Mtpa capture capacity but the regional chapter reports
  13 Mt injected in 2023 — injection includes reinjected produced CO₂, so it can exceed capture
  capacity.
- **National strategy status covers Europe only** (GSR 2025 map, p.22, read by eye from an enlarged copy). Asia-Pacific, the Americas and the Middle East have substantial CCS
  legislation described in prose — Japan's CCS Business Act, South Korea's CCUS Act, Indonesia's
  Presidential Regulation 14/2024, Brazil's Fuels of the Future law — but the report applies no
  comparable classification to them, so none is invented. A blank `policy_status` means **not
  assessed**, not "no policy".
- **A reading worth a human sense-check.** The 2025 map shows **Iceland** as "no strategy", while the 2024
  report's text (p.46) lists it among countries that "adopted strategies and roadmaps". Shown as the map
  has it.
- **`carbon_price` is strictly a price or per-tonne rate.** Funding pots live in
  `funding-programmes.csv`; mixing them in here once made the UK's card read "Carbon price: £21.7bn
  over 25 years", which is a category error.

## stage-changes.csv

**All 24 rows were reviewed on 2026-12-29 and confirmed by the curator on 2026-12-30: 9 included, 15
excluded.** The dashboard uses only rows marked both `include` and `reviewed`. Such a row supplies the
archive's "Project progress" label and can fill a key development card. (An earlier version of this note
said every row was still `draft`; that was wrong.) It replaces the "advancing / slipping" headline, withdrawn on 2026-12-29 because the keyword matcher behind it counted targets,
risks and unrelated wording as stage changes ("EU Commission" became commissioning).

- `proposal`: `include` = the record supports the stage change; `check` = it needs a decision or a
  better source; `exclude` = the matcher produced a signal, but no stage change happened.
- `review_status`: a new row starts as `draft` and becomes `reviewed` only when a person confirms it.
- Heidelberg Edmonton (`2026-08-24#06`) is included but has no archive label: its briefing item was tagged
  `radar`, and the archive leaves those items out.
- Recheck Carbon TerraVault I (`2026-11-05#02`): the linked headline reports a forced temporary shutdown,
  while the exclusion rests on a CalMatters report of 2026-11-05 that is not linked in the file.
- Covers only events already mapped to the 33 registered projects. Known gap: other projects, such as
  Bonaparte (entered FEED, October 2026), are not in the register, so their changes are absent.
- Blank `effective_date` or `source_url` = not stated in the record.

### Register corrections, 2026-12-29

- **BKV**: the old "East Texas" entry described the two sites that started in 2026, Eagle Ford (0.090
  Mtpa) and Cotton Cove (0.032). They now have their own entry. `us-bkv-east-texas` stays for the real
  East Texas project (up to 0.07 Mtpa, internal FID December 2025, due H1 2027), which the GCCSI list
  already points to. That is why the register went from 30 to 31.
- **ACCSION**: moved from FID to `in development (pre-FID)`, a stage added for projects whose sources
  report neither an FID nor an engineering stage. Its state-aid contract is not an FID.
- **Xingzichuan**: moved to operating, and from capture to injection capacity, because its CO2 is
  captured at Yulin, about 150 km away. The start year (2023) is medium confidence: press in late
  December 2023 said start-up was imminent, and a later journal search extract gave December 2023.
  Sources in 2024 give the site 0.36 Mtpa, probably including an earlier 0.10 phase; 0.26 is kept.
- **Carbon TerraVault I**: stage unchanged. The November 2026 ruling against the county approval was not
  final and injection was reported as continuing. Recheck; a final judgment could suspend it.
- **Heidelberg Edmonton** (new, suspended, 1.0 Mtpa planned): put on hold in August 2026, not cancelled.
  Its news had been matched to Shengli in China through the generic alias "1 mtpa ccus project", now removed.
- **L10-CCS** (new, permitted): its capacity is blank on purpose. The permit allows up to 5 Mtpa, but
  L10 is a storage site for Aramis, whose 22 Mtpa is already counted. No FID yet; first injection 2030-31.
- **HyNet Protos**: expected start corrected from 2028 to 2029. Construction began in October 2025.
- **Meadowbrook**: start corrected from 2026 to 2025. The 0.5 Mtpa is the licensed Phase 1 maximum;
  actual injection is not published, and the first CO2 came from a small direct air capture plant.
- **Myrtle**: left out of the stage-change list by curator decision, though still operating in the
  register. In June 2026 the company planned to raise US$50m by year end; no completion was found by
  2026-12-29. Recheck.

### GCCSI update, 2026-12-29

- **Global baseline is now GSR 2026 (31 July 2026)**: 113 operating facilities at 68 Mtpa and 59 in
  construction at 56 Mtpa. GSR 2025 had 77 at 64 and 47 at 44. Compare facility counts with care: new
  projects are smaller, and transport and storage sites count as facilities with no capture capacity.
- **Moves after the cut-off** (Yara Sluiskil, Greensand, Nucor and Baden to operating; Origins to
  construction) are recorded but not added to the headline counts.
- **Australia's operating capture capacity went from 4.0 to 5.7 Mtpa** because the 2026 list includes
  Moomba (1.7) as well as Gorgon (4.0). It is a change of source edition, not a new project.
- **The country map now uses GSR 2026** for facilities operating, under construction and operating
  capture capacity, added up from the report's two complete facility lists (`baselines/gccsi/`). A country
  that is not listed has none. GSR 2026 does not list projects in development, so those counts stay
  GSR 2024, as do carbon prices; the country card marks each one "(2024 report)".
- **National strategy status is now read from GSR 2025 (p.22)**, the latest edition with that map.
  Against 2024, the Netherlands and Czechia moved from "no strategy" to "published". Countries with a
  status but no listed facility (such as Czechia and Austria) were previously dropped; they are now kept.
  `reference-baseline.json` stays on the older editions and does not feed the headline figures.
- **Q3 2026 quarterly**: 88 records (`2026-Q3.jsonl`). Items already in the daily corpus were left out
  after a manual check by organisation and event. The report's facility tables were not turned into events.
- **China update, September-November 2026**: 10 records (`2026-Q4-china.jsonl`). The July-August update
  adds nothing beyond the quarterly.
- **Abadi**: GCCSI says construction began in July 2026, but later news has the investment decision still
  pending (government deadline January 2027). Do not read it as FID taken.
- **Cliff Head**: Pilot Energy is in voluntary administration. The project is at risk, not cancelled, so
  the register stage is unchanged. Recheck.

## Editorial files (added 2026-12-29)

These hold wording written or checked by a person. The build never writes prose of its own: when no
entry is valid for the build date it falls back to the recorded summary of the news item, or leaves the
part out. The rules for the wording are in `dashboard/EDITORIAL_STYLE_GUIDE.md`.

### edition-briefs.csv

Reviewed text for "Key developments" and "Recent Australian developments".

- `placement`: `key`, `australia` or `both`. `priority`: 1 is shown first.
- `event_ids`: the news records behind the card, separated by `|`. The card appears only when one of them
  was recorded in the current reporting period. `related_event_ids` are not repeated under "Also recorded".
- `valid_from` / `valid_until`: a hard limit. An expired card cannot come back.
- `why_it_matters` is shown as "CO2CRC analysis". Leave it blank when the evidence does not support one.
- **UK clusters line (`uk-funding-redirect-2026-12`), reworded by the curator on 2026-12-30.** It said later
  clusters "can no longer rely on new government capital", which was too absolute: the Treasury is reported to
  be exploring loans or an equity stake for Acorn. Recheck when the alternative funding arrangements, expected
  early in 2027, are published.

### technology-briefs.csv

Text for section 8. `maturity` and `uncertainty` are required so that a laboratory, modelling or pilot result cannot
read as commercial performance. Entries stop showing after `valid_until`.

- **CSIRO laboratory: `relevance_to_co2crc` is blank by curator decision (2026-12-30).** The line about possible
  collaborative testing was removed. Do not add it back without the curator's approval.
- **Compact seismic sources (`marine-pass`):** "at lower cost" was removed by curator decision (2026-12-30). The
  source reviewed does not establish cost.
- **Diesel generator trial (`kapture-humelink`):** the claim that conventional plants are "difficult to apply" at small scale
  was removed by curator decision (2026-12-30), because no source was given for it.
- **Microbubble trial (`otway-microbubble`):** the curator confirmed the injection volume and dates on 2026-12-30.

### policy-milestones.csv

One row per dated commitment. `classification` is `legally binding requirement`, `government target`,
`government request`, `adopted support measure`, `corporate milestone` or `commercial deadline`. `date_type` is the label beside the date. When `relevant_date` passes, the
page shows `status_after_date`, or "Date passed; outcome unconfirmed" if that is blank. It never assumes the
milestone was met. The build prints a reminder for each passed date and for rows not reviewed for 90 days.

Known gaps: California SB 614 (the state fire marshal's rules were published in July 2026, but the final text was
not read; status is from the regulator's page and an advocacy group), and the EU emissions trading revision
(press report only). Entries come from the news records plus checks of official pages, not from a survey of all CCS policy.

### australia-policy.csv

Short statements on Australian regulation, each with an official source. Recheck when the law or guidance changes.

### facility-performance.csv

Published injection by facility, with its unit, period and qualifier exactly as disclosed. **Actual
performance belongs here and never in `entity-seed.csv`**; the build rejects a seed row with
`actual_annual_mt` filled in. Do not convert CO2e to CO2 or add figures with different periods.

### revisions.csv

Published corrections, shown under "Revisions and corrections". Add a row whenever a figure or statement
in an earlier edition changes for a reason other than new data.

### Corrections made on 2026-12-29

- **Moomba**: `actual_annual_mt` was 1.7, copied from the design capacity ("up to 1.7 million tonnes" a year,
  depending on CO2e availability). Santos reports about 1 Mt CO2e for the 2024-25 reporting year. The value was removed
  and the disclosed figures were put in `facility-performance.csv`. The old source link
  (`https://www.santos.com/news/moomba-ccs-project-stores-two-million-tonnes-of-co2/`) was replaced
  by `https://www.santos.com/moombaccs/`.
- **Gorgon**: destination changed from "associated reinjection" to "dedicated storage", as the London Register
  classifies it. Its 4.0 Mt/year is the GCCSI figure; no Chevron page stating it was found. The IEA lists 3.4 announced and
  1.6 estimated, and the dashboard says so.
- **Programme totals**: programmes with no published total are blank in the model, not 0. (The totals themselves were
  replaced on 2026-12-30; see `funding-programmes.csv` above.)
- **Bonaparte** is still not in the project register. Its move to front-end engineering is published through
  `edition-briefs.csv`.

## Files added on 2026-12-30

### record-geography.csv

The reviewed place of a source record. `scope` is `single`, `multinational`, `global` or `unresolved`. Use the project site, or the responsible country for
policy and licences. `project_name` is the name the source supports. `register_status` is `outside` only when a person has checked that the project
is not in the register, and blank when that is unknown. These rows override the automatic place. A blank `scope` keeps the automatic place
and only adds the project name. Records never reviewed and tagged with several
countries show as "Location under review". Four records are unresolved: `2026-06-26#04`, `2026-08-24#04`, `2026-09-02#02` and `2026-Q3#31`.

### periodic-reports.csv and periodic-record-links.csv

The three Global CCS Institute reports behind 212 records, and the page of each entry. Page numbers were matched to the PDFs by
`scripts/link_periodic_reports.py`. `primary_url` is the article the report cites. It is blank for `2026-Q2#50`, `2026-Q2#87` and `2026-Q3#70`, because
none could be matched. The quarterlies are for members only, so the page links to the publisher's index. 187 entries have no publication date. The
`briefing_date` of these records is the end of the report period, so the page shows the period and not a recording date.

### reader-headlines.csv

Reviewed public wording for lists outside the archive. A record without a row uses the first sentence of its summary, or is left out of the list.

### media-review.csv

Subjects of the media records (`|` between several). `unknown` is allowed. Judged from the title and summary, not always from the full article.

### assessment-points.csv

Dated conclusions for the CO2CRC assessment below the headline figures. The others there are calculated from the data and appear only while their
conditions hold.

### australia-projects.csv

Status, evidence date, next milestone and outstanding approvals. `next_review` triggers a build reminder. CarbonNet rests on a conference
presentation, and its outstanding approvals on a search extract. Browse rests on a republished report.

### facility-performance.csv, second version

Now holds every disclosure as a dated row. The newest reporting period published by the edition date is used.

- **Gorgon**: 1,456,124 t CO2e injected of 5,545,286 t available in 2025–26 (26.3%). This covers July to June. The report summary, with more than 13 Mt since
  the start, covers a year to 9 August 2026.
- **Moomba**: about 1.3 Mt CO2e in 2025–26 comes from Beach Energy, a joint venture partner. It does not say whether the volume is gross. Santos states
  more than 2.5 Mt since September 2024 on a gross basis. The 1 Mt for 2024–25 is a partial first year.

### source-updates.csv

Newer editions of a dataset that are known and not yet used. Normally empty. The weekly monitor finds new editions of the
London Register by itself (`monitoring/latest.json`), and the page says so until the edition is imported. Use this file for a source the monitor cannot read.

### London Register 2026 edition

Imported on 2026-12-30 from https://doi.org/10.5281/zenodo.23400216. The importer stops unless the entries add up to the publisher's totals. Points to know:

- **One entry is not a project.** "ExxonMobil Aggregate Projects" (88.4 Mt) is a company total for several sites. `record_type` marks it. The page therefore says "entries".
- **2025 is incomplete**: 36.2 Mt from 29 entries. The publisher says it should not be read as a full-year total.
- **The publisher revised history.** Shute Creek fell from 101.4 to 3.0 Mt and is now geological storage, with the company total listed separately. Aquistore fell from 3.2 to 0.65 Mt because
  earlier values were cumulative, Jilin from 18.7 to 3.5 Mt, and North Burbank from 10.3 to 6.9 Mt. Santos (Brazil) rose from 67.9 to 87.5 Mt.
- **Oil recovery volumes are not measured alike.** Of 347.2 Mt, 126.3 Mt is net, 112.5 Mt is injected without deducting recycled CO₂, 7.5 Mt is received and 100.9 Mt has no stated basis.
- **Categories.** The register has two types. CO2CRC keeps Qatar LNG as associated storage. Shute Creek and several smaller gas-plant sites also inject CO₂ from gas processing.
  They follow the register's "geological storage" type here, with medium confidence. Someone should confirm that choice.

### register-sites.csv

Positions for the map dots, matched to register names. 28 of the 70 entries have one: 27 reuse a position already in `project-locations.csv`, and the Otway position is new. Leave an entry out when its position is not known.

### carbon-prices.csv

Carbon prices and per-tonne credits, each from a dated official or specialist source. Its columns are explained under “one row per instrument” below. They replace the GSR 2024 values. Review them each quarter.

- **Canada**: the government page could not be opened, so the row rests on a report by the International Carbon Action Partnership.
- **Netherlands**: the 2024 value was the contract price of one project (Porthos) and not a national price.
- **China**: the 2024 value was for voluntary credits. The row now gives the national trading price.

### National strategy status (checked 2026-12-30)

GSR 2025 is still the newest report that maps it. A search found no confirmed change. In September 2026 the Institute still described Poland's strategy as in development.
Reports about Germany conflict: key points of a carbon management strategy were adopted in May 2024, and no later adopted strategy was confirmed.

### Exchange rates

Updated on 2026-12-30 to official rates of 29 December 2026, by decision of the curator. `scripts/update_fx_rates.py` takes them from the Reserve Bank of
Australia. The Nordic currencies and the real come from the European Central Bank, and the dirham and riyal from their fixed US dollar rates. The krona now has a rate.

The earlier set was labelled 30 June 2026 but was approximate, and some of its rates did not match that day's market. The Reserve Bank's rates
for 30 June give A$1.46 per US dollar (1.53 was used), A$1.02 per Canadian dollar (1.12) and A$0.0154 per rupee (0.0179).

A refresh changes every converted amount, including amounts from old announcements, although nothing about the funding has changed. From January 2027 a workflow
(`exchange-rates.yml`) adds a set each Friday, by decision of the curator. Each edition uses the newest set dated on or before it, so rebuilding an older edition gives its original amounts.
The page states the rate date and, when the rates changed since the previous edition, what the CCS-only total would have been at the earlier rates.
Weekly rate changes are therefore not listed in `revisions.csv`. The build prints a reminder when the rates are more than 10 days old.

### display-aliases.csv

Spelling shown for a source name, with the reason. The source files keep the original.

### Corrections to earlier entries

- Two quarterly entries on US coal projects (`2026-Q2#95`, `2026-Q2#09`) describe the same redirected money as `2026-06-05#02` and are counted there.
- `2026-05-25#03` (a European heat auction) does not cover CCS and is excluded.
- `2026-11-02#08` and `2026-11-16#08` look like the same story. Both are kept until someone checks them.

## Files added with the data sources (2026-12-30)

They hold reviewed choices that the datasets in `dashboard/data/sources/accepted/` cannot make. `reviewed` is the date a person last checked the row, and an older edition leaves out later rows.

### performance-projects.csv and performance-gaps.csv

The 16 projects compared in section 3, and seven where no annual figure was verified. `order` 1 to 9 are drawn. `injection_basis` says what the stated rate means:
only `design` can be divided into an annual figure. Quest and the Alberta Carbon Trunk Line have a blank 2025 in the Alberta source, so the register supplies that year.

- The London Register lists Gorgon's financial years, in CO₂e, under calendar years. The page uses Chevron's own periods.
- Register and Alberta figures for the Trunk Line differ for 2023 (1.59 and 1.477 Mt) and 2024 (1.41 and 1.452 Mt). No explanation was found.
- EPA gives small negative amounts for Petra Nova in 2021 and 2022, where the register has zero.

### facility-performance.csv, Boundary Dam rows

Captured CO₂ from SaskPower. `annual_capture`, `quarterly_capture` and `cumulative_capture` are new measures. A year is never the sum of rounded quarters.

### carbon-prices.csv, one row per instrument

It now has 10 rows. `applies_in` lists the countries, separated by `|`. A scheme shared by several countries appears in each. Malta and Liechtenstein have no outline on the map and are not shown there.
`storage_treatment` comes only from local law. “Not reviewed” means that nobody has checked it. No ACCU spot price was found as a number, and Alberta's price was not added.

### us-award-scope.csv

The 28 awards read as CCS, by programme, out of 371 found by keyword. An award that is not in the current database is left out of the page and never shown as zero.
Two large direct air capture hubs were not in the database. The US rows in `funding-notes.csv` show the parts inside the US$12.1 billion limit. They are never added to it.

### storage-readiness.csv and storage-projects.csv

European figures from one Commission report, and announced, permitted and measured amounts for Norway. The groups of projects differ, so no difference between them is calculated.
`parent_id` and `aliases` keep a phase or a new name from becoming a second project.

### research-evidence.csv and technical-reports.csv

Findings in CO2CRC's words, with the evidence type, the limit and what was read (`basis`). `event_ids` links a paper to its news record. `status` records a correction or retraction when last checked.
The IEAGHG rows rest on public overviews. The full reports are for members.

### sector-mapping.csv

Which emissions sector matches which type of capture facility. Only `match` rows can be divided. The one match cannot be used yet, because the EDGAR data could not be downloaded.

### Changes to earlier files

- `policy-milestones.csv`: the US reporting deadline of 10 March 2027 was added.
- No previously published figure changed, so `revisions.csv` has no new entry.

## Files added with the refinement (2026-12-30)

### evidence-documents.csv

The title, publisher, edition, date and address of each document behind a figure, a table or a statement on the page. The build matches a row to a link by `match_urls` or `doi`.
It never joins two documents because their titles are similar or because they share an agency's web page. Two editions of one report are two rows.

- `title_source` says where the title was read. A blank `title` means that it could not be read on the review date. The page then says that the title is not recorded and never fills it in.
- `published` can be a year, a month or a day, exactly as the publisher gives it. Blank means that no date was found.
- Page and table numbers belong to the statement and not to the document. They stay in the file that holds the figure.
- After a build, `dashboard/data/model/evidence-report.json` lists links without a row, missing titles and missing dates.

### gccsi-history.csv

Published totals from the Global CCS Institute, by report. The 2024 stage values are those restated in the 2025 report, and the 2023 facility count was first published as 361.
Only 2024 to 2026 use the same four stages. The 2020 report counted 26 operating facilities under an older definition, so it is not joined to them.
The 2019 to 2024 reports were read later the same day. See the files added for publication readiness.

### weekly-developments.csv

Up to three reviewed developments whose own date falls in the seven days ending on `edition_date`. A row is used only in that edition. `event_date`, `source_date` and the day CO2CRC recorded the event are different dates.
The edition of 30 December 2026 has two, because no third development dated 24–30 December was verified. An edition without rows uses its records that meet the selection rule, and says that they had no separate review.

### edition-briefs.csv, `event_label`

What happened on the event's own date, for example “Announced 14 December”. “Reported” is used where only the date of the article is known.

### Changes to earlier files

- `technology-briefs.csv`: the CSIRO heading now leads with the partnership. The amount and the facts are unchanged.
- `performance-projects.csv`: the Gorgon limits link opens viewer page 89, which is printed page 83. It opened viewer page 83 before.
- The Global CCS Institute reports now link to the reports themselves and not to the publications page. No figure changed.
- No previously published figure changed, so `revisions.csv` has no new entry.

## Files added for publication readiness (2026-12-30)

### evidence-originals.csv

Who published each article, notice or report behind a monitoring record, where the record named someone else. 199 records came from quarterly reports and a China update, which list links to other publishers' pages. The page used to name the Global CCS Institute as the publisher of all of them.

- `level` says how the row was established. `original`: the page was read and compared with the statement. `metadata`: the publisher, title or date was read from the page, but the statement was not compared. `secondary`: the page could not be read, so the periodic report is the source that is cited and the address is only the place it points to.
- `title_from` and `published_from` say where each detail was read. A title is never taken from an address, a summary or a search result. A headline written by CO2CRC is never used as a title.
- `title_translation` is a CO2CRC translation. It is always labelled and never replaces the original title.
- `also_reported_by` keeps the other outlets that a daily record named. The link belongs to the first one only.
- `next_action` says what would close the gap.

`scripts/evidence_sources.py` joins four things and keeps them apart: the original document, the report through which it was found, the CO2CRC record and the statement on the page. A reviewed row comes first, then details read from the page, then the monitoring record. A date that differs from the record by more than one day is listed as a conflict in `dashboard/data/model/evidence-exceptions.csv` and never applied by itself.
That file is for maintenance. It lists every missing or conflicting detail with its reason and next action, and is not published on the page.

`dashboard/data/evidence/page-metadata.csv` holds what `scripts/refresh_evidence_metadata.py` read from public pages. Run the script by hand. It never runs in a build, shows the difference first (`--dry-run`) and can continue after an interruption. Access dates are the days on which a page was read, never the build date.

### record-source-corrections.csv

A correction to the link or date of a monitoring record. The stored record is not changed. `replace` gives the address of an article that supports the event. `older` marks an article published long before it was recorded: it stays in the archive with its true date, and is left out of lists of recent events and of the media analysis.
A search on 30 December 2026 compared the recorded dates with the publishers' pages. Four records are listed. The other differences are in `evidence-exceptions.csv`, unresolved.

### storage-comparability.csv

For every entry of the London Register, whether its figures for 2024 and 2025 can be compared, and why. A project is used only when both years are complete and share a unit, an accounting basis and a stage of the operation. `scripts/storage_comparison.py` calculates the result and the build writes `dashboard/data/model/storage-comparison.csv`. The number of projects is always counted from the rows.
The London Register 2026 marks 2025 as incomplete. A difference between its totals for 2024 and 2025 shows how many entries have reported. It does not show a change in storage.

### Changes to earlier files

- `weekly-developments.csv`: `decision` is `include` or `exclude`. Reviewed rows come first and other eligible events fill the places left, up to three. An excluded event stays in the archive and in section 2.
- `assessment-points.csv`: `placement` is `overview` or `australia`. The row `au-two-constraints` answers “What explains the difference?” in section 4 from the operators' own reports. It does not explain the whole difference between the two projects.
- `technology-briefs.csv`: the Shearwater survey is described as in the Bonaparte Basin. It was described as over the Bonaparte CCS site. The article and the company release do not name the client. The monitoring record of 30 July 2026 names INPEX, and is kept as recorded. The address had lost its last part and was corrected.
- 2026-11-13#04: the article on Norway was no longer at its address on 30 December 2026. No other copy was found, so the statement rests on the monitoring record.
- `funding-enrichment.csv`: `corrected_amount` and `corrected_currency` replace the amount in a record when the original source gives another one. Used once: the Swiss award for Otelfingen (2026-Q2#91) is up to CHF 41.7 million. The quarterly report gave the same number in euros. The Swiss franc was added to the exchange rates, from the European Central Bank's table of 29 December 2026.
- `gccsi-history.csv`: `basis` separates totals as first published from totals restated later. The 2019 to 2024 reports were read, so earlier published totals are now included.
- `evidence-documents.csv`: `title_translation` and `revised` were added. Rows with an id that starts with `data-` name a dataset.
- 2026-Q3#50 gives €1.999 billion for four Dutch projects. The Dutch government letter that was read does not contain that total, so the figure rests on the quarterly report.

## Files added for publication assurance (2026-12-31)

In these files `reviewed` and `evaluated` give the day on which an AI assistant prepared or checked the row. **They do not record a person's approval.** CO2CRC's own review of these rows is outstanding.

### claim-reviews.csv

Statements that need a rule of their own, because an earlier edition had them wrong or because the evidence is weaker than it looks. The build checks every place on the page and in its data against them.

- `assertion`, `population`, `measure`, `period`, `scope`: what the statement would claim.
- `state`: `directly supported`, `calculated`, `reported through another source`, `unavailable` or `conflicting`.
- `permitted_use`: the only way in which it can be published.
- `about` and `pattern` find the statement. `needs` is the wording that must stand beside it, and `never` a source that must not be cited for it. An empty `needs` means that the statement can never appear.
- A statement that breaks its rule stops the build. See “Refused edition” in `docs/reliability-operations.md`.

### record-statements.csv

Reader wording for a monitoring record whose first description said more than its source. The stored record is not changed. `amount` is `withhold` where the amount was not confirmed: it then leaves every total, ranking, map and export.

- 2026-Q3#50, Netherlands: about €2.0 billion is given only as a statement of the Global CCS Institute. The Dutch government letter that was read does not contain it. An award list by project would settle it.
- 2026-05-28#03, Germany: €5 billion is the limit of a round for several technologies. It is not CCS funding.
- 2026-12-17#01, Germany: the two CCS awards are limits of €2.65 billion in total.
- 2026-Q2#91, Switzerland: the project's notice confirms a positive decision and gives CHF 41.7 million as the amount requested. The contract value was not found, so the page says “approves up to” and not “awards”.
- 2026-11-13#04, Norway: the lead role is the trade article's description, not a finding of CO2CRC.

### watch-projects.csv

Projects in the watchlist that are not in `performance-projects.csv`. `reason` says why CO2CRC follows them, `change` the latest documented step and `milestone` what comes next. A date that has passed is never shown as completed.

- Northern Endurance Partnership: a release of 21 January 2026 gave 2028 for start-up, and one of 13 October gives 2029. The later one is used. No explanation was found.
- CarbonNet: its presentation says that two declarations are planned. No evidence was found that the applications were lodged.
- Stockholm Exergi: two news items of November 2026 on its site were seen in a list and not opened.

### media-concerns.csv

Six concerns raised in the classified media records, each with linked examples. `basis` says that the themes rest on CO2CRC's description of the items and that the articles were not read again. No count is published, because one item can raise several concerns and no second reader has checked the coding.

### missing-data-reasons.csv

Why a figure can be missing, with one verified example for each reason. `Unknown` is used where no explanation was found. A reason is never assumed.

### New columns

- `technology-briefs.csv`: `evidence_label` (such as Simulation or Pilot demonstration), `problem` and `next_needed`. The label describes what was done, not how close it is to commercial use.
- `performance-projects.csv`: `featured` and `display_order` choose the projects that are drawn, `selection_reason` and `lesson` say why, `evidence_status` and `evidence_period` describe the evidence, and `not_featured_reason` and `next_evidence` explain the others. The number of projects is always counted from the rows.
- `facility-performance.csv`: `quality` marks a figure that its operator calls unverified. `public_note` is the qualification printed beside the figure, and `note` stays internal.
- `weekly-developments.csv`: `valid_until` is the last edition date on which the wording may be used. An event joins the week by its own date and is not repeated in the next edition.
- `record-source-corrections.csv`: `version` in `action` marks a later record of an article that was revised at one address. `version_of` names the first record and `revised` gives the date of the revision. Both records stay in the archive and share one document. Used for the Euronews article first published on 9 September 2026 and revised on 24 November. It is counted once in the media analysis, which now has 62 items: 52 critical, five neutral and five supportive.

### Publication dates

The date of an article is the publisher's own date. The monitoring date is used only when the page gives none, gives a month, or gives a day after the article had already been recorded, which must be a revision. The recorded date is kept internally with the reason for the change.

- 87 records have a date that differs from the publisher's page. In 66 the record has the day after publication.
- Many pages give their time in UTC. For a publisher in Australia, Asia or Canada that can be the day before or after its own date. `refresh_evidence_metadata.py` now works out the local day. Six pages were corrected on 31 December 2026, among them the Santos release of 20 May 2026. The other pages of this kind were read again and were right.
- C&EN is unresolved in part: its page shows 12 October 2026 and its data 16 October. The first is used.

### Changes to earlier files

- `storage-comparability.csv`: Quest was compared as stored CO₂, although Shell reports the amount injected. Injected and stored amounts are not added, so the joint result of 1.39 and 1.26 Mt was withdrawn. Quest now stands alone at 1,036 kt in 2024 and 886 kt in 2025, and the operator marks the second figure as unverified.
- The register leaves 28 combinations of year and storage category empty. They were drawn as zero and are now blank. Zeros stay where the register gives one: Illinois 2015, Petra Nova 2021 and 2022, and Snøhvit 2021.
- `us-award-scope.csv`: Pelican, `DEFE0032624`, was missing from the accepted snapshot. It was added through `scripts/refresh_sources.py` from the public award record. The 28 awards now all have a match, and 27 have both figures. The Decatur award has no payment figure and is outside the ratio.
- `funding-enrichment.csv`, `funding-notes.csv`, `assessment-points.csv` and `evidence-documents.csv` follow the statements above. No programme limit changed.
- Gorgon: the share of 26.3% uses tonnes. The volumes in the same report would give about 23.2%. The tonnes are used throughout, and the reason for the difference was not established.
