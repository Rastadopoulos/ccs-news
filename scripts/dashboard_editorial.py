#!/usr/bin/env python3
"""Reader-facing wording, formatting and editorial rules for the dashboard.

Every generator that puts words or numbers in front of a reader uses this
module, so a term is defined once. The rules are explained in
dashboard/EDITORIAL_STYLE_GUIDE.md. Everything here is deterministic: no model,
network call or manual step is involved in a weekly build.
"""

from __future__ import annotations

import csv
import html
import re
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CURATION = ROOT / "dashboard" / "data" / "curation"

PUBLICATION = "Global Carbon Capture and Storage Monitor"
SUBTITLE = "Projects, investment, policy and storage performance worldwide"
PUBLISHER = "CO2CRC"
PLACE = "Melbourne, Australia"


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def esc(value: object) -> str:
    return html.escape(str("" if value is None else value), quote=True)


# --------------------------------------------------------------- numbers

def as_number(value: object) -> float | None:
    """None when the value is missing or unreadable. Missing is never zero."""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _trim(value: float, places: int) -> str:
    text = f"{value:,.{places}f}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def money(value: object, symbol: str = "A$") -> str:
    """'A$127.7 billion'. Missing stays missing."""
    amount = as_number(value)
    if amount is None:
        return "No published figure"
    size = abs(amount)
    for limit, word in ((999.95e6, "billion"), (999.5e3, "million")):
        if size >= limit:
            unit = 1e9 if word == "billion" else 1e6
            return f"{symbol}{amount / unit:,.1f} {word}"
    return f"{symbol}{amount:,.0f}"


def tonnes(mt: object, per_year: bool = False) -> str:
    """Prose quantity from a value in million tonnes. A small positive value keeps its size."""
    value = as_number(mt)
    if value is None:
        return "Data unavailable"
    suffix = " per year" if per_year else ""
    if value == 0 or abs(value) >= 1:
        return f"{_trim(value, 1)} million tonnes{suffix}"
    return f"{value * 1e6:,.0f} tonnes{suffix}"


def mt(value: object, places: int = 1, per_year: bool = False) -> str:
    """Compact table quantity: '62.5 Mt/year'."""
    number = as_number(value)
    if number is None:
        return "Data unavailable"
    return f"{number:,.{places}f} Mt{'/year' if per_year else ''}"


def percent(part: object, whole: object, places: int = 1) -> str:
    a, b = as_number(part), as_number(whole)
    if a is None or not b:
        return "Not calculated"
    return f"{100 * a / b:.{places}f}%"


def growth(new: object, old: object) -> str | None:
    """Whole-percentage change, or None from a zero or missing base."""
    a, b = as_number(new), as_number(old)
    if a is None or not b:
        return None
    return f"{100 * (a - b) / b:.0f}%"


NUMBER_WORDS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")


def count_word(n: int) -> str:
    return NUMBER_WORDS[n] if 0 <= n < len(NUMBER_WORDS) else f"{n:,}"


def plural(n: int, one: str, many: str | None = None) -> str:
    return one if n == 1 else (many or one + "s")


# ----------------------------------------------------------------- dates

def month_year(value: str) -> str:
    """'2026-07' -> 'July 2026'."""
    return date.fromisoformat(f"{value[:7]}-01").strftime("%B %Y")


def long_date(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{d.day} {d:%B %Y}"


def source_date(value: str | None) -> str:
    """Format an ISO date or month; pass through a stated period such as 'Q2 2026'."""
    value = value or ""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return long_date(value)
    if re.fullmatch(r"\d{4}-\d{2}", value):
        return month_year(value)
    return value


def month_range(dates) -> str:
    """'May–Dec 2026' from ISO dates, so period labels follow the data."""
    days = sorted(d for d in dates if re.fullmatch(r"\d{4}-\d{2}-\d{2}", d or ""))
    if not days:
        return "no dated records"
    first, last = date.fromisoformat(days[0]), date.fromisoformat(days[-1])
    if (first.year, first.month) == (last.year, last.month):
        return f"{first:%b %Y}"
    if first.year == last.year:
        return f"{first:%b}–{last:%b %Y}"
    return f"{first:%b %Y}–{last:%b %Y}"


def join_list(items: list[str], word: str = "and") -> str:
    items = [str(i) for i in items]
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} {word} {items[-1]}" if items else ""


