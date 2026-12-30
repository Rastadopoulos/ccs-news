# Handover: dashboard refinement, 30 December 2026

Page: [`dashboard/index.html`](../../dashboard/index.html). It is ready for local review. Nothing was committed, pushed, emailed or dispatched, and no board snapshot was written.

## Measurements

| Browser width | Page height before | After | Change | Header and navigation before | After |
|---|---|---|---|---|---|
| 1440 px | 35,940 | 23,651 | −34% | not measured | 140 |
| 1280 px | 35,940 | 23,651 | −34% | 295 | 140 |
| 768 px | 44,813 | 26,034 | −42% | not measured | 166 |
| 375 px | 65,103 | 35,822 | −45% | 265 | 194 |
| 320 px | 72,865 | 40,040 | −45% | 250 | 194 |

The aim was to halve the page height. It was not reached at any width. The new charts, the week and the country explorer add content, and the library shows 25 documents a page (10 on phones).
The file grew from 1.5 MB to 3.0 MB. The full-report print grew from 41 to 99 pages, because it now opens every table. The executive brief is two A4 pages.

## Evidence

826 documents, of which 304 support figures and statements on the page through 719 recorded claims. The developments archive still has 652 records.

| Type | Documents |
|---|---|
| News and industry sources | 631 |
| Government and regulator sources | 96 |
| Datasets and registers | 48 |
| Operator and company sources | 34 |
| Reports and technical papers | 13 |
| Research papers | 4 |

| Search | Archive before | Library now | Document found |
|---|---|---|---|
| Gorgon | 0 | 6 | Chevron, Environmental Performance Report 2026, p. 83 (PDF page 89), linked to the section 4 injection figure and back |
| Moomba | 2 | 10 | Santos, Third Quarter Report 2026, p. 14; Beach Energy, Annual Report 2026, p. 23 |
| Northern Lights | 8 | 13 | Gassnova annual accounts, Norwegian budget proposal and others |
| London Register | 0 | found by name and DOI | Imperial College London, 10.5281/zenodo.23400216 |
| Bayanov | 0 | 2 | The paper, 10.1016/j.jgsce.2026.205985, and its news coverage |

## Published figures

None changed. The data behind the country map is identical to the starting version. `revisions.csv` has no new entry.
Two links were corrected: the Global CCS Institute reports now open the reports, and one Gorgon link opens the right PDF page.

One fault was found and fixed before it was published. From January 2027 the emissions chart would have used the 2026 row of the Global Carbon Budget, which is a projection.

## Commands and results

```sh
export BUILD_DATE=2026-12-30 PYTHONDONTWRITEBYTECODE=1
.venv/bin/python scripts/build_entity_register.py
.venv/bin/python scripts/build_baseline_comparison.py
.venv/bin/python scripts/coverage_report.py --date 2026-12-30 --window 14
.venv/bin/python scripts/build_reliability_model.py
.venv/bin/python scripts/build_dashboard.py
.venv/bin/python -m pytest tests/ -q        # 488 passed (420 before this work); run here in eight parallel parts
```

| Verified | Result |
|---|---|
| Repeat build | The page is identical. Only the time stamp in the coverage and summary files differs |
| Next editions, rehearsed in separate copies | 2 January and 6 February 2027 build, and pass the same tests |
| Widths 1440, 1280, 768, 640 (200% zoom), 375, 320 | No sideways scrolling, with details closed or open |
| Citations | Both kinds copy without moving the page. With copying blocked, the text is shown and selected |
| Reference files | 826 entries in CSV, BibTeX and RIS with the same identifiers, read back with `pybtex` and `rispy`. The Gorgon search gives six in each |
| No result | Downloads are switched off |
| Keyboard, Back, links into closed details, scripts off | Pass |
| Offline | No outside requests and no console errors |

## Files

- New scripts: `dashboard_opening.py`, `dashboard_charts.py`, `dashboard_explorer.py`, `dashboard_library.py`.
- Changed scripts: `reliability_dashboard.py`, `dashboard_design.py`, `dashboard_evidence.py`, `dashboard_editorial.py`, `build_dashboard.py`, `ingest_gccsi_2026.py`.
- New curated files: `evidence-documents.csv`, `gccsi-history.csv`, `weekly-developments.csv`. Changed: `edition-briefs.csv`, `technology-briefs.csv`, `performance-projects.csv`, `NOTES.md`.
- New model files, written by the build: `evidence-documents.csv`, `evidence-links.csv`, `evidence-report.json`.
- New tests: `tests/test_library_and_explorer.py`. Three earlier test files follow the approved wording and check the same things.
- Guides: maintainer guide, editorial guide, methodology, scope, source inventory and `docs/reliability-operations.md`.
- Here: `before-*` and `after-*` screenshots at 1280 and 375 px, and `executive-brief-a4.pdf`.

## Limits

- **Reports that could not be read:** Global Status of CCS 2019, 2021, 2022 and 2023, and the full 2024 report. The deployment history therefore has three points, 2024 to 2026. The 2020 report uses an older definition. The full 2025 report has no direct link.
- **Datasets still unavailable:** EDGAR and Global Energy Monitor. No comparison by industry is shown.
- **Dates and titles:** 323 of the 826 documents have no recorded publication date, and 19 of the 304 cited have no recorded title. The page and the exports say so. `evidence-report.json` lists them.
- **This week:** two developments were verified for 24–30 December, not three.
- **Later editions:** without reviewed rows, the week is chosen by rule and says that it had no separate review.
- **Small controls:** on a desktop with a mouse, “Cite” and “Used in” in the library are 28 px high. They are 44 px on touch screens.

## Not tested

- Phones and tablets themselves, Safari, Firefox and screen readers. The checks used Chromium at set sizes.
- Python 3.12, which the weekly workflow uses. Python 3.9 was used here.
- Import into EndNote, Zotero or Mendeley.
- Printing on paper.
