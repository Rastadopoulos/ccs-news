#!/usr/bin/env python3
"""What changed at the register's entries that reported in both of its two latest years.

A figure in both years does not make an entry comparable. An entry enters the strict comparison only when a reviewer
has recorded, for each year and for this edition of the register, a full year, the same measure, the same series and
the same unit (dashboard/data/curation/storage-comparability.csv). The result is computed from those rows, so a new
edition starts with nothing eligible until somebody has read it. Entries are joined by the register's own number
within one edition, never by name. A blank is unknown, and a recorded zero is a value.
"""

from __future__ import annotations

import csv
from collections import Counter
from math import fsum
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
REVIEW = ROOT / "dashboard" / "data" / "curation" / "storage-comparability.csv"
FIELDS = ["source_project_id", "project_name", "country", "storage_class", "record_type", "earlier_year", "earlier_mt", "later_year", "later_mt", "earlier_coverage", "later_coverage", "earlier_measure", "later_measure",
          "in_both_years", "in_strict_comparison", "decision", "reason", "earlier_source", "earlier_source_url", "later_source", "later_source_url", "register_doi"]


def number(value: object) -> float | None:
    return None if value in (None, "") else float(value)


def reviewed(doi: str, day: str = "9999", path: Path = REVIEW) -> dict[tuple[str, str], dict]:
    """The reviewer's rows for one edition of the register. Rows for another edition never apply."""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8-sig", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r["register_doi"] == doi and r["reviewed"] <= day]
    out = {(r["source_project_id"], r["year"]): r for r in rows}
    if len(out) != len(rows):
        raise ValueError("storage-comparability.csv has two rows for one entry and year")
    return out


def years(summary: dict) -> tuple[str, str]:
    """The two latest years: the last complete one and the incomplete one, or the last two complete years."""
    partial, last = (summary.get("incomplete_year") or {}).get("year"), int(summary["annual_year"])
    return (str(last), str(partial)) if partial else (str(last - 1), str(last))


def decide(record_type: str, a: dict | None, b: dict | None) -> tuple[bool, str, str]:
    """(comparable, decision, reason). The first rule that fails is the reason."""
    if record_type != "project":
        return False, "Excluded: company total", (b or a or {}).get("reason") or "A company total covers several sites"
    if not a or not b:
        return False, "Not reviewed", "Nobody has reviewed this entry for this edition of the register"
    for row in (a, b):
        if row["coverage"] == "partial":
            return False, "Excluded: partial year", row["reason"]
    if not a["measure"] or not b["measure"]:
        return False, "Unknown: measure not stated", (a if not a["measure"] else b)["reason"]
    if a["unit"] != b["unit"] or a["measure"] != b["measure"]:
        return False, "Excluded: measure changed", f'{a["reason"]}. {b["reason"]}'
    if a["series"] != b["series"]:
        return False, "Excluded: method or source changed", f'{a["reason"]}. {b["reason"]}'
    for row in (a, b):
        if row["coverage"] != "full":
            return False, "Unknown: period or scope", f'{a["reason"]}. {b["reason"]}' if not b["reason"].startswith("As for") else a["reason"]
    return True, "Compared", f'{a["reason"]}. {b["reason"]}'


def change(before: float | None, after: float | None) -> float | None:
    """The change as a share of the earlier amount. There is none when that amount is missing or zero."""
    return None if before is None or after is None or before == 0 else (after - before) / before


def group(rows: list[dict]) -> dict:
    """Totals of one group, added from unrounded values."""
    a, b = [r["earlier_mt"] for r in rows if r["earlier_mt"] is not None], [r["later_mt"] for r in rows if r["later_mt"] is not None]
    before, after = fsum(a) if a else None, fsum(b) if b else None
    return {"earlier_count": len(a), "earlier_mt": before, "later_count": len(b), "later_mt": after, "difference_mt": None if before is None or after is None else after - before, "change": change(before, after)}