def day_list(isos: list[str]) -> str:
    """'25 and 28 December 2026', and across months '25 and 28 December 2026, and 1 January 2027'."""
    months: dict[str, list[str]] = {}
    for iso in sorted(isos):
        months.setdefault(iso[:7], []).append(iso)
    groups = [join_list([str(int(d[8:])) for d in days]) + " " + long_date(days[0]).split(" ", 1)[1] for days in months.values()]
    return groups[0] if len(groups) == 1 else ", ".join(groups[:-1]) + ", and " + groups[-1] if groups else ""


# ----------------------------------------------------- reader-facing labels
# Internal values on the left stay unchanged in the data and in filters.

SOURCE_TYPE = {"daily_news": "Regular news monitoring", "periodic_report": "Periodic industry report"}

STAGE = {  # in display order; permitting and engineering can overlap
    "feasibility": "Feasibility",
    "in development (pre-FID)": "Development before investment approval",
    "pre-FEED": "Early engineering",
    "FEED": "Front-end engineering and design",
    "permit application": "Permit application",
    "permitted": "Permitted",
    "FID/financial close": "Final investment decision or financial close",
    "construction": "Under construction",
    "commissioning": "Commissioning",
    "operating": "Operating",
    "suspended": "Suspended",
    "cancelled": "Cancelled",
    "unmapped": "Not classified",
}

VALUE_CHAIN = {
    "capture": "Capture", "transport": "Transport", "storage": "Storage",
    "whole-chain": "Full capture-to-storage chain", "utilisation": "Utilisation",
    "DAC": "Direct air capture", "BECCS": "Bioenergy with CCS",
    "MMV-MRV": "Monitoring and verification", "mineralisation": "Mineralisation",
    "marine-CDR": "Marine carbon dioxide removal", "not-applicable": "General",
    "unclassified": "Not classified",
}

SECTOR = {
    "projects": "Projects (general)", "policy": "Policy (general)", "markets": "Markets (general)",
    "technology": "Technology (general)", "media": "Media and commentary", "DAC": "Direct air capture",
    "unclassified": "Not classified",
}

TONE = {"negative": "Critical", "neutral": "Neutral", "positive": "Supportive"}

POLICY_CLASS = {
    "legally binding requirement": ("Legally binding requirement",
                                    "An obligation established through legislation or regulation."),
    "government target": ("Government target or proposal",
                          "A stated government objective or proposed measure. Its legal status is shown separately."),
    "adopted support measure": ("Adopted support measure",
                                "Financial support or eligibility that a government has put in place."),
    "corporate milestone": ("Corporate milestone",
                            "A company's intended development, investment or operating milestone."),
    "commercial deadline": ("Commercial or decision deadline",
                            "A contractual, tender, procurement or requested decision date."),
}

FUNDING_CATEGORY = {
    "ccs_public_funding_event": ("Government funding announcements",
                                 "Grants, contracts and other public support reported in individual announcements. These may also form part of a programme total."),
    "private_investment": ("Private investment",
                           "Company investment, venture funding and loans reported for CCS."),
    "project_capex": ("Estimated project development costs",
                      "Reported cost of developing whole projects. Some include plant that is not CCS."),
    "supplier_contract": ("Supplier contracts",
                          "Payments to contractors. These are already part of a project's cost and are not added to it."),
    "cancelled_project_capex": ("Cancelled project expenditure",
                                "Planned cost of projects that were cancelled."),
    "withdrawn_or_redirected_public_funding": ("Withdrawn or redirected public funding",
                                               "Government support that was withdrawn or moved to another purpose."),
}

STATUS_WEIGHT_LABEL = {"announced": "Announced amounts", "allocated": "Allocated amounts",
                       "committed": "Committed amounts", "spent": "Spent amounts",
                       "cancelled": "Cancelled amounts", "na": "Amounts outside the scenario"}

