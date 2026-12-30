# CCS Intelligence Dashboard — Scope

Status: reliability v2 implemented and populated through the local collection stop after 28 July 2026.

## Purpose

The product supports two decisions: whether CO2CRC/CO2Tech strategy aligns with real CCS deployment, and whether board/external-stakeholder reporting is defensible. It separates what is operating or physically advancing from what was merely announced or reported in the news.

## Unit of analysis

The primary unit is a stable canonical entity: project chain, capture facility, transport network, storage site, hub/cluster, funding programme or policy instrument. Events are dated evidence attached to those entities. The archive remains complete, but articles do not create additive project, capacity or funding totals.

## Dashboard hierarchy

The published titles are in `scripts/reliability_dashboard.py`; wording rules are in `EDITORIAL_STYLE_GUIDE.md`.

The page has three levels. It opens with the key figures, the week, the lead story and CO2CRC's assessment. “Explore the data” holds the charts, projects, funding and country explorer. “Evidence and methodology” holds the source library and definitions. The sections keep their numbers and addresses.

1. About this edition: sources, reporting dates and monitoring coverage.
2. Key developments since the last edition.
3. Global CCS deployment and storage performance: official figures first, then the smaller CO2CRC register, labelled as partial.
4. Australia's position in global CCS deployment.
5. Government funding and commercial investment, with strict category separation.
6. Country explorer (map, ranking and country profile) and regional table; country credit for cross-border projects must not be added together.
7. Policy commitments, regulation and upcoming deadlines.
8. Technology developments and emerging research.
9. Media and community perspectives, using media, opinion and community records only.
10. Source library, which lists every document behind the page, and the developments archive.
11. Definitions, data sources and methodology.

## Integrity rules

- Preserve original source values, units, dates, scope, derivations and confidence.
- Never silently blend IEA and GCCSI. Edition and methodology travel with every baseline.
- Never add incompatible capacity bases or nameplate to actual delivery.
- Never infer missing drawdown, actual performance or CCS-specific mixed-project capex as zero.
- Use physical project geography for additive regional totals; headquarters and multi-country discovery tags are separate.
- Treat EU-wide programmes as bloc-level, not as a country or invented member-state allocation.
- Separate event direction from editorial/media tone.
- Describe article counts as source records, never as a measure of industry activity.
- Treat collection failure as impaired coverage, not a quiet day.
- Treat recall as adjudicated diagnostic evidence, not a claim to know all CCS news.
- Neither IEA nor GCCSI is audited financial data.

## Current authoritative baseline position

- IEA CCUS Projects Database 2026: authenticated official workbook, 1,110 named projects; exact matches and rule-assisted review candidates are reported separately.
- GCCSI GSR 2026: current global totals, complete operating and in-construction lists, and the country map. GSR 2025 supplies national strategy status, labelled on the page. Planned projects by country come from the IEA database, and carbon prices from dated official sources.
- London Register 2026: 70 entries, 421.7 Mt for 1996–2025. 2025 is incomplete, so annual figures are for 2024.

## Known gaps

- The IEA workbook contains more entities and components than the 30-entity local canonical seed. Twenty-nine curated names/components match exactly; 1,081 unresolved or candidate rows remain reviewable rather than being guessed into the local register.
- The canonical seed covers the material entities evidenced in the local corpus, not every global CCS project. Capacity-bearing unmatched events are queued for review.
- Actual annual project performance is sparse. Moomba (about 1.3 Mt CO2e, from a joint venture partner) and Gorgon (1,456,124 t CO2e) both have figures for 2025-26, but they differ in precision and reporting basis and are not added.
- No report after GSR 2025 maps national CCS strategies, so that layer is a year older than the rest.
- Only 28 of the 70 London Register entries have a recorded position on the map.
- Payments are generally unpublished. No total of awards is given, because published decisions are at different stages.
- The project register has no published selection criteria.
- Collection remains impaired after the 31 July facts file because scheduled fact files for 1–3 August are missing. The 3 August build does not infer a quiet period from alert-only coverage.
- Capacity is compared only with total emissions. No share for one industry is given, because the EDGAR data by sector could not be downloaded.
- US facility data end in 2023, and reports for 2025 are due in March 2027.
- Seven projects of interest have no verified annual figure (`performance-gaps.csv`).
