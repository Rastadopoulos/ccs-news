#!/usr/bin/env python3
"""The common evidence index: every document behind a figure, table, profile or statement on the page.

A document is one publication or one edition of it. Pages of the same PDF are places in one document, and two
editions are two documents. The index is built from the reviewed tables and the archive, then checked against the
links that were actually rendered, so a link cannot reach the page without a document behind it.

Titles, dates and editions come from curation/evidence-documents.csv or from the source record. Nothing is guessed:
a detail that is not known stays blank and is listed for the maintainer in dashboard/data/model/evidence-report.json.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter, defaultdict
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

import dashboard_editorial as ed
from dashboard_editorial import esc, long_date, plural, read_csv

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "dashboard" / "data" / "curation" / "evidence-documents.csv"

SECTION = {"lead": "Overview", "week": "This week in CCS", "picture": "The bigger picture", "freshness": "Section 1", "changed": "Section 2", "deployment": "Section 3", "australia": "Section 4",
           "funding": "Section 5", "map": "Section 6", "policy": "Section 7", "technology": "Section 8", "social": "Section 9", "methodology": "Section 11"}

# Reader-facing groups for the evidence type filter. Every document type belongs to exactly one.
GROUP = {
    "Report": "Reports and technical papers", "Technical report": "Reports and technical papers", "Conference paper": "Reports and technical papers",
    "Journal article": "Research papers", "Dataset": "Datasets and registers", "Official register": "Datasets and registers", "Award record": "Datasets and registers",
    "Operator report": "Operator and company sources", "Operator web page": "Operator and company sources", "Company release": "Operator and company sources",
    "Government report": "Government and regulator sources", "Government web page": "Government and regulator sources", "Government announcement": "Government and regulator sources",
    "Legislation": "Government and regulator sources", "Project sheet": "Government and regulator sources", "Official publication": "Government and regulator sources",
    "University release": "Reports and technical papers", "Research organisation release": "Reports and technical papers",
    "Specialist web page": "News and industry sources", "News article": "News and industry sources", "Publisher index": "News and industry sources",
    "News or industry report": "News and industry sources", "Media report or commentary": "News and industry sources",
    "Company or organisation release": "Operator and company sources", "Periodic industry report": "Reports and technical papers", "Quarterly industry report": "Reports and technical papers",
}


class Ref(str):
    """The name of a source as shown, which also remembers the place in the document."""

    locator = ""

    @classmethod
    def of(cls, name: str, locator: str = "") -> "Ref":
        out = cls(name)
        out.locator = locator or ""
        return out


# ------------------------------------------------------------------ identity

def doi_of(text: str) -> str:
    """The DOI in an address, in lower case. DOIs are not case sensitive."""
    found = re.search(r"10\.\d{4,9}/[^\s?#\"<>]+", unquote(text or ""))
    return found.group(0).rstrip(".,;)").lower() if found and ("doi.org" in text or not text.startswith("http")) else ""


def address(url: str) -> str:
    """An address without the page fragment and without differences that do not change the document."""
    p = urlsplit((url or "").strip())
    host = p.netloc.lower()
    host = host[4:] if host.startswith("www.") else host
    query = "&".join(q for q in p.query.split("&") if q and not q.lower().startswith(("utm_", "fbclid", "gclid")))
    return host + p.path.rstrip("/") + (f"?{query}" if query else "")


def safe_link(url: str) -> bool:
    p = urlsplit(url or "")
    return p.scheme in ("http", "https") and "." in p.netloc and not re.search(r"[\s\"<>]", url)


def identity(url: str) -> str:
    doi = doi_of(url)
    return f"doi:{doi}" if doi else address(url)


def viewer_page(url: str) -> str:
    found = re.search(r"#page=(\d+)", url or "")
    return found.group(1) if found else ""


def folded(text: str) -> str:
    """Text as the search compares it. The page script applies the same steps to what a reader types."""
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text or "") if not unicodedata.combining(ch)).lower()
    return re.sub(r"[^\w./]+", " ", text).strip()


# -------------------------------------------------------------------- claims

# dataset: (rows on the context, section, function that names the claim, place, project column, country column)
def tables(c) -> list[tuple]:
    name_of = {p["project_id"]: p["canonical_name"] for p in c.projects.values()}
    names = lambda r: name_of.get(r.get("project_id", ""), r.get("name", ""))  # noqa: E731
    measure = {"annual_injection": "Annual injection", "available_for_injection": "CO₂ available for injection", "cumulative_injection": "Cumulative injection",
               "annual_capture": "Annual capture", "cumulative_capture": "Cumulative capture"}
    home = {p["project_id"]: p["primary_country"] for p in c.projects.values()}
    country = lambda r: r.get("country") or home.get(r.get("project_id", ""), "")  # noqa: E731
    au = {r["project_id"] for r in c.au_projects if r["group"] == "operating"}
    at = lambda r: ("australia", f'site-{r["project_id"]}') if r.get("project_id") in au else ("deployment", "performance")  # noqa: E731
    fixed = lambda section, anchor="": (lambda r: (section, anchor or section))  # noqa: E731
    return [
        (c.operator, at, lambda r: f'{names(r)}: {(lambda m: m if m.startswith("CO₂") else m[:1].lower() + m[1:])(measure.get(r["measure"], r["measure"]))}, {r["period_label"]}', names, country, ""),
        (c.au_projects, lambda r: ("australia", f'site-{r["project_id"]}' if r["project_id"] in au else "australia-proposed"), lambda r: f'{r["name"]}: status and operating constraint', names, lambda r: "Australia", ""),
        (c.au_policy, fixed("australia", "australia-policy"), lambda r: f'Australian policy: {r["topic"]}', None, lambda r: "Australia", ""),
        (c.projects_measured, fixed("deployment", "performance"), lambda r: f'{r["name"]}: injection rate', names, country, "injection_design"),
        (c.projects_measured, fixed("deployment", "performance"), lambda r: f'{r["name"]}: operating limits', names, country, "constraint"),
        (c.readiness, fixed("deployment", "storage-readiness"), lambda r: r["measure"], None, lambda r: "European Union", ""),
        (c.stores, fixed("deployment", "storage-projects"), lambda r: f'{r["name"]}: announced rate', names, country, "announced"),
        (c.stores, fixed("deployment", "storage-projects"), lambda r: f'{r["name"]}: permission', names, country, "permit"),
        (c.programmes, fixed("funding", "funding-programmes"), lambda r: f'{r["programme"]}: published limit', None, country, ""),
        (c.decisions, fixed("funding", "funding-decisions"), lambda r: r["description"], None, country, ""),
        (c.funding_notes, fixed("funding"), lambda r: f'{r["topic"]} funding: {r["item"]}', None, lambda r: "", ""),
        (c.prices, fixed("map"), lambda r: f'Carbon price: {r["measure"]}', None, country, ""),
        (c.milestones, fixed("policy"), lambda r: f'{r["instrument"]}, {r["date_label"]}', None, lambda r: r["jurisdiction"], ""),
        (c.papers, fixed("technology", "research-evidence"), lambda r: f'Research finding: {r["title"]}', None, lambda r: "", ""),
        (c.reviews, fixed("technology", "technical-reports"), lambda r: f'Technical report: {r["title"]}', None, lambda r: "", ""),
        (c.active_technology, fixed("technology"), lambda r: r["headline"], None, lambda r: "", ""),
        (c.active_technology, fixed("technology"), lambda r: r["headline"], None, lambda r: "", "also_source"),
        (c.active_briefs, lambda r: ("australia", "australia-news") if r["placement"] == "australia" else ("changed", "changed"), lambda r: r["headline"], None, lambda r: "", ""),
        (c.active_briefs, lambda r: ("australia", "australia-news") if r["placement"] == "australia" else ("changed", "changed"), lambda r: r["headline"], None, lambda r: "", "also_source"),
        (c.week_rows, fixed("week"), lambda r: r["headline"], None, lambda r: r["jurisdiction"], ""),
        (c.week_rows, fixed("week"), lambda r: r["headline"], None, lambda r: r["jurisdiction"], "also_source"),
        (c.capacity_sources, fixed("deployment", "watchlist"), lambda r: f'{names(r)}: design capacity', names, country, ""),
        (c.history, fixed("deployment", "history"), lambda r: f'{r["definition"].split(",")[0]}, {r["period"]}', None, lambda r: "", ""),
        (c.revisions, fixed("methodology", "revisions"), lambda r: f'Correction: {r["subject"]}', None, lambda r: "", ""),
    ]


def fields(row: dict, prefix: str) -> dict:
    """The source of a row, whichever of the reviewed tables it comes from."""
    if prefix in ("injection_design", "constraint", "announced", "permit"):
        return {"url": row.get(f"{prefix}_url", ""), "name": row.get(f"{prefix}_source", ""), "date": row.get(f"{prefix}_date", ""), "locator": ""}
    if prefix == "also_source":
        return {"url": row.get("also_source_url", ""), "name": row.get("also_source_name", ""), "date": row.get("also_source_date", ""), "locator": ""}
    page = f'p. {row["page"]}' if row.get("page") else ""
    return {"url": row.get("source_url", ""), "name": row.get("source_name") or row.get("source") or "", "date": row.get("source_date", ""), "locator": row.get("locator") or page}


class Library:
    """Documents and the claims that rest on them."""

    def __init__(self, c) -> None:
        self.c, self.docs, self.by_key, self.claims, self.unresolved = c, {}, {}, [], []
        self.by_source, self._seen = {}, set()
        for row in read_csv(REGISTRY):
            if row["published"] and ed_after(row["published"], c.build_date):
                continue
            doc = self._new(row["doc_id"], type=row["type"], publisher=row["publisher"], title=row["title"], edition=row["edition"], doi=row["doi"], url=row["url"], published=row["published"],
                            period=row["reference_period"], container=row["container"], language=row["language"], rights=row["rights"], aliases=row["aliases"].split("|") if row["aliases"] else [],
                            status="Reviewed by CO2CRC", accessed=row["reviewed"], note=row["note"], registered=True)
            for url in row["match_urls"].split("|") + ([f'https://doi.org/{row["doi"]}'] if row["doi"] else []):
                key = identity(url)
                if key in self.by_key and self.by_key[key] is not doc:
                    raise ValueError(f"two documents claim the address {url}: {self.by_key[key]['id']} and {row['doc_id']}")
                self.by_key[key] = doc
        self._records()
        self._datasets()
        for rows, place, claim, project, country, prefix in tables(c):
            for r in rows:
                source = fields(r, prefix)
                if source["url"]:
                    section, anchor = place(r)
                    self.add(source["url"], section, anchor, claim(r), source["locator"], source["name"], source["date"], project(r) if project else "", country(r), r.get("retrieved") or r.get("reviewed") or "",
                             verification=r.get("verification", ""))

    def _new(self, id_: str, **values) -> dict:
        doc = {"id": id_, "type": "", "publisher": "", "title": "", "edition": "", "doi": "", "url": "", "published": "", "container": "", "period": "", "language": "", "rights": "", "aliases": [], "status": "",
               "accessed": "", "recorded": "", "note": "", "registered": False, "countries": [], "projects": [], "records": [], "corrections": [], "claims": []}
        doc.update(values)
        if id_ in self.docs:
            raise ValueError(f"two documents have the identity {id_}")
        self.docs[id_] = doc
        return doc

    def _records(self) -> None:
        """Articles in the archive. Several records of one article are one document, and no record is changed."""
        c = self.c
        for report in c.reports.values():
            if report["published"] and ed_after(report["published"], c.build_date):
                continue
            self._new(report["report_id"], type="Quarterly industry report", publisher=report["publisher"], title=report["title"], edition=report["edition"], url=report["index_url"],
                      published=report["published"], period=f'{ed.source_date(report["period_start"])} to {ed.source_date(report["period_end"])}', rights=report["access"], language="English",
                      status="Reviewed by CO2CRC", accessed=report["reviewed"], landing=True)
        corrected = defaultdict(list)
        for r in c.revisions:
            for event in ed._ids(r["event_ids"]):
                corrected[event].append(r["revision_id"])
        self.record_doc = {}
        for r in sorted(c.fresh, key=lambda r: (r.get("briefing_date") or "", r.get("id") or "")):
            link = c.crosswalk.get(r.get("id"), {})
            url, report = r.get("url") or link.get("item_url") or "", c.reports.get(link.get("report_id"))
            project = (c.projects.get(link.get("project_id", ""), {}).get("canonical_name") or link.get("project_name") or "")
            country = link.get("primary_geography", "") if link.get("geography_scope") == "single" else ""
            if not url or not safe_link(url):
                doc = self.docs.get(report["report_id"]) if report else None
            else:
                key = identity(url)
                doc = self.by_key.get(key)
                if doc is None:
                    kind = ed.source_kind(r, "daily_news")
                    # The entries of a periodic report describe an article in the report's own words, so their wording is not the article's title.
                    name = f'rec-{r["id"].replace("#", "-").lower()}'
                    if name in self.docs:  # two records were given one number, and link to different articles
                        name += "-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:8]
                    doc = self._new(name, type=kind, publisher=r.get("source") or "", title="" if report else (r.get("headline") or ""), url=url,
                                    published=r.get("pub_date") or "", status="Recorded by CO2CRC, not independently verified", recorded=r.get("briefing_date") or "" if not report else "",
                                    described=r.get("headline") or "")
                    self.by_key[key] = doc
            if doc is None:
                continue
            self.record_doc[r.get("id")] = doc["id"]
            doc["records"].append(r.get("id"))
            for value, name in ((project, "projects"), (country, "countries")):
                if value and value not in doc[name]:
                    doc[name].append(value)
            doc["corrections"] += [i for i in corrected.get(r.get("id"), []) if i not in doc["corrections"]]

    def _datasets(self) -> None:
        """The official datasets, each identified by its own record of what was downloaded and when."""
        # The register's own record names the edition in use. A reviewed row for an earlier edition never overrides it.
        london, doc = self.c.london, self.by_key.get(identity(self.c.london["source_url"]))
        if doc and doc["doi"] != london["doi"]:
            doc.update(doi=london["doi"], edition=london["edition"], published="", accessed=london.get("retrieval_date", ""), period=f'{london["summary"]["year_start"]}–{london["summary"]["year_end"]}')
            self.by_key[identity("https://doi.org/" + london["doi"])] = doc
        for key, d in self.c.data.items():
            if key == "research-queue":
                continue
            url = d.source[1]
            if not d.entry:  # its web page is linked in the list of datasets, and no figure uses it
                if url and identity(url) not in self.by_key:
                    self.by_key[identity(url)] = self._new(f"data-{key}", type="Dataset", publisher=d.source[0].partition(", ")[0], title=d.source[0], url=url, language="English", status="Not downloaded. No figure uses it")
                continue
            known = self.by_key.get(identity(url))
            if known and not known["id"].startswith("data-"):
                self.by_source[(identity(url), d.source[0])] = known
                continue
            publisher, _, title = d.source[0].partition(", ")
            doc = self._new(f"data-{key}", type="Dataset", publisher=publisher, title=(title[:1].upper() + title[1:]) or publisher, edition=str(d.entry.get("edition") or ""), url=url,
                            published=str(d.entry.get("source_date") or ""), period=str(d.entry.get("latest_observation") or ""), rights=str(d.row.get("licence") or ""), language="English",
                            status="Downloaded and checked by CO2CRC", accessed=d.entry.get("last_successful_check") or "")
            # An agency can publish several datasets at one address. The address alone never merges them.
            self.by_key.setdefault(identity(url), doc)
            self.by_source[(identity(url), d.source[0])] = doc
        for r in self.c.data["eu-innovation-fund"].rows:
            if r["url"] and identity(r["url"]) not in self.by_key:
                self.by_key[identity(r["url"])] = self._new(f'eu-if-{r["project_number"]}', type="Project sheet", publisher="European Commission", title=f'Innovation Fund project sheet: {r["project"]}',
                    url=r["url"], language="English", status="Downloaded and checked by CO2CRC", accessed=self.c.data["eu-innovation-fund"].entry.get("last_successful_check") or "", projects=[r["project"]], countries=[r["country"]])
                self.add(r["url"], "funding", "eu-projects", f'{r["project"]}: Innovation Fund grant', "", project=r["project"], country=r["country"])
        scope = {s["award_id"]: s for s in self.c.awards}
        for r in self.c.data["us-awards"].rows:
            s = scope.get(r["award_id"])
            if s and r["url"] and identity(r["url"]) not in self.by_key:
                self.by_key[identity(r["url"])] = self._new(f'us-award-{r["award_id"].lower()}', type="Award record", publisher="USAspending, US Treasury", title=f'Award {r["award_id"]}: {s["project"]}',
                    url=r["url"], language="English", status="Downloaded and checked by CO2CRC", accessed=self.c.data["us-awards"].entry.get("last_successful_check") or "", projects=[s["project"]], countries=["United States"])
                self.add(r["url"], "funding", "us-awards", f'{s["project"]}: obligated and paid', "", project=s["project"], country="United States")

    # ------------------------------------------------------------ claims

    def find(self, url: str, name: str = "") -> dict | None:
        if not url:
            return None
        return self.by_source.get((identity(url), name)) or self.by_key.get(identity(url))

    def add(self, url: str, section: str, anchor: str, claim: str, locator: str = "", name: str = "", date: str = "", project: str = "", country: str = "", accessed: str = "", calculation: str = "",
            verification: str = "") -> dict:
        """One claim that rests on a document. The document is created from the row only when no better record exists."""
        doc = self.find(url, name)
        if doc is None:
            doc = self._new("web-" + hashlib.sha1(identity(url).encode()).hexdigest()[:10], type="Government web page" if re.search(r"\.gov|europa\.eu", url) else "Specialist web page",
                            publisher=name.split(",")[0], url=url.split("#")[0], published=date, status="Cited by CO2CRC")
            self.by_key[identity(url)] = doc
        for value, key in ((project, "projects"), (country, "countries")):
            if value and value not in doc[key]:
                doc[key].append(value)
        if accessed > doc["accessed"]:
            doc["accessed"] = accessed
        if "original" in verification:
            doc["status"] = "Read in the original by CO2CRC"
        page = viewer_page(url)
        entry = {"section": section, "anchor": anchor, "claim": claim, "locator": locator, "viewer_page": page, "url": url, "calculation": calculation}
        same = (doc["id"], section, claim, locator, page)
        if same not in self._seen:
            self._seen.add(same)
            doc["claims"].append(entry)
            self.claims.append({"doc_id": doc["id"], **entry})
        return doc

    def cited(self, section: str, item: str, sources: list, note: str) -> None:
        """Every input of a figure that has a citation control, with the calculation that joins them."""
        for name, url in sources:
            if url and safe_link(url):
                self.add(url, section, section, item, getattr(name, "locator", ""), str(name), calculation=note)

    def check(self, parts: dict[str, str]) -> None:
        """Every outside link in the finished sections must lead to a document. A link found only here is still indexed."""
        for section, page in parts.items():
            found = _Links()
            found.feed(page)
            for url, text, anchor in found.links:
                if not safe_link(url):
                    self.unresolved.append({"section": section, "url": url, "problem": "not a usable web address"})
                    continue
                doc = self.find(url)
                if doc is None:
                    self.unresolved.append({"section": section, "url": url, "problem": "no document in the index", "text": text})
                    self.add(url, section, anchor or section, text or "Link on the page")
                elif not any(x["section"] == section for x in doc["claims"]):
                    self.add(url, section, anchor or section, text if len(text) > 25 else "Item listed in this section")

    # --------------------------------------------------------- citations

    def reference(self, name: str, url: str) -> str:
        """The full reference for a source, or the name as given when no document is known."""
        doc = self.find(url, str(name))
        if doc is None:
            return f"{name}.{' ' + url if url else ''}"
        page = viewer_page(url)
        return reference(doc, getattr(name, "locator", ""), page)

    def listed(self) -> list[dict]:
        """Documents that support something on the page or in the archive, cited ones first."""
        used = [d for d in self.docs.values() if d["claims"] or d["records"]]
        def newest(d: dict) -> list[int]:
            # A document dated only to a year or month follows those with a full date in the same period.
            parts = [-int(x) for x in re.findall(r"\d+", (d["published"] or d["recorded"] or "0")[:10])]
            return parts + [0] * (3 - len(parts))
        return sorted(used, key=lambda d: (not d["claims"], newest(d), d["id"]))

    def report(self) -> dict:
        docs = self.listed()
        cited = [d for d in docs if d["claims"]]
        return {
            "edition": self.c.build_date, "documents": len(docs), "documents_cited_in_sections": len(cited), "archive_records": len(self.c.fresh), "claims": len(self.claims),
            "documents_by_group": dict(sorted(Counter(GROUP[d["type"]] for d in docs).items())), "documents_by_type": dict(sorted(Counter(d["type"] for d in docs).items())),
            "unresolved_links": self.unresolved,
            "cited_without_title": [d["id"] for d in cited if not d["title"]], "cited_without_publication_date": [d["id"] for d in cited if not d["published"]],
            "cited_without_reviewed_entry": [{"id": d["id"], "url": d["url"]} for d in cited if d["id"].startswith("web-")],
            "landing_pages_only": [d["id"] for d in docs if d.get("landing") or d["type"] == "Publisher index"],
            "notes": {d["id"]: d["note"] for d in docs if d["note"]},
        }

    def write(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        docs = self.listed()
        columns = ["doc_id", "type", "group", "publisher", "title", "edition", "doi", "url", "published", "reference_period", "language", "rights", "status", "accessed", "recorded", "countries", "projects",
                   "aliases", "archive_records", "corrections", "claims"]
        with (folder / "evidence-documents.csv").open("w", newline="", encoding="utf-8") as handle:
            out = csv.writer(handle, lineterminator="\n")
            out.writerow(columns)
            for d in docs:
                out.writerow([d["id"], d["type"], GROUP[d["type"]], d["publisher"], d["title"], d["edition"], d["doi"], d["url"], d["published"], d["period"], d["language"], d["rights"], d["status"], d["accessed"],
                              d["recorded"], "|".join(d["countries"]), "|".join(d["projects"]), "|".join(d["aliases"]), "|".join(x for x in d["records"] if x), "|".join(d["corrections"]), len(d["claims"])])
        with (folder / "evidence-links.csv").open("w", newline="", encoding="utf-8") as handle:
            out = csv.DictWriter(handle, ["doc_id", "section", "anchor", "claim", "locator", "viewer_page", "url", "calculation"], lineterminator="\n")
            out.writeheader()
            out.writerows(sorted(self.claims, key=lambda x: (x["doc_id"], x["section"], x["claim"], x["locator"], x["url"])))
        (folder / "evidence-report.json").write_text(json.dumps(self.report(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def ed_after(day: str, build_date: str) -> bool:
    """True when a document, dated to a day, month or year, appeared after the edition."""
    return day > build_date[:len(day)]


def reference(doc: dict, locator: str = "", page: str = "") -> str:
    """Publisher (year). Title. Edition. Period. Place. Address. Date accessed. A detail that is not recorded is left out."""
    year = doc["published"][:4]
    lead = f'{doc["publisher"] or "Publisher not recorded"} ({year or "no date"})'
    title = doc["title"] or f'[Title not recorded] {doc.get("described", "")}'.strip()
    edition = f'{doc["edition"]} edition' if re.fullmatch(r"\d{4}", doc["edition"]) else doc["edition"]
    edition = "" if edition and (edition in title or doc["edition"] in title) else edition
    place = "; ".join(x for x in (locator, f"PDF page {page}" if page else "") if x)
    where = f'https://doi.org/{doc["doi"]}' if doc["doi"] else doc["url"] + (f"#page={page}" if page else "")
    seen = f'Accessed {long_date(doc["accessed"])}' if doc["accessed"] else f'Recorded by CO2CRC on {long_date(doc["recorded"])}' if doc["recorded"] else ""
    parts = [lead, title, doc["container"], edition, f'Period covered: {doc["period"]}' if doc["period"] else "", place]
    return ". ".join(p.rstrip(".") for p in parts if p) + f". {where}" + (f" {seen}." if seen else "")


class _Links(HTMLParser):
    """Outside links with their text and the nearest named place above them."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links, self.anchor, self._url, self._text, self._skip = [], "", None, [], 0

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
        if a.get("id") and tag in ("h2", "h3", "details", "section", "article"):
            self.anchor = a["id"]
        if tag == "a" and (a.get("href") or "").startswith("http"):
            self._url, self._text = a["href"], []

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip -= 1
        if tag == "a" and self._url:
            self.links.append((self._url, " ".join("".join(self._text).split()), self.anchor))
            self._url = None

    def handle_data(self, data):
        if self._url and not self._skip:
            self._text.append(data)