STORAGE_CLASS = {
    "eor": ("Enhanced oil recovery",
            "CO₂ is injected into an oil reservoir to increase oil production. Reported volumes may include recycled CO₂."),
    "dedicated": ("Dedicated geological storage",
                  "CO₂ is injected primarily to retain it underground."),
    "associated": ("Associated storage",
                   "CO₂ separated during gas production is reinjected as part of that operation."),
}

REGION = {"EU bloc": "European Union-wide measures", "Global / unallocated": "Global or no single location"}

# Definitions used in the glossary and the inline term links.
GLOSSARY = [
    ("ccs", "CCS", "Carbon capture and storage. CO₂ is captured, transported and stored underground for the long term."),
    ("ccus", "CCUS", "Carbon capture, utilisation and storage. It adds the use of captured CO₂ in products or processes. Utilisation does not automatically provide permanent storage or an equivalent emissions reduction."),
    ("co2", "CO₂", "Carbon dioxide."),
    ("co2e", "CO₂e", "Carbon dioxide equivalent. A common unit for the climate effect of different greenhouse gases. It is not interchangeable with CO₂."),
    ("mt", "Mt", "Megatonne: one million tonnes."),
    ("mtpa", "Mt/year (Mtpa)", "Million tonnes per year."),
    ("design-capacity", "Design capacity", "The rate a facility is designed to achieve under specified conditions, also called nameplate capacity. Actual performance may differ."),
    ("capacity-utilisation", "Capacity utilisation", "Actual throughput in a period divided by design capacity for the same period. It is calculated only when both figures are comparable."),
    ("feed", "FEED", "Front-end engineering and design. Detailed engineering that sets project scope, technical requirements and cost before investment approval."),
    ("fid", "FID", "Final investment decision. Formal approval by the owners to invest. It does not establish that construction has started or that the project will operate."),
    ("commissioning", "Commissioning", "Testing a facility and bringing it into operation."),
    ("eor", "EOR", "Enhanced oil recovery. CO₂ is injected into an oil reservoir to increase oil production. Gross injection, recycled CO₂ and permanently stored CO₂ are different quantities."),
    ("dedicated-storage", "Dedicated geological storage", "Storage undertaken primarily to retain CO₂ underground."),
    ("associated-storage", "Associated storage or reinjection", "CO₂ separated during gas production and reinjected as part of that operation. The purpose varies by project."),
    ("mmv", "MMV", "Monitoring, measurement and verification. It assesses storage performance and the behaviour of injected CO₂."),
    ("mrv", "MRV", "Measurement, reporting and verification. It quantifies and reports emissions or emissions reductions."),
    ("dac", "DAC", "Direct air capture. CO₂ is removed directly from ambient air."),
    ("daccs", "DACCS", "Direct air carbon capture and storage: direct air capture followed by geological storage."),
    ("beccs", "BECCS", "Bioenergy with carbon capture and storage. Net removal depends on lifecycle emissions, biomass sourcing and storage performance."),
    ("cdr", "CDR", "Carbon dioxide removal: taking CO₂ from the atmosphere and storing it durably."),
    ("capex", "Capex", "Capital expenditure: the estimated or actual cost of developing physical assets."),
    ("gccsi", "GCCSI", "Global CCS Institute, publisher of the Global Status of CCS report (GSR)."),
    ("iea", "IEA", "International Energy Agency, publisher of the CCUS Projects Database."),
    ("nzia", "NZIA", "Net-Zero Industry Act, the European Union regulation that sets a 2030 target for CO₂ injection capacity."),
]


def term(key: str, text: str) -> str:
    """Inline link to a glossary entry."""
    if key not in {g[0] for g in GLOSSARY}:
        raise KeyError(f"no glossary entry {key!r}")
    return f'<a class="term" href="#def-{key}">{esc(text)}</a>'


# --------------------------------------------------------------- coverage

