#!/usr/bin/env python3
"""The charts, drawn by one renderer in semantic HTML.

Each chart opens with a finding from dashboard_findings.py and follows the layout in dashboard_figure.py. The chart,
table, download and saved image are filled from the same rows. Bars start at zero, there is one scale in each chart, and
a missing value is never drawn, listed or saved as zero.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date
from math import fsum

import dashboard_editorial as ed
import _funding as funding
import dashboard_figure as figures
import dashboard_findings as find
import storage_comparison as compared
from dashboard_design import cite, export, table
from dashboard_editorial import as_number, count_word, esc, long_date, month_year, mt, percent, plural, rounded, source_link, tonnes
from dashboard_figure import Plot, bars, change, figure, keys, stack, windows, years_plot  # noqa: F401

GCCSI = "Global CCS Institute"
FILL = {"dedicated": "f-blue", "associated": "f-coral", "eor": "f-teal"}


# ------------------------------------------------------------------- history

ORIGINAL, RESTATED = "As originally published", "Restated on a consistent basis"
STAGES = ("operating", "construction", "advanced", "early")


def on_basis(c, series: str, basis: str = "") -> dict[str, dict]:
    """One row per period. Without a basis, the newest report that gives the period is used."""
    found = {}
    for r in sorted((r for r in c.history if r["series"] == series and basis in ("", r["basis"])), key=lambda r: r["report_edition"]):
        found[r["period"]] = r
    return found


def stages(c, period: str, basis: str = "") -> dict[str, dict]:
    """The published stages of one year. They do not overlap: each facility is counted in one of them."""
    return {s: r[period] for s in STAGES if period in (r := on_basis(c, s, basis))}


def consistent_years(c) -> list[str]:
    """Years whose four stages add up to the newest published total. A year whose total was revised without a new split is left out."""
    totals = on_basis(c, "all-stages")
    out = []
    for period in sorted(on_basis(c, "operating")):
        now = stages(c, period)
        if len(now) == len(STAGES) and period in totals and abs(sum(float(r["capacity_mtpa"]) for r in now.values()) - float(totals[period]["capacity_mtpa"])) <= 0.5:
            out.append(period)
    return out


def history_sources(c, periods: set | None = None) -> list[tuple[str, str]]:
    from dashboard_library import Ref
    found = {}
    for r in c.history:
        if periods is None or r["period"] in periods:
            found.setdefault((r["source_name"] + ", " + r["locator"], r["source_url"]), Ref.of(r["source_name"] + ", " + r["locator"], r["locator"]))
    return [(ref, url) for (_, url), ref in found.items()]


def report_links(rows: list[dict]) -> str:
    """The reports behind some rows, each named once and linked."""
    found = dict.fromkeys((r["source_name"].replace(GCCSI + ", ", ""), r["locator"], r["source_url"]) for r in rows)
    return f"{GCCSI}: " + "; ".join(source_link(f"{name}, {where}", url=url) for name, where, url in found)


def counted(value: str) -> str:
    """The date of an observation, as precisely as the report gives it."""
    return long_date(value) if len(value) == 10 else month_year(value) if len(value) == 7 else value


def intervals(c) -> list[dict]:
    """The change between each pair of successive counts. An interval that is not about a year is never called one."""
    out, years = [], consistent_years(c)
    for a, b in zip(years, years[1:]):
        x, y = stages(c, a)["operating"], stages(c, b)["operating"]
        days = (date.fromisoformat(y["observation_date"]) - date.fromisoformat(x["observation_date"])).days if len(x["observation_date"]) == len(y["observation_date"]) == 10 else 365 * (int(b) - int(a))
        out.append({"from": a, "to": b, "label": f"{a}–{b[2:] if a[:2] == b[:2] else b}", "annual": 330 <= days <= 400, "start": x["observation_date"], "end": y["observation_date"],
                    "facilities": (float(x["facilities"]), float(y["facilities"])), "capacity": (float(x["capacity_mtpa"]), float(y["capacity_mtpa"]))})
    return out


def prepare(c, pair: list[dict] | None) -> None:
    """Works out the findings that lead the page, before any section is written."""
    if pair:
        find.growth(c, pair)
    now, total = stages(c, c.gccsi["edition"]), float(c.gccsi["global"]["pipeline_capacity_mtpa"])
    if complete_stages(c, now, total):
        find.unbuilt(c, now, total)
    rows = storage_series(c)
    if any(r["total"] is not None for r in rows):
        find.storage_trend(c, rows)
    find.payments(c)


def complete_stages(c, now: dict, total: float) -> bool:
    """The stages are used only when they come from the report in use and add up to its own total."""
    return len(now) == 4 and abs(sum(float(r["capacity_mtpa"]) for r in now.values()) - total) <= 0.5 and float(now["operating"]["capacity_mtpa"]) == float(c.gccsi["global"]["operating_capacity_mtpa"])


def growth(c, pair: list[dict], sources: list) -> str:
    """The latest annual change in facilities and capacity, on one percentage scale."""
    import dashboard_design as design
    from dashboard_opening import calculation
    f = find.growth(c, pair)
    was, now = month_year(c.gccsi["previous_edition"]["data_asof"]), month_year(c.gccsi["data_asof"])
    items = [{**i, "text": design.signed(i["change"])} for i in pair]
    return figure(
        c, "growth", f["headline"], f["subtitle"], change(items, design.change_bars(pair)), f["text"], f["limit"],
        source_link(f'{GCCSI}, {c.gccsi["previous_edition"]["edition"]} report summary', url=c.gccsi["previous_edition"].get("source_url") or "") + " and " + source_link(c.gccsi["edition"] + " report", url=c.gccsi["source_url"]) + ". Calculation by CO2CRC.",
        ["Measure", was, now, "Change"], [[i["name"], f'{i["old"]:g}{i["unit"]}', f'{i["new"]:g}{i["unit"]}', i["text"]] for i in items], sources, calculation(pair), numeric=(1, 2, 3),
        named=f"Change in operating facilities and capture capacity, {was} to {now}", raw=[[i["name"], i["old"], i["new"], repr(100 * i["change"])] for i in items], raw_head=["Measure", was, now, "Change (%)"],
        described="Two horizontal bars that both start at zero. " + "; ".join(f'{i["name"]}: {i["values"]}, {i["text"]}' for i in items) + ".")


def deployment_trend(c) -> str:
    """What the counts show, and what they are too few to show. Every word follows from the recorded values."""
    steps = intervals(c)
    if not steps:
        return ""
    first, last = steps[0], steps[-1]
    sites, amount = (first["facilities"][0], last["facilities"][1]), (first["capacity"][0], last["capacity"][1])
    n = len(steps) + 1
    out = [f'<p>Between {first["from"]} and {last["to"]}, the reported number of operating CCS facilities {ed.multiple(sites[1], sites[0])}. Over the same period, annual design capture capacity {ed.moved(amount[1], amount[0])}'
           + (f", from {amount[0]:g} to {amount[1]:g} million tonnes" if amount[0] != amount[1] else "") + f'. {count_word(n).capitalize()} {"annual " if all(s["annual"] for s in steps) and n > 2 else ""}observations are insufficient to determine whether this represents a sustained trend.</p>']
    head = ["Indicator", *(s["label"] for s in steps)]
    facts = [["Net change in reported operating facilities", *(ed.signed_number(s["facilities"][1] - s["facilities"][0]) for s in steps)],
             ["Growth in reported facility count", *(ed.growth_at(s["facilities"][1], s["facilities"][0], 0) for s in steps)],
             ["Net change in operating design capture capacity", *(ed.signed_number(s["capacity"][1] - s["capacity"][0], 1, "Mt/year") for s in steps)],
             ["Growth in operating design capture capacity", *(ed.growth_at(s["capacity"][1], s["capacity"][0], 1) for s in steps)]]
    def exact(pair: tuple[float, float]) -> str:
        return repr(100 * (pair[1] / pair[0] - 1)) if pair[0] else ""  # no percentage from a zero base
    full = [[r[0], *v] for r, v in zip(facts, ([s["facilities"][1] - s["facilities"][0] for s in steps], [exact(s["facilities"]) for s in steps],
                                               [s["capacity"][1] - s["capacity"][0] for s in steps], [exact(s["capacity"]) for s in steps]))]
    odd = [s for s in steps if not s["annual"]]
    note = ("A net change can reflect new facilities, closures, revised classifications or newly recorded sites, so it is not a count of openings. "
            + ("".join(f'The {s["label"]} interval is not a year, from {counted(s["start"])} to {counted(s["end"])}. ' for s in odd))
            + "Percentages are calculated from the published whole numbers and rounded once, with halves rounded up.")
    years = {s["from"] for s in steps} | {steps[-1]["to"]}
    out.append("<details><summary>Change between the reported counts</summary>" + table(head, [[esc(x) for x in r] for r in facts], caption="Change between the reported counts", numeric=tuple(range(1, len(head))))
               + f'<p class="source-note">{note}</p><div class="tools">' + export("deployment-change", "Download this table (CSV)", head, full)
               + cite(c, f'Change in operating facilities and capture capacity, {first["from"]}–{last["to"]}', history_sources(c, years),
                      " ".join(f'{s["label"]}: ({s["facilities"][1]:g} − {s["facilities"][0]:g}) ÷ {s["facilities"][0]:g} facilities, ({s["capacity"][1]:g} − {s["capacity"][0]:g}) ÷ {s["capacity"][0]:g} Mt/year.' for s in steps),
                      "Cite change between the reported counts") + "</div></details>")
    return "".join(out)


def deployment_history(c) -> str:
    """The reports that can be compared, side by side, on the newest basis the institute has published."""
    periods = consistent_years(c)
    if len(periods) < 2:
        return ""
    by = {p: stages(c, p) for p in periods}
    panels = (("Operating facilities", "operating", "facilities", "Number of facilities", "f-blue"), ("Operating capture capacity", "operating", "capacity_mtpa", "Million tonnes of CO₂ a year", "f-blue"),
              ("Capture capacity under construction", "construction", "capacity_mtpa", "Million tonnes of CO₂ a year", "f-mid"))
    plot, rows, blocks = [], [], []
    for title, series, field, unit, fill in panels:
        values = [float(by[p][series][field]) for p in periods]
        drawn = years_plot([{"year": p, "text": f"{v:g}", "title": f"{counted(by[p][series]['observation_date'])}: {v:g}", "parts": [(fill, v)], "missing": False} for p, v in zip(periods, values)], max(values), set(periods))
        plot.append(f"<div><h4>{esc(title)}</h4><p class=\"source-note\">{esc(unit)}</p>{drawn.html}</div>")
        blocks.append({**drawn.blocks[0], "name": title, "unit": unit})
        rows.append([title, unit, *(f"{v:g}" for v in values)])
    used = [by[p][s] for p in periods for s in ("operating", "construction")]
    earlier = [p for p in on_basis(c, "operating") if p < periods[0]]
    gap = ""
    if earlier:
        p = max(earlier)
        was, total = stages(c, p, ORIGINAL)["operating"], on_basis(c, "all-stages")[p]
        gap = (f' The {p} report counted {was["facilities"]} operating facilities with {was["capacity_mtpa"]} Mt/year. The institute later revised its {p} total to {total["capacity_mtpa"]} Mt/year without a new split by stage, so {p} is not joined to this series.')
    f = find.additions(c, intervals(c), by, periods)
    return figure(
        c, "history", f["headline"], f["subtitle"] + " Each panel has its own unit and starts at zero.", Plot(f'<div class="trio">{"".join(plot)}</div>', [{"k": "row", "blocks": blocks}]), f["text"], f["limit"], report_links(used) + ".",
        ["Measure", "Unit", *periods], rows, history_sources(c, set(periods)), f["calculation"] + " " + restated_note(c, periods), numeric=tuple(range(2, 2 + len(periods))),
        described="; ".join(f"{r[0]}: " + ", ".join(f"{v} in {p}" for v, p in zip(r[2:], periods)) for r in rows) + ". Every panel starts at zero.",
        named=f"Operating facilities and capture capacity, {periods[0]}–{periods[-1]}",
        detail=f'<details class="how"><summary>How these counts were compared</summary><p>Counted on {ed.join_list([counted(by[p]["operating"]["observation_date"]) for p in periods])}. {restated_note(c, periods)}{gap}</p></details>')


def restated_note(c, periods: list[str]) -> str:
    """Whether the values first published for each year still stand in the report that followed."""
    again = [p for p in periods if stages(c, p, RESTATED) and stages(c, p, ORIGINAL)]
    changed = [p for p in again if any(stages(c, p, RESTATED)[s][k] != stages(c, p, ORIGINAL)[s][k] for s in ("operating", "construction") for k in ("facilities", "capacity_mtpa"))]
    same = [p for p in again if p not in changed]
    out = []
    if same:
        next_report = ed.join_list([stages(c, p, RESTATED)["operating"]["report_edition"] for p in same])
        out.append(f'The {ed.join_list(same)} values were restated in the {next_report} {"reports" if len(same) > 1 else "report"} and are the same as first published.')
    if changed:
        out.append(f'The {ed.join_list(changed)} values shown are those restated in the following report.')
    return " ".join(out)


def published_and_restated(c) -> str:
    """Every stage of every report, on both bases, with the reason where one was given."""
    found = [r for r in c.history if r["series"] in STAGES]
    if not found:
        return ""
    label = {"operating": "Operating", "construction": "Under construction", "advanced": "Advanced development", "early": "Early development"}
    head = ["Year", "Stage", "Basis", "Facilities", "Capture capacity (Mt/year)", "Report", "Difference from first publication"]
    order = sorted(found, key=lambda r: (r["period"], STAGES.index(r["series"]), r["report_edition"]))
    rows = [[r["period"], label[r["series"]], r["basis"], r["facilities"], r["capacity_mtpa"], f'{r["report_edition"]}, {r["locator"]}', r["revision"] or "First publication"] for r in order]
    return (table(head, [[esc(x) for x in r] for r in rows], caption="Facilities and capture capacity as first published and as restated", numeric=(3, 4), stack=True)
            + '<div class="tools">' + export("history-basis", "Download both series (CSV)", ["Year", "Counted on", "Stage", "Basis", "Facilities", "Capture capacity (Mt/year)", "Report", "Locator", "Source", "Difference from first publication"],
                     [[r["period"], r["observation_date"], label[r["series"]], r["basis"], r["facilities"], r["capacity_mtpa"], r["report_edition"], r["locator"], r["source_url"], r["revision"] or "First publication"] for r in order])
            + cite(c, "Facilities and capture capacity as first published and as restated", history_sources(c, {r["period"] for r in found}), "", "Cite both series") + "</div>"
            + '<p class="source-note">Reports before 2023 are not included. Their stages or their measure of capacity differ, and CO2CRC has not reconciled them.</p>')


def pipeline_history(c) -> str:
    rows = [r for _, r in sorted(on_basis(c, "all-stages").items())]
    if len(rows) < 6:
        return ""
    value = {r["period"]: float(r["capacity_mtpa"]) for r in rows}
    years = list(value)
    first, last, low = years[0], years[-1], min(value, key=value.get)
    revised = [r for r in rows if r["revision"] and not r["revision"].startswith("Same")]
    cols = [{"year": y, "text": f"{v:g}", "title": f"{y}: {v:g} Mt/year at every stage", "parts": [("f-mid", v)], "missing": False} for y, v in value.items()]
    since = [value[y] for y in years[years.index(low):]]
    if low == last:
        course = f"Stated capacity was lowest in {low}, at {value[low]:g} Mt/year."
    else:
        course = (f"Stated capacity was lowest in {low}, at {value[low]:g} Mt/year" + (f", and has risen every year since, to {value[last]:g} Mt/year in {last}." if all(x < y for x, y in zip(since, since[1:]))
                  else f". It was {value[last]:g} Mt/year in {last}, " + ("higher than" if value[last] > value[years[-2]] else "lower than" if value[last] < value[years[-2]] else "the same as") + f" the {value[years[-2]]:g} Mt/year of {years[-2]}."))
    prior = years[-2]
    verb = "rose" if value[last] > value[prior] else "fell"
    head = f"Capacity across all stages {verb} from {value[prior]:g} to {value[last]:g} million tonnes per year in the latest year." if value[last] != value[prior] else f"Capacity across all stages was unchanged at {value[last]:g} million tonnes per year in the latest year."
    return figure(
        c, "history-pipeline", head, f"Capture capacity at every stage worldwide, from early development to operation, {first}–{last}, million tonnes of CO₂ a year.",
        years_plot(cols, max(value.values()), {first, low, last} | {r["period"] for r in revised}), course + " The series adds proposals to facilities that exist, so it cannot show how much capacity entered operation.",
        "Most of this capacity is proposed and does not exist yet.", report_links(rows) + "." + (" " + " ".join(f'The {r["period"]} value was {r["revision"][:1].lower() + r["revision"][1:]}.' for r in revised) if revised else ""),
        ["Year of report", "Capacity at every stage (Mt/year)", "Facilities", "Revision"], [[r["period"], f'{value[r["period"]]:g}', r["facilities"] or "Not stated in this source", r["revision"] or "None recorded"] for r in rows],
        history_sources(c, set(years)), "The institute restates earlier years. Values are those in the newest report that gives them.", numeric=(1, 2), named=f"Capture capacity at every stage, {first}–{last}",
        described=f"Columns from zero. {value[first]:g} in {first}, {value[low]:g} in {low} and {value[last]:g} in {last}.", more=windows(len(rows), first))


CLASSES = ("eor", "dedicated", "associated")


def storage_series(c) -> list[dict]:
    """Every year of the register, by storage type. Each amount is None unless at least one entry gave a figure.

    `counts` says how many figures each amount rests on, and `status` what an absent or zero amount means. The number of
    entries that should have reported is not known, so no share of expected reports is given.
    """
    found: dict = defaultdict(lambda: {k: [] for k in CLASSES})
    for r in c.london_annual:
        value = as_number(r["actual_stored_mt"])
        year = found[r["year"]]  # a year in which nobody reported keeps its place
        if value is not None:
            year[r["storage_class"]].append(value)
    partial = str((c.london["summary"]["incomplete_year"] or {}).get("year", ""))
    out = []
    for y in sorted(found):
        known, every = found[y], [v for k in CLASSES for v in found[y][k]]
        amounts = {k: fsum(known[k]) if known[k] else None for k in CLASSES}
        out.append({"year": y, "count": len(every), "provisional": y == partial, **amounts, "total": fsum(every) if every else None, "counts": {k: len(known[k]) for k in CLASSES},
                    "status": {k: reported(amounts[k]) for k in CLASSES}, "coverage": "No figure reported" if not every else "Reporting incomplete" if y == partial else "Total of the figures reported",
                    "basis": "Reported by operators and governments, compiled by the London Register"})
    return out


def reported(value: float | None) -> str:
    return ed.NO_FIGURE if value is None else "Reported zero" if value == 0 else "Reported"


def spans(years: list[str]) -> str:
    """1996–2018 and 2025."""
    runs: list = []
    for y in years:
        if runs and int(y) == int(runs[-1][1]) + 1:
            runs[-1][1] = y
        else:
            runs.append([y, y])
    return ed.join_list([a if a == b else f"{a}–{b}" for a, b in runs])


def unreported(rows: list[dict]) -> dict[str, list[str]]:
    """The years in which no entry of a category gave a figure."""
    return {k: years for k in CLASSES if (years := [r["year"] for r in rows if r["count"] and r[k] is None])}


def annual_storage(c) -> str:
    rows, s = storage_series(c), c.london["summary"]
    known = [r for r in rows if r["total"] is not None]
    if not known:
        return ""
    top, full = max(r["total"] for r in known) or 1, max(r["count"] for r in rows)
    complete = [r for r in rows if not r["provisional"]]
    last, partial = complete[-1], next((r for r in rows if r["provisional"]), None)
    middle = (int(rows[0]["year"]) + int(rows[-1]["year"])) / 2
    marked = {rows[0]["year"], min((r["year"] for r in rows), key=lambda y: (abs(int(y) - middle) + 9 * (int(y) % 5 > 0), y)), last["year"]} | ({partial["year"]} if partial else set())
    f, blank = find.storage_trend(c, rows), unreported(rows)

    def title(r: dict) -> str:
        if not r["count"]:
            return f'{r["year"]}: no figure reported'
        without = [CLASS[k].lower() for k in CLASSES if r[k] is None]
        return f'{r["year"]}: {ed.mt(r["total"])} from {r["count"]} {plural(r["count"], "entry", "entries")}' + (f'. No figure for {ed.join_list(without)}' if without else "") + (". Reporting incomplete" if r["provisional"] else "")
    short = lambda v: ed.mt(v).removesuffix(" Mt")  # noqa: E731
    cols = [{"year": r["year"], "text": "–" if r["total"] is None else short(r["total"]), "title": title(r), "missing": not r["count"],
             "parts": [("f-part", r["total"])] if r["provisional"] else [(FILL[k], r[k]) for k in ("associated", "dedicated", "eor")]} for r in rows]
    strip = [{"year": r["year"], "text": str(r["count"]), "title": f'{r["year"]}: {r["count"]} entries with a figure', "missing": not r["count"], "parts": [("f-part" if r["provisional"] else "f-mid", r["count"])]} for r in rows]
    main, counts = years_plot(cols, top, marked), years_plot(strip, full, marked, short=True, name="Entries with a figure for that year")
    plot = Plot(main.html + '<p class="source-note" style="margin:.75rem 0 0"><b>Entries with a figure for that year</b></p>' + counts.html, main.blocks + counts.blocks)
    legend = [(FILL[k], CLASS[k] + (f" (no figure for {spans(blank[k])})" if k in blank else "")) for k in CLASSES] + ([("f-part", f'{partial["year"]}, all categories, reporting incomplete')] if partial else [])
    classes = [(k, CLASS[k]) for k in CLASSES]
    head = ["Year", *(f"{name} (Mt)" for _, name in classes), "Reported total (Mt)", "Entries with a figure", "Status"]
    raw_head = ["Year", *(x for _, name in classes for x in (f"{name} (Mt)", f"{name}: entries with a figure", f"{name}: status")), "Reported total (Mt)", "Entries with a figure", "Status"]
    exact = lambda v: "" if v is None else repr(round(v, 9))  # noqa: E731
    return figure(
        c, "history-storage", f["headline"], f["subtitle"], plot, f["text"], f["limit"],
        source_link("London Register of Subsurface CO₂ Storage", url=c.london["source_url"]) + f', {esc(c.london["edition"])} edition. Calculation by CO2CRC.',
        head, [[r["year"], *(ed.mt_cell(r[k]) for k in (*CLASSES, "total")), str(r["count"]), r["coverage"]] for r in rows],
        [london(c)], f["calculation"] + " The dedicated and associated categories follow the storage type of each project. An amount without any figure is left empty.", numeric=(1, 2, 3, 4, 5), named=f"Annual CO₂ storage recorded by the London Register, {rows[0]['year']}–{rows[-1]['year']}",
        described=f'Stacked columns from zero. {title(rows[0])}. {title(last)}. ' + (f'{title(partial)}. ' if partial else "") + " ".join(f"No entry gave a figure for {CLASS[k].lower()} in {spans(v)}." for k, v in blank.items()),
        raw_head=raw_head, raw=[[r["year"], *(x for k in CLASSES for x in (exact(r[k]), r["counts"][k], r["status"][k])), exact(r["total"]), r["count"], r["coverage"]] for r in rows],
        legend=legend, more=windows(len(rows), rows[0]["year"])) + how_complete(c, last, partial)


def how_complete(c, last: dict, partial: dict | None) -> str:
    """What is and is not behind the two latest totals, and why a figure can be missing."""
    r = c.compared
    a, b, every, both, sites = r["earlier_year"], r["later_year"], r["all"], r["both"], r["both_projects"]
    if not every["earlier_count"] or not every["later_count"]:
        return ""
    gap, gone, n = every["earlier_mt"] - every["later_mt"], find.absent(c), both["earlier_count"]
    lead = next(iter(r["only_earlier_by_country"].items()), None)
    rows = [["Earlier and later totals", f'{rounded(every["earlier_mt"], 2)} Mt for {a} and {rounded(every["later_mt"], 2)} Mt for {b}. The difference is about {rounded(abs(gap), 1)} Mt.'],
            [f"Figures for both years", f'{n} entries, comprising {sites["earlier_count"]} projects' + (f' and {count_word(n - sites["earlier_count"])} company {plural(n - sites["earlier_count"], "total", "totals")}.' if n > sites["earlier_count"] else ".")],
            [f"A figure for {a} only", f'{r["only_earlier"]} entries' + (f', of which {lead[1]} {plural(lead[1], "was", "were")} in the {find.country(lead[0])}.' if lead and lead[0] in find.SHORT_COUNTRY else f", of which {lead[1]} in {lead[0]}." if lead else ".")],
            [f"A figure for {b} only", f'{r["only_later"]} {plural(r["only_later"], "entry", "entries")}. The net change of {abs(every["later_count"] - every["earlier_count"])} hides this turnover.']]
    if gone:
        rows.append([f"The {count_word(len(gone['rows']))} largest with a figure for {a} only", "; ".join(f'{ed.display_name(x["project_name"])}, {rounded(x["earlier_mt"], 2)} Mt' for x in gone["rows"]) + f'. Together {rounded(gone["mt"], 2)} Mt.'])
    circumstances = [[x["circumstance"], x["meaning"], (waiting(c) if x["example"] == "next release" else x["example"])] for x in c.missing if x["register_doi"] in ("", c.london["doi"])]
    head = ["Entry number", "Entry", "Country", f"{a} (Mt)", f"{b} (Mt)", "Which years", "Quality note"]
    listed = [[x["source_project_id"], x["project_name"], x["country"], "" if x["earlier_mt"] is None else repr(x["earlier_mt"]), "" if x["later_mt"] is None else repr(x["later_mt"]), "Both years" if x["in_both_years"] else f"{a} only" if x["later_mt"] is None else f"{b} only",
               f"{b}: marked unverified by the operator" if x["later_quality"].startswith("Marked") else ""] for x in r["rows"]]
    return ('<details id="completeness"><summary>How complete are these data?</summary>'
            + table(["Check", "Result"], [[f"<b>{esc(k)}</b>", esc(v)] for k, v in rows], caption=f"Entries behind the {a} and {b} totals", stack=True)
            + f'<p class="source-note">A missing figure does not mean that a site closed or that it stored nothing. No missing amount is estimated. These omissions do not account for the whole change, because some entries reported only for {b} and others changed.</p>'
            + '<div class="norep"><h4 id="why-missing">Why is information missing?</h4>' + table(["Circumstance", "What it means", "Example"], [[f"<b>{esc(x)}</b>", esc(y), esc(z)] for x, y, z in circumstances], caption="Reasons a figure can be missing", stack=True) + "</div>"
            + '<div class="tools">' + export("reporting-overlap", "Download the entries for both years (CSV)", head, listed) + "</div></details>")


def waiting(c) -> str:
    """A release that its publisher has announced and that has not happened yet."""
    from dashboard_evidence import next_due
    return next_due(c, "epa-storage").rstrip(".") or "None documented for this edition"


CLASS = {"eor": "Enhanced oil recovery", "dedicated": "Dedicated storage", "associated": "Associated storage"}


KIND = {"injected mass": "CO₂ injected", "stored mass, single pass": "CO₂ stored, counted once"}
UNVERIFIED = "marked unverified by the operator"


def storage_comparison(c) -> str:
    """How projects that can be compared with themselves changed. Amounts of different measures are never added."""
    r = c.compared
    a, b, everyone, both = r["earlier_year"], r["later_year"], r["all"], r["both"]
    if not everyone["earlier_count"] or not everyone["later_count"]:
        return ""
    chosen, n = [x for x in r["rows"] if x["in_strict_comparison"]], r["compared"]
    exact = lambda v: ed.NO_FIGURE if v is None else f"{rounded(v, 3)}"  # noqa: E731
    out = ['<h3 class="q" id="storage-comparison">What changed at projects reporting in both years?</h3>']
    if not n:
        out.append(f"<p><b>No defensible comparison is available.</b> Of {both['earlier_count']} entries with figures in both {a} and {b}, none met the checks for tracking the same measure within each project over two full years. The table shows only how far the reporting overlaps.</p>")
    else:
        kinds = list(r["by_measure"].items())
        said = [reading(x, a, b) for x in chosen] if len(chosen) <= 2 else [reading(x, a, b) for name, g in kinds if len(g["ids"]) == 1 for x in chosen if x["source_project_id"] in g["ids"]]
        rest = [(name, g) for name, g in kinds if len(g["ids"]) > 1] if len(chosen) > 2 else []
        for name, g in rest:
            places = {x["country"] for x in chosen if x["source_project_id"] in g["ids"]}
            where = f"{find.country(next(iter(places)))} " if len(places) == 1 else ""
            said.append(f"The {count_word(len(g['ids']))} {where}projects reported a different measure of storage, so we show their results separately." if len(kinds) > 1 else f"The {count_word(len(g['ids']))} {where}projects use one measure and can be added together.")
        out.append(f"<p><b>Only {count_word(n)} {plural(n, 'project had', 'projects had')} comparable figures over two full years.</b> Of {both['earlier_count']} entries with figures in both {a} and {b}, {count_word(n)} met the checks for tracking the same measure within each project. {esc(' '.join(said))} These records cannot establish the direction of global storage.</p>")
        rows = []
        for name, g in kinds:
            members = [x for x in chosen if x["source_project_id"] in g["ids"]]
            rows.append([f"{esc(KIND.get(name, name[:1].upper() + name[1:]))} (Mt)"])
            for x in members:
                u = compared.used(x)
                note = "" if x["later_verified"] != "no" else f'<br><span class="source-note">{b} {UNVERIFIED}</span>'
                rows.append([f'<b>{esc(ed.display_name(x["project_name"]))}</b><br><span class="source-note">{esc(x["country"])}. {CLASS[x["storage_class"]]}</span>', exact(u["earlier_mt"]), exact(u["later_mt"]) + note,
                             ed.signed_number(u["difference_mt"], 3) + ("" if u["change"] is None else f" ({ed.signed_number(100 * u['change'], 1)}%)"), evidence_links(x)])
            if len(members) > 1:
                rows.append([f"<b>These {count_word(len(members))} together</b>", exact(g["earlier_mt"]), exact(g["later_mt"]), ed.signed_number(g["difference_mt"], 3) + ("" if g["change"] is None else f" ({ed.signed_number(100 * g['change'], 1)}%)"),
                             "The same measure and the same source, so they can be added"])
        out.append(table(["Project", a, b, "Change", "Evidence"], rows, caption="Projects compared with themselves, by measure", numeric=(1, 2, 3), stack=True))
        for _, g in kinds:
            if g["sensitivity"] and g["sensitivity"]["reversed_by"]:
                out.append(f'<p class="source-note">{esc(depends(g))}</p>')
        if len(kinds) > 1:
            out.append("<p class=\"source-note\">Injected and stored amounts are different measures. They are not added, and no combined percentage is given.</p>")
    outside = defaultdict(list)
    for x in r["rows"]:
        if x["in_both_years"] and not x["in_strict_comparison"]:
            outside[x["decision"]].append(x)
    left = sum(len(v) for v in outside.values())
    listed = [[esc(ed.display_name(x["project_name"])), esc(k), esc(x["reason"].rstrip(".") + ".")] for k, v in sorted(outside.items()) for x in sorted(v, key=lambda x: -x["later_mt"])]
    direct = [x for x in chosen if compared.used(x)["direct"]]
    register = [f'{ed.display_name(x["project_name"])}: {x["earlier_mt"]:g} and {x["later_mt"]:g} Mt' + (f' (the operator marks {b} as unverified)' if "unverified" in x["later_quality"].lower() else "") for x in direct]
    explain = ("<p>A project is compared only when evidence shows the same measure, unit, scope and method over two full years. That makes it comparable with itself. Projects are added together only when they also share one measure. No partial year is scaled up.</p>"
               + (f'<p>The table uses each operator’s or regulator’s own series. The London Register gives {"; ".join(esc(x) for x in register)}, partly rounded. The two sources are not mixed, because a rounded amount beside an exact one gives a false difference.</p>' if register else "")
               + (table(["Entry", "Decision", "Reason"], listed, caption=f"Entries with a figure for both years that are not compared ({left})", stack=True) if listed else "")
               + "<p>Projects that publish early and in detail are more likely to qualify, so the group does not represent the industry.</p>")
    out.append(f'<details><summary>Why {left} other {plural(left, "entry is", "entries are")} not compared</summary>{explain}</details>')
    columns = ("source_project_id", "project_name", "country", "storage_class", "record_type", "earlier_mt", "later_mt", "earlier_direct_mt", "later_direct_mt", "precision", "earlier_quality", "later_quality", "earlier_coverage", "later_coverage", "earlier_measure", "later_measure",
               "in_both_years", "in_strict_comparison", "decision", "reason", "earlier_locator", "earlier_source_url", "later_locator", "later_source_url", "register_doi")
    titles = ["Register entry", "Project", "Country", "Storage type", "Entry type", f"Register, {a} (Mt)", f"Register, {b} (Mt)", f"Operator or regulator, {a} (Mt)", f"Operator or regulator, {b} (Mt)", "Precision of the operator or regulator", f"Quality of {a}", f"Quality of {b}", f"Coverage of {a}", f"Coverage of {b}",
              f"Measure in {a}", f"Measure in {b}", "Figure for both years", "Compared with itself", "Decision", "Reason", f"Place in the {a} source", f"Evidence for {a}", f"Place in the {b} source", f"Evidence for {b}", "Register DOI"]
    show = lambda v: "yes" if v is True else "no" if v is False else "" if v is None else repr(v) if isinstance(v, float) else v  # noqa: E731
    evidence = []
    for x in chosen:
        evidence += [(f'{x[f"{k}_source"]}, {x[f"{k}_locator"]}', x[f"{k}_source_url"]) for k in ("earlier", "later") if x[f"{k}_source"]]
    formula = " ".join(working(x, b) for x in chosen)
    out.append(f'<p class="source-note">Eligibility: {source_link("London Register of Subsurface CO₂ Storage", url=c.london["source_url"])}, {esc(c.london["edition"])} edition, reviewed by CO2CRC.</p><div class="tools">'
               + export("storage-comparison", f'Download all {len(r["rows"])} entries with eligibility and reasons (CSV)', titles, [[show(x[k]) for k in columns] for x in r["rows"]])
               + cite(c, f"CO₂ injected or stored at projects compared with themselves, {a} and {b}", [london(c), *dict.fromkeys(evidence)], formula or "No project qualified.", "Cite the comparison of projects") + "</div>")
    return "".join(out)


def working(x: dict, year: str) -> str:
    """The subtraction and percentage behind one row, for a citation."""
    u = compared.used(x)
    share = "" if u["change"] is None else f', {ed.signed_number(100 * u["change"], 1)}%'
    state = f" ({year} {UNVERIFIED})" if x["later_verified"] == "no" else ""
    return f'{ed.display_name(x["project_name"])}: {u["later_mt"]:g} − {u["earlier_mt"]:g} = {ed.signed_number(u["difference_mt"], 6)} Mt{share}{state}.'


def depends(g: dict) -> str:
    """Says when one project alone decides the direction of a small total."""
    test = g["sensitivity"]
    said = []
    for m in test["members"]:
        if m["name"] in test["reversed_by"]:
            left = m["without_difference"]
            rest = "did not change" if left == 0 else f'{"rose" if left > 0 else "fell"} by {rounded(1000 * abs(left), 1)} thousand tonnes'
            said.append(f'{ed.display_name(m["name"])} decides the direction of this small total. Without it, the {plural(len(test["members"]) - 1, "remaining project", "remaining projects together")} {rest}.')
    return " ".join(said)


def reading(x: dict, a: str, b: str) -> str:
    """One project in words, with the state of its evidence."""
    u = compared.used(x)
    kind = "injection" if "inject" in x["later_measure"] else "storage"
    way = "the same" if not u["difference_mt"] else "lower" if u["difference_mt"] < 0 else "higher"
    return f'{ed.display_name(x["project_name"])} reported {way} {kind} in {find.country(x["country"])}.' + (f" Its {b} figure is {UNVERIFIED}." if x["later_verified"] == "no" else "")


def evidence_links(x: dict) -> str:
    """Each link says what its page supports, so two pages of one report never carry the same words."""
    seen = {}
    for k in ("earlier", "later"):
        if x[f"{k}_source"]:
            seen.setdefault(x[f"{k}_source_url"], []).append((x[f"{k}_source"], x[f"{k}_locator"], x[f"{k}_supports"]))
    many = len(seen) > 1
    return "<br>".join(source_link(f'{rows[0][0]}, {rows[0][1]}' if many and rows[0][1] else rows[0][0], url=url) + f'<br><span class="source-note">{esc("; ".join(dict.fromkeys(r[2] for r in rows if r[2])))}</span>' for url, rows in seen.items())


def london(c) -> tuple[str, str]:
    s = c.london["summary"]
    return f'Imperial College London, London Register of Subsurface CO₂ Storage, {c.london["edition"]} edition, data {s["year_start"]}–{s["year_end"]}', "https://doi.org/" + c.london["doi"]


# ------------------------------------------------------- pipeline, emissions

def pipeline(c) -> str:
    """Published stages of the report in use. The total is stated apart from the bars that make it up."""
    g = c.gccsi["global"]
    now = stages(c, c.gccsi["edition"])
    total = float(g["pipeline_capacity_mtpa"])
    if not complete_stages(c, now, total):
        return ""
    order = (("operating", "Operating", "f-blue"), ("construction", "Under construction", "f-mid"), ("advanced", "Advanced development", "f-pale"), ("early", "Early development", "f-pale"))
    values = [(label, int(now[k]["facilities"]), float(now[k]["capacity_mtpa"]), fill) for k, label, fill in order]
    asof, f = month_year(c.gccsi["data_asof"]), find.unbuilt(c, now, total)
    op = percent(values[0][2], total, 0)
    return figure(
        c, "pipeline", f["headline"], f'{f["subtitle"]} Each facility is in one stage. All stages together: <b>{tonnes(total, True)}</b>.', bars([(label, f"{n:,} facilities", v, f"{v:g} Mt/year", fill) for label, n, v, fill in values], max(v for *_, v, _ in values)),
        f["text"] + f" Operating facilities account for about {op}.", f["limit"], source_link(f'{GCCSI}, {c.gccsi["dataset"]}', url=c.gccsi["source_url"]) + ". Calculation by CO2CRC.",
        ["Stage", "Facilities", "Design capture capacity (Mt/year)", "Share of all stages"], [[label, f"{n:,}", f"{v:g}", percent(v, total)] for label, n, v, _ in values],
        history_sources(c, {c.gccsi["edition"]}) + [(f'{GCCSI}, {c.gccsi["dataset"]}', c.gccsi["source_url"])], f["calculation"], numeric=(1, 2, 3), foot=["All stages", f'{g["pipeline_facilities"]:,}', f"{total:g}", "100%"], named=f"Design capture capacity by development stage, {asof}",
        described="Horizontal bars from zero. " + "; ".join(f"{label}: {v:g} million tonnes a year" for label, _, v, _ in values) + ".")


def emissions(c, rows: list[dict], base: dict, source: tuple) -> str:
    """Three nested scopes on one percentage scale. The table and the download hold the same three rows."""
    asof, total, f = month_year(c.gccsi["data_asof"]), float(base["fossil_mt"]), find.scale(c, rows, base)
    shown = [{**r, "scope": n} for r, n in zip((r for r in rows if r["scope"] != "Under construction"), ("Operating", "Operating and under construction", "All stages, including proposals"))]
    head = ["Capture facilities (each row includes the rows above)", f"Design capacity, {asof} (Mt/year)", f'Equivalent share of {base["year"]} emissions']
    return figure(
        c, "emissions-chart", f["headline"], f["subtitle"], bars([(r["scope"], tonnes(r["mt"], True), r["share"], percent(r["mt"], total, 2), x) for r, x in zip(shown, ("f-blue", "f-mid", "f-pale"))], max(r["share"] for r in shown)),
        f["text"], f["limit"], source_link(source[0], url=source[1]) + "; " + source_link(f'{GCCSI}, {c.gccsi["dataset"]}', url=c.gccsi["source_url"]) + ". Calculation by CO2CRC.",
        head, [[r["scope"], f'{float(r["mt"]):g}', percent(r["mt"], total, 2)] for r in shown], [(f'{GCCSI}, {c.gccsi["dataset"]}, {asof} data', c.gccsi["source_url"]), source],
        f'CO2CRC divided design capture capacity by fossil and industrial emissions of {base["fossil_mt"]} Mt in {base["year"]}. {f["calculation"]} The dates differ.', numeric=(1, 2), named=f"Scale of capture capacity against {base['year']} emissions",
        described="Horizontal bars from zero. " + "; ".join(f'{r["scope"]}: {percent(r["mt"], total, 2)}' for r in shown) + ". Each bar includes the ones above it.", raw=[[r["scope"], r["mt"], repr(100 * r["share"])] for r in shown],
        detail=f'<details class="how"><summary>What the two quantities cover</summary><p>{rounded(total / 1000, 1)} billion tonnes is {total:,.0f} million tonnes. Some capacity captures CO₂ from biomass or from the air, which these emissions leave out. The bars are nested and are never added. '
               'No equivalent percentage is given for Australia, because CO2CRC found no emissions total that covers the same sources as its capture capacity.</p></details>')


def composition(c) -> str:
    s, f = c.london["summary"], find.composition(c)
    total, cls = s["cumulative_all_storage_mt"], s["by_storage_class"]
    order = [k for k in CLASSES if k in cls]
    label = {"eor": "Enhanced oil recovery", "dedicated": "Dedicated geological storage", "associated": "Storage associated with gas processing"}
    parts = [(label[k], cls[k]["cumulative_mt"] / total, f'{mt(cls[k]["cumulative_mt"])} ({percent(cls[k]["cumulative_mt"], total)})', FILL[k]) for k in order]
    extra = s["company_aggregates"]
    return figure(
        c, "composition", f["headline"], f["subtitle"], stack(parts), f["text"], f["limit"],
        source_link("London Register of Subsurface CO₂ Storage", url=c.london["source_url"]) + f', {esc(c.london["edition"])} edition. Calculation by CO2CRC.',
        ["Storage category", "Entries", "Cumulative volume (Mt)", "Share"], [[label[k], str(cls[k]["projects"]), str(rounded(cls[k]["cumulative_mt"], 1)), percent(cls[k]["cumulative_mt"], total)] for k in order],
        [london(c)], f["calculation"] + " Shares are calculated before rounding. Each figure is rounded once, so rounded parts may not add exactly to the rounded total.", numeric=(1, 2, 3), foot=["Total", str(s["project_count"]), str(rounded(total, 1)), "100%"],
        named=f'Recorded CO₂ volumes by storage category, {s["year_start"]}–{s["year_end"]}', described="One bar in three parts. " + "; ".join(f'{label[k]}: {percent(cls[k]["cumulative_mt"], total)}' for k in order) + ".",
        raw=[[label[k], cls[k]["projects"], repr(cls[k]["cumulative_mt"]), repr(100 * cls[k]["cumulative_mt"] / total)] for k in order],
        detail=f'<details class="how"><summary>What the categories mean</summary><p>Enhanced oil recovery is the register’s own category. CO2CRC divided the register’s geological storage into two. Dedicated storage puts CO₂ underground only to store it. Storage associated with gas processing returns CO₂ separated from natural gas. '
               f'The {s["project_count"]} entries include {count_word(extra)} company {plural(extra, "total", "totals")} covering several sites. Volumes for oil recovery may include recycled CO₂, and some are reported net and others gross. The total is not independently verified permanent storage or a net reduction in emissions.</p></details>')


# ---------------------------------------------------- Australia and funding

def gorgon_share(c) -> str:
    """One bar divided into what was injected and the rest of the CO₂ that was available. The rest is never called emitted."""
    f = find.gorgon(c)
    if not f:
        return ""
    n = f["inputs"]
    into, rest = n["injected_t"], n["available_t"] - n["injected_t"]
    share = into / n["available_t"]
    source = ed.source_link(f'{n["source"]}, {n["locator"]}', url=n["url"]) + ". Calculation by CO2CRC."
    return figures.figure(
        c, "gorgon-share", f["headline"], f["subtitle"],
        figures.stack([("Injected", share, f'{ed.rounded(into / 1e6, 2)} Mt CO₂e, {percent(into, n["available_t"])}', "f-blue"), ("Remainder of available reservoir CO₂", 1 - share, f'{ed.rounded(rest / 1e6, 2)} Mt CO₂e, {percent(rest, n["available_t"])}', "f-pale")]),
        f["text"], f["limit"] + " CO2CRC has not traced what happened to the remainder.", source, ["Quantity", "Tonnes of CO₂e", "Share"],
        [["Injected", f"{into:,.0f}", percent(into, n["available_t"])], ["Remainder of available reservoir CO₂", f"{rest:,.0f}", percent(rest, n["available_t"])]], [(f'{n["source"]}, {n["locator"]}', n["url"])],
        f["calculation"], f'One bar divided in two. Injected: {percent(into, n["available_t"])}. Remainder of the available reservoir CO₂: {percent(rest, n["available_t"])}.', numeric=(1, 2),
        named=f'Gorgon: share of available reservoir CO₂ injected, {f["period"]}', foot=["Available for injection", f'{n["available_t"]:,.0f}', "100%"], raw=[["Injected", repr(into), repr(100 * share)], ["Remainder of available reservoir CO₂", repr(rest), repr(100 * (1 - share))]],
        detail=f'<details class="how"><summary>How the share was calculated</summary><p>{esc(f["calculation"])} {esc(n["note"])}</p></details>' if n["note"] else "")


def programme_limits(c) -> str:
    """How the programmes narrow to those whose limits can be added, with the terms of each."""
    f = find.programmes(c)
    n = f["inputs"]
    added = [p for p in c.programmes if p["limit_group"] == "dedicated"]
    rates = {r["currency"]: r["exchange_rate_to_aud"] for r in c.reconciliation if r["exchange_rate_to_aud"]}
    steps = [("Programmes and funding measures followed", "", n["monitored"], str(n["monitored"]), "f-pale"), ("Specific to CCS", "Part of the row above", n["specific"], str(n["specific"]), "f-mid"),
             ("With a separate limit that can be added", "Part of the row above", n["added"], str(n["added"]), "f-blue")]
    day = ed.long_date(c.model["fx_asof"])
    terms = table(["Programme", "Published limit", "Period", "Australian dollars", "Basis", "Source"], [[
        f'<b>{esc(p["programme"])}</b><br><span class="source-note">{esc(p["country"])}</span>', esc(ed.amount_text(p["ccs_amount"] or p["amount"], p["currency"], p["qualifier"])), esc(funding.period_of(p) or "Not stated"),
        f'{ed.money(p["added_aud"])}<br><span class="source-note">at {esc(rates.get(p["currency"], "1"))} per {esc(p["currency"])}, {day}</span>', esc(p["instrument"]) + ". " + esc(p["limit_reason"]) + "." + (f' {esc(p["public_note"])}' if p["public_note"] else ""),
        ed.source_link(p["source"] + (f', p. {p["page"]}' if p["page"] else ""), "", p["source_date"], p["source_url"])] for p in added], caption=f"The {ed.count_word(len(added))} limits that are added", stack=True)
    sources = [ed.source_link(p["source"], url=p["source_url"]) for p in added if p["source_url"]]
    names = ed.join_list([f'{p["programme"]} ({p["country"]})' for p in added])
    return figures.figure(
        c, "programme-limits", f["headline"], f["subtitle"], figures.bars(steps, n["monitored"]), f["text"], f["limit"], "Programme table compiled by CO2CRC from " + "; ".join(dict.fromkeys(sources)) + ".",
        ["Group", "Programmes"], [[a, t] for a, _, _, t, _ in steps], list(dict.fromkeys((p["source"], p["source_url"]) for p in added if p["source_url"])), f["calculation"],
        "Three horizontal bars from zero. " + " ".join(f"{a}: {t}." for a, _, _, t, _ in steps), numeric=(1,), named="Government programmes by the kind of limit they publish", detail=f'<details class="keep"><summary>The {ed.count_word(len(added))} limits: {esc(names)}</summary>{terms}</details>')
