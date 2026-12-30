#!/usr/bin/env python3
"""The first two minutes of the page: one dated figure, this week's developments and the annual comparison.

The seven days, the board comparison and the monitoring check are three separate periods. None is derived from another.
"""

from __future__ import annotations

from datetime import date, timedelta

import dashboard_design as design
import dashboard_editorial as ed
from dashboard_design import cite, table
from dashboard_editorial import count_word, esc, long_date, month_year, plural, source_date, source_link


def day_range(start: str, end: str) -> str:
    """24–30 December 2026, or 28 December 2026 – 3 January 2027."""
    a, b = long_date(start), long_date(end)
    if start[:7] == end[:7]:
        return f'{a.split(" ")[0]}–{b}'
    return f"{a.rsplit(' ', 1)[0] if start[:4] == end[:4] else a} – {b}"


def next_day(iso: str) -> str:
    return (date.fromisoformat(iso) + timedelta(days=1)).isoformat()


def short_date(iso: str) -> str:
    return long_date(iso).rsplit(" ", 1)[0]


def recorded_on(c, event_ids: str) -> str:
    """The day CO2CRC recorded the event, kept apart from the day of the event and the day of the article."""
    ids = ed._ids(event_ids)
    days = [r["briefing_date"] for r in c.fresh if r.get("id") in ids and not r.get("_report")]
    return min(days) if days else ""


def dated(c, event: str, event_ids: str) -> str:
    """Announced 14 December · Recorded by CO2CRC 17 December."""
    day = recorded_on(c, event_ids)
    return " · ".join(x for x in (event, f"Recorded by CO2CRC {short_date(day)}" if day else "") if x)


# ------------------------------------------------------------ this week

def week_items(c) -> list[dict]:
    """Up to three verified developments whose own date falls in the seven days.

    Reviewed rows for this edition come first. Any place left is filled from the records that the source dated inside the
    window, that meet the selection rule and that have usable wording, so a partial list never hides an eligible event.
    A row marked `exclude` keeps its event out: that is an editor's decision, recorded with a reason.
    """
    week = c.week
    rows = [r for r in c.week_rows if week["start"] <= r["event_date"] <= week["end"]]
    decided = {i for r in [*rows, *c.week_excluded] for i in ed._ids(r["event_ids"])}
    out = [{**r, "reviewed_row": True} for r in sorted(rows, key=lambda r: (int(r["order"]), r["event_date"]))][:3]
    seen = [r for r in c.fresh if r.get("id") in decided]
    changes = {k for k in c.stage_changes}
    for r in sorted(c.fresh, key=lambda r: (ed._score(r, changes), r.get("co2crc_relevance") == "high", r.get("pub_date") or "", r.get("id") or ""), reverse=True):
        if len(out) >= 3:
            break
        day = r.get("pub_date") or ""
        if not week["start"] <= day <= week["end"] or not in_window(r, week) or not ed._score(r, changes) or r.get("_report") or r["id"] in decided:
            continue
        text = ed.reader_summary(r, 2)
        url = r.get("url") or ""
        if not text or not url or any(ed._same_event(r, s) for s in seen):
            continue
        seen.append(r)
        place = c.places.get(r["id"], "")
        kind = r.get("instrument_type")
        reviewed = (c.titles.get(r["id"]) or {}).get("reader_title")
        # Why an event matters is a judgement about that event. A record that nobody has reviewed carries none.
        out.append({"headline": reviewed or ed.EVENT_HEADING.get(kind, "Development reported") + (f": {ed.REGION.get(place, place)}" if place else ""), "action": text, "why_it_matters": "",
                    "event_label": f"Reported {short_date(day)}", "jurisdiction": ed.REGION.get(place, place), "event_ids": r["id"], "source_name": c.library.publisher(r), "source_type": "", "source_date": day, "source_url": url,
                    "also_source_name": "", "also_source_date": "", "also_source_url": "", "reviewed_row": False})
    return out


def in_window(record: dict, week: dict) -> bool:
    return week["start"] <= (record.get("briefing_date") or "") <= week["end"]


def late_reports(c) -> list[dict]:
    """Recorded in the seven days, but dated earlier by the publisher. Counted here and never called this week's news."""
    return [r for r in c.fresh if in_window(r, c.week) and not r.get("_report") and "0" < (r.get("pub_date") or "") < c.week["start"]]


def monitoring(c, found: int) -> str:
    """Separates a quiet week from a week that was not fully monitored."""
    days = [d for d in c.coverage.get("days", []) if c.week["start"] <= d["date"] <= c.week["end"]]
    state = ed.assess_coverage({"days": days})
    if not days:
        return "Monitoring for these seven days has not been assessed, so developments may be missing."
    if state["gaps"]:
        n = len(state["gaps"])
        return f"Monitoring was incomplete on {count_word(n)} of the {count_word(len(days))} weekdays, so developments may be missing."
    if state["holidays"]:
        n = len(state["holidays"])
        return f"No briefing was scheduled on {ed.day_list(state['holidays'])} because of public holidays. All other scheduled monitoring was completed."
    return "All scheduled monitoring was completed." + ("" if found else " This was a quiet week, not a gap in monitoring.")


