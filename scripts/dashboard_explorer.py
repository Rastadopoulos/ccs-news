#!/usr/bin/env python3
"""A profile for every country on the map, each with the same measures in the same order.

National totals come from the map's own data, so the map, the ranking and the profiles cannot disagree. Individual
projects come from the same tables as the other sections. A measure without a figure says why. Nothing is estimated.
"""

from __future__ import annotations

import re
from collections import defaultdict

import dashboard_editorial as ed
import dashboard_evidence as ev
from dashboard_design import cite
from dashboard_editorial import as_number, count_word, esc, long_date, money, month_year, mt, plural, source_link

NONE = "No comparable figure available"
# The IEA workbook's own spellings.
IEA_NAMES = {"People's Republic of China": "China", "Lybia": "Libya", "Chinese Taipei": "Taiwan", "Island": "Iceland", "Timor Leste": "Timor-Leste", "Unknown": "", "Multiple Europe": ""}
TYPES = {"capture_capacity": "capture", "storage_injection_capacity": "storage", "transport_capacity": "transport"}


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def iea_countries(raw: str) -> list[str]:
    """Every country an entry names. “France-Belgium-Norway” is one project in three countries."""
    if raw in IEA_NAMES:
        return [IEA_NAMES[raw]] if IEA_NAMES[raw] else []
    parts = [p.strip() for p in re.split(r"-|,", raw) if p.strip()]
    return [n for p in parts if (n := IEA_NAMES.get(p, p))]


def _more(items: list[str], shown: int, noun: str) -> str:
    """A short list, with the rest behind a labelled control."""
    first = "<ul>" + "".join(f"<li>{i}</li>" for i in items[:shown]) + "</ul>"
    rest = items[shown:]
    return first + (f'<details><summary>{len(rest)} more {plural(len(rest), noun)}</summary><ul>' + "".join(f"<li>{i}</li>" for i in rest) + "</ul></details>" if rest else "")


def _gap(reason: str) -> str:
    return f'<p><b>{NONE}.</b> {reason}</p>'


def index(c) -> dict[str, dict]:
    """The project-level records behind the profiles, by country."""
    out: dict[str, dict] = defaultdict(lambda: defaultdict(list))
    for stage, rows in (("operating", c.gccsi_operating), ("construction", c.gccsi_construction)):
        for r in rows:
            out[r["country"]][stage].append(r)
    for r in c.iea_rows:
        countries = iea_countries(r["country"])
        for name in countries:
            if len(countries) > 1:
                out[name]["shared"].append((r, countries))
            elif r["source_status"] in ("Planned", "Under construction"):
                out[name]["iea"].append(r)
    for p in c.projects.values():
        countries = [x for x in p["countries"].split("|") if x]
        for name in countries if len(countries) > 1 else []:
            out[name]["watch"].append((p, countries))
    for p in c.projects_measured:
        latest = ev.latest_of(ev.series(c, p))
        if latest:
            out[p["country"]]["measured"].append((p, latest))
    for r in c.london_annual:
        value = as_number(r["actual_stored_mt"])
        if value is not None:
            out[r["country"]]["annual"].append((r["year"], value))
    for m in c.milestones:
        out[m["jurisdiction"].split(", ")[-1]]["policy"].append(m)
    for p in c.programmes:
        out[p["country"]]["programmes"].append(p)
    ids = {}
    for b in [*c.active_briefs, *c.week_rows]:
        for i in ed._ids(b["event_ids"]):
            ids[i] = b
    expired = {i for b in c.briefs for i in ed._ids(b["event_ids"])} - set(ids)
    done = set()
    for r in sorted(c.fresh, key=lambda r: (r.get("briefing_date") or "", r.get("pub_date") or "", r["id"]), reverse=True):
        place, brief = c.places.get(r["id"]), ids.get(r["id"])
        if not place or not ed.in_period(r, c.period) or r.get("_report") or r["id"] in expired:
            continue
        if brief:
            key = (place, brief["headline"])
            if key not in done:
                done.add(key)
                out[place]["news"].insert(sum(1 for n in out[place]["news"] if n[0]), (True, brief, r))
        elif r.get("url") and ed.reader_line(r, c.titles):
            out[place]["news"].append((False, None, r))
    return out


