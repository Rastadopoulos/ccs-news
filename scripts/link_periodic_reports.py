#!/usr/bin/env python3
"""Trace each record from a periodic industry report to its page and original source.

Run by hand when a new report has been ingested. It needs the report PDF and PyMuPDF,
so it is not part of the weekly build. It reads the links printed in the report and
never makes one up: a record without a clear match is written with a blank page or link.

    python3 scripts/link_periodic_reports.py --reports-dir ../03-GCCSI-publications

Writes dashboard/data/curation/periodic-record-links.csv. Rows whose `review` is
"reviewed" were settled by a person and are kept as they are.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CURATION = ROOT / "dashboard" / "data" / "curation"
QUARTERLY = ROOT / "dashboard" / "data" / "quarterly"
FIELDS = ["event_id", "report_id", "page", "section", "primary_url", "match_score", "review", "note"]
STOP = set("the and for with from that this will into its has have was were are been their which project carbon capture "
           "storage ccs ccus announced said more than also".split())


def words(text: str) -> set[str]:
    text = text.replace("CO₂", "co2").lower()
    return {w for w in re.findall(r"[a-z0-9][a-z0-9.\-]{2,}", text) if w not in STOP}


def items(pdf: Path) -> list[dict]:
    """Every linked item in the report: page, page heading, the text above the link, and the link."""
    import fitz
    found = []
    for page in fitz.open(pdf):
        blocks = [b for b in page.get_text("blocks") if b[6] == 0 and b[4].strip()]
        blocks.sort(key=lambda b: (round(b[1]), b[0]))
        heading = " ".join(blocks[0][4].split()) if blocks else ""
        lines = [(l["bbox"], "".join(s["text"] for s in l["spans"]))
                 for b in page.get_text("dict")["blocks"] if b.get("type") == 0 for l in b["lines"]]
        links = {}
        for link in page.get_links():
            if (link.get("uri") or "").startswith("http"):
                links.setdefault(link["uri"], []).append(link["from"])
        # Most reports print "(more)" after an item. The item is then the text between the
        # previous link in the same column and this one. Some link the sentence itself.
        placed = []
        for uri, rects in links.items():
            label = " ".join(page.get_textbox(r).strip() for r in rects)
            low = max(rects, key=lambda r: r.y1)
            hit = [b for b, _ in lines if b[1] <= (low.y0 + low.y1) / 2 <= b[3] and b[0] <= low.x0 + 3 and b[2] >= low.x0]
            column = min((b[0] for b in hit), default=low.x0)
            placed.append((uri, label, column, min(r.y0 for r in rects), low.y1))
        for uri, label, column, top, bottom in placed:
            same = [p for p in placed if abs(p[2] - column) < 90 and p[4] < bottom - 2]
            start = max((p[4] for p in same), default=bottom - 170)
            above = [t for b, t in lines if start - 1 < (b[1] + b[3]) / 2 <= bottom + 1 and abs(b[0] - column) < 90]
            text = " ".join(above) if len(words(label)) < 4 else label + " " + " ".join(above)
            found.append({"page": page.number + 1, "section": heading, "url": uri, "text": text})
        found.append({"page": page.number + 1, "section": heading, "url": "", "text": page.get_text()})
    return found


def match(record: dict, candidates: list[dict]) -> dict:
    title, body = words(record.get("headline") or ""), words((record.get("headline") or "") + " " + (record.get("summary") or ""))

    def score(text: str) -> float:
        seen = words(text)
        return (len(title & seen) / max(1, len(title)) + len(body & seen) / max(1, len(body))) / 2

    pages = sorted(((score(c["text"]), c) for c in candidates if not c["url"]), key=lambda p: -p[0])
    best_page = pages[0]
    linked = sorted(((score(c["text"]), c) for c in candidates if c["url"] and c["page"] == best_page[1]["page"]),
                    key=lambda p: -p[0])
    clear = best_page[0] >= 0.55 and (len(pages) < 2 or best_page[0] - pages[1][0] >= 0.05)
    out = {"page": best_page[1]["page"] if clear else "", "section": best_page[1]["section"] if clear else "",
           "primary_url": "", "match_score": f"{best_page[0]:.2f}", "note": "" if clear else "page not matched with confidence"}
    if clear and linked:
        # The nearest link below the item's text: compare with the next best different link.
        top = linked[0]
        rivals = [s for s, c in linked[1:] if c["url"] != top[1]["url"]]
        if top[0] >= 0.5 and (not rivals or top[0] - rivals[0] >= 0.12):
            out["primary_url"] = top[1]["url"]
        else:
            out["note"] = "several links on the page; item link not matched with confidence"
    elif clear:
        out["note"] = "the report prints no link for this item"
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reports-dir", type=Path, required=True)
    args = parser.parse_args()
    with (CURATION / "periodic-reports.csv").open(newline="", encoding="utf-8-sig") as handle:
        reports = list(csv.DictReader(handle))
    path = CURATION / "periodic-record-links.csv"
    kept = {}
    if path.exists():
        with path.open(newline="", encoding="utf-8-sig") as handle:
            kept = {r["event_id"]: r for r in csv.DictReader(handle) if r["review"] == "reviewed"}
    out = []
    for report in reports:
        records = [json.loads(line) for line in (QUARTERLY / report["records_file"]).read_text(encoding="utf-8").splitlines() if line.strip()]
        found = items(args.reports_dir / report["source_file"])
        for record in records:
            row = kept.get(record["id"]) or {"event_id": record["id"], "report_id": report["report_id"], **match(record, found), "review": "matched"}
            out.append(row)
        rows = [r for r in out if r["report_id"] == report["report_id"]]
        print(f'{report["report_id"]}: {len(rows)} records, {sum(bool(r["page"]) for r in rows)} with a page, '
              f'{sum(bool(r["primary_url"]) for r in rows)} with an original link')
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
