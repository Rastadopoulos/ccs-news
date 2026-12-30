#!/usr/bin/env python3
"""The evidence added from regulators, operators and research: what can be compared, and how it is shown.

Each figure comes from a dataset accepted by scripts/refresh_sources.py or from a reviewed table in
dashboard/data/curation/. Nothing here goes online. A comparison is made only when both sides measure the same
thing. Otherwise the reason is published in place of the number.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

import _sources
import dashboard_editorial as ed
from dashboard_design import cite, columns, export, table
from dashboard_editorial import as_number, esc, long_date, money, month_year, mt, percent, rounded, source_link, tonnes

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "config" / "authoritative-sources.yml"
NOTE = '<span class="source-note">{}</span>'

# Short names for the publishers as readers know them. Everything else about a source is in the registry.
SHORT = {
    "epa-storage": "US EPA, Greenhouse Gas Reporting Program, subpart RR", "epa-nearby": "US EPA, Greenhouse Gas Reporting Program, direct emitters",
    "alberta-injection": "Government of Alberta, carbon capture knowledge sharing", "cer-safeguard": "Clean Energy Regulator, Safeguard facility data",
    "cer-credits": "Clean Energy Regulator, ACCU project register", "us-awards": "USAspending, US Treasury",
    "eu-innovation-fund": "European Commission, Innovation Fund projects", "emissions": "Our World in Data, using the Global Carbon Project",
    "ccs-patents": "Our World in Data, using IRENA", "carbon-budget": "Global Carbon Project, Global Carbon Budget",
    "ieaghg-reports": "IEAGHG publications", "norway-injection": "Norwegian Offshore Directorate, CO₂ injection by month",
    "norway-licences": "Norwegian Offshore Directorate, CO₂ storage licences",
}


def attach(c: SimpleNamespace, curated, sourced, performance: list[dict]) -> None:
    """Adds the accepted datasets and reviewed tables to the page context, as they stood on the edition date."""
    registry = {d["id"]: d for d in json.loads(REGISTRY.read_text(encoding="utf-8"))["datasets"]}
    held, data = _sources.manifest(), {}
    for key in registry:
        entry = held.get(key, {})
        # A copy accepted after the edition date was not known then, so an older edition is built without it.
        known = bool(entry.get("accepted")) and entry["accepted"] <= c.build_date
        data[key] = SimpleNamespace(
            rows=_sources.load(key) if known else [], entry=entry if known else {}, status=entry.get("last_outcome", ""),
            source=(SHORT.get(key, registry[key]["title"]) + (entry["edition"].replace("Global Carbon Budget", "") if known and key == "carbon-budget" else ""), registry[key]["landing_page"]), row=registry[key])
    reviewed = lambda name: [r for r in curated(name) if r["reviewed"] <= c.build_date]  # noqa: E731
    c.data, c.operator = data, performance
    c.projects_measured, c.gaps, c.awards = reviewed("performance-projects"), reviewed("performance-gaps"), reviewed("us-award-scope")
    c.readiness, c.stores = sourced("storage-readiness"), reviewed("storage-projects")
    c.papers = [r for r in reviewed("research-evidence") if r["published"] <= c.build_date]
    c.reviews = [r for r in reviewed("technical-reports") if r["published"] <= c.build_date]
    c.sectors = reviewed("sector-mapping")


def next_due(c, key: str) -> str:
    """When the next release is due. Nothing is said once the date has passed."""
    due = c.data[key].row.get("next_due") or {}
    return due["text"] if due and c.build_date <= due["date"] else ""


def us_dates(c) -> str:
    entry = c.data["epa-storage"].entry
    if not entry:
        return "No US facility data were available for this edition."
    return f'The latest US facility data are for {entry["latest_observation"]}. They are dated {long_date(entry["source_date"])}. {next_due(c, "epa-storage")}'.strip()


def link(source: tuple[str, str]) -> str:
    return source_link(source[0], url=source[1])


def details(title: str, body: str, anchor: str = "", keep: bool = False) -> str:
    """A closed panel. With `keep`, the printed analytical report opens it; the others appear only in the technical appendix."""
    return f'<details{f" id={chr(34)}{anchor}{chr(34)}" if anchor else ""}{" class=" + chr(34) + "keep" + chr(34) if keep else ""}><summary>{esc(title)}</summary>{body}</details>'


# ------------------------------------------------------- operating performance

MEASURE = {"injected": "Injected", "captured": "Captured", "stored": "Recorded as stored", "sequestered": "Sequestered, as defined by the EPA"}


def observation(label: str, value: object, unit: str, measure: str, source: tuple, full: bool = True, qualifier: str = "", shown: str = "") -> dict:
    """One project and period. `value` is in Mt, or None when the source has no figure."""
    return {"label": label, "mt": as_number(value), "unit": unit, "measure": measure, "source": source, "full": full, "qualifier": qualifier, "shown": shown or label}


def register_rows(c, name: str) -> dict[str, float]:
    return {r["year"]: v for r in c.london_annual if name and r["project_name"] == name and (v := as_number(r["actual_stored_mt"])) is not None}


def direct(c, p: dict) -> list[dict]:
    """Figures from the operator or regulator, in time order. The regulator's figures may be the operator's own."""
    out = []
    for r in sorted((r for r in c.operator if r["project_id"] == p["project_id"] and r["measure"] in ("annual_injection", "annual_capture")), key=lambda r: r["period_end"]):
        scale = 1e6 if r["unit"].startswith("t ") else 1
        year = r["period_label"].split(" financial")[0]
        name = r["source_name"] + (f', {r["locator"]}' if r["locator"] else "")
        out.append(observation(year, float(r["value"]) / scale, r["unit"].split()[-1], "captured" if r["measure"] == "annual_capture" else "injected",
                               (name, r["source_url"]), r["full_period"] == "yes", r["qualifier"], r["period_label"]))
    alberta = c.data["alberta-injection"]
    names = {"ca-quest": "Quest", "ca-actl": "Alberta Carbon Trunk Line"}
    out += [observation(r["year"], r["injected_mt"], "CO2", "injected", alberta.source) for r in alberta.rows if r["project"] == names.get(p["project_id"])]
    epa = c.data["epa-storage"]
    out += [observation(r["year"], None if as_number(r["tonnes"]) is None else float(r["tonnes"]) / 1e6, "CO2", "sequestered", epa.source)
            for r in epa.rows if p["epa_facility"] and r["facility_id"] == p["epa_facility"] and r["subpart"] == "RR" and r["measure"] == "sequestered"]
    if p["project_id"] == "no-northern-lights":
        norway = c.data["norway-injection"]
        years = defaultdict(list)
        for r in norway.rows:
            years[r["month"][:4]].append(r)
        for year, rows in sorted(years.items()):
            months = sorted(r["month"] for r in rows)
            full = len(set(months)) == 12
            out.append(observation(year, sum(float(r["tonnes"]) for r in rows) / 1e6, "CO2", "injected", norway.source, full,
                                   shown=year if full else f"{month_year(months[0])} to {month_year(months[-1])}"))
    return out


def series(c, p: dict) -> list[dict]:
    """One value for each period. A repeated figure from the storage register is used only where nothing more direct exists."""
    first = direct(c, p)
    have = {o["label"] for o in first if o["mt"] is not None}
    if any("–" in o["label"] for o in first):  # financial years cannot be mixed with calendar years
        return first
    london = ("London Register of Subsurface CO₂ Storage", c.london["source_url"])
    out = [o for o in first if o["mt"] is not None] + [
        observation(y, v, "CO2", "stored", london) for y, v in register_rows(c, p["london_name"]).items() if y not in have]
    known = {o["label"] for o in out}
    out += [o for o in first if o["mt"] is None and o["label"] not in known]
    return sorted(out, key=lambda o: o["label"])


def designs(c, p: dict) -> dict[str, dict]:
    """Published rates for the project, by the measure they apply to."""
    out = {}
    facility = next((f for f in c.gccsi_operating if f["project_name"] == p["gccsi_name"]), None)
    if facility and as_number(facility["capture_capacity_mtpa"]):
        out["captured"] = {"mt": float(facility["capture_capacity_mtpa"]), "unit": "CO2", "basis": "design", "source": (ed_gccsi(c), c.gccsi["source_url"])}
    if as_number(p["injection_design"]):
        out["injected"] = {"mt": float(p["injection_design"]), "unit": "CO2", "basis": p["injection_basis"], "source": (p["injection_design_source"], p["injection_design_url"])}
    listed = next((r for r in c.capacities if r["project_id"] == p["project_id"] and r["capacity_basis"] == "storage_injection_capacity" and as_number(r["nameplate_mtpa"])), None)
    if listed:
        conditional = "CO2e" in listed["capacity_status"]
        out["injected"] = {"mt": float(listed["nameplate_mtpa"]), "unit": "CO2e" if conditional else "CO2", "basis": "conditional" if conditional else "design", "source": ("", listed["source_url"])}
    return out


def ed_gccsi(c) -> str:
    return f'Global CCS Institute, {c.gccsi["dataset"]}, {month_year(c.gccsi["data_asof"])} data'


BASIS = {"highest reached": "the stated rate is the highest amount reached, not a design rate", "normal operation": "the stated rate describes normal operation, not a design limit",
         "conditional": "the stated rate depends on how much CO₂ is available"}


def utilisation(o: dict | None, design: dict | None) -> tuple[float | None, str]:
    """(ratio, reason for none). Both sides must match in measure, unit and a full year. The ratio is never capped."""
    if not o or o["mt"] is None:
        return None, "no annual figure was found"
    if not design:
        return None, "no design rate was found for the same measure"
    if not o["full"]:
        return None, "the period is not a full year"
    if o["unit"] != design["unit"]:
        return None, "one figure is in CO₂ and the other in CO₂e"
    if design["basis"] != "design":
        return None, BASIS[design["basis"]]
    if o["qualifier"]:
        return None, "the annual figure is approximate"
    return o["mt"] / design["mt"], ""


def latest_of(rows: list[dict]) -> dict | None:
    """The newest full period with a figure, else the newest with any figure."""
    found = [o for o in rows if o["mt"] is not None]
    return next((o for o in reversed(found) if o["full"]), found[-1] if found else None)


def quantity(o: dict) -> str:
    # An approximate figure keeps the precision that its source gives.
    text = f'{o["mt"]:g} Mt' if o["qualifier"] else mt(o["mt"], 2 if abs(o["mt"]) < 10 else 1)
    return f'{o["qualifier"].capitalize() + " " if o["qualifier"] else ""}{text} {"CO₂e" if o["unit"] == "CO2e" else "CO₂"}'


def reconciliation(c) -> list[dict]:
    """The same project and year in two sources. Agreement may only mean that both repeat the operator."""
    out = []
    for p in c.projects_measured:
        listed = {r["year"]: r["actual_stored_mt"] for r in c.london_annual if p["london_name"] and r["project_name"] == p["london_name"]}
        for o in direct(c, p):
            year, value = o["label"][:4], listed.get(o["label"][:4], "")
            if o["mt"] is None or as_number(value) is None or o["measure"] == "captured" or not o["full"] or o["qualifier"]:
                continue
            places = len(value.partition(".")[2])
            gap = round(float(value) - o["mt"], 9)
            same = rounded(o["mt"], places) == rounded(float(value), places)
            out.append({"project": p["name"], "period": o["shown"], "year": year, "direct": o["mt"], "source": o["source"], "register": float(value), "gap": gap, "agrees": same,
                        "unit": o["unit"], "financial": "–" in o["label"]})
    return out


def reconciliation_table(c) -> str:
    rows, found = [], reconciliation(c)
    for name in dict.fromkeys(r["project"] for r in found):
        group = [r for r in found if r["project"] == name]
        shown = sorted((r for r in group if not r["agrees"]), key=lambda r: -abs(r["gap"]))[:2] or [group[-1]]
        agree = sum(r["agrees"] for r in group)
        for r in shown:
            if r["agrees"]:
                why = "The figures agree when rounded to the same precision."
            else:
                why = f'The figures differ by {mt(abs(r["gap"]), 3)}. No explanation was found.'
            if r["financial"]:
                why = "The register lists the operator’s financial-year figure, in CO₂e, under the calendar year in which that year began." if r["agrees"] else why
            rows.append([f'<b>{esc(name)}</b><br>{NOTE.format(f"{agree} of {len(group)} periods agree")}', esc(r["period"]), mt(r["direct"], 3) + f"<br>{NOTE.format(link(r['source']))}",
                         mt(r["register"], 3), why])
    if not rows:
        return ""
    return table(["Project", "Period", "Operator or regulator", "London Register", "Result"], rows, numeric=(2, 3),
                 caption="The same project and period in two sources") + (
        '<p class="source-note">The register is compiled from operator and government reports. Two matching figures can therefore share one origin, and agreement is not independent confirmation. '
        "Each period is counted once in the charts and tables above. The operator or regulator figure is used where both exist.</p>")


def performance_sources(c) -> list[tuple[str, str]]:
    found = {}
    for p in c.projects_measured:
        last = latest_of(series(c, p))
        for s in ([last["source"]] if last else []) + [d["source"] for d in designs(c, p).values() if d["source"][0]]:
            found.setdefault(s, None)
    return list(found)


def cumulative_of(c, p: dict) -> tuple[str, str, tuple] | None:
    rows = [r for r in c.operator if r["project_id"] == p["project_id"] and r["measure"] in ("cumulative_injection", "cumulative_capture")]
    if rows:
        r = max(rows, key=lambda r: (r["period_end"], r["source_date"]))
        value = float(r["value"]) / (1e6 if r["unit"].startswith("t ") else 1)
        what = "captured" if r["measure"] == "cumulative_capture" else "injected"
        return (f'{r["qualifier"].capitalize() + " " if r["qualifier"] else ""}{mt(value)} {"CO₂e" if r["unit"].endswith("CO2e") else "CO₂"} {what}', r["period_label"], (r["source_name"], r["source_url"]))
    values = register_rows(c, p["london_name"])
    if not values:
        return None
    return f"{mt(sum(values.values()))} CO₂ recorded as stored", f"{min(values)}–{max(values)}", ("London Register", c.london["source_url"])


def performance(c) -> str:
    """Observed performance of well-documented projects, with every gap left visible."""
    if not c.projects_measured:
        return ""
    panels, summary, full, yearly, evidence = [], [], [], [], []
    for p in c.projects_measured:
        rows, rates = series(c, p), designs(c, p)
        last = latest_of(rows)
        measure = "captured" if last and last["measure"] == "captured" else "injected"
        ratio, reason = utilisation(last, rates.get(measure))
        share = f'{percent(last["mt"], rates[measure]["mt"])} of the design capture rate' if ratio is not None else f"Not calculated: {reason}"
        if ratio is not None and ratio > 1:
            share += ". This is above 100% and needs review"
        annual = "No verified annual figure" if not last else (
            f'{quantity(last)}<br>{NOTE.format(esc(MEASURE[last["measure"]]) + ", " + esc(last["shown"]) + ("" if last["full"] else ". Partial year, not scaled up"))}')
        total = cumulative_of(c, p)
        capture = mt(rates["captured"]["mt"], 1, True) if "captured" in rates else "Data unavailable"
        injection = "Data unavailable"
        if "injected" in rates:
            d = rates["injected"]
            injection = mt(d["mt"], 1, True) + (" CO₂e" if d["unit"] == "CO2e" else "") + (f'<br>{NOTE.format(esc(BASIS[d["basis"]].capitalize()))}' if d["basis"] in BASIS else "")
        limit = esc(p["constraint"]) + (f'<br>{NOTE.format(source_link(p["constraint_source"], url=p["constraint_url"]))}' if p["constraint_url"] else "")
        sources = [link(last["source"])] if last else []
        sources += [link(total[2])] if total else []
        sources += [link(d["source"]) for d in rates.values() if d["source"][0]]
        name = f'<b>{esc(p["name"])}</b><br>{NOTE.format(esc(p["country"]) + ". " + esc(p["component"]))}'
        full.append([name, capture, injection, annual, f'{total[0]}<br>{NOTE.format(esc(total[1]))}' if total else "Data unavailable", esc(share), limit + (f'<br>{NOTE.format(esc(p["note"]))}' if p["note"] else ""),
                     "; ".join(dict.fromkeys(sources))])
        if int(p["order"]) <= 9:
            summary.append([name, annual, esc(share)])
            panels.append((p, rows))
        yearly += [[esc(p["name"]), esc(o["shown"]), "No figure published" if o["mt"] is None else (f'{float(o["mt"]) * 1e6:,.0f} t' if not o["qualifier"] else quantity(o)),
                    "CO₂e" if o["unit"] == "CO2e" else "CO₂", MEASURE[o["measure"]], "Full" if o["full"] else "Partial", link(o["source"])] for o in rows]
        evidence += [[p["name"], p["country"], p["component"], o["shown"], "" if o["mt"] is None else _sources.plain(o["mt"]), o["qualifier"], o["unit"], MEASURE[o["measure"]],
                      "Full" if o["full"] else "Partial", o["source"][0], o["source"][1]] for o in rows]
    top = max(o["mt"] for _, rows in panels for o in rows if o["mt"] is not None)
    charts = "".join(small_series(p, rows, top) for p, rows in panels)
    missing = " “n/a” means that no figure was published. It does not mean zero." if any(o["mt"] is None for _, rows in panels for o in rows[-8:]) else ""
    gaps = [[f'<b>{esc(g["name"])}</b><br>{NOTE.format(esc(g["country"]))}', esc(g["missing"]), esc(g["next_step"])] for g in c.gaps]
    return (
        '<h3 class="q" id="performance">How much CO₂ have individual projects actually handled?</h3>'
        f'<p>Published annual figures exist for only some projects. The {ed.count_word(len(panels))} below were chosen because an operator, a regulator or the London Register reports them. '
        'They are not a sample of the industry and must not be added to make a world total.</p>'
        f'<details id="performance-chart"><summary>Annual quantities for {ed.count_word(len(panels))} projects (charts)</summary><figure class="chart"><figcaption><b>Annual quantities vary widely between projects and years</b>'
        f'<span>Million tonnes of CO₂ a year, on one scale from 0 to {rounded(top, 1)}. Striped columns are partial years.{missing}</span></figcaption>'
        f'<div class="multiples">{charts}</div></figure></details>'
        + cite(c, "Operating performance of selected projects", performance_sources(c), "Figures are shown as published. CO2CRC calculated a share of design rate only where measure, unit and period match.",
               "Cite operating performance of selected projects")
        + details("Latest annual figure for each project", table(["Project", "Latest full year, or latest figure", "Share of design rate"], summary, caption="Latest annual figure"), "performance-latest", keep=True)
        + details(f"All {len(full)} projects: design rates, quantities, limits and sources", table(
            ["Project", "Design capture rate", "Injection rate", "Latest annual quantity", "Cumulative quantity", "Share of design rate", "Limits and notes", "Sources"], full, wide=True,
            caption="Selected projects only. This is not a worldwide total"), "performance-table")
        + details("Every annual figure, by project", table(["Project", "Period", "Quantity", "Unit", "Measure", "Period covered", "Source"], yearly, numeric=(2,), caption="Annual figures in tonnes, as published")
                  + '<p class="source-note">Captured, injected, stored and sequestered are different measures. Under the US rules, sequestered means CO₂ injected less any that is produced or leaks. '
                  + us_dates(c) + "</p>"
                  + export("performance", "Download the annual figures (CSV)", ["Project", "Country", "Component", "Period", "Quantity (million tonnes)", "Qualifier", "Unit", "Measure", "Period covered", "Source", "Source link"], evidence),
                  "performance-years")
        + details("Where two sources report the same year", reconciliation_table(c), "performance-reconciliation")
        + details("Projects without a verified annual figure", table(["Project", "What is missing", "Next step"], gaps, caption="Gaps in the evidence"), "performance-gaps")
        + '<p class="source-note">Gorgon and Moomba are also shown in <a href="#australia">section 4</a>.</p>')


def columns_of(rows: list[dict], top: float, name: str) -> str:
    recent = rows[-8:]
    marks = [{"label": o["label"].replace("20", "", 1) if "–" in o["label"] else f'’{o["label"][2:]}', "value": o["mt"], "muted": not o["full"],
              "text": "n/a" if o["mt"] is None else "0" if o["mt"] == 0 else str(rounded(o["mt"], 3 if o["mt"] < 0.01 else 2 if o["mt"] < 0.995 else 1)),
              "title": f'{o["shown"]}: {"no figure published" if o["mt"] is None else quantity(o)}'} for o in recent]
    return columns(marks, top, name)


def small_series(p: dict, rows: list[dict], top: float) -> str:
    recent = rows[-8:]
    kinds = ed.join_list(list(dict.fromkeys(MEASURE[o["measure"]].split(",")[0].lower() for o in recent)))
    unit = "CO₂e" if any(o["unit"] == "CO2e" for o in recent) else "CO₂"
    return f'<div class="multiple"><h4>{esc(p["name"])}</h4><p>{esc(kinds.capitalize())}, {unit}</p>{columns_of(rows, top, p["name"])}</div>'


# ----------------------------------------------------------- scale of emissions

def scale_rows(c) -> tuple[list[dict], dict] | None:
    """Capture capacity beside annual emissions. Rows are taken from one report, and the all-stage row already contains the others."""
    budget = c.data["carbon-budget"]
    years = {r["year"]: r for r in budget.rows if as_number(r["fossil_mt"])}
    # A budget ends with a projection for its own year. It stays a projection after New Year, until a newer budget is imported.
    last = getattr(budget, "entry", {}).get("latest_observation") or "9999"
    observed = [y for y in years if y < c.build_date[:4] and y <= last]
    if not observed:
        return None
    base, g = years[max(observed)], c.gccsi["global"]
    both = g["operating_capacity_mtpa"] + g["construction_capacity_mtpa"]
    return [{"scope": s, "mt": v, "share": as_number(v) / float(base["fossil_mt"])} for s, v in (
        ("Operating", g["operating_capacity_mtpa"]), ("Under construction", g["construction_capacity_mtpa"]), ("Operating and under construction", both),
        ("All stages, including operating and under construction", g["pipeline_capacity_mtpa"]))], base


def emissions_scale(c) -> str:
    found = scale_rows(c)
    if not found:
        return ""
    rows, base = found
    asof, total = month_year(c.gccsi["data_asof"]), float(base["fossil_mt"])
    source = c.data["carbon-budget"].source
    from dashboard_charts import emissions
    return (
        '<h3 class="q" id="emissions-scale">How large is CCS compared with global emissions?</h3>' + emissions(c, rows, base, source)
        + f'<p>Global fossil and industrial emissions reached {rounded(total / 1000, 0)} billion tonnes of CO₂ in {base["year"]}. Operating facilities had a combined design capture capacity of {tonnes(rows[0]["mt"], True)} in {asof}. '
        'Actual capture and avoided emissions depend on operating performance, energy use and storage outcomes.</p>'
        '<p class="source-note">Emissions cover fossil fuels, industry and cement production, and exclude land-use change.</p>'
        + carbon_cycle(c, base) + country_context(c))


def carbon_cycle(c, base: dict) -> str:
    source = c.data["carbon-budget"].source
    part = [("Fossil fuels and industry", "fossil_mt", "Emitted"), ("Land-use change", "land_use_mt", "Emitted"), ("Growth in the atmosphere", "atmosphere_mt", "Remained in the air"),
            ("Ocean", "ocean_mt", "Absorbed"), ("Land", "land_mt", "Absorbed"), ("Cement taking up CO₂", "carbonation_mt", "Absorbed")]
    return details(f'Where the world’s CO₂ went in {base["year"]}', table(
        ["Part of the carbon cycle", "Direction", "Amount"], [[esc(n), d, f"{rounded(float(base[k]) / 1000, 1)} billion tonnes"] for n, k, d in part if as_number(base[k]) is not None], numeric=(2,),
        caption=f'Global carbon budget, {base["year"]}')
        + f'<p class="source-note">Source: {link(source)}. These are central estimates. Land-use change and the land and ocean amounts are the least certain, and the parts do not balance exactly. '
        'These natural flows are not geological storage. A remaining carbon budget is not shown, because it depends on a temperature limit, a likelihood and a start date that CO2CRC has not reviewed.</p>', "carbon-cycle")


PILOTS = ("Australia", "United States", "Canada", "Norway", "China", "Japan", "Germany")


def sector_share(mapping: list[dict], sector: str, industry: str, capacity: object, emissions: object, same_country: bool = True, complete: bool = True) -> tuple[float | None, str]:
    """(share, reason for none). A share needs a reviewed match between the inventory sector and the capture facilities."""
    row = next((r for r in mapping if r["edgar_sector"] == sector and r["gccsi_industry"] == industry), None)
    if not row:
        return None, "No reviewed match exists between this sector and this type of facility"
    if row["treatment"] != "match":
        return None, row["reason"]
    if not same_country:
        return None, "The facility and the emissions are in different countries"
    if not complete:
        return None, "The list of facilities is not complete"
    a, b = as_number(capacity), as_number(emissions)
    if a is None or not b:
        return None, "There is no emissions figure to divide by"
    return a / b, ""


def country_context(c) -> str:
    data = c.data["emissions"]
    latest = max((r["year"] for r in data.rows), default="")
    if not latest:
        return ""
    of = {r["country"]: r for r in data.rows if r["year"] == latest}
    capacity, blank = defaultdict(float), defaultdict(int)
    for f in c.gccsi_operating:
        if as_number(f["capture_capacity_mtpa"]):
            capacity[f["country"]] += float(f["capture_capacity_mtpa"])
        else:
            blank[f["country"]] += 1
    rows = []
    for name in PILOTS:
        if name in of:
            r = of[name]
            text = mt(capacity[name], 1, True) if name in capacity else ("No capture capacity published" if blank[name] else "No operating facility listed")
            rows.append([esc(name), mt(r["co2_mt"], 0), text, f'{rounded(float(r["tonnes_per_person"]), 1)} t', f'{rounded(float(r["cumulative_mt"]) / 1000, 1)} billion tonnes'])
    world = of.get("World")
    foot = ["World", mt(world["co2_mt"], 0), mt(c.gccsi["global"]["operating_capacity_mtpa"], 0, True), f'{rounded(float(world["tonnes_per_person"]), 1)} t', f'{rounded(float(world["cumulative_mt"]) / 1000, 0):,} billion tonnes'] if world else None
    norway = {f["industry"]: as_number(f["capture_capacity_mtpa"]) or 0 for f in c.gccsi_operating if f["country"] == "Norway"}
    gas = sum(as_number(f["capture_capacity_mtpa"]) or 0 for f in c.gccsi_operating if f["country"] == "Norway" and f["industry"].startswith("Natural gas"))
    rejected = []
    if "Norway" in of and gas and as_number(of["Norway"].get("cement_mt")):
        cement = as_number(of["Norway"]["cement_mt"])
        rejected.append([f"Norway: gas processing capture capacity of {mt(gas, 1, True)} against cement emissions of {mt(cement)}", "Rejected",
                         esc(sector_share(c.sectors, "Processes", "Natural gas processing / LNG", gas, cement)[1]) + ". Gas processing and cement are different industries."])
        kiln = next((v for k, v in norway.items() if "cement" in k.lower()), 0)
        if kiln:
            rejected.append([f"Norway: cement capture capacity of {mt(kiln, 1, True)} against cement emissions of {mt(cement)}", "Rejected", esc(sector_share(c.sectors, "Processes", "Cement", kiln, cement)[1]) + "."])
    status = c.data["edgar-sectors"].status
    return details("Emissions and capture capacity in selected countries", table(
        ["Country", f"Fossil CO₂ emitted, {latest}", f'Operating capture capacity, {month_year(c.gccsi["data_asof"])}', f"Emissions per person, {latest}", "Emissions since records began"], rows, foot, numeric=(1, 2, 3, 4),
        caption="Two separate quantities. No national percentage is calculated")
        + f'<p class="source-note">Emissions: {link(data.source)}. They are counted where fuel is burned, include cement production, and exclude land use and international aviation and shipping. '
        f'The world total includes aviation and shipping. Capacity: {link((ed_gccsi(c), c.gccsi["source_url"]))}. '
        'It is placed in the country where CO₂ is captured, and some facilities publish none.</p>'
        + (table(["Comparison considered", "Result", "Reason"], rejected, caption="Comparisons that were rejected") if rejected else "")
        + ("<p>A share for one industry needs a matching emissions inventory. The European Commission inventory by sector was not available to CO2CRC for this edition, so no sector share is published.</p>" if status != "updated" else ""),
        "country-emissions")


# ------------------------------------------------------------ storage readiness

def readiness(c) -> str:
    if not c.readiness:
        return ""
    rows, group = [], ""
    for r in sorted(c.readiness, key=lambda r: int(r["order"])):
        if r["group"] != group:
            group = r["group"]
            rows.append([esc(group)])
        amount = "No published total" if not r["amount"] else f'{(r["qualifier"] + " ").capitalize() if r["qualifier"] else ""}{esc(r["amount"])} {esc(r["unit"])}'
        rows.append([f'<b>{esc(r["measure"])}</b><br>{NOTE.format(esc(r["population"]))}', amount, esc(r["target_year"] or "Not stated"), esc(r["meaning"]),
                     source_link(r["source_name"], "", r["source_date"], r["source_url"]) if r["source_url"] else "None"])
    stored = [r for r in c.london_annual if r["country"] == "Italy" and as_number(r["actual_stored_mt"]) is not None]
    if stored:
        last = max(stored, key=lambda r: r["year"])
        rows += [["Operational delivery"], [f'<b>Recorded storage at Ravenna, Italy</b><br>{NOTE.format("The only dedicated project in a member state with an entry in the London Register")}', mt(last["actual_stored_mt"], 3), esc(last["year"]),
                 "A quantity stored in one year, not a capacity", source_link("London Register", url=c.london["source_url"])]]
    sources = list(dict.fromkeys((r["source_name"] + ", " + ed.source_date(r["source_date"]), r["source_url"]) for r in c.readiness if r["source_url"]))
    return (
        '<h3 class="q" id="storage-readiness">Is geological storage infrastructure keeping pace with capture development?</h3>'
        '<p>For the European Union, the published figures describe different things. Targets, applications and expected permits show intent. They do not show how much CO₂ can be stored now.</p>'
        + details(f"European Union: from policy to delivery ({len(rows)} rows)", table(["Measure", "Amount", "By", "What it means", "Source"], rows, numeric=(1,), caption="European Union: from policy to delivery", stack=True))
        + cite(c, "European Union storage readiness", sources + ([("London Register of Subsurface CO₂ Storage", c.london["source_url"])] if stored else []), "The rows cover different groups of projects and are not subtracted from each other.",
               "Cite European Union storage readiness")
        + '<p class="source-note">CO2CRC does not calculate a shortfall. The applications, funded projects and storage sites are different groups. Some projects may appear in more than one row. '
        "Norway is outside the European Union, although it can store CO₂ from member states.</p>" + storage_projects(c))


def storage_projects(c) -> str:
    rows, sources = [], {}
    held = {r["licence"]: r for r in c.data["norway-licences"].rows}
    for s in sorted(c.stores, key=lambda s: int(s["order"])):
        measured = "None. Not yet operating"
        if s["measured_from"] == "norway-injection" and c.data["norway-injection"].rows:
            data = c.data["norway-injection"]
            months = sorted((r for r in data.rows if r["licence"] == s["measured_key"]), key=lambda r: r["month"])
            measured = (f'{sum(float(r["tonnes"]) for r in months):,.0f} t injected<br>{NOTE.format(month_year(months[0]["month"]) + " to " + month_year(months[-1]["month"]) + ". " + link(data.source))}')
            sources.setdefault(data.source)
        elif s["measured_from"] == "london":
            values = register_rows(c, s["measured_key"])
            measured = f'{mt(values[max(values)], 3)} recorded as stored<br>{NOTE.format(max(values) + ". " + source_link("London Register", url=c.london["source_url"]))}' if values else "Not found"
        elif s["measured_from"]:
            measured = "Data unavailable"
        permit = esc(s["permit"])
        if s["measured_key"] in held:
            permit += f'<br>{NOTE.format("Valid " + long_date(held[s["measured_key"]]["valid_from"]) + " to " + long_date(held[s["measured_key"]]["valid_to"]))}'
        if s["permit_url"]:
            permit += f'<br>{NOTE.format(source_link(s["permit_source"], url=s["permit_url"]))}'
            sources.setdefault((s["permit_source"], s["permit_url"]))
        sources.setdefault((s["announced_source"], s["announced_url"]))
        rows.append([f'<b>{esc(s["name"])}</b><br>{NOTE.format(esc(s["country"]) + ". " + esc(s["stage"]))}',
                     f'{(s["qualifier"] + " ").capitalize() if s["qualifier"] else ""}{mt(s["announced_mtpa"], 1, True)}<br>{NOTE.format(source_link(s["announced_source"], "", s["announced_date"], s["announced_url"]))}',
                     permit, measured, esc(s["note"])])
    if not rows:
        return ""
    active = [r for r in held.values() if r["active"] == "yes"]
    return ('<h3 class="q" id="storage-projects">What has been announced, permitted and measured in Norway?</h3>'
            + details(f"{len(rows)} Norwegian storage projects compared", table(["Storage project", "Announced rate", "Permission", "Measured", "Scope"], rows, caption="Announced rates, permits and measured quantities are different things", stack=True))
            + cite(c, "Norwegian storage projects", list(sources) + [("London Register of Subsurface CO₂ Storage", c.london["source_url"])], "", "Cite Norwegian storage projects")
            + (f'<p class="source-note">The Directorate lists {len(active)} active CO₂ storage licences, of which {sum(r["kind"].startswith("Exploitation") for r in active)} {ed.plural(sum(r["kind"].startswith("Exploitation") for r in active), "is an exploitation licence", "are exploitation licences")}. '
               "The others allow exploration only. A licence does not establish that CO₂ is being injected.</p>" if active else ""))


def one_per_project(rows: list[dict]) -> dict[str, dict]:
    """Projects under every name they have used. A renamed project or a new phase never becomes a second project."""
    seen, out = {}, {}
    for r in rows:
        names = {r["name"].casefold(), *(n.strip().casefold() for n in r["aliases"].split(";") if n.strip())}
        key = r["parent_id"] or next((seen[n] for n in names if n in seen), r["storage_id"])
        for n in names:
            seen.setdefault(n, key)
        out.setdefault(key, r)
    return out


# ---------------------------------------------------------- Australia, funding

def safeguard(c) -> str:
    data, credits = c.data["cer-safeguard"], c.data["cer-credits"]
    if not data.rows:
        return ""
    def n(value: str) -> str:
        return "Not published" if as_number(value) is None else f"{as_number(value):,.0f}"
    rows = [[f'<b>{esc(r["facility"])}</b><br>{NOTE.format(esc(ed.display_name(r["emitter"].title().replace("Pty Ltd", "Pty Ltd"))))}', esc(r["period"]), n(r["covered_emissions"]), n(r["baseline"]), n(r["accus_surrendered"]),
             n(r["smcs_issued"]), n(r["net_emissions"])] for r in data.rows]
    text = ""
    for r in credits.rows:
        text += (f'<p>The {esc(r["project"])} has also been issued {n(r["credits_issued"])} Australian carbon credit units ({esc(r["issued_in"].split(":")[0])}). '
                 f'It was registered on {long_date(r["registered"])}. Source: {link(credits.source)}. A credit is issued under a method with its own deductions, so the number of credits is not the amount of CO₂ injected.</p>')
    return ('<h3 class="q" id="safeguard">Emissions of the facilities that host Gorgon and Moomba</h3>'
            '<p>The Safeguard Mechanism sets a limit, called a baseline, on the emissions of large facilities. The figures cover the whole gas facility and not only its CCS project.</p>'
            + details("Safeguard position of both facilities", table(["Facility", "Compliance year", "Covered emissions", "Baseline", "ACCUs surrendered", "SMCs issued", "Net emissions"], rows, numeric=(2, 3, 4, 5, 6), caption="Tonnes of CO₂e, except credits. One credit represents one tonne of CO₂e", stack=True))
            + cite(c, "Safeguard position of the facilities that host Gorgon and Moomba", [data.source, credits.source], "", "Cite Safeguard facility data")
            + '<p class="source-note">ACCUs are Australian carbon credit units. SMCs are Safeguard Mechanism credits, issued when emissions are below the baseline. Neither measures CO₂ stored. '
            f"{esc(next_due(c, 'cer-safeguard'))}</p>" + (details("Credits issued to CCS projects", text) if text else ""))


def us_awards(c) -> str:
    data = c.data["us-awards"]
    awards = {r["award_id"]: r for r in data.rows}
    rows, sheet, unknown, groups = [], [], 0, defaultdict(list)
    for s in c.awards:
        if s["award_id"] in awards:
            groups[s["group"]].append((s, awards[s["award_id"]]))
    for group, items in groups.items():
        rows.append([esc(group)])
        for s, a in sorted(items, key=lambda x: -(as_number(x[1]["obligated_usd"]) or 0)):
            paid = as_number(a["outlaid_usd"])
            unknown += paid is None
            rows.append([f'<b>{esc(s["project"])}</b><br>{NOTE.format(source_link("Award " + s["award_id"], url=a["url"]))}', ed.amount_text(a["obligated_usd"], "USD") or "Not reported",
                         "Not reported" if paid is None else ed.amount_text(paid, "USD"), "Unknown" if paid is None else percent(paid, a["obligated_usd"])])
            sheet.append([group, s["project"], s["award_id"], ed.display_name(a["recipient"]), a["obligated_usd"], a["outlaid_usd"], a["start"], a["end"], a["url"], s["note"]])
    if not rows:
        return ""
    big = max((x for g in groups.values() for x in g if as_number(x[1]["outlaid_usd"]) is not None), key=lambda x: as_number(x[1]["obligated_usd"]))
    return ('<h3 class="q" id="us-awards">How much of the US funding has been paid out?</h3>'
            f'<p>An obligation is money the US Government has legally committed. An outlay is money it has paid. For example, the {esc(big[0]["project"])} award has {ed.amount_text(big[1]["obligated_usd"], "USD")} obligated and '
            f'{ed.amount_text(big[1]["outlaid_usd"], "USD") if as_number(big[1]["outlaid_usd"]) else "no outlays"} reported.</p>'
            + details(f"{sum(len(g) for g in groups.values())} reviewed US awards: obligated and paid", table(["Project", "Obligated", "Paid out", "Share paid"], rows, numeric=(1, 2, 3), caption="Reviewed federal awards, in US dollars")
                      + f'<p class="source-note">Source: {link(data.source)}, read on {long_date(data.entry["last_successful_check"])}. Outlays can lag by some months. '
                      f'{ed.count_word(unknown).capitalize()} {ed.plural(unknown, "award has", "awards have")} no outlay reported, which is unknown and not zero. Amounts are balances to date, and later changes replace earlier ones. '
                      "The list leaves out awards to subcontractors, which are part of these amounts. The two largest air capture hubs were not found in the database and appear only as announced ceilings.</p>"
                      + export("us-awards", "Download these awards (CSV)", ["Group", "Project", "Award number", "Recipient", "Obligated (US$)", "Paid out (US$)", "Start", "End", "Source link", "Note"], sheet), "us-awards-list")
            + cite(c, "US federal awards for carbon management", [data.source], "Obligations and outlays are separate and are not added to programme limits.", "Cite US award payments"))


SCOPE = {"capture for storage": "Capture for storage", "transport or storage": "Transport or storage", "storage and use": "Both storage and use", "use of CO₂": "Use of CO₂", "not stated": "Storage or use not stated"}
ENDED = ("Terminated", "Withdrawn")


def eu_projects(c) -> str:
    data = c.data["eu-innovation-fund"]
    if not data.rows:
        return ""
    live = [r for r in data.rows if not r["status"].startswith(ENDED)]
    ended = [r for r in data.rows if r["status"].startswith(ENDED)]
    labels = {**SCOPE, **{r["scope"]: r["scope"][:1].upper() + r["scope"][1:] for r in data.rows if r["scope"] not in SCOPE}}
    order = [k for k in labels if any(r["scope"] == k for r in live)]
    summary = []
    for k in order:
        group = [r for r in live if r["scope"] == k]
        known = [as_number(r["grant_eur"]) for r in group if as_number(r["grant_eur"]) is not None]
        signed = sum(r["status"] == "Ongoing" for r in group)
        summary.append([esc(labels[k]), str(signed), str(len(group) - signed), f'{ed.amount_text(sum(known), "EUR")}<br>{NOTE.format(f"from {len(known)} of {len(group)}")}' if known else "Not published"])
    listed = [[f'<b>{esc(r["project"])}</b><br>{NOTE.format(esc(r["country"]))}', esc(r["technology"] or r["sector"]), esc(r["status"]), ed.amount_text(r["grant_eur"], "EUR") or "Not published",
               esc(r["entry_into_operation"][:4] or "Not stated"), source_link("Project sheet", url=r["url"]) if r["url"] else "No link available"] for r in sorted(data.rows, key=lambda r: (r["status"].startswith(ENDED), r["scope"], r["project"]))]
    sheet = [[r["project_number"], r["project"], r["country"], r["sector"], labels[r["scope"]], r["status"], r["grant_eur"], r["entry_into_operation"], r["url"]] for r in data.rows]
    return ('<h3 class="q" id="eu-projects">Which CCS projects does the EU Innovation Fund support?</h3>'
            f'<p>The Fund lists {len(live)} current projects that capture, move, store or use CO₂. {ed.count_word(len(ended)).capitalize()} others have been terminated or withdrawn and are not counted. '
            'A grant is the most that can be paid if a project meets its conditions. The published lists do not show payments.</p>'
            + table(["Purpose", "Agreement signed", "Invited to sign", "Maximum grants"], summary, numeric=(1, 2, 3), caption="Current Innovation Fund projects, by purpose", stack=True)
            + cite(c, "EU Innovation Fund projects for CCS", [data.source], "CO2CRC read the purpose of each project from its sheet.", "Cite EU Innovation Fund projects")
            + '<p class="source-note">The grants come out of the Fund and are not added to its total or to any programme limit. Some projects include work that is not CCS, and their whole grant is shown. '
            "Grants cover only part of a project’s cost. The rest cannot be read as private investment.</p>"
            + details(f"All {len(data.rows)} projects", table(["Project", "Technology", "Status", "Maximum grant", "Planned start", "Source"], listed, numeric=(3,), wide=True, stack=True, caption="Innovation Fund projects that involve CO₂ capture, transport, storage or use")
                      + export("eu-projects", "Download these projects (CSV)", ["Project number", "Project", "Country", "Sector", "Purpose", "Status", "Maximum grant (€)", "Planned start", "Source link"], sheet), "eu-projects-list"))


# ----------------------------------------------------------------- map section

def nearby(c) -> str:
    data = c.data["epa-nearby"]
    if not data.rows:
        return ""
    year = data.rows[0]["year"]
    around = [r for r in data.rows if float(r["kilometres"]) > 0]
    bands = [[f"Within {b} km", str(len(g)), mt(sum(float(r["co2_tonnes"]) for r in g) / 1e6)] for b in (50, 100, 200)
             if (g := [r for r in around if float(r["kilometres"]) <= b])]
    listed = [[f'<b>{esc(ed.display_name(r["facility"]))}</b><br>{NOTE.format(esc(r["state"]))}', f'{rounded(float(r["kilometres"]), 0)} km', mt(float(r["co2_tonnes"]) / 1e6, 2)] for r in around[:12]]
    return ('<h3 class="q" id="nearby">Industrial facilities near identified CO₂ infrastructure</h3>'
            f'<p>This is a trial for one storage site, at Decatur in Illinois. It counts other facilities that reported direct CO₂ emissions of at least 100,000 tonnes in {year}. '
            'Being close does not mean that a facility could use the site. Distance says nothing about pipeline routes, spare capacity, cost, demand or permits.</p>'
            + details(f"Facilities within 200 km ({len(bands)} distances)", table(["Straight-line distance", "Facilities", f"Reported CO₂ emissions, {year}"], bands, numeric=(1, 2), caption="Each row includes the facilities in the row above"))
            + cite(c, "Industrial facilities near the Decatur storage site", [data.source], "CO2CRC calculated straight-line distances from the coordinates that facilities report.", "Cite facilities near the Decatur storage site")
            + details("The nearest facilities", table(["Facility", "Distance", f"CO₂ emissions, {year}"], listed, numeric=(1, 2), caption="The 12 nearest facilities")
                      + f'<p class="source-note">Source: {link(data.source)}. Positions are those reported for each facility, not the centre of a state or country. The source plant at Decatur is left out.</p>', "nearby-list"))


# --------------------------------------------------------------------- research

def research(c) -> str:
    out = []
    if c.papers:
        groups = defaultdict(list)
        for p in c.papers:
            groups[p["evidence_label"]].append(p)
        rows = []
        for label, items in groups.items():
            rows.append([f"Evidence type: {esc(label.lower())}"])
            for p in sorted(items, key=lambda p: p["published"], reverse=True):
                coverage = [r for r in c.fresh if r.get("id") in ed._ids(p["event_ids"])]
                news = "".join(f'<br>News coverage: {source_link(c.library.publisher(r) or "Read the article", url=r.get("url") or c.crosswalk.get(r["id"], {}).get("item_url", ""))}' for r in coverage)
                rows.append([f'<span class="source-title">{esc(p["title"])}</span><br>{NOTE.format(esc(p["authors"]) + ". " + esc(p["affiliations"]))}',
                             f'{esc(p["finding"])}.<br>{NOTE.format("Method: " + esc(p["method"]) + ".")}', f'{esc(p["limitation"])}.' + (f'<br>{NOTE.format("Relevance to CO2CRC: " + esc(p["relevance_to_co2crc"]) + ".")}' if p["relevance_to_co2crc"] else ""),
                             source_link(p["journal"], "", p["published"], p["source_url"]) + f'{NOTE.format("<br>DOI " + esc(p["doi"]) + "<br>Read as: " + esc(p["basis"].lower().replace(". ", "; ")) + ".<br>" + esc(p["status"]) + "." + news)}'])
        out.append('<h3 class="q" id="research-evidence">What does recent research show?</h3>'
                   '<p>Each paper is listed with the type of evidence it offers. A simulation shows what a model predicts. A field observation shows what happened at one site.</p>'
                   + details(f"{len(c.papers)} reviewed papers", table(["Paper", "Main finding", "Limits", "Source"], rows, caption="Reviewed research papers", stack=True))
                   + cite(c, "Reviewed research papers", [(f'{p["authors"]} ({p["published"][:4]}). {p["title"]}. {p["journal"]}', "https://doi.org/" + p["doi"]) for p in c.papers], "", "Cite reviewed research papers"))
    if c.reviews:
        out.append(details(f"{len(c.reviews)} technical reports", table(
            ["Report", "Main finding", "Limits", "Where to find it"],
            [[f'<b>{esc(r["title"])}</b><br>{NOTE.format(esc(r["prepared_by"]))}', esc(r["finding"]) + "." + f'<br>{NOTE.format(esc(r["kind"]))}', esc(r["limitation"]) + ".",
              source_link(r["locator"], "", r["published"], r["source_url"])] for r in c.reviews], caption="Reports from the IEA Greenhouse Gas R&D Programme (IEAGHG)", stack=True), "technical-reports"))
    patents = [r for r in c.data["ccs-patents"].rows if as_number(r["patents"]) is not None]
    if patents:
        # Applications are published long after they are filed, so the newest years always look low.
        complete = [r for r in patents if int(r["year"]) <= int(c.build_date[:4]) - 3]
        last = max(complete, key=lambda r: r["year"])
        source = c.data["ccs-patents"].source
        out.append(details("Patents for carbon capture and storage", f'<p>The series counts {int(float(last["patents"])):,} patents for {last["year"]}, the latest year that is likely to be complete. '
                           'It is historical evidence of research activity. It does not show that a technology works or is in use.</p>'
                           + table(["Year", "Patents worldwide"], [[r["year"], f'{int(float(r["patents"])):,}' + ("" if r in complete else f'<br>{NOTE.format("Incomplete")}')] for r in patents[-10:]], numeric=(1,), caption="Patents for carbon capture and storage")
                           + f'<p class="source-note">Source: {link(source)}. The provider counts patents by year. Counts for recent years rise later because applications are published after a delay.</p>', "patents"))
    return "".join(out)


# ------------------------------------------------------------- source freshness

OUTCOME = {"updated": "Updated", "no change": "Checked, no change", "metadata only": "Checked, no change to figures", "delayed release": "The publisher has delayed its release",
           "access restricted": "Not available to CO2CRC", "access failure": "Could not be reached. The last accepted copy is used", "invalid schema": "The format changed. The last accepted copy is used",
           "rejected": "A new copy failed the checks. The last accepted copy is used", "unavailable": "Not available"}


def freshness(c) -> str:
    rows = []
    for key, d in c.data.items():
        if key == "research-queue":  # a reading list for CO2CRC, not a published dataset
            continue
        if not d.entry and d.status != "access restricted":
            continue
        entry = d.entry
        seen = entry.get("latest_observation") or ""
        when = ed.source_date(seen) if seen[:2] == "20" and len(seen) in (4, 7, 10) and "–" not in seen else seen
        rows.append([link(d.source), esc(when) or "None", long_date(entry["last_successful_check"]) if entry.get("last_successful_check") else "Never",
                     esc(OUTCOME.get(d.status, d.status))])
    return details(f"{len(rows)} other datasets: latest figures and last successful check", table(["Dataset", "Latest period or date", "Last successful check", "Result"], rows, caption="Datasets that CO2CRC reads directly") +
                   '<p class="source-note">A check that finds nothing new does not count as a CCS development.</p>', "dataset-checks") if rows else ""
