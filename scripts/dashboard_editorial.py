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
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CURATION = ROOT / "dashboard" / "data" / "curation"

PUBLICATION = "Global Carbon Capture and Storage Monitor"
SHORT_NAME = "Global CCS Monitor"  # on narrow screens only; citations and print use the full title
SUBTITLE = "Projects, investment, policy and storage performance worldwide"
PUBLISHER = "CO2CRC"
INTRODUCTION = ("A weekly assessment by CO2CRC of global carbon capture and storage deployment, operating performance, investment and policy, drawing on international databases, "
                "government records, scientific research and project disclosures.")
# Permanent text for section 1. Change it only when the practice it describes changes.
ABOUT = (
    ("What it covers", "The Global CCS Monitor brings together public evidence about the development and performance of carbon capture and storage (CCS) worldwide. It examines how quickly projects are progressing, how much carbon dioxide facilities actually capture and inject, how governments and industry are investing, and what constrains delivery."),
    ("Why this Monitor exists", "A proposed project, an operating facility and a measured quantity of CO₂ stored underground describe different stages of delivery. The Monitor brings them together so readers can distinguish planned capacity from operating results and assess what the evidence tells us about climate mitigation."),
    ("How we choose projects", "International datasets provide the global picture. CO2CRC examines selected projects in more detail for the lessons they offer about technology, operations, infrastructure and commercial development. Each featured project explains why it was selected."),
    ("Why figures may be incomplete", "Reporting requirements and publication schedules differ. Some operators disclose annual performance. Others publish only design capacity or cumulative results. Where a comparable figure is unavailable, we explain what is missing and how that affects interpretation."),
    ("When information changes", "CO2CRC updates the Monitor weekly. Individual datasets follow their publishers’ release schedules. Each major figure identifies the period it describes and the evidence behind it."),
)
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


def rounded(value: float, places: int) -> Decimal:
    """Half-up rounding of the decimal value as written, once, for display only.

    1.25 becomes 1.3 and 1.685 becomes 1.7. Calculations and exports keep full precision.
    A total such as 20.349999999999998 is 20.35: noise after nine decimals is removed first, because it depends on the
    version of Python that added the figures.
    """
    return Decimal(repr(round(float(value), 9))).quantize(Decimal(1).scaleb(-places), rounding=ROUND_HALF_UP)


def _trim(value: float, places: int) -> str:
    text = f"{rounded(value, places):,}"
    return text.rstrip("0").rstrip(".") if "." in text else text


def money(value: object, symbol: str = "A$") -> str:
    """'A$127.7 billion', 'A$673 million', 'A$10.2 million'. Missing stays missing."""
    amount = as_number(value)
    if amount is None:
        return "No published figure"
    if amount < 0:
        return "-" + money(-amount, symbol)
    size = amount
    if size >= 999.5e6:
        return f"{symbol}{_trim(amount / 1e9, 1)} billion"
    if size >= 999.5e3:
        return f"{symbol}{_trim(amount / 1e6, 0 if size >= 99.95e6 else 1)} million"
    return f"{symbol}{rounded(amount, 0):,}"


CURRENCY = {"AUD": "A$", "USD": "US$", "CAD": "C$", "GBP": "£", "EUR": "€", "JPY": "¥", "INR": "₹"}


def amount_text(amount: object, currency: str | None, qualifier: str | None = "", fx: dict | None = None) -> str:
    """'Up to £21.7 billion (A$42.3 billion)'. Empty when no amount is published."""
    if as_number(amount) is None:
        return ""
    text = money(amount, CURRENCY.get(currency, f"{currency} "))
    if qualifier:
        text = f"{qualifier[:1].upper()}{qualifier[1:]} {text}"
    rate = (fx or {}).get(currency)
    return text + (f" ({money(as_number(amount) * rate)})" if rate and currency != "AUD" else "")


def tonnes(mt: object, per_year: bool = False) -> str:
    """Prose quantity from a value in million tonnes. A small positive value keeps its size."""
    value = as_number(mt)
    if value is None:
        return "Data unavailable"
    suffix = " per year" if per_year else ""
    if value == 0 or abs(value) >= 1:
        return f"{_trim(value, 1)} million tonnes{suffix}"
    return f"{rounded(value * 1e6, 0):,} tonnes{suffix}"