def _facilities(c, name: str, d: dict, own: dict) -> str:
    g, rows = d["gccsi"], own["operating"]
    asof = month_year(c.gccsi["data_asof"])
    if not rows:
        return f"<p><b>None listed</b> in {asof}. The report lists every facility that it counts as operating.</p>"

    def line(r: dict) -> str:
        cap = as_number(r["capture_capacity_mtpa"])
        return f'{esc(r["project_name"])}, {mt(cap, 2 if cap < 0.1 else 1, True) if cap else "no capture capacity stated"}'
    rows = sorted(rows, key=lambda r: -(as_number(r["capture_capacity_mtpa"]) or 0))
    return f'<p><b>{g["operating"]} operating {plural(g["operating"], "facility", "facilities")}</b> in {asof}.</p>' + _more([line(r) for r in rows], 3, "facility" if len(rows) == 4 else "facilities")


def _capacity(c, d: dict) -> str:
    g = d["gccsi"]
    if g.get("capacity_mtpa"):
        return f'<p><b>{mt(g["capacity_mtpa"], 1, True)}</b> of design capture capacity. Actual annual capture may be lower.</p>'
    if g.get("operating"):
        return _gap("Facilities operate here, but the report gives no capture capacity for them. Some only transport or store CO₂.")
    return _gap("The report lists no operating facility in this country.")


def _injection(c, d: dict, own: dict) -> str:
    out = []
    if own["measured"]:
        def line(p: dict, o: dict) -> str:
            by = f' {source_link(o["source"][0], url=o["source"][1])}' if o["source"][0] else ""
            return f'{esc(p["name"])}: <b>{ev.quantity(o)}</b>, {esc(o["shown"])}{"" if o["full"] else ", part of the period"}.{by}'
        out.append('<p class="lbl">Selected projects, latest annual figure</p>' + _more([line(p, o) for p, o in own["measured"]], 4, "project"))
    if d["register"].get("projects"):
        s, r = c.london["summary"], d["register"]
        years = defaultdict(list)
        for year, value in own["annual"]:
            years[year].append(value)
        year = str(s["annual_year"])
        annual = (f' For {year}, {count_word(len(years[year]))} {plural(len(years[year]), "entry reports", "entries report")} {mt(sum(years[year]), 2)}.' if years.get(year) else f" No entry has a figure for {year}.")
        total = mt(r["cumulative_mt"], 2 if r["cumulative_mt"] < 1 else 1) if r.get("cumulative_mt") is not None else "no total"
        out.append(f'<p class="lbl">Register total</p><p><b>{total}</b> recorded from {s["year_start"]} to {s["year_end"]} in {r["projects"]} {plural(r["projects"], "entry", "entries")}.{annual}</p>')
    return "".join(out) or _gap("No operator, regulator or register figure was found for a project here. This does not show that no CO₂ has been stored.")


def _pipeline(c, d: dict, own: dict) -> str:
    out = []
    n = d["gccsi"].get("construction")
    if n:
        out.append(f'<p><b>{n} under construction</b> in the {ed_name(c)} report.</p>' + _more([esc(r["project_name"]) for r in own["construction"]], 3, "facility" if len(own["construction"]) == 4 else "facilities"))
    planned = [r for r in own["iea"] if r["source_status"] == "Planned"]
    if planned:
        parts = []
        for basis, label in TYPES.items():
            rows = [r for r in planned if r["capacity_basis"] == basis]
            stated = [v for r in rows if (v := as_number(r["capacity_mtpa"])) is not None]
            if rows:
                parts.append(f'{len(rows)} for {label}' + (f', with {mt(sum(stated), 1, True)} stated by {len(stated)}' if stated else ", none with a stated capacity"))
        out.append(f'<p><b>{len(planned)} planned {plural(len(planned), "entry", "entries")}</b> in the International Energy Agency database: {"; ".join(parts)}. Capture, transport and storage capacities are never added. Many entries may not proceed.</p>')
    return "".join(out) or _gap("Neither database lists a project under construction or planned in this country alone.")


