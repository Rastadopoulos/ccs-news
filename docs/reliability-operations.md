# Reliability operations and refresh handoff

## Normal weekly build

1. Run `scripts/coverage_report.py` for the build date. If status is impaired, show that status and start the backfill workflow; do not label the day quiet.
2. Run `scripts/build_entity_register.py`. Review `dashboard/data/entities/crosswalk-review.csv`; add aliases only when project identity is supported.
3. Run `scripts/build_baseline_comparison.py` and `scripts/build_reliability_model.py`.
4. Prepare the reviewed rows with [`routine-prompts/weekly-dashboard-review.md`](routine-prompts/weekly-dashboard-review.md). If someone is available to review, add up to three rows for the edition to `dashboard/data/curation/weekly-developments.csv`. Without them the page selects records by rule and says so.
5. Run `scripts/build_dashboard.py`, pytest and Bats. Check regional/global reconciliation in `dashboard/data/model/summary.json`.
6. Read `dashboard/data/model/evidence-report.json`. Add a row to `curation/evidence-documents.csv` for each address under `unresolved_links` or `cited_without_reviewed_entry`. Leave a title or date blank when the source does not give one.
7. Inspect desktop and narrow layouts, console output and internal anchors before publishing a snapshot.

Set `BUILD_DATE` once for all steps. The weekly workflow does this.

## Refused edition

The build checks each reviewed statement in every place where it appears, including hidden rows, the data inside the page, downloads and print. If one breaks its rule:

1. The build stops. `dashboard/index.html`, the library files and the findings stay as they were in the last valid edition.
2. `dashboard/data/model/publication-refused.json` lists the claim, the affected records, the evidence, the permitted use and the next action. The next build that passes removes the file.
3. The weekly workflow commits nothing and sends its failure alert.
4. Correct the row in `curation/record-statements.csv` or `curation/record-source-corrections.csv`. Do not weaken the rule in `claim-reviews.csv` unless new evidence supports the statement, and record that evidence in the row.

| Result | Meaning |
|---|---|
| Error | A statement that must not be published is on the page. Nothing is published |
| Statement left out | The evidence is missing, so the page shows what can be supported and why |
| Warning | A disclosed gap, such as an undated document |

## If a source changes

- **New edition, known layout**: import it. Titles, captions, periods, counts and file names follow the data.
- **Unknown layout**: the importer stops. Keep the last edition with its own period. Never move a date forward on old data.
- **Fewer entries or a missing year**: the year stays blank. The page states how many entries reported.
- **Expired wording** (`valid_until`): the fixed wording or a neutral title is used, and the build prints a line.

## Exchange rates

`exchange-rates.yml` runs each Friday evening, Melbourne time. It adds a dated set of rates after checking them and running the tests. If it fails, the Saturday
edition uses the last set and shows its date. To retry by hand, run `scripts/update_fx_rates.py`, then the tests.

## Quarterly evidence review

Do this in the first month of each quarter, and when `monitoring/latest.md` reports a change at one of these sources. The build prints a line for
each project whose `next_review` has passed.

1. Gorgon, Moomba, Bonaparte, CarbonNet, Angel, Cliff Head, Reindeer, Bayu-Undan and Browse: look for a newer operator, regulator or partner
   document. Gorgon's yearly report appears in November. Santos and Beach Energy report in February, August and October.
2. Add new figures to `curation/facility-performance.csv` as new rows. Keep the old rows. Record the period, unit, volume basis, page and source date.
3. Update the status, evidence date, next milestone, outstanding approvals and `next_review` in `curation/australia-projects.csv`.
4. If nothing newer is found, keep the last dated figure and move `next_review`. Not finding a document does not show that none exists.
5. Review `curation/carbon-prices.csv`. Check `monitoring/latest.md` and `curation/source-updates.csv` for newer editions of the international datasets, and the open items in `curation/NOTES.md`.

## Additional datasets

`scripts/refresh_sources.py` downloads, checks and accepts them. It needs a network connection and, for the EU Innovation Fund, `pdftotext`. No workflow runs it yet: run it by hand, then rebuild.

| When | Datasets |
|---|---|
| Weekly | `eu-innovation-fund`, `norway-injection`, `norway-licences`, `research-queue`, `ieaghg-reports` |
| Monthly | `cer-credits`, `us-awards` |
| Quarterly | `alberta-injection`, and the operator reports in the `reviewed` list |
| When published, usually yearly | `epa-storage`, `epa-nearby`, `cer-safeguard`, `emissions`, `carbon-budget`, `ccs-patents`, `edgar-sectors`, `gem-plants` |

