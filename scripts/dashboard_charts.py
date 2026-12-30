#!/usr/bin/env python3
"""The charts, drawn by one renderer in semantic HTML.

Each chart has a takeaway, units, a time window, a source, its main limitation, a description for screen readers, the
data in a table, a citation and a download. The chart, table and download are filled from the same rows. Bars start
at zero, there is one scale in each chart, and a missing value is never drawn as zero.
"""

from __future__ import annotations

from collections import defaultdict

import dashboard_editorial as ed
from dashboard_design import cite, export, table
from dashboard_editorial import as_number, count_word, esc, long_date, month_year, mt, percent, rounded, source_link, tonnes

GCCSI = "Global CCS Institute"
FILL = {"dedicated": "f-blue", "associated": "f-coral", "eor": "f-teal"}


def figure(c, key: str, title: str, units: str, plot: str, source: str, limit: str, head: list[str], rows: list[list], sources: list, calculation: str = "", described: str = "",
           numeric: tuple = (), cite_as: str = "", foot: list | None = None, raw: list[list] | None = None, more: str = "") -> str:
    """`rows` are plain text for the table. `raw` holds the same rows at full precision for the download."""
    data = table(head, [[esc(x) for x in r] for r in rows], [esc(x) for x in foot] if foot else None, caption=esc(title), numeric=numeric)
    return (f'<figure class="fig" id="{esc(key)}"><figcaption><b>{esc(title)}</b><span>{units}</span></figcaption>'
            f'<div class="plot" role="img" aria-label="{esc(described or title)}">{plot}</div>{more}'
            f'<p class="source-note">Source: {source}. {limit}</p><div class="tools"><details><summary>View data ({len(rows)} rows)</summary>{data}'
            + export(key, "Download this data (CSV)", head, raw or rows) + "</details>" + cite(c, title, sources, calculation, f"Cite {cite_as or title[:1].lower() + title[1:]}") + "</div></figure>")


def keys(items: list[tuple[str, str]]) -> str:
    return '<ul class="keys">' + "".join(f'<li><i class="{fill}"></i>{esc(text)}</li>' for fill, text in items) + "</ul>"


def bars(items: list[tuple[str, str, float, str, str]], top: float) -> str:
    """(label, note, value, text beside the bar, fill). Every bar starts at zero on one scale."""
    return "".join(f'<div class="hrow"><div><b>{esc(label)}</b>{f"<small>{esc(note)}</small>" if note else ""}</div>'
                   f'<div class="track"><i class="{fill}" style="width:{100 * value / top:.2f}%"></i><span>{esc(text)}</span></div></div>' for label, note, value, text, fill in items)


def years_plot(columns: list[dict], top: float, label_years: set, short: bool = False) -> str:
    """Columns by year from zero. `parts` are (fill, value) from top to bottom. A year without a value keeps its place."""
    out, ticks = [], []
    for i, col in enumerate(columns):
        total = sum(v for _, v in col["parts"])
        shown = col["year"] in label_years
        # Two labels side by side do not fit on a phone, so the second one waits until the period is narrowed.
        close = " close" if shown and i and columns[i - 1]["year"] in label_years and len(columns) > 12 else ""
        text = f'<b{"" if shown else " hidden"}>{esc(col["text"])}</b>' if shown else ""
        # Values for the other years appear once the reader narrows the period.
        if not shown:
            text = f'<b style="display:none">{esc(col["text"])}</b>'
        segments = "".join(f'<i class="{fill}" style="height:{88 * v / top:.2f}%"></i>' for fill, v in col["parts"] if v)
        out.append(f'<div class="y{close}" title="{esc(col["title"])}">{text if total or not col["missing"] else ""}{segments}</div>')
        ticks.append(f'<span class="t{close}"><em{"" if shown else chr(32) + "style=" + chr(34) + "display:none" + chr(34)}>{esc(col["year"])}</em></span>')
    return f'<div class="years{" short" if short else ""}">{"".join(out)}</div>' + ("" if short else f'<div class="ticks">{"".join(ticks)}</div>')


def windows(n: int, first: str) -> str:
    """Period controls, offered only where the series is long enough for them."""
    choices = [(5, "5 years"), (10, "10 years")] if n > 10 else [(5, "5 years")] if n > 5 else []
    if not choices:
        return ""
    return ('<div class="range" role="group" aria-label="Period shown" hidden>' + "".join(f'<button type="button" data-years="{y}" aria-pressed="false">{t}</button>' for y, t in choices)
            + f'<button type="button" data-years="0" aria-pressed="true">Since {esc(first)}</button></div>')


