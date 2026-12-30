#!/usr/bin/env python3
"""The charts, drawn by one renderer in semantic HTML.

Each chart has a takeaway, units, a time window, a source, its main limitation, a description for screen readers, the
data in a table, a citation and a download. The chart, table and download are filled from the same rows. Bars start
at zero, there is one scale in each chart, and a missing value is never drawn as zero.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date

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


def deployment_trend(c) -> str:
    """What the counts show, and what they are too few to show. Every word follows from the recorded values."""
    steps = intervals(c)
    if not steps:
        return ""
    first, last = steps[0], steps[-1]
    sites, amount = (first["facilities"][0], last["facilities"][1]), (first["capacity"][0], last["capacity"][1])
    out = [f'<p>Between {first["from"]} and {last["to"]}, the reported number of operating CCS facilities {ed.multiple(sites[1], sites[0])}. Over the same period, annual design capture capacity {ed.moved(amount[1], amount[0])}'
           + (f", from {amount[0]:g} to {amount[1]:g} million tonnes" if amount[0] != amount[1] else "") + ".</p>"]
    n = len(steps) + 1
    grew, add = last["facilities"][1] - last["facilities"][0], last["capacity"][1] - last["capacity"][0]
    if n > 2:
        before, prior = steps[-2]["facilities"][1] - steps[-2]["facilities"][0], steps[-2]["capacity"][1] - steps[-2]["capacity"][0]
        way = ("continued to increase" if before > 0 else "increased") if grew > 0 else ("continued to decrease" if before < 0 else "decreased") if grew < 0 else "did not change"
        rate = f'{"annual " if last["annual"] and steps[-2]["annual"] else ""}addition to capture capacity'
        unit = "million tonnes per year"
        if add > 0 and prior > 0 and last["annual"] and steps[-2]["annual"]:
            then = f"the {rate} was {add:g} {unit} in both intervals" if add == prior else f'the {rate} {"slowed" if add < prior else "rose"} from {prior:g} to {add:g} {unit}'
        elif add > 0:
            then = f"annual design capture capacity increased by {add:g} million tonnes"
        elif add < 0:
            then = f'annual design capture capacity decreased by {-add:g} million tonnes, from {last["capacity"][0]:g} to {last["capacity"][1]:g} million tonnes'
        else:
            then = f'annual design capture capacity did not change from {last["capacity"][1]:g} million tonnes'
        out.append(f'<p>The reported number of operating facilities {way} between {last["from"]} and {last["to"]}, while {then}. '
                   f'{count_word(n).capitalize()} annual observations are insufficient to determine whether this represents a sustained trend.</p>')
    else:
        out.append(f"<p>{count_word(n).capitalize()} observations are insufficient to determine whether this represents a sustained trend.</p>")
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
    out.append(table(head, [[esc(x) for x in r] for r in facts], caption="Change between the reported counts", numeric=tuple(range(1, len(head))))
               + f'<p class="source-note">{note}</p><div class="tools">' + export("deployment-change", "Download this table (CSV)", head, full)
               + cite(c, f'Change in operating facilities and capture capacity, {first["from"]}–{last["to"]}', history_sources(c, years),
                      " ".join(f'{s["label"]}: ({s["facilities"][1]:g} − {s["facilities"][0]:g}) ÷ {s["facilities"][0]:g} facilities, ({s["capacity"][1]:g} − {s["capacity"][0]:g}) ÷ {s["capacity"][0]:g} Mt/year.' for s in steps),
                      "Cite change between the reported counts") + "</div>")
    return "".join(out)


def deployment_history(c) -> str:
    """The reports that can be compared, side by side, on the newest basis the institute has published."""
    periods = consistent_years(c)
    if len(periods) < 2:
        return ""
    by = {p: stages(c, p) for p in periods}
    panels = (("Operating facilities", "operating", "facilities", "Number of facilities", "f-blue"), ("Operating capture capacity", "operating", "capacity_mtpa", "Million tonnes of CO₂ a year", "f-blue"),
              ("Capture capacity under construction", "construction", "capacity_mtpa", "Million tonnes of CO₂ a year", "f-mid"))
    plot, rows = [], []
    for title, series, field, unit, fill in panels:
        values = [float(by[p][series][field]) for p in periods]
        plot.append(f"<div><h4>{esc(title)}</h4><p class=\"source-note\">{esc(unit)}</p>" + years_plot(
            [{"year": p, "text": f"{v:g}", "title": f"{counted(by[p][series]['observation_date'])}: {v:g}", "parts": [(fill, v)], "missing": False} for p, v in zip(periods, values)], max(values), set(periods)) + "</div>")
        rows.append([title, unit, *(f"{v:g}" for v in values)])
    used = [by[p][s] for p in periods for s in ("operating", "construction")]
    earlier = [p for p in on_basis(c, "operating") if p < periods[0]]
    gap = ""
    if earlier:
        p = max(earlier)
        was, total = stages(c, p, ORIGINAL)["operating"], on_basis(c, "all-stages")[p]
        gap = (f' The {p} report counted {was["facilities"]} operating facilities with {was["capacity_mtpa"]} Mt/year. The institute later revised its {p} total to {total["capacity_mtpa"]} Mt/year without a new split by stage, so {p} is not joined to this series.')
    return figure(
        c, "history", f"Operating facilities and capture capacity in {ed.join_list(periods)}", f'Counted on {ed.join_list([counted(by[p]["operating"]["observation_date"]) for p in periods])}. Each panel has its own unit and starts at zero.',
        f'<div class="trio">{"".join(plot)}</div>', report_links(used),
        restated_note(c, periods) + gap, ["Measure", "Unit", *periods], rows, history_sources(c, set(periods)), restated_note(c, periods), numeric=tuple(range(2, 2 + len(periods))),
        described="; ".join(f"{r[0]}: " + ", ".join(f"{v} in {p}" for v, p in zip(r[2:], periods)) for r in rows) + ". Every panel starts at zero.",
        cite_as=f"operating facilities and capture capacity, {periods[0]}–{periods[-1]}")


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
    return figure(
        c, "history-pipeline", f"Capture capacity at every stage, from early development to operation, {first}–{last}", "Million tonnes of CO₂ a year. Most of this capacity is proposed and does not exist yet.",
        years_plot(cols, max(value.values()), {first, low, last} | {r["period"] for r in revised}), report_links(rows),
        course + " The total counts proposals and is not a record of capacity built. " + " ".join(f'The {r["period"]} value was {r["revision"][:1].lower() + r["revision"][1:]}.' for r in revised),
        ["Year of report", "Capacity at every stage (Mt/year)", "Facilities", "Revision"], [[r["period"], f'{value[r["period"]]:g}', r["facilities"] or "Not stated in this source", r["revision"] or "None recorded"] for r in rows],
        history_sources(c, set(years)), "The institute restates earlier years. Values are those in the newest report that gives them.", numeric=(1, 2),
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
    middle = (int(rows[0]["year"]) + int(rows[-1]["year"])) / 2
    marked = {rows[0]["year"], min((r["year"] for r in rows), key=lambda y: (abs(int(y) - middle) + 9 * (int(y) % 5 > 0), y)), last["year"]} | ({partial["year"]} if partial else set())
    cols = [{"year": r["year"], "text": f'{rounded(r["total"], 1)}', "title": f'{r["year"]}: {rounded(r["total"], 1)} Mt from {r["count"]} entries' + (". Incomplete" if r["provisional"] else ""), "missing": not r["count"],
             "parts": [("f-part", r["total"])] if r["provisional"] else [(FILL[k], r[k]) for k in ("associated", "dedicated", "eor")]} for r in rows]
    strip = [{"year": r["year"], "text": str(r["count"]), "title": f'{r["year"]}: {r["count"]} entries with a figure', "missing": not r["count"], "parts": [("f-part" if r["provisional"] else "f-mid", r["count"])]} for r in rows]
    note = (incomplete_reading(last, partial) if partial else f'The register includes {last["year"]} figures for {last["count"]} of its {s["project_count"]} entries.')
    note += " A blank means that no figure was found. A recorded zero is a value. Not every entry was operating in every year, so the full register is not the number expected to report."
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


def incomplete_reading(last: dict, partial: dict) -> str:
    """The newest totals beside each other, without saying what happened to storage itself."""
    a, b, m, n = last["total"], partial["total"], last["count"], partial["count"]
    seen = "decline" if b < a else "increase" if b > a else ""
    out = (f'The register currently records {rounded(b, 1)} million tonnes from {n} entries for {partial["year"]}, compared with {rounded(a, 1)} million tonnes from {m} entries for {last["year"]}. '
           f'Reporting for {partial["year"]} remains incomplete, so ' + (f"the apparent {seen} cannot yet be interpreted as a change in actual storage activity." if seen else "the equal totals do not show that storage activity was unchanged."))
    if a and m and seen and n != m:
        word = lambda x, y: f'{rounded(100 * abs(x - y) / y, 0)}% {"lower" if x < y else "higher"}'  # noqa: E731
        out += f" The reported total was about {word(b, a)} and the number of reporting entries about {word(n, m)}. Neither percentage measures the change in actual global storage."
    return out


CLASS = {"eor": "Enhanced oil recovery", "dedicated": "Dedicated storage", "associated": "Associated storage"}


def storage_comparison(c) -> str:
    """Two questions kept apart: how much the register holds for each year, and what changed where a comparison is sound."""
    r = c.compared
    a, b, everyone, both, sites, strict = r["earlier_year"], r["later_year"], r["all"], r["both"], r["both_projects"], r["strict"]
    if not everyone["earlier_count"] or not everyone["later_count"]:
        return ""
    chosen = [x for x in r["rows"] if x["in_strict_comparison"]]
    n, late = strict["earlier_count"], " (incomplete)" if r["later_year_incomplete"] else ""
    exact = lambda v: "Not available" if v is None else f"{rounded(v, 2)}"  # noqa: E731
    out = ['<h3 class="q" id="storage-comparison">What changed at projects reporting in both years?</h3>']
    if n and strict["change"] is not None:
        lead, extra = r["largest"], r["sensitivity"]
        moved = ed.moved(strict["later_mt"], strict["earlier_mt"], 1)
        out.append(f'<p>{count_word(n).capitalize()} {ed.plural(n, "project has", "projects have")} evidence of the same measure over two full years. Together {ed.plural(n, "it", "they")} recorded {rounded(strict["earlier_mt"], 2)} million tonnes in {a} and {rounded(strict["later_mt"], 2)} million tonnes in {b}, '
                   f'so the recorded amount {moved}. {ed.plural(n, "This project accounts", "These projects account")} for {percent(strict["earlier_mt"], everyone["earlier_mt"])} of the total reported for {a} and {percent(strict["later_mt"], everyone["later_mt"])} of the total for {b}. The result does not show how storage changed worldwide.</p>')
        notes = []
        if lead and n > 1:
            rest = lead["without"]
            notes.append(f'{lead["name"]} provides {rounded(100 * lead["share"], 0)}% of the {b} amount and largely determines the result. Without it, the recorded amount at the other {count_word(n - 1)} {ed.moved(rest["later_mt"], rest["earlier_mt"], 1)}.')
        if extra and extra["with"]["change"] is not None:
            w = extra["with"]
            notes.append(f'The largest project left out is {extra["name"]}, because {left_out(extra["decision"])}. Including it would give {rounded(w["earlier_mt"], 1)} and {rounded(w["later_mt"], 1)} million tonnes, which {ed.moved(w["later_mt"], w["earlier_mt"], 0)}.'.replace("which increased by", "an increase of").replace("which decreased by", "a decrease of").replace("which did not change", "no change"))
        out.append(f'<p>{esc(" ".join(notes))}</p>' if notes else "")
    elif n:
        out.append(f"<p>{count_word(n).capitalize()} comparable {ed.plural(n, 'project', 'projects')} recorded {exact(strict['earlier_mt'])} million tonnes in {a} and {exact(strict['later_mt'])} in {b}. A percentage cannot be calculated from zero.</p>")
    else:
        out.append(f"<p>No defensible comparison is available. {both['earlier_count']} entries have a figure for both years, but CO2CRC has not confirmed that any of them used the same measure over two full years. The table shows only how much the reporting overlaps.</p>")
    head = ["Reporting population", f"Entries, {a}", f"{a} (Mt)", f"Entries, {b}{late}", f"{b}{late} (Mt)"]
    groups = [["<b>All reporting entries</b>"], ["All entries with an annual value", everyone], ["Entries with a value in both years", both], ["The same, without company totals", sites], ["<b>Comparable projects</b>"], ["Same measure, two full years", strict]]
    out.append(table(head, [g if len(g) == 1 else [g[0], str(g[1]["earlier_count"]), exact(g[1]["earlier_mt"]), str(g[1]["later_count"]), exact(g[1]["later_mt"])] for g in groups],
                     caption="How much of the register can be compared", numeric=(1, 2, 3, 4)))
    if chosen:
        rows = [[f'<b>{esc(x["project_name"])}</b><br><span class="source-note">{esc(x["country"])}. {CLASS[x["storage_class"]]}. {esc(x["later_measure"][:1].upper() + x["later_measure"][1:])}</span>', exact(x["earlier_mt"]), exact(x["later_mt"]), ed.signed_number(x["later_mt"] - x["earlier_mt"], 3),
                 "; ".join(source_link(name, url=url) for url, name in {x[f"{k}_source_url"]: x[f"{k}_source"] for k in ("later", "earlier") if x[f"{k}_source"]}.items())
                 + ('<br><span class="source-note">The operator marks the newer figure as unverified</span>' if x["later_verified"] == "no" else "")] for x in sorted(chosen, key=lambda x: -x["later_mt"])]
        out.append(table(["Comparable project", f"{a} (Mt)", f"{b} (Mt)", "Difference (Mt)", "Evidence of a full year"], rows, ["Total", exact(strict["earlier_mt"]), exact(strict["later_mt"]), ed.signed_number(strict["difference_mt"], 3), ""], caption="Projects in the strict comparison", numeric=(1, 2, 3), stack=True))
    outside = defaultdict(list)
    for x in r["rows"]:
        if x["in_both_years"] and not x["in_strict_comparison"]:
            outside[x["decision"]].append(x)
    listed = [[esc(k), str(len(v)), esc(ed.join_list([x["project_name"] for x in v]))] for k, v in sorted(outside.items())]
    kinds = ed.join_list([f'{CLASS[k].lower()} ({g["earlier_count"]})' for k, g in r["by_class"].items()])
    explain = (f'<p>{r["only_earlier"]} entries have a value only for {a} and {r["only_later"]} only for {b}. A missing year does not mean that a site closed, and a first value does not mean that a site is new.</p>'
               + (table(["Why the entry is not compared", "Entries", "Which"], listed, caption=f"Entries with a value in both years that are not compared ({sum(len(v) for v in outside.values())})", numeric=(1,), stack=True) if listed else "")
               + "<p>An entry is compared only when evidence shows the same measure, unit, scope and source over two full years. Unknown cases are left out and named. No partial year is scaled up. "
               + (f"Projects compared, by type of storage: {kinds}. " if kinds else "")
               + "Projects that publish early and in detail are more likely to qualify, so the group is not a representative sample. Growth is calculated from the two totals and is not an average of project growth rates.</p>")
    out.append(f'<details><summary>Why {sum(len(v) for v in outside.values())} other entries are not compared</summary>{explain}</details>')
    columns = ("source_project_id", "project_name", "country", "storage_class", "record_type", "earlier_mt", "later_mt", "earlier_coverage", "later_coverage", "earlier_measure", "later_measure", "in_both_years", "in_strict_comparison", "decision", "reason", "earlier_source_url", "later_source_url", "register_doi")
    titles = ["Register entry", "Project", "Country", "Storage type", "Entry type", f"{a} (Mt)", f"{b} (Mt)", f"Coverage of {a}", f"Coverage of {b}", f"Measure in {a}", f"Measure in {b}", "Value in both years", "In strict comparison", "Decision", "Reason", f"Evidence for {a}", f"Evidence for {b}", "Register DOI"]
    show = lambda v: "yes" if v is True else "no" if v is False else "" if v is None else repr(v) if isinstance(v, float) else v  # noqa: E731
    evidence = []
    for x in chosen:
        evidence += [(x[f"{k}_source"], x[f"{k}_source_url"]) for k in ("earlier", "later") if x[f"{k}_source"]]
    formula = (f'CO2CRC added the unrounded amounts of the comparable projects for each year: ({strict["later_mt"]:.8g} − {strict["earlier_mt"]:.8g}) ÷ {strict["earlier_mt"]:.8g} = {100 * strict["change"]:.1f}%.'.replace("= -", "= −") if strict["change"] is not None else "No percentage was calculated.")
    out.append(f'<p class="source-note">Source: {source_link("London Register of Subsurface CO₂ Storage", url=c.london["source_url"])}, {esc(c.london["edition"])} edition. CO2CRC decided which entries are comparable.</p><div class="tools">'
               + export("storage-comparison", f'Download all {len(r["rows"])} entries with inclusion flags (CSV)', titles, [[show(x[k]) for k in columns] for x in r["rows"]])
               + cite(c, f"Recorded CO₂ storage at comparable projects, {a} and {b}", [london(c), *dict.fromkeys(evidence)], formula, "Cite the comparison of projects") + "</div>")
    return "".join(out)


def left_out(decision: str) -> str:
    """The recorded decision as a clause."""
    return {"Excluded: partial year": "one of its years is partial", "Unknown: measure not stated": "its source does not state how the amount was measured", "Excluded: measure changed": "its measure changed between the two years",
            "Excluded: method or source changed": "its source or method changed between the two years", "Unknown: period or scope": "its period or scope is not confirmed", "Not reviewed": "it has not been reviewed"}[decision]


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