def mt(value: object, places: int = 1, per_year: bool = False) -> str:
    """Compact table quantity: '62.5 Mt/year'. Below 1 Mt a second decimal is kept, so 0.07 stays 0.07.

    A positive value is never shown as zero.
    """
    number = as_number(value)
    if number is None:
        return "Data unavailable"
    if 0 < abs(number) < 1:
        places = max(places, 2)
        while rounded(number, places) == 0:
            places += 1
    return f"{rounded(number, places):,} Mt{'/year' if per_year else ''}"


NO_FIGURE = "No figure reported"


def mt_cell(value: object, places: int = 2) -> str:
    """One amount in a table whose heading gives the unit. Missing, zero and very small amounts stay different from each other."""
    number = as_number(value)
    if number is None:
        return NO_FIGURE
    if number == 0:
        return "0 (reported zero)"
    if abs(number) < 1:
        while rounded(number, places) == 0 or (abs(number) < 0.01 and abs(float(rounded(number, places)) / number - 1) > 0.05 and places < 9):
            places += 1
    return f"{rounded(number, places):,}"


def percent(part: object, whole: object, places: int = 1) -> str:
    a, b = as_number(part), as_number(whole)
    if a is None or not b:
        return "Not calculated"
    return f"{rounded(100 * a / b, places)}%"


def growth(new: object, old: object) -> str | None:
    """Whole-percentage change, or None from a zero or missing base."""
    a, b = as_number(new), as_number(old)
    if a is None or not b:
        return None
    return f"{rounded(100 * (a - b) / b, 0)}%"


def signed_number(value: float, places: int = 0, unit: str = "") -> str:
    """'+13 Mt/year' or '−3 Mt/year'. No change has no sign."""
    size = _trim(abs(value), places)
    return (size if size == "0" else ("+" if value > 0 else "−") + size) + (f" {unit}" if unit else "")


def growth_at(new: object, old: object, places: int) -> str:
    """Percentage change at one precision, with a true minus sign. Halves are rounded up in size."""
    a, b = as_number(new), as_number(old)
    if a is None or not b:
        return "Not calculated"
    size = f"{rounded(100 * abs(a - b) / b, places)}%"
    return "−" + size if a < b else size


def moved(new: float, old: float, places: int = 0) -> str:
    """'increased by 33%', 'decreased by 4.4%' or 'did not change'. Never 'increased by −4%'."""
    if new == old:
        return "did not change"
    if not old:
        return "increased from zero" if new > 0 else "decreased from zero"
    return f'{"increased" if new > old else "decreased"} by {rounded(100 * abs(new - old) / old, places)}%'


def multiple(new: float, old: float) -> str:
    """'more than doubled, rising from 50 to 113' where that is the plainer description, and otherwise the percentage."""
    span = f"from {_trim(old, 1)} to {_trim(new, 1)}"
    if old and new >= 2 * old:
        times = int(new // old)
        word = {2: "doubled", 3: "tripled", 4: "quadrupled"}.get(times, f"grew {times}-fold")
        return f'{"" if new == times * old else "more than "}{word}, rising {span}'
    return f"{moved(new, old)}" + ("" if new == old else f", {span}")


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

ALIASES = CURATION / "display-aliases.csv"


def display_name(name: str) -> str:
    """A source's project name as shown to readers. The source file keeps its own spelling."""
    known = {row["original"].strip(): row["display"] for row in read_csv(ALIASES)} if ALIASES.exists() else {}
    return known.get((name or "").strip()) or re.sub(r"\s+", " ", name or "").strip()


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
    "government request": ("Government request",
                           "A date or action that a government has asked for. It is not a legal obligation and the company may not have agreed to it."),
    "adopted support measure": ("Adopted support measure",
                                "Financial support or eligibility that a government has put in place."),
    "corporate milestone": ("Corporate milestone",
                            "A company's intended development, investment or operating milestone."),
    "commercial deadline": ("Commercial or decision deadline",
                            "A contractual, tender, procurement or requested decision date."),
}

