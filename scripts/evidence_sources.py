#!/usr/bin/env python3
"""Who published a document, and how CO2CRC came to know of it.

Four things are kept apart, each with its own identifier.

1. The original document: publisher, authors, title, type, dates and address. (`doc_id`)
2. The publication that led to it, with its edition, page and section. (`report_id`)
3. The claim, and the document that supports it. (dashboard_library.Library.claims)
4. The monitoring record, which is never changed here. (`event_id`)

A detail comes from the first of these that has it: a reviewed row in curation/evidence-originals.csv, the page itself
as read by refresh_evidence_metadata.py, the monitoring record. The last can only supply a publisher and a date. Its
headline is CO2CRC's own wording, or that of the periodic report, so it is never shown as the title of the document.

Each document has one of four levels.

    original    the original was read and compared with the claim
    metadata    publisher and title were read from the original. Nobody checked the claim against it
    secondary   the original could not be read. The periodic report is cited instead, and the address is marked as unread
    recorded    the address, publisher and date are those in the monitoring record. The page was not read
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from dashboard_editorial import read_csv

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dashboard" / "data"
ORIGINALS = DATA / "curation" / "evidence-originals.csv"
PAGES = DATA / "evidence" / "page-metadata.csv"

STATUS = {
    "original": "Original read and compared with the claim by CO2CRC",
    "metadata": "Publisher and title checked on the original page. The content was not independently verified",
    "secondary": "Original not read. Cited from the report that mentions it",
    "recorded": "Recorded by CO2CRC. The page was not read again, and the content was not independently verified",
}
# Pages that are kept up to date or were never given a date. For these, no date is a fact about the document.
STANDING = {"Dataset", "Official register", "Award record", "Project sheet", "Government web page", "Operator web page", "Specialist web page", "Legislation", "Publisher index"}
# A name on a page that belongs to an organisation, a desk or a system, and not to a person.
NOT_A_PERSON = re.compile(r"staff|team|wire|office|agency|department|directorate|universit|institute|group|\binc\b|desk|news|research|press|media|\.com|\.asia|@|government|bank|minist|translation|special to|carbon|energy|"
                          r"cement|commodity|mackenzie|exergi|engineer|chartered|^the |outreach|capital|association|council|investegate|portnews|petromindo", re.I)


def host(url: str) -> str:
    name = urlsplit(url or "").netloc.lower()
    return name[4:] if name.startswith("www.") else name


def key(url: str) -> str:
    return (url or "").split("#")[0].rstrip("/")


def person(name: str, publisher: str = "") -> bool:
    """True for a name that reads as a person's. Anything doubtful is left out, because a wrong author is worse than none."""
    name = name.strip()
    if not name or NOT_A_PERSON.search(name) or name.casefold() in publisher.casefold():
        return False
    return bool(re.fullmatch(r"[\u4e00-\u9fff]{2,4}", name)) or (2 <= len(name.split()) <= 4 and all(w[:1].isupper() or len(w) < 4 for w in name.split()))


def section_name(text: str) -> str:
    """PROJECTS – AMERICAS becomes Projects – Americas. Short forms such as UK and EU stay as they are."""
    return " ".join(w if len(w) < 4 and w not in ("AND", "OF") else w.lower() if w in ("AND", "OF") else w[:1] + w[1:].lower() for w in (text or "").split())


def load(build_date: str) -> "Sources":
    pages = {key(r["url"]): r for r in read_csv(PAGES)} if PAGES.exists() else {}
    return Sources([r for r in read_csv(ORIGINALS) if r["reviewed"] <= build_date], pages, build_date)


