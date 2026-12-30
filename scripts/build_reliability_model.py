#!/usr/bin/env python3
"""Reconcile funding, regions, capacity and Australian performance for one edition.

`compute(day)` returns every table and the summary for an edition date, using only
evidence that existed on that day. `main()` writes them to dashboard/data/model/.
"""

from __future__ import annotations

import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import _curation  # noqa: E402
import _funding  # noqa: E402
import build_dashboard as legacy  # noqa: E402
import coverage_report  # noqa: E402
import storage_comparison  # noqa: E402
from _countries import CONTINENT_GROUPS  # noqa: E402

DATA = ROOT / "dashboard" / "data"
OUT = DATA / "model"
POSITIVE_STATUSES = {"announced", "allocated", "committed", "spent"}
COVERAGE_WINDOW = 14

# A record without one reviewed country is counted once, in one of these groups.
SCOPE_BUCKET = {"multinational": "Several countries", "global": "Worldwide or general"}
UNREVIEWED_PLACE = "Location under review"


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def region_for(country: str, scope: str = "single") -> str:
    if country == "European Union":
        return "EU bloc"
    if country and scope == "single":
        return CONTINENT_GROUPS.get(country, UNREVIEWED_PLACE)
    return SCOPE_BUCKET.get(scope, UNREVIEWED_PLACE)


def as_float(value: object) -> float:
    try:
        return float(value) if value not in (None, "") else 0.0
    except (TypeError, ValueError):
        return 0.0


def sum_known(values) -> float | None:
    """Add up the stated values. None when nothing is stated: missing is not zero."""
    known = [as_float(v) for v in values if v not in (None, "")]
    return round(sum(known), 6) if known else None


# ------------------------------------------------------------------ funding

RECONCILIATION_FIELDS = [
    "record_type", "record_id", "country", "programme_or_project", "included_in", "instrument", "original_amount", "currency",
    "qualifier", "period", "ccs_amount_original_currency", "ccs_share", "classification", "stage", "conditions", "payment_status",
    "exchange_rate_to_aud", "exchange_rate_date", "amount_aud", "ccs_amount_aud", "added_to_dedicated_total", "reason",
    "public_note", "source", "source_date", "page", "source_link"]


def reconciliation_rows(programmes: list[dict], decisions: list[dict], commitments: list[dict], records: dict[str, dict],
                        fx: dict, fx_asof: str) -> list[dict]:
    """One public row for each programme, decision and government announcement, with its own evidence."""
    names = {p["programme_id"]: p["programme"] for p in programmes}
    titles = {d["decision_id"]: d["description"] for d in decisions}
    out = []

    def add(**row):
        rate = fx.get(row.get("currency")) if row.get("original_amount") not in (None, "") else None
        row.update(exchange_rate_to_aud=rate, exchange_rate_date=fx_asof if rate else "")
        out.append({k: "" if row.get(k) is None else row.get(k, "") for k in RECONCILIATION_FIELDS})

    for p in programmes:
        add(record_type="Programme limit", record_id=p["programme_id"], country=p["country"], programme_or_project=p["programme"],
            included_in=p["parent_name"], instrument=p["instrument"], original_amount=p["amount"], currency=p["currency"],
            qualifier=p["qualifier"], period=_funding.period_of(p), ccs_amount_original_currency=p["ccs_amount"], ccs_share=p["ccs_share_basis"],
            classification=p["limit_label"], stage=p["decision_stage"], conditions=p["conditionality"], amount_aud=p["amount_aud"],
            ccs_amount_aud=p["ccs_amount_aud"], added_to_dedicated_total="yes" if p["counted"] else "no", reason=p["limit_reason"],
            public_note=p["public_note"], source=p["source"], source_date=p["source_date"], page=p["page"], source_link=p["source_url"])
    for d in decisions:
        add(record_type="Payment" if d["amount_type"] == "payment" else "Selection, award or contract", record_id=d["decision_id"],
            country=d["country"], programme_or_project=d["description"],
            included_in=titles.get(d.get("included_in")) or names.get(d["programme_id"], ""), instrument=d["instrument"],
            original_amount=d["amount"], currency=d["currency"], qualifier=d["qualifier"], period=d["period"],
            classification=d["amount_type"], stage=d["stage"], conditions=d["conditionality"], payment_status=d["payment_status"],
            amount_aud=_funding.to_aud(d["amount"], d["currency"], fx), added_to_dedicated_total="no",
            reason="Decisions at different stages are listed and not added together", public_note=d["public_note"],
            source=d["source"], source_date=d["source_date"], page=d["page"], source_link=d["source_url"])
    kinds = {"ccs_public_funding_event": "Dedicated to CCS", "mixed_public_funding": "Also covers other technologies",
             "proposed_public_funding": "Proposed, not approved", "withdrawn_or_redirected_public_funding": "Withdrawn or redirected"}
    for c in commitments:
        if c["category"] not in kinds:
            continue
        r = records[c["commitment_id"]]
        same = c["duplicate_of"]
        add(record_type="Announcement", record_id=c["commitment_id"], country=c["primary_geography"] or c["region"],
            programme_or_project=r.get("headline"), included_in=names.get(r.get("_programme_id"), ""), instrument=r.get("_instrument"),
            original_amount=r.get("amount"), currency=r.get("currency"), period=f'{r["_period_years"]} years' if r.get("_period_years") else "",
            classification=kinds[c["category"]], stage=r.get("_decision_stage"),
            amount_aud=r.get("_amount_aud_excluded") if same else r.get("amount_aud"), added_to_dedicated_total="no",
            reason=f"Another report of {same}, counted once" if same else "An individual announcement, listed apart from programme limits",
            public_note=r.get("_public_note"), source=r.get("source"), source_date=r.get("pub_date"), page=c["source_page"], source_link=c["source_url"])
    return out


