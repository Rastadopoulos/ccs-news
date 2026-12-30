"""Read, check and store the additional data sources. Nothing here touches the network.

`refresh_sources.py` downloads a release into a temporary folder and hands the files to a
parser below. The parser returns plain rows, `validate` checks them against the accepted
version, and `promote` writes them. The dashboard build reads only accepted files, so a
source that is offline, delayed or changed can never alter a published page by itself.

Rules every parser follows:

* a value the source leaves empty stays an empty string, and a reported zero stays "0";
* units are converted here once, and the source's own figure is kept beside the result;
* a column the parser relies on and cannot find raises SchemaError, and never guesses.
"""

from __future__ import annotations

import csv
import hashlib
import html
import io
import json
import math
import os
import re
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path

import xlsx_xml

ROOT = Path(__file__).resolve().parent.parent
ACCEPTED = ROOT / "dashboard" / "data" / "sources" / "accepted"
MANIFEST = ACCEPTED / "manifest.json"
CARBON_TO_CO2 = 3.664  # stated in the Global Carbon Budget workbook
EARTH_RADIUS_KM = 6371.0088

# The result of a check. Each one leaves the accepted file as it was, except "updated".
OUTCOMES = {
    "updated": "New or revised values were accepted",
    "no change": "The source holds the same values as the accepted version",
    "metadata only": "The source file changed but its values did not",
    "delayed release": "The provider has announced that the next release is late",
    "access failure": "The source could not be reached",
    "access restricted": "The source needs a registration, a licence or a browser",
    "invalid schema": "The source no longer has the expected structure",
    "rejected": "The values failed a check and were not accepted",
}


class SchemaError(ValueError):
    """The source does not have the structure the parser was written for."""


class AccessRestricted(RuntimeError):
    """The source is behind a form, a login or a bot check. It is never worked around."""


# -------------------------------------------------------------- small helpers

