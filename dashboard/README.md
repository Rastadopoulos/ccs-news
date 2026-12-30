# Global Carbon Capture and Storage Monitor: maintainer guide

[`index.html`](index.html) is a self-contained, offline publication for CO2CRC members, directors, policymakers and the wider industry. It leads with official deployment figures, then uses the daily briefing as an evidence stream. Wording follows [`EDITORIAL_STYLE_GUIDE.md`](EDITORIAL_STYLE_GUIDE.md); internal statistical detail is in [`METHODOLOGY_APPENDIX.md`](METHODOLOGY_APPENDIX.md). A news article is never treated as a project-sized commitment.

## How the page is made

- `scripts/dashboard_editorial.py`: labels, number and date formats, definitions, coverage wording, reporting period, citations and the list of internal terms that must not be published.
- `scripts/reliability_dashboard.py`: every section except the map.
- `scripts/dashboard_opening.py`: the figures at the top, the week, the bigger picture, the lead story and the print brief's calculations.
- `scripts/dashboard_charts.py`: every chart. Each one is drawn, tabled, exported and cited from one list of rows.
- `scripts/dashboard_figure.py`: the shared frame of a chart: finding, scope, legend, limitation, source and the PNG, SVG and CSV downloads.
- `scripts/dashboard_findings.py`: the findings behind titles and captions, worked out from the data with a neutral fallback.
- `scripts/dashboard_explorer.py`: the country profiles below the map.
- `scripts/dashboard_library.py`: the evidence index, the source library and the citation text.
- `scripts/evidence_sources.py`: joins reviewed details, details read from the page and the monitoring record for each document, in that order.
- `scripts/storage_comparison.py`: which entries of the London Register can be compared between two years, and the result.
- `scripts/dashboard_print.py`: the three printed forms and their numbered references.
- `scripts/publication_checks.py`: checks on the finished page. An error stops the build.
- `scripts/dashboard_design.py`: colours, type, tables, charts, citations, navigation, printing and the page script.
- `scripts/dashboard_evidence.py`: operating performance, emissions, storage readiness, US and EU awards, and research.
- `scripts/_sources.py` and `scripts/refresh_sources.py`: reading, checking and refreshing the additional datasets. The build itself never uses the network.
- `scripts/_funding.py`: how government support is classified and added up.
- `scripts/build_reliability_model.py`: `compute(day)` works out every table for an edition date. The page uses it directly.
- `scripts/build_dashboard.py`: loads the data, draws the map and writes the page. Its older numbered views are still in the file but are not published.
- `data/curation/`: reviewed wording and curated data. See [`data/curation/NOTES.md`](data/curation/NOTES.md).

"Since the last edition" is worked out from the newest file in `snapshots/` dated before the build. The build prints `! editorial review` lines for anything a person should check.

## The evidence index

While a section is written, every source link and citation in it is recorded as a claim: section, place on the page, statement, page or table, link and calculation. The library is built last, from that list and the event archive.

| File | One row for each | Main fields |
|---|---|---|
| `data/curation/evidence-documents.csv` | reviewed document | `doc_id`, type, publisher or authors, title, edition, DOI, address, other addresses, publication date, period covered, licence, aliases, review date |
| `data/model/evidence-documents.csv` | document in the library | the same, with countries, projects, archive records, corrections and the number of claims |
| `data/model/evidence-links.csv` | claim on the page | `doc_id`, section, anchor, claim, printed page, viewer page, link, calculation |
| `data/model/evidence-report.json` | build | counts, links without a document, missing titles and missing dates |

- A document is identified by its DOI, or by its address without the page number. Editions stay apart. Documents are never joined because their titles are similar.
- The files in `data/model/` are written by the build. Correct a title or date in `data/curation/evidence-documents.csv`.
- `data/curation/evidence-originals.csv` names the publisher of each article found through a periodic report. `data/curation/record-source-corrections.csv` corrects a recorded link or date.
- `scripts/refresh_evidence_metadata.py` reads titles, dates and publishers from public pages into `data/evidence/page-metadata.csv`. Run it by hand, first with `--dry-run`. The build never does.
- `data/model/evidence-exceptions.csv` lists every missing or conflicting detail, why it is missing and what would close the gap.
- The index never feeds a figure. Adding a document cannot change a total, and the archive keeps its own count.
- After each build read `evidence-report.json`. `unresolved_links` and `cited_without_reviewed_entry` should be empty, and a test fails if they are not.

