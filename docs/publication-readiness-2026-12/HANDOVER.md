# Publication readiness, 30 December 2026

Page: [`dashboard/index.html`](../../dashboard/index.html). Everything is local. Nothing was committed, pushed, emailed, published or dispatched, and no board snapshot was written or changed.

## Assessment

**The dashboard is ready for internal review. Four checks and the editorial points below should be settled before it is released publicly.** All eight workstreams are implemented. The 568 tests pass on Python 3.9 and 3.12, and the publication check found no error.

| Workstream | Status | Partly verified or blocked |
|---|---|---|
| 1. Evidence attribution | Completed and tested | 134 pages could not be read. 64 articles are cited through the report that mentions them |
| 2. Evidence search | Completed and tested | – |
| 3. Matched storage comparison | Completed and tested | Only three projects qualify |
| 4. Deployment history | Completed and tested | Reports before 2023 differ in their stages and are left out |
| 5. Opening and weekly selection | Completed and tested | – |
| 6. Printing | Completed, tested in Chromium | Firefox prints the same content but leaves some headings at the foot of a page. Safari's print dialog was not used |
| 7. Later editions and weekly checks | Completed and tested in isolation | A real 2027 report may use a layout that the importer does not know |
| 8. Acceptance | Completed, except the checks listed as not run | See “Checks not run” |

## Do not quote these outside CO2CRC yet

