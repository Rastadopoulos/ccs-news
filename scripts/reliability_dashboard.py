#!/usr/bin/env python3
"""The published dashboard page, built section by section from the reviewed data.

scripts/build_dashboard.py supplies the page head, the world map and the scripts.
Everything else a reader sees is written here. Labels, number and date formats,
coverage wording and the choice of developments come from dashboard_editorial.py.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path
from types import SimpleNamespace

import dashboard_charts as charts
import dashboard_design as design
import dashboard_editorial as ed
import dashboard_evidence as ev
import dashboard_explorer as explorer
import dashboard_figure as figures
import dashboard_findings as find
import dashboard_library as library
import dashboard_opening as opening
import dashboard_print as printed
import publication_checks as checks
from dashboard_design import CSS, PAGE_SCRIPT, cite, how, public_json, table  # noqa: F401
from dashboard_editorial import (  # noqa: F401  (tests and callers use these names here)
    NO_BRIEFING_DAYS, as_number, count_word, coverage_note, esc, long_date, money, month_range,
    month_year, mt, percent, plural, read_csv, source_link, term, tonnes)

import _funding

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dashboard" / "data"
SNAPSHOTS = ROOT / "dashboard" / "snapshots"

REQUIRED = (
    DATA / "entities" / "projects.csv",
    DATA / "entities" / "capacities.csv",
    DATA / "entities" / "event-crosswalk.csv",
    DATA / "baselines" / "iea" / "metadata.json",
    DATA / "baselines" / "gccsi" / "metadata.json",
    DATA / "baselines" / "gccsi" / "operating-projects.csv",
    DATA / "baselines" / "london-register" / "metadata.json",
    DATA / "baselines" / "comparison" / "metadata.json",
    *(DATA / "curation" / f"{name}.csv" for name in (
        "edition-briefs", "technology-briefs", "policy-milestones", "australia-policy",
        "facility-performance", "revisions", "stage-changes", "funding-programmes", "funding-decisions", "funding-notes",
        "australia-projects", "assessment-points", "source-updates", "periodic-reports", "reader-headlines", "media-review",
        "performance-projects", "performance-gaps", "us-award-scope", "storage-readiness", "storage-projects", "research-evidence",
        "technical-reports", "sector-mapping", "evidence-documents", "gccsi-history", "weekly-developments", "storage-comparability", "evidence-originals", "record-source-corrections", "record-statements", "missing-data-reasons", "watch-projects", "media-concerns", "claim-reviews")),
)
IEA_NAME = "International Energy Agency"
GCCSI_NAME = "Global CCS Institute"
LONDON_NAME = "London Register of Subsurface CO₂ Storage"


def validate_current_baselines(model: dict) -> None:
    """Fail loudly when a required generated baseline regresses or goes stale."""
    problems = []
    # Floors, not pins: a newer edition is welcome, an older one is a regression.
    iea = model.get("iea", {})
    if str(iea.get("edition", "")) < "2026" or str(iea.get("update_date", "")) < "2026-03-27":
        problems.append("IEA baseline is older than the verified 2026-03-27 edition")
    gccsi = model.get("gccsi", {})
    if str(gccsi.get("edition", "")) < "2026" or str(gccsi.get("data_asof", "")) < "2026-07":
        problems.append("GCCSI global baseline is older than GSR 2026 / July 2026")
    london = model.get("london", {})
    if str(london.get("edition", "")) < "2026" or (london.get("summary", {}).get("year_end") or 0) < 2025:
        problems.append("London Register is older than the 2026 edition with data through 2025")
    if problems:
        raise ValueError("; ".join(problems))


# ------------------------------------------------------------- page building

def _extract_map(c, legacy: str) -> str:
    """Section 6 as written in build_dashboard.py, with the worldwide summary and the country profiles filled in."""
    chunk = legacy[legacy.index('<h2 id="map">'):legacy.index('<h2 id="terms">')]
    if "<!--WORLD-CARD-->" not in chunk or "<!--PROFILES-->" not in chunk:
        raise ValueError("the map has no place for the worldwide summary or the country profiles")
    countries = json.loads(re.search(r'id="ccs-map-data">(.*?)</script>', chunk, re.S).group(1))["countries"]
    return chunk.replace("<!--WORLD-CARD-->", worldwide_card(c)).replace("<!--PROFILES-->", explorer.profiles(c, countries)) + printed.country_table(c, countries)


def _scripts(legacy: str) -> str:
    suffix = legacy[legacy.index('<nav class="floatnav"'):]
    suffix = re.sub(r'^<nav class="floatnav".*?</nav>', "", suffix, count=1, flags=re.S)
    return suffix[:-6] if suffix.endswith("</div>") else suffix


def names(rows: list[dict]) -> str:
    return ", ".join(f'<a href="{esc(r["url"])}" target="_blank" rel="noopener">{esc(r["name"])}</a>'
                     if r["url"] else esc(r["name"]) for r in rows)


def load_context(fresh: list[dict], build_date: str, built: dict | None = None) -> SimpleNamespace:
    """Everything the sections need, limited to evidence available on the edition date."""
    missing = [str(path.relative_to(ROOT)) for path in REQUIRED if not path.exists()]
    if missing:
        raise FileNotFoundError("required current dashboard inputs missing: " + ", ".join(missing))
    if built is None:
        from build_reliability_model import compute
        built = compute(build_date)
    from build_reliability_model import performance_by
    model = built["summary"]
    validate_current_baselines(model)

    def curated(name: str) -> list[dict]:
        return read_csv(DATA / "curation" / f"{name}.csv")

    def sourced(name: str) -> list[dict]:
        """Rows whose source, or whose review where the source is undated, existed by this edition."""
        return [r for r in curated(name) if _funding.dated_by({"d": r["source_date"] or r["reviewed"]}, build_date, "d")]

    projects = {r["project_id"]: r for r in read_csv(DATA / "entities" / "projects.csv")}
    first = min((r["briefing_date"] for r in fresh if r.get("briefing_date")), default=build_date)
    # Report batches carry ids such as 2026-Q2#14; monitoring records carry a full date.
    monitored = [r["briefing_date"] for r in fresh if re.match(r"\d{4}-\d{2}-\d{2}#", r.get("id") or "")]
    crosswalk = built["crosswalk"]
    reports = {r["report_id"]: r for r in curated("periodic-reports")}
    for r in fresh:
        r["_report"] = reports.get(crosswalk.get(r.get("id"), {}).get("report_id"))
    changes = {r["event_id"]: r for r in curated("stage-changes")
               if r["proposal"] == "include" and r["review_status"] == "reviewed" and r["new_stage"]}
    c = SimpleNamespace(
        fresh=fresh, build_date=build_date, model=model, projects=projects, crosswalk=crosswalk,
        capacities=read_csv(DATA / "entities" / "capacities.csv"),
        commitments=[r for r in built["commitments"] if not r["duplicate_of"]],
        programmes=built["programmes"], decisions=built["decisions"], reconciliation=built["reconciliation"],
        regional=built["regional"], regional_money=built["regional_money"],
        iea_rows=read_csv(DATA / "baselines" / "iea" / "projects.csv"),
        gccsi_operating=read_csv(DATA / "baselines" / "gccsi" / "operating-projects.csv"),
        gccsi_construction=read_csv(DATA / "baselines" / "gccsi" / "construction-projects.csv"),
        london_annual=read_csv(DATA / "baselines" / "london-register" / "annual-storage.csv"),
        locations=curated("project-locations"), briefs=curated("edition-briefs"),
        technology=curated("technology-briefs"), milestones=sourced("policy-milestones"),
        au_policy=sourced("australia-policy"), au_projects=[r for r in curated("australia-projects") if _funding.dated_by(r, build_date, "evidence_date")],
        funding_notes=sourced("funding-notes"), points=ed.valid_briefs(curated("assessment-points"), build_date),
        updates=[r for r in curated("source-updates") if r["published"] <= build_date] + newer_editions(model, build_date),
        revisions=[r for r in curated("revisions") if r["edition_date"] <= build_date],
        reports=reports, reversals=ed.reversals(fresh, crosswalk, changes),
        titles={r["event_id"]: r for r in curated("reader-headlines")},
        media={r["event_id"]: r for r in curated("media-review")},
        places={k: r["primary_geography"] for k, r in crosswalk.items() if r["geography_scope"] == "single"},
        stage_rows=curated("stage-changes"),
        stage_changes=changes,
        period=ed.comparison_period(ed.published_editions(SNAPSHOTS), build_date, first),
        news_period=month_range(monitored),
        latest_record=max((r["briefing_date"] for r in fresh if r.get("briefing_date")), default=""),
        coverage=model["coverage"], gccsi=model["gccsi"], iea=model["iea"], london=model["london"],
        funding=model["funding"], counts=model["source_counts"],
    )
    c.findings = {}
    ev.attach(c, curated, sourced, performance_by(build_date))
    c.at, c.prices = "lead", [r for r in curated("carbon-prices") if r["as_of"] <= build_date and r["reviewed"] <= build_date]
    c.history = [r for r in curated("gccsi-history") if r["report_edition"] <= c.gccsi["edition"] and r["reviewed"] <= build_date]
    c.compared = built["storage_comparison"]
    c.week = ed.news_week(build_date)
    decided = [r for r in curated("weekly-developments") if r["edition_date"] <= build_date <= (r["valid_until"] or r["edition_date"])]
    # The wording of a reviewed row expires. The date it gives the event is a fact and does not.
    c.event_dates = {i: r["event_date"] for r in curated("weekly-developments") if r["edition_date"] <= build_date and r["event_date"] for i in ed._ids(r["event_ids"])}
    c.week_rows, c.week_excluded = [r for r in decided if r["decision"] == "include"], [r for r in decided if r["decision"] == "exclude"]
    c.active_technology = ed.valid_briefs(c.technology, build_date)
    c.active_briefs = [b for b in ed.valid_briefs(c.briefs, build_date) if ed.recorded_in_period(b, fresh, c.period)]
    c.capacity_sources = [r for r in c.capacities if r["source_url"] and as_number(r["nameplate_mtpa"]) is not None]
    c.library = library.Library(c)
    for r in fresh:
        r["_publisher"] = c.library.publisher(r)
    return c


def src_gccsi(c) -> tuple[str, str]:
    return basis_gccsi(c), c.gccsi["source_url"]


def src_iea(c) -> tuple[str, str]:
    return basis_iea(c), c.iea["product_url"]


def src_london(c) -> tuple[str, str]:
    return f"Imperial College London, {basis_london(c)}", "https://doi.org/" + c.london["doi"]


def links_for(c, record: dict) -> tuple[str, dict, dict]:
    """(link to the item itself, the periodic report that listed it, the register link)."""
    link = c.crosswalk.get(record.get("id"), {})
    return record.get("url") or link.get("item_url") or "", c.reports.get(link.get("report_id"), {}), link


def public_item(c, record: dict) -> dict:
    """A record as shown outside the archive: public wording, the publisher and an honest date."""
    return {"line": ed.reader_line(record, c.titles), "when": ed.when_reported(record), "source_name": c.library.publisher(record),
            "source_url": links_for(c, record)[0]}


def unique_sources(rows: list[dict]) -> list[tuple[str, str]]:
    """Name, date and place in the document for each distinct source."""
    found = {}
    for r in rows:
        where = r.get("locator") or (f'p. {r["page"]}' if r.get("page") else "")
        name = ", ".join(x for x in ((r.get("source_name") or r.get("source") or "").replace(" (members only)", ""), where, ed.source_date(r.get("source_date"))) if x)
        found.setdefault((library.Ref.of(name, where), r.get("source_url") or ""), None)
    return list(found)


def basis_gccsi(c) -> str:
    return f'{GCCSI_NAME}, {c.gccsi["dataset"]}, {month_year(c.gccsi["data_asof"])} data'


def basis_iea(c) -> str:
    return f'{IEA_NAME}, {c.iea["dataset"]} {c.iea["edition"]}, updated {long_date(c.iea["update_date"])}'


def iea_through(c) -> str:
    """How recent the announcements are, from the workbook's own note."""
    found = re.search(r"current to (\w+ \d{4})", c.iea.get("ingestion", {}).get("workbook_note", ""))
    return f"Announcements to {found.group(1)}" if found else f'Updated {long_date(c.iea["update_date"])}'


def basis_london(c) -> str:
    s = c.london["summary"]
    return f'{LONDON_NAME}, {c.london["edition"]} edition, data {s["year_start"]}–{s["year_end"]}'


def incomplete_note(c) -> str:
    """Says so when the register's last year is still being reported."""
    year = c.london["summary"]["incomplete_year"]
    return f'Figures for {year["year"]} are incomplete. ' if year else ""


# ----------------------------------------------------------- header, indicators

def header(c) -> str:
    return (
        '<header class="rheader" id="top"><div class="masthead">' + design.logo(ed.PUBLISHER)
        + f'<div><h1><span class="full">{ed.PUBLICATION}</span><span class="short" aria-hidden="true">{ed.SHORT_NAME}</span></h1>'
        f'<p class="rsub">Weekly intelligence from {ed.PUBLISHER} · <time datetime="{esc(c.build_date)}">{long_date(c.build_date)}</time></p></div>'
        + printed.menu() + f'</div><p class="intro">{ed.INTRODUCTION} <a href="#about-monitor">About this Monitor</a></p></header>' + printed.heading(c) + design.navigation())


# --------------------------------------------------------------- lead story

def annual_change(c) -> list[dict] | None:
    """Facilities and capacity in two successive reports, or None when either has no usable base."""
    now, old = c.gccsi["global"], c.gccsi.get("previous_edition") or {}
    out = []
    for key, name, unit in (("operating_facilities", "Operating facilities", ""), ("operating_capacity_mtpa", "Annual capture capacity", " Mt/year")):
        a, b = as_number(now.get(key)), as_number(old.get(key))
        if a is None or not b:
            return None
        out.append({"name": name, "old": b, "new": a, "change": (a - b) / b, "values": f"{b:g} → {a:g}{unit}", "unit": unit})
    return out


def lead_sources(c) -> list[tuple[str, str]]:
    old = c.gccsi["previous_edition"]
    return [src_gccsi(c), (f'{GCCSI_NAME}, Global Status of CCS {old["edition"]}, {month_year(old["data_asof"])} data', old.get("source_url") or "")]


def weekly_lead(c) -> dict | None:
    """An assessment point that an editor gave order 0 leads the page while its event is in the reporting period."""
    return next((p for p in assessment_points(c) if p["order"] == 0 and p["recent"]), None)


def programme_statement(c) -> str:
    """How many programmes are tracked, how many can be added, and what they add up to."""
    f = c.funding
    n, m = f["ccs_specific_programmes"], f["dedicated_limit_programmes"]
    if not m:
        return f"CO2CRC tracks {count_word(n)} CCS-specific programmes. None has a separate published limit that can be added without overlap."
    return (f'CO2CRC tracks {count_word(n)} CCS-specific programmes. {count_word(m).capitalize()} {plural(m, "has a", "have")} separate published '
            f'{plural(m, "limit", "limits")} that can be added without overlap. Together these limits total {money(f["dedicated_limit_aud"])} over the programmes’ lifetimes. '
            'Uncapped tax credits, estimated allocations and funding open to other technologies are shown separately.')


def funding_sources(c, group: str = "") -> list[tuple[str, str]]:
    return unique_sources([p for p in c.programmes if not group or p["limit_group"] == group])


def fx_note(c) -> str:
    return f'Converted to Australian dollars at official exchange rates of {long_date(c.model["fx_asof"])}. See the programme table in section 5.'