# ---------------------------------------------------------------- the library

def public_documents(lib: Library) -> list[dict]:
    """What the page script needs for citations and downloads. Blank details are left out."""
    out = []
    for d in lib.listed():
        row = {"id": d["id"], "ty": d["type"], "pb": d["publisher"], "ti": d["title"], "ds": "" if d["title"] else d.get("described", ""), "jo": d["container"], "ed": d["edition"], "doi": d["doi"], "url": d["url"], "dt": d["published"], "pe": d["period"],
               "lg": d["language"], "ri": d["rights"], "st": d["status"], "ac": d["accessed"], "re": d["recorded"], "co": "; ".join(d["countries"]), "pr": "; ".join(d["projects"]),
               "se": "; ".join(dict.fromkeys(SECTION.get(x["section"], x["section"]) for x in d["claims"])), "n": len(d["records"]) or "",
               "pl": "; ".join(dict.fromkeys(x["locator"] for x in d["claims"] if x["locator"])), "cr": "; ".join(d["corrections"]), "ci": reference(d)}
        out.append({k: v for k, v in row.items() if v != ""})
    return out


def document_row(d: dict) -> str:
    """One document as a row of the library. It works without scripts."""
    pages: dict[tuple, list] = {}
    index = d.get("landing") or d["type"] == "Publisher index"
    for x in d["claims"]:
        pages.setdefault((x["section"], x["anchor"]), []).append(x)
    uses = []
    for (section, anchor), items in list(pages.items()):
        for x in items[:4]:
            place = "; ".join(p for p in (x["locator"], f'PDF page {x["viewer_page"]}' if x["viewer_page"] else "") if p)
            # A page number never links to a list of publications, which is not the page.
            source = "" if not place else f" ({esc(place)})" if index else f' (<a href="{esc(x["url"])}" target="_blank" rel="noopener">{esc(place)}</a>)'
            uses.append(f'<li><a class="uselink" href="#{esc(anchor)}">{esc(SECTION.get(section, section))}: {esc(x["claim"][:140])}</a>{source}</li>')
        if len(items) > 4:
            uses.append(f'<li><a class="uselink" href="#{esc(anchor)}">{esc(SECTION.get(section, section))}</a>: {len(items) - 4} more uses</li>')
    title = esc(d["title"]) if d["title"] else f'<i>Title not recorded.</i> {esc(d.get("described", ""))}'
    facts = [d["type"], d["edition"] if d["edition"] and d["edition"] not in d["title"] else "", f'Covers {d["period"]}' if d["period"] else "", d["language"] if d["language"] not in ("", "English") else "", d["status"]]
    used = (f'<details class="uses"><summary>Used in {len(d["claims"])} {plural(len(d["claims"]), "place", "places")}</summary><ul>{"".join(uses)}</ul></details>' if uses else "")
    link = f'https://doi.org/{d["doi"]}' if d["doi"] else d["url"]
    fixed = "".join(f' <a href="#rev-{esc(i)}">Subsequent clarification available</a>' for i in d["corrections"])
    named = folded(" ".join([d["title"], d["doi"], *d["aliases"], *d["projects"]]))
    search = named + " | " + folded(" ".join([d.get("described", ""), d["publisher"], d["container"], d["edition"], d["published"], *d["countries"], *(x["claim"] for x in d["claims"][:12])]))
    more = f' and {len(d["projects"]) - 6} more' if len(d["projects"]) > 6 else ""
    attrs = {"doc": d["id"], "group": GROUP[d["type"]], "publisher": d["publisher"], "project": "|".join(d["projects"]), "countries": "|".join(d["countries"]), "year": d["published"][:4],
             "date": d["published"] if len(d["published"]) == 10 else d["recorded"], "section": "|".join(dict.fromkeys(x["section"] for x in d["claims"])), "s": search}
    # The archive already lists its own articles, so a document cited only there is read from its archive row.
    return ('<tr class="library-row"' + "".join(f' data-{k}="{esc(v)}"' for k, v in attrs.items() if v) + ">"
            f'<td>{esc(ed.source_date(d["published"])) if d["published"] else "Publication date not recorded"}</td>'
            f'<td><span class="source-title">{title}</span><div class="source-note">{esc(". ".join(f for f in facts if f))}.{fixed}</div>{used}</td>'
            f'<td>{esc("; ".join(d["projects"][:6]))}{more}</td>'
            f'<td>{esc(", ".join(ed.REGION.get(x, x) for x in d["countries"][:6]))}</td>'
            f'<td>{esc(d["publisher"] or "Publisher not recorded")}<br><a href="{esc(link)}" target="_blank" rel="noopener">{"Publisher’s publications index" if index else "Open the source"}</a></td></tr>')