# Weekdays on which no briefing is scheduled. Keep in step with the HOLIDAYS list
# in .github/workflows/deadman-check.yml.
NO_BRIEFING_DAYS = {
    "2026-06-08": "King's Birthday", "2026-09-25": "AFL Grand Final Friday",
    "2026-11-03": "Melbourne Cup Day", "2026-12-25": "Christmas Day",
    "2026-12-28": "Boxing Day holiday", "2027-01-01": "New Year's Day",
    "2027-01-26": "Australia Day", "2027-03-08": "Labour Day",
    "2027-03-26": "Good Friday", "2027-03-27": "Easter Saturday",
    "2027-03-28": "Easter Sunday", "2027-03-29": "Easter Monday",
    "2027-04-25": "Anzac Day", "2027-06-14": "King's Birthday",
    "2027-11-02": "Melbourne Cup Day", "2027-12-25": "Christmas Day",
    "2027-12-26": "Boxing Day", "2027-12-27": "Christmas Day holiday",
    "2027-12-28": "Boxing Day holiday",
    # The 2027 AFL Grand Final Friday is not yet gazetted; add it here, in the two
    # workflows and in the two routine prompts once it is.
}

# These two run every weekday, public holidays included, so their failure on a
# holiday is a genuine gap. The other samplers follow the briefing schedule.
RUNS_ON_HOLIDAYS = {"RSS floor", "Google Alerts"}

FEED_LABEL = {
    "production candidates": "daily news search", "RSS floor": "news feeds",
    "Google Alerts": "news alerts", "shadow sampler": "independent cross-check",
    "briefing facts": "daily briefing records",
}


def assess_coverage(coverage: dict) -> dict:
    """Separate scheduled interruptions from genuine monitoring failures.

    state: complete | scheduled interruption | partial | partial with interruption
    """
    holidays, gaps = [], {}
    for day in coverage.get("days", []):
        iso = day["date"]
        failed = [f["source"] for f in day.get("feeds", []) if f.get("technical_status") != "reachable"]
        if day.get("facts_file_status", "reachable") != "reachable":
            failed.append("briefing facts")
        if iso in NO_BRIEFING_DAYS:
            holidays.append(iso)
            failed = [f for f in failed if f in RUNS_ON_HOLIDAYS]
        if failed:
            gaps[iso] = [FEED_LABEL.get(f, "a monitoring source") for f in failed]
    state = {(False, False): "complete", (True, False): "scheduled interruption",
             (False, True): "partial", (True, True): "partial with interruption"}[(bool(holidays), bool(gaps))]
    return {"state": state, "holidays": holidays, "gaps": gaps}


def coverage_note(coverage: dict) -> str:
    """Plain-language account of the last fortnight's monitoring."""
    found = assess_coverage(coverage)
    parts = []
    if found["holidays"]:
        names = join_list([NO_BRIEFING_DAYS[d] for d in found["holidays"]])
        one = len(found["holidays"]) == 1
        parts.append(f"{'No briefing was' if one else 'No briefings were'} scheduled for {day_list(found['holidays'])} because of "
                     f"{'an Australian public holiday' if one else 'Australian public holidays'} ({names}).")
    if found["gaps"]:
        sources = sorted({s for v in found["gaps"].values() for s in v})
        parts.append(f"Monitoring was incomplete on {day_list(list(found['gaps']))}, affecting the {join_list(sources)}. "
                     "Developments during this period may be underrepresented.")
    if found["state"] == "complete":
        parts.append("All scheduled monitoring in the 14 days to publication was completed.")
    elif found["state"] == "scheduled interruption":
        parts.append("All other scheduled monitoring in the 14 days to publication was completed.")
    return " ".join(parts)


# --------------------------------------------------- reporting period

def comparison_period(editions: list[str], build_date: str, first_record: str) -> dict:
    """The period since the previous published edition.

    Only editions before the build date count, so a same-day rebuild keeps its
    period and a rebuild of an old edition never looks ahead.
    """
    earlier = sorted(e for e in editions if re.fullmatch(r"\d{4}-\d{2}-\d{2}", e) and e < build_date)
    start = earlier[-1] if earlier else min(first_record or build_date, build_date)
    days = (date.fromisoformat(build_date) - date.fromisoformat(start)).days
    return {"start": start, "end": build_date, "days": days,
            "first_edition": not earlier, "extended": bool(earlier) and days > 7}


