# Publication assurance, 31 December 2026

Page: [`dashboard/index.html`](../../dashboard/index.html), edition of 31 December 2026. Everything is local. Nothing was committed, pushed, emailed, published or dispatched, and no board snapshot was written or changed. The [previous handover](../publication-readiness-2026-12/HANDOVER.md) is unchanged.

## Recommendation

**Suitable for supervised external release after CO2CRC has read and approved the reviewed wording.** That means a named person at CO2CRC sends it, knows the list under “Do not quote” and has checked the seven decisions below. It is not ready for unsupervised public release.

| What stands in the way | Kind | Effect |
|---|---|---|
| No person has approved the wording and claim reviews. An AI assistant prepared them | Editorial | Whole page. Must be settled before release |
| Tone of the 62 media items has no second reader | Evidence | Section 9 only. The page says so |
| Dutch, Swiss and Quest figures rest on qualified evidence | Evidence | Those quotations only. The page states each qualification |
| Safari print, VoiceOver, physical devices and reference managers were not used | Platform | Residual testing. No fault is known |

Passing tests do not settle the first two rows.

## Headline values

| | Before | Now | Why |
|---|---|---|---|
| Operating facilities, capacity, construction, recorded storage, programme limits | 113, 68 Mt/year, 56 Mt/year, 421.7 Mt, A$29.4 billion | Unchanged | – |
| Payments on selected US awards | 8.8% of commitments, 26 awards (US$1,458,408,893) | 8.6%, 27 awards (US$1,491,288,176) | Pelican was missing. Payments are the same: US$128,498,948.08 |
| Storage at projects reporting in both years | 1.39 to 1.26 Mt, −9.3% | Withdrawn. Quest −14.5% and two US projects +7.1%, apart | Injected and stored CO₂ were added |
| Empty years in the storage chart | Shown as 0 | “No figure reported” | 28 combinations of year and category |
| Media items | 63 (53 critical, 5, 5) | 62 (52, 5, 5) | One Euronews article was counted twice |
| Four Dutch projects | Awarded €1.999 billion | About €2.0 billion, only as a statement of the Global CCS Institute | Not confirmed from award decisions |

All are recorded in section 11 of the page and in `revisions.csv` (nine new entries).

## Withheld or restricted claims: do not quote these

| Claim | State | Evidence found | What would resolve it |
|---|---|---|---|
| €1.999 billion awarded to four Dutch CCS projects | Withheld. In no total, ranking or export | Quarterly report Q3 2026, pp. 6 and 49. The government letter of 3 July 2026 does not contain it | The award list by project from the Dutch agency |
| Germany commits €5 billion to CCS | Corrected | The round covers several technologies. Two CCS awards, up to €2.65 billion | Nothing further |
| Switzerland *awards* CHF 41.7 million | Now “approves up to” | The programme's notice gives the amount as requested | The signed agreement |
| Quest injected 0.886 Mt in 2025 | Only with “marked unverified by the operator” | Shell's report, p. 16 | The next annual status report |
| Joint fall of 9.3% in storage | Blocked | Mixed measures | Cannot be resolved |
| Global storage fell in 2025 | Blocked | 29 entries against 49. Three US entries without a 2025 figure had 10.9 Mt in 2024, more than the gap of 7.4 Mt | A later edition of the London Register |
| Santos Basin rose by 34% | Blocked | The basis differs between the years | A statement of basis from Petrobras |
| The European Union has a surplus or shortfall of 30 Mt/year | Blocked | A target and applications | Cannot be resolved |
| The balance of US awards is unspent | Blocked | Commitments and payments only | Project accounts |
| Norway's lead role in CO₂ storage | Attributed to the trade article | The article is no longer at its address | A copy of the article |

## Decisions for CO2CRC