FUNDING_CATEGORY = {
    "ccs_public_funding_event": ("Government announcements for CCS",
                                 "Grants, contracts and other support for CCS. Amounts can be ceilings, and many also form part of a programme listed above."),
    "mixed_public_funding": ("Government announcements covering several technologies",
                             "Whole amounts for programmes or projects in which CCS is one part. The CCS share is not published."),
    "proposed_public_funding": ("Government proposals not yet approved",
                                "Support that still needed formal approval in the latest source."),
    "private_investment": ("Private investment and loans",
                           "Company investment, venture funding and lending reported for CCS."),
    "project_capex": ("Estimated project development costs",
                      "Reported cost of developing whole projects. Some include plant that is not CCS."),
    "supplier_contract": ("Reported supplier contract values",
                          "Contract values and not payments. They are already part of a project's cost and are not added to it."),
    "cancelled_project_capex": ("Cancelled project expenditure",
                                "Planned cost of projects that were cancelled."),
    "withdrawn_or_redirected_public_funding": ("Withdrawn or redirected public funding",
                                               "Government support that was withdrawn or moved to another purpose."),
}

STORAGE_CLASS = {
    "eor": ("Enhanced oil recovery",
            "CO₂ is injected into an oil reservoir to increase oil production. Reported volumes may include recycled CO₂."),
    "dedicated": ("Dedicated geological storage",
                  "CO₂ is injected primarily to retain it underground."),
    "associated": ("Associated storage",
                   "CO₂ separated during gas production is reinjected as part of that operation."),
}

REGION = {"EU bloc": "European Union-wide measures", "European Union": "European Union-wide measures"}

# The kind of evidence behind a technology entry. True where something was tried or modelled, False for funding and rules.
TECHNOLOGY_EVIDENCE = {"Simulation": True, "Laboratory experiment": True, "Pilot demonstration": True, "Field trial": True, "Site appraisal": True, "Commercial operation": True,
                       "Research funding": False, "Guidance or standard": False}

MEDIA_SUBJECT = {
    "general": "CCS in general", "commercial": "Project economics and markets", "policy": "Government policy and support",
    "project": "An individual project", "community": "Community or environmental effects", "safety": "Storage safety and risk",
    "unknown": "Subject not established",
}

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


def coverage_line(coverage: dict) -> str:
    """One short sentence beside the date. Holiday names and affected sources stay in section 1."""
    days = coverage.get("days", [])
    if not days:
        return "Monitoring coverage has not been assessed for this edition."
    found, span = assess_coverage(coverage), f"the {len(days)} weekdays to {long_date(max(d['date'] for d in days))}"
    if found["gaps"]:
        n = len(found["gaps"])
        return f"Monitoring was incomplete on {count_word(n)} of {span}."
    if found["holidays"]:
        return f"All scheduled monitoring was completed in {span}, which included public holidays."
    return f"All scheduled monitoring was completed in {span}."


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
    """Archived files prove that an edition was made. They do not prove that it was distributed."""
    start, end = long_date(period["start"]), long_date(period["end"])
    if period["first_edition"]:
        return f"No earlier board edition is archived. This edition covers developments recorded from {start} to {end}."
    days = period["days"]
    first = long_date((date.fromisoformat(period["start"]) + timedelta(days=1)).isoformat())
    return f"The last archived board edition is dated {start}. This section covers the {days} {plural(days, 'day')} after it, from {first} to {end}."


def in_period(record: dict, period: dict) -> bool:
    """By the date CO2CRC recorded it, so a report that arrives late is still covered once."""
    if record.get("_older"):  # an old article that was recorded as news
        return False
    day = record.get("briefing_date") or ""
    after = day >= period["start"] if period["first_edition"] else day > period["start"]
    return after and day <= period["end"]


# ----------------------------------------------------- selecting developments

RELATIVE_TIME = re.compile(
    r"\b(today|yesterday|tomorrow|recently|last (?:week|month|year)|this (?:week|month|year|autumn|spring|summer|winter)"
    r"|next (?:week|month|year)|earlier this)\b", re.I)