def ed_name(c) -> str:
    return f'Global CCS Institute {c.gccsi["edition"]}'


def _shared(own: dict) -> str:
    """Projects that name more than one country. Each country shows them, so they are never added."""
    lines = [f'<b>{esc(p["canonical_name"])}</b>, {esc(ed.join_list(k))}. {esc(ed.STAGE.get(p["lifecycle_stage"], "Not classified"))}. CO2CRC watchlist' for p, k in own["watch"]]
    rows = [(r, k) for r, k in own["shared"] if r["source_status"] != "Cancelled"]
    for r, k in rows:
        cap = as_number(r["capacity_mtpa"])
        lines.append(f'<b>{esc(r["project_name"])}</b>, {esc(ed.join_list(k))}. {esc(r["source_status"])}, {TYPES.get(r["capacity_basis"], "capacity")} {mt(cap, 1, True) if cap and cap >= 0.05 else "capacity not stated" if cap is None else "capacity below 0.1 Mt/year"}')
    return _more(lines, 3, "project") + "<p>The capacity of a shared project is not divided between countries, and it is not in the totals above.</p>" if lines else ""


def _funding(c, d: dict, own: dict) -> str:
    f = d["funding"]
    if not own["programmes"]:
        return _gap("CO2CRC does not track a funding programme in this country. This does not mean that none exists.")
    if f.get("dedicated_aud"):
        lead = f'<p><b>Up to {money(f["dedicated_aud"])}</b> in published limits for CCS alone, over the life of each programme. This is not spending.</p>'
    elif f.get("whole_aud"):
        lead = f'<p><b>No separate limit for CCS.</b> Programmes that also cover other technologies have limits of up to {money(f["whole_aud"])}. The CCS share is not published.</p>'
    else:
        lead = _gap("Programmes are tracked, but none has a limit that can be added.")
    shown = {p["name"]: p for p in f.get("programmes", [])}
    lines = [f'{esc(p["programme"])}: {esc(shown.get(p["programme"], {}).get("size", "No overall limit"))}. {source_link(p["source"], url=p["source_url"])}' for p in own["programmes"]]
    return lead + _more(lines, 3, "programme") + '<p><a href="#funding">Awards and payments in section 5</a></p>'


def _policy(c, name: str, d: dict, own: dict) -> str:
    status = {"published": "A national CCS strategy has been published.", "in-preparation": "A national CCS strategy is in preparation.", "none": "The review found no national CCS strategy."}.get(d["gccsi"].get("policy_status"))
    out = [f"<p>{status}</p>"] if status else []
    if own["policy"]:
        out.append(_more([f'<b>{esc(m["date_label"])}</b>: {esc(m["instrument"])}. {esc(m["status"])}. {source_link(m["source_name"], url=m["source_url"])}' for m in sorted(own["policy"], key=lambda m: m["relevant_date"])], 3, "date"))
    if name == "Australia":
        out.append(f'<p><a href="#australia-policy">How Australian policy affects CCS, {len(c.au_policy)} topics</a></p>')
    prices = d.get("prices") or []
    if prices:
        out.append('<p class="lbl">Carbon prices and incentives</p>' + _more([f'{esc(p["measure"])}: <b>{esc(p["value"])}</b>. {esc(p["type"])}, {esc(p["jurisdiction"])}. {esc(p["source"])}' for p in prices], 3, "instrument"))
    return "".join(out) or "<p>CO2CRC has not reviewed a CCS policy, deadline or carbon price for this country. This does not mean that none exists.</p>"


