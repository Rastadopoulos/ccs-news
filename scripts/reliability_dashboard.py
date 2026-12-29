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

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dashboard" / "data"
SNAPSHOTS = ROOT / "dashboard" / "snapshots"

REQUIRED = (
    DATA / "entities" / "projects.csv",
    DATA / "entities" / "capacities.csv",
    DATA / "entities" / "event-crosswalk.csv",
    DATA / "model" / "summary.json",
    DATA / "model" / "regional-funding-by-category.csv",
    DATA / "baselines" / "iea" / "metadata.json",
    DATA / "baselines" / "gccsi" / "metadata.json",
    DATA / "baselines" / "gccsi" / "operating-projects.csv",
    DATA / "baselines" / "london-register" / "metadata.json",
    DATA / "baselines" / "comparison" / "metadata.json",
    *(DATA / "curation" / f"{name}.csv" for name in (
        "edition-briefs", "technology-briefs", "policy-milestones", "australia-policy",
        "facility-performance", "revisions", "stage-changes")),
)
IEA_NAME = "International Energy Agency"
GCCSI_NAME = "Global CCS Institute"
LONDON_NAME = "London Register of Subsurface CO₂ Storage"


def validate_current_baselines(model: dict) -> None:
    """Fail loudly when a required generated baseline regresses or goes stale."""
    problems = []
    if model.get("iea", {}).get("edition") != "2026" or model.get("iea", {}).get("update_date") != "2026-03-27":
        problems.append("IEA baseline is not the verified 2026-03-27 edition")
    # A floor, not a pin: a newer edition is welcome, an older one is a regression.
    gccsi = model.get("gccsi", {})
    if str(gccsi.get("edition", "")) < "2026" or str(gccsi.get("data_asof", "")) < "2026-07":
        problems.append("GCCSI global baseline is older than GSR 2026 / July 2026")
    london = model.get("london", {})
    if london.get("edition") != "2025" or london.get("summary", {}).get("year_end") != 2024:
        problems.append("London Register is not the 2025 edition with data through 2024")
    if problems:
        raise ValueError("; ".join(problems))