# Words that carry a judgement. A sentence containing one is not repeated outside the archive.
LOADED = re.compile(
    r"\b(limbo|betrayal|boondoggle|con|scam|fairytale|delusion|smoke and mirrors|fig leaf|pulls? the plug|pulls? plug|slams?|slammed|"
    r"boom|soars?|surges?|crack|barrel+ing|retreat|flagship|landmark|breakthrough|revolutionary|world-first|first-of-its-kind|"
    r"game.chang\w+|groundbreaking|cutting-edge|next-gen\w*|shopping list|clears? (?:major|key) hurdle|social.licen[cs]e|"
    r"headwinds?|tailwinds?|pathfinder for|signals?|hailed)\b", re.I)

# Written out in full wherever a line can be read on its own. Names of companies are left alone.
ABBREVIATIONS = [
    (r"pre-FID", "before a final investment decision"), (r"FIDs", "final investment decisions"), (r"FID", "final investment decision"),
    (r"[Pp]re-FEED", "early engineering"), (r"FEED", "front-end engineering and design"), (r"JVs?", "joint venture"),
    (r"MoUs?|MOUs?", "memorandum of understanding"), (r"LoIs?", "letter of intent"), (r"CCfDs", "carbon contracts for difference"),
    (r"CCfD", "carbon contract for difference"), (r"CfDs?", "contract for difference"), (r"CO2-EOR|CO₂-EOR|EOR", "enhanced oil recovery"),
    (r"DACCS", "direct air capture with storage"), (r"DAC", "direct air capture"), (r"BECCS", "bioenergy with CCS"),
    (r"CDR", "carbon dioxide removal"), (r"MMV", "monitoring, measurement and verification"), (r"MRV", "measurement, reporting and verification"),
    (r"EIS", "environmental impact statement"), (r"AiP", "approval in principle"), (r"e-SAF|SAF", "sustainable aviation fuel"),
    (r"LCO2|LCO₂", "liquefied CO₂"), (r"[Cc]apex", "capital cost"), (r"ETS", "emissions trading system"),
    (r"JOGMEC", "the Japan Organization for Metals and Energy Security (JOGMEC), a government agency"),
    (r"METI", "Japan’s Ministry of Economy, Trade and Industry"), (r"DESNZ", "the UK Department for Energy Security and Net Zero"),
    (r"UKRI", "UK Research and Innovation"), (r"DOE", "the US Department of Energy"), (r"NSTA", "the UK North Sea Transition Authority"),
    (r"NZIA", "Net-Zero Industry Act"), (r"T&S", "transport and storage"), (r"IOGP", "the International Association of Oil & Gas Producers (IOGP)"),
]


def plain_language(text: str) -> str:
    """Write out units, amounts and abbreviations in a recorded summary. Never changes a figure."""
    text = re.sub(r"\bCO2\b", "CO₂", re.sub(r"\s+", " ", text or "").strip())
    for short, full in (("bn", "billion"), ("mln?", "million"), ("tn", "trillion")):
        text = re.sub(rf"(?<=\d) ?{short}\b", f" {full}", text)
    text = re.sub(r"([£€$]\s?\d[\d.,]*)\s?m\b", r"\1 million", text)
    text = re.sub(r"[~≈]\s?(?=[\d£€$A-Z])", "about ", text)
    text = re.sub(r"(?<=\d) ?[Mm]tpa\b", " million tonnes a year", text)
    text = re.sub(r"(?<=\d) ?[Kk]tpa\b", ",000 tonnes a year", text)
    text = re.sub(r"(?<=\d) ?tpa\b", " tonnes a year", text)
    text = re.sub(r"(?<=\d) ?Mt CO₂\b", " million tonnes of CO₂", text)
    for pattern, full in ABBREVIATIONS:
        text = re.sub(rf"(?<![\w-])(?:{pattern})(?![\w-])", full, text)
    text = re.sub(r"\b([Tt]he) the\b", r"\1", text)
    return text