def measures(c) -> dict[str, dict]:
    """Each headline measure, defined once: value, unit, period, population, qualifications, source, calculation and place on the page.

    The indicators, the detailed sections, the citations, the exports and the printed reports read these entries and hold no wording of their own.
    """
    g, s, f = c.gccsi["global"], c.london["summary"], c.funding
    asof, partial = month_year(c.gccsi["data_asof"]), s["incomplete_year"]
    years = f'{s["year_start"]}–{s["year_end"]}'
    gccsi_src = source_link(GCCSI_NAME, url=c.gccsi["source_url"]) + f', {esc(c.gccsi["dataset"])}, data to {asof}'
    n, m = f["ccs_specific_programmes"], f["dedicated_limit_programmes"]
    added = [p for p in c.programmes if p["limit_group"] == "dedicated"]
    currencies = sorted({p["currency"] for p in added if p["currency"]})
    return {
        "operating": {"value": f'{g["operating_facilities"]:,}', "short": "Operating CCS facilities", "scope": "Includes sites that only transport or store CO₂", "label": "Operating CCS facilities worldwide", "period": asof, "href": "history", "source": gccsi_src, "sources": [src_gccsi(c)],
                      "text": "Commercial facilities, including transport and storage sites.",
                      "how": f'The {GCCSI_NAME} classified {g["operating_facilities"]:,} commercial CCS facilities as operating. One development can include several facilities.', "cite": "Cite operating CCS facilities"},
        "capacity": {"value": tonnes(g["operating_capacity_mtpa"], True), "tight": mt(g["operating_capacity_mtpa"], 0, True), "short": "Operating design capture capacity", "scope": "What plants were built to capture, not what they captured", "label": "Global operating CO₂ capture capacity", "period": asof, "href": "history",
                     "source": gccsi_src, "sources": [src_gccsi(c)], "text": "Design capacity. Actual annual capture may be lower.",
                     "how": "This is the combined rate that operating capture facilities were built to achieve. It is not a measured amount of CO₂.", "cite": "Cite operating capture capacity"},
        "construction": {"value": tonnes(g["construction_capacity_mtpa"], True), "tight": mt(g["construction_capacity_mtpa"], 0, True), "short": "Design capture capacity under construction", "scope": f'{g["construction_facilities"]:,} facilities, some without capture', "label": "Additional capture capacity under construction", "period": asof, "href": "history",
                         "source": gccsi_src, "sources": [src_gccsi(c)], "item": "CO₂ capture capacity under construction", "text": f'Design capacity at {g["construction_facilities"]:,} facilities.',
                         "how": "Some facilities under construction are transport or storage sites with no capture capacity.", "cite": "Cite capture capacity under construction"},
        "stored": {"value": tonnes(s["cumulative_all_storage_mt"]), "tight": mt(s["cumulative_all_storage_mt"]), "short": "Recorded cumulatively by the London Register", "scope": "Mostly oil recovery, and may include recycled CO₂" if s["by_storage_class"]["eor"]["cumulative_mt"] > 0.5 * s["cumulative_all_storage_mt"] else "May include recycled CO₂", "label": f"Cumulative CO₂ volumes recorded by the London Register, {years}",
                   "period": years + (f'. {partial["year"]} reporting incomplete' if partial else ""), "href": "composition", "sources": [src_london(c)],
                   "source": source_link("London Register", url=c.london["source_url"]) + f', {c.london["edition"]} edition, data to {s["year_end"]}',
                   "text": f'Approximately {percent(s["by_storage_class"]["eor"]["cumulative_mt"], s["cumulative_all_storage_mt"], 0)} is associated with enhanced oil recovery. Some reported volumes may include recycled CO₂.'
                           + (f' Reporting for {partial["year"]} remains incomplete.' if partial else ""),
                   "how": f'This is the total of {s["project_count"]} entries, taken from operator and government reports. It covers many years and is not an annual rate. It is not verified permanent storage or avoided emissions.', "cite": "Cite cumulative recorded CO₂ volumes"},
        "funding": {"value": money(f["dedicated_limit_aud"]) if m else "None", "short": "Published CCS-specific programme limits", "label": "Published CCS-specific programme limits", "period": f"exchange rates of {long_date(c.model['fx_asof'])}", "href": "funding", "sources": funding_sources(c, "dedicated"),
                    "source": f'<a href="#funding-programmes">CO2CRC programme table</a>, {long_date(c.build_date)}',
                    "text": (f'{count_word(m).capitalize()} of the {count_word(n)} government programmes monitored {plural(m, "discloses", "disclose")} separately identifiable funding limits. These are multi-year ceilings. ' if m else
                             f"None of the {count_word(n)} government programmes monitored discloses a separate limit that can be added. ") + "Actual payments are reported separately where available.",
                    "coverage": f"{m} of {n}", "how": "The other programmes have no separate limit that can be added. Section 5 explains why each amount is or is not included. The list is not a complete account of government support.",
                    "note": (f"CO2CRC added the published limits of {named(added)}. " if added else "") + "A programme is added only when it is specific to CCS, publishes its own limit and is not part of another programme. "
                            + (f"Amounts in {ed.join_list(currencies)} were converted to Australian dollars at official exchange rates of {long_date(c.model['fx_asof'])}." if currencies else ""), "cite": "Cite programme limits"},
    }


def key_figures(c) -> list[dict]:
    """The headline measures in their published order."""
    return list(measures(c).values())


def split_value(value: str) -> str:
    """The number large and its unit beside it."""
    number, _, unit = value.partition(" ")
    if unit.startswith("of "):
        return f"<b>{esc(value)}</b>"
    return f"<b>{esc(number)}</b>" + (f" {esc(unit)}" if unit else "")


def indicators(c) -> str:
    """Four linked figures under the masthead, with one shared line for units, sources and qualifications."""
    four = [k for key, k in measures(c).items() if key != "funding"]
    cells = "".join(f'<li><a href="#{k["href"]}"><span class="lb">{esc(k["short"])}</span> <b>{esc(k.get("tight", k["value"]))}</b> <span class="pd">{esc(k["period"])}</span> <span class="sc">{esc(k["scope"])}</span></a></li>' for k in four)
    about = "".join(f'<li><b>{esc(k["label"])}: {esc(k["value"])}.</b> {k["text"]} {esc(k["how"])} <span class="source-note">Source: {k["source"]}</span>{cite(c, k.get("item", k["label"]), k["sources"], k.get("note", ""), k["cite"])}</li>' for k in four)
    return (f'<section class="strip" id="lead" aria-label="Global indicators"><ul class="four">{cells}</ul>'
            f'<p class="source-note">Mt is one million tonnes of CO₂. Mt/year is a design rate. Recorded volumes cover many years and are not verified permanent storage. Annual capacity cannot be divided into a cumulative volume to show how fully plants are used. Sources: {source_link(GCCSI_NAME, url=c.gccsi["source_url"])}; {source_link("London Register", url=c.london["source_url"])}.</p>'
            f'<details class="about"><summary>Definitions, sources and citations</summary><ul>{about}</ul></details></section>')


def funding_figure(c) -> str:
    """The funding measure in the overview. Section 5 opens with the same words."""
    k = measures(c)["funding"]
    return (f'<div class="fundline"><p class="bigfact"><b>{esc(k["value"])}</b>{esc(k["label"])}</p><div><p>{esc(k["text"])}</p><p class="source-note">Coverage: {k["coverage"]} programmes. Converted at official {esc(k["period"])}. Source: {k["source"]}</p><p><a href="#funding">Explore funding in section 5</a></p>'
            f'<p class="printonly source-note">{esc(k["note"])} Programme sources: {"; ".join(source_link(name, url=url) for name, url in k["sources"])}.</p>'
            f'{how(esc(k["how"]))}{cite(c, k["label"], k["sources"], k["note"], k["cite"])}</div></div>')


def assessment_points(c) -> list[dict]:
    """The findings that lead the page. Each rests on this edition's data, or on a reviewed row that expires."""
    points = [{"order": int(p["order"]), "heading": p["heading"], "text": p["text"], "section": p["section"], "label": p["section_label"], "key": p["point_id"],
               "recent": any(ed.in_period(r, c.period) for r in c.fresh if r.get("id") in ed._ids(p["event_ids"]))} for p in c.points if p["placement"] == "overview"]
    order = {"growth": 1, "unbuilt": 2, "storage": 3, "payments": 5}
    points += [{"order": order[f["id"]], "heading": f["heading"], "text": f["assessment"], "section": f["section"], "label": f["label"], "key": f["id"], "recent": False} for f in find.tells(c)]
    return sorted(points, key=lambda p: p["order"])


# -------------------------------------------------------------- sections 1, 2

def records_phrase(c) -> str:
    monitored, reports = c.counts.get("daily_news", 0), c.counts.get("periodic_report", 0)
    return (f"{monitored + reports:,} source records, comprising {monitored:,} from regular monitoring and {reports:,} entries from periodic reports")


def checked_sentence(c) -> str:
    """When the principal data sources were last checked. A source that failed is stated, never implied to be current."""
    tried = {k: d for k, d in c.data.items() if k != "research-queue" and d.entry}
    dates = [d.entry["last_successful_check"] for d in tried.values() if d.entry.get("last_successful_check")]
    if not dates:
        return ""
    day = max(dates)
    behind = [d for d in tried.values() if d.entry.get("last_successful_check") != day]
    text = f"CO2CRC last checked its principal data sources on {long_date(day)}."
    if behind:
        n = len(behind)
        text += f" {count_word(n).capitalize()} of {len(tried)} datasets {plural(n, 'was', 'were')} last read earlier, as listed below."
    return text


def about_monitor() -> str:
    """Permanent text about the publication, apart from the details of one edition."""
    text = "".join(f"<div><h4>{esc(h)}</h4><p>{esc(t)}</p></div>" for h, t in ed.ABOUT)
    return (f'<h3 class="q" id="about-monitor">About the Global CCS Monitor</h3><div class="aboutm">{text}</div><p><a href="#which-projects">How featured projects were selected</a> · <a href="#data-sources">Data sources</a> · '
            '<a href="#definitions">Definitions</a> · <a href="#revisions">Corrections</a> · <a href="#how-to-cite">How to cite this publication</a></p>')


def section_about(c) -> str:
    days = c.coverage.get("days") or []
    window = f'{long_date(min(d["date"] for d in days))} to {long_date(max(d["date"] for d in days))}' if days else "Not assessed"
    start = c.period["start"]
    previous = "None before this edition" if c.period["first_edition"] else long_date(start)
    s = c.london["summary"]
    out = [design.section(1, "freshness", "About the Monitor and this edition", "What is this publication, how current is it, and what might be missing?"), about_monitor(),
           '<h3 class="q" id="this-edition">About this edition</h3>',
           f'<p>This edition covers {opening.day_range(c.week["start"], c.week["end"])}. {esc(coverage_note(c.coverage))}</p>',
           '<p>' + (f'It includes developments recorded up to {long_date(c.latest_record) if c.latest_record else "an unconfirmed date"}. {esc(checked_sentence(c))} Dashboard generated on {long_date(c.build_date)}.</p>'),
           ]
    # Normally empty. A newer edition found by the source monitor is disclosed until it is imported.
    for u in c.updates:
        out.append(f'<p class="covernote gap">{source_link(u["public_note"], url=u["url"])}</p>')
    if c.build_date < datasets_added(c.model):
        out.append('<p class="callout bad">This page was rebuilt for an earlier date. It uses international datasets that CO2CRC added after that date, so it does not reproduce what was known then.</p>')
    periods = [
        ["This week in CCS", opening.day_range(c.week["start"], c.week["end"]), "Seven days ending on the date of this edition. Used only for the opening section."],
        ["Previous archived board edition", previous, "The latest dated copy kept by CO2CRC. Distribution dates are not recorded here."],
        ["Comparison period", f'{"From" if c.period["first_edition"] else "After"} {long_date(start)}, up to {long_date(c.build_date)}', "Used for “key developments” and other lists of recent items."],
        ["Monitoring check, 14 days", window, "The weekdays for which CO2CRC checked that its searches and news feeds ran."],
        ["Full archive", esc(c.news_period), "Used for the map, regional table and source library."],
        ["Dashboard generated", long_date(c.build_date), "The day this edition was made. Each dataset has its own date in this section."]]
    out.append(ev.details(f"The {count_word(len(periods))} dates and periods used on this page", table(["Date or period", "This edition", "Meaning"], periods, caption="Dates and periods used in this edition")
               + f'<p>The archive holds {records_phrase(c)}. A source record is one article, announcement or report entry. Several records can describe the same event, so the number of records is not the number of events or projects.</p>'))
    out.append(ev.details("The four main datasets and the period each covers", table(
        ["Dataset", "Used for", "Period covered", "Edition or update"],
        [[source_link(f'{GCCSI_NAME}, {c.gccsi["dataset"]}', url=c.gccsi["source_url"]), "Facilities and capture capacity",
          f'As of {month_year(c.gccsi["data_asof"])}', f'{esc(c.gccsi["edition"])} edition'],
         [source_link(f'{IEA_NAME}, CCUS Projects Database', url=c.iea["product_url"]), "Facilities and capture capacity",
          iea_through(c), f'Updated {long_date(c.iea["update_date"])}'],
         [source_link(LONDON_NAME, url=c.london["source_url"]), "Recorded CO₂ volumes",
          f'{s["year_start"]}–{s["year_end"]}', f'{esc(c.london["edition"])} edition' + (f'<br><span class="source-note">{incomplete_note(c).strip()}</span>' if s["incomplete_year"] else "")],
         ["CO2CRC monitoring and reviewed records", "Developments, funding, policy and technology", esc(c.news_period), long_date(c.build_date)]],
        caption="The reporting date of each dataset differs from the date of this edition")))
    out.append(ev.freshness(c))
    return "".join(out)


MONITOR = DATA / "monitoring" / "latest.json"


def newer_editions(model: dict, build_date: str) -> list[dict]:
    """Editions the weekly source monitor found that are newer than the ones in use. Read from its saved report, never online."""
    if not MONITOR.exists():
        return []
    out = []
    for row in json.loads(MONITOR.read_text(encoding="utf-8"))["results"]:
        found = row.get("newest") or {}
        used = model.get(row.get("dataset", ""), {})
        if not found or found["published"] > build_date or not used or found["edition"] <= str(used["edition"]):
            continue
        out.append({"source_id": row["id"], "name": row["title"], "newer_edition": found["edition"], "status": "not yet incorporated", "url": found["url"],
                    "public_note": f'{row["title"]}: a {found["edition"]} edition was published on {long_date(found["published"])}. It has not yet been incorporated in this publication.'})
    return out


def rate_effect(c) -> str:
    """What the weekly change of exchange rates did to the funding total. Empty when both editions use the same rates."""
    before = c.period["start"]
    rates, asof = _funding.rates_for(before)
    if c.period["first_edition"] or not asof <= before or asof == c.model["fx_asof"] or not c.funding["dedicated_limit_aud"]:
        return ""
    then = _funding.reconcile(c.programmes, rates)["summary"]["dedicated_limit_aud"]
    return (f'The previous edition used the rates of {long_date(asof)}. At those rates, the separate limits for CCS listed here would total {money(then)}, '
            f'compared with {money(c.funding["dedicated_limit_aud"])} at current rates. ')


def datasets_added(model: dict) -> str:
    """The day the newest international dataset in use was added. An edition dated earlier could not have used it."""
    return max(model[k]["retrieval_date"] for k in ("gccsi", "iea", "london"))


def deployment_card(c) -> dict | None:
    """Year-on-year change, published once: in the edition whose period covers the new report."""
    now, old = c.gccsi["global"], c.gccsi.get("previous_edition") or {}
    retrieved = c.gccsi.get("retrieval_date", "")
    pair = annual_change(c)
    if not (c.period["start"] < retrieved <= c.period["end"]) or pair is None:
        return None
    asof, was = month_year(c.gccsi["data_asof"]), month_year(old["data_asof"])
    reason = c.gccsi.get("edition_note", "").split(". ")[0].rstrip(".")
    return {
        "origin": "dataset", "event_ids": [],
        "headline": opening.headline(*pair),
        "summary": (f'The {GCCSI_NAME} reports {now["operating_facilities"]:,} operating CCS facilities in {asof}, compared with '
                    f'{old["operating_facilities"]:,} in {was}. Over the same period, annual capture capacity changed from '
                    f'{old["operating_capacity_mtpa"]:g} to {now["operating_capacity_mtpa"]:g} million tonnes.'
                    + (f" {reason}." if reason else "")),
        "why_it_matters": "Facility numbers and capture capacity measure different things. A new transport or storage site adds to "
                          "the facility count without adding capture capacity.",
        "source_name": f'{GCCSI_NAME}, {c.gccsi["dataset"]}', "source_type": "International dataset",
        "source_date": "", "source_url": c.gccsi["source_url"], "current_status": "",
    }