class Sources:
    """The details of one document, each with the place it came from."""

    def __init__(self, reviewed: list[dict], pages: dict[str, dict], build_date: str) -> None:
        self.reviewed, self.pages, self.build_date = {}, pages, build_date
        for r in reviewed:
            if key(r["url"]) in self.reviewed:
                raise ValueError(f"two reviewed rows for the address {r['url']}")
            self.reviewed[key(r["url"])] = r

    def discovery(self, link: dict, report: dict | None) -> dict | None:
        """The periodic report that led to a document, with the page and section of the entry."""
        if not report:
            return None
        return {"report_id": report["report_id"], "publisher": report["publisher"], "title": report["title"], "page": link.get("report_page") or link.get("page") or "", "section": section_name(link.get("report_section") or link.get("section") or ""),
                "url": report["index_url"], "original_url": link.get("item_url") or "", "relationship": "The report prints the address beside its entry"}

    def details(self, record: dict, url: str, kind: str, report: dict | None) -> dict:
        """Everything known about the document at `url`, for a new entry in the library."""
        row, page = self.reviewed.get(key(url), {}), self.pages.get(key(url), {})
        read = page.get("last_outcome") == "read" and bool(page.get("title")) and row.get("level") not in ("recorded", "secondary")
        level = row.get("level") or ("metadata" if read else "secondary" if report else "recorded")
        out = {"level": level, "status": STATUS[level], "type": row.get("type") or kind, "publisher": "", "publisher_from": "", "authors": [], "title": "", "title_from": "", "title_translation": row.get("title_translation", ""),
               "language": row.get("language", ""), "published": "", "published_from": "", "revised": row.get("revised", ""), "period": row.get("reference_period", ""), "accessed": "", "verified": "", "original_url": "",
               "also": [x for x in row.get("also_reported_by", "").split("|") if x], "note": row.get("note", ""), "reason": row.get("secondary_reason", ""), "next": row.get("next_action", ""), "conflict": ""}
        if level == "secondary":
            # The report's name is never put beside an address that nobody could open.
            out.update(original_url=url, reason=out["reason"] or self.failure(page), next=out["next"] or "Open the address by hand and record publisher, title and date")
            return out
        out["publisher"] = row.get("publisher") or ("" if report else record.get("source") or "")
        out["publisher_from"] = "reviewed" if row.get("publisher") else "monitoring record" if out["publisher"] else ""
        if level == "recorded":
            out.update(published=record.get("pub_date") or "", published_from="monitoring record" if record.get("pub_date") else "", reason=out["reason"] or self.failure(page),
                       next=out["next"] or "Open the address by hand and record its title")
            return out
        # Reviewed rows for the periodic reports are complete, so a blank title or date in one is a finding.
        settled = bool(row.get("level"))
        out["title"] = row.get("title", "") if settled else row.get("title") or page.get("title", "")
        out["title_from"] = (row.get("title_from") or "reviewed") if row.get("title") else page.get("title_from", "") if out["title"] else ""
        names = row.get("authors", "").split("|") if settled else [a.strip() for part in page.get("authors", "").split("|") for a in re.split(r", (?:and )?| and ", part)]
        out["authors"] = [a for a in names if a and (settled or person(a, out["publisher"] + " " + page.get("site_name", "")))]
        shown = (page.get("published") or "")[:10]
        if settled:
            out.update(published=row["published"], published_from=row["published_from"])
        elif record.get("pub_date"):
            # The day was settled when the record was loaded. See _curation.reconciled_date.
            note = record.get("_date_note") or {}
            out.update(published=record["pub_date"], published_from="reviewed" if record.get("_fixed") else note.get("from") or "monitoring record", revised=out["revised"] or record.get("_revised", ""))
            if note and note["from"] == "monitoring record" and len(note["page"]) == 10:
                out["conflict"] = f"The record says {note['recorded']} and the page says {note['page']}. {note['why']}"
        elif shown:
            out.update(published=shown, published_from="publisher metadata")
        out["language"] = out["language"] or LANGUAGE.get((page.get("language") or "")[:2].lower(), "")
        if (page.get("retrieved") or "9") <= self.build_date:
            out["accessed"] = page["retrieved"]
        if row.get("level"):
            out["verified"] = row["reviewed"]
            out["accessed"] = out["accessed"] or row["reviewed"]
        return out

    @staticmethod
    def failure(page: dict) -> str:
        outcome = page.get("last_outcome", "")
        for start, text in (("refused", "The site refused an automated request"), ("not permitted", "The site does not permit automated reading"), ("not the document", "The address did not open the document"),
                            ("failed", "The page could not be opened"), ("not a web page", "The document is a file that was not read")):
            if outcome.startswith(start):
                return text
        return "The page was not read"


LANGUAGE = {"en": "English", "nl": "Dutch", "no": "Norwegian", "nb": "Norwegian", "fr": "French", "es": "Spanish", "pt": "Portuguese", "de": "German", "sv": "Swedish", "da": "Danish", "cs": "Czech", "zh": "Chinese",
            "ja": "Japanese", "th": "Thai", "id": "Indonesian", "it": "Italian", "ko": "Korean", "vi": "Vietnamese"}


def apart(a: str, b: str) -> int | None:
    """Days between two dates, 0 when either is missing or less exact, None when one cannot be read."""
    if len(a or "") != 10 or len(b or "") != 10:
        return 0
    try:
        return abs((date.fromisoformat(a) - date.fromisoformat(b)).days)
    except ValueError:
        return None