# ------------------------------------------------------------------- history

def stages(c, period: str) -> dict[str, dict]:
    """The published stages of one report. They do not overlap: each facility is counted in one of them."""
    return {r["series"]: r for r in c.history if r["period"] == period and r["series"] != "all-stages"}


def history_sources(c, periods: set | None = None) -> list[tuple[str, str]]:
    from dashboard_library import Ref
    found = {}
    for r in c.history:
        if periods is None or r["period"] in periods:
            found.setdefault((r["source_name"] + ", " + r["locator"], r["source_url"]), Ref.of(r["source_name"] + ", " + r["locator"], r["locator"]))
    return [(ref, url) for (_, url), ref in found.items()]


def deployment_history(c) -> str:
    """Three like-for-like reports, side by side. Three observations do not establish an acceleration."""
    periods = sorted({r["period"] for r in c.history if r["series"] == "operating"})
    if len(periods) < 2:
        return ""
    by = {p: stages(c, p) for p in periods}
    panels = (("Operating facilities", "operating", "facilities", "Number of facilities", "f-blue"), ("Operating capture capacity", "operating", "capacity_mtpa", "Million tonnes of CO₂ a year", "f-blue"),
              ("Capture capacity under construction", "construction", "capacity_mtpa", "Million tonnes of CO₂ a year", "f-mid"))
    plot, rows, raw = [], [], []
    for title, series, field, unit, fill in panels:
        values = [float(by[p][series][field]) for p in periods]
        plot.append(f"<div><h4>{esc(title)}</h4><p class=\"source-note\">{esc(unit)}</p>" + years_plot(
            [{"year": p, "text": f"{v:g}", "title": f"{p} report: {v:g}", "parts": [(fill, v)], "missing": False} for p, v in zip(periods, values)], max(values), set(periods)) + "</div>")
        rows.append([title, unit, *(f"{v:g}" for v in values)])
    first, last = by[periods[0]], by[periods[-1]]
    n = float(last["operating"]["facilities"]) / float(first["operating"]["facilities"])
    more = ed.growth(last["operating"]["capacity_mtpa"], first["operating"]["capacity_mtpa"])
    return figure(
        c, "history", f"Operating facilities and capture capacity in the {periods[0]} to {periods[-1]} reports", f"One count in the middle of each year. Each panel has its own unit and starts at zero.",
        f'<div class="trio">{"".join(plot)}</div>', ", ".join(source_link(f"{GCCSI}, executive summary {i}", url=u) for i, u in zip(("2025", "2026"), dict.fromkeys(u for _, u in history_sources(c, set(periods))))),
        f"Between the first and last report, facility numbers grew {n:.1f} times and operating capacity grew by about {more}. {count_word(len(periods)).capitalize()} counts show a change. They are too few to establish that deployment is accelerating. "
        "Reports before 2024 used a different set of stages or gave no value for each, so they are not joined to this series.",
        ["Measure", "Unit", *(f"{p} report" for p in periods)], rows, history_sources(c, set(periods)), "The 2024 values are those restated in the 2025 report.", numeric=tuple(range(2, 2 + len(periods))),
        described="; ".join(f"{r[0]}: " + ", ".join(f"{v} in {p}" for v, p in zip(r[2:], periods)) for r in rows) + ". Every panel starts at zero.", cite_as="operating facilities and capture capacity since 2024")