def also_from(item: dict) -> str:
    """The second source of a reviewed entry, if it has one."""
    if not item.get("also_source_name"):
        return ""
    return "; " + source_link(item["also_source_name"], "", item["also_source_date"], item["also_source_url"])


def where_when(c, item: dict) -> str:
    """Jurisdiction, the event's own date and the day CO2CRC recorded it. The article's date stays beside the article."""
    ids = item.get("event_ids") or []
    ids = ed._ids(ids) if isinstance(ids, str) else set(ids)
    places = list(dict.fromkeys(ed.REGION.get(p, p) for i in sorted(ids) if (p := c.places.get(i))))
    event = item.get("event_label") or (f'Reported {opening.short_date(item["source_date"])}' if len(item.get("source_date") or "") == 10 else "")
    text = ". ".join(x for x in (", ".join(places), opening.dated(c, event, "|".join(ids))) if x)
    return f'<p class="where">{esc(text)}</p>' if text else ""


def development_card(c, item: dict) -> str:
    why = (f'<p><span class="lbl">Why it matters (CO2CRC analysis)</span>{esc(item["why_it_matters"])}</p>'
           if item["why_it_matters"] else "")
    undated = "" if item["source_date"] or not item.get("when") else f', {esc(item["when"])}'
    return (f'<article class="devcard"><h3>{esc(item["headline"])}</h3>{where_when(c, item)}<p>{esc(item["summary"])}</p>{why}<p class="src">Source: '
            f'{source_link(item["source_name"], item["source_type"], item["source_date"], item["source_url"])}{undated}{also_from(item)}</p></article>')


def also_recorded(items: list[dict], limit: int = 8) -> str:
    """Short public lines. Items without usable wording stay in the archive only."""
    items = [i for i in items if i["line"]]
    rows = []
    for item in items[:limit]:
        name = item["source_name"] or "source not named"
        rows.append(f'<li>{esc(item["line"])} ({source_link(name, url=item["source_url"])}, {esc(item["when"])})</li>')
    more = len(items) - limit
    return (f'<ul class="also">{"".join(rows)}</ul>' if rows else "") + (
        f'<p class="source-note">{more:,} more {plural(more, "record is", "records are")} in the <a href="#evidence">source library</a>.</p>' if more > 0 else "")


def selected_developments(c) -> tuple[list[dict], list[dict]]:
    """Reviewed developments in order of importance, and the rest of the period."""
    cards, others = ed.select_developments(c.fresh, c.period, c.briefs, c.stage_rows, limit=6, reviewed=c.titles, places=c.places, follows=c.reversals)
    for item in cards + others:
        if item["origin"] == "record" and not item["source_url"]:
            item["source_url"] = c.crosswalk.get(item["event_ids"][0], {}).get("item_url", "")
    return cards, others


def section_changes(c) -> str:
    auto = deployment_card(c)
    cards, others = selected_developments(c)
    # The annual change already leads the page, so it is not repeated here.
    if auto and weekly_lead(c):
        cards = [auto] + cards
    if (date.fromisoformat(c.build_date) - date.fromisoformat(c.model["fx_asof"])).days > 10:
        print("  ! exchange rates are more than 10 days old: check the weekly exchange rate workflow", file=sys.stderr)
    if MONITOR.exists():
        for row in json.loads(MONITOR.read_text(encoding="utf-8"))["results"]:
            if row.get("copy_in_use_outdated"):
                print(f'  ! newer data: {row["title"]} differs from the copy in use', file=sys.stderr)
    for note in ed.review_warnings(c.build_date, c.briefs, c.technology, c.milestones, c.period,
                                   sum(i["origin"] == "record" for i in cards), c.au_projects, c.updates,
                                   sum(c.crosswalk.get(r.get("id"), {}).get("geography_scope") == "unreviewed" for r in c.fresh)):
        print(f"  ! editorial review: {note}", file=sys.stderr)
    since = "Key developments in this edition" if c.period["first_edition"] else f'Key developments since {long_date(c.period["start"])}'
    out = [design.section(2, "changed", since, "What has changed since the last board edition?", esc(ed.period_sentence(c.period)))]
    if cards:
        out.append('<p class="source-note">The leading items change a rule, a contract, a permit or an operating project. Other records follow.</p>')
    if cards:
        out.append('<div class="cards">' + "".join(development_card(c, i) for i in cards[:3]) + "</div>")
        if cards[3:]:
            out.append(f"<details><summary>{len(cards) - 3} more reviewed {plural(len(cards) - 3, 'development')}</summary>"
                       '<div class="cards">' + "".join(development_card(c, i) for i in cards[3:]) + "</div></details>")
    else:
        out.append("<p>No developments meeting the selection criteria were identified in the sources monitored during this period.</p>")
    if others:
        out.append(ev.details(f"Also recorded in this period ({len([i for i in others if i['line']])})", also_recorded(others)))
    out.append('<p class="source-note">Changes to figures in earlier editions are explained in '
               '<a href="#revisions">Revisions and corrections</a>.</p>')
    return "".join(out)


# ----------------------------------------------------------------- section 3

def section_deployment(c) -> str:
    g, prev, s = c.gccsi["global"], c.gccsi["previous_edition"], c.london["summary"]
    asof = month_year(c.gccsi["data_asof"])
    jumps = (("deployment-trend", "Is it accelerating?"), ("deployment-pipeline", "What is being developed?"), ("emissions-scale", "Scale against emissions"), ("recorded-storage", "CO₂ stored"), ("storage-comparison", "Projects reporting in both years"),
             ("performance", "Project performance"), ("storage-readiness", "European storage"), ("watchlist", "CO2CRC watchlist"), ("source-differences", "Why sources differ"))
    out = [
        design.section(3, "deployment", "Global CCS deployment and storage performance", "How much CCS is operating, and how much CO₂ has been stored?",
                       f'The {GCCSI_NAME} counted {g["operating_facilities"]:,} operating facilities in {asof}, able to capture {tonnes(g["operating_capacity_mtpa"], True)}. '
                       f'The London Register records cumulative volumes of {tonnes(s["cumulative_all_storage_mt"])} of CO₂ from {s["year_start"]} to {s["year_end"]}.'),
        f'<p class="source-note">{incomplete_note(c)}These figures cover different years and cannot be divided to calculate how fully facilities are used.</p>',
        "",
        '<h3 class="q" id="deployment-trend">Is CCS deployment accelerating?</h3>',
        charts.deployment_trend(c), charts.deployment_history(c),
        ev.details("As originally published and as restated", charts.published_and_restated(c)),
        ev.details("Capture capacity at every stage, year by year", charts.pipeline_history(c)),
        charts.annual_storage(c), charts.storage_comparison(c),
        '<h3 class="q" id="deployment-pipeline">How much additional capacity is being developed?</h3>',
        charts.pipeline(c) or f'<p>All stages together have capture capacity of {tonnes(g["pipeline_capacity_mtpa"], True)}.</p>',
        ev.details("How the pipeline changed in a year",
                   f'<p>The {GCCSI_NAME} reports {g["construction_facilities"]:,} facilities under construction with capture capacity of {tonnes(g["construction_capacity_mtpa"], True)}. '
                   f'In {month_year(prev["data_asof"])} it reported {prev["construction_facilities"]:,} facilities and {tonnes(prev["construction_capacity_mtpa"], True)}. '
                   f'A further {g["development_facilities"]:,} facilities are in development.</p><p>{esc(c.gccsi["edition_note"])}</p>'),
        ev.emissions_scale(c), storage(c), ev.performance(c), ev.readiness(c), selected_register(c), source_differences(c)]
    body = "".join(out)
    # A part without data for this edition has no heading, so it gets no link.
    out[2] = '<nav aria-label="In section 3"><ul class="jump">' + "".join(f'<li><a href="#{a}">{t}</a></li>' for a, t in jumps if f'id="{a}"' in body) + "</ul></nav>"
    return "".join(out)


def source_differences(c) -> str:
    """The two project databases side by side. They are never combined."""
    g, asof = c.gccsi["global"], month_year(c.gccsi["data_asof"])
    iea = defaultdict(lambda: [0, 0.0])
    for row in c.iea_rows:
        entry = iea[(row["source_status"], row["capacity_basis"])]
        entry[0] += 1
        entry[1] += as_number(row["capacity_mtpa"]) or 0
    op, build = iea[("Operational", "capture_capacity")], iea[("Under construction", "capture_capacity")]
    limits = c.iea["coverage_thresholds"]
    return (
        '<h3 class="q" id="source-differences">Why do international CCS databases report different figures?</h3>'
        f'<p>The {IEA_NAME} and the {GCCSI_NAME} count different things on different dates, so CO2CRC shows them side by side and does not combine them. '
        f'The IEA counts project entries and generally requires announced capacity above {limits["general_tco2_per_year"]:,} tonnes of CO₂ a year. The {GCCSI_NAME} counts facilities, including those that only transport or store CO₂. '
        f'The IEA list was updated on {long_date(c.iea["update_date"])} and the {GCCSI_NAME} figures describe {asof}.</p>'
        + ev.details("Two databases compared (6 measures)", table(["Measure", f"{IEA_NAME} (IEA)", GCCSI_NAME],
              [["Publication", f'{source_link(c.iea["dataset"] + " " + c.iea["edition"], url=c.iea["product_url"])}, updated {long_date(c.iea["update_date"])}',
                f'{source_link(c.gccsi["dataset"], url=c.gccsi["source_url"])}'],
               ["Reporting period", iea_through(c), asof],
               ["Operating entries or facilities", f"{op[0]:,} capture entries", f'{g["operating_facilities"]:,} facilities across the CCS chain'],
               ["Operating capture capacity", mt(op[1], 1, True), mt(g["operating_capacity_mtpa"], 0, True)],
               ["Entries or facilities under construction", f"{build[0]:,} capture entries", f'{g["construction_facilities"]:,} facilities across the CCS chain'],
               ["Capture capacity under construction", mt(build[1], 1, True), mt(g["construction_capacity_mtpa"], 0, True)]],
              caption="Operating and under-construction CCS, by source", numeric=(1, 2))
        + cite(c, "Operating and under-construction CCS, by source", [src_iea(c), src_gccsi(c)], "The two datasets use different definitions and dates and are not combined.")
        + '<p>The two organisations apply different inclusion criteria, classify project components differently and update their information at different times. A single development may include a capture facility, a '
        'transport network and a storage site, and each may be counted separately. Combining the two datasets without matching individual components would introduce double counting.</p>'
        f'<p>The IEA generally includes projects with announced capacity above {limits["general_tco2_per_year"]:,} tonnes of CO₂ a year, or above '
        f'{limits["direct_air_capture_tco2_per_year"]:,} tonnes a year for {term("dac", "direct air capture")}. Commercial projects may be included when their '
        'capacity is unknown. It excludes uses of CO₂ with low climate benefit, conventional use within urea plants, and naturally occurring CO₂ used for enhanced oil recovery.</p>')
        + ev.details("What the capacity figures describe (4 stages)",
        '<ol class="chain"><li><b>Capture</b>CO₂ is separated from an industrial process, a power station or the air.</li>'
        '<li><b>Transport</b>CO₂ is moved by pipeline, ship or other infrastructure.</li>'
        '<li><b>Injection</b>CO₂ is injected into a suitable geological formation.</li>'
        '<li><b>Storage and monitoring</b>The behaviour of the injected CO₂ is monitored and assessed.</li></ol>'
        '<p>The same tonne of CO₂ may pass through capture, transport and injection infrastructure. Adding the capacities of these stages would count it several times.</p>'))


def selected_register(c) -> str:
    """CO2CRC's own register. Always labelled as partial, with the world figure beside it."""
    basis = {"capture_capacity": defaultdict(list), "storage_injection_capacity": defaultdict(list)}
    other = []
    for row in c.capacities:
        value = as_number(row["nameplate_mtpa"])
        if row["capacity_basis"] == "policy_target_capacity" or value is None:
            continue
        project = c.projects[row["project_id"]]
        entry = {"name": project["canonical_name"], "url": row["source_url"], "value": value, "stage": row["lifecycle_stage"]}
        if row["capacity_basis"] in basis:
            basis[row["capacity_basis"]][row["lifecycle_stage"]].append(entry)
        else:
            other.append((row["capacity_basis"], entry))
    capture, inject = basis.values()

    def pair(rows: list[dict]) -> list[str]:
        return [str(len(rows)), mt(sum(r["value"] for r in rows), 1, True)] if rows else ["None", "–"]

    stages = [s for s in ed.STAGE if s in capture or s in inject]
    unknown = sorted((set(capture) | set(inject)) - set(ed.STAGE))
    if unknown:
        raise ValueError(f"development stages without a reader label: {unknown}")
    rows = [[esc(ed.STAGE[s]), *pair(capture[s]), *pair(inject[s]), names(capture[s] + inject[s])] for s in stages]
    n = len(c.projects)
    shown = len({e["name"] for group in (capture, inject) for entries in group.values() for e in entries})
    text = (
        '<h3 class="q" id="watchlist">Projects to watch</h3>'
        '<p>CO2CRC follows selected projects and initiatives for what they can tell us about technology, commercial scale, shared infrastructure and Australian development. '
        'The watchlist highlights significant milestones and the evidence still needed to assess progress.</p>' + watch_table(c)
        + f'<details><summary>Design capacity of the watchlist, by development stage ({len(rows)} stages)</summary><p>The watchlist has {n} entries. {shown} have a published capture or injection capacity and appear in the table. '
        'The others stay on the list because they are policy initiatives, shared infrastructure or early projects whose progress matters before a capacity is published. '
        'CO2CRC chose the entries. They cover only part of the global industry and are not a statistically representative sample. '
        f'Gorgon and Moomba are listed here by injection capacity, because CO2CRC follows how much they store. The {GCCSI_NAME} lists the same projects by capture capacity.</p>'
        + table(["Development stage", "Capture facilities", "Annual capture capacity", "Storage sites", "Annual injection capacity", "Projects"],
                rows, caption="Selected projects only: design capacity by development stage. This is not a worldwide total.", numeric=(1, 2, 3, 4))
        + f'<p>The {GCCSI_NAME} reports {tonnes(c.gccsi["global"]["operating_capacity_mtpa"], True)} across operating facilities worldwide. The two figures describe different project populations.</p>')
    text += ('<p class="source-note">Permitting and engineering stages can overlap, so the order does not describe a fixed sequence. '
             'Capture and injection capacities are separate measures and are not added together. Linked names lead to the capacity source. '
             'Each entry with news in the archive can be found by its name in the <a href="#evidence">source library</a>.')
    labels = {"utilisation_capacity": "CO₂ use", "transport_capacity": "CO₂ transport"}
    for kind, entry in other:
        text += f' {esc(entry["name"])} is recorded separately with {labels.get(kind, "other")} capacity of {tonnes(entry["value"], True)}.'
    return text + " Government capacity targets appear in the <a href=\"#policy\">policy section</a>.</p></details>"


def watch_table(c) -> str:
    """Selected projects, those with a verified change in the edition window first."""
    since, window = opening.next_day(c.period["start"]), opening.day_range(opening.next_day(c.period["start"]), c.build_date)
    recent = [r for r in c.watch if since <= r["change_date"] <= c.build_date]
    if not c.watch:
        return "<p>No reviewed entry is available for this edition.</p>"
    def listed(group: list[dict], caption: str) -> str:
        rows = [[f'<b>{esc(r["name"])}</b><br><span class="source-note">{esc(r["country"])}</span>', esc(r["reason"]), esc(r["stage"]), f'{esc(r["change"])}<br><span class="source-note">{esc(ed.source_date(r["change_date"]))}</span>',
                 f'{esc(r["milestone"])}<br><span class="source-note">{esc(r["milestone_date"] or "No date found")}</span>', source_link(r["source_name"], "", r["evidence_date"], r["source_url"]) + (f'<br><span class="source-note">{esc(r["note"])}.</span>' if r["note"] else "")]
                for r in sorted(group, key=lambda r: r["change_date"], reverse=True)]
        return table(["Project", "Why we follow it", "Current verified stage", "What changed and when", "Next documented milestone", "Source"], rows, caption=caption, stack=True)
    earlier = [r for r in c.watch if r not in recent]
    n = len(earlier)
    out = listed(recent, f"Projects to watch: changes since the last board edition, {window}") if recent else "<p>No change was confirmed for these projects in the period. This does not show that nothing happened.</p>"
    if earlier:
        out += ev.details(f'{n} other {plural(n, "project", "projects")} to watch, with an earlier latest change', listed(earlier, "Projects to watch: latest change before this period"))
    return out + '<p class="source-note">“No date found” means that CO2CRC found no date in the sources it read. A planned date is the developer’s own and can change.</p>'