def internal_scenario(commitments: list[dict]) -> tuple[int, dict]:
    """Announced amounts weighted by status. Internal only: it mixes unlike amounts and predicts nothing.

    See dashboard/METHODOLOGY_APPENDIX.md. It is never written to a file or shown on the page.
    """
    return round(sum(as_float(r["reported_value_aud"]) * legacy.STATUS_WEIGHT.get(r["commitment_status"], 0)
                     for r in commitments if r["additive"] == "yes")), dict(legacy.STATUS_WEIGHT)


# -------------------------------------------------------------- performance

def performance_by(day: str) -> list[dict]:
    """Operator disclosures published by `day`. An undated page counts from the day it was read."""
    rows = read_csv(DATA / "curation" / "facility-performance.csv")
    return [r for r in rows if (r["source_date"] or r["retrieved"]) <= day and r["period_end"] <= day]


def latest_disclosure(rows: list[dict], project_id: str, measure: str) -> dict | None:
    """The most recent reporting period wins. Reading an older report again never displaces a newer one."""
    found = [r for r in rows if r["project_id"] == project_id and r["measure"] == measure]
    return max(found, key=lambda r: (r["period_end"], r["full_period"] == "yes", r["source_date"]), default=None)


def coverage_for(day: str) -> dict:
    """The saved assessment when it is for this edition, else one worked out from the audit files."""
    path = DATA / "coverage" / "latest.json"
    saved = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if saved.get("as_of") == day:
        return saved
    return coverage_report.build(date.fromisoformat(day), COVERAGE_WINDOW, ROOT / "audit")


# -------------------------------------------------------------------- model