def this_week(c) -> str:
    items, late = week_items(c), late_reports(c)
    out = ['<section class="week" aria-labelledby="week"><h2 id="week">This week in CCS</h2>', f'<p class="when">{day_range(c.week["start"], c.week["end"])}</p>']
    if items:
        cards = []
        for i in items:
            also = "; " + source_link(i["also_source_name"], url=i["also_source_url"]) if i["also_source_name"] else ""
            why = f'<p><span class="lbl">Why it matters</span>{esc(i["why_it_matters"])}</p>' if i["why_it_matters"] else ""
            cards.append(f'<article class="devcard"><h3>{esc(i["headline"])}</h3><p class="where">{esc(". ".join(x for x in (i["jurisdiction"], dated(c, i["event_label"], i["event_ids"])) if x))}</p>'
                         f'<p>{esc(i["action"])}</p>{why}<p class="src">Source: {source_link(i["source_name"], i["source_type"], "", i["source_url"])}{also}</p></article>')
        out.append(f'<div class="cards{" two" if len(cards) == 2 else ""}">' + "".join(cards) + "</div>")
        rough = [i for i in items if not i["reviewed_row"]]
        if len(rough) == len(items):
            out.append('<p class="source-note">These entries use CO2CRC’s recorded summaries. They have not had a separate editorial review.</p>')
        elif rough:
            out.append(f'<p class="source-note">{esc(ed.join_list([i["headline"] for i in rough]))}: {plural(len(rough), "this entry uses", "these entries use")} CO2CRC’s recorded summary and {plural(len(rough), "has", "have")} not had a separate editorial review.</p>')
    else:
        out.append("<p>No significant development dated within these seven days was verified.</p>")
    note = monitoring(c, len(items))
    if late:
        note += f' {count_word(len(late)).capitalize()} {plural(len(late), "report", "reports")} recorded this week {plural(len(late), "is", "are")} dated earlier and {plural(len(late), "is", "are")} not counted as this week’s news.'
    out.append(f'<p class="source-note">{esc(note)} <a href="#changed">Developments since the last board edition</a></p></section>')
    return "".join(out)


# ------------------------------------------------------- the bigger picture

def bigger_picture(c) -> str:
    from reliability_dashboard import GCCSI_NAME, LEAD_NOTE, annual_change, lead_sources, weekly_lead
    point, pair = weekly_lead(c), annual_change(c)
    if point:
        return ('<section class="picture" aria-labelledby="picture"><h2 id="picture">The bigger picture</h2>'
                f'<h3>{esc(point["heading"])}.</h3><p>{esc(point["text"])}</p><p><a href="#{point["section"]}">Read more in {esc(point["label"].lower())}</a></p></section>')
    if not pair:
        return ""
    old, now = c.gccsi["previous_edition"], c.gccsi
    was, asof, old_edition = month_year(old["data_asof"]), month_year(now["data_asof"]), old["edition"]
    rows = [[esc(i["name"]), f'{i["old"]:g}{i["unit"]}', f'{i["new"]:g}{i["unit"]}', esc(design.signed(i["change"]))] for i in pair]
    return (
        f'<section class="picture" aria-labelledby="picture"><h2 id="picture">The bigger picture</h2><p class="when source-note">{was} to {asof}</p><div class="lead"><div>'
        f'<h3>{esc(headline(*pair))}</h3><p>{LEAD_NOTE}</p><p><a href="#deployment">Explore deployment in section 3</a></p></div>'
        f'<div><figure class="chart"><figcaption><b>Growth in operating facilities and capture capacity</b><span>Percentage change, {was} to {asof}</span></figcaption>'
        f'<div role="img" aria-label="Two horizontal bars that both start at zero. {esc("; ".join(i["name"] + ": " + i["values"] + ", " + design.signed(i["change"]) for i in pair))}.">{design.change_bars(pair)}</div></figure>'
        f'<p class="source-note">Source: {source_link(f"{GCCSI_NAME}, {old_edition} report summary", url=old.get("source_url") or "")} and {source_link(now["edition"] + " report", url=now["source_url"])}</p>'
        '<details><summary>View data</summary>' + table(["Measure", was, asof, "Change"], rows, numeric=(1, 2, 3), caption="Operating facilities and capture capacity") + "</details>"
        + cite(c, "Change in operating facilities and capture capacity", lead_sources(c), calculation(pair), "Cite change in operating facilities and capture capacity")
        + "</div></div></section>")


def headline(sites: dict, amount: dict) -> str:
    """The finding in one sentence, from unrounded values."""
    def moved(i: dict, up: str, down: str) -> str:
        size = f'{abs(ed.rounded(100 * i["change"], 0))}%'
        return "did not change" if i["change"] == 0 else f'{up if i["change"] > 0 else down} by {size}'
    link = "while" if sites["change"] != amount["change"] else "and"
    return f'The number of operating CCS facilities {moved(sites, "grew", "fell")}, {link} capture capacity {moved(amount, "increased", "decreased")}.'


def calculation(pair: list[dict]) -> str:
    """The inputs and unrounded result of each percentage, for a citation."""
    return "CO2CRC calculated the changes. " + " ".join(f'{i["name"]}: ({i["new"]:g} − {i["old"]:g}) ÷ {i["old"]:g} = {round(100 * i["change"], 4):g}%.' for i in pair)