def storage(c) -> str:
    s = c.london["summary"]
    total, end, year, partial, basis = s["cumulative_all_storage_mt"], s["year_end"], s["annual_year"], s["incomplete_year"], s["oil_recovery_basis_mt"]
    order = [k for k in ed.STORAGE_CLASS if k in s["by_storage_class"]]
    cls = s["by_storage_class"]
    rows = [[f'<b>{ed.STORAGE_CLASS[k][0]}</b><br><span class="source-note">{ed.STORAGE_CLASS[k][1]}</span>', str(cls[k]["projects"]),
             mt(cls[k]["cumulative_mt"]), percent(cls[k]["cumulative_mt"], total),
             f'{mt(cls[k]["latest_annual_mt"])} from {cls[k]["latest_annual_projects_with_value"]}'] for k in order]
    have, zero = s["latest_annual_projects_with_value"], s["latest_annual_projects_recorded_zero"]
    return (
        '<h3 class="q" id="recorded-storage">How much geological CO₂ storage has been recorded?</h3>' + charts.composition(c)
        + f'<details><summary>Storage by category, with {year} figures and accounting notes</summary><p>The {esc(c.london["edition"])} edition of the {source_link(LONDON_NAME, url=c.london["source_url"])} records a cumulative '
        f'{tonnes(total)} of CO₂ in {s["project_count"]} entries between {s["year_start"]} and {end}. '
        + (f'{count_word(s["company_aggregates"]).capitalize()} of the entries is a company total covering several sites. ' if s["company_aggregates"] == 1 else "")
        + incomplete_note(c) + 'Approximately '
        f'{percent(cls["eor"]["cumulative_mt"], total, 0)} of this volume is associated with {term("eor", "enhanced oil recovery")}, where CO₂ is injected into '
        f'oil reservoirs to increase production. Dedicated geological storage accounts for approximately {percent(cls["dedicated"]["cumulative_mt"], total, 0)}.</p>'
        + table(["Storage category", "Entries", f'Cumulative storage, {s["year_start"]}–{end}', "Share", f"Recorded for {year}, and number of entries"],
                rows, ["Total", str(s["project_count"]), mt(total), "100%", f'{mt(s["latest_annual_all_storage_mt"])} from {have}'],
                caption="Recorded CO₂ volumes, by storage category", numeric=(1, 2, 3, 4))
        + cite(c, "Recorded CO₂ volumes, by storage category", [src_london(c)],
               "CO2CRC derived the dedicated and associated categories from the storage type of each project.")
        + '<p><b>Figures to two decimal places</b></p>' + table(["Storage category", f'Cumulative storage, {s["year_start"]}–{end}', f"Recorded for {year}"],
            [[ed.STORAGE_CLASS[k][0], mt(cls[k]["cumulative_mt"], 2), mt(cls[k]["latest_annual_mt"], 2)] for k in order],
            ["Total", mt(total, 2), mt(s["latest_annual_all_storage_mt"], 2)], numeric=(1, 2)) + '<p>Each figure is rounded once from the source value. Rounded parts may therefore not add exactly to the rounded total.</p>'
        + f'<p>{f"The latest year with near-complete reporting is {year}. " if partial else ""}For {year}, the register contains annual storage figures for {have} entries, totalling {tonnes(s["latest_annual_all_storage_mt"])}. '
        f'The other {s["latest_annual_projects_missing"]} have no figure for that year. They may have closed, may have started later or may not have published a figure. '
        + (f'{count_word(zero).capitalize()} {plural(zero, "entry", "entries")} recorded zero. ' if zero else "")
        + (f'For {partial["year"]}, {partial["projects_with_value"]} entries have reported {tonnes(partial["mt"])} so far. This is not a full-year total and cannot be compared with {year}. ' if partial else "")
        + 'Some historical values are averages derived from cumulative disclosures and are not direct annual measurements.</p>'
        '<p class="source-note">The register identifies enhanced oil recovery projects. CO2CRC derived the other two categories from each project\'s storage type, '
        'so individual classifications carry some uncertainty.</p>'
        '<p class="source-note">Accounting for enhanced oil recovery varies by project. Some reported volumes include CO₂ that returns with the oil and is injected again. '
        f'Of the {tonnes(cls["eor"]["cumulative_mt"])} in this category, {tonnes(basis["net"])} is reported as net storage. A further {tonnes(basis["gross"])} is injected CO₂ with no deduction for recycling, '
        f'{tonnes(basis["received"])} is CO₂ received for injection, and the source of the other {tonnes(basis["not_stated"])} does not state how it was measured. '
        'These volumes are not independently verified reductions in emissions. Tonnes captured, injected, retained underground and avoided as net emissions are different measures.</p></details>')


# ----------------------------------------------------------------- section 4

def australian_facilities(c) -> list[dict]:
    """Operating facilities joined on the distinctive word in their name, within Australia only."""
    register = {r["project_id"]: r for r in c.projects.values() if r["primary_country"] == "Australia" and r["lifecycle_stage"] == "operating"}
    inject = {r["project_id"]: r for r in c.capacities if r["capacity_basis"] == "storage_injection_capacity"}
    latest = c.model["australia"]["latest"]
    status = {r["project_id"]: r for r in c.au_projects if r["project_id"]}
    out = []
    for facility in c.gccsi_operating:
        if facility["country"] != "Australia":
            continue
        hits = [p for p in register.values() if p["canonical_name"].split()[0].lower() in facility["project_name"].lower()]
        project = hits[0] if len(hits) == 1 else None
        key = project["canonical_name"].split()[0] if project else facility["project_name"]
        place = next((r["place"] for r in c.locations if r["project"].startswith(key)), "")
        pid = project["project_id"] if project else ""
        annual = [r for r in c.london_annual if r["country"] == "Australia" and key.lower() in r["project_name"].lower() and as_number(r["actual_stored_mt"]) is not None]
        out.append({
            "name": project["canonical_name"] if project else facility["project_name"],
            "operator": project["organisations"].replace("|", ", ") if project else "Data unavailable",
            "place": place.split(", ")[-1] if place else "Data unavailable",
            "since": facility["expected_operational_year"] or "Data unavailable",
            "capture": facility["capture_capacity_mtpa"], "inject": inject.get(pid),
            "id": pid, "status": status.get(pid), "annual": latest.get(pid, {}).get("annual_injection"),
            "available": latest.get(pid, {}).get("available_for_injection"),
            "london": max(annual, key=lambda r: r["year"], default=None),
            "total": latest.get(pid, {}).get("cumulative_injection"),
        })
    return out


def reported_quantity(row: dict) -> str:
    """As the operator states it: exact tonnes stay exact and rounded figures keep their qualifier."""
    unit = row["unit"].replace("CO2e", "CO₂e").replace("CO2", "CO₂")
    value = row["value"]
    if unit.startswith("t "):
        value, unit = f"{float(value):,.0f}", "tonnes " + unit[2:]
    return f'{esc((row["qualifier"] + " ").capitalize() if row["qualifier"] else "")}{esc(value)} {esc(unit)}'


def share_injected(annual: dict | None, available: dict | None) -> str:
    """Share of the CO₂ available for injection that was injected, for one period and unit only."""
    if not annual or not available or any(annual[k] != available[k] for k in ("period_start", "period_end", "unit")):
        return ""
    return percent(annual["value"], available["value"])


def partial_year(row: dict) -> str:
    return "" if row["full_period"] == "yes" else " This was a partial operating year and has not been scaled up."


def section_australia(c) -> str:
    au, g = c.gccsi["australia_operating"], c.gccsi["global"]
    asof = month_year(c.gccsi["data_asof"])
    rows, sites, evidence = [], australian_facilities(c), []
    for f in sites:
        sources = [source_link(f"{GCCSI_NAME} (capture capacity)", url=c.gccsi["source_url"])]

        def cited(row: dict, what: str) -> None:
            evidence.append(row)
            where = f', {row["locator"]}' if row["locator"] else ""
            sources.append(source_link(f'{row["source_name"]}{where} ({what})', "", row["source_date"], row["source_url"]))

        annual = "No comparable annual figure was found"
        if f["annual"]:
            annual = f'{reported_quantity(f["annual"])}<br><span class="source-note">{esc(f["annual"]["period_label"])}.{partial_year(f["annual"])}</span>'
            cited(f["annual"], "annual figure")
        elif f["london"]:
            annual = f'{mt(f["london"]["actual_stored_mt"], 2)} CO₂<br><span class="source-note">{esc(f["london"]["year"])}, from the London Register</span>'
            sources.append(source_link("London Register (annual figure)", url=c.london["source_url"]))
        total = "Data unavailable"
        if f["total"]:
            total = f'{reported_quantity(f["total"])}<br><span class="source-note">{esc(f["total"]["period_label"])}</span>'
            cited(f["total"], "cumulative figure")
        inject, designed = f["inject"], "Data unavailable"
        if inject:
            designed = mt(inject["nameplate_mtpa"], 1, True)
            if "CO2e" in inject["capacity_status"]:
                designed = f'Up to {as_number(inject["nameplate_mtpa"]):.1f} Mt CO₂e/year, depending on CO₂e availability'
        status, started, limits = f["status"], esc(f["since"]), "None recorded"
        if status:
            evidence.append(status)
            started = f'{ed.source_date(status["first_injection"])}<br><span class="source-note">first injection</span>'
            limits = f'{esc(status["constraint"])}<br><span class="source-note">{source_link(status["source_name"] + ", " + status["locator"], "", status["source_date"], status["source_url"])}</span>'
        rows.append([f'<b>{esc(f["name"])}</b><br><span class="source-note">{esc(f["operator"])}, {esc(f["place"])}</span>', started,
                     mt(f["capture"], 1, True), designed, annual, total, limits, "; ".join(dict.fromkeys(sources))])
    where = ed.join_list([f'{f["name"].replace(" CCS", "")} in {f["place"]}' for f in sites])
    # Say that annual figures cannot be combined only while that is true of the data.
    basis = {(f["annual"]["unit"].split()[-1], f["annual"]["period_label"], f["annual"]["volume_basis"], bool(f["annual"]["qualifier"])) if f["annual"] else
             ("CO2", f["london"]["year"], "", False) if f["london"] else None for f in sites}
    if None in basis:
        caveat = ("A comparable annual injection figure was not found for every facility, so Australia's combined annual "
                  "storage performance cannot be calculated.")
    elif len(basis) > 1:
        caveat = ("The latest annual figures differ in period, unit, precision or reporting basis, so Australia's combined annual storage "
                  f'performance cannot be calculated from them. {term("co2e", "CO₂e")} and {term("co2", "CO₂")} are not interchangeable.')
    else:
        caveat = "The latest annual figures cover the same period and use the same unit."
    gorgon = next((r for r in c.iea_rows if r["project_name"] == "Gorgon CCS"), None)
    annual_au = [f["annual"] for f in sites if f["annual"]]
    out = [
        design.section(4, "australia", "Australia\'s position in global CCS deployment", "How are Australia’s operating projects performing?",
        f'Australia operates {count_word(au["facilities"])} commercial CCS {plural(au["facilities"], "facility", "facilities")}, {esc(where)}. Together, they account for '
        f'approximately {tonnes(au["capture_capacity_mtpa"])} of annual design capture capacity. This is about '
        f'{percent(au["capture_capacity_mtpa"], g["operating_capacity_mtpa"])} of the global operating capture capacity reported by the {GCCSI_NAME} in {asof}.'), difference(c, sites), charts.gorgon_share(c), site_profiles(c, sites),
        f'<p class="source-note">The combined {tonnes(au["capture_capacity_mtpa"], True)} is what the capture plants were built to handle. The operators report what was injected, in tonnes of CO₂ equivalent and for financial years. The two cannot be divided to show how fully the plants are used.</p>' if annual_au else "",
        f'<details><summary>Complete source table for {len(rows)} facilities</summary>' + table(["Facility and operator", "Operating since", "Design capture capacity", "Design injection capacity",
               "Latest reported annual injection", "Cumulative injection", "Reported operating constraint", "Sources"], rows,
              caption="Operating commercial CCS facilities in Australia", wide=True)
        + cite(c, "Operating commercial CCS facilities in Australia", [src_gccsi(c), *unique_sources(evidence)])
        + '<p>Capture and injection capacity are shown separately because they measure different stages, even where the values are the same. '
        f'The injection capacities use different units and are not added together. {caveat}</p></details>',
    ]
    if gorgon and as_number(gorgon["capacity_mtpa"]) and as_number(gorgon["capacity_mtpa"]) != as_number(gorgon["announced_capacity_mtpa"]):
        out.append(f'<p class="source-note">Sources differ on Gorgon. The IEA database lists an announced capture capacity of {gorgon["announced_capacity_mtpa"]} Mt/year and its own '
                   f'estimate of {gorgon["capacity_mtpa"]} Mt/year. The percentage of global capacity above uses {GCCSI_NAME} figures throughout.</p>')
    out += [performance_history(c), ev.safeguard(c)]
    briefs = [b for b in ed.valid_briefs(c.briefs, c.build_date) if b["placement"] in ("australia", "both")
              and ed.recorded_in_period(b, c.fresh, c.period)]
    briefs.sort(key=lambda b: int(b["priority"]) if b["placement"] == "australia" else 2)
    news = len(out)
    if briefs:
        rows = [[f'<b>{esc(b["headline"])}</b><br>{esc(b["summary"])}<br><span class="source-note">CO2CRC analysis: {esc(b["why_it_matters"])}</span>',
                 (f'{esc(b["previous_status"])} → {esc(b["current_status"])}' if b["previous_status"] else esc(b["current_status"])),
                 source_link(b["source_name"], b["source_type"], b["source_date"], b["source_url"]) + also_from(b)] for b in briefs]
        out.append(table(["Development", "Status", "Source"], rows, stack=True))
    else:
        recent = [r for r in c.fresh if ed.in_period(r, c.period) and "Australia" in r.get("_places", [])
                  and r.get("section") in ("projects", "policy", "markets")]
        recent.sort(key=lambda r: (r.get("co2crc_relevance") == "high", r["briefing_date"], r["id"]), reverse=True)
        lines = [i for i in (public_item(c, r) for r in recent) if i["line"]]
        out.append(also_recorded(lines) if lines else
                   "<p>No relevant Australian developments were identified in the sources monitored during this period.</p>")
    out[news:] = [ev.details(f"Recent Australian developments ({len(briefs)})" if briefs else "Recent Australian developments", "".join(out[news:]), "australia-news")]
    proposed = [r for r in c.au_projects if r["group"] == "proposed"]
    if proposed:
        late = {id(r) for r in ed.due_for_review(proposed, c.build_date)}
        out.append(ev.details(f"Status of {len(proposed)} other Australian projects", table(
            ["Project", "Latest verified status", "Next milestone", "Still outstanding", "Evidence"],
            [[f'<b>{esc(r["name"])}</b><br><span class="source-note">{esc(r["operator"])}</span>', esc(r["status"]), esc(r["next_milestone"]), esc(r["outstanding"]),
              source_link(r["source_name"] + (f', {r["locator"]}' if r["locator"] else ""), "", r["evidence_date"], r["source_url"])
              + ('<br><span class="source-note">Due for review. The status may have changed.</span>' if id(r) in late else "")] for r in proposed],
            caption="Selected proposed projects, with the date of the latest evidence", stack=True)
            + '<p class="source-note">CO2CRC reviews this evidence each quarter. A gap here means that CO2CRC has not found a statement. It does not mean that none exists.</p>', "australia-proposed"))
    out.append(ev.details(f"How Australian policy affects CCS ({len(c.au_policy)} topics)", table(["Topic", "Current arrangement", "Source"],
                     [[f'<b>{esc(r["topic"])}</b>', esc(r["text"]), source_link(r["source_name"], "", r["source_date"], r["source_url"])
                       + f'<br><span class="source-note">Reviewed {long_date(r["reviewed"])}</span>'] for r in c.au_policy], stack=True), "australia-policy"))
    return "".join(out)


