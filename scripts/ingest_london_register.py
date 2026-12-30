#!/usr/bin/env python3
"""Import the newest London Register workbook into reviewable CSV files.

The edition, dates, web address and checksum come from the publisher's Zenodo record, so nothing about an edition is
typed in here. ``--latest`` finds the newest edition through the address that covers every version, downloads the
workbook and checks it. Without it the script reads a workbook and record that are already in ``dashboard/data/sources``.

The import stops if the workbook's layout has changed, or if the projects do not add up to the publisher's own totals.
Blank years stay blank: they mean "no figure", never zero.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import urllib.request
from datetime import date
from pathlib import Path

from xlsx_xml import read_sheet, sheet_targets

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "dashboard" / "data" / "baselines" / "london-register"
SOURCES = ROOT / "dashboard" / "data" / "sources"
CONCEPT_URL = "https://zenodo.org/api/records/15147435"  # always redirects to the newest version

COUNTRY_NORMALISE = {"USA": "United States"}
STORAGE_TYPES = {"Geological Storage": "dedicated", "Geological Storage with Oil Recovery": "eor"}
# The register has two storage types. CO2CRC separates gas-processing reinjection (signed-off design of 13 July 2026).
ASSOCIATED_PROJECTS = {"Qatar LNG"}
BASIS = {
    "EPA Subpart RR (net sequestered)": "net", "Net stored / sequestered (source-stated)": "net",
    "Injected (gross; no recycle netting stated)": "gross",
    "CO2 received / delivered for injection": "received", "Basis not stated in source": "not_stated",
}
NO_FIGURE = "no-figure-reported"


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "CCS-Intelligence-Monitor/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def trim_record(raw: dict) -> dict:
    """The parts of a Zenodo record that identify an edition."""
    sheets = [f for f in raw["files"] if f["key"].lower().endswith(".xlsx")]
    if len(sheets) != 1:
        raise ValueError(f"expected one workbook in the Zenodo record, found {[f['key'] for f in sheets]}")
    published = raw["metadata"]["publication_date"]
    year = re.search(r"20\d\d", sheets[0]["key"])
    return {"doi": raw["doi"], "record_url": f"https://zenodo.org/records/{raw['id']}", "published": published,
            "edition": year.group(0) if year else published[:4], "licence": raw["metadata"]["license"]["id"],
            "workbook": sheets[0]["key"], "size": sheets[0]["size"], "checksum": sheets[0]["checksum"],
            "download_url": sheets[0]["links"]["self"]}


def download_latest() -> tuple[Path, Path]:
    record = trim_record(json.loads(fetch(CONCEPT_URL)))
    payload = fetch(record["download_url"])
    if "md5:" + hashlib.md5(payload).hexdigest() != record["checksum"]:
        raise ValueError("the downloaded workbook does not match the checksum on Zenodo")
    workbook = SOURCES / f"london-register-{record['edition']}.xlsx"
    details = workbook.with_suffix(".json")
    workbook.write_bytes(payload)
    details.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return workbook, details


def check() -> None:
    """Compare the newest edition with the one in use. Prints one line and changes nothing."""
    newest = trim_record(json.loads(fetch(CONCEPT_URL)))
    used = json.loads((OUT_DIR / "metadata.json").read_text(encoding="utf-8"))
    state = "current" if newest["doi"] == used["doi"] else "newer"
    print(f"{state} {newest['doi']} {newest['edition']} {newest['published']}")


def number(value) -> float | None:
    if value in (None, ""):
        return None
    if not isinstance(value, (int, float)) or value < 0:
        raise ValueError(f"invalid storage value {value!r}")
    return float(value)


def published_totals(path: Path) -> dict:
    """The publisher's headline row: totals, and the year it marks as still being reported."""
    rows = read_sheet(path, "Overview")
    for i, row in enumerate(rows):
        labels = [str(v or "").strip().upper() for v in row]
        if "PROJECTS" not in labels:
            continue
        found = {label: value for label, value in zip(labels, rows[i + 1]) if label}
        partial = [int(m.group(1)) for m in (re.match(r"(\d{4}) REPORTED-TO-DATE", x) for x in found) if m]
        annual = [int(m.group(1)) for m in (re.match(r"(\d{4}) ANNUAL", x) for x in found) if m]
        totals = {int(re.search(r"\d{4}", k).group(0)): v for k, v in found.items() if k.startswith("CUMULATIVE TO")}
        if len(annual) != 1 or len(partial) > 1 or not totals:
            raise ValueError(f"London Register headline row changed: {sorted(found)}")
        return {"projects": int(found["PROJECTS"]), "annual_year": annual[0], "annual": found[f"{annual[0]} ANNUAL"],
                "partial_year": partial[0] if partial else None, "cumulative": totals}
    raise ValueError("London Register Overview sheet has no headline row")


