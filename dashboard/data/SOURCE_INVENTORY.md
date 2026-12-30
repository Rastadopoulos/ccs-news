# Source and refresh inventory

| Dataset | Current edition / as-of | Local source | Generated output | Refresh / licence |
|---|---|---|---|---|
| IEA CCUS Projects Database | 2026, updated 27 Mar 2026; announcements through Feb 2026 | `sources/iea-ccus-projects-database-2026.xlsx` (primary); `sources/iea-ccus-projects-explorer-2026.json` (fallback) | `baselines/iea/` | Re-run `ingest_iea_ccus.py`; CC BY 4.0. Workbook SHA-256 and schema are recorded in metadata. |
| GCCSI Global Status of CCS | GSR 2026, data Jul 2026 | official PDF supplied to importer | `baselines/gccsi/` | Re-run `ingest_gccsi_2026.py`; review publication terms. Global totals, operating and construction lists; feeds the map. |
| GCCSI national strategy status | GSR 2025 | `gen_gccsi_countries.py` | `curation/gccsi-countries.csv` | GSR 2026 has no such map; the page shows the year. The file's 2024 counts and prices are not shown. |
| Carbon prices | 2025–2026, dated by row | official and specialist pages | `curation/carbon-prices.csv` | Review each quarter. |
| London Register | 2026 edition, data to 2025 (2025 incomplete) | `sources/london-register-2026.xlsx` and `.json` | `baselines/london-register/` | Re-run `ingest_london_register.py --latest`; DOI 10.5281/zenodo.23400216, CC BY 4.0. Feeds every storage figure on the page. |
| Selected historical storage sites | mixed years, about 2020-2024 | `storage-baseline.json` | not shown | Record of the July 2026 reconciliation. |
| Facility performance (Australia) | operator disclosures to Apr 2026 | `curation/facility-performance.csv` | `model/summary.json` | Human review; units and periods kept as disclosed. |
| Editorial text | reviewed 29 Dec 2026 | `curation/edition-briefs.csv`, `technology-briefs.csv`, `policy-milestones.csv`, `australia-policy.csv`, `revisions.csv` | dashboard only | Human review; dated entries expire. |
| Daily briefing facts | 24 May–31 Jul 2026 files | `facts-backfill.jsonl`, `audit/*-facts.json` | canonical event crosswalk/model | Daily; technical coverage report must be healthy before calling a day quiet. |
| GCCSI quarterly | Q2 2026 | `quarterly/2026-Q2.jsonl` | event crosswalk/model | Periodic report; report-level URL where item URL is absent; excluded from weekly newsflow. |
| Funding programmes | curated through Jul 2026 | `curation/funding-programmes.csv` | `model/funding-programmes.csv` | Human review; original currencies retained; fixed A$ FX basis disclosed. |
| Additional datasets | dated in `manifest.json` | `sources/accepted/*.csv` | read directly | `refresh_sources.py`. Owner, licence, schedule and limits of each are in `config/authoritative-sources.yml`. |
| EDGAR, Global Energy Monitor | not imported | none | none | Parsers and tests exist. Access needs a browser or a form. |
| Clean Air Task Force | not imported | none | none | All rights reserved. Used only to find projects. |
| Performance, storage, research and award reviews | reviewed 30 Dec 2026 | `curation/performance-*.csv`, `storage-*.csv`, `research-evidence.csv`, `technical-reports.csv`, `us-award-scope.csv`, `sector-mapping.csv` | dashboard only | Human review; see `curation/NOTES.md`. |
| Evidence documents | reviewed 30 Dec 2026 | `curation/evidence-documents.csv` | `model/evidence-documents.csv`, `evidence-links.csv`, `evidence-report.json` | Human review of titles, dates and addresses. The three model files are written by the build. |
| GCCSI report history | By stage from GSR 2023 to 2026, as first published and as restated. All-stage capacity 2010 to 2026 | `curation/gccsi-history.csv` | dashboard only | Add rows for each new report, with `basis`, edition and page. |
| Publishers of articles found through reports | reviewed 30 Dec 2026 | `curation/evidence-originals.csv`, `curation/record-source-corrections.csv` | `model/evidence-documents.csv`, `evidence-exceptions.csv` | Human review. Gaps and next actions are in the exceptions file. |
| Details read from public pages | read 30 Dec 2026 | `evidence/page-metadata.csv` | `model/evidence-documents.csv` | Run `refresh_evidence_metadata.py` by hand. It keeps to robots.txt and stores titles, dates and publishers, not content. |
| Storage in 2024 and 2025 | reviewed 30 Dec 2026 | `curation/storage-comparability.csv` | `model/storage-comparison.csv` | Review again with each edition of the London Register. |
| Developments of the week | edition of 30 Dec 2026 | `curation/weekly-developments.csv` | dashboard only | Human review each week. Used only in the edition it names. |
| Statements with a rule, and their wording | prepared 31 Dec 2026, CO2CRC review outstanding | `curation/claim-reviews.csv`, `record-statements.csv` | `model/publication-checks.json`, or `publication-refused.json` | Review when better evidence is found, and each quarter. |
| Watchlist, media themes and reasons for missing data | prepared 31 Dec 2026, CO2CRC review outstanding | `curation/watch-projects.csv`, `media-concerns.csv`, `missing-data-reasons.csv` | dashboard only | Watchlist each quarter, the others when records change. |
| US federal awards | balances read 30 Dec 2026, 28 of 28 awards matched | `sources/accepted/us-awards.csv`, `curation/us-award-scope.csv` | `model/findings.json` | `refresh_sources.py --source us-awards`, monthly. Terms are in `config/authoritative-sources.yml`. |
| Authoritative monitor | registry v1 | `config/authoritative-sources.yml` | `data/monitoring/` in GitHub Actions | Weekly fingerprints; human review when structured extraction is unsafe. |

Checksums, retrieval dates, methodology and limitations live in each baseline's `metadata.json`.