def compute(day: str) -> dict:
    fx, fx_asof = legacy.load_fx(day)
    fresh, radar, stats = legacy.load_records(fx, day)
    crosswalk = {r["event_id"]: r for r in read_csv(DATA / "entities" / "event-crosswalk.csv")}
    legacy.attach_places(fresh, crosswalk)
    capacities = read_csv(DATA / "entities" / "capacities.csv")
    projects = {r["project_id"]: r for r in read_csv(DATA / "entities" / "projects.csv")}
    programmes = [p for p in _curation.load_funding_programmes()["programmes"] if _funding.dated_by(p, day, "announced", "source_date")]
    kept = {p["programme_id"] for p in programmes}
    programmes = [p for p in programmes if not p["parent_id"] or p["parent_id"] in kept]
    kept = {p["programme_id"] for p in programmes}
    decisions = [d for d in _curation.load_funding_decisions() if d["programme_id"] in kept and _funding.dated_by(d, day, "asof", "source_date")]
    _funding.validate_decisions(decisions, programmes)
    reconciled = _funding.reconcile(programmes, fx)

    commitments = []
    for record in fresh:
        amount = record.get("amount_aud")
        if amount is None and not record.get("_amount_aud_excluded"):
            continue
        link = crosswalk.get(record.get("id"), {})
        category = _funding.funding_category(record)
        commitments.append({
            "commitment_id": record.get("id", ""), "project_id": link.get("project_id", ""),
            "headline": record.get("headline", ""), "primary_geography": link.get("primary_geography", ""),
            "region": region_for(link.get("primary_geography", ""), link.get("geography_scope", "")), "category": category,
            "funder_type": record.get("_funder_type") or "unknown",
            "commitment_status": record.get("commitment_status") or "na",
            "reported_value_aud": "" if amount is None else round(amount),
            "duplicate_of": record.get("_dup_of", ""),
            "additive": "no" if record.get("_dup_of") or category in _funding.NOT_ADDED else "yes",
            "ccs_specific_share_known": "no — whole gas development plus CCUS" if record.get("id") == "2026-07-27#02" else "not applicable/unspecified",
            "source_url": record.get("url") or link.get("item_url") or link.get("report_url", ""),
            "source_page": link.get("report_page", ""),
        })
    evidence = reconciliation_rows(reconciled["rows"], decisions, commitments, {r["id"]: r for r in fresh}, fx, fx_asof)

    # One unique record is allocated to exactly one region.  Multi-country
    # display tags therefore cannot inflate either counts or money.
    regional = defaultdict(lambda: {"events": 0, "reported_value_aud": 0, "additive_commitments": 0})
    for record in fresh:
        link = crosswalk.get(record.get("id"), {})
        regional[region_for(link.get("primary_geography", ""), link.get("geography_scope", ""))]["events"] += 1
    for row in commitments:
        if row["additive"] == "yes" and row["reported_value_aud"] != "":
            regional[row["region"]]["reported_value_aud"] += as_float(row["reported_value_aud"])
            regional[row["region"]]["additive_commitments"] += 1
    regional_rows = [{"region": region, **values} for region, values in sorted(regional.items())]
    global_events = len(fresh)
    global_value = round(sum(r["reported_value_aud"] for r in regional_rows))
    if sum(r["events"] for r in regional_rows) != global_events:
        raise ValueError("regional event counts do not reconcile to global")
    if global_value != round(sum(as_float(r["reported_value_aud"]) for r in commitments if r["additive"] == "yes")):
        raise ValueError("regional funding does not reconcile to global")
    # Different kinds of money are never one total on the page: each region and
    # category is reported separately. The single sum above is an internal check.
    by_category = defaultdict(lambda: [0, 0])
    for row in commitments:
        if row["additive"] == "yes" and row["reported_value_aud"] != "":
            entry = by_category[(row["region"], row["category"])]
            entry[0] += 1
            entry[1] += round(as_float(row["reported_value_aud"]))
    category_rows = [{"region": region, "category": category, "records": n, "reported_value_aud": value}
                     for (region, category), (n, value) in sorted(by_category.items())]

    # A policy target is an ambition, not a project's capacity, so it has its own list.
    capacity_groups = defaultdict(list)
    policy_targets = []
    for row in capacities:
        if row["capacity_basis"] == "policy_target_capacity":
            policy_targets.append({
                "project_id": row["project_id"],
                "name": projects[row["project_id"]]["canonical_name"],
                "country": projects[row["project_id"]]["primary_country"],
                "target_mtpa": sum_known([row["nameplate_mtpa"]]),
            })
        else:
            capacity_groups[(row["capacity_basis"], row["lifecycle_stage"])].append(row)
    capacity_summary = [{
        "capacity_basis": basis, "lifecycle_stage": stage,
        "nameplate_mtpa": sum_known(r["nameplate_mtpa"] for r in group),
        "contributing_entries": sum(r["nameplate_mtpa"] != "" for r in group),
        "entries_without_capacity": sum(r["nameplate_mtpa"] == "" for r in group),
    } for (basis, stage), group in sorted(capacity_groups.items())]

    performance = performance_by(day)

    def australian(project_id: str) -> bool:
        """Performance is also kept for projects in other countries that are not in the selected register."""
        return projects.get(project_id, {}).get("primary_country") == "Australia"

    au_caps = [r for r in capacities if australian(r["project_id"])]
    australia = {
        "construction_or_fid_capacity_mtpa_by_basis": {
            basis: sum_known(r["nameplate_mtpa"] for r in au_caps
                             if r["capacity_basis"] == basis and r["lifecycle_stage"] in ("construction", "FID/financial close"))
            for basis in sorted({r["capacity_basis"] for r in au_caps})
        },
        "facility_performance": [
            {**r, "name": projects[r["project_id"]]["canonical_name"]} for r in performance
            if australian(r["project_id"])],
        "latest": {pid: {m: row for m in ("annual_injection", "available_for_injection", "cumulative_injection")
                         if (row := latest_disclosure(performance, pid, m))}
                   for pid in sorted({r["project_id"] for r in performance if australian(r["project_id"])})},
        "policy_support": "Safeguard Mechanism crediting and federal/state storage title, environment and sea-dumping frameworks",
        "emissions_scale_comparison": "omitted — no defensible like-for-like industrial-emissions denominator in the local baselines",
    }

    source_counts = Counter(
        crosswalk.get(r.get("id"), {}).get("source_type", "daily_news") for r in fresh
    )
    source_counts["external_iea_rows"] = len(read_csv(DATA / "baselines" / "iea" / "projects.csv"))
    source_counts["external_gccsi_construction_rows"] = len(read_csv(DATA / "baselines" / "gccsi" / "construction-projects.csv"))
    source_counts["external_london_storage_projects"] = len(read_csv(DATA / "baselines" / "london-register" / "projects.csv"))

    def metadata(*parts: str) -> dict:
        return json.loads(DATA.joinpath("baselines", *parts).read_text(encoding="utf-8"))

    london, register = metadata("london-register", "metadata.json"), DATA / "baselines" / "london-register"
    compared = storage_comparison.compare(read_csv(register / "annual-storage.csv"), read_csv(register / "projects.csv"), london["summary"], london["doi"], storage_comparison.reviewed(london["doi"], day))

    summary = {
        "as_of": day, "source_counts": dict(source_counts), "legacy_load_stats": stats,
        "funding": reconciled["summary"],
        "funding_event_unweighted_by_stage_aud": {
            status: round(sum(as_float(r["reported_value_aud"]) for r in commitments
                              if r["additive"] == "yes" and r["commitment_status"] == status))
            for status in sorted(POSITIVE_STATUSES)
        },
        "funding_event_by_region_and_category": category_rows,
        "capacity_by_basis_and_stage": capacity_summary,
        "policy_targets": policy_targets, "australia": australia,
        "reconciliation": {
            "global_events": global_events, "regional_events_sum": sum(r["events"] for r in regional_rows),
            "global_additive_reported_value_aud": global_value,
            "regional_additive_reported_value_aud": global_value,
            "multi_country_rule": "one reviewed location, or a group for several countries, worldwide items or locations under review; display tags are non-additive",
        },
        "coverage": coverage_for(day), "london": london,
        "storage_comparison": {k: v for k, v in compared.items() if k != "rows"},
        "iea": metadata("iea", "metadata.json"),
        "gccsi": metadata("gccsi", "metadata.json"), "baseline_comparison": metadata("comparison", "metadata.json"), "fx_asof": fx_asof,
    }
    return {"summary": summary, "commitments": commitments, "programmes": reconciled["rows"], "decisions": decisions,
            "reconciliation": evidence, "regional": regional_rows, "regional_money": category_rows,
            "fresh": fresh, "radar": radar, "crosswalk": crosswalk, "storage_comparison": compared}


