# Methodology appendix (internal)

Technical detail kept for maintainers and auditors. The published page carries a plain-language version. Current values are in
the generated files named below, so they are not repeated here.

## Identity and matching

- `data/entities/projects.csv` holds the project register, built from `curation/entity-seed.csv`. Names are matched to news
  records by exact, curated aliases after normalising case and punctuation.
- Possible matches found by rule stay in `data/entities/crosswalk-review.csv` and `data/baselines/iea/crosswalk-review.csv`.
  They do not enter any total until a person accepts them.
- IEA and GCCSI project lists are compared in `data/baselines/comparison/` and never blended.

## Capacity

`data/entities/capacities.csv` is the only table that may be summed, and only within one basis and stage. Capacity stated
in a news record is evidence and is never added. Policy targets are held separately in `summary.json` (`policy_targets`).

## Funding

- The rules are in `scripts/_funding.py`. `data/model/funding-reconciliation.csv` has one row for each programme, decision and
  government announcement, with its amount, currency, exchange rate, treatment, reason and source. The page offers it as a download.
- Only programmes in the `dedicated` group are added. A programme that overlaps another, wholly or in part, gets a `parent_id` and is
  not added. This can understate the total and never counts money twice.
- Each announced amount has one category in `data/model/funding-commitments.csv`. Records with `duplicate_of` set are left out of totals.
- **Internal only.** The illustrative scenario multiplies each announced amount by a weight for its status: announced 25%, allocated 75%,
  committed or spent 100%, cancelled or not applicable 0%. The weights are assumptions, not estimates of probability. They
  are in `STATUS_WEIGHT` in `scripts/build_dashboard.py`. Run `build_reliability_model.py --internal-scenario` to print the value. It adds
  grants, investments and project costs, so it is not a forecast. It is not written to any file and must not be published.
- No total is made of awards, because published decisions are at different stages. One day's official exchange rates, in `data/fx_rates.json`, apply to every amount.

## Geography

Regional totals give each event one place, the physical location of the project, with separate buckets for EU-wide and
items that cover several countries, the whole world or a place still under review. The reviewed place comes from `curation/record-geography.csv`.
Money is mapped only for announcements in a single country. The map credits every participating country with a source record, so its
record counts cannot be added.

## Edition dates

Every builder reads `BUILD_DATE` and uses only records, disclosures, programmes and corrections that existed by then. Two limits remain. The
international datasets and the project stages are always the current ones, and the page says so when it is rebuilt for a date before they were
added. `build_dashboard.py` refuses to write a snapshot for such a date.

## Monitoring coverage

- `scripts/coverage_report.py` records, for each day, whether every source was reached. Its internal states are `normal
  coverage`, `partial coverage`, `collection impaired` and `no verified news`. The last is allowed only when all sources worked.
- The internal state can read `collection impaired` on a public holiday, because some sources do not run. The page corrects for
  this with `NO_BRIEFING_DAYS` and `RUNS_ON_HOLIDAYS` in `scripts/dashboard_editorial.py`.

## Recall and precision

- The weekly audit (`scripts/weekly_audit.py`) samples other sources, decides which candidates are relevant, and then measures how many the
  briefing caught (recall) and how many of the sampled items were relevant (precision).
- The 90% floor applies only to reviewed, high-priority RSS items. It is not a claim about all CCS news.
- The Chapman capture-recapture estimate is experimental. It assumes that two sources find items independently and that every item
  is equally easy to find. Neither holds, because outlets copy each other and large stories are easier to find. Do not publish it.

## Taken off the page

- The "advancing / slipping" count and the automatic policy direction label. Keyword matching produced false results, such as "EU Commission" read
  as commissioning.
- The status-weighted funding scenario and the lower bound for awards. Both added unlike amounts.
- Collection diagnostics, match counts and feed-level failures. They remain in `data/coverage/`, `data/entities/` and `audit/`.

## Charts: when a series qualifies

| Chart | Included | Excluded, with the reason |
|---|---|---|
| Deployment history | GCCSI reports 2024, 2025 and 2026, which use the same four stages | 2023, because its total was later revised from 361 to 373 Mt/year without a new split by stage. Earlier reports use other stages or another measure of capacity |
| Pipeline by stage | Operating, construction, advanced and early capacity from one report. The four must add up to the published total | Suspended and completed projects |
| Capacity and emissions | GCCSI stages against the unrounded Global Carbon Project total for 2025 | Capacity by industry. Construction and development are never added to operating |
| Recorded storage by year | London Register entries with a figure for that year, with the number of entries | A year without entries stays blank. 2025 is marked as incomplete |
| Storage by type | London Register, 1996–2025, with the register's own types | No type is assumed where the register gives none |