def site_profiles(c, sites: list[dict]) -> str:
    """The same measures in the same order for each operating facility, with its own injection history below."""
    measured = {p["project_id"]: p for p in c.projects_measured}
    history = {f["id"]: ev.series(c, measured[f["id"]]) for f in sites if f["id"] in measured}
    top = max((o["mt"] for rows in history.values() for o in rows if o["mt"] is not None), default=1)
    out = []
    for f in sites:
        status, cites, facts = f["status"], [], []

        def add(label: str, value: str, row: dict | None = None) -> None:
            source = ""
            if row:
                cites.append(row)
                source = f'<br><span class="source-note">{source_link(row["source_name"] + (", " + row["locator"] if row["locator"] else ""), "", row["source_date"], row["source_url"])}</span>'
            facts.append(f"<div><dt>{esc(label)}</dt><dd>{value}{source}</dd></div>")

        add("Operator and state", f'{esc(f["operator"])}, {esc(f["place"])}')
        add("First injection", esc(month_year(status["first_injection"][:7])) if status and status["first_injection"] else esc(f["since"]))
        add("Design capture capacity", f'{mt(f["capture"], 1, True)}<br><span class="source-note">{source_link(GCCSI_NAME, url=c.gccsi["source_url"])}, {month_year(c.gccsi["data_asof"])}</span>')
        if f["annual"]:
            o = ev.latest_of(history.get(f["id"], [])) or None
            text = ev.quantity(o) if o and o["shown"] == f["annual"]["period_label"] else reported_quantity(f["annual"])
            add(f'Reported injection, {f["annual"]["period_label"]}', text + partial_year(f["annual"]), f["annual"])
        elif f["london"]:
            add(f'Recorded storage, {f["london"]["year"]}', f'{mt(f["london"]["actual_stored_mt"], 2)} CO₂<br><span class="source-note">{source_link("London Register", url=c.london["source_url"])}</span>')
        else:
            add("Reported injection", "No comparable annual figure was found")
        if f["total"]:
            add("Cumulative injection", f'{reported_quantity(f["total"])}<br><span class="source-note">{esc(f["total"]["period_label"])}</span>', f["total"])
        if status and status["constraint"]:
            add("Reported constraint", esc(status["constraint"]), status)
        share, a, b = share_injected(f["annual"], f["available"]), f["annual"], f["available"]
        ratio = ""
        if share:
            cites.append(b)
        if share and "gorgon" not in c.findings:
            part = 100 * float(a["value"]) / float(b["value"])
            ratio = (f'<h4>Share of available reservoir CO₂ injected</h4><div class="share" role="img" aria-label="{share} of the CO₂ available for injection was injected"><i class="f-blue" style="width:{part:.2f}%"></i></div>'
                     f'<p><b>{share}.</b> In the {esc(a["period_label"])}, {esc(f["name"])} injected {reported_quantity(a)} of the {reported_quantity(b)} removed from gas and available for injection. '
                     'This share does not measure use of design capacity or compliance with regulatory conditions.</p>')
        chart = ""
        if history.get(f["id"]):
            chart = f'<h4>Annual injection, million tonnes of CO₂e</h4>{ev.columns_of(history[f["id"]], top, f["name"])}'
            if any(not o["full"] for o in history[f["id"]]):
                chart += '<p class="source-note">Striped columns are partial years. They have not been scaled up.</p>'
        out.append(f'<article class="site" id="site-{esc(f["id"] or f["name"].split()[0].lower())}"><h3>{esc(f["name"])}</h3><dl>{"".join(facts)}</dl>{chart}{ratio}'
                   + cite(c, f'{f["name"]}: injection and operating profile', [src_gccsi(c), *unique_sources(cites)], f"{a['value']} ÷ {b['value']} = {share} of the CO₂ available for injection." if share else "") + "</article>")
    return f'<div class="sites">{"".join(out)}</div><p class="source-note">Both injection charts use one scale. {term("co2e", "CO₂e")} and {term("co2", "CO₂")} are not interchangeable, and design injection rates are in the complete table.</p>'


def difference(c, sites: list[dict]) -> str:
    """A reviewed conclusion about the two profiles, with the operators' own statements and dates."""
    out = []
    for p in (p for p in c.points if p["placement"] == "australia"):
        rows = [r for f in sites for r in (f["status"], f["annual"]) if r]
        sources = {r["source_url"].split("#")[0]: source_link(r["source_name"] + (f', {r["locator"]}' if r["locator"] else ""), "", r["source_date"], r["source_url"]) for r in rows}
        out.append(f'<div class="why"><h3>{esc(p["heading"])}</h3><p>{esc(p["text"])}</p><p class="source-note">CO2CRC assessment, reviewed {long_date(p["reviewed"])}, of statements by the operators and partners. The operators state each constraint. The comparison is CO2CRC’s. Sources: {"; ".join(sources.values())}</p></div>')
    return "".join(out)


def performance_history(c) -> str:
    """Earlier operator figures, kept with their own dates."""
    label = {"annual_injection": "Injected in the period", "available_for_injection": "Available for injection", "cumulative_injection": "Cumulative injection"}
    rows = sorted(c.model["australia"]["facility_performance"], key=lambda r: (r["name"], r["measure"], r["period_end"]), reverse=True)
    if not rows:
        return ""
    return (f'<details><summary>Every operator figure, by period ({len(rows)})</summary>' + table(
        ["Facility", "Measure", "Amount", "Reporting period", "Basis", "Source"],
        [[esc(r["name"]), label[r["measure"]], reported_quantity(r), esc(r["period_label"]) + partial_year(r), esc(r["volume_basis"].capitalize()),
          source_link(r["source_name"] + (f', {r["locator"]}' if r["locator"] else ""), "", r["source_date"], r["source_url"])] for r in rows], wide=True)
        + "<p>Annual and cumulative figures come from different documents and can cover different periods. They are not combined.</p></details>")


# ----------------------------------------------------------------- section 5

def named(programmes: list[dict]) -> str:
    return ed.join_list([f'{p["programme"]} ({p["country"]})' for p in programmes])


def paid_statement(c) -> str:
    """What is known about payments, with programme spending apart from payments on single awards."""
    places = sorted({d["country"] for d in c.decisions if d["amount_type"] == "payment"})
    f = c.findings.get("payments")
    awards = bool(f and f["inputs"].get("positive"))
    said = f"Programme-level expenditure was identified for {ed.join_list(places)}. " if places else "No programme-level expenditure was identified. "
    return said + (f"US federal records {'also ' if places else ''}show payments on selected individual awards. These records do not establish total programme spending." if awards else "")


def section_funding(c) -> str:
    f = c.funding
    groups = defaultdict(list)
    for p in c.programmes:
        groups[p["limit_group"]].append(p)
    apart = [p for g in ("estimate", "not-approved", "no-limit") for p in groups[g]]
    paid = [d for d in c.decisions if d["amount_type"] == "payment"]
    sums: dict[str, list] = defaultdict(lambda: [0, 0.0])
    for r in c.commitments:
        value = as_number(r["reported_value_aud"])
        if value is not None:
            sums[r["category"]][0] += 1
            sums[r["category"]][1] += value
    n, m, limit = f["ccs_specific_programmes"], f["dedicated_limit_programmes"], money(f["dedicated_limit_aud"])
    lead = charts.programme_limits(c) if m else f"<p>{esc(programme_statement(c))}</p>"
    awarded = [d for d in c.decisions if d["amount_type"] != "payment"]
    capex = sums["project_capex"]
    us = '<p><a href="#us-awards">US payments by award</a></p>' if ev.us_awards(c) else ""
    out = [
        design.section(5, "funding", "Government funding and commercial investment", "How much support has been promised, awarded and paid?"), lead,
        '<div class="panels">'
        f'<div><h3>Programme limits</h3><p class="big">{limit if m else "None"}</p><p>The most that can be paid over the lifetime of {count_word(m)} programmes. Not annual spending. Converted at rates of {long_date(c.model["fx_asof"])}.</p><p><a href="#funding-programmes">All {f["programmes_tracked"]} programmes, periods and currencies</a></p></div>'
        f'<div><h3>Awarded or contracted</h3><p class="big">No consistent total</p><p>{len(awarded)} documented decisions at different stages. They draw on the programmes and are never added to the limits.</p><p><a href="#funding-decisions">Every decision</a></p></div>'
        f'<div><h3>Paid</h3><p class="big">Incomplete data</p><p>{esc(paid_statement(c))} Elsewhere spending is unknown, not zero.</p>{us}</div>'
        f'<div><h3>Commercial project costs</h3><p class="big">Not added</p><p>{capex[0]} announcements give an estimated cost. Many cover plant that is not CCS.</p><p><a href="#funding-reported">Reported amounts by type</a></p></div></div>',
        ev.details("How the four measures differ", table(["Funding measure", "Amount", "Explanation"], [
            ["<b>How much government support has been announced?</b><br>Separate published limits for CCS", limit,
             f'The most that can be paid over the lifetime of {esc(named(groups["dedicated"]))}. It is not annual spending.'],
            ["Published limits that also cover other technologies", money(f["whole_programme_limit_aud"]),
             f'Whole amounts for {count_word(len(groups["whole-programme"]))} programmes, including UK support for two clusters that also covers hydrogen. The CCS share is not published, so this is not a CCS figure and is not added to the one above.'],
            ["Estimates, proposals and measures without a limit", "Not added", esc(named(apart)) + ". The table below shows each amount and why it is left out."],
            ["<b>How much has been awarded or contracted?</b>", "No consistent total",
             "Published decisions include allocations, projects selected for negotiations and contracts with conditional payment limits. The available disclosures do not support a consistent total for signed awards or payments."],
            ["<b>How much has actually been paid?</b>", "Incomplete data",
             esc(paid_statement(c)) + " For other programmes, expenditure is recorded as unknown."]],
            caption="Government support for CCS", numeric=(1,), stack=True)),
        cite(c, "Government support for CCS", unique_sources(c.programmes) + unique_sources(c.decisions), "CO2CRC added the limits of " + (named(groups["dedicated"]) or "no programme") + ". " + fx_note(c)),
        programme_tables(c), funding_bridge(c), ev.us_awards(c), ev.eu_projects(c),
        '<h3 class="q" id="funding-reported">What has been reported in individual announcements?</h3>',
        f'<p>These amounts come from individual announcements recorded in {esc(c.news_period)} and from periodic industry reports. They describe different things, may overlap and should not be added together.</p>']
    rows = []
    for key, (label, text) in ed.FUNDING_CATEGORY.items():
        count, value = sums[key]
        rows.append([label, str(count), money(value) if count else "No amount recorded", esc(text)])
    out.append(ev.details(f"Reported amounts by type ({len(rows)} types)", table(["Type of announcement", "Announcements", "Amounts reported", "What it means"], rows,
                     caption="Amounts reported in individual announcements", numeric=(1, 2), stack=True)))
    out.append(announcement_table(c))
    largest = sorted((r for r in c.commitments if r["category"] == "project_capex"), key=lambda r: -(as_number(r["reported_value_aud"]) or 0))[:4]
    share = "Not separately identified. The cost covers a larger development"
    out.append('<details><summary>The four largest estimated project costs</summary>' + table(
        ["Announcement", "Amount", "Status", "Cost attributable to CCS"],
        [[f'<span class="source-title">{esc(r["headline"])}</span>' + (f'<br><a href="{esc(r["source_url"])}" target="_blank" rel="noopener">{source_label(r["source_url"], c)}</a>' if r["source_url"] else ""),
          money(r["reported_value_aud"]), esc(r["commitment_status"].capitalize()),
          share if r["ccs_specific_share_known"].startswith("no ") else "Not stated in the record"] for r in largest], numeric=(1,))
        + "<p>The approximately US$7 billion Tangguh development in Indonesia includes gas production and carbon capture infrastructure. The available information does not identify the cost of CCS alone.</p></details>")
    out.append(f'<p class="source-note">Amounts are converted to Australian dollars at official exchange rates of {long_date(c.model["fx_asof"])}, whatever the date of the announcement. '
               'The rates come mainly from the <a href="https://www.rba.gov.au/statistics/frequency/exchange-rates.html" target="_blank" rel="noopener">Reserve Bank of Australia</a> and are updated each week. '
               f'{esc(rate_effect(c))}'
               'CO2CRC does not track every government programme.</p>')
    return "".join(out)


def source_label(url: str, c) -> str:
    """A publisher's list of reports is never described as the original source."""
    return "Publisher’s publications index" if url in {r["index_url"] for r in c.reports.values()} else "Read original source"


def programme_tables(c) -> str:
    fx = {r["currency"]: r["exchange_rate_to_aud"] for r in c.reconciliation if r["exchange_rate_to_aud"]}

    def original(row: dict) -> str:
        return ed.amount_text(row["amount"], row["currency"], row["qualifier"]) or "No amount published"

    rows = []
    for group, (label, adds) in _funding.LIMIT_GROUP.items():
        items = [p for p in c.programmes if p["limit_group"] == group]
        if not items:
            continue
        total = sum(p["added_aud"] or 0 for p in items)
        rows.append([f'{label}: {money(total)} in total' if adds else f"{label}: not added"])
        for p in items:
            period = _funding.period_of(p)
            rows.append([f'<b>{esc(p["programme"])}</b><br><span class="source-note">{esc(p["country"])}. {esc(p["instrument"])}</span>',
                         esc(original(p)) + (f'<br><span class="source-note">{esc(period)}</span>' if period else ""),
                         esc(ed.amount_text(p["ccs_amount"], p["currency"], p["qualifier"]) or "Not published"),
                         money(p["added_aud"]) if adds else ("–" if p["amount_aud"] is None else f'({money(p["amount_aud"])})'),
                         esc(p["limit_reason"]) + "." + (f'<br><span class="source-note">{esc(p["public_note"])}</span>' if p["public_note"] else ""),
                         source_link(p["source"] + (f', p. {p["page"]}' if p["page"] else ""), "", p["source_date"], p["source_url"])])
    decisions = [[f'<b>{esc(d["description"])}</b><br><span class="source-note">{esc(d["country"])}. {esc(d["instrument"])}</span>',
                  esc(_funding.DECISION_STAGE[d["stage"]]), esc(original(d)), money(_funding.to_aud(d["amount"], d["currency"], fx)) if d["currency"] in fx else "Not converted",
                  esc(d["conditionality"] or "Not stated") + f'<br><span class="source-note">Payments: {esc(d["payment_status"])}</span>', esc(d["public_note"]),
                  source_link(d["source"] + (f', p. {d["page"]}' if d["page"] else ""), "", d["source_date"], d["source_url"])] for d in c.decisions]
    return (f'<details id="funding-programmes"><summary>All {len(c.programmes)} programmes, and how the total was calculated</summary>' + table(
        ["Programme", "Published amount and period", "Amount for CCS", "Australian dollars", "Why it is or is not added", "Source"], rows,
        caption="Government programmes tracked by CO2CRC. Amounts in brackets are shown for scale and are not added", numeric=(3,), wide=True)
        + f'</details><details id="funding-decisions"><summary>Selections, awards, contracts and payments ({len(decisions)})</summary>' + table(
        ["Project or programme", "Stage", "Amount", "Australian dollars", "Conditions and payment", "Explanation", "Source"], decisions,
        caption="Documented decisions. Amounts at different stages are not added together", numeric=(3,), wide=True)
        + "</details>" + design.export("funding", "Download the funding evidence (CSV)", list(c.reconciliation[0]), [list(r.values()) for r in c.reconciliation]))