1. Run with `--dry-run` first. It shows new rows and revised figures and changes nothing.
2. Run again for the sources you want. Review the difference in `dashboard/data/sources/accepted/`.
3. Review the curated tables that depend on it, rebuild and run the tests.

| Result | Meaning | What to do |
|---|---|---|
| `updated` | New or revised values were accepted | Check whether a published figure changed. If so, add it to `revisions.csv` |
| `no change`, `metadata only` | Nothing new was learned | Nothing. This is never news |
| `delayed release` | The provider announced a delay | Keep the date shown on the page |
| `access failure` | The source could not be reached | Try later |
| `access restricted` | A form, licence or browser is needed | Follow `import_steps`. Never work around it |
| `invalid schema`, `rejected` | The release failed a check | Look at the file before changing a parser or a limit |

In every case except `updated`, the accepted copy stays as it was. A file you downloaded yourself goes in with `--source ID --file PATH`.

- **EDGAR**: the download site is blocked by its provider until 3 January 2027. Download the workbook in a browser after that.
- **Global Energy Monitor**: fill in the request form, then import the export.
- **OpenAlex**: works without a key at a low rate. A free key can be given in `OPENALEX_API_KEY` and is never stored.
- **World Bank**: the pricing dashboard refuses automated access. Read it in a browser and record prices in `carbon-prices.csv`.
- **Clean Air Task Force**: all rights reserved. Use it only to find projects, and record the regulator or operator.

`research-queue.csv` is a reading list. A paper reaches the page only through a reviewed row in `research-evidence.csv`.

## Baseline refreshes

### IEA

Download the latest official workbook from the IEA product page using a free authenticated account. Do not scrape around authentication. Save the workbook under `dashboard/data/sources/`, run `scripts/ingest_iea_ccus.py`, inspect required-column/stage/unit validation, then adjudicate the generated name crosswalk. Preserve product URL, edition, update/retrieval dates, CC BY 4.0 attribution, thresholds and exclusions. The explorer JSON is a constrained fallback only.

### GCCSI

Download the official Global Status PDF and run `scripts/ingest_gccsi_2026.py "<pdf>"`. The importer accepts only the named lists of 113 operating and 59 in-construction facilities in GSR 2026, and stops if they do not match the published totals. Do not promote it to an all-stage country table: projects in development are not named. `curation/gccsi-countries.csv` now supplies only national strategy status. Refresh it when a later report maps strategies.

### London Register

Run `scripts/ingest_london_register.py --latest`. It finds the newest edition, checks the download and stops if the entries do not add up to the publisher's totals. Compare the result with `previous_edition` in `metadata.json`, review names in `curation/display-aliases.csv` and `curation/register-sites.csv`, add changed figures to `curation/revisions.csv`, and rebuild. A weekly workflow and the source monitor both look for a newer edition, and the page discloses one that is not yet imported.

## Human review queues

- `entities/crosswalk-review.csv`: capacity-bearing local events with no certain canonical match.
- `baselines/iea/crosswalk-review.csv`: named workbook projects without an exact curated alias match, including rule-assisted same-country candidates that still require adjudication.
- `baselines/gccsi/crosswalk-review.csv`: construction names not yet mapped to the local canonical subset.
- `coverage/retry-candidates.json`: blocked or unverified collection candidates.
- `monitoring/latest.md`: source changes and retrieval failures from the scheduled authoritative monitor.

Never resolve a queue by fuzzy guessing. Record alias/source/confidence and re-run generation.

## Leftover routine branches

Each run of a routine leaves a `claude/…` branch, and often an open pull request. After a delivery, `reconcile-routine-branch.yml` runs `scripts/cleanup_routine_branches.sh`. It deletes a branch only when its last commit is at least two days old, only routines wrote to it, it removes no file, every file version on it is in main's history and nobody commented on or reviewed its pull request. The deletion closes the pull request.

A branch that stays older than that holds something main lacks. The run log gives the reason. Compare the file by hand before deleting it. To see the decisions without deleting anything:

```sh
DRY_RUN=1 bash scripts/cleanup_routine_branches.sh
```

## Collection impairment

Use the **Retry and backfill impaired collection days** GitHub workflow with the affected ISO date. The workflow re-runs the deterministic RSS floor and refreshes technical coverage. Candidates whose article verification is blocked must remain tagged for retry. A no-verified-news status is valid only when every scheduled sampler is present and healthy.

## Recall interpretation

The weekly audit denominator is the deduplicated, adjudicated relevant union. Report precision, relevant recall, decision-relevant recall and breakdowns by geography, source class and content type. The 90% plumbing threshold applies only to the adjudicated high-priority RSS floor. Chapman estimates are experimental diagnostics; sampler dependence and unequal catchability prevent authoritative absolute-recall claims.