def _news(c, d: dict, own: dict) -> str:
    lines = []
    for reviewed, brief, r in own["news"]:
        when = f'Recorded by CO2CRC {long_date(r["briefing_date"])}'
        if reviewed:
            event = brief.get("event_label") or ""
            lines.append(f'<b>{esc(brief["headline"])}</b>. {esc(event + ". " if event else "")}{when}. {source_link(brief["source_name"], url=brief["source_url"])}')
        else:
            lines.append(f'{esc(ed.reader_line(r, c.titles).rstrip("."))}. {when}. {source_link(c.library.publisher(r) or "Source", url=r["url"])}')
    total = d["news"].get("developments") or 0
    note = f'<p class="source-note">{total} source {plural(total, "record names", "records name")} this country in {esc(c.news_period)}. Several records can describe one event.</p>' if total else ""
    since = long_date(c.period["start"])
    return (_more(lines[:8], 3, "development") if lines else f"<p>No development was recorded for this country alone since {since} in the sources monitored.</p>") + note


def profile(c, name: str, d: dict, own: dict) -> str:
    g, s = c.gccsi, c.london["summary"]
    shared = _shared(own)
    parts = [
        ("Operating facilities", "Source total", f'{ed_name(c)}, {month_year(g["data_asof"])}', _facilities(c, name, d, own)),
        ("Capture capacity", "Source total", f'{ed_name(c)}, {month_year(g["data_asof"])}', _capacity(c, d)),
        ("Reported injection and storage", "Selected records", f'Operators, regulators and London Register, {s["year_start"]}–{s["year_end"]}', _injection(c, d, own)),
        ("Pipeline", "Source total", f'{ed_name(c)}; International Energy Agency, {long_date(c.iea["update_date"])}', _pipeline(c, d, own)),
        ("Shared with other countries", "Selected records", f'International Energy Agency, {long_date(c.iea["update_date"])}, and CO2CRC watchlist', shared) if shared else None,
        ("Government funding", "Selected records", f'Programmes tracked by CO2CRC, exchange rates of {long_date(c.model["fx_asof"])}', _funding(c, d, own)),
        ("Policy and carbon prices", "Selected records", "Reviewed by CO2CRC. Each entry has its own date", _policy(c, name, d, own)),
        ("Recent developments", "Selected records", f'Since {long_date(c.period["start"])}', _news(c, d, own))]
    body = "".join(f'<section><h4>{t}</h4><p class="source-note">{kind}. {esc(period)}</p>{text}</section>' for t, kind, period, text in filter(None, parts))
    sources = [(f'Global CCS Institute, {g["dataset"]}, {month_year(g["data_asof"])} data', g["source_url"]), (f'International Energy Agency, {c.iea["dataset"]} {c.iea["edition"]}', c.iea["product_url"])]
    if d["register"].get("projects"):
        sources.append((f'Imperial College London, London Register of Subsurface CO₂ Storage, {c.london["edition"]} edition', "https://doi.org/" + c.london["doi"]))
    links = " · ".join(source_link(n, url=u) for n, u in sources)
    return (f'<article class="profile" id="country-{slug(name)}" data-name="{esc(name)}"><h3 tabindex="-1">{esc(name)}</h3><p class="source-note">{esc(ed.REGION.get(d["region"], d["region"]))}. Country totals and selected records are different things and are never added.</p>'
            f'<div class="profilegrid">{body}</div><p class="source-note">Main sources: {links}. <a href="#evidence" data-library-country="{esc(name)}">Find documents about {esc(name)} in the source library</a></p>'
            + cite(c, f"Country profile: {name}", sources, "CO2CRC compiled the profile. Each measure has its own date and definition.", f"Cite the profile of {name}") + "</article>")


def profiles(c, countries: dict) -> str:
    own = index(c)
    return "".join(profile(c, name, {"news": {}, "gccsi": {}, "register": {}, "funding": {}, **countries[name]}, own[name]) for name in sorted(countries))