def pipeline_history(c) -> str:
    rows = sorted((r for r in c.history if r["series"] == "all-stages"), key=lambda r: r["period"])
    if len(rows) < 6:
        return ""
    value = {r["period"]: float(r["capacity_mtpa"]) for r in rows}
    first, last, low = rows[0]["period"], rows[-1]["period"], min(value, key=value.get)
    cols = [{"year": r["period"], "text": f'{value[r["period"]]:g}', "title": f'{r["period"]}: {value[r["period"]]:g} Mt/year at every stage', "parts": [("f-mid", value[r["period"]])], "missing": False} for r in rows]
    revised = [r for r in rows if r["revision"]]
    return figure(
        c, "history-pipeline", f"Capture capacity at every stage, from early development to operation, {first}–{last}", "Million tonnes of CO₂ a year. Most of this capacity is proposed and does not exist yet.",
        years_plot(cols, max(value.values()), {first, low, "2023", last}), source_link(f"{GCCSI}, executive summary 2025", url=rows[0]["source_url"]) + " and " + source_link(f"executive summary {last}", url=rows[-1]["source_url"]),
        f'Stated capacity fell to {value[low]:g} Mt/year in {low} and has risen every year since, to {value[last]:g} Mt/year in {last}. The total counts proposals and is not a record of capacity built. '
        + (f'The {revised[0]["period"]} value was {revised[0]["revision"][:1].lower() + revised[0]["revision"][1:]}.' if revised else ""),
        ["Year of report", "Capacity at every stage (Mt/year)", "Facilities", "Revision"], [[r["period"], f'{value[r["period"]]:g}', r["facilities"] or "Not stated in this source", r["revision"] or "None recorded"] for r in rows],
        history_sources(c), "The institute restates earlier years. Values are those in the newest report that gives them.", numeric=(1, 2),
        described=f"Columns from zero. {value[first]:g} in {first}, {value[low]:g} in {low} and {value[last]:g} in {last}.", cite_as="capture capacity at every stage", more=windows(len(rows), first))


def storage_series(c) -> list[dict]:
    """Every year of the register, by storage type. A blank is unknown, and a recorded zero is a value."""
    totals, counts = defaultdict(lambda: defaultdict(float)), defaultdict(int)
    for r in c.london_annual:
        value = as_number(r["actual_stored_mt"])
        counts[r["year"]] += value is not None
        if value is not None:
            totals[r["year"]][r["storage_class"]] += value
    partial = str((c.london["summary"]["incomplete_year"] or {}).get("year", ""))
    return [{"year": y, "count": counts[y], "provisional": y == partial, **{k: totals[y][k] for k in ("eor", "dedicated", "associated")}, "total": sum(totals[y].values())} for y in sorted(counts)]


def annual_storage(c) -> str:
    rows, s = storage_series(c), c.london["summary"]
    top, full = max(r["total"] for r in rows), max(r["count"] for r in rows)
    complete = [r for r in rows if not r["provisional"]]
    last, partial = complete[-1], next((r for r in rows if r["provisional"]), None)
    marked = {rows[0]["year"], "2010", last["year"]} | ({partial["year"]} if partial else set())
    cols = [{"year": r["year"], "text": f'{rounded(r["total"], 1)}', "title": f'{r["year"]}: {rounded(r["total"], 1)} Mt from {r["count"]} entries' + (". Incomplete" if r["provisional"] else ""), "missing": not r["count"],
             "parts": [("f-part", r["total"])] if r["provisional"] else [(FILL[k], r[k]) for k in ("associated", "dedicated", "eor")]} for r in rows]
    strip = [{"year": r["year"], "text": str(r["count"]), "title": f'{r["year"]}: {r["count"]} entries with a figure', "missing": not r["count"], "parts": [("f-part" if r["provisional"] else "f-mid", r["count"])]} for r in rows]
    note = (f'The register includes {last["year"]} figures for {last["count"]} of its {s["project_count"]} entries. '
            + (f'Reporting for {partial["year"]} is still incomplete, with {rounded(partial["total"], 1)} Mt from {partial["count"]} entries so far. That is not a fall in activity. ' if partial else "")
            + "Not every entry was operating in every year, so the full register is not the number expected to report.")
    plot = (years_plot(cols, top, marked) + '<p class="source-note" style="margin:.75rem 0 0"><b>Entries with a figure for that year</b></p>' + years_plot(strip, full, marked, short=True))
    return figure(
        c, "history-storage", f"Annual CO₂ storage recorded by the London Register, {rows[0]['year']}–{rows[-1]['year']}", "Million tonnes of CO₂ a year, by type of storage. The strip below counts the entries that reported.",
        plot, source_link("London Register of Subsurface CO₂ Storage", url=c.london["source_url"]) + f', {esc(c.london["edition"])} edition', note,
        ["Year", "Enhanced oil recovery (Mt)", "Dedicated storage (Mt)", "Associated storage (Mt)", "Total (Mt)", "Entries with a figure", "Status"],
        [[r["year"], *(str(rounded(r[k], 2)) for k in ("eor", "dedicated", "associated", "total")), str(r["count"]), "Incomplete" if r["provisional"] else "As recorded"] for r in rows],
        [london(c)], "CO2CRC added the entries for each year. The dedicated and associated categories follow the storage type of each project.", numeric=(1, 2, 3, 4, 5),
        described=f'Stacked columns from zero. {rounded(rows[0]["total"], 1)} million tonnes in {rows[0]["year"]} and {rounded(last["total"], 1)} in {last["year"]} from {last["count"]} entries.'
        + (f' {partial["year"]} is incomplete.' if partial else ""), cite_as="annual CO₂ storage",
        raw=[[r["year"], *(repr(round(r[k], 9)) for k in ("eor", "dedicated", "associated", "total")), r["count"], "Incomplete" if r["provisional"] else "As recorded"] for r in rows],
        more=keys([("f-teal", "Enhanced oil recovery"), ("f-blue", "Dedicated storage"), ("f-coral", "Associated storage")] + ([("f-part", f'{partial["year"]}, incomplete')] if partial else [])) + windows(len(rows), rows[0]["year"]))