def published_editions(folder: Path) -> list[str]:
    return [p.stem for p in folder.glob("????-??-??.html")] if folder.exists() else []


def period_sentence(period: dict) -> str:
    start, end = long_date(period["start"]), long_date(period["end"])
    if period["first_edition"]:
        return f"This is the first edition. It covers developments recorded from {start} to {end}."
    if period["extended"]:
        return (f"This edition covers an extended reporting period of {period['days']} days, "
                f"from the previous edition of {start} to {end}.")
    return f"Developments recorded since the previous edition of {start}, up to {end}."


def in_period(record: dict, period: dict) -> bool:
    """By the date CO2CRC recorded it, so a report that arrives late is still covered once."""
    day = record.get("briefing_date") or ""
    after = day >= period["start"] if period["first_edition"] else day > period["start"]
    return after and day <= period["end"]


# ----------------------------------------------------- selecting developments

RELATIVE_TIME = re.compile(
    r"\b(today|yesterday|tomorrow|recently|last (?:week|month|year)|this (?:week|month|year|autumn|spring|summer|winter)"
    r"|next (?:week|month|year)|earlier this)\b", re.I)

# What a type of event means. Definitions only: they never claim a particular
# project will succeed, so they are safe to print without a person checking.
EVENT_MEANING = {
    "project-FID": "A final investment decision is the owners' formal approval to invest. It does not establish that the project will enter operation.",
    "project-cancellation": "Capacity from a cancelled or withdrawn project is no longer expected on the original schedule.",
    "permit": "A permit authorises the activity it describes. It is not an investment decision.",
    "grant-funding": "An award sets out support that is usually paid in stages and subject to conditions. It is not the same as money spent.",
    "policy": "Policy settings affect whether projects can obtain approvals, revenue and finance. A proposal is not yet law.",
    "tax-credit": "A tax credit supports projects only once they qualify and operate.",
    "incentive": "An incentive supports projects only once they meet its conditions.",
}


def clean_sentences(text: str, limit: int = 3) -> str:
    """Up to `limit` sentences, dropping any whose meaning depends on the day it was read."""
    kept = [s for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Þ0-9€£])", (text or "").strip())
            if s and not RELATIVE_TIME.search(s)]
    return " ".join(kept[:limit])


def valid_briefs(rows: list[dict], build_date: str) -> list[dict]:
    """Dated editorial entries that apply to this edition. Expired ones cannot return."""
    return [r for r in rows if r["valid_from"] <= build_date <= r["valid_until"]]


def _ids(value: str | None) -> set[str]:
    return {v.strip() for v in (value or "").split("|") if v.strip()}


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]{4,}", (text or "").lower())
            if w not in {"carbon", "capture", "storage", "project", "with", "from", "into", "after", "final", "decision"}}


def _same_event(a: dict, b: dict) -> bool:
    wa, wb = _words(a.get("headline")), _words(b.get("headline"))
    return bool(wa and wb) and len(wa & wb) / min(len(wa), len(wb)) >= 0.5


def _score(record: dict, stage_ids: set[str]) -> int:
    kind, status = record.get("instrument_type"), record.get("commitment_status")
    if record.get("section") == "media" or status == "na" and kind not in ("policy",):
        return 0
    if kind == "project-FID" and status == "committed":
        return 6
    if record["id"] in stage_ids:
        return 5
    if kind == "project-cancellation":
        return 5
    if kind == "grant-funding" and (record.get("amount_aud") or 0) >= 1e8:
        return 4
    if kind in ("policy", "tax-credit", "incentive") and record.get("co2crc_relevance") == "high":
        return 3
    return 0