def number(value: object) -> float | None:
    """A figure, or None where the source has no usable figure. "1,234", 0 and "0" are figures."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return None if math.isnan(value) else float(value)
    text = str(value).replace("\u00a0", " ").replace(",", "").strip()
    try:
        return float(text)
    except ValueError:
        return None


def plain(value: float | None) -> str:
    """A figure as text with no rounding and no trailing zeros. Unknown is an empty string."""
    if value is None:
        return ""
    text = f"{value:.15g}"
    if "e" in text:
        text = f"{value:.12f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def tonnes_from(value: float | None, unit: str) -> float | None:
    """Tonnes of CO2 from a figure in a stated unit. An unknown unit is an error, never a guess."""
    factor = {"t": 1.0, "kt": 1e3, "Mt": 1e6, "Gt": 1e9, "GtC": 1e9 * CARBON_TO_CO2, "MtC": 1e6 * CARBON_TO_CO2}
    if unit not in factor:
        raise SchemaError(f"unknown unit: {unit!r}")
    return None if value is None else value * factor[unit]


def text_of(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).replace("\u200b", "").strip()


def day_from(value: str) -> str:
    """ISO date from "01 July, 2025", "02.12.2026 08:30" or "1/11/2021" (day first). Empty when absent."""
    value = (value or "").strip()
    months = "january february march april may june july august september october november december".split()
    found = re.match(r"(\d{1,2}) (\w+),? (\d{4})", value)
    if found and found[2].lower() in months:
        return f"{found[3]}-{months.index(found[2].lower()) + 1:02d}-{int(found[1]):02d}"
    found = re.match(r"(\d{1,2})[./](\d{1,2})[./](\d{4})", value)
    return f"{found[3]}-{int(found[2]):02d}-{int(found[1]):02d}" if found else ""


def need(available, *columns: str) -> None:
    missing = [c for c in columns if c not in available]
    if missing:
        raise SchemaError("missing: " + ", ".join(missing))


def csv_rows(path: Path, encoding: str = "utf-8-sig") -> list[dict]:
    with open(path, encoding=encoding, newline="") as fh:
        return list(csv.DictReader(fh))


def kilometres(a: tuple[float, float], b: tuple[float, float]) -> float:
    """Great-circle distance between two (latitude, longitude) points."""
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def doi_of(value: str) -> str:
    """One spelling for each DOI: lower case, with no resolver address or trailing punctuation."""
    found = re.search(r"10\.\d{4,9}/\S+", (value or "").strip().lower())
    return found[0].rstrip(".,;)") if found else ""


# -------------------------------------------------- 1. US EPA greenhouse gas reports

EPA_MEASURES = {"CO2 Injection": ("received for injection", r"(\d{4}) Quantity of CO2 Received for Injection", "UU"),
                "Geologic Sequestration of CO2": ("sequestered", r"(\d{4}) Total Reported Mass of CO2 Sequestered", "RR")}


def _epa_table(path: Path, sheet: str) -> tuple[list[str], list[list]]:
    rows = xlsx_xml.read_sheet(path, sheet)
    start = next((i for i, r in enumerate(rows) if r and r[0] == "Facility Id"), None)
    if start is None:
        raise SchemaError(f"{sheet}: no header row")
    return [str(h or "").strip() for h in rows[start]], [r for r in rows[start + 1:] if r and r[0]]


def parse_epa(paths: list[Path]) -> tuple[list[dict], dict]:
    """Quantities received for injection (subpart UU) and sequestered (subpart RR), one row a year."""
    book, out, asof = paths[0], [], ""
    for sheet, (measure, pattern, subpart) in EPA_MEASURES.items():
        if sheet not in xlsx_xml.sheet_targets(book):
            raise SchemaError(f"missing sheet: {sheet}")
        for r in xlsx_xml.read_sheet(book, sheet)[:3]:
            found = re.search(r"as of (\d+)/(\d+)/(\d{4})", str(r[0] or ""))
            asof = f"{found[3]}-{int(found[1]):02d}-{int(found[2]):02d}" if found else asof
        head, rows = _epa_table(book, sheet)
        need(head, "Facility Id", "Facility Name", "State", "Latitude", "Longitude")
        years = {i: re.fullmatch(pattern, h)[1] for i, h in enumerate(head) if re.fullmatch(pattern, h)}
        if not years:
            raise SchemaError(f"{sheet}: no yearly columns")
        at = {h: i for i, h in enumerate(head)}
        for r in rows:
            for i, year in sorted(years.items(), key=lambda p: p[1]):
                raw = r[i] if i < len(r) else None
                if raw in (None, ""):
                    continue
                value = number(raw)
                out.append({"facility_id": str(r[0]), "facility": str(r[at["Facility Name"]]), "state": r[at["State"]],
                            "lat": plain(number(r[at["Latitude"]])), "lon": plain(number(r[at["Longitude"]])),
                            "subpart": subpart, "measure": measure, "year": year, "tonnes": plain(value),
                            "value_status": "reported" if value is not None else "confidential"})
    out.sort(key=lambda r: (r["facility_id"], r["subpart"], r["year"]))
    return out, {"edition": f"Data as of {asof}", "source_date": asof, "latest": max(r["year"] for r in out)}


PILOT_SITE = {"name": "Illinois Industrial CCS, Decatur", "lat": 39.8675, "lon": -88.885}
PILOT_KM = 200


def parse_epa_nearby(paths: list[Path]) -> tuple[list[dict], dict]:
    """Large industrial emitters around one documented storage site. Coordinates are EPA's, never a centroid."""
    head, rows = _epa_table(paths[0], "Direct Point Emitters")
    head = [h.strip() for h in head]
    need(head, "Facility Id", "Facility Name", "State", "Latitude", "Longitude", "Industry Type (sectors)", "CO2 emissions (non-biogenic)")
    at, out = {h: i for i, h in enumerate(head)}, []
    year = re.search(r"(20\d\d)", paths[0].name)
    for r in rows:
        where = number(r[at["Latitude"]]), number(r[at["Longitude"]])
        co2 = number(r[at["CO2 emissions (non-biogenic)"]])
        if None in where or co2 is None or co2 < 100_000:
            continue
        away = kilometres(where, (PILOT_SITE["lat"], PILOT_SITE["lon"]))
        if away <= PILOT_KM:
            out.append({"facility_id": str(r[0]), "facility": str(r[at["Facility Name"]]), "state": r[at["State"]],
                        "sectors": str(r[at["Industry Type (sectors)"]] or "").replace(",", "; "), "lat": plain(where[0]), "lon": plain(where[1]),
                        "co2_tonnes": plain(co2), "kilometres": f"{away:.1f}", "year": year[1] if year else ""})
    out.sort(key=lambda r: (float(r["kilometres"]), r["facility_id"]))
    return out, {"edition": f"{year[1] if year else ''} reporting year", "source_date": "2024-08-16", "latest": year[1] if year else ""}


# --------------------------------------------------------------- 2. Alberta

