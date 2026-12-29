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

- Each amount has one category in `data/model/funding-commitments.csv`. Records with `duplicate_of` set are left out of totals.
- The illustrative scenario multiplies each announced amount by a weight for its status: announced 25%, allocated 75%,
  committed or spent 100%, cancelled or not applicable 0%. The weights are assumptions, not estimates of probability. They
  are stored in `summary.json` (`status_weight_assumptions`).
- Awards are a lower bound because most programmes publish none. Exchange rates are fixed in `data/fx_rates.json`.

## Geography

Regional totals give each event one place, the physical location of the project, with separate buckets for EU-wide and
unallocated items. The map credits every participating country, so its country counts cannot be added.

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
- Collection diagnostics, match counts and feed-level failures. They remain in `data/coverage/`, `data/entities/` and `audit/`.
