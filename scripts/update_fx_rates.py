#!/usr/bin/env python3
"""Refresh dashboard/data/fx_rates.json with the latest official exchange rates.

The Reserve Bank of Australia is used for every currency it publishes. The Nordic currencies and the Brazilian real come
from the European Central Bank's euro rates, crossed through its own Australian dollar rate. The UAE dirham and Saudi
riyal have fixed official rates against the US dollar.

A workflow runs this each Friday, before the Saturday edition (.github/workflows/exchange-rates.yml). The dashboard build itself never
goes online. Every set of rates is kept, so rebuilding an earlier edition gives the amounts that edition showed.
"""

from __future__ import annotations

import csv
import io
import json
import re
import urllib.request
from datetime import date, datetime
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "dashboard" / "data" / "fx_rates.json"
RBA_URL = "https://www.rba.gov.au/statistics/tables/csv/f11.1-data.csv"
ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
RBA = ("USD", "EUR", "GBP", "CAD", "JPY", "CNY", "SGD", "INR")
ECB = ("NOK", "SEK", "DKK", "BRL", "CHF")
PEGS = {"AED": 3.6725, "SAR": 3.75}  # units per US dollar
LARGEST_CHANGE = 0.30  # a bigger move is more likely a reading error than a market one


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "CCS-Intelligence-Monitor/1.0"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read().decode("utf-8-sig")


def read_rba(text: str) -> tuple[str, dict[str, float]]:
    """The newest day with a rate for every currency we use, in foreign units per Australian dollar."""
    rows = list(csv.reader(io.StringIO(text)))
    units = next(r for r in rows if r and r[0] == "Units")
    for row in reversed(rows):
        if row and re.fullmatch(r"\d\d-[A-Z][a-z]{2}-\d{4}", row[0]):
            found = dict(zip(units, row))
            if all(found.get(c) for c in RBA):
                return datetime.strptime(row[0], "%d-%b-%Y").date().isoformat(), {c: float(found[c]) for c in RBA}
    raise ValueError("no complete day in the Reserve Bank's table")


def read_ecb(text: str) -> tuple[str, dict[str, float]]:
    """Foreign units per euro."""
    day = re.search(r"time=['\"](\d{4}-\d\d-\d\d)", text)
    found = {c: float(v) for c, v in re.findall(r"currency=['\"]([A-Z]{3})['\"] rate=['\"]([\d.]+)", text)}
    if not day or not {"AUD", *ECB} <= set(found):
        raise ValueError("the European Central Bank's table changed")
    return day.group(1), found


def build(rba_text: str, ecb_text: str, history: list[dict]) -> dict:
    """One dated set of rates in Australian dollars per unit, checked against the last set on file."""
    day, rba = read_rba(rba_text)
    ecb_day, ecb = read_ecb(ecb_text)
    if abs((date.fromisoformat(day) - date.fromisoformat(ecb_day)).days) > 5:
        raise ValueError(f"the two banks' rates are too far apart: {day} and {ecb_day}")
    rates = {"AUD": 1.0, **{c: 1 / rba[c] for c in RBA}, **{c: ecb["AUD"] / ecb[c] for c in ECB},
             **{c: 1 / rba["USD"] / per for c, per in PEGS.items()}}
    previous = history[-1]["rates"]
    moved = {c: (previous[c], r) for c, r in rates.items() if c in previous and abs(r / previous[c] - 1) > LARGEST_CHANGE}
    if moved or set(previous) - set(rates):
        raise ValueError(f"check these before saving: changed {moved}, dropped {set(previous) - set(rates)}")
    return {"as_of": day, "ecb_date": ecb_day, "rates": {c: float(f"{r:.6g}") for c, r in rates.items()}}


def add(history: list[dict], new: dict) -> list[dict]:
    """The history with the new set last. A day already on file is left as it was."""
    return history if new["as_of"] <= history[-1]["as_of"] else history + [new]


def save(history: list[dict]) -> None:
    head = {
        "_comment": "Australian dollars per unit of each currency, oldest set first. Written by scripts/update_fx_rates.py; do not edit by hand. "
                    "An edition applies the newest set dated on or before it to every amount.",
        "sources": {"Reserve Bank of Australia": {"url": RBA_URL, "currencies": list(RBA)},
                    "European Central Bank": {"url": ECB_URL, "currencies": list(ECB)},
                    "Official US dollar pegs": {"currencies": list(PEGS)}},
    }
    lines = ",\n".join("    " + json.dumps(h) for h in history)
    OUT.write_text(json.dumps(head, indent=2)[:-2] + ',\n  "history": [\n' + lines + "\n  ]\n}\n", encoding="utf-8")


def main() -> None:
    history = json.loads(OUT.read_text(encoding="utf-8"))["history"]
    updated = add(history, build(fetch(RBA_URL), fetch(ECB_URL), history))
    if updated is history:
        print(f"Exchange rates are current: {history[-1]['as_of']}")
        return
    save(updated)
    old, new = history[-1], updated[-1]
    print(f"Exchange rates: {old['as_of']} -> {new['as_of']}")
    for c, r in new["rates"].items():
        print(f"  {c} {old['rates'].get(c, 'none')} -> {r}")


if __name__ == "__main__":
    main()