def parse_alberta(paths: list[Path]) -> tuple[list[dict], dict]:
    """Annual injection for Quest and the Alberta Carbon Trunk Line. An empty year is kept as empty."""
    page, out = paths[0].read_text(encoding="utf-8", errors="replace"), []
    for table in re.findall(r"<table.*?</table>", page, re.S):
        cells = [[text_of(c) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", row, re.S)] for row in re.findall(r"<tr.*?</tr>", table, re.S)]
        amounts = next((r for r in cells if r and r[0].startswith("Injection amounts")), None)
        if not amounts:
            continue
        caption = text_of("".join(re.findall(r"<caption.*?</caption>", table, re.S)))
        project = "Quest" if "Quest" in caption or "Shell" in caption else "Alberta Carbon Trunk Line" if "Enhance" in caption else ""
        if not project or cells[0][0] != "Year" or len(cells[0]) != len(amounts):
            raise SchemaError("an injection table no longer matches its project or years")
        for year, raw in zip(cells[0][1:], amounts[1:]):
            out.append({"project": project, "year": year, "injected_mt": plain(number(raw)), "value_status": "reported" if number(raw) is not None else "not published"})
    if {r["project"] for r in out} != {"Quest", "Alberta Carbon Trunk Line"}:
        raise SchemaError("expected one injection table for each of the two projects")
    known = [r["year"] for r in out if r["injected_mt"]]
    return out, {"edition": "Programme page", "source_date": "", "latest": max(known)}


# ------------------------------------------------- 3. Clean Energy Regulator

SAFEGUARD = {"Baseline emissions number": "baseline", "Covered emissions": "covered_emissions", "ACCUs issued": "accus_issued", "ACCUs surrendered": "accus_surrendered",
             "SMCs surrendered": "smcs_surrendered", "SMCs issued": "smcs_issued", "Net emissions number": "net_emissions", "Net position number": "net_position",
             "GHG Carbon dioxide": "carbon_dioxide"}
CCS_FACILITIES = ("Gorgon Operations", "Moomba Plant")


def parse_safeguard(paths: list[Path]) -> tuple[list[dict], dict]:
    """The Safeguard entries of facilities with an operating CCS project. All amounts are t CO2e."""
    rows = csv_rows(paths[0])
    need(rows[0] if rows else {}, "Facility name", "Responsible emitter", "Notes", *SAFEGUARD)
    found = re.search(r"(20\d\d)-(\d\d)", paths[0].name)
    period = f"{found[1]}–{found[2]}" if found else ""
    out = [{"facility": r["Facility name"], "emitter": r["Responsible emitter"], "period": period,
            **{new: plain(number(r[old])) for old, new in SAFEGUARD.items()}, "notes": "" if r["Notes"] == "-" else r["Notes"]}
           for r in rows if r["Facility name"] in CCS_FACILITIES]
    if len(out) != len(CCS_FACILITIES):
        raise SchemaError("a CCS facility is missing from the Safeguard table")
    return out, {"edition": f"{period} compliance year", "source_date": "", "latest": period}


def parse_accu(paths: list[Path]) -> tuple[list[dict], dict]:
    """Carbon credit projects that use the carbon capture and storage method. Credits are not tonnes stored."""
    rows, out = csv_rows(paths[0], "cp1252"), []
    need(rows[0] if rows else {}, "Project ID", "Project Name", "Method Type", "Date Project Registered", "KACCUs Total units issued", "Project revoked")
    years = [c for c in rows[0] if re.fullmatch(r"KACCUs Units Issued in Financial Year \d{4}/\d\d", c)]
    for r in rows:
        if r["Method Type"] != "Carbon Capture":
            continue
        issued = [(c[-7:].replace("/", "–"), number(r[c])) for c in years]
        out.append({"project_id": r["Project ID"], "project": r["Project Name"], "proponent": r["Project Proponent"], "registered": day_from(r["Date Project Registered"]),
                    "crediting_start": day_from(r["Crediting period start date"]), "crediting_end": day_from(r["Crediting period end date"]),
                    "credits_issued": plain(number(r["KACCUs Total units issued"])), "issued_in": "; ".join(f"{y}: {plain(v)}" for y, v in issued if v), "revoked": r["Project revoked"]})
    return out, {"edition": "Project register", "source_date": "", "latest": max((r["issued_in"].split(":")[0] for r in out if r["issued_in"]), default="")}


# ------------------------------------------------------------ 5. USAspending

def parse_usaspending(paths: list[Path]) -> tuple[list[dict], dict]:
    """Prime awards by award number. The amount is the current obligation and the outlay is what was paid out.

    The balance already includes later adjustments, so transactions are not listed or added.
    """
    found: dict[str, dict] = {}
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        if "results" not in data:
            raise SchemaError("no results in the answer")
        for r in data["results"]:
            need(r, "Award ID", "Recipient Name", "Award Amount", "Total Outlays", "Start Date", "generated_internal_id")
            found[r["Award ID"]] = {
                "award_id": r["Award ID"], "recipient": r["Recipient Name"], "description": re.sub(r"\s+", " ", r.get("Description") or "")[:240],
                "obligated_usd": plain(number(r["Award Amount"])), "outlaid_usd": plain(number(r["Total Outlays"])), "start": r["Start Date"] or "", "end": r.get("End Date") or "",
                "agency": r.get("Awarding Sub Agency") or "", "url": "https://www.usaspending.gov/award/" + r["generated_internal_id"]}
    out = sorted(found.values(), key=lambda r: r["award_id"])
    return out, {"edition": "Live award database", "source_date": "", "latest": max((r["start"] for r in out), default="")}


# --------------------------------------------------------- 5. EU Innovation Fund

EU_CCS = re.compile(r"captur|CCS|CO2 storage|storage of CO2|CO2 transport|carbon storage|carbon transport", re.I)
EU_COLUMNS = ("Project", "Type", "Category", "Sector", "Location", "Technology pathways", "Status")


def eu_scope(technology: str) -> str:
    """What the official technology description covers. Anything unclear is left for review."""
    low = technology.lower()
    storage = bool(re.search(r"storage|\bccs\b|beccs|daccs|mineralization", low)) and "energy storage" not in low
    use = bool(re.search(r"utilisation|carbon use|methanol|methane|aggregates", low))
    if storage and use:
        return "storage and use"
    if storage:
        return "transport or storage" if re.search(r"^(offshore co2 storage|co2 transport|carbon transport|carbon storage|mineral storage|ccs: co2 storage)", low) else "capture for storage"
    return "use of CO₂" if use else "not stated"


def parse_innovation_fund(paths: list[Path], sheets: dict[str, str] | None = None) -> tuple[list[dict], dict]:
    """Projects in the Commission's table with a capture, transport or storage technology.

    `sheets` holds the text of the official project sheets by project number. A grant there is
    the most that can be paid, not a payment. A project without a sheet has a blank amount.
    """
    page, out = paths[0].read_text(encoding="utf-8"), []
    head = [text_of(h) for h in re.findall(r"<th[^>]*>(.*?)</th>", page, re.S)][:len(EU_COLUMNS)]
    if tuple(head) != EU_COLUMNS:
        raise SchemaError(f"project table columns are now {head}")
    listed = 0
    for row in re.findall(r"<tr.*?</tr>", page, re.S):
        cells = [text_of(c) for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(cells) != len(EU_COLUMNS):
            continue
        listed += 1
        if not EU_CCS.search(cells[5]) and cells[2] != "Industrial carbon management":
            continue
        link = re.search(r'href="([^"]*innovation_fund/(\d+)\.pdf)"', row)
        sheet = (sheets or {}).get(link[2], "") if link else ""

        def field(label: str, pattern: str) -> str:
            hit = re.search(label + r"[^\n]*\n(?:[^\n]*\n){0,3}?[^\n]*?" + pattern, sheet)
            return hit[1].strip() if hit else ""

        amount = number(field("AMOUNT OF INNOVATION FUND GRANT", r"EUR ([\d,. ]*\d)"))
        out.append({"project_number": link[2] if link else "", "project": cells[0], "call": cells[1], "sector": cells[3], "country": cells[4], "technology": cells[5],
                    "scope": eu_scope(cells[5]), "status": cells[6], "grant_eur": plain(amount), "financial_close": day_from(field("FINANCIAL CLOSE DATE", r"(\d\d \w+, \d{4})")),
                    "entry_into_operation": day_from(field("ENTRY INTO OPERATION DATE", r"(\d\d \w+, \d{4})")), "url": link[1] if link else ""})
    out.sort(key=lambda r: (r["project"].lower(), r["project_number"]))
    updated = max((day_from(m[1]) for m in re.finditer(r"Updated on (\d+ \w+ \d{4})", " ".join((sheets or {}).values()))), default="")
    return out, {"edition": f"{listed} projects listed", "source_date": updated, "latest": updated}


# -------------------------------------------- 7 and 8. Emissions, two providers, one lineage

EMISSION_COUNTRIES = ("World", "Australia", "Canada", "China", "Germany", "Japan", "Norway", "United States")


def parse_owid(paths: list[Path]) -> tuple[list[dict], dict]:
    """Fossil and industrial CO2 in Mt, without land use. The world row is the provider's own, never a sum."""
    rows = csv_rows(paths[0])
    need(rows[0] if rows else {}, "country", "year", "iso_code", "co2", "co2_per_capita", "cumulative_co2", "cement_co2")
    out = [{"country": r["country"], "year": r["year"], "co2_mt": r["co2"], "cement_mt": r["cement_co2"], "tonnes_per_person": r["co2_per_capita"], "cumulative_mt": r["cumulative_co2"]}
           for r in rows if r["country"] in EMISSION_COUNTRIES and int(r["year"]) >= 1990 and r["co2"]]
    if {r["country"] for r in out} != set(EMISSION_COUNTRIES):
        raise SchemaError("a country or the world total is missing")
    latest = max(r["year"] for r in out)
    return sorted(out, key=lambda r: (r["country"], r["year"])), {"edition": f"Data to {latest}", "source_date": "", "latest": latest}


GCB = {"fossil emissions excluding carbonation": "fossil_mt", "land-use change emissions": "land_use_mt", "atmospheric growth": "atmosphere_mt", "ocean sink": "ocean_mt",
       "land sink": "land_mt", "cement carbonation sink": "carbonation_mt", "budget imbalance": "imbalance_mt"}


def parse_gcb(paths: list[Path]) -> tuple[list[dict], dict]:
    """The global budget, converted from billion tonnes of carbon to million tonnes of CO2."""
    rows = xlsx_xml.read_sheet(paths[0], "Global Carbon Budget")
    if not any("GtC/yr" in str(c) for r in rows[:30] for c in r if c):
        raise SchemaError("the unit GtC/yr is no longer stated")
    start = next((i for i, r in enumerate(rows) if r and r[0] == "Year"), None)
    if start is None:
        raise SchemaError("no header row")
    head = [str(h or "").strip() for h in rows[start]]
    need(head, *GCB)
    out = [{"year": str(int(r[0])), **{new: plain(tonnes_from(number(r[head.index(old)]), "GtC") / 1e6 if number(r[head.index(old)]) is not None else None) for old, new in GCB.items()}}
           for r in rows[start + 1:] if number(r[0]) is not None]
    cited = re.search(r"Friedlingstein et al\.? (\d{4})", " ".join(str(c) for r in rows[:30] for c in r if c))
    # The row for the year of the publication itself is a projection, not an observation.
    complete = [r["year"] for r in out if r["land_use_mt"] and r["ocean_mt"] and not (cited and r["year"] >= cited[1])]
    return out, {"edition": f"Global Carbon Budget {cited[1] if cited else ''}".strip(), "source_date": "", "latest": max(complete)}


def parse_patents(paths: list[Path]) -> tuple[list[dict], dict]:
    """World patent counts. The newest years are always incomplete because publication takes time."""
    rows = csv_rows(paths[0])
    need(rows[0] if rows else {}, "Entity", "Year", "Carbon capture and storage")
    out = [{"year": r["Year"], "patents": r["Carbon capture and storage"]} for r in rows if r["Entity"] == "World"]
    return out, {"edition": "World series", "source_date": "", "latest": max(r["year"] for r in out)}


# -------------------------------------------------------------------- 9. EDGAR

EDGAR_COUNTRIES = ("Australia", "Canada", "China", "Germany", "Japan", "Norway", "United States")


def parse_edgar(paths: list[Path]) -> tuple[list[dict], dict]:
    """Fossil CO2 by sector for the pilot countries. A sector the workbook does not have is never worked out from a larger one."""
    sheets = xlsx_xml.sheet_targets(paths[0])
    name = next((s for s in sheets if s.startswith("fossil_CO2_by_sector")), None)
    if not name:
        raise SchemaError(f"no fossil CO2 sheet by sector; found {sorted(sheets)}")
    rows = xlsx_xml.read_sheet(paths[0], name)
    head = [str(h if h is not None else "").strip() for h in rows[0]]
    need(head, "Sector", "Country")
    years = [(i, re.match(r"\d{4}", h)[0]) for i, h in enumerate(head) if re.match(r"\d{4}(\.0)?$", h)]
    if not years:
        raise SchemaError("no yearly columns")
    column, year = max(years, key=lambda p: p[1])
    out = [{"country": r[head.index("Country")], "sector": r[head.index("Sector")], "year": year, "co2_mt": plain(number(r[column]))}
           for r in rows[1:] if r[head.index("Country")] in EDGAR_COUNTRIES]
    return sorted(out, key=lambda r: (r["country"], r["sector"])), {"edition": f"Data to {year}", "source_date": "", "latest": year}


# ----------------------------------------------------- 10. Global Energy Monitor

def parse_gem(paths: list[Path]) -> tuple[list[dict], dict]:
    """Plants exported from a tracker by a registered user. Approximate positions are marked and never used for a distance."""
    rows = csv_rows(paths[0])
    need(rows[0] if rows else {}, "GEM Plant ID", "Plant name", "Country", "Latitude", "Longitude", "Coordinate accuracy", "Status")
    out = [{"plant_id": r["GEM Plant ID"], "plant": r["Plant name"], "country": r["Country"], "status": r["Status"], "lat": plain(number(r["Latitude"])), "lon": plain(number(r["Longitude"])),
            "position": "exact" if r["Coordinate accuracy"].strip().lower() == "exact" else "approximate"} for r in rows]
    return sorted(out, key=lambda r: r["plant_id"]), {"edition": "Local export", "source_date": "", "latest": ""}


def near(plants: list[dict], site: tuple[float, float], bands: tuple[int, ...] = (50, 100, 200)) -> list[tuple[dict, float, int]]:
    """Plants within the bands, nearest first. A plant without an exact position is left out."""
    out = []
    for p in plants:
        where = number(p.get("lat")), number(p.get("lon"))
        if None in where or p.get("position", "exact") != "exact":
            continue
        away = kilometres(where, site)
        band = next((b for b in bands if away <= b), None)
        if band:
            out.append((p, away, band))
    return sorted(out, key=lambda x: x[1])


# --------------------------------------------------------------- 12. OpenAlex

THEMES = {
    "Geological storage": ("saline aquifer", "storage efficiency", "reservoir characterization"),
    "Monitoring": ("distributed acoustic sensing", "fiber-optic", "fibre-optic", "time-lapse seismic"),
    "Reservoir engineering": ("injectivity", "pressure management", "brine extraction"),
    "Storage security": ("fault reactivation", "induced seismicity", "caprock integrity"),
    "Enhanced storage": ("microbubble", "surfactant", "residual trapping"),
    "Computational methods": ("machine learning", "reservoir simulation", "seismic inversion"),
    "Containment": ("well integrity", "leakage detection", "post-injection monitoring"),
    "Commercial performance": ("CCS costs", "capacity utilisation", "project economics"),
}
CONTEXT = re.compile(r"\b(co2|co₂|carbon dioxide|carbon capture|ccs|ccus|sequestration)\b", re.I)


def parse_openalex(paths: list[Path], first_seen: dict[str, str] | None = None, today: str = "") -> tuple[list[dict], dict]:
    """A queue of papers to review. One row for each DOI, however many times or versions it is indexed."""
    found: dict[str, dict] = {}
    for path in paths:
        data = json.loads(path.read_text(encoding="utf-8"))
        if "results" not in data:
            raise SchemaError("no results in the answer")
        theme = next((t for t in THEMES if t.split()[0].lower() in path.stem.lower()), path.stem)
        for r in data["results"]:
            need(r, "id", "title", "publication_date", "type")
            title = text_of(r["title"] or "")
            if not CONTEXT.search(title):
                continue  # a passing mention in an abstract is not a paper on CO2 storage
            key = doi_of(r.get("doi") or "")
            match = key or next((k for k, v in found.items() if v["title"].lower() == title.lower()), r["id"].rsplit("/", 1)[-1])
            if key and not found.get(key):  # the same title seen earlier without a DOI
                twin = next((k for k, v in found.items() if not v["doi"] and v["title"].lower() == title.lower()), None)
                if twin:
                    found[key] = {**found.pop(twin), "doi": key}
            row = found.setdefault(match, {"doi": key, "openalex_id": r["id"].rsplit("/", 1)[-1], "title": title, "published": r["publication_date"] or "", "type": r["type"] or "",
                                           "journal": ((r.get("primary_location") or {}).get("source") or {}).get("display_name") or "", "themes": "", "retracted": "", "first_seen": ""})
            row["themes"] = "; ".join(sorted({*filter(None, row["themes"].split("; ")), theme}))
            row["retracted"] = "yes" if r.get("is_retracted") else (row["retracted"] or "no")
            row["first_seen"] = (first_seen or {}).get(match) or today
    out = sorted(found.values(), key=lambda r: (r["published"], r["doi"], r["openalex_id"]), reverse=True)
    return out, {"edition": "Works index", "source_date": "", "latest": max((r["published"] for r in out), default="")}


# ---------------------------------------------------------------- 13. IEAGHG

def parse_ieaghg(paths: list[Path]) -> tuple[list[dict], dict]:
    """The public index only: number, title, date, type and link. The reports themselves are for members."""
    data, out = json.loads(paths[0].read_text(encoding="utf-8")), []
    if not isinstance(data, list):
        raise SchemaError("the publications list has changed")
    for r in data:
        need(r, "id", "date", "link", "title", "content", "publication_type")
        kind = {15: "Technical report", 16: "Technical review"}.get((r["publication_type"] or [0])[0])
        if not kind:
            continue
        document = next(iter(re.findall(r'href="(https://publications\.ieaghg\.org/[^"]+)"', r["content"]["rendered"])), "")
        numbered = re.search(r"/(\d{4}-(?:TR)?\d+)", document)
        out.append({"report_number": numbered[1] if numbered else "", "title": text_of(r["title"]["rendered"]), "type": kind, "published": r["date"][:10], "url": r["link"]})
    out.sort(key=lambda r: (r["published"], r["report_number"]), reverse=True)
    return out, {"edition": "Publications index", "source_date": "", "latest": max(r["published"] for r in out)}


# ------------------------------------------ 14. Norwegian Offshore Directorate

def parse_sodir_injection(paths: list[Path]) -> tuple[list[dict], dict]:
    """Monthly injection by well. Volumes are in tonnes, and a month with no injection is a reported zero."""
    rows = csv_rows(paths[0])
    need(rows[0] if rows else {}, "cslLicenceName", "wlbWellboreName", "csdYear", "csdMonth", "csdVolumeInjectedMonth", "csdVolumeInjectedRunningTotal", "csdModifiedDate")
    out = [{"licence": r["cslLicenceName"], "well": r["wlbWellboreName"], "month": f'{r["csdYear"]}-{int(r["csdMonth"]):02d}', "tonnes": plain(number(r["csdVolumeInjectedMonth"])),
            "running_total": plain(number(r["csdVolumeInjectedRunningTotal"])), "revised": day_from(r["csdModifiedDate"])} for r in rows]
    out.sort(key=lambda r: (r["licence"], r["well"], r["month"]))
    return out, {"edition": "Monthly injection table", "source_date": max(r["revised"] for r in out), "latest": max(r["month"] for r in out)}


def parse_sodir_licences(paths: list[Path]) -> tuple[list[dict], dict]:
    rows = csv_rows(paths[0])
    need(rows[0] if rows else {}, "baaName", "baaKind", "baaActive", "baaDateValidFrom", "baaDateValidTo", "baaFactPageUrl")
    out = [{"licence": r["baaName"], "kind": r["baaKind"].capitalize(), "active": {"Y": "yes", "N": "no"}[r["baaActive"]], "valid_from": day_from(r["baaDateValidFrom"]),
            "valid_to": day_from(r["baaDateValidTo"]), "url": r["baaFactPageUrl"]} for r in rows]
    return sorted(out, key=lambda r: r["licence"]), {"edition": "Licence table", "source_date": "", "latest": max(r["valid_from"] for r in out)}


# ----------------------------------------------------- checks before acceptance

# key: what identifies a row. figures: columns that must be numbers or blank.
# floor: the fewest rows a real release can have. signed: columns that may be negative.
DATASETS = {
    # Sequestered mass is a balance, so EPA publishes some negative years.
    "epa-storage": {"parse": parse_epa, "key": ("facility_id", "subpart", "year"), "figures": ("tonnes",), "floor": 100, "signed": ("tonnes",)},
    "epa-nearby": {"parse": parse_epa_nearby, "key": ("facility_id",), "figures": ("co2_tonnes", "kilometres"), "floor": 10},
    "alberta-injection": {"parse": parse_alberta, "key": ("project", "year"), "figures": ("injected_mt",), "floor": 14, "most": {"injected_mt": 20}},
    "cer-safeguard": {"parse": parse_safeguard, "key": ("facility", "period"), "figures": tuple(SAFEGUARD.values()), "floor": 2, "signed": ("net_position",)},
    "cer-credits": {"parse": parse_accu, "key": ("project_id",), "figures": ("credits_issued",), "floor": 1},
    "us-awards": {"parse": parse_usaspending, "key": ("award_id",), "figures": ("obligated_usd", "outlaid_usd"), "floor": 50, "signed": ("obligated_usd", "outlaid_usd")},
    "eu-innovation-fund": {"parse": parse_innovation_fund, "key": ("project", "call"), "figures": ("grant_eur",), "floor": 30},
    "emissions": {"parse": parse_owid, "key": ("country", "year"), "figures": ("co2_mt", "tonnes_per_person", "cumulative_mt"), "floor": 200},
    "carbon-budget": {"parse": parse_gcb, "key": ("year",), "figures": tuple(GCB.values()), "floor": 60, "signed": ("imbalance_mt", "land_mt", "land_use_mt")},
    "ccs-patents": {"parse": parse_patents, "key": ("year",), "figures": ("patents",), "floor": 20},
    "edgar-sectors": {"parse": parse_edgar, "key": ("country", "sector", "year"), "figures": ("co2_mt",), "floor": 7},
    "gem-plants": {"parse": parse_gem, "key": ("plant_id",), "figures": ("lat", "lon"), "floor": 1, "signed": ("lat", "lon")},
    "research-queue": {"parse": parse_openalex, "key": ("openalex_id",), "figures": (), "floor": 1, "rolling": True},
    "ieaghg-reports": {"parse": parse_ieaghg, "key": ("url",), "figures": (), "floor": 10, "rolling": True},
    "norway-injection": {"parse": parse_sodir_injection, "key": ("well", "month"), "figures": ("tonnes", "running_total"), "floor": 12},
    "norway-licences": {"parse": parse_sodir_licences, "key": ("licence",), "figures": (), "floor": 10},
}


def validate(name: str, rows: list[dict], accepted: list[dict] | None = None) -> list[str]:
    """Reasons to refuse a release. Empty when it can be accepted."""
    spec, problems = DATASETS[name], []
    if len(rows) < spec["floor"]:
        problems.append(f"{len(rows)} rows, expected at least {spec['floor']}")
    repeated = [k for k, n in Counter(tuple(r[c] for c in spec["key"]) for r in rows).items() if n > 1]
    if repeated:
        problems.append(f"the same record appears twice: {repeated[:3]}")
    for column in spec["figures"]:
        for r in rows:
            value = r[column]
            if value == "":
                continue
            if number(value) is None:
                problems.append(f"{column} is not a number: {value!r}")
            elif number(value) < 0 and column not in spec.get("signed", ()):
                problems.append(f"{column} is negative: {value}")
            elif number(value) > spec.get("most", {}).get(column, math.inf):
                problems.append(f"{column} is too large for its unit: {value}")
    if accepted:
        # A release may revise or add. Losing rows or figures that were there means something broke.
        if not spec.get("rolling"):
            lost = {tuple(r[c] for c in spec["key"]) for r in accepted} - {tuple(r[c] for c in spec["key"]) for r in rows}
            if len(lost) > max(1, len(accepted) // 20):
                problems.append(f"{len(lost)} accepted records are missing, for example {sorted(lost)[0]}")
        for column in spec["figures"]:
            before, now = (sum(r[column] != "" for r in group) for group in (accepted, rows))
            if now < before * 0.9:
                problems.append(f"{column}: {now} figures where {before} were accepted before")
    return problems


def revisions(name: str, before: list[dict], after: list[dict]) -> list[dict]:
    """Figures that changed for a record already accepted. A new record is an addition, not a revision."""
    key = DATASETS[name]["key"]
    old = {tuple(r[c] for c in key): r for r in before}
    out = []
    for r in after:
        was = old.get(tuple(r[c] for c in key))
        for column in DATASETS[name]["figures"]:
            if was is not None and was.get(column, "") != r[column]:
                out.append({"record": " / ".join(r[c] for c in key), "column": column, "before": was.get(column, ""), "after": r[column]})
    return out


def as_csv(rows: list[dict]) -> str:
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def checksum(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load(name: str, folder: Path = ACCEPTED) -> list[dict]:
    """The accepted rows, or an empty list when a source has never been accepted."""
    path = folder / f"{name}.csv"
    return csv_rows(path, "utf-8") if path.exists() else []


def manifest(folder: Path = ACCEPTED) -> dict:
    path = folder / "manifest.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def write_whole(path: Path, text: str) -> None:
    """Replace a file in one step, so an interrupted refresh leaves the old one intact."""
    path.parent.mkdir(parents=True, exist_ok=True)
    handle, temporary = tempfile.mkstemp(dir=str(path.parent), prefix=".partial-")
    try:
        with os.fdopen(handle, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        os.chmod(temporary, 0o644)
        os.replace(temporary, path)
    except BaseException:
        if os.path.exists(temporary):
            os.unlink(temporary)
        raise


def note(name: str, entry: dict, folder: Path = ACCEPTED) -> None:
    """Update one source's line in the manifest and leave the others alone."""
    known = manifest(folder)
    known[name] = {**known.get(name, {}), **entry}
    write_whole(folder / "manifest.json", json.dumps(dict(sorted(known.items())), ensure_ascii=False, indent=2) + "\n")


def offer(name: str, rows: list[dict], info: dict, source: dict, today: str = "", folder: Path = ACCEPTED, dry_run: bool = False) -> dict:
    """Check a parsed release and accept it when it passes. Returns what happened."""
    today, accepted = today or date.today().isoformat(), load(name, folder)
    problems = validate(name, rows, accepted)
    if problems:
        result = {"outcome": "rejected", "problems": problems[:10]}
        if not dry_run:
            note(name, {"last_checked": today, "last_outcome": "rejected", "last_problem": problems[0]}, folder)
        return result
    text = as_csv(rows)
    known = manifest(folder).get(name, {})
    if accepted and checksum(text) == known.get("values_sha256"):
        outcome = "metadata only" if source.get("file_sha256") != known.get("file_sha256") else "no change"
    else:
        outcome = "updated"
    changed = revisions(name, accepted, rows)
    if not dry_run:
        if outcome == "updated":
            write_whole(folder / f"{name}.csv", text)
        # A changed file with the same values keeps its acceptance date: nothing new was learned.
        kept = {"accepted": today, "edition": info["edition"], "latest_observation": info["latest"], "source_date": info["source_date"],
                "rows": len(rows), "values_sha256": checksum(text), "revised_figures": len(changed)} if outcome == "updated" else {}
        note(name, {**kept, **source, "last_checked": today, "last_successful_check": today, "last_outcome": outcome, "last_problem": ""}, folder)
    return {"outcome": outcome, "rows": len(rows), "added": len(rows) - len(accepted), "revised": changed}