def funding_bridge(c) -> str:
    """How separate figures from one country relate to each other."""
    out = []
    for topic in dict.fromkeys(n["topic"] for n in c.funding_notes):
        rows = [[esc(n["item"]), esc(ed.amount_text(n["amount"], n["currency"]) or "No amount given"), esc(n["treatment"]),
                 esc(n["explanation"]) + (f'<br><span class="source-note">{source_link(n["source_name"], "", n["source_date"], n["source_url"])}</span>' if n["source_url"] else "")]
                for n in sorted((n for n in c.funding_notes if n["topic"] == topic), key=lambda n: int(n["order"]))]
        out.append(f"<details><summary>How the {esc(topic)} figures relate</summary>" + table(["Item", "Amount", "Where it is counted", "Explanation"], rows, numeric=(1,), caption=f"{esc(topic)} funding, from the overall limit to its parts") + "</details>")
    return "".join(out)


def announcement_table(c) -> str:
    listed = [r for r in c.reconciliation if r["record_type"] == "Announcement"]
    rows = []
    for label in dict.fromkeys(r["classification"] for r in listed):
        rows.append([esc(label)])
        for r in sorted((r for r in listed if r["classification"] == label), key=lambda r: -(as_number(r["amount_aud"]) or 0)):
            repeat = r["reason"] if "counted once" in r["reason"] else ""
            rows.append([f'<span class="source-title">{esc(r["programme_or_project"])}</span><br><span class="source-note">{esc(r["country"])}</span>',
                         esc(ed.amount_text(r["original_amount"], r["currency"])), money(r["amount_aud"]), esc((r["stage"] or "Not stated").capitalize()),
                         esc(". ".join(x for x in ("Another report of an announcement already listed, counted once" if repeat else "", r["public_note"]) if x)),
                         (f'<a href="{esc(r["source_link"])}" target="_blank" rel="noopener">{source_label(r["source_link"], c)}</a>' if r["source_link"] else "No link available")])
    return (f'<details id="funding-announcements"><summary>Government announcements, one by one ({len(listed)})</summary>' + table(
        ["Headline as recorded by CO2CRC", "Amount", "Australian dollars", "Stage", "Notes", "Source"], rows, numeric=(2,), wide=True) + "</details>")


# ----------------------------------------------------------------- section 6

def worldwide_card(c) -> str:
    g, s = c.gccsi["global"], c.london["summary"]

    def row(label: str, value: str) -> str:
        return f'<div class="cc-row"><span>{esc(label)}</span><b>{esc(value)}</b></div>'

    return (
        '<div class="cc-name">Worldwide</div><div class="cc-region">Summary of current sources</div>'
        f'<div class="cc-sec"><div class="cc-hd">{GCCSI_NAME}, {month_year(c.gccsi["data_asof"])}</div>'
        + row("Operating CCS facilities", f'{g["operating_facilities"]:,}')
        + row("Annual operating capture capacity", mt(g["operating_capacity_mtpa"], 0, True))
        + f'</div><div class="cc-sec"><div class="cc-hd">London Register {esc(c.london["edition"])}</div>'
        + row(f'Recorded storage, {s["year_start"]}–{s["year_end"]}', mt(s["cumulative_all_storage_mt"]))
        + row("Entries in the register", str(s["project_count"]))
        + '</div><div class="cc-sec"><div class="cc-hd">Government programmes tracked</div>'
        + row("Separate limits for CCS, up to", money(c.funding["dedicated_limit_aud"]))
        + row("Limits covering other technologies too", money(c.funding["whole_programme_limit_aud"]))
        + f'</div><div class="cc-sec"><div class="cc-hd">CO2CRC records, {esc(month_range(r["briefing_date"] for r in c.fresh))}</div>'
        + row("Source records", f"{len(c.fresh):,}")
        + '</div><div class="cc-hint">Select a country for its own summary.</div>')


def regional_table(c) -> str:
    kinds = ("ccs_public_funding_event", "mixed_public_funding", "private_investment", "project_capex")
    value: dict[tuple, float] = defaultdict(float)
    seen = set()
    for r in c.regional_money:
        value[(r["region"], r["category"])] += float(r["reported_value_aud"])
        seen.add((r["region"], r["category"]))

    def amount(region: str, kind: str) -> str:
        return money(value[(region, kind)]) if (region, kind) in seen else "None recorded"

    rows = [[esc(ed.REGION.get(r["region"], r["region"])), f'{int(r["events"]):,}', *(amount(r["region"], k) for k in kinds)] for r in c.regional]
    return ('<h3 class="q" id="regions">Geographical distribution of recorded CCS developments</h3>' + ev.details(f"Records and reported amounts in {len(rows)} regions", table(
        ["Region", "Source records", *(ed.FUNDING_CATEGORY[k][0] for k in kinds)], rows,
        ["All records", f'{c.model["reconciliation"]["global_events"]:,}', *(money(sum(v for (_, k2), v in value.items() if k2 == k)) for k in kinds)],
        caption=f'Source records from {esc(month_range(r["briefing_date"] for r in c.fresh))}, with reported amounts by type', numeric=(1, 2, 3, 4, 5), wide=True)
        + '<p class="source-note">Each source record is counted once, where the project is located or, for policy, in the responsible country. Several records can describe one event. '
        'Company headquarters do not determine location. Records covering several countries, the whole world or a location still under review have their own rows. European Union-wide '
        'measures are not assigned to individual member states. The financial columns measure different things and should not be added together. Some project '
        'costs include plant that is not CCS. Supplier contracts, proposals, cancelled projects and withdrawn funding are excluded from this table.</p>'))


# ----------------------------------------------------------------- section 7

def section_policy(c) -> str:
    ordered = sorted(c.milestones, key=lambda m: m["relevant_date"])
    ahead = [m for m in ordered if m["relevant_date"] >= c.build_date]
    past = [m for m in reversed(ordered) if m["relevant_date"] < c.build_date]
    out = [design.section(7, "policy", "Policy commitments, regulation and upcoming deadlines", "Which rules and deadlines come next?",
                          (f'The next date in this list is {esc(ahead[0]["date_label"])}: {esc(ahead[0]["instrument"])} ({esc(ahead[0]["jurisdiction"])}). ' if ahead else "")
                          + "Binding requirements are kept apart from government objectives, company plans and commercial deadlines.")]
    for p in (p for p in c.points if p["placement"] == "policy"):
        backing = "; ".join(source_link(name, url=url) for name, url in point_sources(c, p))
        out.insert(1, f'<div class="why"><h3>{esc(p["heading"])}</h3><p>{esc(p["text"])}</p><p class="source-note">CO2CRC assessment, reviewed {long_date(p["reviewed"])}.{" Sources: " + backing + "." if backing else ""}</p></div>')

    def rows(items: list[dict]) -> list[list[str]]:
        return [[f'<b>{esc(m["date_label"])}</b><br><span class="source-note">{esc(m["date_type"])}</span>',
                 f'{esc(m["jurisdiction"])}<br><span class="source-note">{esc(m["authority"])}</span>', esc(m["instrument"]),
                 esc(m["requirement"]) + (f'<br><span class="source-note">{esc(m["note"])}</span>' if m["note"] else ""),
                 f'{esc(ed.POLICY_CLASS[m["classification"]][0])}<br><span class="source-note">Status: {esc(ed.milestone_status(m, c.build_date))}</span>',
                 source_link(m["source_name"], url=m["source_url"]) + f'<br><span class="source-note">{"Published " + esc(ed.source_date(m["source_date"])) if m["source_date"] else "Publication date not recorded"}</span>'] for m in items]

    head = ["Effective or target date", "Jurisdiction and responsible body", "Instrument or project", "Requirement or intended milestone", "Type and status", "Source and its date"]
    if ahead:
        out.append(table(head, rows(ahead[:4]), caption=f"The next {count_word(len(ahead[:4]))} dates" if len(ahead) > 1 else "The next date", stack=True))
    if ahead[4:]:
        out.append(ev.details(f"{len(ahead) - 4} later {plural(len(ahead) - 4, 'date')}", table(head, rows(ahead[4:]), caption="Later dates", stack=True)))
    if past:
        out.append(ev.details(f"Recent changes and dates that have passed ({len(past)})", table(head, rows(past), caption="Recent changes and dates that have passed", stack=True)))
    out.append(ev.details(f"How commitments are classified ({len(ed.POLICY_CLASS)} types)", '<dl class="key three">' + "".join(f"<div><dt>{esc(a)}</dt><dd>{esc(b)}</dd></div>" for a, b in ed.POLICY_CLASS.values()) + "</dl>"))
    if c.milestones:
        out.append(f'<p class="source-note">CO2CRC last reviewed these entries against their sources on {long_date(max(m["reviewed"] for m in c.milestones))}. '
                   'The list is selective. A date that has passed is not treated as completed unless a source confirms the outcome.</p>')
    else:
        out.append('<p class="source-note">No policy entries had been reviewed by the date of this edition.</p>')
    recent = [r for r in c.fresh if r.get("section") == "policy" and ed.in_period(r, c.period) and r.get("co2crc_relevance") in ("high", "medium")]
    recent.sort(key=lambda r: (r.get("co2crc_relevance") == "high", r["briefing_date"], r["id"]), reverse=True)
    if recent:
        out.append(ev.details(f"Policy developments recorded in this period ({len(recent)})", f'<p>{len(recent):,} {plural(len(recent), "record concerns", "records concern")} CCS policy or regulation. '
                   'Several may describe the same measure. Those most relevant to CO2CRC are listed first.</p>' + also_recorded([public_item(c, r) for r in recent])))
    return "".join(out)


# ----------------------------------------------------------------- section 8

def technology_card(b: dict) -> str:
    """Three questions, and a label for the kind of evidence. Guidance, funding and standards have labels of their own."""
    if b["evidence_label"] not in ed.TECHNOLOGY_EVIDENCE:
        raise ValueError(f'{b["brief_id"]}: no reader label for the evidence type {b["evidence_label"]!r}')
    own = (f'<p><span class="lbl">CO2CRC’s involvement or interest</span>{esc(b["relevance_to_co2crc"])}</p>' if b["relevance_to_co2crc"] else "")
    done = "What was demonstrated?" if ed.TECHNOLOGY_EVIDENCE[b["evidence_label"]] else "What happened?"
    return (f'<article class="devcard"><p class="when"><b>{esc(b["evidence_label"])}</b></p><h3>{esc(b["headline"])}</h3>'
            f'<p><span class="lbl">What problem does this address?</span>{esc(b["problem"])} {esc(b["technical_significance"])}</p>'
            f'<p><span class="lbl">{done}</span>{esc(b["summary"])}</p>'
            f'<p><span class="lbl">What still needs to happen?</span>{esc(b["next_needed"])} {esc(b["uncertainty"])}</p>{own}'
            f'<p class="src">Source: {source_link(b["source_name"], b["source_type"], b["source_date"], b["source_url"])}{also_from(b)}. '
            f'Entry reviewed {long_date(b["reviewed"])}</p></article>')


def section_technology(c) -> str:
    briefs = sorted(ed.valid_briefs(c.technology, c.build_date), key=lambda b: int(b["priority"]))
    recorded = {r.get("id"): r for r in c.fresh}
    now = [b for b in briefs if b["event_id"] in recorded and ed.in_period(recorded[b["event_id"]], c.period)]
    watched = [b for b in briefs if b not in now and b["event_id"] in recorded]
    known = {b["event_id"] for b in briefs}
    recent = [r for r in c.fresh if r.get("id") not in known and ed.in_period(r, c.period)
              and (r.get("section") == "technology" or "MMV-MRV" in (r.get("value_chain") or []))]
    recent.sort(key=lambda r: (r["briefing_date"], r["id"]), reverse=True)
    lines = [i for i in (public_item(c, r) for r in recent) if i["line"]]
    out = [design.section(8, "technology", "Technology developments and emerging research", "What did recent trials and studies show?",
                          "Laboratory, modelling and pilot results do not establish commercial performance. Each reviewed entry states its stage and main uncertainty.")]
    if now:
        out.append('<div class="cards two">' + "".join(technology_card(b) for b in now[:2]) + "</div>")
        if now[2:]:
            out.append(ev.details(f"{len(now) - 2} more reviewed in this period", '<div class="cards two">' + "".join(technology_card(b) for b in now[2:]) + "</div>"))
    if lines:
        out.append(ev.details(f"Also recorded in this period ({len(lines)})", "<p>From the sources named, and not reviewed in detail:</p>" + also_recorded(lines)))
    if not now and not lines:
        out.append("<p>No technology developments were identified in the sources monitored during this period.</p>")
    out.append(ev.research(c))
    if watched:
        out.append(ev.details(f"Selected technologies under continuing observation ({len(watched)})", f'<p>These entries were recorded up to {long_date(c.period["start"])}. The date beside each source shows how old the evidence is.</p>'
                   '<div class="cards two">' + "".join(technology_card(b) for b in watched) + "</div>"))
    return "".join(out)


# ----------------------------------------------------------------- section 9

def in_media_sample(record: dict) -> bool:
    """The one inclusion rule for the media analysis. MEDIA_RULE explains it to readers."""
    return record.get("section") == "media" and not record.get("_older") and not record.get("_version_of")


MEDIA_RULE = ("A record is included when CO2CRC placed it in its media and commentary category. News of projects, policy and technology is not included, "
              "even when an article takes a position. An article published long before it was recorded is left out.")


def section_media(c) -> str:
    chosen = sorted((r for r in c.fresh if in_media_sample(r)), key=lambda r: (r["briefing_date"], r["id"]), reverse=True)
    n, when = len(chosen), month_range(r["briefing_date"] for r in chosen)
    order = [t for t in (*ed.TONE.values(), "Not classified")]
    tone = {r["id"]: ed.TONE.get(r.get("sentiment"), "Not classified") for r in chosen}
    tones = Counter(tone.values())
    order = [t for t in order if tones[t]]
    said = ed.join_list([f"{tones[t]} as {t.lower()}" if t != "Not classified" else f"{tones[t]} not classified" for t in order])
    subjects = {r["id"]: (c.media.get(r["id"], {}).get("subjects") or "unknown").split("|") for r in chosen}
    untagged = sum(r["id"] not in c.media for r in chosen)
    by_subject = []
    for key, label in ed.MEDIA_SUBJECT.items():
        group = [i for i, found in subjects.items() if key in found]
        if group:
            counts = Counter(tone[i] for i in group)
            by_subject.append([label, *(str(counts[t]) for t in order), str(len(group))])
    several = sum(len(v) > 1 for v in subjects.values())
    if not chosen:
        return ('<h2 id="social">9 · Media coverage and community perspectives</h2><p>No records met the selection rule for this edition. ' + MEDIA_RULE + "</p>")
    critical = tones["Critical"]
    head = ("Critical views dominate the commentary selected for this analysis." if critical > n / 2 else "No single view dominates the commentary selected for this analysis.")
    versions = [r for r in c.fresh if r.get("_version_of") and r.get("section") == "media"]
    left_out = f', which leaves out {count_word(len(versions))} {plural(len(versions), "record", "records")}' if versions else ""
    out = [design.section(9, "social", "Media coverage and community perspectives", "How do the media CO2CRC monitors present CCS?"),
           f'<p><b>{head}</b> Of the {n} media, opinion and community-related records selected for this analysis ({esc(when)}), CO2CRC classified {esc(said)}. '
           'The classification describes how each item presents or evaluates its subject.</p>'
           '<p>CO2CRC’s monitoring, which uses AI, assigned one tone when it recorded each item. No second reader has checked the tones. An item with mixed views has the tone that prevails, or is neutral.</p>'
           f'<p>These results describe the material captured by CO2CRC\'s monitoring process. The selection is influenced by the sources monitored, search terms and publication practices. '
           'It cannot be used to estimate public opinion, community acceptance or the overall balance of international media coverage.</p>',
           f"<details><summary>Tone, subject and how records are chosen ({len(by_subject)} subjects)</summary>",
           table(["Classification", "Records", "Share of selected records"], [[t, str(tones[t]), percent(tones[t], n)] for t in order], ["Total", str(n), "100%"],
                 caption=f"Tone of selected media, opinion and community-related records, {esc(when)}", numeric=(1, 2)),
           f"<p>{MEDIA_RULE}</p><p>The unit is one article. Its later versions are not counted again{left_out}. Items come from any country, mostly in English.</p>" + table(["Subject", *order, "Records on this subject"], by_subject,
                 caption=f"Subject and tone of the same {n} records", numeric=tuple(range(1, len(order) + 2)))
           + f'<p class="source-note">CO2CRC reviewed the subject of {n - untagged} of the {n} records. {several} of them {plural(several, "has", "have")} more than one subject and {plural(several, "is", "are")} counted in each, so the rows add to more than {n}. '
           'The tone applies to the item as a whole and may not concern every subject.</p></details>',
           concerns(c, chosen),
           '<p>A critical assessment of one project or policy does not establish opposition to CCS. This edition does not include representative public opinion research, and documented community responses are not yet recorded separately.</p>',
           '<details><summary>Direction and tone are separate</summary>'
           '<dl class="key"><div><dt>Direction</dt><dd>The change in the status of a project or policy.</dd></div><div><dt>Tone</dt><dd>How the article treats its subject.</dd></div></dl><p>A factual report of a cancelled project has a neutral tone, '
           'and an editorial can criticise a project that has just been approved. Neither is inferred from the other.</p></details>']
    listed = [[title_link(r, c), esc(c.library.publisher(r) or "Not stated"), long_date(r["briefing_date"]), tone[r["id"]]] for r in chosen[:12]]
    out.append(ev.details(f"The {len(listed)} most recent selected records", table(["Headline as recorded by CO2CRC", "Published by", "Recorded by CO2CRC", "Media tone"], listed, caption="Most recent selected records", stack=True)))
    return "".join(out)