- Totals as first published and as restated later are kept apart by `basis` in `gccsi-history.csv`. Years are joined only when their stages add up to the newest published total.
- Years, labels, captions and citations come from the rows that are used. None is written in the code.
- 68 ÷ 522 is 13.0%. It is the operating share of listed capture capacity in July 2026, not the share of projects that are completed.
- Growth of 47% in facilities and 6% in capacity is (113 − 77) ÷ 77 and (68 − 64) ÷ 64, both from published rounded totals.

## The week, the comparison and the monitoring check

- The week runs from six days before the edition to the edition date, both included. The comparison starts on the day after the previous archived board briefing. The monitoring check covers 14 days. The three are worked out separately.
- A record joins the week only by its publication or event date. Articles on one event are joined through the event crosswalk and by similar titles in the same country.
- Weekdays without a briefing because of a public holiday are reported as holidays, not as failures.

## Storage in two successive years

- The London Register lists 49 entries with a figure for 2024 and 29 for 2025, which is still being reported. The totals, 43.6 and 36.2 Mt, are not compared.
- 23 entries have both years. One is a company total. The rest are compared only when both years are complete and share a unit, an accounting basis and a stage of the operation.
- Three projects have comparable figures over time, but not the same measure. Shell reports the CO₂ **injected** at Quest. The state reports the CO₂ **stored** at Blue Flint and Red Trail. They are never added.
- Quest: 1,036 kt in 2024 and 886 kt in 2025, a fall of 150 kt (14.5%). The operator marks the second figure as unverified.
- Blue Flint and Red Trail: a rise of 7.1% together. Without Blue Flint the other fell by 0.9 kt (0.5%), so the page says which project decides the direction.
- 1.39 against 1.26 Mt (−9.3%) mixed the two measures. It is kept only as a test that must fail.
- Of the 26 entries with a figure for 2024 only, 17 are in the United States. Three of them (listed in the comparison table) had 10.9 Mt in 2024, more than the 7.4 Mt between the two totals. Missing reports alone could therefore explain the gap. This does not show that storage rose.
- Quest comes from Shell's report (1,036 kt). The register rounds the same year to 1.04 Mt. The report is used.
- The decision and reason for every entry are in `data/curation/storage-comparability.csv` and `data/model/storage-comparison.csv`.

## Findings

`scripts/dashboard_findings.py` works out the nine findings used in titles, captions, the opening, the print forms and the downloads. `data/model/findings.json` records for each the population, measure, period, calculation, limit, permitted use and date. A finding that the data no longer support is replaced by a neutral title.

## Payments on US awards

- The 28 awards in `us-award-scope.csv` are matched by award number. All have a match, and 27 have both a commitment and a payment figure.
- The share is the sum of payments divided by the sum of commitments of the 27: US$128,498,948.08 ÷ US$1,491,288,176 = 8.6%. It is not the mean of the shares.
- Of the 27, 23 have a payment above zero and four a recorded zero. Decatur has no payment figure and is outside both sums.
- Leaving out any one award moves the share to between 6.4% and 13.0%. The two largest awards hold 67% of the commitments.
- The rest is not called unspent, overdue or available. Payments follow the work, and reporting can lag.

## Media records

- The unit is one article, opinion piece or community item from May to December 2026. Routine news is left out. An article with several versions counts once.
- There are 62: 52 critical, five neutral and five supportive. An AI assistant gave each item its tone from CO2CRC's description. No second reader has checked the result.
- Tone describes how an item treats its subject. Direction describes a change in the status of a project or policy.
- The selection cannot show public support for or opposition to CCS.

## Publication dates

The publisher's own date is used, in the publisher's time zone. The monitoring date is used only when the page gives none, gives a month, or gives a later date than the day on which the article was recorded. The reason for each change is kept with the record.

## Rounding

A displayed value is rounded once, with halves rounded up, after binary noise beyond nine decimals is removed. Python 3.12 adds decimals more exactly than earlier versions, and two values once differed between them (20.3 or 20.4, and 1.1 or 1.2 Mt/year).

## Country profiles

- Each value comes from the data already loaded for the map, so a profile cannot differ from it. Planned projects come from the IEA database.
- The IEA lists shared projects as one entry, such as “Japan-Malaysia”. The project is shown for each country and counted once worldwide.

## Additional datasets

- The build reads only accepted copies dated on or before the edition, so an older edition is built without later data.
- Operator and regulator figures come first. The London Register fills other years. Financial and calendar years are never joined.
- Global Carbon Budget figures are converted from carbon to CO₂ with 3.664. The row for the year of publication is a projection and is not used.
- Our World in Data and the Global Carbon Project share one lineage. They are not independent confirmation of each other.
- EPA sequestered mass is a balance and can be negative. It is kept and shown as published.
- Distances use great circles between published positions. A country centre or an approximate position is never used.