CSS = """<style>
body{background:#f3f6f5;color:#17302d}.wrap{max-width:1240px}.rheader{padding:8px 0 22px;border-bottom:3px solid #0b6b5b}.rheader h1{max-width:850px;font-size:clamp(30px,5vw,52px);line-height:1.02;letter-spacing:-.035em}.rdeck{font-size:17px;max-width:850px;color:#4c6661}.sectionnav{position:sticky;top:0;z-index:60;margin:0 -20px 20px;padding:9px 20px;display:flex;gap:8px;overflow-x:auto;background:rgba(243,246,245,.96);border-bottom:1px solid #cfdad7;backdrop-filter:blur(8px)}.sectionnav a{white-space:nowrap;text-decoration:none;color:#305d55;font-size:12px;font-weight:700;padding:5px 8px;border-radius:6px}.sectionnav a:hover,.sectionnav a:focus{background:#dfece8}.rkpis{display:grid;grid-template-columns:repeat(5,1fr);gap:12px;margin:20px 0 8px}.rkpi{display:flex;flex-direction:column;min-height:148px;padding:16px;background:#fff;border:1px solid #d7e1de;border-radius:12px;text-decoration:none;color:inherit}.rkpi:hover{border-color:#0b6b5b}.rkv{font-size:22px;line-height:1.15;font-weight:760;color:#0b6b5b}.rkl{font-size:14px;font-weight:700;margin-top:4px}.rkb{font-size:11px;color:#60736f;margin-top:auto;padding-top:10px}.sectionlead{max-width:850px;color:#5b706b}.callout{background:#e7f2ef;border-left:4px solid #0b6b5b;border-radius:0 9px 9px 0;padding:13px 16px}.callout.bad{background:#fff1ee;border-color:#b23b35}.metricgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}.metric{background:#fff;border:1px solid #d7e1de;border-radius:10px;padding:14px}.metric strong{font-size:23px;color:#0b6b5b;display:block}.metric small{display:block;color:#60736f;margin-top:7px}.basis-tag{display:inline-block;border-radius:5px;padding:2px 6px;font-size:10px;font-weight:800;letter-spacing:.04em;text-transform:uppercase;background:#e2eeeb;color:#275c52}.basis-tag.derived{background:#fff2d9;color:#7b5716}.baselinegrid{display:grid;grid-template-columns:1fr 1fr;gap:12px}.baseline{background:#fff;border:1px solid #d7e1de;border-radius:10px;padding:16px}.baseline h3{text-transform:none;letter-spacing:0;color:#17302d;font-size:16px}.compare-note{font-size:12px;color:#60736f;border-top:1px solid #e1e8e6;margin-top:12px;padding-top:10px}.rtbl{width:100%;border-collapse:collapse;font-size:13px}.rtbl th,.rtbl td{text-align:left;padding:8px 9px;border-bottom:1px solid #e1e8e6;vertical-align:top}.rtbl th{color:#4e6661;font-size:11px;text-transform:uppercase;letter-spacing:.04em}.rtbl .num{text-align:right;font-variant-numeric:tabular-nums}.lowconf{background:#fff8ea}.filters{display:flex;gap:9px;flex-wrap:wrap;align-items:end;padding:12px;background:#e7efed;border-radius:9px;margin:12px 0}.filters label{font-size:11px;font-weight:700;color:#4e6661}.filters select{display:block;margin-top:3px;padding:7px 8px;border:1px solid #bfcfcb;background:white;border-radius:6px;max-width:170px}.archive-status{margin-left:auto;font-size:12px;color:#4e6661}.archive-wrap{max-height:620px;overflow:auto;border:1px solid #d7e1de;background:#fff;border-radius:9px}.evidence-row[hidden]{display:none}.signal-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.signal{background:#fff;border:1px solid #d7e1de;border-radius:9px;padding:13px}.signal a{font-weight:700;color:#155f52}.signal p{font-size:12px;color:#586d68}.method details,.method>details{background:#fff;border:1px solid #d7e1de;border-radius:9px;padding:11px 14px;margin:8px 0}.method summary{font-weight:750;cursor:pointer}.source-note{font-size:11px;color:#60736f}.correction{border-left:3px solid #c79024}.mapcard{border-color:#cbdad6}.pill.active{background:#0b6b5b}.derived-note{color:#7b5716;background:#fff8ea;padding:8px;border-radius:6px}.footer-note{margin-top:30px;font-size:12px;color:#60736f}.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
.rsub{font-size:20px;color:#2c4d47;margin:6px 0 4px}.rpub{font-size:14px;font-weight:700;color:#0b6b5b;margin:0 0 12px}.rlinks{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:13px;margin:10px 0 0}.rlinks a,.wrap p a,.rtbl a,.cards a,.rkpi a{color:#155f52}.covernote{font-size:13px;color:#4c6661;max-width:850px;margin:12px 0 0;padding-left:11px;border-left:3px solid #9dbbb4}.covernote.gap{border-left-color:#c79024}
.rkd{font-size:12.5px;color:#3f5752;margin:7px 0 0}.rkpi .rkb{line-height:1.45}.cite{align-self:flex-start;border:1px solid #bfcfcb;background:#fff;color:#305d55;border-radius:6px;font:inherit;font-size:11px;font-weight:700;padding:3px 8px;margin-top:9px;cursor:pointer}.cite:hover{border-color:#0b6b5b}.citebox{display:block;width:100%;margin-top:7px;padding:7px;border:1px solid #bfcfcb;border-radius:6px;font:12px/1.45 inherit;color:#17302d;background:#fbfdfc;resize:vertical}.citemsg{display:block;font-size:11px;color:#4c6661;margin-top:4px}
.cards{display:grid;grid-template-columns:repeat(2,1fr);gap:12px}.devcard{background:#fff;border:1px solid #d7e1de;border-radius:10px;padding:16px;display:flex;flex-direction:column}.devcard h3{text-transform:none;letter-spacing:0;color:#17302d;font-size:16px;line-height:1.3;margin:0 0 8px}.devcard p{margin:0 0 9px;font-size:13.5px}.devcard .lbl{display:block;font-size:11px;font-weight:750;color:#0b6b5b}.devcard .src{margin:auto 0 0;padding-top:8px;border-top:1px solid #e1e8e6;font-size:12px;color:#4c6661}.also{margin:8px 0 0;padding-left:19px;font-size:13.5px}.also li{margin:0 0 6px}
.wrap h3.q{text-transform:none;letter-spacing:0;color:#17302d;font-size:17px;margin:26px 0 8px}.chain{display:grid;grid-template-columns:repeat(4,1fr);gap:22px;margin:12px 0;padding:0;list-style:none}.chain li{position:relative;background:#fff;border:1px solid #d7e1de;border-top:3px solid #0b6b5b;border-radius:8px;padding:11px 12px;font-size:12.5px;color:#4c6661}.chain b{display:block;color:#17302d;font-size:14px;margin-bottom:3px}.chain li:not(:last-child):after{content:"→";position:absolute;right:-18px;top:38%;color:#0b6b5b;font-weight:700}
.tablewrap{overflow-x:auto;background:#fff;border:1px solid #d7e1de;border-radius:10px;padding:4px 12px;margin:10px 0}.rtbl caption{text-align:left;font-weight:700;font-size:13px;padding:9px 0 5px;color:#17302d}.rtbl tfoot th,.rtbl tfoot td{border-top:2px solid #cfdad7;font-weight:700}.rtbl thead th,.pillgrouphd{text-transform:none;letter-spacing:0;font-size:12px}.term{text-decoration:underline dotted;text-underline-offset:3px;color:inherit!important}.export{border:1px solid #0b6b5b;background:#0b6b5b;color:#fff;border-radius:6px;font:inherit;font-size:12px;font-weight:700;padding:7px 11px;cursor:pointer}.filters input[type=search]{display:block;margin-top:3px;padding:7px 8px;border:1px solid #bfcfcb;border-radius:6px;font:inherit;font-weight:400;width:190px}.empty{padding:16px;color:#4c6661}.defs dt{font-weight:700;margin-top:9px}.defs dd{margin:1px 0 0;color:#4c6661}.defs dt:target,.defs dt:target+dd{background:#fff2d9}h2,.defs dt,details{scroll-margin-top:52px}
@media(max-width:860px){.cards{grid-template-columns:1fr}.chain{grid-template-columns:1fr 1fr}.chain li:after{display:none}}
@media(max-width:500px){.chain{grid-template-columns:1fr}.rsub{font-size:17px}}
@media(max-width:1080px){.rkpis{grid-template-columns:repeat(3,1fr)}}
@media(max-width:950px){.metricgrid{grid-template-columns:repeat(2,1fr)}.signal-grid{grid-template-columns:1fr 1fr}}
@media(max-width:720px){#australia~.tablewrap .rtbl:has(th:nth-child(10)){min-width:1000px}.rkpis{grid-template-columns:1fr 1fr}.baselinegrid{grid-template-columns:1fr}.sectionnav{top:0}.rtbl{font-size:12px}.rtbl th,.rtbl td{padding:7px 6px}}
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
          caption: str = "", numeric: tuple[int, ...] = ()) -> str:
    """A labelled table. Cells are HTML; `numeric` columns are right-aligned."""
    def cell(tag: str, i: int, value: str, scope: str = "") -> str:
        align = ' class="num"' if i in numeric else ""
        return f"<{tag}{scope}{align}>{value}</{tag}>"
    out = ['<div class="tablewrap"><table class="rtbl">']
    if caption:
        out.append(f"<caption>{caption}</caption>")
    out.append("<thead><tr>" + "".join(cell("th", i, h, ' scope="col"') for i, h in enumerate(head)) + "</tr></thead><tbody>")
    out += ["<tr>" + "".join(cell("td", i, v) for i, v in enumerate(row)) + "</tr>" for row in rows]
    out.append("</tbody>")
    if foot:
        out.append("<tfoot><tr>" + "".join(cell("th" if i == 0 else "td", i, v) for i, v in enumerate(foot)) + "</tr></tfoot>")
    return "".join(out) + "</table></div>"


def capacity(value: object) -> str:
    """Register capacity at its recorded precision: '1.685 Mt/year'."""
    number = as_number(value)
    if number is None:
        return "Data unavailable"
    return f"{number:,.4f}".rstrip("0").rstrip(".") + " Mt/year"


def names(rows: list[dict]) -> str:
    return ", ".join(f'<a href="{esc(r["url"])}" target="_blank" rel="noopener">{esc(r["name"])}</a>'
                     if r["url"] else esc(r["name"]) for r in rows)


def load_context(fresh: list[dict], build_date: str) -> SimpleNamespace:
    missing = [str(path.relative_to(ROOT)) for path in REQUIRED if not path.exists()]
    if missing:
        raise FileNotFoundError("required current dashboard inputs missing: " + ", ".join(missing))
    model = json.loads((DATA / "model" / "summary.json").read_text(encoding="utf-8"))
    validate_current_baselines(model)

    def curated(name: str) -> list[dict]:
        return read_csv(DATA / "curation" / f"{name}.csv")

    projects = {r["project_id"]: r for r in read_csv(DATA / "entities" / "projects.csv")}
    first = min((r["briefing_date"] for r in fresh if r.get("briefing_date")), default=build_date)
    # Report batches carry ids such as 2026-Q2#14; monitoring records carry a full date.
    monitored = [r["briefing_date"] for r in fresh if re.match(r"\d{4}-\d{2}-\d{2}#", r.get("id") or "")]
    return SimpleNamespace(
        fresh=fresh, build_date=build_date, model=model, projects=projects,
        capacities=read_csv(DATA / "entities" / "capacities.csv"),
        crosswalk={r["event_id"]: r for r in read_csv(DATA / "entities" / "event-crosswalk.csv")},
        commitments=[r for r in read_csv(DATA / "model" / "funding-commitments.csv") if not r["duplicate_of"]],
        regional=read_csv(DATA / "model" / "regional-reconciliation.csv"),
        regional_money=read_csv(DATA / "model" / "regional-funding-by-category.csv"),
        iea_rows=read_csv(DATA / "baselines" / "iea" / "projects.csv"),
        gccsi_operating=read_csv(DATA / "baselines" / "gccsi" / "operating-projects.csv"),
        london_annual=read_csv(DATA / "baselines" / "london-register" / "annual-storage.csv"),
        locations=curated("project-locations"), briefs=curated("edition-briefs"),
        technology=curated("technology-briefs"), milestones=curated("policy-milestones"),
        au_policy=curated("australia-policy"), revisions=curated("revisions"),
        stage_rows=curated("stage-changes"),
        stage_changes={r["event_id"]: r for r in curated("stage-changes")
                       if r["proposal"] == "include" and r["review_status"] == "reviewed" and r["new_stage"]},
        period=ed.comparison_period(ed.published_editions(SNAPSHOTS), build_date, first),
        news_period=month_range(monitored),
        latest_record=max((r["briefing_date"] for r in fresh if r.get("briefing_date")), default=""),
        coverage=model["coverage"], gccsi=model["gccsi"], iea=model["iea"], london=model["london"],
        funding=model["funding"], counts=model["source_counts"],
    )


def cite_button(c: SimpleNamespace, item: str, basis: str, url: str) -> str:
    text = ed.citation(c.build_date, item, basis, url)
    return f'<button type="button" class="cite" data-cite="{esc(text)}">Copy citation</button>'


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
        f'<p class="covernote{gap}"><b>Coverage.</b> {esc(coverage_note(c.coverage))}</p></header>'
        '<nav class="sectionnav" aria-label="Sections">'
        + "".join(f'<a href="#{anchor}">{i} {label}</a>' for i, (anchor, label) in enumerate((
            ("freshness", "About"), ("changed", "Key developments"), ("deployment", "Deployment and storage"),
            ("australia", "Australia"), ("funding", "Funding and investment"), ("map", "World map"),
            ("policy", "Policy"), ("technology", "Technology"), ("social", "Media and community"),
            ("evidence", "Source library"), ("methodology", "Methodology")), 1)) + "</nav>")


def indicators(c) -> str:
    g, s = c.gccsi["global"], c.london["summary"]
    asof = month_year(c.gccsi["data_asof"])
    gccsi_src = source_link(GCCSI_NAME, url=c.gccsi["source_url"]) + f', {esc(c.gccsi["dataset"])}, data to {asof}'
    scopes = c.funding["programmes_by_scope"]

    def card(value: str, label: str, text: str, source: str, item: str, basis: str, url: str) -> str:
        return (f'<article class="rkpi"><span class="rkv">{esc(value)}</span><span class="rkl">{esc(label)}</span>'
                f'<p class="rkd">{text}</p><span class="rkb">Source: {source}</span>{cite_button(c, item, basis, url)}</article>')

    return (
        '<section class="rkpis" aria-label="Headline indicators">'
        + card(f'{g["operating_facilities"]:,}', "Operating CCS facilities worldwide",
               f'The {GCCSI_NAME} classified {g["operating_facilities"]:,} commercial CCS facilities as operating in {asof}. '
               'These include capture, transport and storage infrastructure.', gccsi_src,
               "Operating CCS facilities worldwide", basis_gccsi(c), c.gccsi["source_url"])
        + card(tonnes(g["operating_capacity_mtpa"], True), "Global operating CO₂ capture capacity",
               f'The combined design capacity of operating capture facilities worldwide, as reported in {asof}. '
               'Actual annual capture may be lower.', gccsi_src,
               "Global operating CO₂ capture capacity", basis_gccsi(c), c.gccsi["source_url"])
        + card(tonnes(g["construction_capacity_mtpa"], True), "Additional capture capacity under construction",
               f'The {GCCSI_NAME} identified {g["construction_facilities"]:,} CCS facilities under construction in {asof}, with '
               f'combined capture capacity of {tonnes(g["construction_capacity_mtpa"], True)}. Some are transport or storage sites '
               'with no capture capacity.', gccsi_src,
               "CO₂ capture capacity under construction", basis_gccsi(c), c.gccsi["source_url"])
        + card(tonnes(s["cumulative_all_storage_mt"]), f'CO₂ stored underground since {s["year_start"]}',
               f'Cumulative storage recorded across {s["project_count"]} projects in the London Register through {s["year_end"]}, '
               'including storage associated with enhanced oil recovery.',
               source_link("London Register", url=c.london["source_url"]) + f', {c.london["edition"]} edition, data to {s["year_end"]}',
               "Cumulative CO₂ stored underground", basis_london(c), "https://doi.org/" + c.london["doi"])
        + card(money(c.funding["ccs_specific_reported_programme_total_aud"]), "Government funding programmes dedicated to CCS",
               f'Combined published funding limits over the lifetime of {scopes["ccs-specific"]} CCS-specific programmes tracked by '
               f'CO2CRC. The amounts can extend over many years and may depend on future conditions.',
               f'<a href="#funding">CO2CRC compilation</a> of government sources, {long_date(c.build_date)}. Converted to Australian dollars at '
               f'rates of {long_date(c.model["fx_asof"])}',
               "Government funding programmes dedicated to CCS", "published government programme limits compiled by CO2CRC", "")
        + '</section><p class="source-note">One megatonne (Mt) is one million tonnes. Annual capacity describes how much CO₂ a '
        'facility is designed to process in a year. Cumulative storage describes the total quantity recorded over multiple years.</p>')


# -------------------------------------------------------------- sections 1, 2

def section_about(c) -> str:
    monitored, reports = c.counts.get("daily_news", 0), c.counts.get("periodic_report", 0)
    out = ['<h2 id="freshness">1 · About this edition and its coverage</h2>',
           f'<p><b>Last updated {long_date(c.build_date)}.</b> This edition includes developments recorded up to '
           f'{long_date(c.latest_record) if c.latest_record else "an unconfirmed date"}. {esc(coverage_note(c.coverage))}</p>',
           f'<p>CO2CRC recorded {monitored:,} developments through regular monitoring ({c.news_period}) and a further {reports:,} '
           'records from periodic industry reports. International deployment and storage statistics are updated separately as '
           'new authoritative datasets become available.</p>']
    s = c.london["summary"]
    out.append(table(
        ["Dataset", "Used for", "Period covered", "Edition or update"],
        [[source_link(f'{GCCSI_NAME}, {c.gccsi["dataset"]}', url=c.gccsi["source_url"]), "Facilities and capture capacity",
          f'As of {month_year(c.gccsi["data_asof"])}', f'{esc(c.gccsi["edition"])} edition'],
         [source_link(f'{IEA_NAME}, CCUS Projects Database', url=c.iea["product_url"]), "Facilities and capture capacity",
          iea_through(c), f'Updated {long_date(c.iea["update_date"])}'],
         [source_link(LONDON_NAME, url=c.london["source_url"]), "CO₂ stored underground",
          f'{s["year_start"]}–{s["year_end"]}', f'{esc(c.london["edition"])} edition'],
         ["CO2CRC monitoring and reviewed records", "Developments, funding, policy and technology",
          esc(c.news_period), long_date(c.build_date)]],
        caption="The reporting date of each dataset differs from the publication date of this edition"))
    return "".join(out)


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


def development_card(item: dict) -> str:
    own = item["origin"] == "record"
    title = f'<span class="source-title">{esc(item["headline"])}</span>' if own else esc(item["headline"])
    summary = f'<span class="source-title">{esc(item["summary"])}</span>' if own else esc(item["summary"])
    why = (f'<p><span class="lbl">Why it matters (CO2CRC analysis)</span>{esc(item["why_it_matters"])}</p>'
           if item["why_it_matters"] else "")
    return (f'<article class="devcard"><h3>{title}</h3><p>{summary}</p>{why}<p class="src">Source: '
            f'{source_link(item["source_name"], item["source_type"], item["source_date"], item["source_url"])}</p></article>')


def also_recorded(items: list[dict], limit: int = 8) -> str:
    rows = []
    for item in items[:limit]:
        text = f'<span class="source-title">{esc(item["headline"])}</span>'
        if item["source_url"]:
            text = f'<a href="{esc(item["source_url"])}" target="_blank" rel="noopener">{text}</a>'
        rows.append(f'<li>{text} ({esc(item["source_name"] or "source not named")}, {esc(ed.source_date(item["source_date"]))})</li>')
    return f'<ul class="also">{"".join(rows)}</ul>'


def section_changes(c) -> str:
    auto = deployment_card(c)
    cards, others = ed.select_developments(c.fresh, c.period, c.briefs, c.stage_rows, limit=5 if auto else 6)
    cards = ([auto] if auto else []) + cards
    for note in ed.review_warnings(c.build_date, c.briefs, c.technology, c.milestones, c.period,
                                   sum(i["origin"] == "record" for i in cards)):
        print(f"  ! editorial review: {note}", file=sys.stderr)
    out = ['<h2 id="changed">2 · Key developments since the last edition</h2>',
           f'<p class="sectionlead">{esc(ed.period_sentence(c.period))}</p>']
    if cards:
        out.append('<div class="cards">' + "".join(development_card(i) for i in cards) + "</div>")
    else:
        out.append("<p>No material developments meeting the selection criteria were identified in the sources monitored during this period.</p>")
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
        cite_button(c, "Operating CCS facilities and capture capacity", basis_gccsi(c) + "; " + basis_iea(c), c.gccsi["source_url"]),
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
        return [str(len(rows)), capacity(sum(r["value"] for r in rows))] if rows else ["None", "–"]

    stages = [s for s in ed.STAGE if s in capture or s in inject]
    unknown = sorted((set(capture) | set(inject)) - set(ed.STAGE))
    if unknown:
        raise ValueError(f"development stages without a reader label: {unknown}")
    rows = [[esc(ed.STAGE[s]), *pair(capture[s]), *pair(inject[s]), names(capture[s] + inject[s])] for s in stages]
    n = len(c.projects)
    operating = sum(r["value"] for r in capture["operating"])
    text = (
        '<h3 class="q">Development stages of selected CCS projects monitored by CO2CRC</h3>'
        '<p>CO2CRC maintains a separate register of selected projects, infrastructure developments and policy initiatives for detailed '
        f'monitoring. It currently contains {n} entries. The table covers those with published capacity. The register covers only part of '
        'the global industry and is not a statistically representative sample.</p>'
        f'<p>The selected operating capture projects have a combined design capacity of {tonnes(operating, True)}. The {GCCSI_NAME} reports '
        f'{tonnes(c.gccsi["global"]["operating_capacity_mtpa"], True)} across operating facilities worldwide. The two figures describe different project populations.</p>'
        + table(["Development stage", "Capture facilities", "Annual capture capacity", "Storage sites", "Annual injection capacity", "Projects"],
                rows, caption="Selected projects only: design capacity by development stage. This is not a worldwide total.", numeric=(1, 2, 3, 4)))
    text += ('<p class="source-note">Permitting and engineering stages can overlap, so the order does not describe a fixed sequence. '
             'Capture and injection capacities are separate measures and are not added together. Linked names lead to the capacity source.')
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
             mt(cls[k]["cumulative_mt"], 2), percent(cls[k]["cumulative_mt"], total),
             f'{mt(cls[k]["latest_annual_mt"], 2)} from {cls[k]["latest_annual_projects_with_value"]}'] for k in order]
    have, zero = s["latest_annual_projects_with_value"], s["latest_annual_projects_recorded_zero"]
    return (
        '<h3 class="q">How much CO₂ has been stored underground?</h3>'
        f'<p>The {esc(c.london["edition"])} edition of the {source_link(LONDON_NAME, url=c.london["source_url"])} records a cumulative '
        f'{tonnes(total)} of CO₂ stored across {s["project_count"]} projects between {s["year_start"]} and {end}. Approximately '
        f'{percent(cls["eor"]["cumulative_mt"], total, 0)} of this volume is associated with {term("eor", "enhanced oil recovery")}, where CO₂ is injected into '
        f'oil reservoirs to increase production. Dedicated geological storage accounts for approximately {percent(cls["dedicated"]["cumulative_mt"], total, 0)}.</p>'
        + table(["Storage category", "Projects", f'Cumulative storage, {s["year_start"]}–{end}', "Share", f"Recorded for {end}, and number of projects"],
                rows, ["Total", str(s["project_count"]), mt(total, 2), "100%", f'{mt(s["latest_annual_all_storage_mt"], 2)} from {have}'],
                caption="CO₂ stored underground, by category", numeric=(1, 2, 3, 4))
        + cite_button(c, "CO₂ stored underground, by category", basis_london(c), "https://doi.org/" + c.london["doi"])
        + f'<p>For {end}, the register contains annual storage figures for {have} projects, totalling {tonnes(s["latest_annual_all_storage_mt"])}. '
        f'The other {s["latest_annual_projects_missing"]} have no figure for that year. They may have closed, may have started later or may not have published a figure. '
        + (f'{count_word(zero).capitalize()} {plural(zero, "project")} recorded zero. ' if zero else "")
        + 'Some historical values are averages derived from cumulative disclosures and are not direct annual measurements.</p>'
        '<p class="source-note">The register identifies enhanced oil recovery projects. CO2CRC derived the other two categories from each project\'s storage type, '
        'so individual classifications carry some uncertainty. Tonnes captured, injected, retained underground and avoided as net emissions are different measures.</p>')


# ----------------------------------------------------------------- section 4

def australian_facilities(c) -> list[dict]:
    """Operating facilities joined on the distinctive word in their name, within Australia only."""
    register = {r["project_id"]: r for r in c.projects.values() if r["primary_country"] == "Australia" and r["lifecycle_stage"] == "operating"}
    inject = {r["project_id"]: r for r in c.capacities if r["capacity_basis"] == "storage_injection_capacity"}
    performance = c.model["australia"]["facility_performance"]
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
            "annual": next((r for r in performance if r["project_id"] == pid and r["measure"] == "annual_injection"), None),
            "london": max(annual, key=lambda r: r["year"], default=None),
            "total": next((r for r in performance if r["project_id"] == pid and r["measure"] == "cumulative_injection"), None),
        })
    return out


def reported_quantity(row: dict) -> str:
    unit = row["unit"].replace("CO2e", "CO₂e").replace("CO2", "CO₂")
    return f'{esc((row["qualifier"] + " ").capitalize() if row["qualifier"] else "")}{esc(row["value"])} {esc(unit)}'


def section_australia(c) -> str:
    au, g = c.gccsi["australia_operating"], c.gccsi["global"]
    asof = month_year(c.gccsi["data_asof"])
    rows, sites = [], australian_facilities(c)
    for f in sites:
        sources = [source_link(GCCSI_NAME + " (capture capacity)", url=c.gccsi["source_url"])]
        if f["annual"]:
            annual, when = reported_quantity(f["annual"]), esc(f["annual"]["period_label"])
            sources.append(source_link(f["annual"]["source_name"] + " (annual figure)", url=f["annual"]["source_url"]))
        elif f["london"]:
            annual, when = f'{float(f["london"]["actual_stored_mt"]):.2f} Mt CO₂', esc(f["london"]["year"])
            sources.append(source_link("London Register (annual figure)", url=c.london["source_url"]))
        else:
            annual, when = "A comparable annual injection figure is unavailable in the current dataset", "–"
        total = "Data unavailable"
        if f["total"]:
            total = f'{reported_quantity(f["total"])}, {esc(f["total"]["period_label"])}'
            sources.append(source_link(f["total"]["source_name"] + " (cumulative figure)", url=f["total"]["source_url"]))
        inject = f["inject"]
        design = "Data unavailable"
        if inject:
            design = mt(inject["nameplate_mtpa"], 1, True)
            if "CO2e" in inject["capacity_status"]:
                design = f'Up to {as_number(inject["nameplate_mtpa"]):.1f} Mt CO₂e/year, depending on CO₂e availability'
        rows.append([f'<b>{esc(f["name"])}</b>', esc(f["operator"]), esc(f["place"]), esc(f["since"]),
                     mt(f["capture"], 1, True), design, annual, when, total, "; ".join(dict.fromkeys(sources))])
    where = ed.join_list([f'{f["name"].replace(" CCS", "")} in {f["place"]}' for f in sites])
    # Say that annual figures cannot be combined only while that is true of the data.
    basis = {(f["annual"]["unit"], f["annual"]["period_label"]) if f["annual"] else
             ("Mt CO2", f["london"]["year"]) if f["london"] else None for f in sites}
    if None in basis:
        caveat = ("Comparable annual injection data for every facility are unavailable in the current dataset. Australia's combined annual "
                  "storage performance cannot therefore be calculated from these figures.")
    elif len(basis) > 1:
        caveat = ("The latest annual figures cover different periods or use different units, so Australia's combined annual storage "
                  f'performance cannot be calculated from them. {term("co2e", "CO₂e")} and {term("co2", "CO₂")} are not interchangeable.')
    else:
        caveat = "The latest annual figures cover the same period and use the same unit."
    gorgon = next((r for r in c.iea_rows if r["project_name"] == "Gorgon CCS"), None)
    out = [
        '<h2 id="australia">4 · Australia\'s position in global CCS deployment</h2>',
        f'<p>Australia operates {count_word(au["facilities"])} commercial CCS {plural(au["facilities"], "facility", "facilities")}, {esc(where)}. Together, they account for '
        f'approximately {tonnes(au["capture_capacity_mtpa"])} of annual design capture capacity. This is about '
        f'{percent(au["capture_capacity_mtpa"], g["operating_capacity_mtpa"])} of the global operating capture capacity reported by the {GCCSI_NAME} in {asof}.</p>',
        table(["Facility", "Operator", "State or territory", "Operating since", "Design capture capacity", "Design injection capacity",
               "Latest reported annual injection", "Reporting period", "Cumulative injection", "Sources"], rows,
              caption="Operating commercial CCS facilities in Australia"),
        cite_button(c, "Operating commercial CCS facilities in Australia", basis_gccsi(c) + ", and operator disclosures", c.gccsi["source_url"]),
        '<p>Capture and injection capacity are shown separately because they measure different stages, even where the values are the same. '
        f'The facilities have a combined design injection capacity of approximately {tonnes(c.model["australia"]["operating_storage_injection_nameplate_mtpa"], True)}. '
        f'{caveat}</p>',
    ]
    if gorgon and as_number(gorgon["capacity_mtpa"]) and as_number(gorgon["capacity_mtpa"]) != as_number(gorgon["announced_capacity_mtpa"]):
        out.append(f'<p class="source-note">Sources differ on Gorgon. The IEA database lists an announced capture capacity of {gorgon["announced_capacity_mtpa"]} Mt/year and its own '
                   f'estimate of {gorgon["capacity_mtpa"]} Mt/year. The percentage above uses {GCCSI_NAME} figures throughout.</p>')
    briefs = [b for b in ed.valid_briefs(c.briefs, c.build_date) if b["placement"] in ("australia", "both")
              and ed.recorded_in_period(b, c.fresh, c.period)]
    briefs.sort(key=lambda b: int(b["priority"]) if b["placement"] == "australia" else 2)
    out.append('<h3 class="q">Recent Australian developments</h3>')
    if briefs:
        rows = [[f'<b>{esc(b["headline"])}</b><br>{esc(b["summary"])}<br><span class="source-note">CO2CRC analysis: {esc(b["why_it_matters"])}</span>',
                 (f'{esc(b["previous_status"])} → {esc(b["current_status"])}' if b["previous_status"] else esc(b["current_status"])),
                 source_link(b["source_name"], b["source_type"], b["source_date"], b["source_url"])] for b in briefs]
        out.append(table(["Development", "Status", "Source"], rows))
    else:
        recent = [r for r in c.fresh if ed.in_period(r, c.period) and "Australia" in (r.get("countries") or [])
                  and r.get("section") in ("projects", "policy", "markets")]
        recent.sort(key=lambda r: (r.get("co2crc_relevance") == "high", r["briefing_date"], r["id"]), reverse=True)
        out.append(also_recorded([record_item(r) for r in recent]) if recent else
                   "<p>No relevant Australian developments were identified in the sources monitored during this period.</p>")
    out.append('<h3 class="q">How Australian policy affects CCS</h3>')
    out.append(table(["Topic", "Current arrangement", "Source"],
                     [[f'<b>{esc(r["topic"])}</b>', esc(r["text"]), source_link(r["source_name"], "", r["source_date"], r["source_url"])
                       + f'<br><span class="source-note">Reviewed {long_date(r["reviewed"])}</span>'] for r in c.au_policy]))
    return "".join(out)


def record_item(r: dict) -> dict:
    return {"headline": r.get("headline") or "", "source_name": r.get("source") or "", "source_url": r.get("url") or "",
            "source_date": r.get("pub_date") or r["briefing_date"]}


# ----------------------------------------------------------------- section 5

def section_funding(c) -> str:
    f = c.funding
    scopes, n = f["programmes_by_scope"], f["programmes_tracked"]
    reporting = f["published_awards_reporting_programmes"]
    no_total = f["programmes_without_published_total"]
    sums: dict[str, list] = defaultdict(lambda: [0, 0.0])
    for r in c.commitments:
        value = as_number(r["reported_value_aud"])
        if value is not None:
            sums[r["category"]][0] += 1
            sums[r["category"]][1] += value
    limits = (f' It leaves out {ed.join_list(["the " + p["programme"] + " (" + p["geography"] + ")" for p in no_total])}, which {plural(len(no_total), "has", "have")} no published overall limit.'
              if no_total else "")
    out = [
        '<h2 id="funding">5 · Government funding and commercial investment</h2>',
        '<p class="sectionlead">Government funding programmes often extend over many years. Published limits may depend on project completion, '
        'operating performance or verified emissions reductions. Contracted amounts may be paid in instalments.</p>',
        table(["Funding measure", "Reported amount", "Explanation"], [
            ["<b>How much government support has been announced?</b><br>Programmes dedicated to CCS", money(f["ccs_specific_reported_programme_total_aud"]),
             f'Maximum published support over the lifetime of the {scopes["ccs-specific"]} CCS-specific programmes tracked, including European Union programmes. It is not annual spending.{esc(limits)}'],
            ["Broader programmes open to CCS", money(f["ccs_eligible_reported_programme_total_aud"]),
             f'{count_word(scopes["ccs-eligible"]).capitalize()} programmes open to several technologies. The CCS share is unknown, so this is not added to the figure above.'],
            ["<b>How much has been awarded or contracted?</b><br>Publicly disclosed CCS awards", f'At least {money(f["published_awards_lower_bound_aud"])}',
             f'Award information is available for {count_word(reporting)} of the {n} programmes tracked. The total is therefore a lower bound.'],
            ["<b>How much has actually been paid?</b><br>Actual government expenditure", "Incomplete data",
             "Comparable payment information is unavailable across all programmes. Where it is missing, expenditure is recorded as unknown."]],
            caption="Government support for CCS", numeric=(1,)),
        cite_button(c, "Government funding for CCS", "published government sources compiled by CO2CRC", ""),
        '<h3 class="q">What commercial investment has been reported?</h3>',
        f'<p>The amounts below come from individual announcements recorded in {esc(c.news_period)} and from periodic industry reports. They describe different things, may overlap and should not be added together.</p>']
    rows = []
    for key, (label, text) in ed.FUNDING_CATEGORY.items():
        count, value = sums[key]
        rows.append([label, str(count), money(value) if count else "No amount recorded", esc(text)])
    out.append(table(["Type of announcement", "Announcements", "Amounts reported", "What it means"], rows,
                     caption="Amounts reported in individual announcements", numeric=(1, 2)))
    largest = sorted((r for r in c.commitments if r["category"] == "project_capex"), key=lambda r: -(as_number(r["reported_value_aud"]) or 0))[:4]
    share = "Not separately identified. The cost covers a larger development"
    out.append('<details><summary>Largest estimated project costs</summary>' + table(
        ["Announcement", "Amount", "Status", "Cost attributable to CCS"],
        [[f'<span class="source-title">{esc(r["headline"])}</span>' + (f'<br><a href="{esc(r["source_url"])}" target="_blank" rel="noopener">Read original source</a>' if r["source_url"] else ""),
          money(r["reported_value_aud"]), esc(r["commitment_status"].capitalize()),
          share if r["ccs_specific_share_known"].startswith("no ") else "Not stated in the record"] for r in largest], numeric=(1,))
        + "<p>The approximately US$7 billion Tangguh development in Indonesia includes gas production and carbon capture infrastructure. The available information does not identify the cost of CCS alone.</p></details>")
    out.append(scenario(c, sums))
    out.append(f'<p class="source-note">Amounts are converted to Australian dollars at exchange rates of {long_date(c.model["fx_asof"])}, so later currency movements do not change the comparison.</p>')
    return "".join(out)


def scenario(c, sums) -> str:
    weights = c.model["status_weight_assumptions"]
    groups: dict[float, list[str]] = defaultdict(list)
    for status, weight in weights.items():
        groups[weight].append(ed.STATUS_WEIGHT_LABEL.get(status, status).replace(" amounts", "").replace("Amounts outside the scenario", "Inapplicable"))
    items = "".join(f"<li>{esc(ed.join_list([s if i == 0 else s.lower() for i, s in enumerate(labels)], 'or'))} amounts: {weight:.0%}</li>"
                    for weight, labels in sorted(groups.items()) if weight)
    zero = ed.join_list([s if i == 0 else s.lower() for i, s in enumerate(groups.get(0.0, []))], "or")
    unweighted = "; ".join(f"{ed.STATUS_WEIGHT_LABEL.get(k, k).lower()}: {money(v)}" for k, v in c.model["funding_event_unweighted_by_stage_aud"].items())
    return (
        '<details id="funding-scenario"><summary>Illustrative funding scenario based on project status</summary>'
        '<p>CO2CRC applies different illustrative weights to financial announcements according to their reported status. This shows how the '
        'aggregate changes when early-stage announcements receive less weight than completed commitments.</p>'
        f'<ul>{items}<li>{esc(zero)} amounts: 0%</li></ul>'
        f'<p>With these weights the total is {money(c.model["status_weighted_reported_value_aud"])}. The weights are analytical assumptions. The result does not measure '
        'investment, spending or probability. It covers government funding, private investment and project cost announcements together, so it combines '
        f'amounts that are not strictly comparable. Before weighting, the amounts were: {esc(unweighted)}.</p></details>')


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
        + row(f'CO₂ stored, {s["year_start"]}–{s["year_end"]}', mt(s["cumulative_all_storage_mt"]))
        + row("Projects in the register", str(s["project_count"]))
        + '</div><div class="cc-sec"><div class="cc-hd">Government programmes tracked</div>'
        + row("Dedicated to CCS, up to", money(c.funding["ccs_specific_reported_programme_total_aud"]))
        + row("Disclosed awards, at least", money(c.funding["published_awards_lower_bound_aud"]))
        + f'</div><div class="cc-sec"><div class="cc-hd">CO2CRC records, {esc(month_range(r["briefing_date"] for r in c.fresh))}</div>'
        + row("Developments recorded", f"{len(c.fresh):,}")
        + '</div><div class="cc-hint">Select a country for its own summary.</div>')


def regional_table(c) -> str:
    kinds = ("ccs_public_funding_event", "private_investment", "project_capex")
    value: dict[tuple, float] = defaultdict(float)
    seen = set()
    for r in c.regional_money:
        value[(r["region"], r["category"])] += float(r["reported_value_aud"])
        seen.add((r["region"], r["category"]))

    def amount(region: str, kind: str) -> str:
        return money(value[(region, kind)]) if (region, kind) in seen else "None recorded"

    rows = [[esc(ed.REGION.get(r["region"], r["region"])), f'{int(r["events"]):,}', *(amount(r["region"], k) for k in kinds)] for r in c.regional]
    return ('<h3 class="q">Geographical distribution of recorded CCS developments</h3>' + table(
        ["Region", "Recorded developments", *(ed.FUNDING_CATEGORY[k][0] for k in kinds)], rows,
        ["All regions", f'{c.model["reconciliation"]["global_events"]:,}', *(money(sum(v for (_, k2), v in value.items() if k2 == k)) for k in kinds)],
        caption=f'Developments recorded in {esc(month_range(r["briefing_date"] for r in c.fresh))}, with reported amounts by type', numeric=(1, 2, 3, 4))
        + '<p class="source-note">Each development is counted once, in the region where the project is located. Company headquarters do not determine location. European Union-wide '
        'measures are not assigned to individual member states. The three financial columns measure different things and should not be added together. Some project '
        'costs include plant that is not CCS. Supplier contracts, cancelled projects and withdrawn funding are excluded from this table.</p>')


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
    reviewed = max((m["reviewed"] for m in c.milestones), default="")
    out.append(f'<p class="source-note">CO2CRC last reviewed these entries against their sources on {long_date(reviewed)}. The list is selective. '
               'A date that has passed is not treated as completed unless a source confirms the outcome.</p>')
    recent = [r for r in c.fresh if r.get("section") == "policy" and ed.in_period(r, c.period) and r.get("co2crc_relevance") in ("high", "medium")]
    recent.sort(key=lambda r: (r.get("co2crc_relevance") == "high", r["briefing_date"], r["id"]), reverse=True)
    if recent:
        out.append(f'<h3 class="q">Policy developments recorded in this period</h3><p>{len(recent):,} {plural(len(recent), "record concerns", "records concern")} CCS policy or regulation. '
                   'Several may describe the same measure. The original titles of the most relevant are listed here.</p>' + also_recorded([record_item(r) for r in recent]))
    return "".join(out)


# ----------------------------------------------------------------- section 8

def section_technology(c) -> str:
    briefs = sorted(ed.valid_briefs(c.technology, c.build_date), key=lambda b: int(b["priority"]))
    known = {b["event_id"] for b in briefs}
    records = [r for r in c.fresh if r.get("id") not in known and r["briefing_date"] <= c.build_date
               and (r.get("section") == "technology" or "MMV-MRV" in (r.get("value_chain") or []))]
    records.sort(key=lambda r: (r["briefing_date"], r["id"]), reverse=True)
    out = ['<h2 id="technology">8 · Technology developments and emerging research</h2>',
           '<p class="sectionlead">These entries describe research, trials and early deployment. Laboratory, modelling and pilot results do not establish commercial '
           'performance. The stage and main uncertainty are stated for each reviewed entry.</p>', '<div class="cards">']
    for b in briefs:
        own = (f'<p><span class="lbl">Relevance to CO2CRC research</span>{esc(b["relevance_to_co2crc"])}</p>' if b["relevance_to_co2crc"] else "")
        out.append(f'<article class="devcard"><h3>{esc(b["headline"])}</h3><p>{esc(b["summary"])}</p>'
                   f'<p><span class="lbl">Technical significance (CO2CRC analysis)</span>{esc(b["technical_significance"])}</p>'
                   f'<p><span class="lbl">Development stage and uncertainty</span>{esc(b["maturity"])}. {esc(b["uncertainty"])}</p>{own}'
                   f'<p class="src">Source: {source_link(b["source_name"], b["source_type"], b["source_date"], b["source_url"])}</p></article>')
    if not briefs:
        for r in [r for r in records if ed.clean_sentences(r.get("summary"))][:9]:
            out.append(development_card({**record_item(r), "origin": "record", "summary": ed.clean_sentences(r.get("summary")), "why_it_matters": "", "source_type": ""}))
    out.append("</div>")
    recent = [r for r in records if ed.in_period(r, c.period)]
    if briefs and recent:
        out.append('<h3 class="q">Other technology developments recorded in this period</h3>' + also_recorded([record_item(r) for r in recent]))
    return "".join(out)


# ----------------------------------------------------------------- section 9

def section_media(c) -> str:
    chosen = [r for r in c.fresh if r.get("section") == "media"
              or any(word in (r.get("headline") or "").lower() for word in ("opinion", "letters:", "community"))]
    chosen.sort(key=lambda r: (r["briefing_date"], r["id"]), reverse=True)
    tones = Counter(ed.TONE.get(r.get("sentiment"), "Not classified") for r in chosen)
    n = len(chosen)
    order = [t for t in ("Critical", "Neutral", "Supportive", "Not classified") if tones[t]]
    when = month_range(r["briefing_date"] for r in chosen)
    said = ed.join_list([f"{tones[t]} as {t.lower()}" if t != "Not classified" else f"{tones[t]} not classified" for t in order])
    rows = [[t, str(tones[t]), percent(tones[t], n)] for t in order]
    out = ['<h2 id="social">9 · Media coverage and community perspectives</h2>',
           f'<p>Of the {n} media, opinion and community-related records selected for this analysis ({esc(when)}), CO2CRC classified {esc(said)}. '
           'The classification describes how each item presents or evaluates its subject.</p>'
           '<p>These results describe the material captured by CO2CRC\'s monitoring process. The selection is influenced by the sources monitored, search terms and publication practices. '
           'It cannot be used to estimate public opinion, community acceptance or the overall balance of international media coverage.</p>',
           table(["Classification", "Records", "Share of selected records"], rows, ["Total", str(n), "100%"],
                 caption=f"Tone of selected media, opinion and community-related records, {esc(when)}", numeric=(1, 2)),
           '<p>The classification does not record whether a criticism concerns CCS generally, one project, a policy, a cost assumption or a company. A critical assessment of one project does '
           'not establish opposition to CCS. This edition does not include representative public opinion research, and documented community responses are not yet recorded separately.</p>',
           '<h3 class="q">Project progress and media tone are separate</h3>'
           '<p><b>Project progress</b> describes what happened to a development. <b>Media tone</b> describes how the source presents it. A factual report of a cancelled project has a neutral tone, '
           'and an editorial can criticise a project that has just been approved. Neither is inferred from the other.</p>']
    listed = [[f'{title_link(r, c)}', esc(r.get("source") or "Not stated"), long_date(r["briefing_date"]), ed.TONE.get(r.get("sentiment"), "Not classified")] for r in chosen[:12]]
    if listed:
        out.append(table(["Original title", "Published by", "Recorded by CO2CRC", "Media tone"], listed, caption="Most recent selected records"))
    return "".join(out)


def title_link(r: dict, c) -> str:
    title = f'<span class="source-title">{esc(r.get("headline"))}</span>'
    return f'<a href="{esc(r["url"])}" target="_blank" rel="noopener">{title}</a>' if r.get("url") else title


# ---------------------------------------------------------------- section 10

def section_archive(c) -> str:
    fresh = sorted(c.fresh, key=lambda r: (r["briefing_date"], r.get("id") or ""), reverse=True)
    n = len(fresh)
    rows, seen = [], {k: set() for k in ("region", "lifecycle", "sector", "component", "source")}
    for r in fresh:
        link = c.crosswalk.get(r.get("id"), {})
        project = c.projects.get(link.get("project_id", ""), {})
        geo = link.get("primary_geography") or "Global / unallocated"
        stage = project.get("lifecycle_stage") or "unmapped"
        sector = project.get("sector") or r.get("section") or "unclassified"
        parts = r.get("value_chain") or ["unclassified"]
        kind = link.get("source_type") or "daily_news"
        for key, values in (("region", [geo]), ("lifecycle", [stage]), ("sector", [sector]), ("component", parts), ("source", [kind])):
            seen[key].update(values)
        report = link.get("report_url") or ""
        source = f'{esc(r.get("source") or "Source not named")}<br><span class="source-note">{esc(ed.source_kind(r, kind))}</span>'
        if r.get("url"):
            source += f'<br><a href="{esc(r["url"])}" target="_blank" rel="noopener">Read original source</a>'
        elif report:
            source += f'<br><a href="{esc(report)}" target="_blank" rel="noopener">Read source report</a>'
        else:
            source += '<br><span class="source-note">No link available</span>'
        if project:
            related = f'{esc(project["canonical_name"])}<br><span class="source-note">{esc(ed.STAGE.get(stage, "Not classified"))}</span>'
        elif link.get("mapping_status") == "ambiguous" or r.get("section") == "projects":
            related = '<span class="source-note">Project association unconfirmed</span>'
        else:
            related = '<span class="source-note">General item</span>'
        notes = []
        progress = ed.progress_label(r, c.stage_changes)
        if progress:
            notes.append(f"Project progress: {progress}")
        if r.get("section") == "media" and r.get("sentiment") in ed.TONE:
            notes.append(f'Media tone: {ed.TONE[r["sentiment"]]}')
        published = r.get("pub_date") or ""
        when = long_date(r["briefing_date"]) + (f'<br><span class="source-note">Published {long_date(published)}</span>'
                                                if re.fullmatch(r"\d{4}-\d{2}-\d{2}", published) and published != r["briefing_date"] else "")
        amount, tonnage = as_number(r.get("amount")), as_number(r.get("capacity_mtpa"))
        attrs = {"date": r["briefing_date"], "region": geo, "lifecycle": stage, "sector": sector, "component": "|".join(parts), "source": kind,
                 "published": published, "publisher": r.get("source") or "", "kind": ed.source_kind(r, kind),
                 "project": project.get("canonical_name", ""), "url": r.get("url") or report, "progress": progress,
                 "amount": "" if amount is None else repr(amount), "currency": r.get("currency") or "",
                 "status": r.get("commitment_status") if r.get("commitment_status") not in (None, "na") else "",
                 "capacity": "" if tonnage is None else repr(tonnage)}
        rows.append("<tr class=\"evidence-row\"" + "".join(f' data-{k}="{esc(v)}"' for k, v in attrs.items()) + f"><td>{when}</td>"
                    f'<td><span class="source-title">{esc(r.get("headline"))}</span>' + (f'<div class="source-note">{esc(". ".join(notes))}</div>' if notes else "")
                    + f"</td><td>{related}</td><td>{esc(ed.REGION.get(geo, geo))}</td><td>{source}</td></tr>")

    def options(key: str, labels: dict) -> list[tuple[str, str]]:
        return sorted(((v, labels.get(v, v[:1].upper() + v[1:])) for v in seen[key]), key=lambda p: (p[1].startswith(("Not classified", "General")), p[1]))

    def select(name: str, label: str, values: list[tuple[str, str]], everything: str = "All") -> str:
        return (f'<label>{esc(label)}<select name="{name}"><option value="all">{everything}</option>'
                + "".join(f'<option value="{esc(v)}">{esc(t)}</option>' for v, t in values) + "</select></label>")

    stages = [(k, v) for k, v in ed.STAGE.items() if k in seen["lifecycle"]]
    return (
        '<h2 id="evidence">10 · Source library and developments archive</h2>'
        '<p class="sectionlead">Search the developments recorded by CO2CRC and follow the links to their original sources. Multiple developments may relate to the same project. '
        'Entries from periodic industry reports are identified separately.</p>'
        '<div class="filters" id="evidence-filters">'
        '<label>Search titles, projects and sources<input type="search" name="q" autocomplete="off"></label>'
        + select("time", "Time period", [("7 days", "Latest 7 days"), ("30 days", "Latest 30 days")], "Entire archive")
        + select("region", "Region", options("region", ed.REGION)) + select("lifecycle", "Development stage", stages)
        + select("sector", "Sector or topic", options("sector", ed.SECTOR)) + select("component", "Part of the CCS chain", options("component", ed.VALUE_CHAIN))
        + select("source", "Source type", options("source", ed.SOURCE_TYPE))
        + '<button type="button" class="export" id="evidence-export">Download these results (CSV)</button>'
        f'<span class="archive-status" aria-live="polite">Showing <b id="visible-count">{n:,}</b> of {n:,} recorded developments.</span></div>'
        '<div class="archive-wrap"><table class="rtbl" id="evidence-table"><thead><tr><th scope="col">Recorded by CO2CRC</th><th scope="col">Original title</th>'
        '<th scope="col">Related project or initiative</th><th scope="col">Region</th><th scope="col">Source</th></tr></thead><tbody>'
        + "".join(rows) + '</tbody></table><p class="empty" id="evidence-empty" hidden>No recorded development matches these filters.</p></div>'
        '<p class="source-note">“Project association unconfirmed” means the item concerns a project that has not been matched to CO2CRC\'s register. “General item” means it concerns an industry, '
        'policy or region. CO2CRC records the source of each item. This does not mean that every claim has been independently verified.</p>')


# ---------------------------------------------------------------- section 11

def section_methodology(c) -> str:
    s, g = c.london["summary"], c.gccsi
    funding, compared = c.funding, c.model["baseline_comparison"]

    def panel(title: str, text: str, anchor: str = "") -> str:
        named = f' id="{anchor}"' if anchor else ""
        return f"<details{named}><summary>{title}</summary>{text}</details>"

    definitions = '<dl class="defs">' + "".join(f'<dt id="def-{k}">{esc(t)}</dt><dd>{esc(d)}</dd>' for k, t, d in ed.GLOSSARY) + "</dl>"
    revisions = table(["Edition", "Figure", "Earlier editions", "Now", "Reason"],
                      [[long_date(r["edition_date"]), esc(r["subject"]), esc(r["previous"]), esc(r["revised"]),
                        esc(r["reason"]) + (f' <a href="{esc(r["source_url"])}" target="_blank" rel="noopener">Source</a>' if r["source_url"] else "")]
                       for r in c.revisions if r["edition_date"] <= c.build_date])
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
                f'<p>CO2CRC tracks {funding["programmes_tracked"]} government programmes. Programme limits, awards, payments, private investment, project costs, supplier contracts, cancelled projects and withdrawn funding are recorded separately. '
                'Where payment information is unavailable, expenditure is recorded as unknown.</p>'
                '<p>A supplier contract is part of the cost of its parent project and is not added to it. A funding limit is not the same as money awarded, and an award is not the same as money paid. '
                'The effect of weighting announcements by their status is shown in an <a href="#funding-scenario">illustrative scenario</a>.</p>')
        + panel("How developments are assigned geographically",
                '<p>In the regional table, each development is assigned once, to the physical location of the project. European Union-wide measures and items with no single location have their own categories. '
                'On the map, a cross-border development can appear under each participating country, so country figures should not be added together.</p>')
        + panel("Media classification and monitoring coverage",
                '<p>CO2CRC monitors news sources, alerts and industry reports on weekdays, except Australian public holidays. Records are checked for duplicates before they are counted. '
                'Media tone is recorded only for media, opinion and community-related items.</p>'
                '<p>CO2CRC reviews selected developments from additional information sources to assess whether important items were missed. These checks provide an indication of monitoring coverage. '
                'They cannot establish that every relevant CCS development worldwide has been identified.</p>'
                f'<p>{esc(coverage_note(c.coverage))}</p>')
        + panel("Limitations and uncertainty",
                '<p>The datasets use different definitions and reporting dates. Some figures are reported by operators or companies and have not been independently verified. Future dates are plans and may change. '
                'Amounts in other currencies are converted at fixed rates. The number of recorded developments reflects what was published and monitored and does not measure industry activity.</p>')
        + panel("Revisions and corrections", "<p>These entries explain changes to figures or statements in earlier editions.</p>" + revisions, "revisions")
        + panel("How to cite this publication",
                f'<p>Cite the edition you used:</p><p class="citation">{esc(whole)}</p>'
                f'<button type="button" class="cite" data-cite="{esc(whole)}">Copy citation</button>'
                f'<p>For a single figure, use the “Copy citation” button beside it. It names the original source, for example:</p><p class="citation">{esc(ed.citation(c.build_date, "Global operating CO₂ capture capacity", basis_gccsi(c), g["source_url"]))}</p>'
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
    var box = b.nextElementSibling;
    if(!box || !box.classList.contains('citebox')){
      box = document.createElement('textarea');
      box.className = 'citebox'; box.readOnly = true; box.rows = 4;
      box.setAttribute('aria-label', 'Citation text');
      box.value = b.getAttribute('data-cite');
      b.insertAdjacentElement('afterend', box);
      var note = document.createElement('span');
      note.className = 'citemsg'; note.setAttribute('role', 'status');
      box.insertAdjacentElement('afterend', note);
    }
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
      ['region','lifecycle','sector','source'].forEach(function(k){if(values[k]&&values[k]!=='all'&&r.dataset[k]!==values[k]) ok=false;});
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
  document.getElementById('evidence-export').addEventListener('click',function(){
    var head=['Recorded by CO2CRC','Original publication date','Original title','Region','Related project or initiative','Development stage','Project progress','Part of the CCS chain',
      'Publisher','Source type','Source link','Reported amount (original currency)','Currency','Funding status','Reported capacity (million tonnes per year)'];
    var lines=[head.map(cell).join(',')];
    rows.filter(function(r){return !r.hidden;}).forEach(function(r){
      var d=r.dataset;
      lines.push([d.date,d.published,r.querySelector('.source-title').textContent,label('region',d.region),d.project,label('lifecycle',d.lifecycle),d.progress,
        d.component.split('|').map(function(v){return label('component',v);}).join('; '),d.publisher,d.kind,d.url,d.amount,d.currency,d.status,d.capacity].map(cell).join(','));
    });
    var url=URL.createObjectURL(new Blob(['\\ufeff'+lines.join('\\r\\n')],{type:'text/csv;charset=utf-8'}));
    var a=document.createElement('a'); a.href=url; a.download='co2crc-ccs-developments-__DATE__.csv';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function(){URL.revokeObjectURL(url);},1000);
  });
})();
</script>"""


def upgrade_body(legacy: str, fresh: list[dict], build_date: str) -> str:
    c = load_context(fresh, build_date)
    labels = json.dumps({"region": ed.REGION, "lifecycle": ed.STAGE, "component": ed.VALUE_CHAIN}, ensure_ascii=False)
    return "".join([
        legacy[:legacy.index('<div class="wrap">')], CSS, '<div class="wrap">',
        header(c), indicators(c), section_about(c), section_changes(c), section_deployment(c), section_australia(c),
        section_funding(c), _extract_map(legacy, worldwide_card(c)), regional_table(c), section_policy(c),
        section_technology(c), section_media(c), section_archive(c), section_methodology(c),
        f'<p class="footer-note">Published by {ed.PUBLISHER}, {ed.PLACE}, {long_date(build_date)}. This page works offline. Source editions and reporting dates are shown beside each dataset. '
        'It supports analysis and discussion and is not audited financial reporting or investment advice.</p></div>',
        _scripts(legacy), PAGE_SCRIPT.replace("__LABELS__", labels).replace("__DATE__", esc(build_date)),
    ])