1. **Approve the reviewed rows.** `reviewed` dates in the new files mark AI-prepared checks and not approval.
2. **Provide the governance wording.** The page does not state who oversees the Monitor, whether it is peer reviewed, CO2CRC's industry interests or a contact address. No documented evidence for these was found. A drafted oversight table was stopped by the assistant's safety check and was not added. Section 9 does say that AI assigned the media tones and that nobody checked them.
3. **Arrange a second reading** of the 62 media items and six themes. Until then no count by theme is published.
4. **Confirm the nine featured projects** and the reasons in `performance-projects.csv`.
5. **Decide whether the live daily routine should change.** Its prompt was not touched. New instructions for the weekly review are in [`weekly-dashboard-review.md`](../routine-prompts/weekly-dashboard-review.md).
6. **Gorgon:** the share is 26.3% in tonnes and about 23.2% from the volumes in the same report. The page uses tonnes. Chevron could explain the difference.
7. **Accept or shorten the length.** The report prints on 16 pages against a target of 10 to 15. The page is 14% longer at 1440 px and 20% at 375 px.

The Swedish limit stays at €3 billion, as decided on 30 December. The legal notice (C/2025/353, SEK 36 billion) is now named on the page.

## Requirements

Tests are in `tests/test_publication_assurance.py` (54) unless another file is named.

| Requirement (section of the brief) | Implementation | Test or artefact | Status | Limitation |
|---|---|---|---|---|
| 2.1 Missing is not zero | `ingest_london_register.py`, `dashboard_charts.py`, `dashboard_figure.py` | [Years and categories](data/storage-years-and-categories.csv); tests of 28 empty cells, true zeros, small amounts | Done | Reasons are known only where a source gives one |
| 2.2 Dutch claim | `record-statements.csv`, `claim-reviews.csv`, `publication_checks.py` | Test of every output, including hidden rows and data in the page | Done | Amount still unconfirmed |
| 2.3 Comparable measures | `storage_comparison.py`, `storage-comparability.csv` | [Decision for each entry](data/storage-2024-2025-decisions.csv) | Done | Three projects only |
| 3.1 Headlines | `record-statements.csv`, applied when records are loaded | Tests of Germany, Switzerland, Norway | Done | Archive titles stay as recorded |
| 3.2 Dates and duplicates | `_curation.reconciled_date`, `refresh_evidence_metadata.local_day` | [Date decisions](data/publication-date-decisions.csv) | Done | One record open (C&EN) |
| 3.3 Document against claim | Five evidence states | Metadata-only document cannot support an amount | Done | 134 pages could not be read |
| 4 Editorial standard | `dashboard_figure.py`, style guide | Tests of layout, caption length and units | Done | – |
| 5 Opening, About, week | `dashboard_opening.py`, `reliability_dashboard.py` | [Screens](screens/) | Done | Governance text outstanding |
| 6 Deployment charts | `dashboard_findings.py`, `dashboard_charts.py` | [Findings](data/findings.json), [charts](charts/) | Done | – |
| 7 Project selection, watchlist | `performance-projects.csv`, `watch-projects.csv` | Selection tests: order, added profile, removed measure | Done | CO2CRC to confirm the selection |
| 8 Australia | `dashboard_evidence.py` | `screens/australia-*` | Done | Gorgon tonnes and volumes differ |
| 9 Programme limits, US payments | `_funding.py`, `us-award-scope.csv` | [Award table](data/us-award-inclusion.csv); fixtures for 26 awards and 8.8%, and 27 and 8.6% | Done | Decatur has no payment figure |
| 10 Map, policy, technology, media | `dashboard_explorer.py`, `technology-briefs.csv`, `media-concerns.csv` | 12 map layers checked | Done | Themes are a reading and not a count |
| 11 Library, downloads, print, access | `dashboard_library.py`, `dashboard_print.py`, `dashboard_design.py` | [Print files](print/), [charts](charts/) | Done, report one page over | See checks not run |
| 12 Weekly builds | Findings, expiry dates, refused edition, weekly instructions | Rehearsals for 2 and 30 January 2027 | Done | Live daily prompt unchanged |
| 13 Acceptance | This folder | Results below | Done, except the checks listed | – |

## Source and date exceptions

| | Before | Now |
|---|---|---|
| Documents in the library / cited | 832 / 309 | 833 / 325 |
| Claims recorded | 756 | 802 |
| Exceptions: title, reading date, publication date | 205, 198, 104 | 205, 198, 89 |
| Documents without a date, all / cited | 207 / 127 | 208 / 128 |
| Documents without a title, all / cited | 205 / 29 | 205 / 33 |

The cited totals rose because more statements now name their source.

**87 records had a date that differed from the publisher's page. 86 are resolved and one is open.** 23 of them support a statement on the page.