## Keeping the design in weekly builds

The weekly workflow runs the same commands, so it needs no extra step. Without new reviewed rows, the week's section uses records that meet the selection rule and says that they had no separate review. A lead story, chart or profile whose data are missing is left out, not filled in.

### Publication checks

Every build checks the finished page and writes `data/model/publication-checks.json`. If the page is refused, the reasons are in `data/model/publication-refused.json` and the last valid page is kept. See [`../docs/reliability-operations.md`](../docs/reliability-operations.md).

| Result | What it covers |
|---|---|
| Error: nothing is published | A report named as the publisher of someone else's page; a link inside the page that leads nowhere; an anchor used twice; a chart and its citation with different years; a change read into a year that is still being reported; a headline value that differs between displays; a direction beside the opposite sign; a reviewed statement that breaks its rule in `data/curation/claim-reviews.csv` |
| Warning: work for an editor | An undated document; a cited address that was not found when last read; a claim about a place without a country; a link without a reviewed document; a week with unreviewed summaries |

The weekly workflow runs the build before it commits, so an error stops that week's page. The earlier page stays in place.

### Tests

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/test_publication_readiness.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider tests/
```

The first file includes a synthetic 2027 report in which the count rises and capacity falls. Its values stay inside the tests. The page is byte for byte the same on Python 3.9 and 3.12.

## Architecture

```text
daily facts + periodic reports ──► event archive ──► canonical entity crosswalk
                                                     │
official IEA / GCCSI / London baselines ─────────────┼──► reliability model ──► dashboard
funding programme + event curation ──────────────────┘
```

Key generated datasets:

- `data/entities/projects.csv` — stable project/entity IDs, aliases, physical geography, lifecycle and verification fields.
- `data/entities/components.csv` — capture facilities, transport networks, storage sites and other linked components.
- `data/entities/capacities.csv` — the only additive local capacity table; basis-specific and deduplicated.
- `data/entities/event-crosswalk.csv` — daily/periodic evidence mapped to canonical entities; uncertain mappings remain blank.
- `data/entities/crosswalk-review.csv` — human mapping queue.
- `data/model/funding-programmes.csv` and `funding-commitments.csv` — programme limits and unique event categories, kept separate.
- `data/model/funding-reconciliation.csv` — the evidence behind every funding figure, also offered as a download on the page.
- `data/model/regional-funding-by-category.csv` — announced amounts by region and type of money, shown without a mixed total.
- `data/model/regional-reconciliation.csv` — one primary physical geography per event, including an explicit EU-bloc bucket.
- `data/coverage/latest.json` — technical collection health; an impaired day can never become a quiet-day claim.

The generated model is intentionally reviewable CSV/JSON. Source workbooks/feeds and checksums live under `data/sources/` and baseline metadata.

## Reproducible rebuild

The checked-in baseline outputs are current as of 3 August 2026. Refresh them in this order when their sources change:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/ingest_iea_ccus.py \
  dashboard/data/sources/iea-ccus-projects-database-2026.xlsx --retrieved 2026-08-03

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/ingest_gccsi_2026.py \
  "/path/to/Global-Status-of-CCS-2026.pdf" --retrieved 2026-12-29

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/ingest_london_register.py --latest

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/build_entity_register.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/build_baseline_comparison.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/coverage_report.py --date 2026-08-03 --window 14
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/build_reliability_model.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/build_dashboard.py
```

Run `export BUILD_DATE=YYYY-MM-DD` first, so that the register, the model and the page use the same edition date.

The dashboard build fails if required generated layers are missing or if an international dataset is older than IEA 2026, GCCSI 2026 or London Register 2026. Newer editions are accepted, and a test fails if one is on file but not imported. Use `--snapshot YYYY-MM-DD` on the final command for a board snapshot.

### Additional datasets

Sixteen datasets from 13 publishers are described in the `datasets` list of `config/authoritative-sources.yml`. The accepted copies and `manifest.json` are in `data/sources/accepted/`.

```sh
.venv/bin/python scripts/refresh_sources.py --list
.venv/bin/python scripts/refresh_sources.py --dry-run
.venv/bin/python scripts/refresh_sources.py --source norway-injection
```