def compare(annual: list[dict], projects: list[dict], summary: dict, doi: str, review: dict) -> dict:
    """The reporting overlap, the strict comparison and the reason for every entry."""
    first, second = years(summary)
    seen = Counter((r["source_project_id"], str(r["year"])) for r in annual)
    if any(n > 1 for n in seen.values()):
        raise ValueError(f"the register has two amounts for one entry and year: {[k for k, n in seen.items() if n > 1]}")
    if len({r.get("source_vintage", "") for r in annual}) > 1:
        raise ValueError("amounts from two editions of the register cannot be compared")
    amount = {(r["source_project_id"], str(r["year"])): number(r["actual_stored_mt"]) for r in annual}
    rows = []
    for p in projects:
        key = p["source_project_id"]
        before, after = amount.get((key, first)), amount.get((key, second))
        if before is None and after is None:
            continue
        a, b = review.get((key, first)), review.get((key, second))
        both = before is not None and after is not None
        if both:
            strict, decision, reason = decide(p["record_type"], a, b)
        else:
            strict, decision = False, f"Only {first} reported" if after is None else f"Only {second} reported"
            reason = "A missing year does not mean that the site closed" if after is None else "A first figure does not mean that the site is new"
        rows.append({**{k: p[k] for k in ("source_project_id", "project_name", "country", "storage_class", "record_type")}, "earlier_year": first, "earlier_mt": before, "later_year": second, "later_mt": after,
                     "earlier_coverage": (a or {}).get("coverage", ""), "later_coverage": (b or {}).get("coverage", ""), "earlier_measure": (a or {}).get("measure", ""), "later_measure": (b or {}).get("measure", ""),
                     "in_both_years": both, "in_strict_comparison": strict, "decision": decision, "reason": reason, "earlier_source": (a or {}).get("source_name", ""), "earlier_source_url": (a or {}).get("source_url", ""),
                     "later_source": (b or {}).get("source_name", ""), "later_source_url": (b or {}).get("source_url", ""), "register_doi": doi, "earlier_verified": (a or {}).get("verified", ""), "later_verified": (b or {}).get("verified", "")})
    both = [r for r in rows if r["in_both_years"]]
    strict = [r for r in both if r["in_strict_comparison"]]
    everyone, matched, sites, chosen = group(rows), group(both), group([r for r in both if r["record_type"] == "project"]), group(strict)
    share = lambda part, whole: None if not whole or part is None else part / whole  # noqa: E731
    # The largest entry that was left out, to show how far one decision could move the result.
    left = max((r for r in both if not r["in_strict_comparison"] and r["record_type"] == "project"), key=lambda r: r["later_mt"], default=None)
    lead = max(strict, key=lambda r: r["later_mt"], default=None)
    return {
        "earlier_year": first, "later_year": second, "later_year_incomplete": bool(summary.get("incomplete_year")), "register_doi": doi, "rows": rows,
        "all": everyone, "both": matched, "both_projects": sites, "strict": chosen,
        "only_earlier": sum(r["later_mt"] is None for r in rows), "only_later": sum(r["earlier_mt"] is None for r in rows),
        "strict_share_earlier": share(chosen["earlier_mt"], everyone["earlier_mt"]), "strict_share_later": share(chosen["later_mt"], everyone["later_mt"]),
        "by_class": {k: group([r for r in strict if r["storage_class"] == k]) for k in sorted({r["storage_class"] for r in strict})},
        "largest": {"name": lead["project_name"], "share": share(lead["later_mt"], chosen["later_mt"]), "without": group([r for r in strict if r is not lead])} if lead else None,
        "sensitivity": {"name": left["project_name"], "decision": left["decision"], "with": group([*strict, left]), "earlier_mt": left["earlier_mt"], "later_mt": left["later_mt"]} if left else None,
    }


def write(result: dict, path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        out = csv.DictWriter(handle, FIELDS, lineterminator="\n", extrasaction="ignore")
        out.writeheader()
        for r in result["rows"]:
            out.writerow({**r, "in_both_years": "yes" if r["in_both_years"] else "no", "in_strict_comparison": "yes" if r["in_strict_comparison"] else "no",
                          **{k: "" if r[k] is None else repr(r[k]) for k in ("earlier_mt", "later_mt")}})