def concerns(c, chosen: list[dict]) -> str:
    """The concerns that recur, with linked examples. No counts, because nobody has yet coded every item twice."""
    by, rows, used = {r["id"]: r for r in chosen}, [], set()
    for t in sorted(c.concerns, key=lambda t: int(t["order"])):
        found = [by[i] for i in sorted(ed._ids(t["event_ids"])) if i in by]
        if found:
            used |= {r["id"] for r in found}
            rows.append([f'<b>{esc(t["theme"])}</b>', esc(t["summary"]), "<br>".join(title_link(r, c) for r in found)])
    if not rows:
        return ""
    themes = ed.join_list([t["theme"][:1].lower() + t["theme"][1:] for t in sorted(c.concerns, key=lambda t: int(t["order"])) if any(i in by for i in ed._ids(t["event_ids"]))])
    return (f'<h3 class="q" id="concerns">What concerns are being raised?</h3><p>Six kinds of concern recur in the selected items: {esc(themes)}. This is a reading of the descriptions that CO2CRC recorded and not a count. One item can raise several concerns, and others raise none of these.</p>'.replace("Six kinds", f"{count_word(len(rows)).capitalize()} kinds")
            + ev.details("What is said, with examples", table(["Concern", "What is said", "Examples"], rows, caption="Concerns raised in selected items, with examples", stack=True)
            + f'<p class="source-note">The examples cover {len(used)} of the {len(chosen)} records. The other {len(chosen) - len(used)} await coding by theme, so no distribution is given. The claims are those of the authors, and CO2CRC has not assessed them.</p>'))


def title_link(r: dict, c) -> str:
    title = f'<span class="source-title">{esc(r.get("headline"))}</span>'
    url = links_for(c, r)[0]
    return f'<a href="{esc(url)}" target="_blank" rel="noopener">{title}</a>' if url else title


# ---------------------------------------------------------------- section 10

def place_of(link: dict) -> str:
    """One filter value for each record: its country, or the group for records without a single one."""
    from build_reliability_model import SCOPE_BUCKET, UNREVIEWED_PLACE
    if link.get("geography_scope") == "single" and link.get("primary_geography"):
        return link["primary_geography"]
    return SCOPE_BUCKET.get(link.get("geography_scope"), UNREVIEWED_PLACE)


def project_label(record: dict, link: dict, project: dict) -> tuple[str, str]:
    """(project name, link to the register). Being unsure of a match is never shown as a claim that there is none."""
    if project:
        return project["canonical_name"], "In the selected register"
    if link.get("project_name"):
        return link["project_name"], "Outside the selected register" if link.get("register_status") == "outside" else "No register link"
    if record.get("section") == "projects" or link.get("mapping_status") == "ambiguous":
        return "", "No register link"
    return "", "General item"


def source_cell(r: dict, kind: str, url: str, report: dict | None, where: str, doc: dict | None) -> tuple[str, str, str]:
    """(the source cell of an archive record, the publisher, the type). A periodic report never stands as the publisher of an article it cites."""
    led = library.consulted(doc) if doc else None
    known = doc["publisher"] if doc and not led and url else ""
    publisher = known or (report["publisher"] if report else "") or r.get("source") or ""
    shown_kind = doc["type"] if known else ed.source_kind(r, kind)
    out = f'{esc(publisher or "Source not named")}<span class="meta"><br><span class="source-note">{esc(shown_kind)}</span></span>'
    if url:
        out += f'<br><a href="{esc(url)}" target="_blank" rel="noopener">' + ("Address of the original, not read" if led else "Read the original") + "</a>"
    if report:
        lead = "Found through the " if known else ""
        out += (f'<span class="meta"><br><span class="source-note">{lead}{esc(report["publisher"]) + ", " if known else ""}{esc(where)}. {esc(report["access"])}</span>'
                f'<br><a href="{esc(report["index_url"])}" target="_blank" rel="noopener">Publisher’s publications index</a></span>')
    elif not url:
        out += '<br><span class="source-note">No link available</span>'
    if doc and doc["also"] and known:
        out += f'<span class="meta"><br><span class="source-note">The record also names {esc(", ".join(doc["also"]))}</span></span>'
    return out, publisher, shown_kind


def section_archive(c) -> str:
    fresh = sorted(c.fresh, key=lambda r: (r["briefing_date"], r.get("id") or ""), reverse=True)
    n = len(fresh)
    corrections = defaultdict(list)
    for entry in c.revisions:
        for event in ed._ids(entry["event_ids"]):
            corrections[event].append(entry["revision_id"])
    rows, seen, shown_docs = [], {k: set() for k in ("region", "lifecycle", "sector", "component", "source")}, set()
    for r in fresh:
        url, report, link = links_for(c, r)
        project = c.projects.get(link.get("project_id", ""), {})
        geo = place_of(link)
        # Other countries are searchable for multinational items, and never counted again in a total.
        countries = [geo] if link.get("geography_scope") == "single" else r.get("_places", [])
        stage = project.get("lifecycle_stage") or "unmapped"
        sector = project.get("sector") or r.get("section") or "unclassified"
        parts = r.get("value_chain") or ["unclassified"]
        kind = link.get("source_type") or "daily_news"
        for key, values in (("region", [geo, *countries]), ("lifecycle", [stage]), ("sector", [sector]), ("component", parts), ("source", [kind])):
            seen[key].update(values)
        doc = c.library.docs.get(c.library.record_doc.get(r.get("id")))
        where = ", ".join(x for x in (report["title"], f'p. {link["report_page"]}' if link.get("report_page") else "page not recorded") if x) if report else ""
        source, publisher, shown_kind = source_cell(r, kind, url, report, where, doc)
        name, register = project_label(r, link, project)
        note = ed.STAGE.get(stage, "Not classified") if project else register
        related = (f"{esc(name)}<br>" if name else "") + f'<span class="source-note">{esc(note)}</span>'
        notes = []
        progress = ed.progress_label(r, c.stage_changes)
        if progress:
            notes.append(esc(f"Project progress: {progress}"))
        if in_media_sample(r) and r.get("sentiment") in ed.TONE:
            notes.append(f'Media tone: {ed.TONE[r["sentiment"]]}')
        if r.get("id") in c.reversals:
            notes.append(esc(c.reversals[r["id"]]["text"]))
        if r.get("_fixed"):
            notes.append(esc(r["_fixed"]["reason"].rstrip(".")))
        fixed = corrections.get(r.get("id"), [])
        notes += [f'<a href="#rev-{esc(i)}">Subsequent clarification available</a>' for i in fixed]
        published = r.get("pub_date") or ""
        # The entries of a periodic report carry the end of its period, which is not the day they were recorded.
        period = f'{ed.source_date(report["period_start"])} to {ed.source_date(report["period_end"])}' if report else ""
        when = (f"Report covering {esc(period)}" if report else long_date(r["briefing_date"])) + '<br><span class="source-note">' + (
            f"Published {esc(ed.source_date(published))}" if published else "Publication date not recorded") + "</span>"
        attrs = {"date": r["briefing_date"], "region": geo, "countries": "|".join(countries), "lifecycle": stage, "sector": sector, "component": "|".join(parts), "source": kind,
                 "recorded": "" if report else r["briefing_date"], "period": period, "published": published, "publisher": publisher, "kind": shown_kind, "found": where and f'{report["publisher"]}, {where}',
                 "project": name, "register": register, "url": url, "report": where, "progress": progress,
                 # Written as recorded, with no rounding.
                 "amount": "" if r.get("amount") is None else str(r["amount"]), "currency": r.get("currency") or "",
                 "status": r.get("commitment_status") if r.get("commitment_status") not in (None, "na") else "",
                 "capacity": "" if r.get("capacity_mtpa") is None else str(r["capacity_mtpa"]), "correction": "|".join(fixed)}
        if doc:
            attrs["doc"] = doc["id"]
            # The first record of an article stands for the document, unless the document has its own row above.
            if doc["id"] not in shown_docs and not doc["claims"] and not doc.get("landing"):
                shown_docs.add(doc["id"])
                attrs.update({"first": "1", "group": library.GROUP[doc["type"]], "year": published[:4]})
        rows.append("<tr class=\"evidence-row\"" + "".join(f' data-{k}="{esc(v)}"' for k, v in attrs.items() if v) + f"><td>{when}</td>"
                    f'<td><span class="source-title">{esc(r.get("headline"))}</span>' + (f'<div class="source-note meta">Original title: <span class="source-title asis">{esc(library.named_title(doc))}</span></div>' if doc and doc["title"] and not library.consulted(doc) and url and library.folded(doc["title"]) != library.folded(r.get("headline")) else "")
                    + (f'<div class="source-note meta">{". ".join(notes)}</div>' if notes else "")
                    + f"</td><td>{related}</td><td>{esc(ed.REGION.get(geo, geo))}"
                    + (f'<br><span class="source-note">{esc(", ".join(countries))}</span>' if len(countries) > 1 else "") + f"</td><td>{source}</td></tr>")

    def options(key: str, labels: dict) -> list[tuple[str, str]]:
        return sorted(((v, labels.get(v, v[:1].upper() + v[1:])) for v in seen[key]), key=lambda p: (p[1].startswith(("Not classified", "General")), p[1]))

    def select(name: str, label: str, values: list[tuple[str, str]], everything: str = "All") -> str:
        return (f'<label>{esc(label)}<select name="{name}"><option value="all">{everything}</option>'
                + "".join(f'<option value="{esc(v)}">{esc(t)}</option>' for v, t in values) + "</select></label>")

    stages = [(k, v) for k, v in ed.STAGE.items() if k in seen["lifecycle"]]
    listed = c.library.listed()
    own = [d for d in listed if d["claims"] or d.get("landing")]
    total, cited = len(own) + len(shown_docs), sum(1 for d in own if d["claims"])
    pages = len(own) - cited
    lists = f', and {ed.count_word(pages)} web {ed.plural(pages, "page", "pages")} where a publisher lists its reports' if pages else ""
    countries = {v: ed.REGION.get(v, v) for d in listed for v in d["countries"]}
    groups = sorted({library.GROUP[d["type"]] for d in listed})
    publishers = Counter(d["publisher"] for d in listed if d["publisher"])
    projects = sorted({p for d in listed for p in d["projects"]}, key=str.casefold)
    years = sorted({d["published"][:4] for d in listed if d["published"]}, reverse=True)
    sections = [(k, v if v.startswith("Overview") or not v.startswith("Section") else f"{v}: {dict(design.NAMES).get(k, k)}") for k, v in library.SECTION.items() if any(x["section"] == k for d in own for x in d["claims"])]
    only = lambda view, text: text.replace("<label", f'<label data-view="{view}"', 1)  # noqa: E731
    return (
        design.section(10, "evidence", "Source library and developments archive", "Where does each figure come from?",
                       f"All evidence lists {total:,} separate documents. {cited:,} of them support {len(c.library.claims):,} figures and statements on this page. The rest are articles that CO2CRC recorded{lists}. The developments archive lists {n:,} records, and several can describe one event.")
        + '<noscript><p class="covernote">Filters and downloads need scripts. Every document and record is listed below.</p></noscript>'
        '<div id="evidence-controls" hidden><div class="viewbar" role="group" aria-label="What to search">'
        f'<button type="button" class="viewbtn" data-library="all" aria-pressed="true">All evidence <span>{total:,} documents</span></button>'
        f'<button type="button" class="viewbtn" data-library="archive" aria-pressed="false">Developments archive <span>{n:,} records</span></button></div>'
        '<div class="filters" id="evidence-filters">'
        '<label class="search">Search titles, projects, operators, publishers, countries and DOIs<input type="search" name="q" autocomplete="off"></label>'
        + only("all", select("group", "Evidence type", [(g, g) for g in groups]))
        + select("region", "Country or region", sorted({**{k: v for k, v in options("region", ed.REGION)}, **countries}.items(), key=lambda p: p[1]))
        + only("archive", select("time", "Time period", [("7 days", "Latest 7 days"), ("30 days", "Latest 30 days"), ("90 days", "Latest 90 days")], "Entire archive"))
        + '<details class="morefilters"><summary>More filters</summary><div class="filters">'
        + only("all", select("publisher", "Publisher", [(p, p) for p in sorted(publishers, key=str.casefold)]))
        + select("project", "Project", [(p, p) for p in projects]) + select("year", "Publication year", [(y, y) for y in years])
        + only("all", select("section", "Used in", sections)) + only("archive", select("lifecycle", "Development stage", stages))
        + only("archive", select("sector", "Sector or topic", options("sector", ed.SECTOR))) + only("archive", select("component", "Part of the CCS chain", options("component", ed.VALUE_CHAIN)))
        + only("archive", select("source", "Source type", options("source", ed.SOURCE_TYPE)))
        + f'</div></details></div><div class="results" id="evidence-results"><span class="archive-status" role="status" aria-live="polite">Showing <b id="visible-count">{total:,}</b> documents.</span>'
        '<button type="button" class="btn" id="evidence-clear">Clear filters</button>'
        '<details class="downloads"><summary>Download these results</summary><div class="citebar"><button type="button" class="export" id="evidence-export">Spreadsheet (CSV)</button>'
        '<button type="button" class="export" id="evidence-bibtex">BibTeX</button><button type="button" class="export" id="evidence-ris">RIS, for EndNote and Zotero</button>'
        '<span class="citemsg" id="evidence-saved" role="status"></span></div></details>'
        '<p class="active-filters" id="active-filters" aria-live="polite">No filters are active.</p></div></div>'
        '<div class="tablewrap" id="evidence-list" tabindex="0" role="region" aria-label="Documents and source records"><table class="rtbl" id="evidence-table"><thead><tr><th scope="col">Published, or recorded by CO2CRC</th><th scope="col">Title</th>'
        '<th scope="col">Related project or initiative</th><th scope="col">Country or region</th><th scope="col">Source</th></tr></thead><tbody id="library-documents">'
        + "".join(library.document_row(d, c.library) for d in own) + '</tbody><tbody id="archive-records">'
        + "".join(rows) + '</tbody></table></div><div class="empty" id="evidence-empty" hidden><p>Nothing matches this search. Try fewer words, or clear the filters.</p>'
        '<button type="button" class="btn" id="evidence-clear-empty">Clear filters</button></div>'
        '<p id="evidence-other" hidden><button type="button" class="linkbtn"></button></p>'
        '<div class="pager" id="evidence-pager" hidden><button type="button" class="btn" id="page-previous">Previous</button><button type="button" class="btn" id="page-next">Next</button>'
        '<p id="page-now"></p><label>Results per page <select id="page-size"><option>25</option><option>50</option></select></label></div>'
        + ev.details("What the counts and labels mean",
        f'<p>A <b>document</b> is one publication or one edition of it. A <b>claim</b> is one figure or statement on this page that rests on a document, and one document can support many. Pages of the same report count once. A <b>record</b> is one entry made by CO2CRC. The archive holds {records_phrase(c)}. '
        'Several records can describe one event or cite one document, so records, documents, events and projects are different counts. A document keeps the title that its publisher gave it, in the original language. Where that title could not be read, the entry says so and gives CO2CRC’s description. '
        'An archive record shows the headline that CO2CRC wrote or that a periodic report used.</p>'
        '<p>When an article was found through a periodic report, the entry names both. If the original could not be opened, the report is the source that is cited, and the address of the original is marked as not read. “No publication date (n.d.)” means that the source shows none.</p>'
        '<p>“Outside the selected register” means CO2CRC has checked that the project is not in its register of selected projects. “No register link” means no match has been established. '
        '“General item” means the record concerns an industry, policy or region. None of these labels says anything about whether the report is accurate. '
        'A country filter also finds records that cover several countries. CO2CRC records the source of each item. This does not mean that every claim has been independently verified.</p>')
        + f'<script type="application/json" id="library-data">{public_json(library.public_documents(c.library))}</script>')


