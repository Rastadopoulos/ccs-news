"""The three printed forms of the page: executive brief, analytical report and full report with technical appendix.

There is one set of facts. The brief is a short layout built from the same measures and rows as the page. The report and
the appendix are the page itself, with print rules that leave parts out or open them. This module adds what paper needs:
numbered references, a country table in place of the interactive map, and a heading that says what the reader is holding.
"""
from __future__ import annotations

import html as _html
import re

import dashboard_editorial as ed
from dashboard_design import esc, table
from dashboard_editorial import as_number, long_date, mt

# Headings whose evidence sits in a closed table. The report leaves out the heading with the table; the appendix prints both.
REPORT_OMITS = ("watchlist", "funding-reported", "nearby", "regions", "research-evidence", "source-differences", "eu-projects")
# Parts that are controls, or that repeat a table, and so never carry a reference number.
UNPRINTED = re.compile(r'\b(?:maplayout|citation-choice|printbrief|uses|downloads|norep)\b')
VOID = {"area", "base", "br", "col", "hr", "img", "input", "link", "meta", "source", "track", "wbr", "option"}
TAG = re.compile(r"<script\b.*?</script>|<(/?)([a-zA-Z][\w-]*)([^>]*)>", re.S)

CHOICES = (
    ("brief", "Executive brief", "2 pages. This week, the main figures, CO2CRC assessment and sources."),
    ("report", "Analytical report", "About 15 pages. Charts, Australian projects, funding, policy, methods and references. Your browser’s own print command also gives this report."),
    ("appendix", "Full report and technical appendix", "The whole dashboard with every table, calculation, correction and source, whatever you have searched for. It may exceed 170 pages."),
)


def menu() -> str:
    """The short brief is one press away. The two longer forms sit beside it."""
    rest = "".join(f'<li><button type="button" data-print="{k}"><b>{name}</b><span>{text}</span></button></li>' for k, name, text in CHOICES)
    return ('<div class="printmenu" hidden><button type="button" class="btn" id="print-brief" data-print="brief">Print brief</button>'
            f'<details><summary class="btn">Other formats</summary><ul>{rest}</ul></details></div>')


def heading(c) -> str:
    """Printed under the masthead, so that a loose copy explains itself."""
    day = long_date(c.build_date)
    return (f'<div class="printonly printhead"><p class="in-report"><b>Analytical report, {day}.</b> Numbers in brackets refer to the reference list at the end. '
            'Supporting tables and the full source library are in the technical appendix and the online edition.</p>'
            f'<p class="in-appendix"><b>Full report and technical appendix, {day}.</b> The whole dashboard, with every table open. The source library is complete and does not depend on any search or filter in use when this copy was printed.</p></div>')


def country_table(c, countries: dict, limit: int = 20) -> str:
    """What the interactive map shows, as a table for paper."""
    s = c.london["summary"]
    rows = []
    for name, d in countries.items():
        g, r, f = d.get("gccsi") or {}, d.get("register") or {}, d.get("funding") or {}
        operating, building = as_number(g.get("operating")), as_number(g.get("construction"))
        if not operating and not building:
            continue
        capacity, stored, dedicated = as_number(g.get("capacity_mtpa")), as_number(r.get("cumulative_mt")), as_number(f.get("dedicated_aud"))
        rows.append((-(operating or 0), -(building or 0), name, [
            esc(ed.REGION.get(name, name)), "Not listed" if operating is None else f"{operating:g}", "Not listed" if building is None else f"{building:g}", mt(capacity, 1, True) if capacity is not None else "Not published",
            mt(stored) if stored is not None else "No entry", ed.money(dedicated) if dedicated else "None found"]))
    rows.sort(key=lambda r: r[:3])
    if not rows:
        return ""
    more = f" The other {len(rows) - limit} countries are in the technical appendix and the online edition." if len(rows) > limit else ""
    asof = ed.month_year(c.gccsi["data_asof"])
    return ('<div class="printonly">' + table(
        ["Country", "Operating facilities", "Facilities under construction", "Operating design capture capacity", f'Recorded CO₂ volumes, {s["year_start"]}–{s["year_end"]}', "CCS-specific programme limits"],
        [r[3] for r in rows[:limit]], numeric=(1, 2, 3, 4, 5), caption=f"Countries with facilities in operation or under construction, {asof}")
        + f'<p class="source-note">This table replaces the interactive map on paper. Sources: {ed.source_link("Global CCS Institute", url=c.gccsi["source_url"])}, {esc(c.gccsi["dataset"])}; '
        f'{ed.source_link("London Register", url=c.london["source_url"])}, {esc(c.london["edition"])} edition; CO2CRC programme table. The columns come from different datasets and years, so they cannot be divided by one another.{more}</p></div>')


def numbered(c, parts: dict[str, str], skip: tuple[str, ...] = ()) -> tuple[dict[str, str], str]:
    """Marks what the report leaves out, numbers every link it prints and returns the reference list.

    The number is an attribute that only print rules show, so the words on the page do not change.
    """
    found: dict[str, tuple[int, str]] = {}
    out = {}
    for key, html in parts.items():
        if key in skip:
            out[key] = html
            continue
        built, last, stack, omit = [], 0, [], False
        for m in TAG.finditer(html):
            if not m.group(2):
                continue
            closing, tag, attrs = m.group(1), m.group(2).lower(), m.group(3)
            if closing:
                while stack and stack.pop()[0] != tag:
                    pass
                continue
            name = re.search(r'\bid="([^"]+)"', attrs)
            hidden = bool(stack and stack[-1][1])
            extra = ""
            if not stack:
                if tag in ("h2", "h3", "section"):
                    omit = bool(name and name.group(1) in REPORT_OMITS)
                if omit:
                    hidden, extra = True, "" if "citation-choice" in attrs else "norep"
            if tag == "details" and "keep" not in attrs or UNPRINTED.search(attrs):
                hidden = True
            link = re.search(r'\bhref="(https?://[^"]+)"', attrs) if tag == "a" and not hidden else None
            if link:
                url = link.group(1)
                if url not in found:
                    words = re.sub("<[^>]+>", "", html[m.end():html.index("</a>", m.end())])
                    found[url] = (len(found) + 1, words)
                built.append(html[last:m.end(2)] + f' data-n="{found[url][0]}"')
                last = m.end(2)
            elif extra:
                built.append(html[last:m.end(2)])
                last = m.end(2)
                if 'class="' in attrs:
                    attrs_at = html.index('class="', m.end(2)) + 7
                    built.append(html[last:attrs_at] + "norep ")
                    last = attrs_at
                else:
                    built.append(' class="norep"')
            if tag not in VOID and not attrs.endswith("/"):
                stack.append((tag, hidden))
        out[key] = "".join(built) + html[last:]
    # Two addresses can lead to one document at one place, such as a DOI and the page it opens. They share a number.
    texts: dict[str, int] = {}
    final = {}
    for url, (_, words) in found.items():
        entry = esc(c.library.reference(_html.unescape(words), _html.unescape(url)))
        final[url] = texts.setdefault(entry, len(texts) + 1)
    numbers = {str(n): str(final[url]) for url, (n, _) in found.items()}
    out = {k: v if k in skip else re.sub(r' data-n="(\d+)"', lambda m: f' data-n="{numbers[m.group(1)]}"', v) for k, v in out.items()}
    listed = "".join(f"<li>{t}</li>" for t in texts)
    return out, f'<section class="printonly refs"><h2>References</h2><p>These documents support the main text of this printed copy. Each entry gives a page or section where one was recorded.</p><ol>{listed}</ol></section>'