def london(c) -> tuple[str, str]:
    s = c.london["summary"]
    return f'Imperial College London, London Register of Subsurface CO₂ Storage, {c.london["edition"]} edition, data {s["year_start"]}–{s["year_end"]}', "https://doi.org/" + c.london["doi"]


# ------------------------------------------------------- pipeline, emissions

def pipeline(c) -> str:
    """Published stages of the report in use. The total is stated apart from the bars that make it up."""
    g = c.gccsi["global"]
    now = stages(c, c.gccsi["edition"])
    total = float(g["pipeline_capacity_mtpa"])
    # The stages are used only when they come from the report in use and add up to its own total.
    if (len(now) != 4 or abs(sum(float(r["capacity_mtpa"]) for r in now.values()) - total) > 0.5 or float(now["operating"]["capacity_mtpa"]) != float(g["operating_capacity_mtpa"])):
        return ""
    order = (("operating", "Operating", "f-blue"), ("construction", "Under construction", "f-mid"), ("advanced", "Advanced development", "f-pale"), ("early", "Early development", "f-pale"))
    values = [(label, int(now[k]["facilities"]), float(now[k]["capacity_mtpa"]), fill) for k, label, fill in order]
    share = values[0][2] / total
    asof = month_year(c.gccsi["data_asof"])
    return figure(
        c, "pipeline", f"Operating facilities account for about {rounded(100 * share, 0)}% of the capture capacity in the global development pipeline.", f"Million tonnes of CO₂ a year by stage, {asof}. Each facility is in one stage. All stages together: <b>{tonnes(total, True)}</b>.",
        bars([(label, f"{n:,} facilities", v, f"{v:g} Mt/year", fill) for label, n, v, fill in values], max(v for *_, v, _ in values)),
        source_link(f'{GCCSI}, {c.gccsi["dataset"]}', url=c.gccsi["source_url"]), f"{values[0][2]:g} divided by {total:g} is the operating share of stated design capacity. Proposed facilities may be delayed, changed or never operate. The share is not a probability of completion and not CO₂ captured.",
        ["Stage", "Facilities", "Design capture capacity (Mt/year)", "Share of all stages"], [[label, f"{n:,}", f"{v:g}", percent(v, total)] for label, n, v, _ in values],
        history_sources(c, {c.gccsi["edition"]}) + [(f'{GCCSI}, {c.gccsi["dataset"]}', c.gccsi["source_url"])], f"{values[0][2]:g} ÷ {total:g} = {percent(values[0][2], total)}.", numeric=(1, 2, 3), foot=["All stages", f'{g["pipeline_facilities"]:,}', f"{total:g}", "100%"],
        described="Horizontal bars from zero. " + "; ".join(f"{label}: {v:g} million tonnes a year" for label, _, v, _ in values) + ".", cite_as="the development pipeline by stage")


