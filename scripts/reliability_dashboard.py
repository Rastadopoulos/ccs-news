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
from pathlib import Path
from types import SimpleNamespace

import dashboard_editorial as ed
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
        "australia-projects", "assessment-points", "source-updates", "periodic-reports", "reader-headlines", "media-review")),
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
    if str(london.get("edition", "")) < "2025" or (london.get("summary", {}).get("year_end") or 0) < 2024:
        problems.append("London Register is older than the 2025 edition with data through 2024")
    if problems:
        raise ValueError("; ".join(problems))


CSS = """<style>
body{background:#f3f6f5;color:#17302d}.wrap{max-width:1240px}.rheader{padding:8px 0 22px;border-bottom:3px solid #0b6b5b}.rheader h1{max-width:850px;font-size:clamp(30px,5vw,52px);line-height:1.02;letter-spacing:-.035em}.rdeck{font-size:17px;max-width:850px;color:#4c6661}.sectionnav{position:sticky;top:0;z-index:60;margin:0 -20px 20px;padding:9px 20px;display:flex;gap:8px;overflow-x:auto;background:rgba(243,246,245,.96);border-bottom:1px solid #cfdad7;backdrop-filter:blur(8px)}.sectionnav a{white-space:nowrap;text-decoration:none;color:#305d55;font-size:12px;font-weight:700;padding:5px 8px;border-radius:6px}.sectionnav a:hover,.sectionnav a:focus{background:#dfece8}.rkpis{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin:20px 0 8px}.rkpi{display:flex;flex-direction:column;min-height:148px;padding:16px;background:#fff;border:1px solid #d7e1de;border-radius:12px;text-decoration:none;color:inherit}.rkpi:hover{border-color:#0b6b5b}.rkv{font-size:22px;line-height:1.15;font-weight:760;color:#0b6b5b}.rkl{font-size:14px;font-weight:700;margin-top:4px}.rkb{font-size:11px;color:#60736f;margin-top:auto;padding-top:10px}.sectionlead{max-width:850px;color:#5b706b}.callout{background:#e7f2ef;border-left:4px solid #0b6b5b;border-radius:0 9px 9px 0;padding:13px 16px}.callout.bad{background:#fff1ee;border-color:#b23b35}.metricgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.metric{background:#fff;border:1px solid #d7e1de;border-radius:10px;padding:14px}.metric strong{font-size:23px;color:#0b6b5b;display:block}.metric small{display:block;color:#60736f;margin-top:7px}.basis-tag{display:inline-block;border-radius:5px;padding:2px 6px;font-size:10px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;background:#e2eeeb;color:#275c52}.basis-tag.derived{background:#fff2d9;color:#7b5716}.baselinegrid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.baseline{background:#fff;border:1px solid #d7e1de;border-radius:10px;padding:16px}.baseline h3{text-transform:none;letter-spacing:0;color:#17302d;font-size:16px}.compare-note{font-size:12px;color:#60736f;border-top:1px solid #e1e8e6;margin-top:12px;padding-top:10px}.rtbl{width:100%;border-collapse:collapse;font-size:13px}.rtbl th,.rtbl td{text-align:left;padding:8px 9px;border-bottom:1px solid #e1e8e6;vertical-align:top}.rtbl th{color:#4e6661;font-size:11px;text-transform:uppercase;letter-spacing:.04em}.rtbl .num{text-align:right;font-variant-numeric:tabular-nums}.lowconf{background:#fff8ea}.filters{display:flex;gap:9px;flex-wrap:wrap;align-items:end;padding:12px;background:#e7efed;border-radius:9px;margin:12px 0}.filters label{font-size:11px;font-weight:700;color:#4e6661}.filters select{display:block;margin-top:3px;padding:7px 8px;border:1px solid #bfcfcb;background:white;border-radius:6px;max-width:170px}.archive-status{margin-left:auto;font-size:12px;color:#4e6661}.archive-wrap{max-height:620px;overflow:auto;border:1px solid #d7e1de;background:#fff;border-radius:9px}.evidence-row[hidden]{display:none}.signal-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.signal{background:#fff;border:1px solid #d7e1de;border-radius:9px;padding:13px}.signal a{font-weight:700;color:#155f52}.signal p{font-size:12px;color:#586d68}.method details,.method>details{background:#fff;border:1px solid #d7e1de;border-radius:9px;padding:11px 14px;margin:8px 0}.method summary{font-weight:750;cursor:pointer}.source-note{font-size:11px;color:#60736f}.correction{border-left:3px solid #c79024}.mapcard{border-color:#cbdad6}.pill.active{background:#0b6b5b}.derived-note{color:#7b5716;background:#fff8ea;padding:8px;border-radius:6px}.footer-note{margin-top:30px;font-size:12px;color:#60736f}.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
.rsub{font-size:20px;color:#2c4d47;margin:6px 0 4px}.rpub{font-size:14px;font-weight:700;color:#0b6b5b;margin:0 0 12px}.rlinks{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;margin:10px 0 0}.rlinks a,.wrap p a,.rtbl a,.cards a,.rkpi a{color:#155f52}.covernote{font-size:13px;color:#4c6661;max-width:850px;margin:12px 0 0;padding-left:11px;border-left:3px solid #9dbbb4}.covernote.gap{border-left-color:#c79024}
.rkd{font-size:12.5px;color:#3f5752;margin:7px 0 0}.rkpi .rkb{line-height:1.45}.cite{align-self:flex-start;border:1px solid #bfcfcb;background:#fff;color:#305d55;border-radius:6px;font:inherit;font-size:11px;font-weight:700;padding:3px 8px;margin-top:9px;cursor:pointer}.cite:hover{border-color:#0b6b5b}.citebox{display:block;width:100%;margin-top:7px;padding:7px;border:1px solid #bfcfcb;border-radius:6px;font:12px/1.45 inherit;color:#17302d;background:#fbfdfc;resize:vertical}.citemsg{display:block;font-size:11px;color:#4c6661;margin-top:4px}
.cards{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}.citebar{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}.citebar .cite{margin-top:0}.citebar .citebox,.citebar .citemsg{flex-basis:100%;margin-top:0}.rkpi .citebar{margin-top:9px}.assess{background:#fff;border:1px solid #d7e1de;border-left:4px solid #0b6b5b;border-radius:0 10px 10px 0;padding:14px 18px;margin:18px 0}.assess h2{margin:0 0 6px;font-size:18px}.assess ol{margin:0;padding-left:20px;font-size:14px}.assess li{margin:0 0 8px;line-height:1.5}.rtbl tr.sub th,.rtbl tr.sub td{background:#eef4f2;font-weight:700;text-transform:none;letter-spacing:0;font-size:12.5px;color:#17302d}.wide .rtbl{min-width:980px}.devcard{background:#fff;border:1px solid #d7e1de;border-radius:10px;padding:16px;display:flex;flex-direction:column}.devcard h3{text-transform:none;letter-spacing:0;color:#17302d;font-size:16px;line-height:1.3;margin:0 0 8px}.devcard p{margin:0 0 9px;font-size:13.5px}.devcard .lbl{display:block;font-size:11px;font-weight:750;color:#0b6b5b}.devcard .src{margin:auto 0 0;padding-top:8px;border-top:1px solid #e1e8e6;font-size:12px;color:#4c6661}.also{margin:8px 0 0;padding-left:19px;font-size:13.5px}.also li{margin:0 0 6px}
.wrap h3.q{text-transform:none;letter-spacing:0;color:#17302d;font-size:17px;margin:26px 0 8px}.chain{display:grid;grid-template-columns:repeat(4,1fr);gap:22px;margin:12px 0;padding:0;list-style:none}.chain li{position:relative;background:#fff;border:1px solid #d7e1de;border-top:3px solid #0b6b5b;border-radius:8px;padding:11px 12px;font-size:12.5px;color:#4c6661}.chain b{display:block;color:#17302d;font-size:14px;margin-bottom:3px}.chain li:not(:last-child):after{content:"→";position:absolute;right:-18px;top:38%;color:#0b6b5b;font-weight:700}
.tablewrap{overflow-x:auto;background:#fff;border:1px solid #d7e1de;border-radius:10px;padding:4px 12px;margin:10px 0}.rtbl caption{text-align:left;font-weight:700;font-size:13px;padding:9px 0 5px;color:#17302d}.rtbl tfoot th,.rtbl tfoot td{border-top:2px solid #cfdad7;font-weight:700}.rtbl thead th,.pillgrouphd{text-transform:none;letter-spacing:0;font-size:12px}.term{text-decoration:underline dotted;text-underline-offset:3px;color:inherit!important}.export{border:1px solid #0b6b5b;background:#0b6b5b;color:#fff;border-radius:6px;font:inherit;font-size:12px;font-weight:700;padding:7px 11px;cursor:pointer}.filters input[type=search]{display:block;margin-top:3px;padding:7px 8px;border:1px solid #bfcfcb;border-radius:6px;font:inherit;font-weight:400;width:190px}.empty{padding:16px;color:#4c6661}.defs dt{font-weight:700;margin-top:9px}.defs dd{margin:1px 0 0;color:#4c6661}.defs dt:target,.defs dt:target+dd{background:#fff2d9}h2,.defs dt,details{scroll-margin-top:52px}
@media(max-width:860px){.cards{grid-template-columns:1fr}.chain{grid-template-columns:1fr 1fr}.chain li:after{display:none}}
@media(max-width:500px){.chain{grid-template-columns:1fr}.rsub{font-size:17px}}
@media(max-width:1080px){.rkpis{grid-template-columns:repeat(3,1fr)}}
@media(max-width:950px){.metricgrid{grid-template-columns:repeat(2,1fr)}.signal-grid{grid-template-columns:1fr 1fr}}
@media(max-width:720px){.rkpis{grid-template-columns:1fr 1fr}.baselinegrid{grid-template-columns:1fr}.sectionnav{top:0}.rtbl{font-size:12px}.rtbl th,.rtbl td{padding:7px 6px}}
@media(max-width:500px){.wrap{padding-left:14px;padding-right:14px}.rkpis,.cards,.metricgrid,.signal-grid{grid-template-columns:1fr}.rkpi{min-height:120px}.rheader h1{font-size:34px}.sectionnav{margin-left:-14px;margin-right:-14px;padding-left:14px}.archive-wrap{max-height:520px}}
@media print{.sectionnav,.filters,.cite,.export,.mapselect{display:none}.archive-wrap{max-height:none;overflow:visible}.rkpi,.metric,.baseline{break-inside:avoid}}
</style>"""