def select_developments(records: list[dict], period: dict, briefs: list[dict],
                        stage_changes: list[dict], limit: int = 6) -> tuple[list[dict], list[dict]]:
    """(cards, other developments) for the reporting period.

    A dated editorial brief is used where one is valid. Any other place is filled
    from structured records, so an unattended build always reflects its own data.
    """
    current = {r["id"]: r for r in records if in_period(r, period)}
    stage_ids = {r["event_id"] for r in stage_changes
                 if r.get("proposal") == "include" and r.get("review_status") == "reviewed"}
    cards, used, seen = [], set(), []
    chosen = [b for b in valid_briefs(briefs, period["end"]) if b["placement"] in ("key", "both")]
    for b in sorted(chosen, key=lambda b: int(b["priority"])):
        ids = _ids(b["event_ids"])
        if not ids & set(current):
            continue
        used |= ids | _ids(b.get("related_event_ids"))
        seen.append({"headline": b["headline"]})
        cards.append({**b, "origin": "brief", "event_ids": sorted(ids)})
    seen += [current[i] for i in used if i in current]
    ranked = sorted((r for r in current.values() if r["id"] not in used and _score(r, stage_ids)),
                    key=lambda r: (_score(r, stage_ids), r.get("co2crc_relevance") == "high", r["briefing_date"], r["id"]),
                    reverse=True)
    automatic = []
    for r in ranked:
        if any(_same_event(r, s) for s in seen):
            continue
        seen.append(r)
        kind = "permit" if r["id"] in stage_ids and "permit" in (r.get("headline") or "").lower() else r.get("instrument_type")
        automatic.append({
            "origin": "record", "event_ids": [r["id"]], "headline": r.get("headline") or "",
            "summary": clean_sentences(r.get("summary")), "why_it_matters": EVENT_MEANING.get(kind, ""),
            "source_name": r.get("source") or "", "source_type": "", "source_url": r.get("url") or "",
            "source_date": r.get("pub_date") or r["briefing_date"], "current_status": "",
        })
    space = max(0, limit - len(cards))
    # A card needs a summary and must read correctly on any later date.
    ready = [a for a in automatic if a["summary"] and not RELATIVE_TIME.search(a["headline"])]
    cards += ready[:space]
    shown = {i for c in cards[:limit] for i in c["event_ids"]}
    others = [c for c in cards[limit:]] + [a for a in automatic if not shown & set(a["event_ids"]) and a not in cards]
    return cards[:limit], others


def progress_label(record: dict, stage_changes: dict[str, dict]) -> str:
    """What happened to the project, and only where a record supports it. Never taken from tone."""
    change = stage_changes.get(record.get("id"))
    if change:
        return STAGE.get(change["new_stage"], "")
    if record.get("commitment_status") == "cancelled" or record.get("instrument_type") == "project-cancellation":
        return "Project or support withdrawn"
    if record.get("instrument_type") == "project-FID" and record.get("commitment_status") == "committed":
        return "Final investment decision reported"
    return ""


def recorded_in_period(brief: dict, records: list[dict], period: dict) -> bool:
    """True when a record behind a dated brief falls in this edition's period."""
    ids = _ids(brief["event_ids"])
    return any(r.get("id") in ids and in_period(r, period) for r in records)


def milestone_status(row: dict, build_date: str) -> str:
    """A date passing never turns a milestone into a completed one."""
    if row["relevant_date"] < build_date:
        return row.get("status_after_date") or "Date passed; outcome unconfirmed"
    return row["status"]


