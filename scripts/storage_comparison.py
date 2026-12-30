#!/usr/bin/env python3
"""What changed at the register's entries that reported in both of its two latest years.

A figure in both years does not make an entry comparable. An entry enters the strict comparison only when a reviewer
has recorded, for each year and for this edition of the register, a full year, the same measure, the same series and
the same unit (dashboard/data/curation/storage-comparability.csv). That shows only that a project can be compared with
itself. Amounts of different projects are added only when they are the same measure, so injected and stored amounts are
never one total. The result is computed from those rows, so a new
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
          "earlier_direct_mt", "later_direct_mt", "precision", "earlier_quality", "later_quality", "in_both_years", "in_strict_comparison", "decision", "reason", "earlier_source", "earlier_source_url", "earlier_locator", "later_source", "later_source_url", "later_locator", "register_doi"]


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


def marks(doi: str, path: Path = REVIEW) -> dict[tuple[str, str], str]:
    """How the operator marked a figure. A mark is a warning, so it also stands when an earlier edition is built again."""
    return {k: r["verified"] for k, r in reviewed(doi, path=path).items() if r.get("verified")}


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


QUALITY = {"yes": "Reported as final", "no": "Marked unverified by the operator", "": "Not stated"}


def used(row: dict) -> dict:
    """The two amounts of one project from one source: the operator's or regulator's own series when it covers both years, else the register's.

    The two sources are never mixed, because a rounded register amount beside an exact operator amount gives a false difference.
    """
    direct = row["earlier_direct_mt"] is not None and row["later_direct_mt"] is not None
    a, b = (row["earlier_direct_mt"], row["later_direct_mt"]) if direct else (row["earlier_mt"], row["later_mt"])
    return {"earlier_mt": a, "later_mt": b, "difference_mt": None if a is None or b is None else b - a, "change": change(a, b), "direct": direct}


def leave_one_out(pairs: list[tuple[str, float, float]]) -> dict | None:
    """What each member adds to a valid total, and what the total says without it.

    `pairs` holds (name, first amount, second amount). The caller must already know that the amounts can be added: this
    test describes a total and never makes an invalid one acceptable. With one member there is nothing to test.
    """
    if len(pairs) < 2:
        return None
    first, second = fsum(a for _, a, _ in pairs), fsum(b for _, _, b in pairs)
    out = []
    for i, (name, a, b) in enumerate(pairs):
        rest = [p for j, p in enumerate(pairs) if j != i]
        x, y = fsum(p[1] for p in rest), fsum(p[2] for p in rest)
        out.append({"name": name, "adds": b - a, "without_first": x, "without_second": y, "without_difference": y - x, "without_change": change(x, y), "without_ratio": y / x if x else None})
    whole = second - first
    sign = lambda v: (v > 0) - (v < 0)  # noqa: E731
    return {"difference": whole, "members": out, "reversed_by": [m["name"] for m in out if sign(m["without_difference"]) != sign(whole)]}


def subtotal(rows: list[dict]) -> dict:
    """The total of projects that report one measure. Injected and stored amounts are different quantities and are refused."""
    kinds = {(r["later_measure"], r["earlier_measure"]) for r in rows}
    if len(kinds) > 1:
        raise ValueError(f"amounts of different measures cannot be added: {sorted(kinds)}")
    return {**group([used(r) for r in rows]), "sensitivity": leave_one_out([(r["project_name"], used(r)["earlier_mt"], used(r)["later_mt"]) for r in rows])}


def compare(annual: list[dict], projects: list[dict], summary: dict, doi: str, review: dict) -> dict:
    """The reporting overlap, the strict comparison and the reason for every entry."""
    known = marks(doi)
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
                     "later_source": (b or {}).get("source_name", ""), "later_source_url": (b or {}).get("source_url", ""), "register_doi": doi,
                     "earlier_direct_mt": number((a or {}).get("direct_mt")), "later_direct_mt": number((b or {}).get("direct_mt")), "precision": (b or {}).get("precision", ""),
                     "earlier_quality": QUALITY[(a or {}).get("verified") or known.get((p["source_project_id"], first), "")] if before is not None else "", "later_quality": QUALITY[(b or {}).get("verified") or known.get((p["source_project_id"], second), "")] if after is not None else "",
                     "earlier_locator": (a or {}).get("locator", ""), "later_locator": (b or {}).get("locator", ""), "earlier_supports": (a or {}).get("supports", ""), "later_supports": (b or {}).get("supports", ""), "earlier_verified": (a or {}).get("verified", ""), "later_verified": (b or {}).get("verified", "")})
    both = [r for r in rows if r["in_both_years"]]
    strict = [r for r in both if r["in_strict_comparison"]]
    everyone, matched, sites = group(rows), group(both), group([r for r in both if r["record_type"] == "project"])
    by_measure = {}
    for name in dict.fromkeys(r["later_measure"] for r in sorted(strict, key=lambda r: -used(r)["later_mt"])):
        members = [r for r in strict if r["later_measure"] == name]
        by_measure[name] = {"projects": [r["project_name"] for r in members], "ids": [r["source_project_id"] for r in members], **subtotal(members)}
    # The largest entries that stopped at the earlier year show how far missing reports alone can move the totals.
    gone = sorted((r for r in rows if r["later_mt"] is None), key=lambda r: (-r["earlier_mt"], r["source_project_id"]))
    return {
        "earlier_year": first, "later_year": second, "later_year_incomplete": bool(summary.get("incomplete_year")), "register_doi": doi, "rows": rows,
        "all": everyone, "both": matched, "both_projects": sites, "compared": len(strict), "by_measure": by_measure,
        "only_earlier": len(gone), "only_later": sum(r["earlier_mt"] is None for r in rows),
        "only_earlier_by_country": dict(Counter(r["country"] for r in gone).most_common()),
        "largest_only_earlier": [{k: r[k] for k in ("source_project_id", "project_name", "country", "earlier_mt")} for r in gone[:3]],
    }


def write(result: dict, path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        out = csv.DictWriter(handle, FIELDS, lineterminator="\n", extrasaction="ignore")
        out.writeheader()
        for r in result["rows"]:
            out.writerow({**r, "in_both_years": "yes" if r["in_both_years"] else "no", "in_strict_comparison": "yes" if r["in_strict_comparison"] else "no",
                          **{k: "" if r[k] is None else repr(r[k]) for k in ("earlier_mt", "later_mt", "earlier_direct_mt", "later_direct_mt")}})