# ------------------------------------------------------------- page building

def _extract_map(legacy: str, worldwide: str) -> str:
    """Section 6 as written in build_dashboard.py, with the worldwide summary filled in."""
    chunk = legacy[legacy.index('<h2 id="map">'):legacy.index('<h2 id="terms">')]
    if "<!--WORLD-CARD-->" not in chunk:
        raise ValueError("the map has no place for the worldwide summary")
    return chunk.replace("<!--WORLD-CARD-->", worldwide)


def _scripts(legacy: str) -> str:
    suffix = legacy[legacy.index('<nav class="floatnav"'):]
    suffix = re.sub(r'^<nav class="floatnav".*?</nav>', "", suffix, count=1, flags=re.S)
    return suffix[:-6] if suffix.endswith("</div>") else suffix


def table(head: list[str], rows: list[list[str]], foot: list[str] | None = None,
          caption: str = "", numeric: tuple[int, ...] = (), wide: bool = False) -> str:
    """A labelled table. Cells are HTML; `numeric` columns are right-aligned.

    A row with one cell is a heading for the rows below it.
    """
    def cell(tag: str, i: int, value: str, scope: str = "") -> str:
        align = ' class="num"' if i in numeric else ""
        return f"<{tag}{scope}{align}>{value}</{tag}>"
    out = [f'<div class="tablewrap{" wide" if wide else ""}" tabindex="0" role="region" aria-label="{esc(re.sub("<[^>]+>", "", caption) or "Table")}"><table class="rtbl">']
    if caption:
        out.append(f"<caption>{caption}</caption>")
    out.append("<thead><tr>" + "".join(cell("th", i, h, ' scope="col"') for i, h in enumerate(head)) + "</tr></thead><tbody>")
    for row in rows:
        out.append(f'<tr class="sub"><th scope="colgroup" colspan="{len(head)}">{row[0]}</th></tr>' if len(row) == 1 else
                   "<tr>" + "".join(cell("td", i, v) for i, v in enumerate(row)) + "</tr>")
    out.append("</tbody>")
    if foot:
        out.append("<tfoot><tr>" + "".join(cell("th" if i == 0 else "td", i, v) for i, v in enumerate(foot)) + "</tr></tfoot>")
    return "".join(out) + "</table></div>"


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
    return SimpleNamespace(
        fresh=fresh, build_date=build_date, model=model, projects=projects, crosswalk=crosswalk,
        capacities=read_csv(DATA / "entities" / "capacities.csv"),
        commitments=[r for r in built["commitments"] if not r["duplicate_of"]],
        programmes=built["programmes"], decisions=built["decisions"], reconciliation=built["reconciliation"],
        regional=built["regional"], regional_money=built["regional_money"],
        iea_rows=read_csv(DATA / "baselines" / "iea" / "projects.csv"),
        gccsi_operating=read_csv(DATA / "baselines" / "gccsi" / "operating-projects.csv"),
        london_annual=read_csv(DATA / "baselines" / "london-register" / "annual-storage.csv"),
        locations=curated("project-locations"), briefs=curated("edition-briefs"),
        technology=curated("technology-briefs"), milestones=sourced("policy-milestones"),
        au_policy=sourced("australia-policy"), au_projects=[r for r in curated("australia-projects") if _funding.dated_by(r, build_date, "evidence_date")],
        funding_notes=sourced("funding-notes"), points=ed.valid_briefs(curated("assessment-points"), build_date),
        updates=[r for r in curated("source-updates") if r["published"] <= build_date],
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


def cite(c: SimpleNamespace, item: str, sources: list[tuple[str, str]], note: str = "") -> str:
    """Two citations: this publication, and every source behind the figure."""
    return ('<div class="citebar">'
            f'<button type="button" class="cite" data-cite="{esc(ed.citation(c.build_date, item))}">Cite this dashboard</button>'
            f'<button type="button" class="cite" data-cite="{esc(ed.evidence_citation(sources, note))}">Cite the underlying evidence</button></div>')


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
    return {"line": ed.reader_line(record, c.titles), "when": ed.when_reported(record), "source_name": record.get("source") or "",
            "source_url": links_for(c, record)[0]}


def unique_sources(rows: list[dict]) -> list[tuple[str, str]]:
    """Name, date and place in the document for each distinct source."""
    found = {}
    for r in rows:
        where = r.get("locator") or (f'p. {r["page"]}' if r.get("page") else "")
        name = ", ".join(x for x in ((r.get("source_name") or r.get("source") or "").replace(" (members only)", ""), where, ed.source_date(r.get("source_date"))) if x)
        found.setdefault((name, r.get("source_url") or ""), None)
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


# ----------------------------------------------------------- header, indicators

def header(c) -> str:
    found = ed.assess_coverage(c.coverage)
    gap = " gap" if found["gaps"] else ""
    return (
        f'<header class="rheader" id="top"><div class="eyebrow">{ed.PUBLISHER}</div><h1>{ed.PUBLICATION}</h1>'
        f'<p class="rsub">{ed.SUBTITLE}</p>'
        f'<p class="rpub">Published by {ed.PUBLISHER} | Updated <time datetime="{esc(c.build_date)}">{long_date(c.build_date)}</time></p>'
        '<p class="rdeck">This weekly publication tracks the development of carbon capture and storage (CCS) worldwide. '
        'It draws on international project databases, government announcements, company disclosures, scientific research '
        'and industry reporting.</p>'
        '<p class="rdeck">It distinguishes operating facilities from proposed developments, announced funding from actual '
        'expenditure, and the capacity to capture CO₂ from the quantities reported as stored underground.</p>'
        '<p class="rlinks"><a href="#freshness">About this edition</a><a href="#data-sources">Data sources</a>'
        '<a href="#how-to-cite">How to cite this publication</a><a href="#methodology">Definitions and methodology</a></p>'
        f'<p class="covernote{gap}"><b>Coverage.</b> {esc(ed.coverage_line(c.coverage))} <a href="#freshness">Details</a></p></header>'
        '<nav class="sectionnav" aria-label="Sections">'
        + "".join(f'<a href="#{anchor}">{i} {label}</a>' for i, (anchor, label) in enumerate((
            ("freshness", "About"), ("changed", "Key developments"), ("deployment", "Deployment and storage"),
            ("australia", "Australia"), ("funding", "Funding and investment"), ("map", "World map"),
            ("policy", "Policy"), ("technology", "Technology"), ("social", "Media and community"),
            ("evidence", "Source library"), ("methodology", "Methodology")), 1)) + "</nav>")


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
    return f'Converted to Australian dollars at fixed reference rates of {long_date(c.model["fx_asof"])}. See the programme table in section 5.'


def indicators(c) -> str:
    g, s, f = c.gccsi["global"], c.london["summary"], c.funding
    asof = month_year(c.gccsi["data_asof"])
    gccsi_src = source_link(GCCSI_NAME, url=c.gccsi["source_url"]) + f', {esc(c.gccsi["dataset"])}, data to {asof}'
    eor = s["by_storage_class"]["eor"]

    def card(value: str, label: str, text: str, source: str, citation: str) -> str:
        return (f'<article class="rkpi"><span class="rkv">{esc(value)}</span><span class="rkl">{esc(label)}</span>'
                f'<p class="rkd">{text}</p><span class="rkb">Source: {source}</span>{citation}</article>')

    stored = f'Recorded geological CO₂ storage, {s["year_start"]}–{s["year_end"]}'
    return (
        '<section class="rkpis" aria-label="Headline indicators">'
        + card(f'{g["operating_facilities"]:,}', "Operating CCS facilities worldwide",
               f'The {GCCSI_NAME} classified {g["operating_facilities"]:,} commercial CCS facilities as operating in {asof}. '
               'These include capture, transport and storage infrastructure.', gccsi_src,
               cite(c, "Operating CCS facilities worldwide", [src_gccsi(c)]))
        + card(tonnes(g["operating_capacity_mtpa"], True), "Global operating CO₂ capture capacity",
               f'The combined design capacity of operating capture facilities worldwide, as reported in {asof}. '
               'Actual annual capture may be lower.', gccsi_src,
               cite(c, "Global operating CO₂ capture capacity", [src_gccsi(c)]))
        + card(tonnes(g["construction_capacity_mtpa"], True), "Additional capture capacity under construction",
               f'The {GCCSI_NAME} identified {g["construction_facilities"]:,} CCS facilities under construction in {asof}. '
               'Some are transport or storage sites with no capture capacity.', gccsi_src,
               cite(c, "CO₂ capture capacity under construction", [src_gccsi(c)]))
        + card(tonnes(s["cumulative_all_storage_mt"]), stored,
               f'Recorded by {s["project_count"]} projects in the London Register. About {percent(eor["cumulative_mt"], s["cumulative_all_storage_mt"], 0)} is associated with '
               'enhanced oil recovery and may include recycled CO₂.',
               source_link("London Register", url=c.london["source_url"]) + f', {c.london["edition"]} edition, data to {s["year_end"]}',
               cite(c, stored, [src_london(c)]))
        + card(f'{f["dedicated_limit_programmes"]} of {f["ccs_specific_programmes"]}', "CCS-specific government programmes with separate published limits",
               esc(f'These limits total {money(f["dedicated_limit_aud"])} over the programmes’ lifetimes. ' if f["dedicated_limit_aud"] else "")
               + 'The other programmes have no separate limit that can be added. The list is not a complete account of government support.',
               f'<a href="#funding">CO2CRC programme table</a>, {long_date(c.build_date)}',
               cite(c, "CCS-specific government programmes with separate published limits", funding_sources(c, "dedicated"), "CO2CRC added the limits. " + fx_note(c)))
        + '</section><p class="source-note">One megatonne (Mt) is one million tonnes. Annual capacity describes how much CO₂ a '
        'facility is designed to process in a year. Recorded storage is the total quantity reported over many years.</p>')


def assessment_points(c) -> list[dict]:
    """Linked conclusions that hold for this edition's data. Each has its own condition or expiry date."""
    g, old, s = c.gccsi["global"], c.gccsi.get("previous_edition") or {}, c.london["summary"]
    points = [{"order": int(p["order"]), "heading": p["heading"], "text": p["text"], "section": p["section"], "label": p["section_label"],
               "recent": any(ed.in_period(r, c.period) for r in c.fresh if r.get("id") in ed._ids(p["event_ids"]))} for p in c.points]
    sites, amount = (ed.growth(g[k], old.get(k)) for k in ("operating_facilities", "operating_capacity_mtpa"))
    if sites and amount and int(sites[:-1]) - int(amount[:-1]) >= 10 and int(amount[:-1]) >= 0:
        points.append({"order": 1, "heading": "Infrastructure expanded faster than capture capacity", "section": "deployment", "label": "Section 3", "recent": False,
                       "text": f'From {month_year(old["data_asof"])} to {month_year(c.gccsi["data_asof"])} the {GCCSI_NAME} count of operating facilities grew by about {sites}. '
                               f'Annual capture capacity grew by about {amount}. New transport and storage facilities can raise the count without adding capture capacity.'})
    if s["latest_annual_projects_missing"]:
        points.append({"order": 4, "heading": "Reported storage remains incomplete", "section": "deployment", "label": "Section 3", "recent": False,
                       "text": f'The London Register has {s["year_end"]} values for {s["latest_annual_projects_with_value"]} of its {s["project_count"]} projects. '
                               f'Differences in period, scope and measurement prevent a direct comparison with {c.gccsi["data_asof"][:4]} capture capacity.'})
    return sorted(points, key=lambda p: p["order"])


def assessment(c) -> str:
    points = assessment_points(c)
    if not points:
        return ""
    return ('<section class="assess" aria-labelledby="assessment"><h2 id="assessment">CO2CRC assessment</h2><ol>' + "".join(
        f'<li><b>{esc(p["heading"])}.</b> {esc(p["text"])} <span class="source-note">{"This reporting period" if p["recent"] else "Longer-term context"}. '
        f'<a href="#{p["section"]}">{esc(p["label"])}</a></span></li>' for p in points) + "</ol></section>")


# -------------------------------------------------------------- sections 1, 2

def records_phrase(c) -> str:
    monitored, reports = c.counts.get("daily_news", 0), c.counts.get("periodic_report", 0)
    return (f"{monitored + reports:,} source records, comprising {monitored:,} from regular monitoring and {reports:,} entries from periodic reports")


def section_about(c) -> str:
    days = c.coverage.get("days") or []
    window = f'{long_date(min(d["date"] for d in days))} to {long_date(max(d["date"] for d in days))}' if days else "Not assessed"
    start = c.period["start"]
    previous = "None before this edition" if c.period["first_edition"] else long_date(start)
    out = ['<h2 id="freshness">1 · About this edition and its coverage</h2>',
           f'<p>This edition includes developments recorded up to {long_date(c.latest_record) if c.latest_record else "an unconfirmed date"}. {esc(coverage_note(c.coverage))}</p>',
           f'<p>The archive holds {records_phrase(c)}. A source record is one article, announcement or report entry. Several records can describe the same event, so the number of records is not '
           'the number of events or projects.</p>',
           table(["Date or period", "This edition", "Meaning"], [
               ["Page generated", long_date(c.build_date), "The date of the data on this page. It does not show that the page was distributed."],
               ["Previous archived board edition", previous, "The latest dated copy kept by CO2CRC. Distribution dates are not recorded here."],
               ["Comparison period", f'{"From" if c.period["first_edition"] else "After"} {long_date(start)}, up to {long_date(c.build_date)}', "Used for “key developments” and other lists of recent items."],
               ["Monitoring check", window, "The weekdays for which CO2CRC checked that its searches and news feeds ran."],
               ["Full archive", esc(c.news_period), "Used for the map, regional table and source library."]], caption="Dates and periods used in this edition")]
    s = c.london["summary"]
    newer = {u["source_id"]: u for u in c.updates}
    out.append(table(
        ["Dataset", "Used for", "Period covered", "Edition or update"],
        [[source_link(f'{GCCSI_NAME}, {c.gccsi["dataset"]}', url=c.gccsi["source_url"]), "Facilities and capture capacity",
          f'As of {month_year(c.gccsi["data_asof"])}', f'{esc(c.gccsi["edition"])} edition'],
         [source_link(f'{IEA_NAME}, CCUS Projects Database', url=c.iea["product_url"]), "Facilities and capture capacity",
          iea_through(c), f'Updated {long_date(c.iea["update_date"])}'],
         [source_link(LONDON_NAME, url=c.london["source_url"]), "Recorded geological CO₂ storage",
          f'{s["year_start"]}–{s["year_end"]}', f'{esc(c.london["edition"])} edition'
          + (f'<br><span class="source-note">{source_link(newer["london-register"]["public_note"], url=newer["london-register"]["url"])}</span>'
             if "london-register" in newer and newer["london-register"]["newer_edition"] > c.london["edition"] else "")],
         ["CO2CRC monitoring and reviewed records", "Developments, funding, policy and technology",
          esc(c.news_period), long_date(c.build_date)]],
        caption="The reporting date of each dataset differs from the date of this edition"))
    if c.build_date < datasets_added(c.model):
        out.append('<p class="callout bad">This page was rebuilt for an earlier date. It uses international datasets that CO2CRC added after that date, so it does not reproduce what was known then.</p>')
    return "".join(out)


def datasets_added(model: dict) -> str:
    """The day the newest international dataset in use was added. An edition dated earlier could not have used it."""
    return max(model[k]["retrieval_date"] for k in ("gccsi", "iea", "london"))


def deployment_card(c) -> dict | None:
    """Year-on-year change, published once: in the edition whose period covers the new report."""
    now, old = c.gccsi["global"], c.gccsi.get("previous_edition") or {}
    retrieved = c.gccsi.get("retrieval_date", "")
    facilities = ed.growth(now["operating_facilities"], old.get("operating_facilities"))
    amount = ed.growth(now["operating_capacity_mtpa"], old.get("operating_capacity_mtpa"))
    if not (c.period["start"] < retrieved <= c.period["end"]) or facilities is None or amount is None:
        return None
    def change(text: str) -> str:
        return f"fall by {text[1:]}" if text.startswith("-") else f"increase by {text}"
    asof, was = month_year(c.gccsi["data_asof"]), month_year(old["data_asof"])
    reason = c.gccsi.get("edition_note", "").split(". ")[0].rstrip(".")
    return {
        "origin": "dataset", "event_ids": [],
        "headline": f"Operating CCS facilities {change(facilities)}, while capture capacity {'falls' if amount.startswith('-') else 'grows'} by {amount.lstrip('-')}",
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


def development_card(item: dict) -> str:
    why = (f'<p><span class="lbl">Why it matters (CO2CRC analysis)</span>{esc(item["why_it_matters"])}</p>'
           if item["why_it_matters"] else "")
    undated = "" if item["source_date"] or not item.get("when") else f', {esc(item["when"])}'
    return (f'<article class="devcard"><h3>{esc(item["headline"])}</h3><p>{esc(item["summary"])}</p>{why}<p class="src">Source: '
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


def section_changes(c) -> str:
    auto = deployment_card(c)
    cards, others = ed.select_developments(c.fresh, c.period, c.briefs, c.stage_rows, limit=5 if auto else 6, reviewed=c.titles, places=c.places, follows=c.reversals)
    for item in cards + others:
        if item["origin"] == "record" and not item["source_url"]:
            item["source_url"] = c.crosswalk.get(item["event_ids"][0], {}).get("item_url", "")
    cards = ([auto] if auto else []) + cards
    for note in ed.review_warnings(c.build_date, c.briefs, c.technology, c.milestones, c.period,
                                   sum(i["origin"] == "record" for i in cards), c.au_projects, c.updates,
                                   sum(c.crosswalk.get(r.get("id"), {}).get("geography_scope") == "unreviewed" for r in c.fresh)):
        print(f"  ! editorial review: {note}", file=sys.stderr)
    out = ['<h2 id="changed">2 · Key developments since the last edition</h2>',
           f'<p class="sectionlead">{esc(ed.period_sentence(c.period))}</p>']
    if cards:
        out.append('<div class="cards">' + "".join(development_card(i) for i in cards) + "</div>")
    else:
        out.append("<p>No developments meeting the selection criteria were identified in the sources monitored during this period.</p>")
    if others:
        out.append('<h3 class="q">Also recorded in this period</h3>' + also_recorded(others))
    out.append('<p class="source-note">Changes to figures in earlier editions are explained in '
               '<a href="#revisions">Revisions and corrections</a>.</p>')
    return "".join(out)


# ----------------------------------------------------------------- section 3

def section_deployment(c) -> str:
    g, prev, s = c.gccsi["global"], c.gccsi["previous_edition"], c.london["summary"]
    asof = month_year(c.gccsi["data_asof"])
    iea = defaultdict(lambda: [0, 0.0])
    for row in c.iea_rows:
        entry = iea[(row["source_status"], row["capacity_basis"])]
        entry[0] += 1
        entry[1] += as_number(row["capacity_mtpa"]) or 0
    op, build = iea[("Operational", "capture_capacity")], iea[("Under construction", "capture_capacity")]
    limits = c.iea["coverage_thresholds"]
    out = [
        '<h2 id="deployment">3 · Global CCS deployment and storage performance</h2>',
        f'<p class="sectionlead">The {GCCSI_NAME} counted {g["operating_facilities"]:,} operating facilities in {asof}, with capacity to capture '
        f'{tonnes(g["operating_capacity_mtpa"], True)}. The London Register records {tonnes(s["cumulative_all_storage_mt"])} of CO₂ stored '
        f'from {s["year_start"]} to {s["year_end"]}. These figures cover different years and cannot be divided to calculate how fully facilities are used.</p>',
        '<h3 class="q">How many CCS facilities are operating worldwide?</h3>',
        table(["Measure", f"{IEA_NAME} (IEA)", GCCSI_NAME],
              [["Publication", f'{source_link(c.iea["dataset"] + " " + c.iea["edition"], url=c.iea["product_url"])}, updated {long_date(c.iea["update_date"])}',
                f'{source_link(c.gccsi["dataset"], url=c.gccsi["source_url"])}'],
               ["Reporting period", iea_through(c), asof],
               ["Operating entries or facilities", f"{op[0]:,} capture entries", f'{g["operating_facilities"]:,} facilities across the CCS chain'],
               ["Operating capture capacity", mt(op[1], 1, True), mt(g["operating_capacity_mtpa"], 0, True)],
               ["Entries or facilities under construction", f"{build[0]:,} capture entries", f'{g["construction_facilities"]:,} facilities across the CCS chain'],
               ["Capture capacity under construction", mt(build[1], 1, True), mt(g["construction_capacity_mtpa"], 0, True)]],
              caption="Operating and under-construction CCS, by source", numeric=(1, 2)),
        cite(c, "Operating and under-construction CCS, by source", [src_iea(c), src_gccsi(c)],
             "The two datasets use different definitions and dates and are not combined."),
        '<h3 class="q">How much additional capacity is being developed?</h3>',
        f'<p>The {GCCSI_NAME} reports {g["construction_facilities"]:,} facilities under construction with capture capacity of '
        f'{tonnes(g["construction_capacity_mtpa"], True)}. In {month_year(prev["data_asof"])} it reported {prev["construction_facilities"]:,} facilities and '
        f'{tonnes(prev["construction_capacity_mtpa"], True)}. A further {g["development_facilities"]:,} facilities are in development. '
        f'All stages together, from development to operation, have capture capacity of {tonnes(g["pipeline_capacity_mtpa"], True)}. That total is not a forecast, '
        'because projects in development may be delayed, changed or cancelled.</p>',
        f'<p class="source-note">{esc(c.gccsi["edition_note"])}</p>',
        '<h3 class="q">What the capacity figures describe</h3>',
        '<ol class="chain"><li><b>Capture</b>CO₂ is separated from an industrial process, a power station or the air.</li>'
        '<li><b>Transport</b>CO₂ is moved by pipeline, ship or other infrastructure.</li>'
        '<li><b>Injection</b>CO₂ is injected into a suitable geological formation.</li>'
        '<li><b>Storage and monitoring</b>The behaviour of the injected CO₂ is monitored and assessed.</li></ol>'
        '<p>The same tonne of CO₂ may pass through capture, transport and injection infrastructure. Adding the capacities of these '
        'stages would count it several times.</p>',
        selected_register(c), storage(c),
        '<h3 class="q">Why do international CCS databases report different figures?</h3>',
        f'<p>The {IEA_NAME} and the {GCCSI_NAME} maintain separate databases. They apply different inclusion criteria, classify project '
        'components differently and update their information at different times. A single development may include a capture facility, a '
        'transport network and a storage site, and each may be counted separately. Combining the two datasets without matching individual '
        'components would introduce double counting.</p>'
        f'<p>The IEA generally includes projects with announced capacity above {limits["general_tco2_per_year"]:,} tonnes of CO₂ a year, or above '
        f'{limits["direct_air_capture_tco2_per_year"]:,} tonnes a year for {term("dac", "direct air capture")}. Commercial projects may be included when their '
        'capacity is unknown. It excludes uses of CO₂ with low climate benefit, conventional use within urea plants, and naturally occurring '
        'CO₂ used for enhanced oil recovery.</p>',
    ]
    return "".join(out)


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
    operating = sum(r["value"] for r in capture["operating"])
    shown = len({e["name"] for group in (capture, inject) for entries in group.values() for e in entries})
    text = (
        '<h3 class="q">Development stages of selected CCS projects monitored by CO2CRC</h3>'
        '<p>CO2CRC maintains a separate register of selected projects, infrastructure developments and policy initiatives for detailed '
        f'monitoring. It has {n} entries, of which {shown} have a published capture or injection capacity and appear in the table. CO2CRC chose the entries at its '
        'discretion and has not published formal selection criteria. The register covers only part of the global industry and is not a statistically representative sample.</p>'
        f'<p>The selected operating capture projects have a combined design capacity of {tonnes(operating, True)}. The {GCCSI_NAME} reports '
        f'{tonnes(c.gccsi["global"]["operating_capacity_mtpa"], True)} across operating facilities worldwide. The two figures describe different project populations.</p>'
        + table(["Development stage", "Capture facilities", "Annual capture capacity", "Storage sites", "Annual injection capacity", "Projects"],
                rows, caption="Selected projects only: design capacity by development stage. This is not a worldwide total.", numeric=(1, 2, 3, 4)))
    text += ('<p class="source-note">Permitting and engineering stages can overlap, so the order does not describe a fixed sequence. '
             'Capture and injection capacities are separate measures and are not added together. Linked names lead to the capacity source. '
             'Each entry with news in the archive can be found by its name in the <a href="#evidence">source library</a>.')
    labels = {"utilisation_capacity": "CO₂ use", "transport_capacity": "CO₂ transport"}
    for kind, entry in other:
        text += f' {esc(entry["name"])} is recorded separately with {labels.get(kind, "other")} capacity of {tonnes(entry["value"], True)}.'
    return text + " Government capacity targets appear in the <a href=\"#policy\">policy section</a>.</p>"


def storage(c) -> str:
    s = c.london["summary"]
    total, end = s["cumulative_all_storage_mt"], s["year_end"]
    order = [k for k in ed.STORAGE_CLASS if k in s["by_storage_class"]]
    cls = s["by_storage_class"]
    rows = [[f'<b>{ed.STORAGE_CLASS[k][0]}</b><br><span class="source-note">{ed.STORAGE_CLASS[k][1]}</span>', str(cls[k]["projects"]),
             mt(cls[k]["cumulative_mt"]), percent(cls[k]["cumulative_mt"], total),
             f'{mt(cls[k]["latest_annual_mt"])} from {cls[k]["latest_annual_projects_with_value"]}'] for k in order]
    have, zero = s["latest_annual_projects_with_value"], s["latest_annual_projects_recorded_zero"]
    return (
        '<h3 class="q">How much geological CO₂ storage has been recorded?</h3>'
        f'<p>The {esc(c.london["edition"])} edition of the {source_link(LONDON_NAME, url=c.london["source_url"])} records a cumulative '
        f'{tonnes(total)} of CO₂ from {s["project_count"]} projects between {s["year_start"]} and {end}. Approximately '
        f'{percent(cls["eor"]["cumulative_mt"], total, 0)} of this volume is associated with {term("eor", "enhanced oil recovery")}, where CO₂ is injected into '
        f'oil reservoirs to increase production. Dedicated geological storage accounts for approximately {percent(cls["dedicated"]["cumulative_mt"], total, 0)}.</p>'
        + table(["Storage category", "Projects", f'Cumulative storage, {s["year_start"]}–{end}', "Share", f"Recorded for {end}, and number of projects"],
                rows, ["Total", str(s["project_count"]), mt(total), "100%", f'{mt(s["latest_annual_all_storage_mt"])} from {have}'],
                caption="Recorded geological CO₂ storage, by category", numeric=(1, 2, 3, 4))
        + cite(c, "Recorded geological CO₂ storage, by category", [src_london(c)],
               "CO2CRC derived the dedicated and associated categories from the storage type of each project.")
        + '<details><summary>Figures to two decimal places</summary>' + table(["Storage category", f'Cumulative storage, {s["year_start"]}–{end}', f"Recorded for {end}"],
            [[ed.STORAGE_CLASS[k][0], mt(cls[k]["cumulative_mt"], 2), mt(cls[k]["latest_annual_mt"], 2)] for k in order],
            ["Total", mt(total, 2), mt(s["latest_annual_all_storage_mt"], 2)], numeric=(1, 2)) + '<p>Each figure is rounded once from the source value. Rounded parts may therefore not add exactly to the rounded total.</p></details>'
        + f'<p>For {end}, the register contains annual storage figures for {have} projects, totalling {tonnes(s["latest_annual_all_storage_mt"])}. '
        f'The other {s["latest_annual_projects_missing"]} have no figure for that year. They may have closed, may have started later or may not have published a figure. '
        + (f'{count_word(zero).capitalize()} {plural(zero, "project")} recorded zero. ' if zero else "")
        + 'Some historical values are averages derived from cumulative disclosures and are not direct annual measurements.</p>'
        '<p class="source-note">The register identifies enhanced oil recovery projects. CO2CRC derived the other two categories from each project\'s storage type, '
        'so individual classifications carry some uncertainty.</p>'
        '<p class="source-note">Accounting for enhanced oil recovery varies by project. Some reported volumes include CO₂ that returns with the oil and is injected again. The register does not separate new from recycled CO₂ for every project. '
        'These volumes are not independently verified reductions in emissions. Tonnes captured, injected, retained underground and avoided as net emissions are different measures.</p>')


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
    rows, sites, evidence, shares = [], australian_facilities(c), [], []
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
        share = share_injected(f["annual"], f["available"])
        if share:
            shares.append((f, share))
        total = "Data unavailable"
        if f["total"]:
            total = f'{reported_quantity(f["total"])}<br><span class="source-note">{esc(f["total"]["period_label"])}</span>'
            cited(f["total"], "cumulative figure")
        inject, design = f["inject"], "Data unavailable"
        if inject:
            design = mt(inject["nameplate_mtpa"], 1, True)
            if "CO2e" in inject["capacity_status"]:
                design = f'Up to {as_number(inject["nameplate_mtpa"]):.1f} Mt CO₂e/year, depending on CO₂e availability'
        status, started, limits = f["status"], esc(f["since"]), "None recorded"
        if status:
            evidence.append(status)
            started = f'{ed.source_date(status["first_injection"])}<br><span class="source-note">first injection</span>'
            limits = f'{esc(status["constraint"])}<br><span class="source-note">{source_link(status["source_name"] + ", " + status["locator"], "", status["source_date"], status["source_url"])}</span>'
        rows.append([f'<b>{esc(f["name"])}</b><br><span class="source-note">{esc(f["operator"])}, {esc(f["place"])}</span>', started,
                     mt(f["capture"], 1, True), design, annual, total, limits, "; ".join(dict.fromkeys(sources))])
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
    out = [
        '<h2 id="australia">4 · Australia\'s position in global CCS deployment</h2>',
        f'<p>Australia operates {count_word(au["facilities"])} commercial CCS {plural(au["facilities"], "facility", "facilities")}, {esc(where)}. Together, they account for '
        f'approximately {tonnes(au["capture_capacity_mtpa"])} of annual design capture capacity. This is about '
        f'{percent(au["capture_capacity_mtpa"], g["operating_capacity_mtpa"])} of the global operating capture capacity reported by the {GCCSI_NAME} in {asof}.</p>',
        table(["Facility and operator", "Operating since", "Design capture capacity", "Design injection capacity",
               "Latest reported annual injection", "Cumulative injection", "Reported operating constraint", "Sources"], rows,
              caption="Operating commercial CCS facilities in Australia", wide=True),
        cite(c, "Operating commercial CCS facilities in Australia", [src_gccsi(c), *unique_sources(evidence)]),
        '<p>Capture and injection capacity are shown separately because they measure different stages, even where the values are the same. '
        f'The injection capacities use different units and are not added together. {caveat}</p>',
    ]
    for f, share in shares:
        a, b = f["annual"], f["available"]
        out.append(f'<p>In the {esc(a["period_label"])}, {esc(f["name"])} injected {reported_quantity(a)} of the {reported_quantity(b)} removed from gas and available for injection, or {share}. '
                   'This share does not measure use of design capacity or compliance with regulatory conditions.</p>')
    if gorgon and as_number(gorgon["capacity_mtpa"]) and as_number(gorgon["capacity_mtpa"]) != as_number(gorgon["announced_capacity_mtpa"]):
        out.append(f'<p class="source-note">Sources differ on Gorgon. The IEA database lists an announced capture capacity of {gorgon["announced_capacity_mtpa"]} Mt/year and its own '
                   f'estimate of {gorgon["capacity_mtpa"]} Mt/year. The percentage of global capacity above uses {GCCSI_NAME} figures throughout.</p>')
    out.append(performance_history(c))
    briefs = [b for b in ed.valid_briefs(c.briefs, c.build_date) if b["placement"] in ("australia", "both")
              and ed.recorded_in_period(b, c.fresh, c.period)]
    briefs.sort(key=lambda b: int(b["priority"]) if b["placement"] == "australia" else 2)
    out.append('<h3 class="q">Recent Australian developments</h3>')
    if briefs:
        rows = [[f'<b>{esc(b["headline"])}</b><br>{esc(b["summary"])}<br><span class="source-note">CO2CRC analysis: {esc(b["why_it_matters"])}</span>',
                 (f'{esc(b["previous_status"])} → {esc(b["current_status"])}' if b["previous_status"] else esc(b["current_status"])),
                 source_link(b["source_name"], b["source_type"], b["source_date"], b["source_url"]) + also_from(b)] for b in briefs]
        out.append(table(["Development", "Status", "Source"], rows))
    else:
        recent = [r for r in c.fresh if ed.in_period(r, c.period) and "Australia" in r.get("_places", [])
                  and r.get("section") in ("projects", "policy", "markets")]
        recent.sort(key=lambda r: (r.get("co2crc_relevance") == "high", r["briefing_date"], r["id"]), reverse=True)
        lines = [i for i in (public_item(c, r) for r in recent) if i["line"]]
        out.append(also_recorded(lines) if lines else
                   "<p>No relevant Australian developments were identified in the sources monitored during this period.</p>")
    proposed = [r for r in c.au_projects if r["group"] == "proposed"]
    if proposed:
        late = {id(r) for r in ed.due_for_review(proposed, c.build_date)}
        out.append('<h3 class="q">Status of other Australian projects</h3>' + table(
            ["Project", "Latest verified status", "Next milestone", "Still outstanding", "Evidence"],
            [[f'<b>{esc(r["name"])}</b><br><span class="source-note">{esc(r["operator"])}</span>', esc(r["status"]), esc(r["next_milestone"]), esc(r["outstanding"]),
              source_link(r["source_name"] + (f', {r["locator"]}' if r["locator"] else ""), "", r["evidence_date"], r["source_url"])
              + ('<br><span class="source-note">Due for review. The status may have changed.</span>' if id(r) in late else "")] for r in proposed],
            caption="Selected proposed projects, with the date of the latest evidence")
            + '<p class="source-note">CO2CRC reviews this evidence each quarter. A gap here means that CO2CRC has not found a statement. It does not mean that none exists.</p>')
    out.append('<h3 class="q">How Australian policy affects CCS</h3>')
    out.append(table(["Topic", "Current arrangement", "Source"],
                     [[f'<b>{esc(r["topic"])}</b>', esc(r["text"]), source_link(r["source_name"], "", r["source_date"], r["source_url"])
                       + f'<br><span class="source-note">Reviewed {long_date(r["reviewed"])}</span>'] for r in c.au_policy]))
    return "".join(out)


def performance_history(c) -> str:
    """Earlier operator figures, kept with their own dates."""
    label = {"annual_injection": "Injected in the period", "available_for_injection": "Available for injection", "cumulative_injection": "Cumulative injection"}
    rows = sorted(c.model["australia"]["facility_performance"], key=lambda r: (r["name"], r["measure"], r["period_end"]), reverse=True)
    if not rows:
        return ""
    return ('<details><summary>Operator figures for earlier periods</summary>' + table(
        ["Facility", "Measure", "Amount", "Reporting period", "Basis", "Source"],
        [[esc(r["name"]), label[r["measure"]], reported_quantity(r), esc(r["period_label"]) + partial_year(r), esc(r["volume_basis"].capitalize()),
          source_link(r["source_name"] + (f', {r["locator"]}' if r["locator"] else ""), "", r["source_date"], r["source_url"])] for r in rows], wide=True)
        + "<p>Annual and cumulative figures come from different documents and can cover different periods. They are not combined.</p></details>")


# ----------------------------------------------------------------- section 5

def named(programmes: list[dict]) -> str:
    return ed.join_list([f'{p["programme"]} ({p["country"]})' for p in programmes])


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
    out = [
        '<h2 id="funding">5 · Government funding and commercial investment</h2>',
        '<p class="sectionlead">Government funding programmes often extend over many years. Published limits may depend on project completion, '
        'operating performance or verified emissions reductions. Contracted amounts may be paid in instalments.</p>',
        f"<p>{esc(programme_statement(c))}</p>",
        table(["Funding measure", "Amount", "Explanation"], [
            ["<b>How much government support has been announced?</b><br>Separate published limits for CCS", money(f["dedicated_limit_aud"]),
             f'The most that can be paid over the lifetime of {esc(named(groups["dedicated"]))}. It is not annual spending.'],
            ["Published limits that also cover other technologies", money(f["whole_programme_limit_aud"]),
             f'Whole amounts for {count_word(len(groups["whole-programme"]))} programmes, including UK support for two clusters that also covers hydrogen. The CCS share is not published, so this is not a CCS figure and is not added to the one above.'],
            ["Estimates, proposals and measures without a limit", "Not added", esc(named(apart)) + ". The table below shows each amount and why it is left out."],
            ["<b>How much has been awarded or contracted?</b>", "No consistent total",
             "Published decisions include allocations, projects selected for negotiations and contracts with conditional payment limits. The available disclosures do not support a consistent total for signed awards or payments."],
            ["<b>How much has actually been paid?</b>", "Incomplete data",
             ("Documented payments were found only for " + esc(ed.join_list(sorted({d["country"] for d in paid}))) + ", and are listed below. " if paid else "") + "For other programmes, expenditure is recorded as unknown."]],
            caption="Government support for CCS", numeric=(1,)),
        cite(c, "Government support for CCS", unique_sources(c.programmes) + unique_sources(c.decisions), fx_note(c)),
        programme_tables(c), funding_bridge(c),
        '<h3 class="q">What has been reported in individual announcements?</h3>',
        f'<p>The amounts below come from individual announcements recorded in {esc(c.news_period)} and from periodic industry reports. They describe different things, may overlap and should not be added together.</p>']
    rows = []
    for key, (label, text) in ed.FUNDING_CATEGORY.items():
        count, value = sums[key]
        rows.append([label, str(count), money(value) if count else "No amount recorded", esc(text)])
    out.append(table(["Type of announcement", "Announcements", "Amounts reported", "What it means"], rows,
                     caption="Amounts reported in individual announcements", numeric=(1, 2)))
    out.append(announcement_table(c))
    largest = sorted((r for r in c.commitments if r["category"] == "project_capex"), key=lambda r: -(as_number(r["reported_value_aud"]) or 0))[:4]
    share = "Not separately identified. The cost covers a larger development"
    out.append('<details><summary>Largest estimated project costs</summary>' + table(
        ["Announcement", "Amount", "Status", "Cost attributable to CCS"],
        [[f'<span class="source-title">{esc(r["headline"])}</span>' + (f'<br><a href="{esc(r["source_url"])}" target="_blank" rel="noopener">{source_label(r["source_url"], c)}</a>' if r["source_url"] else ""),
          money(r["reported_value_aud"]), esc(r["commitment_status"].capitalize()),
          share if r["ccs_specific_share_known"].startswith("no ") else "Not stated in the record"] for r in largest], numeric=(1,))
        + "<p>The approximately US$7 billion Tangguh development in Indonesia includes gas production and carbon capture infrastructure. The available information does not identify the cost of CCS alone.</p></details>")
    out.append(f'<p class="source-note">Amounts are converted to Australian dollars at fixed reference rates of {long_date(c.model["fx_asof"])}, so later currency movements do not change the comparison. '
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
    return ('<details id="funding-programmes"><summary>Every programme, and how the total was calculated</summary>' + table(
        ["Programme", "Published amount and period", "Amount for CCS", "Australian dollars", "Why it is or is not added", "Source"], rows,
        caption="Government programmes tracked by CO2CRC. Amounts in brackets are shown for scale and are not added", numeric=(3,), wide=True)
        + '</details><details id="funding-decisions"><summary>Selections, awards, contracts and payments</summary>' + table(
        ["Project or programme", "Stage", "Amount", "Australian dollars", "Conditions and payment", "Explanation", "Source"], decisions,
        caption="Documented decisions. Amounts at different stages are not added together", numeric=(3,), wide=True)
        + '</details><p><button type="button" class="export" id="funding-export">Download the funding evidence (CSV)</button></p>'
        + f'<script type="application/json" id="funding-data">{public_json([list(c.reconciliation[0]), *(list(r.values()) for r in c.reconciliation)])}</script>')


def public_json(value: object) -> str:
    """JSON that cannot close the script element it is placed in."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def funding_bridge(c) -> str:
    """How separate figures from one country relate to each other."""
    out = []
    for topic in dict.fromkeys(n["topic"] for n in c.funding_notes):
        rows = [[esc(n["item"]), esc(ed.amount_text(n["amount"], n["currency"]) or "See the table"), esc(n["treatment"]),
                 esc(n["explanation"]) + (f'<br><span class="source-note">{source_link(n["source_name"], "", n["source_date"], n["source_url"])}</span>' if n["source_url"] else "")]
                for n in sorted((n for n in c.funding_notes if n["topic"] == topic), key=lambda n: int(n["order"]))]
        out.append(f"<h3 class=\"q\">How the {esc(topic)} figures relate</h3>" + table(["Item", "Amount", "Where it is counted", "Explanation"], rows, numeric=(1,)))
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
    return ('<details id="funding-announcements"><summary>Government announcements, one by one</summary>' + table(
        ["Original title", "Amount", "Australian dollars", "Stage", "Notes", "Source"], rows, numeric=(2,), wide=True) + "</details>")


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
        + row("Projects in the register", str(s["project_count"]))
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
    return ('<h3 class="q">Geographical distribution of recorded CCS developments</h3>' + table(
        ["Region", "Source records", *(ed.FUNDING_CATEGORY[k][0] for k in kinds)], rows,
        ["All records", f'{c.model["reconciliation"]["global_events"]:,}', *(money(sum(v for (_, k2), v in value.items() if k2 == k)) for k in kinds)],
        caption=f'Source records from {esc(month_range(r["briefing_date"] for r in c.fresh))}, with reported amounts by type', numeric=(1, 2, 3, 4, 5), wide=True)
        + '<p class="source-note">Each source record is counted once, where the project is located or, for policy, in the responsible country. Several records can describe one event. '
        'Company headquarters do not determine location. Records covering several countries, the whole world or a location still under review have their own rows. European Union-wide '
        'measures are not assigned to individual member states. The financial columns measure different things and should not be added together. Some project '
        'costs include plant that is not CCS. Supplier contracts, proposals, cancelled projects and withdrawn funding are excluded from this table.</p>')


# ----------------------------------------------------------------- section 7

def section_policy(c) -> str:
    out = ['<h2 id="policy">7 · Policy commitments, regulation and upcoming deadlines</h2>',
           '<p class="sectionlead">Governments and companies announce CCS commitments with varying degrees of legal and commercial certainty. This section distinguishes '
           'binding regulatory requirements from government objectives, corporate development plans and commercial deadlines.</p>',
           '<dl class="defs">' + "".join(f"<dt>{esc(a)}</dt><dd>{esc(b)}</dd>" for a, b in ed.POLICY_CLASS.values()) + "</dl>"]

    def rows(items: list[dict]) -> list[list[str]]:
        return [[f'<b>{esc(m["date_label"])}</b><br><span class="source-note">{esc(m["date_type"])}</span>',
                 f'{esc(m["jurisdiction"])}<br><span class="source-note">{esc(m["authority"])}</span>', esc(m["instrument"]),
                 esc(m["requirement"]) + (f'<br><span class="source-note">{esc(m["note"])}</span>' if m["note"] else ""),
                 f'{esc(ed.POLICY_CLASS[m["classification"]][0])}<br><span class="source-note">Status: {esc(ed.milestone_status(m, c.build_date))}</span>',
                 source_link(m["source_name"], "", m["source_date"], m["source_url"])] for m in items]

    head = ["Relevant date", "Jurisdiction and responsible body", "Instrument or project", "Requirement or intended milestone", "Type and status", "Source"]
    ordered = sorted(c.milestones, key=lambda m: m["relevant_date"])
    ahead = [m for m in ordered if m["relevant_date"] >= c.build_date]
    past = [m for m in reversed(ordered) if m["relevant_date"] < c.build_date]
    if ahead:
        out.append(table(head, rows(ahead), caption="Upcoming dates"))
    if past:
        out.append(table(head, rows(past), caption="Recent changes and dates that have passed"))
    if c.milestones:
        out.append(f'<p class="source-note">CO2CRC last reviewed these entries against their sources on {long_date(max(m["reviewed"] for m in c.milestones))}. '
                   'The list is selective. A date that has passed is not treated as completed unless a source confirms the outcome.</p>')
    else:
        out.append('<p class="source-note">No policy entries had been reviewed by the date of this edition.</p>')
    recent = [r for r in c.fresh if r.get("section") == "policy" and ed.in_period(r, c.period) and r.get("co2crc_relevance") in ("high", "medium")]
    recent.sort(key=lambda r: (r.get("co2crc_relevance") == "high", r["briefing_date"], r["id"]), reverse=True)
    if recent:
        out.append(f'<h3 class="q">Policy developments recorded in this period</h3><p>{len(recent):,} {plural(len(recent), "record concerns", "records concern")} CCS policy or regulation. '
                   'Several may describe the same measure. Those most relevant to CO2CRC are listed first.</p>' + also_recorded([public_item(c, r) for r in recent]))
    return "".join(out)


# ----------------------------------------------------------------- section 8

def technology_card(b: dict) -> str:
    own = (f'<p><span class="lbl">Relevance to CO2CRC research</span>{esc(b["relevance_to_co2crc"])}</p>' if b["relevance_to_co2crc"] else "")
    return (f'<article class="devcard"><h3>{esc(b["headline"])}</h3><p>{esc(b["summary"])}</p>'
            f'<p><span class="lbl">Technical significance (CO2CRC analysis)</span>{esc(b["technical_significance"])}</p>'
            f'<p><span class="lbl">Development stage and uncertainty</span>{esc(b["maturity"])}. {esc(b["uncertainty"])}</p>{own}'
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
    out = ['<h2 id="technology">8 · Technology developments and emerging research</h2>',
           '<p class="sectionlead">These entries describe research, trials and early deployment. Laboratory, modelling and pilot results do not establish commercial '
           'performance. The stage and main uncertainty are stated for each reviewed entry.</p>',
           '<h3 class="q">Research developments during this reporting period</h3>']
    if now:
        out.append('<div class="cards">' + "".join(technology_card(b) for b in now) + "</div>")
    if lines:
        out.append(("<p>Also recorded in this period, from the sources named and not reviewed in detail:</p>" if now else
                    "<p>Recorded in this period, from the sources named and not reviewed in detail:</p>") + also_recorded(lines))
    if not now and not lines:
        out.append("<p>No technology developments were identified in the sources monitored during this period.</p>")
    if watched:
        out.append('<h3 class="q">Selected technologies under continuing observation</h3><p>These entries were recorded before this reporting period. The date beside each source shows how old the evidence is.</p>'
                   '<div class="cards">' + "".join(technology_card(b) for b in watched) + "</div>")
    return "".join(out)


# ----------------------------------------------------------------- section 9

def in_media_sample(record: dict) -> bool:
    """The one inclusion rule for the media analysis. MEDIA_RULE explains it to readers."""
    return record.get("section") == "media"


MEDIA_RULE = ("A record is included when CO2CRC placed it in its media and commentary category. News of projects, policy and technology is not included, "
              "even when an article takes a position.")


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
    out = ['<h2 id="social">9 · Media coverage and community perspectives</h2>',
           f'<p>Of the {n} media, opinion and community-related records selected for this analysis ({esc(when)}), CO2CRC classified {esc(said)}. '
           'The classification describes how each item presents or evaluates its subject.</p>'
           f'<p>{MEDIA_RULE} These results describe the material captured by CO2CRC\'s monitoring process. The selection is influenced by the sources monitored, search terms and publication practices. '
           'It cannot be used to estimate public opinion, community acceptance or the overall balance of international media coverage.</p>',
           table(["Classification", "Records", "Share of selected records"], [[t, str(tones[t]), percent(tones[t], n)] for t in order], ["Total", str(n), "100%"],
                 caption=f"Tone of selected media, opinion and community-related records, {esc(when)}", numeric=(1, 2)),
           table(["Subject", *order, "Records on this subject"], by_subject,
                 caption=f"Subject and tone of the same {n} records", numeric=tuple(range(1, len(order) + 2))),
           f'<p class="source-note">CO2CRC reviewed the subject of {n - untagged} of the {n} records. {several} of them {plural(several, "has", "have")} more than one subject and {plural(several, "is", "are")} counted in each, so the rows add to more than {n}. '
           'The tone applies to the item as a whole and may not concern every subject.</p>',
           '<p>A critical assessment of one project does not establish opposition to CCS. This edition does not include representative public opinion research, and documented community responses are not yet recorded separately.</p>',
           '<h3 class="q">Project progress and media tone are separate</h3>'
           '<p><b>Project progress</b> describes what happened to a development. <b>Media tone</b> describes how the source presents it. A factual report of a cancelled project has a neutral tone, '
           'and an editorial can criticise a project that has just been approved. Neither is inferred from the other.</p>']
    listed = [[title_link(r, c), esc(r.get("source") or "Not stated"), long_date(r["briefing_date"]), tone[r["id"]]] for r in chosen[:12]]
    out.append(table(["Original title", "Published by", "Recorded by CO2CRC", "Media tone"], listed, caption="Most recent selected records"))
    return "".join(out)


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


def section_archive(c) -> str:
    fresh = sorted(c.fresh, key=lambda r: (r["briefing_date"], r.get("id") or ""), reverse=True)
    n = len(fresh)
    corrections = defaultdict(list)
    for entry in c.revisions:
        for event in ed._ids(entry["event_ids"]):
            corrections[event].append(entry["revision_id"])
    rows, seen = [], {k: set() for k in ("region", "lifecycle", "sector", "component", "source")}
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
        source = f'{esc(r.get("source") or "Source not named")}<br><span class="source-note">{esc(ed.source_kind(r, kind))}</span>'
        where = ""
        if report:
            where = ", ".join(x for x in (report["title"], f'p. {link["report_page"]}' if link.get("report_page") else "page not recorded") if x)
            source += f'<br><span class="source-note">{esc(where)}. {esc(report["access"])}</span>'
        if url:
            source += f'<br><a href="{esc(url)}" target="_blank" rel="noopener">{"Read the article it cites" if report else "Read original source"}</a>'
        if report:
            source += f'<br><a href="{esc(report["index_url"])}" target="_blank" rel="noopener">Publisher’s publications index</a>'
        elif not url:
            source += '<br><span class="source-note">No link available</span>'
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
        fixed = corrections.get(r.get("id"), [])
        notes += [f'<a href="#rev-{esc(i)}">Subsequent clarification available</a>' for i in fixed]
        published = r.get("pub_date") or ""
        # The entries of a periodic report carry the end of its period, which is not the day they were recorded.
        period = f'{ed.source_date(report["period_start"])} to {ed.source_date(report["period_end"])}' if report else ""
        when = (f"Report covering {esc(period)}" if report else long_date(r["briefing_date"])) + '<br><span class="source-note">' + (
            f"Published {esc(ed.source_date(published))}" if published else "Publication date not recorded") + "</span>"
        attrs = {"date": r["briefing_date"], "region": geo, "countries": "|".join(countries), "lifecycle": stage, "sector": sector, "component": "|".join(parts), "source": kind,
                 "recorded": "" if report else r["briefing_date"], "period": period, "published": published, "publisher": r.get("source") or "", "kind": ed.source_kind(r, kind),
                 "project": name, "register": register, "url": url, "report": where, "progress": progress,
                 # Written as recorded, with no rounding.
                 "amount": "" if r.get("amount") is None else str(r["amount"]), "currency": r.get("currency") or "",
                 "status": r.get("commitment_status") if r.get("commitment_status") not in (None, "na") else "",
                 "capacity": "" if r.get("capacity_mtpa") is None else str(r["capacity_mtpa"]), "correction": "|".join(fixed)}
        rows.append("<tr class=\"evidence-row\"" + "".join(f' data-{k}="{esc(v)}"' for k, v in attrs.items() if v) + f"><td>{when}</td>"
                    f'<td><span class="source-title">{esc(r.get("headline"))}</span>' + (f'<div class="source-note">{". ".join(notes)}</div>' if notes else "")
                    + f"</td><td>{related}</td><td>{esc(ed.REGION.get(geo, geo))}"
                    + (f'<br><span class="source-note">{esc(", ".join(countries))}</span>' if len(countries) > 1 else "") + f"</td><td>{source}</td></tr>")

    def options(key: str, labels: dict) -> list[tuple[str, str]]:
        return sorted(((v, labels.get(v, v[:1].upper() + v[1:])) for v in seen[key]), key=lambda p: (p[1].startswith(("Not classified", "General")), p[1]))

    def select(name: str, label: str, values: list[tuple[str, str]], everything: str = "All") -> str:
        return (f'<label>{esc(label)}<select name="{name}"><option value="all">{everything}</option>'
                + "".join(f'<option value="{esc(v)}">{esc(t)}</option>' for v, t in values) + "</select></label>")

    stages = [(k, v) for k, v in ed.STAGE.items() if k in seen["lifecycle"]]
    return (
        '<h2 id="evidence">10 · Source library and developments archive</h2>'
        f'<p class="sectionlead">Search the {records_phrase(c)}. Several records may describe the same event or project. Titles are those of the original publishers.</p>'
        '<div class="filters" id="evidence-filters">'
        '<label>Search titles, projects and sources<input type="search" name="q" autocomplete="off"></label>'
        + select("time", "Time period", [("7 days", "Latest 7 days"), ("30 days", "Latest 30 days")], "Entire archive")
        + select("region", "Country or region", options("region", ed.REGION)) + select("lifecycle", "Development stage", stages)
        + select("sector", "Sector or topic", options("sector", ed.SECTOR)) + select("component", "Part of the CCS chain", options("component", ed.VALUE_CHAIN))
        + select("source", "Source type", options("source", ed.SOURCE_TYPE))
        + '<button type="button" class="export" id="evidence-export">Download these results (CSV)</button>'
        f'<span class="archive-status" aria-live="polite">Showing <b id="visible-count">{n:,}</b> of {n:,} source records.</span></div>'
        '<div class="archive-wrap" tabindex="0" role="region" aria-label="Source records"><table class="rtbl" id="evidence-table"><thead><tr><th scope="col">Recorded by CO2CRC, or period of the report</th><th scope="col">Original title</th>'
        '<th scope="col">Related project or initiative</th><th scope="col">Country or region</th><th scope="col">Source</th></tr></thead><tbody>'
        + "".join(rows) + '</tbody></table><p class="empty" id="evidence-empty" hidden>No source record matches these filters.</p></div>'
        '<p class="source-note">“Outside the selected register” means CO2CRC has checked that the project is not in its register of selected projects. “No register link” means no match has been established. '
        '“General item” means the record concerns an industry, policy or region. None of these labels says anything about whether the report is accurate. '
        'A country filter also finds records that cover several countries. CO2CRC records the source of each item. This does not mean that every claim has been independently verified.</p>')


# ---------------------------------------------------------------- section 11

def section_methodology(c) -> str:
    s, g = c.london["summary"], c.gccsi
    funding, compared = c.funding, c.model["baseline_comparison"]

    def panel(title: str, text: str, anchor: str = "") -> str:
        named = f' id="{anchor}"' if anchor else ""
        return f"<details{named}><summary>{title}</summary>{text}</details>"

    definitions = '<dl class="defs">' + "".join(f'<dt id="def-{k}">{esc(t)}</dt><dd>{esc(d)}</dd>' for k, t, d in ed.GLOSSARY) + "</dl>"
    revisions = table(["Edition", "Figure", "Earlier editions", "Now", "Reason"],
                      [[f'<span id="rev-{esc(r["revision_id"])}">{long_date(r["edition_date"])}</span>', esc(r["subject"]), esc(r["previous"]), esc(r["revised"]),
                        esc(r["reason"]) + (f' <a href="{esc(r["source_url"])}" target="_blank" rel="noopener">Source</a>' if r["source_url"] else "")]
                       for r in c.revisions])
    whole = ed.citation(c.build_date)
    return (
        '<section class="method" id="methodology"><h2>11 · Definitions, data sources and methodology</h2>'
        '<p class="sectionlead">Open a heading to read more.</p>'
        + panel("Definitions and abbreviations", definitions, "definitions")
        + panel("International data sources and reporting periods",
                f'<p><b>{GCCSI_NAME}, {esc(g["dataset"])}.</b> Commercial facilities and capture capacity as of {month_year(g["data_asof"])}. The report lists every operating and under-construction facility. '
                'Figures it does not publish by country come from an earlier edition and are labelled with that year. '
                f'{source_link("Read the source", url=g["source_url"])}.</p>'
                f'<p><b>{IEA_NAME}, {esc(c.iea["dataset"])}.</b> {c.iea["summary"]["named_project_rows"]:,} entries, updated {long_date(c.iea["update_date"])}. {iea_through(c)}. '
                f'Licensed under {esc(c.iea["licence"])}. {source_link("Read the source", url=c.iea["product_url"])}.</p>'
                f'<p><b>{LONDON_NAME}, {esc(c.london["edition"])} edition.</b> Annual storage for {s["project_count"]} projects, {s["year_start"]}–{s["year_end"]}, compiled by Imperial College London. '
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
                f'<p>Storage totals come from the London Register. {s["latest_annual_projects_with_value"]} of its {s["project_count"]} projects have a figure for {s["year_end"]}. A missing annual figure is treated as unknown and not as zero.</p>')
        + panel("How government funding and investment are classified",
                f'<p>CO2CRC tracks {funding["programmes_tracked"]} government programmes, of which {funding["ccs_specific_programmes"]} are specific to CCS. Programme limits, awards, payments, private investment, project costs, supplier contracts, cancelled projects and withdrawn funding are recorded separately. '
                'Where payment information is unavailable, expenditure is recorded as unknown.</p>'
                '<p>A limit is added only when a government has published it, its CCS share is published, and it is not already part of another programme. Estimates, proposals and tax credits without a limit are listed and not added. '
                'A supplier contract is part of the cost of its parent project and is not added to it. A funding limit is not the same as money awarded, and an award is not the same as money paid. '
                'The <a href="#funding-programmes">programme table</a> gives the reason for each decision.</p>')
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
                'Amounts in other currencies are converted at fixed rates. Figures are rounded once, for display, with halves rounded up. Downloads keep the recorded precision. The number of source records reflects what was published and monitored and does not measure industry activity.</p>')
        + panel("Revisions and corrections", "<p>These entries explain changes to figures or statements in earlier editions. The archive links to them where a record has been superseded.</p>" + revisions, "revisions")
        + panel("How to cite this publication",
                f'<p>Cite the edition you used:</p><p class="citation">{esc(whole)}</p>'
                f'<div class="citebar"><button type="button" class="cite" data-cite="{esc(whole)}">Copy citation</button></div>'
                '<p>Main figures have two buttons. “Cite this dashboard” names this publication and the figure. “Cite the underlying evidence” lists every source used, for example:</p>'
                f'<p class="citation">{esc(ed.evidence_citation([src_gccsi(c)]))}</p>'
                '<p>Dated editions are archived by CO2CRC. Please credit the original publisher for statistics that come from another organisation.</p>', "how-to-cite")
        + "</section>")


PAGE_SCRIPT = """<script>
(function(){
  // A link to a definition or a note opens the panel that contains it.
  function reveal(){
    var id = decodeURIComponent((location.hash || '').slice(1));
    var el = id && document.getElementById(id), box = el && el.closest('details');
    if(box && !box.open){ box.open = true; el.scrollIntoView(); }
  }
  window.addEventListener('hashchange', reveal); reveal();
  document.addEventListener('click', function(e){
    var link = e.target.closest('a[href^="#"]');
    if(link && link.getAttribute('href') === location.hash) reveal();
    var b = e.target.closest('.cite'); if(!b) return;
    // The text is always shown and selected, so it can be copied by hand
    // when the browser gives an offline file no clipboard access.
    var bar = b.parentNode, box = bar.querySelector('.citebox');
    if(!box){
      box = document.createElement('textarea');
      box.className = 'citebox'; box.readOnly = true;
      box.setAttribute('aria-label', 'Citation text');
      bar.appendChild(box);
      var note = document.createElement('span');
      note.className = 'citemsg'; note.setAttribute('role', 'status');
      box.insertAdjacentElement('afterend', note);
    }
    box.value = b.getAttribute('data-cite');
    box.rows = Math.min(12, 2 + box.value.split('\\n').length * 2);
    var msg = box.nextElementSibling;
    box.focus(); box.select();
    function manual(){
      var ok = false;
      try { ok = document.execCommand('copy'); } catch(err) {}
      msg.textContent = ok ? 'Citation copied.' : 'Select the text above and copy it.';
    }
    if(navigator.clipboard && navigator.clipboard.writeText){
      navigator.clipboard.writeText(box.value).then(function(){ msg.textContent = 'Citation copied.'; }, manual);
    } else manual();
  });
})();
(function(){
  var filters=document.getElementById('evidence-filters'); if(!filters) return;
  var rows=[].slice.call(document.querySelectorAll('.evidence-row'));
  var count=document.getElementById('visible-count'), empty=document.getElementById('evidence-empty');
  var latest=rows.reduce(function(m,r){var d=r.dataset.date||'';return d>m?d:m;},'');
  function daysBetween(a,b){return Math.round((new Date(a+'T00:00:00Z')-new Date(b+'T00:00:00Z'))/86400000);}
  function apply(){
    var values={}; [].slice.call(filters.querySelectorAll('select,input')).forEach(function(s){values[s.name]=s.value;});
    var words=(values.q||'').toLowerCase().split(/\\s+/).filter(Boolean), shown=0;
    rows.forEach(function(r){
      var ok=true;
      if(values.time==='7 days') ok=daysBetween(latest,r.dataset.date)<=6;
      if(values.time==='30 days') ok=daysBetween(latest,r.dataset.date)<=29;
      if(values.region&&values.region!=='all'&&r.dataset.region!==values.region&&(r.dataset.countries||'').split('|').indexOf(values.region)<0) ok=false;
      ['lifecycle','sector','source'].forEach(function(k){if(values[k]&&values[k]!=='all'&&r.dataset[k]!==values[k]) ok=false;});
      if(values.component&&values.component!=='all'&&!(r.dataset.component||'').split('|').includes(values.component)) ok=false;
      if(ok&&words.length){ var text=r.textContent.toLowerCase(); ok=words.every(function(w){return text.indexOf(w)>=0;}); }
      r.hidden=!ok; if(ok) shown++;
    });
    if(count) count.textContent=shown.toLocaleString('en-AU');
    if(empty) empty.hidden=shown>0;
  }
  filters.addEventListener('change',apply); filters.addEventListener('input',apply); apply();

  var LABELS=__LABELS__;
  // Text that a spreadsheet could run as a formula is stored as plain text.
  function cell(v){
    v=String(v==null?'':v).replace(/\\s+/g,' ').trim();
    if(/^[=+\\-@]/.test(v)) v="'"+v;
    return '"'+v.replace(/"/g,'""')+'"';
  }
  function label(kind,v){ return (LABELS[kind]&&LABELS[kind][v])||v; }
  function save(lines,name){
    var url=URL.createObjectURL(new Blob(['\\ufeff'+lines.join('\\r\\n')],{type:'text/csv;charset=utf-8'}));
    var a=document.createElement('a'); a.href=url; a.download=name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function(){URL.revokeObjectURL(url);},1000);
  }
  function line(values){ return values.map(cell).join(','); }
  document.getElementById('evidence-export').addEventListener('click',function(){
    var lines=[line(['Recorded by CO2CRC','Period covered by the periodic report','Original publication date','Original title','Country or region','All countries covered','Related project or initiative','Register link','Development stage','Project progress','Part of the CCS chain',
      'Publisher','Source type','Source link','Periodic report and page','Reported amount (original currency)','Currency','Funding status','Reported capacity (million tonnes per year)','Correction reference','Attribution'])];
    rows.filter(function(r){return !r.hidden;}).forEach(function(r){
      var d=r.dataset;
      lines.push(line([d.recorded,d.period,d.published,r.querySelector('.source-title').textContent,label('region',d.region),(d.countries||'').split('|').join('; '),d.project,d.register,label('lifecycle',d.lifecycle),d.progress,
        d.component.split('|').map(function(v){return label('component',v);}).join('; '),d.publisher,d.kind,d.url,d.report,d.amount,d.currency,d.status,d.capacity,d.correction,'CO2CRC source library, __EDITION__ edition']));
    });
    save(lines,'co2crc-ccs-developments-__DATE__.csv');
  });
  var funding=document.getElementById('funding-export');
  if(funding) funding.addEventListener('click',function(){
    var data=JSON.parse(document.getElementById('funding-data').textContent);
    save(data.map(line),'co2crc-ccs-funding-__DATE__.csv');
  });
})();
</script>"""


def upgrade_body(legacy: str, fresh: list[dict], build_date: str, built: dict | None = None) -> str:
    c = load_context(fresh, build_date, built)
    labels = json.dumps({"region": ed.REGION, "lifecycle": ed.STAGE, "component": ed.VALUE_CHAIN}, ensure_ascii=False)
    return "".join([
        legacy[:legacy.index('<div class="wrap">')], CSS, '<div class="wrap">',
        header(c), indicators(c), assessment(c), section_about(c), section_changes(c), section_deployment(c), section_australia(c),
        section_funding(c), _extract_map(legacy, worldwide_card(c)), regional_table(c), section_policy(c),
        section_technology(c), section_media(c), section_archive(c), section_methodology(c),
        f'<p class="footer-note">Published by {ed.PUBLISHER}, {ed.PLACE}, {long_date(build_date)}. This page works offline. Source editions and reporting dates are shown beside each dataset. '
        'It supports analysis and discussion and is not audited financial reporting or investment advice.</p></div>',
        _scripts(legacy), PAGE_SCRIPT.replace("__LABELS__", labels).replace("__DATE__", esc(build_date)).replace("__EDITION__", long_date(build_date)),
    ])