def review_warnings(build_date: str, briefs: list[dict], technology: list[dict], milestones: list[dict],
                    period: dict, automatic: int) -> list[str]:
    """Internal notes for a person to act on. Printed by the build, never on the page."""
    notes = []
    if automatic:
        notes.append(f"{automatic} key development card(s) use the recorded summary. To add reviewed wording, "
                     "write a dated row in curation/edition-briefs.csv")
    for name, rows in (("edition-briefs", briefs), ("technology-briefs", technology)):
        if not valid_briefs(rows, build_date):
            notes.append(f"no entry in curation/{name}.csv is valid for {build_date}")
    for m in milestones:
        if m["relevant_date"] < build_date and "unconfirmed" in milestone_status(m, build_date):
            notes.append(f'policy milestone {m["milestone_id"]}: date passed ({m["date_label"]}), outcome unconfirmed')
    old = [m["milestone_id"] for m in milestones
           if (date.fromisoformat(build_date) - date.fromisoformat(m["reviewed"])).days > 90]
    if old:
        notes.append(f"{len(old)} policy milestone(s) not reviewed for more than 90 days: {', '.join(old[:6])}")
    if period["extended"]:
        notes.append(f'reporting period is {period["days"]} days; check that no edition is missing from dashboard/snapshots')
    return notes


# --------------------------------------------------------- sources, citation

def source_kind(record: dict, source_type: str) -> str:
    """Describe the source only as far as the record supports."""
    name = (record.get("source") or "").lower()
    if source_type == "periodic_report":
        return "Quarterly industry report" if "quarterly" in name else "Periodic industry report"
    if "press release" in name or "media release" in name:
        return "Company or organisation release"
    if any(w in name for w in ("european commission", "council of the eu", "canada.ca", "gov.uk", "ministry of")):
        return "Official publication"
    if record.get("section") == "media":
        return "Media report or commentary"
    return "News or industry report"


def source_link(name: str, kind: str = "", when: str = "", url: str = "") -> str:
    label = esc(name) + (f" ({esc(kind.lower())})" if kind else "")
    linked = f'<a href="{esc(url)}" target="_blank" rel="noopener">{label}</a>' if url else label
    return linked + (f", {esc(source_date(when))}" if when else "")


def citation(build_date: str, item: str = "", basis: str = "", url: str = "") -> str:
    text = f"{PUBLISHER} ({build_date[:4]}). {PUBLICATION}. {long_date(build_date)} edition."
    if item:
        text += f" {item}."
        if basis:
            text += f" Based on {basis}."
        if url:
            text += f" {url}"
        return text
    return f"{text} {PLACE}."


# ------------------------------------------------- checks on the finished page

# Internal wording that must not reach a reader. Matched against rendered text.
PROHIBITED = [
    "canonical", "crosswalk", "corpus", "latest facts file", "retry-candidates", "exact normalised",
    "rule-assisted", "drawdown", "authenticated official workbook", "companion baseline", "daily_news",
    "periodic_report", "item-link", "report-level provenance", "unmatched / review", "unmapped",
    "collection is impaired", "collection impaired", "wheelhouse", "core co2crc territory", "decision-grade",
    "programme stock", "newsflow", "signal flow", "deployment momentum", "non-additive", "additive",
    "overlay", "nameplate mtpa", "money committed", "social licence:", "so what for", "never silently",
    "not quiet", "no quiet-day", "game changer", "groundbreaking", "event direction",
    ".csv", ".json", "dashboard/data", "status-weighted reported value",
]


class _Text(HTMLParser):
    """Visible text, leaving out scripts, styles and original source titles."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.skip, self.stack, self.out = 0, [], []

    VOID = {"meta", "link", "br", "img", "input", "hr", "path", "rect", "circle", "line"}

    def handle_starttag(self, tag, attrs):
        if tag in self.VOID:
            self.out.append(" ")
            return
        hidden = tag in ("script", "style") or "source-title" in (dict(attrs).get("class") or "").split()
        self.stack.append((tag, hidden))
        self.skip += hidden
        self.out.append(" ")

    def handle_endtag(self, tag):
        while self.stack:
            name, hidden = self.stack.pop()
            self.skip -= hidden
            if name == tag:
                break
        self.out.append(" ")

    def handle_data(self, data):
        if not self.skip:
            self.out.append(data)


def reader_text(page: str) -> str:
    parser = _Text()
    parser.feed(page)
    return re.sub(r"\s+", " ", "".join(parser.out))


def prohibited_terms(text: str) -> list[str]:
    low = text.lower()
    return [t for t in PROHIBITED if re.search(rf"(?<![a-z]){re.escape(t)}(?![a-z])", low)]