# ---------------------------------------------------------------- section 11

def section_methodology(c) -> str:
    s, g = c.london["summary"], c.gccsi
    funding, compared = c.funding, c.model["baseline_comparison"]

    def panel(title: str, text: str, anchor: str = "") -> str:
        named = (f' id="{anchor}"' if anchor else "") + (' class="keep"' if title.startswith(("International data", "How capacity", "How government", "How ratios")) else "")
        return f"<details{named}><summary>{title}</summary>{text}</details>"

    definitions = '<dl class="defs">' + "".join(f'<dt id="def-{k}">{esc(t)}</dt><dd>{esc(d)}</dd>' for k, t, d in ed.GLOSSARY) + '</dl><p><a href="#freshness">Return to About this edition</a></p>'
    revisions = table(["Edition", "Figure", "Earlier editions", "Now", "Reason"],
                      [[f'<span id="rev-{esc(r["revision_id"])}">{long_date(r["edition_date"])}</span>', esc(r["subject"]), esc(r["previous"]), esc(r["revised"]),
                        esc(r["reason"]) + (f' <a href="{esc(r["source_url"])}" target="_blank" rel="noopener">Source</a>' if r["source_url"] else "")]
                       for r in c.revisions])
    whole = ed.citation(c.build_date)
    return (
        '<section class="method" id="methodology"><h2>11 · Definitions, data sources and methodology</h2>'
        '<p class="question">How are the figures defined and calculated?</p><p class="sectionlead noprint">Open a heading to read more.</p>'
        + panel("Definitions and abbreviations", definitions, "definitions")
        + panel("International data sources and reporting periods",
                f'<p><b>{GCCSI_NAME}, {esc(g["dataset"])}.</b> Commercial facilities and capture capacity as of {month_year(g["data_asof"])}. The report lists every operating and under-construction facility. '
                'It has no map of national CCS strategies. The latest one, in the 2025 report, is used on the map and labelled with that year. '
                f'{source_link("Read the source", url=g["source_url"])}.</p>'
                f'<p><b>{IEA_NAME}, {esc(c.iea["dataset"])}.</b> {c.iea["summary"]["named_project_rows"]:,} entries, updated {long_date(c.iea["update_date"])}. {iea_through(c)}. '
                f'Licensed under {esc(c.iea["licence"])}. {source_link("Read the source", url=c.iea["product_url"])}.</p>'
                f'<p><b>{LONDON_NAME}, {esc(c.london["edition"])} edition.</b> Annual storage in {s["project_count"]} entries, {s["year_start"]}–{s["year_end"]}, compiled by Imperial College London. {incomplete_note(c)}'
                f'Licensed under {esc(c.london["licence"])}. {source_link("doi.org/" + c.london["doi"], url="https://doi.org/" + c.london["doi"])}.</p>'
                '<p>CO2CRC did not compile these datasets. They are not audited financial data.</p>', "data-sources")
        + panel("How projects and facilities are counted",
                '<p>CO2CRC identifies individual projects and their associated facilities to avoid counting the same development more than once. Repeated announcements about a project are retained as '
                'evidence, while the latest reviewed capacity is used in the relevant project total.</p>'
                '<p>Potential matches between project names are reviewed before they are included in combined statistics. The two international databases are reported side by side and are not combined. '
                f'{compared["likely_naming_candidates_for_review"]} possible matches between them await review.</p>')
        + panel("How capacity and actual storage are calculated",
                '<p>Capture, transport, injection and utilisation capacity are recorded separately and are never added together. Design capacity describes what a facility is built to do. It is not a record of what it did.</p>'
                '<p>Government capacity targets describe intended future outcomes. They are presented separately from the capacity of identified projects. Estimates of underground storage resources describe potential and '
                'are not proven injection capacity.</p>'
                f'<p>Storage totals come from the London Register. {s["latest_annual_projects_with_value"]} of its {s["project_count"]} entries have a figure for {s["annual_year"]}. A missing annual figure is treated as unknown and not as zero.</p>')
        + panel("How government funding and investment are classified",
                f'<p>CO2CRC tracks {funding["programmes_tracked"]} government programmes, of which {funding["ccs_specific_programmes"]} are specific to CCS. Programme limits, awards, payments, private investment, project costs, supplier contracts, cancelled projects and withdrawn funding are recorded separately. '
                'Where payment information is unavailable, expenditure is recorded as unknown.</p>'
                '<p>A limit is added only when a government has published it, its CCS share is published, and it is not already part of another programme. Estimates, proposals and tax credits without a limit are listed and not added. '
                'A supplier contract is part of the cost of its parent project and is not added to it. A funding limit is not the same as money awarded, and an award is not the same as money paid. '
                'The <a href="#funding-programmes">programme table</a> gives the reason for each decision.</p>')
        + panel("How ratios and comparisons are made",
                '<p><b>Share of design rate.</b> Annual quantity divided by the design rate. It is calculated only when both cover the same measure, unit and full year, and it is never capped at 100%.</p>'
                '<p><b>Scale of capture capacity.</b> Annual design capture capacity divided by annual fossil and industrial CO₂ emissions. It illustrates size and does not show emissions captured or avoided.</p>'
                '<p><b>Carbon prices.</b> Prices are listed for each instrument and are never averaged for a country. A carbon price is not the income of a CCS project.</p>'
                '<p><b>Research scores.</b> An R² value describes how closely one set of results follows another. It is not a percentage accuracy.</p>', "calculations")
        + panel("How developments are assigned geographically",
                '<p>In the regional table, each source record is assigned once: to the physical site of a project, or to the responsible country for national policy and licensing. European Union-wide measures, items covering several countries, '
                'worldwide items and locations under review have their own rows.</p>'
                '<p>On the map, a record that covers several countries appears under each of them, so country counts should not be added together. Reported amounts appear only under a single country.</p>')
        + panel("Media classification and monitoring coverage",
                '<p>CO2CRC monitors news sources, alerts and industry reports on weekdays, except Australian public holidays. Records are checked for duplicates before they are counted. '
                f'{MEDIA_RULE}</p>'
                '<p>CO2CRC reviews selected developments from additional information sources to assess whether important items were missed. These checks provide an indication of monitoring coverage. '
                'They cannot establish that every relevant CCS development worldwide has been identified.</p>'
                f'<p>{esc(coverage_note(c.coverage))}</p>')
        + panel("Limitations and uncertainty",
                '<p>The datasets use different definitions and reporting dates. Some figures are reported by operators or companies and have not been independently verified. Future dates are plans and may change. '
                'Amounts in other currencies are all converted at the exchange rates of one day, and the rates are updated each week. Totals can therefore change between editions when no funding has changed. Figures are rounded once, for display, with halves rounded up. Downloads keep the recorded precision. The number of source records reflects what was published and monitored and does not measure industry activity.</p>')
        + panel("Revisions and corrections", f"<p>These {len(c.revisions)} entries explain changes to figures or statements in earlier editions. The archive links to them where a record has been superseded.</p>"
                '<label class="find">Search corrections by figure, date or reason<input type="search" id="revision-search" autocomplete="off"></label>'
                '<p class="source-note" id="revision-count" role="status"></p>' + revisions, "revisions")
        + panel("How to cite this publication",
                f'<p>Cite the edition you used:</p><p class="citation">{esc(whole)}</p>'
                f'<div class="citebar"><button type="button" class="cite" data-cite="{esc(whole)}">Copy citation</button></div>'
                '<p>Main figures have a “Cite” control with two choices. “Cite this dashboard” names this publication and the figure. “Cite the underlying evidence” lists every source used, for example:</p>'
                f'<p class="citation">{esc(ed.evidence_citation([src_gccsi(c)]))}</p>'
                '<p>Dated editions are archived by CO2CRC. Please credit the original publisher for statistics that come from another organisation.</p>', "how-to-cite")
        + "</section>")


def point_sources(c, point: dict) -> list[tuple[str, str]]:
    """The evidence behind an assessment point: its own records, or the evidence of the section that it summarises."""
    records = {r.get("id"): r for r in c.fresh}
    own = [(records[i].get("_publisher") or records[i].get("source") or "", records[i]["url"]) for i in sorted(ed._ids(point.get("event_ids"))) if records.get(i, {}).get("url")]
    if own:
        return own
    if point["section"] == "australia":
        return unique_sources([r for f in australian_facilities(c) for r in (f["status"],) if r])
    if point["key"] == "payments":
        return [c.data["us-awards"].source]
    own = {"growth": lead_sources, "unbuilt": lambda c: [src_gccsi(c)], "storage": lambda c: [src_london(c)]}.get(point["key"])
    if not own:
        raise ValueError(f'{point["key"]}: a printed finding needs its own evidence')
    return own(c)


def print_brief(c) -> str:
    """Two A4 pages with the main findings, built from the same measures and rows as the page."""
    sources: list[tuple[str, str]] = []

    def mark(found: list[tuple[str, str]]) -> str:
        for s in found:
            if s not in sources:
                sources.append(s)
        return "<sup>" + ", ".join(str(sources.index(s) + 1) for s in found) + "</sup>"

    def cited(item: dict) -> str:
        return mark([(item["source_name"], item["source_url"])])

    pair, point = annual_change(c), weekly_lead(c)
    out = ['<section class="printbrief" aria-hidden="true"><div class="masthead">', design.logo(ed.PUBLISHER), f"<div><h1>{ed.PUBLICATION}</h1><p>Weekly intelligence from {ed.PUBLISHER} · {long_date(c.build_date)}</p></div></div>"]
    week = opening.week_items(c)
    out.append(f'<h2>This week in CCS · {opening.day_range(c.week["start"], c.week["end"])}</h2>' + ("".join(
        f'<h3>{esc(i["headline"])} ({esc(opening.dated(c, i["event_label"], i["event_ids"]))})</h3><p>{esc(i["action"])}{cited(i)}</p>' for i in week)
        or "<p>No significant development dated within these seven days was verified.</p>"))
    if point:
        out.append(f'<h2>{esc(point["heading"])}</h2><p>{esc(point["text"])}</p>')
    elif pair:
        f = c.findings["growth"]
        out.append(f'<h2>{esc(f["headline"])}</h2><p>{esc(f["text"])} {esc(f["limit"])}{mark(lead_sources(c))}</p>{design.change_bars(pair)}')
    out.append('<div class="keys">' + table(["Key figure", "Value", "Scope"], [[esc(k["label"]), f'<b>{esc(k["value"])}</b>', k["text"] + (f' {esc(k["note"])}' if k.get("note") else "") + mark(k["sources"])] for k in key_figures(c)]) + "</div>")
    cards = selected_developments(c)[0][:3 if len(week) < 3 else 2]  # two pages hold five developments
    if cards:
        since = "Key developments" if c.period["first_edition"] else f'Since the previous board edition · {opening.day_range(opening.next_day(c.period["start"]), c.build_date)}'
        out.append(f"<h2>{since}</h2>" + "".join(
            f'<h3>{esc(i["headline"])}{" (" + esc(i["event_label"]) + ")" if i.get("event_label") else ""}</h3><p>{esc(i["summary"])}{cited(i)}</p>' for i in cards))
    points = [p for p in assessment_points(c) if p["key"] != "growth" and p is not point][:4]
    if points:
        out.append("<h2>CO2CRC assessment</h2>" + "".join(f'<p><b>{esc(p["heading"])}.</b> {esc(p["text"])}{mark(point_sources(c, p))}</p>' for p in points))
    out.append(f'<h2>Read these figures with care</h2><p>Design capacity is not actual capture. Annual rates and cumulative totals cannot be compared directly. Programme limits are not payments. {esc(ed.coverage_line(c.coverage))}</p>')
    out.append("<h2>Sources</h2><ol>" + "".join(f"<li>{esc(c.library.reference(name, url))}</li>" for name, url in sources) + "</ol>")
    return "".join(out) + f"<p>{esc(ed.citation(c.build_date))}</p></section>"


def upgrade_body(legacy: str, fresh: list[dict], build_date: str, built: dict | None = None, evidence_folder: str | None = None) -> str:
    c = load_context(fresh, build_date, built)
    labels = json.dumps({"region": ed.REGION, "lifecycle": ed.STAGE, "component": ed.VALUE_CHAIN}, ensure_ascii=False)
    parts: dict[str, str] = {}
    charts.prepare(c, annual_change(c))

    def part(name: str, *makers) -> None:
        """Renders one section and remembers which one it is, so that each citation is filed under its own section."""
        c.at = name
        parts[name] = "".join(m(c) for m in makers)

    part("lead", indicators)
    part("week", opening.this_week)
    part("picture", opening.evidence, funding_figure)
    part("freshness", section_about)
    part("changed", section_changes)
    part("deployment", lambda c: design.band("Explore the data", "data"), section_deployment)
    part("australia", section_australia)
    part("funding", section_funding)
    part("map", lambda c: _extract_map(c, legacy), ev.nearby, regional_table)
    part("policy", section_policy)
    part("technology", section_technology)
    part("social", section_media)
    part("methodology", section_methodology)
    for chart in ("history", "composition"):  # an early edition has no chart to open
        if f'id="{chart}"' not in parts["deployment"]:
            parts["lead"] = parts["lead"].replace(f'href="#{chart}"', 'href="#deployment"')
    if 'id="which-projects"' not in parts["deployment"]:
        parts["freshness"] = parts["freshness"].replace('<a href="#which-projects">How featured projects were selected</a> · ', "")
    c.at = "lead"
    brief = print_brief(c)
    # The index is complete once every other section exists. The library is then built from it.
    c.library.check({**parts, "lead": parts["lead"] + brief})
    if c.library.unresolved:
        print(f"  ! evidence index: {len(c.library.unresolved)} link(s) without a reviewed document, see dashboard/data/model/evidence-report.json", file=sys.stderr)
    parts, references = printed.numbered(c, parts, skip=("social",))
    order = [k for k in parts if k != "methodology"]
    page = "".join([
        legacy[:legacy.index('<div class="wrap">')], CSS.replace("__EDITION__", long_date(build_date)), '<div class="wrap"><a class="skip" href="#main">Skip to the main content</a>',
        header(c), '<div id="main" tabindex="-1"></div>', *(parts[k] for k in order), design.band("Evidence and methodology", "evidence-level"), section_archive(c), parts["methodology"],
        f'<p class="footer-note">Published by {ed.PUBLISHER}, {ed.PLACE}, {long_date(build_date)}. This page works offline. Source editions and reporting dates are shown beside each dataset. '
        'It supports analysis and discussion and is not audited financial reporting or investment advice.</p>', references, brief, '</div>',
        _scripts(legacy), figures.script(), PAGE_SCRIPT.replace("__LABELS__", labels).replace("__SECTIONS__", json.dumps(library.SECTION, ensure_ascii=False)).replace("__DATE__", esc(build_date)).replace("__EDITION__", long_date(build_date)),
    ])
    checks.report(checks.run(c, parts, brief, page), Path(evidence_folder) if evidence_folder else None)
    # Nothing is saved before the checks have passed, so a refused edition leaves the last valid one as it was.
    if evidence_folder:
        c.library.write(Path(evidence_folder))
        (Path(evidence_folder) / "findings.json").write_text(json.dumps(find.ledger(c), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return page