A release replaces the accepted copy only when its structure, units, keys and coverage pass. See [`../docs/reliability-operations.md`](../docs/reliability-operations.md).

## Companion baselines

### IEA CCUS Projects Database 2026

Source: <https://www.iea.org/data-and-statistics/data-product/ccus-projects-database>. Update 27 March 2026; retrieved 3 August 2026; CC BY 4.0.

IEA coverage includes projects above 100,000 tCO₂/year and DAC above 1,000 tCO₂/year. It excludes low-climate-benefit utilisation, conventional internal urea use and naturally occurring CO₂ used for EOR. The authenticated official workbook contains 1,110 named projects, preserves partner, phase, hub, sector, capacity, milestone and reference fields, and states that project announcements are current through February 2026. Exact curated entity matches are accepted; plausible alias/component matches remain in the review queue. The 422-row public explorer feed is retained only as a reproducible fallback.

### GCCSI Global Status of CCS 2026

The global headline is 113 operating facilities / 68 Mtpa, 59 in construction / 56 Mtpa, 660 in development and 832 in the total pipeline / 522 Mtpa, with data as of July 2026. The importer extracts the report's complete operating and in-construction lists, which feed the headline figures and the world map. Edition labels on the page are read from `baselines/gccsi/metadata.json`, never typed in. The report does not list projects in development or map national strategies, so planned projects come from the IEA database, and strategy status from GSR 2025, which is labelled so.

### London Register 2026

Source: DOI `10.5281/zenodo.23400216`, CC BY 4.0, published 15 October 2026. The workbook contains 70 entries, one of which is a company total, and 421.712714 Mt for 1996–2025. The year 2025 is incomplete (36.2 Mt from 29 entries). The latest complete year is 2024: 43.583409 Mt from 49 entries, with the rest blank and not zero. Dedicated, associated and enhanced oil recovery volumes remain separate. `--latest` downloads the newest edition from Zenodo and `--check` only looks for one. The importer reads the edition from the Zenodo record and stops if the entries do not add up to the publisher's totals.

The register supplies every storage figure and dot on the map. `storage-baseline.json` no longer feeds the page.

## Capacity, funding and geography rules

- Capture, transport, storage injection, utilisation, removal-purchase/offtake, policy-target and cumulative resource values are distinct bases.
- An event capacity is evidence only. Latest curator-verified project/component values control totals.
- Project updates replace prior values; Pathways, Morecambe, Carbon TerraVault and Padeswood article repeats cannot add capacity.
- Programme limits, funds open to other technologies, published awards, actual spend, private investment, capex, supplier contracts, cancelled capex and withdrawn public funding are separate.
- A missing payment is “not published”, never zero. No total of awards is published, because the decisions are at different stages.
- The status-weighted scenario is internal only (see `METHODOLOGY_APPENDIX.md`).
- Multi-country tags are useful for discovery but non-additive. Reconciliation uses canonical physical location, not company headquarters. BP Tangguh is Indonesia; EU-wide measures sit in an EU-bloc bucket.

## Collection, recall and monitoring

`scripts/coverage_report.py` records attempted/reachable feeds, retrieved articles, verified publication dates, failures and missing sampler files. Status is one of `normal coverage`, `partial coverage`, `collection impaired` or `no verified news`. The last status is legal only when all scheduled samplers are healthy.

The weekly audit adjudicates relevance before constructing the denominator, reports precision, overall and decision-relevant recall by geography/source/content, and applies the 90% floor only to adjudicated high-priority RSS items. Chapman capture–recapture is an experimental diagnostic because independence and equal-catchability assumptions are violated.

`config/authoritative-sources.yml` and `scripts/monitor_authoritative_sources.py` fingerprint official baselines, regulators, operators/NOCs and technology providers. `.github/workflows/authoritative-source-monitor.yml` runs this with network access; changes that cannot be safely structured generate human-review alerts. `.github/workflows/collection-backfill.yml` re-runs the deterministic floor for an impaired date.

See [`../docs/reliability-operations.md`](../docs/reliability-operations.md) and [`data/SOURCE_INVENTORY.md`](data/SOURCE_INVENTORY.md) for refresh and operational handoff.
