# Source and refresh inventory

| Dataset | Current edition / as-of | Local source | Generated output | Refresh / licence |
|---|---|---|---|---|
| IEA CCUS Projects Database | 2026, updated 27 Mar 2026; announcements through Feb 2026 | `sources/iea-ccus-projects-database-2026.xlsx` (primary); `sources/iea-ccus-projects-explorer-2026.json` (fallback) | `baselines/iea/` | Re-run `ingest_iea_ccus.py`; CC BY 4.0. Workbook SHA-256 and schema are recorded in metadata. |
| GCCSI Global Status of CCS | GSR 2026, data Jul 2026 | official PDF supplied to importer | `baselines/gccsi/` | Re-run `ingest_gccsi_2026.py`; review publication terms. Global totals, operating and construction lists; feeds the map. |
| GCCSI country extras (in development, strategy, carbon price) | GSR 2024; strategy GSR 2025 | `03-GCCSI-publications/Global-Status-Report-6-November.pdf` | `curation/gccsi-countries.csv` | Retained because GSR 2026 does not publish these by country; UI must show vintage. |
| London Register | 2025 edition, data through 2024 | `sources/london-register-2025.xlsx` | `baselines/london-register/` | Re-run `ingest_london_register.py`; DOI 10.5281/zenodo.18016847, CC BY 4.0. 22 of 46 projects have a 2024 value; missing values stay blank. Feeds headline storage and national totals on the map. |
| Selected historical storage sites | mixed years, about 2020-2024 | `storage-baseline.json` | map pins and two map measures | Not refreshed; labelled as an earlier, incomplete dataset. |
| Facility performance (Australia) | operator disclosures to Apr 2026 | `curation/facility-performance.csv` | `model/summary.json` | Human review; units and periods kept as disclosed. |
| Editorial text | reviewed 29 Dec 2026 | `curation/edition-briefs.csv`, `technology-briefs.csv`, `policy-milestones.csv`, `australia-policy.csv`, `revisions.csv` | dashboard only | Human review; dated entries expire. |
| Daily briefing facts | 24 May–31 Jul 2026 files | `facts-backfill.jsonl`, `audit/*-facts.json` | canonical event crosswalk/model | Daily; technical coverage report must be healthy before calling a day quiet. |
| GCCSI quarterly | Q2 2026 | `quarterly/2026-Q2.jsonl` | event crosswalk/model | Periodic report; report-level URL where item URL is absent; excluded from weekly newsflow. |
| Funding programmes | curated through Jul 2026 | `curation/funding-programmes.csv` | `model/funding-programmes.csv` | Human review; original currencies retained; fixed A$ FX basis disclosed. |
| Authoritative monitor | registry v1 | `config/authoritative-sources.yml` | `data/monitoring/` in GitHub Actions | Weekly fingerprints; human review when structured extraction is unsafe. |

Checksums, retrieval dates, methodology and limitations live in each baseline's `metadata.json`.
