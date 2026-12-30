# Handover: redesign and data sources, 30 December 2026

Edition: 30 December 2026. Page: [`dashboard/index.html`](../../dashboard/index.html). Nothing was committed, pushed, emailed, published or dispatched.

## Commands

```sh
.venv/bin/python scripts/refresh_sources.py --dry-run     # needs a network connection, changes nothing
.venv/bin/python scripts/refresh_sources.py --source norway-injection
export BUILD_DATE=2026-12-30
.venv/bin/python scripts/build_entity_register.py
.venv/bin/python scripts/build_baseline_comparison.py
.venv/bin/python scripts/coverage_report.py --date 2026-12-30 --window 14
.venv/bin/python scripts/build_reliability_model.py
.venv/bin/python scripts/build_dashboard.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest tests/ -q
```

## The 15 sources

Every successful refresh was on 30 December 2026. Endpoints that are files or services are in the `datasets` list of `config/authoritative-sources.yml`.

| # | Source and address | Edition and latest observation | Licence | Status | Limits | Next step |
|---|---|---|---|---|---|---|
| 1 | US EPA, epa.gov/ghgreporting | Dated 16 August 2024; 2023 | US public domain | Live import | No data after 2023. Some values are confidential | Check after 10 March 2027 |
| 2 | Alberta, and SaskPower | Programme page, 2024; SaskPower quarterly updates, 2026 | Open Government Licence, Alberta; company figures cited | Live import; reviewed import | Alberta has no 2025 figure | Quarterly check |
| 3 | Clean Energy Regulator, and operators | 2024–25 Safeguard data; 2025–26 credits | CC BY 4.0 | Live import; reviewed import for operators | Whole facilities, not only CCS. No ACCU spot price found as a number | Final 2025–26 data, due 15 April 2027 |
| 4 | Operating performance table | 16 projects, seven gaps | By source | Reviewed import | Most projects publish no annual figure | Work through `performance-gaps.csv` |
| 5 | USAspending; EU Innovation Fund | Live database; sheets to 7 December 2026 | US public domain; CC BY 4.0 | Live import | Found by keyword. Two US direct air capture hubs were not in the database. EU payments are not published | Monthly; weekly |
| 6 | World Bank Carbon Pricing Dashboard | 10 prices, dated by row | CC BY 3.0 IGO | Reviewed import from official pages | The dashboard refuses automated access. Storage treatment is mostly not reviewed | Read it in a browser each quarter |
| 7 | Our World in Data | 2025 | CC BY 4.0 | Live import | Same origin as source 8 | Yearly |
| 8 | Global Carbon Project | Budget 2026; 2025 | CC BY 4.0 | Live import | Preliminary version 0.1. The 2026 row is a projection | Final version |
| 9 | EDGAR | None | CC BY 4.0 | Fixture only; blocked | The provider's site is unavailable until 3 January 2027 | Download in a browser, then import |
| 10 | Global Energy Monitor | None | CC BY 4.0, after a request form | Fixture only; blocked | Needs a person to fill in a form | Decide whether to request it |
| 11 | European Commission, industrial carbon management | Progress report 2026 | CC BY 4.0 | Reviewed import | No total for capacity under construction | Next yearly report |
| 12 | OpenAlex | 126 papers in the queue, four reviewed | CC0 | Live import to a review queue | The queue is not published | Weekly review |
| 13 | IEAGHG | Index to 27 November 2026, two overviews reviewed | Copyright, members only | Live import of the index; reviewed import | Full reports not read | Read the full reports if CO2CRC has member access |
| 14 | Norwegian Offshore Directorate | November 2026 | Norwegian open data licence | Live import | No permitted yearly rate found | Weekly check |
| 15 | Clean Air Task Force | None | All rights reserved | Monitoring only | Cannot be redistributed | Use only to find projects |

## Before and after

| Phase | Before | After |
|---|---|---|
| 1 | Yearly figures for Gorgon and Moomba only | Nine projects drawn on one scale, 16 in the table and seven listed as gaps |
| 1 | One price for each country | Every reviewed instrument. Norway shows its offshore tax and the EU trading system |
| 1 | US programme limit only | 27 awards with obligated and paid amounts. Mitchell cement: US$500 million obligated, none paid |
| 2 | No comparison with emissions | 68 Mt/year is equivalent in scale to 0.17% of 2025 emissions (39.0 billion tonnes) |
| 2 | EU target only | Policy, demand, permits and delivery in separate rows, with no shortfall calculated |
| 3 | News about research | Four papers with evidence type, method and limits, two linked to their news coverage |
| 3 | No Norwegian injection data | Northern Lights: 252,304 t injected from August 2025 to November 2026 |

**Values changed.** None of the five headline figures changed, and no published figure needed a correction. The prices for the earlier countries are kept, and new instruments were added.

**Discrepancies.** Alberta Carbon Trunk Line: 1.477 Mt against 1.59 Mt in the London Register for 2023, and 1.452 against 1.41 for 2024. The register lists Gorgon's financial years under calendar years, and one of them differs. EPA has small negative amounts for Petra Nova where the register has zero.

**Rejected.** Norwegian gas processing capacity against cement emissions, because these are different industries. Norwegian cement capacity against process emissions, because the inventory leaves out fuel. Any share of design rate where measure, unit or period differ.

## Checks

| Check | Result |
|---|---|
| Tests | 420 passed. 352 passed before the work started |
| Two complete builds | The page is identical. Two data files differ only in their generation time |
| Browser (Chromium) at 1440, 1280, 768, 375 and 320 pixels, and 720 for 200% zoom | No sideways page scroll, no control below 44 pixels, no text below 14 pixels |
| Browser with the network off | No outside requests and no console errors |
| Keyboard, Back, deep links, blocked clipboard, no results, print and cancel | Passed |
| Library filter against the downloaded CSV | Same count |
| Without scripts | All sections and 652 records are readable |
| Printed brief | Two A4 pages: [`print-brief-a4.pdf`](print-brief-a4.pdf) |
| Files in `dashboard/snapshots/` | Unchanged, by checksum |

Not checked: Safari, Firefox, a real phone, a paper printout, or a screen reader.

The page grew from 1.19 to 1.50 MB. At 1440 pixels it is about 36,000 pixels tall, up from 20,400, because of the new evidence.

Changed tests: eight existing tests were tied to the old markup or to one price for each country. They were rewritten to check the same things in the new page. The test of `NOTES.md` now covers every curated file.

## Before publishing

- Commit the new files too: `dashboard/assets/`, `dashboard/data/sources/accepted/`, the new curated tables and the new scripts. The weekly workflow rebuilds the page and does not add them.
- The reporting period is 67 days. Check that no edition is missing from `dashboard/snapshots/`.
- The outcome of the milestone `us-ca-sb614`, dated 1 July 2026, is unconfirmed.
- No workflow refreshes the additional datasets yet.