| Claim | Why |
|---|---|
| €1.999 billion for four Dutch projects (2026-Q3#50) | It rests on a quarterly industry report. The Dutch government letter that was read does not give that total |
| The date of the Euronews article (rec-2026-11-26-05) | The publisher's page and the monitoring record give different dates |
| Trade coverage of Norway's role (2026-11-13#04) | The article is no longer at its address and no copy was found |
| Any article marked as known only through a periodic report | The original could not be read. Quote the report, not the article |
| −9.3% stored between 2024 and 2025 as a trend | It covers three projects, 3.2% of the 2024 amount. Quest alone decides its direction |
| 43.6 against 36.2 Mt stored in 2024 and 2025 | 49 entries reported for 2024 and 29 for 2025. It is a gap in reporting, not a fall in storage |
| A$29.4 billion as money spent | It is the published limit of three programmes over several years |

**Decided by CO2CRC on 30 December 2026: keep €3 billion.** The Swedish limit is entered as €3 billion, from the European Commission's press release of 2 July 2024. The notice in the Official Journal (C/2025/353) gives SEK 36 billion. At the rate in use that would make the total A$29.75 billion and not A$29.42 billion.

## Published figures and wording that changed

No headline figure changed. Each correction below is in `revisions.csv` and section 11.

| Subject | Before | Now |
|---|---|---|
| Swiss award, Otelfingen | €41.7 million (A$68.3 million) | Up to CHF 41.7 million (A$73.9 million) |
| Publisher of 199 articles found through reports | Global CCS Institute | The original publisher, or the report where the original could not be read |
| Four articles | Dated in 2026, or with the wrong link | One link corrected. Three articles from 2024 and 2025 are no longer listed as recent |
| Seismic survey, Bonaparte Basin | Over the proposed Bonaparte CCS site | In the Bonaparte Basin. The sources do not name the client |

Also changed: “CO₂ stored” is now “cumulative volumes recorded by the London Register”; the source of the Swedish limit is the European Commission; fixed comments on types of event were removed; Quest's design rate is shown as published.

## Before and after

| | Before | After |
|---|---|---|
| Tests | 488 | 568 |
| Documents in the library | 826 | 832 |
| Documents cited in sections | 304 | 309 |
| Recorded claims | 719 | 756 |
| Archive records | 652 | 652 |
| Missing publication date, all / cited | 323 / 151 | 207 / 127 |
| Missing reading date, all / cited | 611 / 108 | 198 / 28 |
| Missing country, all / cited | 136 / 51 | 114 / 29 |
| Missing title, all / cited | 205 / 19 | 205 / 29 |
| Missing address | 0 | 0 |
| Page height, 1440 and 1280 px | 23,651 | 25,871 |
| 768 / 375 / 320 px | 26,034 / 35,822 / 40,040 | 28,400 / 39,090 / 43,485 |
| File size | 2.99 MB | 3.30 MB |

The number of cited documents without a title rose because headlines written by CO2CRC are no longer shown as original titles. Of the 127 cited documents without a date, 112 are pages that are kept up to date or show none, 11 were read without finding one and 4 are known only through a report.
The page is 8–9% taller because of the storage comparison, the restated history and the Australian explanation.

How the 832 documents are supported: 16 originals read and compared with the statement, 223 reviewed entries, 395 with details read from the page, 134 as recorded only, 64 through a periodic report. The reason and next action for every gap are in `dashboard/data/model/evidence-exceptions.csv`.

## Storage in 2024 and 2025: what was compared

49 entries have a 2024 figure and 29 a 2025 figure. 23 have both, of which 22 are projects and one is a company total. Three are compared: 1.39 Mt in 2024 and 1.26 Mt in 2025. Quest is 70% of the 2025 amount. The other two rose by 7.1%. Including the largest entry left out, Santos Basin, would turn the result into a rise of 34%.

| Entry | Country | 2024 (Mt) | 2025 (Mt) | Decision | Main reason |
|---|---|---|---|---|---|
| Blue Flint CO2 Storage Project | United States | 0.174 | 0.199 | Compared | The 12 monthly amounts add to 173,526 t, which is the register’s figure |
| Quest | Canada | 1.040 | 0.886 | Compared | Shell reports 1,036 kt for the year |
| Red Trail Energy, LLC | United States | 0.173 | 0.173 | Compared | The 12 monthly amounts add to 173,462 t |
| ExxonMobil Aggregate Projects | United States | 3.573 | 7.000 | Excluded: company total | A company total for several sites |
| Aquistore | Canada | 0.024 | 0.038 | Excluded: measure changed | The figure is the difference between two cumulative totals, and the operator’s email did not state a unit |
| Clive Sequestration Facility | Canada | 1.410 | 1.382 | Excluded: method or source changed | The figure is the Alberta Energy Regulator’s total for CO₂ used in oil recovery, rounded to two decimals |
| Sleipner | Norway | 0.050 | 0.005 | Excluded: method or source changed | An interim figure from the operator’s annual report |
| Snohvit | Norway | 0.740 | 0.457 | Excluded: method or source changed | An interim figure from the operator’s annual report |
| DGC Beulah Broom Creek | United States | 1.387 | 1.351 | Excluded: partial year | The state’s monthly record begins in February 2024, so the first year is partial |
| Moomba Carbon Capture and Storage project | Australia | 0.340 | 1.230 | Excluded: partial year | Injection began in September 2024 |
| Barnett RDC Well No. 1 | United States | 0.163 | 0.138 | Unknown: measure not stated | The register does not state what the 2025 figure measures |
| Core Energy Otsego County EOR Operations | United States | 0.277 | 0.057 | Unknown: measure not stated | The register does not state what the 2025 figure measures |
| Daqing Aonan Oilfield | China | 0.040 | 0.040 | Unknown: measure not stated | The register does not state whether the figure is injected or stored CO₂ |
| ENI Ravenna CCS Phase 1 | Italy | 0.025 | 0.025 | Unknown: measure not stated | The register shows 25,000 t for both years and gives no source note |
| Huabei Oilfield | China | 0.026 | 0.026 | Unknown: measure not stated | The register does not state whether the figure is injected or stored CO₂ |
| Liaohe Oilfield | China | 0.013 | 0.300 | Unknown: measure not stated | The register does not state whether the figure is injected or stored CO₂ |
| Ngawha Geothermal Reinjection | New Zealand | 0.128 | 0.128 | Unknown: measure not stated | The register gives no source note |
| Shengli Oilfield | China | 0.966 | 0.970 | Unknown: measure not stated | The figure comes from a survey, and the register does not state what it measures |
| Xinjiang Oilfield | China | 0.033 | 1.000 | Unknown: measure not stated | The register does not state whether the figure is injected or stored CO₂ |
| CO2 EOR Project Croatia | Croatia | 0.200 | 0.700 | Unknown: period or scope | The operator states cumulative totals such as “surpassed 3.3 million tons” |
| Mammoth | Iceland | 0.000 | 0.001 | Unknown: period or scope | The figures come from audit documents |
| Orca | Iceland | 0.001 | 0.001 | Unknown: period or scope | The figures come from audit documents |
| Petrobras Santos Basin Pre-Salt Oil Field | Brazil | 14.18 | 19.61 | Unknown: period or scope | Gross reinjection across a whole basin |

Only 2024 reported (26): Glacier Gas Plant, 30-30 Gas Plant, Booker Field Area, Campo Viejo Gas Processing Plant, Camrick Unit, Dark Horse Treating Plant, Denver Unit / Wasson San Andres Field, Farnsworth Unit CO2 Flood, Hobbs Field, Illinois Industrial Carbon Capture and Sequestration Project, North Burbank Unit, Petra Nova West Ranch, Rangely CO2 Flood, Red Hills Gas Processing Plant, SPG CO2 Bowie Facility, Seminole San Andres Unit, Shute Creek, West Seminole San Andres Unit, Jilin Oilfield, Karamay Dunhua, Yanchang Integrated Demonstration, Qatar LNG, Uthmaniyah Carbon Dioxide Enhanced Oil Recovery (CO2-EOR) Demonstration Project, ADNOC Al Reyadah, Chevron Gorgon, Otway International Test Centre.

Only 2025 reported (6): MOL Szank Field CO2-EOR, Northern Lights, Enping 15-1 Offshore CO2 Storage Demonstration Project, Tuha Oilfield, 44.01 Project Hajar, Sirona Project Moringa.

## Commands and results

```sh
export BUILD_DATE=2026-12-30 PYTHONDONTWRITEBYTECODE=1
.venv/bin/python scripts/build_entity_register.py
.venv/bin/python scripts/build_baseline_comparison.py
.venv/bin/python scripts/coverage_report.py --date 2026-12-30 --window 14
.venv/bin/python scripts/build_reliability_model.py
.venv/bin/python scripts/build_dashboard.py
.venv/bin/python -m pytest -q -p no:cacheprovider tests/
```

| Check | Result |
|---|---|
| Full suite, Python 3.9.6 | 568 passed |
| Weekly workflow in an isolated copy, Python 3.12.14, without its commit and mail steps | Passed before and after the rebuild (567 tests at that time). All 568 passed on the final build |
| Edition of 2 January 2027, same method | 568 passed before and after the rebuild. One event needs reviewed wording (2026-12-29#01) |
| Repeat build | Identical page. Only time stamps in `summary.json` and `coverage/latest.json` differ |
| Python 3.9 against 3.12 | Two rounded capacities differed at first (20.3 or 20.4, 1.1 or 1.2 Mt/year). Rounding was corrected and the pages are now identical |
| Synthetic 2027 report, 120 facilities and 65 Mt/year | +7 (6.2%) and −3 (4.4%) with signed bars, new labels and sources. The values exist only in the tests |
| Publication check | 0 errors, 2 warnings: 127 cited documents without a date, and one address no longer available |
| Chromium 147, automated, at 1440, 1280, 768, 375 and 320 px | No sideways scrolling, script errors, repeated anchors or broken links in the page |
| 200% zoom, emulated at 1280 × 720 | No sideways scrolling |
| Firefox 162, the real browser without a window, at 1440, 1280, 768 and 500 px | Search, return, map, citation and print menu work. No outside request |
| WebKit, the macOS engine that Safari uses, at 1440 to 320 px | The same results. This is not a test of Safari itself |
| Search to claim, source and back | 29 links followed at 1440 px, and repeated at 375 px. Each opened the statement and returned to the same place |
| Citations | Copying works. When the browser refuses, the text is shown and selected |
| Exports | 832 documents in each of CSV, BibTeX and RIS, with the same references. Read by two independent parsers |
| Printing, Chromium | Brief 2 pages, report 14, appendix 177, all A4. The page returns to its state after five prints in a row |

Faults that these checks found and that were corrected: the two rounded capacities; Escape in the print menu also cleared the country chosen on the map; the assessment would have failed or misdescribed a fall in capacity; links to a missing part in rebuilt earlier editions; a shortened address and an unsupported site in the Bonaparte entry.

## Checks not run

- Safari itself. Automating it needs a setting that only the owner of the Mac should change.
- VoiceOver or another screen reader. Names, roles and keyboard use were checked by script only.
- A physical phone or tablet. Widths were emulated.
- Import into Zotero, EndNote or Mendeley. None is installed. A parser accepting a file does not prove that an application does.

## Remaining gaps

- Nine more sources have no date that could be found: the German list of carbon contracts, CO2CRC and Northern Lights annual reports, a Santos 2026 half-year report, ABB, BKV, Energy News Bulletin, Gasworld and Mining Weekly on Pathways. CSIRO refused automated reading.
- The brief's comparison period starts on 25 October 2026, because the last archived board edition is dated 24 October.
- `Definitions, sources and citations` is 32 px high on a phone. That is above the 24 px minimum and below the 40 px used elsewhere.

## Files

- Screens at 1280 and 375 px, before and after: `opening`, `deployment`, `storage`, `australia`, `innovation-fund`, `country-explorer`, `gorgon`. Firefox and WebKit openings are beside them.
- Print samples: `print-brief-a4.pdf`, `print-report-a4.pdf`. The appendix (177 pages, 11 MB) is not stored here. To make it, open the page and choose “Other formats”, then the technical appendix.
- New scripts: `evidence_sources.py`, `refresh_evidence_metadata.py`, `storage_comparison.py`, `dashboard_print.py`, `publication_checks.py`.
- Changed scripts: `reliability_dashboard.py`, `build_dashboard.py`, `build_reliability_model.py`, `_curation.py`, `update_fx_rates.py` and the `dashboard_*.py` modules.
- New data: `curation/evidence-originals.csv`, `record-source-corrections.csv`, `storage-comparability.csv`, `evidence/page-metadata.csv`; `model/evidence-exceptions.csv`, `storage-comparison.csv`, `publication-checks.json`.
- New tests: `tests/test_publication_readiness.py`. Five test files were updated for the new layout.
- Documents: `dashboard/README.md`, `EDITORIAL_STYLE_GUIDE.md`, `METHODOLOGY_APPENDIX.md`, `data/SOURCE_INVENTORY.md`, `data/curation/NOTES.md`.
