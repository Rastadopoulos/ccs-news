#!/usr/bin/env python3
"""Ingest the verifiable structured portion of GCCSI Global Status 2026.

The 2026 report names every operating and in-construction facility, but gives
only counts for projects in development. This importer therefore covers the two
named stages and never presents them as an all-stage country table.

It stops if the parsed rows do not match the report's own published totals.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dashboard" / "data" / "baselines" / "gccsi"
SOURCE_URL = "https://www.globalccsinstitute.com/wp-content/uploads/2026/10/Global-Status-of-CCS-2026-report-Global-CCS-Institute.pdf"
VINTAGE = "2026-07"

# Printed in the report (executive summary and pp.7-8), as of 31 July 2026.
GLOBAL = {
    "operating_facilities": 113, "operating_capacity_mtpa": 68,
    "construction_facilities": 59, "construction_capacity_mtpa": 56,
    "development_facilities": 660, "pipeline_facilities": 832,
    "pipeline_capacity_mtpa": 522,
}
PREVIOUS = {
    "edition": "2025", "data_asof": "2025-07",
    "operating_facilities": 77, "operating_capacity_mtpa": 64,
    "construction_facilities": 47, "construction_capacity_mtpa": 44,
    "development_facilities": 610, "pipeline_facilities": 734,
    "pipeline_capacity_mtpa": 513,
    # The full 2025 report is no longer offered at a direct address. Its executive summary states every value above.
    "source_url": "https://www.globalccsinstitute.com/wp-content/uploads/2025/10/GSR-2025-Executive-Summary-21-October.pdf",
}
# "Major amendments received after the cut-off date" (p.57). The headline counts
# above do not include these moves.
AMENDMENTS = {
    "Yara Sluiskil Plant": "operating",
    "INEOS Project Greensand Storage": "operating",
    "NuCor Steel DRI": "operating",
    "Regional Werke AG Baden CO2 Energie": "operating",
    "Enhance Energy Origins Carbon Storage Hub": "construction",
}
# Shown on the dashboard beside the previous edition's figures.
EDITION_NOTE = (
    "The report says new projects are smaller on average and many are transport or storage sites with no "
    "capture capacity. Yara Sluiskil, Greensand, Nucor and Baden moved to operating after the cut-off and "
    "are not in the operating count."
)
COUNTRY = {"United States of America": "United States", "Türkiye": "Turkey"}
STAGES = {"In operation": "operating", "In construction": "construction"}


def norm(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def parse_facilities(text: str) -> list[dict]:
    """Rows are name / country / year / industry / capacity / storage, separated
    by runs of spaces. A long name wraps onto the next line on its own."""
    rows: list[dict] = []
    stage = None
    in_table = False
    for page in text.split("\f"):
        if not re.search(r"Facility name\s{2,}Country\s{2,}Operational year", page):
            in_table = False
            continue
        for line in page.split("\n"):
            cells = re.split(r"\s{2,}", line.strip())
            if cells[0] in STAGES:
                stage = STAGES[cells[0]]
                continue
            if cells[0].startswith("Facility name"):
                in_table = len(cells) > 2 and cells[2] == "Operational year"
                continue
            if not in_table or stage is None or not line.strip():
                continue
            if len(cells) >= 5 and re.fullmatch(r"\d{4}|Not [Ss]pecified", cells[2]):
                rows.append({"stage": stage, "name": cells[0], "country": COUNTRY.get(cells[1], cells[1]),
                             "year": cells[2] if cells[2].isdigit() else "",
                             "industry": cells[3], "capacity": cells[4]})
            elif len(cells) == 1 and rows and re.search(r"\([A-Z]{3}\)$", cells[0]) \
                    and not re.search(r"\([A-Z]{3}\)$", rows[-1]["name"]):
                rows[-1]["name"] += " " + cells[0]
    for row in rows:
        row["name"] = re.sub(r"\s*\([A-Z]{3}\)$", "", row["name"])
        value = row.pop("capacity")
        row["capacity"] = float(value) if re.fullmatch(r"\d+(\.\d+)?", value) else None
        row["basis"] = ("capture_capacity" if row["capacity"] is not None
                        else "not_applicable_transport_storage" if value.startswith("N/A")
                        else "not_reported")
    return rows


def check_totals(rows: list[dict]) -> None:
    for stage in ("operating", "construction"):
        chosen = [r for r in rows if r["stage"] == stage]
        capacity = sum(r["capacity"] or 0 for r in chosen)
        if len(chosen) != GLOBAL[f"{stage}_facilities"]:
            raise ValueError(f"expected {GLOBAL[f'{stage}_facilities']} {stage} rows; got {len(chosen)}")
        if abs(capacity - GLOBAL[f"{stage}_capacity_mtpa"]) > 1:
            raise ValueError(f"{stage} rows add to {capacity:.2f} Mtpa, not {GLOBAL[f'{stage}_capacity_mtpa']}")


def aliases() -> list[tuple[str, str]]:
    path = ROOT / "dashboard" / "data" / "curation" / "entity-seed.csv"
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return [(norm(alias), row["project_id"]) for row in csv.DictReader(handle)
                for alias in row["aliases"].split("|") if norm(alias)]


def write(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf", type=Path)
    ap.add_argument("--output-dir", type=Path, default=OUT)
    ap.add_argument("--retrieved", default=date.today().isoformat())
    args = ap.parse_args()
    if not args.pdf.exists():
        raise SystemExit(f"missing source PDF: {args.pdf}")
    text = subprocess.run(["pdftotext", "-layout", str(args.pdf), "-"],
                          check=True, capture_output=True, encoding="utf-8").stdout
    raw = parse_facilities(text)
    check_totals(raw)

    alias_index = aliases()
    output: dict[str, list[dict]] = {"operating": [], "construction": []}
    review = []
    for row in raw:
        rows = output[row["stage"]]
        source_id = f"gccsi-2026-{row['stage']}-{len(rows) + 1:03d}"
        matches = sorted({pid for alias, pid in alias_index if alias in norm(row["name"])})
        project_id = matches[0] if len(matches) == 1 else ""
        status = "matched" if project_id else ("ambiguous" if matches else "unmatched")
        rows.append({
            "source_project_id": source_id, "project_name": row["name"],
            "canonical_project_id": project_id, "mapping_status": status,
            "country": row["country"], "lifecycle_stage": row["stage"],
            "expected_operational_year": row["year"], "industry": row["industry"],
            "capacity_basis": row["basis"],
            "capture_capacity_mtpa": "" if row["capacity"] is None else row["capacity"],
            "stage_after_cutoff": AMENDMENTS.get(row["name"], ""),
            "source_vintage": VINTAGE, "source_url": SOURCE_URL,
        })
        if status != "matched":
            review.append({
                "source_project_id": source_id, "project_name": row["name"],
                "country": row["country"], "candidate_project_ids": "|".join(matches),
                "mapping_status": status, "review_note": "Name review required; do not guess",
            })
    write(args.output_dir / "operating-projects.csv", output["operating"])
    write(args.output_dir / "construction-projects.csv", output["construction"])
    write(args.output_dir / "crosswalk-review.csv", review)
    australia = [r for r in output["operating"] if r["country"] == "Australia"]
    every = output["operating"] + output["construction"]
    summary = {
        "dataset": "Global Status of CCS 2026",
        "edition": "2026", "data_asof": VINTAGE, "retrieval_date": args.retrieved,
        "source_url": SOURCE_URL,
        "source_sha256": hashlib.sha256(args.pdf.read_bytes()).hexdigest(),
        "structured_scope": "The report's complete lists of 113 operating and 59 in-construction facilities.",
        "country_scope_limitation": (
            "GSR 2026 names operating and in-construction facilities only; projects in development are "
            "counted but not listed. The country map takes operating, construction and capacity from this "
            "edition; in-development counts stay GSR 2024 and are labelled so. Vintages are never added together."
        ),
        "global": GLOBAL,
        "previous_edition": PREVIOUS,
        "edition_note": EDITION_NOTE,
        "amendments_after_cutoff": AMENDMENTS,
        "australia_operating": {
            "facilities": len(australia),
            "capture_capacity_mtpa": round(sum(r["capture_capacity_mtpa"] or 0 for r in australia), 3),
            "names": [r["project_name"] for r in australia],
        },
        "operating_rows": len(output["operating"]),
        "construction_rows": len(output["construction"]),
        "construction_rows_with_capture_capacity": sum(r["capture_capacity_mtpa"] != "" for r in output["construction"]),
        "canonical_matches": sum(r["mapping_status"] == "matched" for r in every),
        "crosswalk_review": len(review),
        "not_audited_financial_data": True,
        "methodology": "PDF tables located by column headings; capacities kept as Mtpa; transport and storage rows stay blank; totals checked against the report.",
    }
    (args.output_dir / "metadata.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {len(output['operating'])} operating and {len(output['construction'])} construction rows; "
          f"{summary['canonical_matches']} canonical matches")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