| Cause | Records | Treatment |
|---|---|---|
| One day apart | 70 | Publisher's date. The times were read again: in most cases the record had the following day |
| The day a report was found, 2 to 80 days late | 16 | Publisher's date |
| The page shows a later date than the recording | 1 | Recorded date kept. C&EN shows 12 October and its data 16 October |

A late check found that some pages give their time in UTC. Of 61 pages from publishers in distant time zones, six had the wrong day, including a Santos release that I had changed to 19 May. It is dated 20 May 2026 in Australia. The reader of page dates now uses the publisher's own zone.

## Checks

| Check | Result |
|---|---|
| Full suite, Python 3.9 and 3.12 | 622 passed on each. 568 before |
| Seven earlier faults put back into copies | All caught |
| Four builds with different hash seeds | One identical page and evidence set. They differed at first, because of an unordered list |
| Weekly workflow in an isolated copy, for 2 and 30 January 2027, without commit, push or mail | Passed. An event of 25 December was repeated as news in January. Corrected |
| Chromium at 1440, 1280, 768, 375, 320 px and 200% zoom | No sideways scrolling, script error, repeated anchor, broken link or outside request |
| Firefox 162 at 1440, 1280, 768, 500 px. WebKit at 1440 to 320 px | The same |
| Keyboard, 140 stops at 1440 and 375 px | All named, with visible focus. “Definitions, sources and citations” is now 42 px high (32 before) |
| Downloads | 38 chart files and 81 tables opened. PNG is 2,400 px wide, and SVG is valid without outside links |
| Citations | 833 BibTeX, 833 RIS and 833 CSV rows read by a parser. A search for Gorgon gives 6 in each |
| Print, Chromium and Firefox | Brief 2 pages, report 16 (22 at one stage of this work), appendix 184 and 185. The same with a filter on and when repeated, and the page returns to its state |
| Reader test: 12 main charts cropped with caption | 11 passed at first. The annual storage chart did not state its unit. Corrected, with a test |
| Page height, 1440 / 375 px | 25,871 / 39,090 before, 29,613 / 46,995 now |
| File size | 3.30 MB before, 3.48 MB now |

### Not run

- **Safari itself**, including its print dialog and offline use. Automating it needs a personal device setting. WebKit is its engine and not the application.
- **VoiceOver** or another screen reader. Names, roles and focus were checked by script.
- **A physical phone or tablet.** Widths and zoom were emulated.
- **Import into Zotero, EndNote or Mendeley.** None is installed. A parser that accepts a file does not prove an import.
- **A real 2027 report from the Global CCS Institute.** Only an invented one was used, inside the tests.

## Sources still to confirm

- Northern Endurance Partnership: start-up in 2028 (January 2026) or 2029 (October 2026). The later statement is used.
- Stockholm Exergi: two news items of November 2026 were seen in a list and not opened.
- CarbonNet: no evidence that the two declarations were lodged.
- 128 cited documents have no date that could be found. Most are live databases and project pages. Reasons and next actions are in `dashboard/data/model/evidence-exceptions.csv`.
- California SB 614: its date of 1 July 2026 has passed, and the outcome is unconfirmed.

## Files and commands

- `screens/`: nine views at 1440 and 375 px, before and after where the view existed. `charts/`: five charts as PNG and SVG. `print/`: brief and report. `data/`: the tables linked above.
- The appendix (184 pages, 6.6 MB) is not stored here. Open the page, choose “Other formats”, then “Full report and technical appendix”.
- New scripts: `dashboard_figure.py`, `dashboard_findings.py`. New curated files: `claim-reviews`, `record-statements`, `watch-projects`, `media-concerns`, `missing-data-reasons`.
- Updated documents: editorial guide, methods, source inventory, curation notes, operating instructions, both README files and the weekly instructions.

```sh
export BUILD_DATE=2026-12-31 PYTHONDONTWRITEBYTECODE=1
.venv/bin/python scripts/build_entity_register.py
.venv/bin/python scripts/build_baseline_comparison.py
.venv/bin/python scripts/coverage_report.py --date 2026-12-31 --window 14
.venv/bin/python scripts/build_reliability_model.py
.venv/bin/python scripts/build_dashboard.py
.venv/bin/python -m pytest -q -p no:cacheprovider tests/
```