def emissions(c, rows: list[dict], base: dict, source: tuple) -> str:
    """Three overlapping scopes on one percentage scale. The table also has construction alone."""
    asof, total = month_year(c.gccsi["data_asof"]), float(base["fossil_mt"])
    shown = [r for r in rows if r["scope"] != "Under construction"]
    fills = ("f-blue", "f-mid", "f-pale")
    top = max(r["share"] for r in shown)
    headline = f'Operating CCS capacity was equivalent in scale to about {percent(rows[0]["mt"], total, 2)} of annual global fossil and industrial CO₂ emissions.'
    return figure(
        c, "emissions-chart", headline, f'Design capture capacity in {asof} as a percentage of {base["year"]} emissions. Each bar includes the ones above it, so they are never added.',
        bars([(r["scope"], tonnes(r["mt"], True), r["share"], percent(r["mt"], total, 2), f) for r, f in zip(shown, fills)], top),
        source_link(source[0], url=source[1]) + "; " + source_link(f'{GCCSI}, {c.gccsi["dataset"]}', url=c.gccsi["source_url"]),
        f'{rounded(total / 1000, 1)} billion tonnes is {total:,.0f} million tonnes. Some capacity captures CO₂ from biomass or from the air, which these emissions leave out. The last bar includes proposals and is not a forecast.',
        ["Capture facilities", f"Design capacity, {asof} (Mt/year)", f'Equivalent share of {base["year"]} emissions'], [[r["scope"], f'{float(r["mt"]):g}', percent(r["mt"], total, 2)] for r in rows],
        [(f'{GCCSI}, {c.gccsi["dataset"]}, {asof} data', c.gccsi["source_url"]), source], f'CO2CRC divided design capture capacity by fossil and industrial emissions of {base["fossil_mt"]} Mt in {base["year"]}. The dates differ.', numeric=(1, 2),
        described="Horizontal bars from zero. " + "; ".join(f'{r["scope"]}: {percent(r["mt"], total, 2)}' for r in shown) + ".", cite_as="scale of capture capacity",
        raw=[[r["scope"], r["mt"], repr(100 * r["share"])] for r in rows])


def composition(c) -> str:
    s = c.london["summary"]
    total, cls = s["cumulative_all_storage_mt"], s["by_storage_class"]
    order = [k for k in ("eor", "dedicated", "associated") if k in cls]
    label = {"eor": "Enhanced oil recovery", "dedicated": "Dedicated geological storage", "associated": "Associated storage"}
    share = cls["eor"]["cumulative_mt"] / total
    said = "four-fifths" if 0.78 <= share <= 0.85 else f"{rounded(100 * share, 0)}%"
    plot = ('<div class="stack">' + "".join(f'<i class="{FILL[k]}" style="flex:{cls[k]["cumulative_mt"] / total:.6f} 1 0"></i>' for k in order) + '</div><ul class="stacklab">'
            + "".join(f'<li><i class="{FILL[k]}"></i><span><b>{label[k]}</b>{mt(cls[k]["cumulative_mt"])} ({percent(cls[k]["cumulative_mt"], total)})</span></li>' for k in order) + "</ul>")
    partial = s["incomplete_year"]
    return figure(
        c, "composition", f'Cumulative CO₂ volumes recorded by the London Register, {s["year_start"]}–{s["year_end"]}', f'About {said} of the CO₂ volume recorded in the London Register is associated with enhanced oil recovery. Total: <b>{tonnes(total)}</b> in {s["project_count"]} entries, '
        f'including {count_word(s["company_aggregates"])} company total covering several sites.' if s["company_aggregates"] == 1 else f'Total: {tonnes(total)} in {s["project_count"]} entries.',
        plot, source_link("London Register of Subsurface CO₂ Storage", url=c.london["source_url"]) + f', {esc(c.london["edition"])} edition',
        "Volumes for oil recovery may include recycled CO₂, and some are reported net and others gross. " + (f'{partial["year"]} is incomplete. ' if partial else "")
        + "CO2CRC derived the dedicated and associated categories. The total is not independently verified permanent storage or a net reduction in emissions.",
        ["Storage category", "Entries", "Cumulative storage (Mt)", "Share"], [[label[k], str(cls[k]["projects"]), str(rounded(cls[k]["cumulative_mt"], 1)), percent(cls[k]["cumulative_mt"], total)] for k in order],
        [london(c)], "Shares are calculated before rounding. Each figure is rounded once, so rounded parts may not add exactly to the rounded total.", numeric=(1, 2, 3), foot=["Total", str(s["project_count"]), str(rounded(total, 1)), "100%"],
        described="One bar in three parts. " + "; ".join(f'{label[k]}: {percent(cls[k]["cumulative_mt"], total)}' for k in order) + ".", cite_as="recorded storage by category",
        raw=[[label[k], cls[k]["projects"], repr(cls[k]["cumulative_mt"]), repr(100 * cls[k]["cumulative_mt"] / total)] for k in order])
