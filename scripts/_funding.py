"""How government support for CCS is classified, added up and explained.

One set of rules for the model, the page, the map and the downloadable table:

- A programme limit is added to the dedicated subtotal only when it is published, its CCS
  share is published and it is not already inside another programme.
- An estimate, a proposal, an uncapped credit or a programme open to other uses is shown and
  never added to that subtotal.
- Limits, awards and payments are separate. No total is made of awards at different stages.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

# What each programme's limit can be used for. `adds` marks a group whose rows may be summed.
LIMIT_GROUP = {
    "dedicated": ("Dedicated to CCS", True),
    "whole-programme": ("Also covers other technologies", True),
    "within-parent": ("Included in another programme", False),
    "estimate": ("Estimate or indicative amount", False),
    "not-approved": ("Proposed, not approved", False),
    "no-limit": ("No overall limit", False),
}
AMOUNT_BASIS = {"published limit", "budget estimate", "indicative estimate", "proposed", "no published limit"}

# In rising order of certainty. The map shows the highest stage documented for a country.
DECISION_STAGE = {
    "allocated": "Allocated or reserved",
    "selected or negotiating": "Selected or in negotiation",
    "awarded": "Awarded",
    "contracted": "Contract signed",
    "paid": "Payments documented",
}

CCS_SCOPES = {"dedicated", "mixed", "proposed"}


def dated_by(row: dict, day: str, *fields: str) -> bool:
    """False when the evidence for a curated row did not exist yet on `day`.

    A month or a year is compared at its own precision. An undated row is kept.
    """
    found = [str(row.get(f)) for f in fields if row.get(f)]
    return all(value <= day[:len(value)] for value in found)


def validate_programmes(rows: list[dict]) -> None:
    """Reject anything that would let the same money be added twice."""
    ids = [r["programme_id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("a programme_id is used twice in funding-programmes.csv")
    by_id = {r["programme_id"]: r for r in rows}
    for r in rows:
        where, group = r["programme_id"], r["limit_group"]
        if group not in LIMIT_GROUP:
            raise ValueError(f"{where}: unknown limit_group {group!r}")
        if r["amount_basis"] not in AMOUNT_BASIS:
            raise ValueError(f"{where}: unknown amount_basis {r['amount_basis']!r}")
        if not r.get("limit_reason"):
            raise ValueError(f"{where}: no reason for its treatment")
        if bool(r.get("parent_id")) != (group == "within-parent"):
            raise ValueError(f"{where}: a programme inside another needs a parent_id and the group 'within-parent'")
        if group == "dedicated" and (r["amount_basis"] != "published limit" or r.get("ccs_amount") is None):
            raise ValueError(f"{where}: only a published limit with a published CCS amount can be added")
        if group == "whole-programme" and (r["amount_basis"] != "published limit" or r.get("ccs_amount") is not None):
            raise ValueError(f"{where}: a whole-programme amount needs a published limit and no published CCS share")
        if group == "no-limit" and r.get("amount") is not None:
            raise ValueError(f"{where}: an uncapped measure cannot carry an amount")
        if r.get("ccs_amount") is not None and r["ccs_amount"] > r["amount"]:
            raise ValueError(f"{where}: the CCS amount exceeds the programme")
        seen, at = {where}, r
        while at.get("parent_id"):
            if at["parent_id"] not in by_id:
                raise ValueError(f"{where}: unknown parent {at['parent_id']!r}")
            at = by_id[at["parent_id"]]
            if at["programme_id"] in seen:
                raise ValueError(f"{where}: programmes contain each other")
            seen.add(at["programme_id"])
    # A renamed programme entered as a new row would be counted twice.
    counted = [(r["country"], r["currency"], r["ccs_amount"]) for r in rows if LIMIT_GROUP[r["limit_group"]][1] and r.get("ccs_amount") is not None]
    if len(counted) != len(set(counted)):
        raise ValueError("two counted programmes have the same country and amount: is one a renamed copy of the other?")
    for r in rows:
        inside = sum(c["amount"] or 0 for c in rows if c.get("parent_id") == r["programme_id"])
        if inside and r.get("amount") is not None and inside > r["amount"]:
            raise ValueError(f"{r['programme_id']}: its parts exceed the whole")


def validate_decisions(rows: list[dict], programmes: list[dict]) -> None:
    ids = [r["decision_id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("a decision_id is used twice in funding-decisions.csv")
    known = {p["programme_id"] for p in programmes}
    for r in rows:
        if r["stage"] not in DECISION_STAGE:
            raise ValueError(f"{r['decision_id']}: unknown stage {r['stage']!r}")
        if r["programme_id"] not in known or (r.get("included_in") and r["included_in"] not in ids):
            raise ValueError(f"{r['decision_id']}: points to an unknown programme or decision")
        if (r["stage"] == "paid") != (r["amount_type"] == "payment"):
            raise ValueError(f"{r['decision_id']}: a ceiling, award or contract is not a payment")


def period_of(row: dict) -> str:
    start, end, years = row.get("period_start"), row.get("period_end"), row.get("period_years")
    if start and end:
        return f"{start}–{end}"
    if years:
        return f"{years} years" + (f" from {start}" if start else "")
    return f"From {start}" if start else (f"To {end}" if end else "")


FX_FILE = Path(__file__).resolve().parent.parent / "dashboard" / "data" / "fx_rates.json"


def rates_for(day: str) -> tuple[dict, str]:
    """The newest exchange rates dated on or before `day`, so that rebuilding an edition gives the same amounts.
    An edition older than every set on file uses the oldest set."""
    history = json.loads(FX_FILE.read_text(encoding="utf-8"))["history"]
    used = max((h for h in history if h["as_of"] <= day), key=lambda h: h["as_of"], default=history[0])
    return used["rates"], used["as_of"]


def to_aud(amount: object, currency: str | None, fx: dict) -> int | None:
    """None when there is no amount or no reference rate. Never zero by default."""
    if amount is None or currency not in fx:
        return None
    return round(amount * fx[currency])


def reconcile(programmes: list[dict], fx: dict) -> dict:
    """Every programme with its converted amounts, and the subtotals built only from those rows."""
    validate_programmes(programmes)
    names = {p["programme_id"]: p["programme"] for p in programmes}
    rows = []
    for p in programmes:
        label, adds = LIMIT_GROUP[p["limit_group"]]
        whole, share = (to_aud(p.get(k), p.get("currency"), fx) for k in ("amount", "ccs_amount"))
        rows.append({**p, "parent_name": names.get(p.get("parent_id"), ""), "amount_aud": whole, "ccs_amount_aud": share,
                     "limit_label": label, "counted": p["limit_group"] == "dedicated",
                     "added_aud": (share if p["limit_group"] == "dedicated" else whole) if adds else None})

    def subtotal(group: str) -> int | None:
        found = [r["added_aud"] for r in rows if r["limit_group"] == group and r["added_aud"] is not None]
        return sum(found) if found else None

    tracked = [r for r in rows if r["scope"] == "ccs-specific"]
    return {"rows": rows, "summary": {
        "programmes_tracked": len(rows),
        "programmes_by_scope": dict(Counter(r["scope"] for r in rows)),
        "programmes_by_limit_group": dict(Counter(r["limit_group"] for r in rows)),
        "ccs_specific_programmes": len(tracked),
        "dedicated_limit_programmes": sum(r["counted"] for r in rows),
        "dedicated_limit_aud": subtotal("dedicated"),
        "whole_programme_limit_programmes": sum(r["limit_group"] == "whole-programme" for r in rows),
        "whole_programme_limit_aud": subtotal("whole-programme"),
        "eu_bloc_included": any(r["country"] == "European Union" for r in rows),
    }}


def funding_category(record: dict) -> str:
    """The one classification of an announced amount, used by the page, the regional table and the map."""
    basis = record.get("_basis") or "unclassified"
    funder = record.get("_funder_type") or "unknown"
    status = record.get("commitment_status") or "na"
    if basis in ("not-ccs-funding", "market-aggregate", "supplier-contract"):
        return {"not-ccs-funding": "not_ccs_funding", "market-aggregate": "market_aggregate_not_commitment",
                "supplier-contract": "supplier_contract"}[basis]
    if status == "cancelled" or basis == "cancelled":
        return "cancelled_project_capex" if funder == "private" else "withdrawn_or_redirected_public_funding"
    if basis == "government-funding":
        return {"dedicated": "ccs_public_funding_event", "mixed": "mixed_public_funding",
                "proposed": "proposed_public_funding"}.get(record.get("_ccs_scope"), "unclassified")
    return {"private-investment": "private_investment", "project-capex": "project_capex"}.get(basis, "unclassified")


NOT_ADDED = {"supplier_contract", "market_aggregate_not_commitment", "not_ccs_funding", "unclassified"}