def main() -> int:
    built = compute(_curation.as_of())
    write_csv(OUT / "funding-commitments.csv", built["commitments"], list(built["commitments"][0]))
    write_csv(OUT / "funding-reconciliation.csv", built["reconciliation"], RECONCILIATION_FIELDS)
    write_csv(OUT / "funding-programmes.csv", [
        {"programme_id": p["programme_id"], "parent_id": p["parent_id"] or "", "geography": p["country"], "region": region_for(p["country"]),
         "programme": p["programme"], "scope": p["scope"], "limit_group": p["limit_group"],
         "reported_total_aud": "" if p["amount_aud"] is None else p["amount_aud"],
         "ccs_amount_aud": "" if p["ccs_amount_aud"] is None else p["ccs_amount_aud"],
         "added_aud": "" if not p["counted"] else p["added_aud"], "reason": p["limit_reason"],
         "period_years": p.get("period_years") or "", "status": p["status"], "source": p["source"], "source_page": p.get("page") or ""}
        for p in built["programmes"]],
        ["programme_id", "parent_id", "geography", "region", "programme", "scope", "limit_group", "reported_total_aud", "ccs_amount_aud",
         "added_aud", "reason", "period_years", "status", "source", "source_page"])
    write_csv(OUT / "regional-funding-by-category.csv", built["regional_money"], ["region", "category", "records", "reported_value_aud"])
    write_csv(OUT / "regional-reconciliation.csv", built["regional"], ["region", "events", "reported_value_aud", "additive_commitments"])
    storage_comparison.write(built["storage_comparison"], OUT / "storage-comparison.csv")
    (OUT / "summary.json").write_text(json.dumps(built["summary"], indent=2) + "\n", encoding="utf-8")
    f = built["summary"]["funding"]
    print(f'Model for {built["summary"]["as_of"]}: {built["summary"]["reconciliation"]["global_events"]} records; regions reconcile; '
          f'{f["dedicated_limit_programmes"]} of {f["ccs_specific_programmes"]} CCS-specific programmes add to A${f["dedicated_limit_aud"] or 0:,.0f}')
    if "--internal-scenario" in sys.argv:
        value, weights = internal_scenario(built["commitments"])
        print(f"Internal only, not for publication: status-weighted sum A${value:,.0f} with weights {weights}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