def reader_summary(record: dict, limit: int = 1) -> str:
    """The first usable sentences of CO2CRC's recorded summary, or nothing.

    A sentence is skipped when it depends on the day it was read or carries a judgement.
    """
    kept = [s for s in re.split(r"(?<=[.!?])\s+(?=[A-ZÀ-Þ0-9€£])", (record.get("summary") or "").strip())
            if s and not RELATIVE_TIME.search(s) and not LOADED.search(s) and len(s) <= 420]
    text = plain_language(" ".join(kept[:limit]))
    return text if not text or text[-1] in ".!?" else text + "."


def reader_line(record: dict, reviewed: dict[str, dict]) -> str:
    """Public wording for a list outside the archive: a reviewed line, else the recorded summary, else nothing.

    The original title is never used here. It stays in the archive.
    """
    row = reviewed.get(record.get("id") or "")
    return row["reader_title"] if row and row["reader_title"] else reader_summary(record)


def when_reported(record: dict) -> str:
    """Never presents CO2CRC's recording date as the publisher's date."""
    published = record.get("pub_date") or ""
    if published:
        return f"published {source_date(published)}"
    if record.get("_report"):
        return f'listed in the {record["_report"]["title"]}; item date not recorded'
    return f'recorded by CO2CRC on {long_date(record["briefing_date"])}'