def recovery_basis(path: Path) -> dict[str, float]:
    """How the volumes stored with oil recovery were measured, in Mt."""
    out: dict[str, float] = {}
    for row in read_sheet(path, "GeoStorage with Oil Recovery"):
        cells = [v for v in row if v not in (None, "")]
        if len(cells) == 3 and cells[0] in BASIS and isinstance(cells[1], (int, float)):
            out[BASIS[cells[0]]] = out.get(BASIS[cells[0]], 0) + cells[1]
    if set(out) != set(BASIS.values()):
        raise ValueError(f"London Register measurement basis table changed: {sorted(out)}")
    return {k: round(v, 6) for k, v in out.items()}


def coverage(annual: list[dict], year: int) -> dict:
    """Populated values only; blanks are neither summed nor counted."""
    values = [r["actual_stored_mt"] for r in annual if r["year"] == year]
    known = [v for v in values if v != ""]
    return {"mt": round(sum(known), 6) if known else None, "with_value": len(known),
            "zero": sum(v == 0 for v in known), "missing": len(values) - len(known)}


def parse_workbook(path: Path, record: dict) -> tuple[list[dict], list[dict], dict]:
    if not {"Overview", "By project", "GeoStorage with Oil Recovery"} <= set(sheet_targets(path)):
        raise ValueError("London Register sheets changed")
    rows, published = read_sheet(path, "By project"), published_totals(path)
    top = next((i for i, r in enumerate(rows) if [str(v or "") for v in r[:3]] == ["Continent", "Country", "Project"]), None)
    if top is None:
        raise ValueError("London Register project header changed")
    header = [str(v or "").strip() for v in rows[top]]
    kind, years = header.index("Storage type"), [int(h) for h in header if re.fullmatch(r"(19|20)\d\d", h)]
    first = header.index(str(years[0]))
    if years != list(range(years[0], years[-1] + 1)) or years[-1] != max(published["cumulative"]):
        raise ValueError(f"unexpected London Register year range: {years[:1]}..{years[-1:]}")

    projects, annual = [], []
    vintage = {"source_vintage": record["published"], "source_url": record["record_url"]}
    for row in rows[top + 1:]:
        row = list(row) + [None] * (len(header) - len(row))
        country, name, storage = (str(row[i] or "").strip() for i in (1, 2, kind))
        if not country:  # continent subtotals and the closing total
            continue
        if not name or storage not in STORAGE_TYPES:
            raise ValueError(f"incomplete London Register project: {row[:6]}")
        cls = "associated" if name in ASSOCIATED_PROJECTS else STORAGE_TYPES[storage]
        country = COUNTRY_NORMALISE.get(country, country)
        base = {"source_project_id": f"london-{record['edition']}-{len(projects) + 1:03d}", "project_name": name, "country": country}
        values = {y: number(row[first + i]) for i, y in enumerate(years)}
        known = {y: v for y, v in values.items() if v is not None}
        annual += [{**base, "storage_class": cls, "year": y, "actual_stored_mt": "" if v is None else round(v, 9),
                    "value_status": NO_FIGURE if v is None else "reported-actual-standardised", **vintage}
                   for y, v in values.items()]
        latest = values[published["annual_year"]]
        projects.append({
            **base, "storage_type_reported": storage, "storage_class": cls,
            "storage_class_basis": "reported-class" if cls == "eor" else "derived-destination-class",
            "classification_confidence": "high" if cls == "eor" else "medium",
            "record_type": "company aggregate" if "aggregate" in name.lower() else "project",
            "first_reported_year": min(known, default=""), "latest_reported_year": max(known, default=""),
            # For the latest complete year. Blank when the register gives no value, never zero.
            "latest_annual_stored_mt": "" if latest is None else round(latest, 9),
            # An entry without a single figure has no total. It is not an entry that stored nothing.
            "cumulative_stored_mt": round(sum(known.values()), 9) if known else "",
            "population_coverage": f"{published['projects']} records in London Register {record['edition']}",
            "value_status": "reported-actual-standardised" if known else NO_FIGURE, **vintage})

    total, year = sum(p["cumulative_stored_mt"] or 0 for p in projects), published["annual_year"]
    now = coverage(annual, year)
    to_year = sum(r["actual_stored_mt"] for r in annual if r["actual_stored_mt"] != "" and r["year"] <= year)
    checks = {"project count": (len(projects), published["projects"]), "cumulative total": (total, published["cumulative"][years[-1]]),
              f"total to {year}": (to_year, published["cumulative"].get(year, to_year)), f"{year} total": (now["mt"], published["annual"])}
    wrong = {k: v for k, v in checks.items() if abs(v[0] - v[1]) > 0.0006}
    if wrong:
        raise ValueError(f"projects do not add up to the London Register's published totals: {wrong}")

    def annual_fields(found: dict) -> dict:
        return {"latest_annual_mt": found["mt"], "latest_annual_projects_with_value": found["with_value"],
                "latest_annual_projects_recorded_zero": found["zero"], "latest_annual_projects_missing": found["missing"]}

    totals = annual_fields(now)
    partial = published["partial_year"]
    summary = {
        "project_count": len(projects), "company_aggregates": sum(p["record_type"] != "project" for p in projects),
        "year_start": years[0], "year_end": years[-1], "annual_year": year,
        "cumulative_all_storage_mt": round(total, 6), "cumulative_to_annual_year_mt": round(to_year, 6),
        "latest_annual_all_storage_mt": totals.pop("latest_annual_mt"), **totals,
        "incomplete_year": {"year": partial, "mt": coverage(annual, partial)["mt"], "projects_with_value": coverage(annual, partial)["with_value"]} if partial else None,
        "oil_recovery_basis_mt": recovery_basis(path),
        "by_storage_class": {cls: {
            "projects": sum(p["storage_class"] == cls for p in projects),
            "cumulative_mt": round(sum(p["cumulative_stored_mt"] or 0 for p in projects if p["storage_class"] == cls), 6),
            **annual_fields(coverage([r for r in annual if r["storage_class"] == cls], year))} for cls in ("dedicated", "associated", "eor")},
    }
    if abs(sum(summary["oil_recovery_basis_mt"].values()) - summary["by_storage_class"]["eor"]["cumulative_mt"]) > 0.001:
        raise ValueError("the measurement basis table does not add up to the volume stored with oil recovery")
    return projects, annual, summary


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def newest_local() -> tuple[Path, Path]:
    records = sorted(SOURCES.glob("london-register-*.json"))
    if not records:
        raise SystemExit("No register on file. Run with --latest.")
    return records[-1].with_suffix(".xlsx"), records[-1]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--latest", action="store_true", help="download the newest edition from Zenodo first")
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    parser.add_argument("--retrieved", default=os.environ.get("RETRIEVED_DATE"))
    parser.add_argument("--check", action="store_true", help="only report whether a newer edition exists")
    args = parser.parse_args()
    if args.check:
        check()
        return
    workbook, details = download_latest() if args.latest else newest_local()
    record = json.loads(details.read_text(encoding="utf-8"))
    payload = workbook.read_bytes()
    if "md5:" + hashlib.md5(payload).hexdigest() != record["checksum"]:
        raise ValueError(f"{workbook.name} does not match the checksum on Zenodo")
    projects, annual, summary = parse_workbook(workbook, record)
    path, previous, retrieved = args.output_dir / "metadata.json", None, args.retrieved
    if path.exists():
        old = json.loads(path.read_text(encoding="utf-8"))
        if old["edition"] == record["edition"]:
            previous, retrieved = old.get("previous_edition"), retrieved or old["retrieval_date"]
        else:
            previous = {"edition": old["edition"], "doi": old["doi"], **{k: old["summary"].get(k) for k in (
                "project_count", "year_end", "cumulative_all_storage_mt", "latest_annual_all_storage_mt", "latest_annual_projects_with_value")}}
    write_csv(args.output_dir / "projects.csv", projects)
    write_csv(args.output_dir / "annual-storage.csv", annual)
    metadata = {
        "dataset": "The London Register of Subsurface CO2 Storage", "edition": record["edition"], "update_date": record["published"],
        "retrieval_date": retrieved or date.today().isoformat(), "source_url": record["record_url"], "download_url": record["download_url"],
        "licence": {"cc-by-4.0": "CC BY 4.0"}.get(record["licence"], record["licence"]), "doi": record["doi"],
        "source_filename": workbook.name, "source_sha256": hashlib.sha256(payload).hexdigest(),
        "methodology": "“By project” sheet: one selected value for each project and year, in Mt CO2. Some years are averages "
                       "derived from cumulative disclosures. Checked against the publisher's own totals. Not audited financial data.",
        "summary": summary, "previous_edition": previous,
    }
    path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"London Register {record['edition']}: {len(projects)} records, {summary['cumulative_all_storage_mt']:.1f} Mt to {summary['year_end']}, "
          f"{summary['latest_annual_all_storage_mt']:.1f} Mt in {summary['annual_year']}. All published totals match.")


if __name__ == "__main__":
    main()