EVENT_HEADING = {
    "project-FID": "Final investment decision reported", "project-cancellation": "Project withdrawn or cancelled",
    "permit": "Permit reported", "grant-funding": "Government funding announced", "policy": "Policy development reported",
    "tax-credit": "Tax credit development reported", "incentive": "Incentive development reported",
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


def select_developments(records: list[dict], period: dict, briefs: list[dict], stage_changes: list[dict],
                        limit: int = 6, reviewed: dict[str, dict] | None = None,
                        places: dict[str, str] | None = None, follows: dict[str, dict] | None = None) -> tuple[list[dict], list[dict]]:
    """(cards, other developments) for the reporting period.

    A dated editorial brief is used where one is valid. Any other place is filled
    from structured records, so an unattended build always reflects its own data.
    An original title is never used as a heading: `reviewed` holds public wording, and
    otherwise the heading names only the type of event and the place.
    """
    reviewed, places, follows = reviewed or {}, places or {}, follows or {}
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
        row = reviewed.get(r["id"]) or {}
        place = REGION.get(places.get(r["id"], ""), places.get(r["id"], ""))
        heading = row.get("reader_title") or EVENT_HEADING.get(kind, "Development reported") + (f": {place}" if place else "")
        summary = reader_summary(r, 3)
        if summary and r["id"] in follows:
            summary += f' {follows[r["id"]]["text"]}.'
        automatic.append({
            "origin": "record", "event_ids": [r["id"]], "headline": heading, "line": reader_line(r, reviewed),
            "summary": summary, "why_it_matters": "",  # a judgement about one event, so it needs a reviewed entry
            "source_name": r.get("_publisher") or r.get("source") or "", "source_type": "", "source_url": r.get("url") or "",
            "source_date": r.get("pub_date") or "", "when": when_reported(r), "current_status": "",
        })
    space = max(0, limit - len(cards))
    ready = [a for a in automatic if a["summary"]]
    cards += ready[:space]
    shown = {i for c in cards[:limit] for i in c["event_ids"]}
    others = [{**c, "line": c["headline"], "when": f'published {source_date(c["source_date"])}'} for c in cards[limit:]]
    others += [a for a in automatic if a["line"] and not shown & set(a["event_ids"]) and a not in cards]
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


def reversals(records: list[dict], crosswalk: dict[str, dict], stage_changes: dict[str, dict]) -> dict[str, dict]:
    """A withdrawn project that a later record shows going ahead again, linked both ways.

    Only a reviewed advance or an investment decision counts, for the same named project.
    Neither record is changed: each one points to the other and its date.
    """
    found, withdrawn = {}, {}
    for r in sorted(records, key=lambda r: (r["briefing_date"], r.get("id") or "")):
        link = crosswalk.get(r.get("id"), {})
        project = link.get("project_id") or link.get("project_name")
        if not project:
            continue
        if r.get("instrument_type") == "project-cancellation":
            withdrawn[project] = r
        elif project in withdrawn and (stage_changes.get(r["id"], {}).get("direction") == "advancing"
                                       or progress_label(r, {}) == "Final investment decision reported"):
            earlier = withdrawn.pop(project)
            found[r["id"]] = {"other": earlier, "text": f"This follows an earlier report of withdrawal, {when_reported(earlier)}"}
            found[earlier["id"]] = {"other": r, "text": f"A later record reports that the project is going ahead, {when_reported(r)}"}
    return found


def news_week(build_date: str) -> dict:
    """Seven days that end on the edition date, both ends included. Independent of the board comparison and the monitoring check."""
    end = date.fromisoformat(build_date)
    return {"start": (end - timedelta(days=6)).isoformat(), "end": build_date}


def recorded_in_period(brief: dict, records: list[dict], period: dict) -> bool:
    """True when a record behind a dated brief falls in this edition's period."""
    ids = _ids(brief["event_ids"])
    return any(r.get("id") in ids and in_period(r, period) for r in records)


def milestone_status(row: dict, build_date: str) -> str:
    """A date passing never turns a milestone into a completed one."""
    if row["relevant_date"] < build_date:
        return row.get("status_after_date") or "Date passed; outcome unconfirmed"
    return row["status"]


def due_for_review(rows: list[dict], build_date: str) -> list[dict]:
    """Facility evidence whose review date has passed. It stays on the page, marked with its own date."""
    return [r for r in rows if r["next_review"] < build_date]


def review_warnings(build_date: str, briefs: list[dict], technology: list[dict], milestones: list[dict],
                    period: dict, automatic: int, facilities: list[dict] = (), updates: list[dict] = (),
                    unreviewed_places: int = 0) -> list[str]:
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
    late = due_for_review(facilities, build_date)
    if late:
        notes.append("Australian evidence due for its quarterly review: " + ", ".join(r["name"] for r in late))
    for u in updates:
        notes.append(f'{u["name"]}: the {u["newer_edition"]} edition is {u["status"]}')
    if unreviewed_places:
        notes.append(f"{unreviewed_places} record(s) have no reviewed location; add them to curation/record-geography.csv")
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
    label = esc(name) + (f" ({esc(kind if kind[:2].isupper() else kind.lower())})" if kind else "")
    linked = f'<a href="{esc(url)}" target="_blank" rel="noopener">{label}</a>' if url else label
    return linked + (f", {esc(source_date(when))}" if when else "")


def citation(build_date: str, item: str = "") -> str:
    """How to cite this publication, or one indicator in it."""
    text = f"{PUBLISHER} ({build_date[:4]}). {PUBLICATION}. {long_date(build_date)} edition."
    return f"{text} {item.rstrip('.')}." if item else f"{text} {PLACE}."


def evidence_citation(sources: list[tuple[str, str]], note: str = "") -> str:
    """Every source behind a figure, one to a line, then how a derived figure was calculated."""
    return "\n".join([f"{text.rstrip('.')}.{' ' + url if url else ''}" for text, url in sources] + ([f"Calculation or scope: {note}"] if note else []))


# ------------------------------------------------- checks on the finished page

# Internal wording that must not reach a reader. Matched against rendered text.
PROHIBITED = [
    "canonical", "crosswalk", "corpus", "latest facts file", "retry-candidates", "exact normalised",
    "rule-assisted", "drawdown", "authenticated official workbook", "companion baseline", "daily_news",
    "periodic_report", "item-link", "report-level provenance", "unmatched / review", "ring-fenced", "pot", "corpus record", "derived figure", "unmapped",
    "collection is impaired", "collection impaired", "wheelhouse", "core co2crc territory", "decision-grade",
    "programme stock", "newsflow", "signal flow", "deployment momentum", "non-additive", "additive",
    "overlay", "nameplate mtpa", "money committed", "social licence:", "so what for", "never silently",
    "not quiet", "no quiet-day", "game changer", "groundbreaking", "event direction",
    ".csv", ".json", "dashboard/data", "status-weighted", "weighted total",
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
