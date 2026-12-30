#!/usr/bin/env python3
"""The common evidence index: every document behind a figure, table, profile or statement on the page.

A document is one publication or one edition of it. Pages of the same PDF are places in one document, and two
editions are two documents. The index is built from the reviewed tables and the archive, then checked against the
links that were actually rendered, so a link cannot reach the page without a document behind it.

Titles, dates and editions come from curation/evidence-documents.csv, from curation/evidence-originals.csv or from the
page itself (see evidence_sources.py). Nothing is guessed: a detail that is not known stays blank and is listed for the
maintainer in dashboard/data/model/evidence-exceptions.csv.

A claim carries its own projects and countries. They are never pooled over a long report, so a search for a project in
one country does not find a report that names the project in one claim and the country in another.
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

from _countries import COUNTRY_ISO

import dashboard_editorial as ed
import evidence_sources
from dashboard_editorial import esc, long_date, plural, read_csv

ROOT = Path(__file__).resolve().parent.parent
REGISTRY = ROOT / "dashboard" / "data" / "curation" / "evidence-documents.csv"

SECTION = {"lead": "Overview", "assessment": "CO2CRC assessment", "week": "This week in CCS", "picture": "The bigger picture", "freshness": "Section 1", "changed": "Section 2", "deployment": "Section 3", "australia": "Section 4",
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


def dataset_period(key: str, entry: dict) -> str:
    """The period a dataset covers, in words. The award database keeps no period: its latest date is the start of an award."""
    if key == "us-awards":
        return f'Balances on {ed.long_date(entry["accepted"])}' if entry.get("accepted") else ""
    last = str(entry.get("latest_observation") or "")
    return f"To {ed.source_date(last)}" if re.fullmatch(r"\d{4}-\d\d(-\d\d)?", last) else last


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


MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def opening(text: str, most: int = 120) -> str:
    """The start of a row, to name it in a list. Rows that hold only a link have no words of their own."""
    text = re.sub(r"\s*\(\W*(?:published|recorded)?[^()]*\)\s*$", "", " ".join(text.split())) if re.search(r"\(\W", text) else " ".join(text.split())
    if len([w for w in re.findall(r"[^\W\d_]{3,}", text) if w not in MONTHS]) < 5:
        return ""
    first = re.split(r"(?<=[a-z0-9)])\. (?=[A-Z])", text)[0]
    return first if len(first) <= most else first[:most].rsplit(" ", 1)[0].rstrip(",;:") + "…"


def folded(text: str) -> str:
    """Text as the search compares it. The page script applies the same steps to what a reader types."""
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text or "") if not unicodedata.combining(ch)).lower()
    return re.sub(r"[^\w./]+", " ", text).strip()


# -------------------------------------------------------------------- claims

# dataset: (rows on the context, section, function that names the claim, place, project column, country column)
def tables(c) -> list[tuple]:
    name_of = {**{p["project_id"]: p["name"] for p in c.projects_measured}, **{p["project_id"]: p["canonical_name"] for p in c.projects.values()}}
    names = lambda r: name_of.get(r.get("project_id", ""), r.get("name", ""))  # noqa: E731
    measure = {"annual_injection": "Annual injection", "available_for_injection": "CO₂ available for injection", "cumulative_injection": "Cumulative injection",
               "annual_capture": "Annual capture", "quarterly_capture": "Quarterly capture", "cumulative_capture": "Cumulative capture"}
    home = {**{p["project_id"]: p["country"] for p in c.projects_measured}, **{p["project_id"]: p["primary_country"] for p in c.projects.values()}}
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
        (c.watch, fixed("deployment", "watchlist"), lambda r: f'{r["name"]}: current stage and next milestone', lambda r: r["name"], country, ""),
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


PROFILE = "Country profile: "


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
                            status="Reviewed by CO2CRC", accessed=row["reviewed"], note=row["note"], registered=True, title_translation=row["title_translation"], revised=row["revised"], verified=row["reviewed"])
            for url in row["match_urls"].split("|") + ([f'https://doi.org/{row["doi"]}'] if row["doi"] else []):
                key = identity(url)
                if key in self.by_key and self.by_key[key] is not doc:
                    raise ValueError(f"two documents claim the address {url}: {self.by_key[key]['id']} and {row['doc_id']}")
                self.by_key[key] = doc
        self.names = _Names(c)
        self.sources = evidence_sources.load(c.build_date)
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
               "accessed": "", "recorded": "", "note": "", "registered": False, "countries": [], "projects": [], "records": [], "corrections": [], "claims": [],
               # Who wrote it, how it was found and how far it was checked. See evidence_sources.py.
               "authors": [], "title_translation": "", "revised": "", "verified": "", "level": "", "original_url": "", "also": [], "discoveries": [], "provenance": {}, "reason": "", "next": "", "conflict": "", "scopes": []}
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
                    found = self.sources.details(r, url, ed.source_kind(r, "periodic_report" if report else "daily_news"), report)
                    name = f'rec-{r["id"].replace("#", "-").lower()}'
                    if name in self.docs:  # two records were given one number, and link to different articles
                        name += "-" + hashlib.sha256(url.encode("utf-8")).hexdigest()[:8]
                    published = "" if ed_after(found["published"], c.build_date) else found["published"]
                    doc = self._new(name, type=found["type"], publisher=found["publisher"], title=found["title"], url=url, published=published, status=found["status"], language=found["language"], period=found["period"],
                                    recorded=(r.get("briefing_date") or "") if not report else "", accessed=found["accessed"], described=r.get("headline") or "",
                                    provenance={k: found[f"{k}_from"] for k in ("title", "publisher", "published") if found[f"{k}_from"]},
                                    **{k: found[k] for k in ("authors", "title_translation", "revised", "verified", "level", "original_url", "also", "reason", "next", "conflict", "note")})
                    self.by_key[key] = doc
            if doc is None:
                continue
            self.record_doc[r.get("id")] = doc["id"]
            doc["records"].append(r.get("id"))
            doc["scopes"].append(link.get("geography_scope") or "")
            led = self.sources.discovery(link, report)
            if led and doc["id"] != report["report_id"] and led not in doc["discoveries"]:
                doc["discoveries"].append(led)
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
                if url and identity(url) not in self.by_key and f"data-{key}" not in self.docs:
                    self.by_key[identity(url)] = self._new(f"data-{key}", type="Dataset", publisher=d.source[0].partition(", ")[0], title=d.source[0], url=url, language="English", status="Not downloaded. No figure uses it")
                continue
            known = self.docs.get(f"data-{key}") or self.by_key.get(identity(url))
            if known and (known["registered"] or not known["id"].startswith("data-")):
                if known["id"] == f"data-{key}":  # a reviewed name for the dataset. The download still supplies its edition and dates
                    known.update(edition=str(d.entry.get("edition") or known["edition"]), published=str(d.entry.get("source_date") or known["published"]), period=dataset_period(key, d.entry) or known["period"],
                                 status="Downloaded and checked by CO2CRC", accessed=d.entry.get("last_successful_check") or "")
                self.by_source[(identity(url), d.source[0])] = known
                continue
            publisher, _, title = d.source[0].partition(", ")
            doc = self._new(f"data-{key}", type="Dataset", publisher=publisher, title=(title[:1].upper() + title[1:]) or publisher, edition=str(d.entry.get("edition") or ""), url=url,
                            published=str(d.entry.get("source_date") or ""), period=dataset_period(key, d.entry), rights=str(d.row.get("licence") or ""), language="English",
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

    def publisher(self, record: dict) -> str:
        """The publisher shown beside a record's link. A periodic report is named only when it is the source that is cited."""
        doc = self.docs.get(self.record_doc.get(record.get("id")))
        led = consulted(doc) if doc else None
        return (led["publisher"] if led else doc["publisher"] if doc else "") or record.get("source") or ""

    # ------------------------------------------------------------ claims

    def find(self, url: str, name: str = "") -> dict | None:
        if not url:
            return None
        return self.by_source.get((identity(url), name)) or self.by_key.get(identity(url))

    def add(self, url: str, section: str, anchor: str, claim: str, locator: str = "", name: str = "", date: str = "", project: str = "", country: str = "", accessed: str = "", calculation: str = "",
            verification: str = "", about: list[str] = ()) -> dict:
        """One claim that rests on a document. The document is created from the row only when no better record exists."""
        doc = self.find(url, name)
        if doc is None:
            doc = self._new("web-" + hashlib.sha1(identity(url).encode()).hexdigest()[:10], type="Government web page" if re.search(r"\.gov|europa\.eu", url) else "Specialist web page",
                            publisher=name.split(",")[0], url=url.split("#")[0], published=date, status="Cited by CO2CRC")
            self.by_key[identity(url)] = doc
        # The claim's own places and projects, from its row or from the verified names in its text.
        projects, countries = self.names.of(claim, project, country, section)
        projects += [p for p in about if p not in projects]
        if not countries and doc["id"] in self.NATIONAL:
            countries = [self.NATIONAL[doc["id"]]]
        for values, key in ((projects, "projects"), (countries, "countries")):
            doc[key] += [v for v in values if v not in doc[key]]
        if accessed > doc["accessed"]:
            doc["accessed"] = accessed
        if "original" in verification:
            doc["status"] = "Read in the original by CO2CRC"
        page = viewer_page(url)
        entry = {"section": section, "anchor": anchor, "claim": claim, "locator": locator, "viewer_page": page, "url": url, "calculation": calculation, "projects": projects, "countries": countries}
        same = (doc["id"], section, claim, locator, page)
        if same not in self._seen:
            self._seen.add(same)
            doc["claims"].append(entry)
            self.claims.append({"doc_id": doc["id"], **entry})
        return doc

    # Datasets of a national regulator describe that country only, so a claim that rests on one belongs there.
    NATIONAL = {"data-epa-nearby": "United States", "data-epa-storage": "United States"}

    def cited(self, section: str, item: str, sources: list, note: str) -> None:
        """Every input of a figure that has a citation control, with the calculation that joins them."""
        for name, url in sources:
            if url and safe_link(url):
                country = item[len(PROFILE):] if item.startswith(PROFILE) else ""
                claim, about = self.supports(item, url)
                self.add(url, section, f"country-{slug(country)}" if country else section, claim, getattr(name, "locator", ""), str(name), country=country, calculation=note, about=about)

    def supports(self, item: str, url: str) -> tuple[str, list[str]]:
        """What the facility list of the Global CCS Institute supports in a figure with several sources, and the projects it names there.

        The report gives operating status and design capture capacity. It does not give injection.
        """
        if identity(url) != identity(self.c.gccsi["source_url"]):
            return item, []
        profile = re.fullmatch(r"(.+): injection and operating profile", item)
        if profile:
            return f"{profile.group(1)}: operating status and design capture capacity", []
        if item.startswith(PROFILE):
            return f"{item}, operating facilities and design capture capacity", []
        if item == "Operating commercial CCS facilities in Australia":
            listed = [r["project_name"] for r in self.c.gccsi_operating if r["country"] == "Australia"]
            return f"{item}, design capture capacity", [n for text in listed for n in self.names.of(text, "", "", "")[0]]
        return item, []

    def check(self, parts: dict[str, str]) -> None:
        """Every outside link in the finished sections must lead to a document. A link found only here is still indexed."""
        for section, page in parts.items():
            found = _Links()
            found.feed(page)
            for url, text, anchor, beside in found.links:
                if not safe_link(url):
                    self.unresolved.append({"section": section, "url": url, "problem": "not a usable web address"})
                    continue
                doc = self.find(url)
                if doc is None:
                    self.unresolved.append({"section": section, "url": url, "problem": "no document in the index", "text": text})
                    self.add(url, section, anchor or section, text or "Link on the page")
                elif not any(x["section"] == section for x in doc["claims"]):
                    place = next((n for n in COUNTRY_ISO if anchor == f"country-{slug(n)}"), "")
                    self.add(url, section, anchor or section, opening(beside) or text or "Item listed in this section", country=place)
        # An edition without the data for one part has no heading for it, so its claims point at the section.
        drawn = set(re.findall(r'\sid="([^"]+)"', " ".join(parts.values())))
        for entry in [x for d in self.docs.values() for x in d["claims"]] + self.claims:
            if entry["anchor"] not in drawn and entry["section"] in parts:
                entry["anchor"] = entry["section"]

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
            "levels": dict(sorted(Counter(d["level"] or "registered" for d in docs).items())), "missing": self.missing(docs), "discovered_through_periodic_reports": sum(1 for d in docs if d["discoveries"]),
            "cited_without_title": [d["id"] for d in cited if not d["title"]], "cited_without_publication_date": [d["id"] for d in cited if not d["published"]],
            "cited_without_reviewed_entry": [{"id": d["id"], "url": d["url"]} for d in cited if d["id"].startswith("web-")],
            "landing_pages_only": [d["id"] for d in docs if d.get("landing") or d["type"] == "Publisher index"],
            "notes": {d["id"]: d["note"] for d in docs if d["note"]},
        }

    @staticmethod
    def gap(d: dict, field: str) -> str:
        """Why a detail is blank. The reasons separate a gap in our records from a detail that does not apply."""
        if d["level"] == "secondary" and field != "countries":
            return "Known only through another publication"
        if field == "published":
            return "Undated: kept up to date, or shows no date" if undated(d) else "Read, and no date was found" if d["accessed"] else "The page was not read"
        if field == "accessed":
            return "The page was not read"
        if field == "countries":
            return "Not tied to one country" if set(d["scopes"]) & {"global", "multinational", "regional", "none"} or not d["records"] else "Country not established"
        return d["reason"] or "Read, and no usable title was found"

    def missing(self, docs: list[dict]) -> dict:
        out = {}
        for field in ("title", "published", "accessed", "countries", "url"):
            blank = [d for d in docs if not d[field]]
            out[field] = {"all": len(blank), "cited": sum(1 for d in blank if d["claims"]), "reasons": dict(sorted(Counter(self.gap(d, field) for d in blank).items())),
                          "reasons_cited": dict(sorted(Counter(self.gap(d, field) for d in blank if d["claims"]).items()))}
        return out

    def exceptions(self) -> list[list]:
        """For the maintainer: each detail that is missing or in conflict, the claims it affects and what to do. Cited documents first."""
        rows = []
        for d in self.listed():
            claims = " | ".join(f'{x["section"]}: {x["claim"]}' for x in d["claims"][:5]) + (f' | and {len(d["claims"]) - 5} more' if len(d["claims"]) > 5 else "")
            found = [(f, self.gap(d, f)) for f in ("title", "published", "accessed") if not d[f]]
            found = [(f, why) for f, why in found if not why.startswith("Undated")]
            if d["conflict"]:
                found.append(("published", d["conflict"] + ". The recorded date is used"))
            for field, why in found:
                rows.append([d["id"], len(d["claims"]), field, why, d["next"] or ("Compare the two dates by hand" if d["conflict"] and why.startswith("The record") else "Read the source by hand and complete the reviewed row"), d["original_url"] or d["url"], claims])
        return rows

    def write(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        docs = self.listed()
        columns = ["doc_id", "type", "group", "publisher", "title", "edition", "doi", "url", "published", "reference_period", "language", "rights", "status", "accessed", "recorded", "countries", "projects",
                   "aliases", "archive_records", "corrections", "claims", "authors", "title_translation", "revised", "verified", "level", "title_from", "publisher_from", "published_from", "also_reported_by",
                   "discovery_ids", "discovery", "cited_as"]
        with (folder / "evidence-documents.csv").open("w", newline="", encoding="utf-8") as handle:
            out = csv.writer(handle, lineterminator="\n")
            out.writerow(columns)
            for d in docs:
                out.writerow([d["id"], d["type"], GROUP[d["type"]], d["publisher"], d["title"], d["edition"], d["doi"], d["url"], d["published"], d["period"], d["language"], d["rights"], d["status"], d["accessed"],
                              d["recorded"], "|".join(d["countries"]), "|".join(d["projects"]), "|".join(d["aliases"]), "|".join(x for x in d["records"] if x), "|".join(d["corrections"]), len(d["claims"]),
                              "|".join(d["authors"]), d["title_translation"], d["revised"], d["verified"], d["level"] or "registered", *(d["provenance"].get(k, "reviewed" if d["registered"] and d[k] else "") for k in ("title", "publisher", "published")),
                              "|".join(d["also"]), "|".join(x["report_id"] for x in d["discoveries"]), "; ".join(found_through(x) for x in d["discoveries"]), reference(d)])
        with (folder / "evidence-links.csv").open("w", newline="", encoding="utf-8") as handle:
            out = csv.DictWriter(handle, ["claim_id", "doc_id", "section", "anchor", "claim", "locator", "viewer_page", "url", "calculation", "projects", "countries", "support"], lineterminator="\n")
            out.writeheader()
            level = {d["id"]: d["level"] or "registered" for d in docs}
            out.writerows({**x, "claim_id": claim_id(x), "projects": "|".join(x["projects"]), "countries": "|".join(x["countries"]), "support": level[x["doc_id"]]} for x in sorted(self.claims, key=lambda x: (x["doc_id"], x["section"], x["claim"], x["locator"], x["url"])))
        with (folder / "evidence-exceptions.csv").open("w", newline="", encoding="utf-8") as handle:
            out = csv.writer(handle, lineterminator="\n")
            out.writerow(["doc_id", "claims", "field", "reason", "next_action", "address", "affected_claims"])
            out.writerows(self.exceptions())
        (folder / "evidence-report.json").write_text(json.dumps(self.report(), ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def claim_id(x: dict) -> str:
    """A stable identifier for one use of one document."""
    return "claim-" + hashlib.sha1("|".join((x["doc_id"], x["section"], x["claim"], x["locator"], x["viewer_page"])).encode("utf-8")).hexdigest()[:10]


def ed_after(day: str, build_date: str) -> bool:
    """True when a document, dated to a day, month or year, appeared after the edition."""
    return day > build_date[:len(day)]


def undated(doc: dict) -> bool:
    """True for a page that is kept up to date, or shows no date, and was read. Any other missing date is a gap in our records."""
    return not doc["published"] and bool(doc["accessed"]) and doc["type"] in evidence_sources.STANDING


def when(doc: dict) -> str:
    return ed.source_date(doc["published"]) if doc["published"] else "No publication date (n.d.)" if undated(doc) else "Publication date not recorded"


def consulted(doc: dict) -> dict | None:
    """The periodic report that is cited because the original could not be read."""
    return doc["discoveries"][0] if doc["level"] == "secondary" and doc["discoveries"] else None


def found_through(led: dict) -> str:
    return ", ".join(x for x in (led["publisher"], led["title"], f'p. {led["page"]}' if led["page"] else "", led["section"]) if x)


def named_title(doc: dict) -> str:
    """The title in its own language, then a translation that says it is one."""
    return doc["title"] + (f' [English translation: {doc["title_translation"]}]' if doc["title_translation"] else "")


def reference(doc: dict, locator: str = "", page: str = "") -> str:
    """Author or publisher (year). Title. Edition. Period. Place. Address. Date accessed. A detail that is not recorded is left out."""
    led = consulted(doc)
    if led:
        place = "; ".join(x for x in (f'p. {led["page"]}' if led["page"] else "", led["section"]) if x)
        return (f'{led["publisher"]} ({led["title"][-4:]}). {led["title"]}. {place}. {led["url"]} Reported by the {led["publisher"]}, citing a page at {evidence_sources.host(doc["original_url"])} that CO2CRC could not read.')
    year = doc["published"][:4]
    lead = f'{", ".join(doc["authors"]) or doc["publisher"] or "Publisher not recorded"} ({year or ("n.d." if undated(doc) else "date not recorded")})'
    title = named_title(doc) or f'[Title not recorded] {doc.get("described", "")}'.strip()
    edition = f'{doc["edition"]} edition' if re.fullmatch(r"\d{4}", doc["edition"]) else doc["edition"]
    edition = "" if edition and (edition in title or doc["edition"] in title) else edition
    place = "; ".join(x for x in (locator, f"PDF page {page}" if page else "") if x)
    where = f'https://doi.org/{doc["doi"]}' if doc["doi"] else doc["url"] + (f"#page={page}" if page else "")
    seen = f'Accessed {long_date(doc["accessed"])}' if doc["accessed"] else f'Recorded by CO2CRC on {long_date(doc["recorded"])}' if doc["recorded"] else ""
    parts = [lead, title, doc["publisher"] if doc["authors"] else "", doc["container"], edition, f'Period covered: {doc["period"]}' if doc["period"] else "", place]
    return ". ".join(p.rstrip(".") for p in parts if p) + f". {where}" + (f" {seen}." if seen else "")


class _Names:
    """Verified names of projects and places, used to say what one claim is about."""

    def __init__(self, c) -> None:
        self.places = set(COUNTRY_ISO) | set(COUNTRY_WORDS)
        self.home, self.terms, spoken = {}, {}, {}
        for p in c.projects.values():
            name = p["canonical_name"]
            self.home[name] = [x for x in (p["countries"] or p["primary_country"]).split("|") if x]
            # The register's aliases also hold phrases that match headlines. Only those that share a distinctive word with the project are its names.
            own = {w for w in folded(name).split() if len(w) > 3 and w not in GENERIC}
            aliases = [x for x in p["aliases"].split("|") if x and own & set(folded(x).split())]
            self.terms[name] = " ".join(dict.fromkeys([name, *aliases, *p["organisations"].split("|")]))
            for alias in [name, *aliases]:
                for text in {alias, re.sub(r"\s+(ccs|ccus|beccs|carbon capture.*|hub)$", "", alias, flags=re.I)}:
                    if len(text) > 4 and folded(text) not in GENERIC:
                        spoken.setdefault(folded(text), set()).add(name)
        for rows, _, _, project, country, _ in tables(c):
            for r in rows if project else []:
                name, place = project(r), country(r)
                if name and name not in self.home:
                    self.home[name], self.terms[name] = [place] if place else [], name
                    if len(name) > 4:
                        spoken.setdefault(folded(name), set()).add(name)
        self.spoken = {k: next(iter(v)) for k, v in spoken.items() if len(v) == 1}  # a name shared by two projects names neither

    def of(self, claim: str, project: str, country: str, section: str) -> tuple[list[str], list[str]]:
        text = f" {folded(claim)} "
        projects = ([project] if project else []) + sorted(n for k, n in self.spoken.items() if f" {k} " in text and n != project)
        projects = list(dict.fromkeys(projects))
        countries = [country] if country else []
        for name in projects:
            countries += [x for x in self.home.get(name, []) if x not in countries]
        named = [p for p in sorted(self.places) if f" {folded(p)} " in text or any(f" {w} " in text for w in COUNTRY_WORDS.get(p, ()))]
        countries += [x for x in named if x not in countries]
        if section == "australia" and "Australia" not in countries:
            countries.append("Australia")
        return projects, countries


# Words that say what kind of thing a project is, and not which one.
GENERIC = {"carbon", "capture", "storage", "project", "projects", "partnership", "network", "alliance", "energy", "green", "fuels", "plant", "power", "northern", "north", "west", "materials", "transport", "commission", "article", "target",
           "injection", "china", "chemical", "refinery", "pathways", "texas", "east", "ford", "endurance", "heartland", "portland"}
# Words for a place that a claim or a reader may use.
COUNTRY_WORDS = {"United Kingdom": ("uk", "british", "britain"), "United States": ("us", "usa", "american", "america"), "Australia": ("australian",), "Norway": ("norwegian",), "Canada": ("canadian",),
                 "Netherlands": ("dutch",), "Japan": ("japanese",), "China": ("chinese",), "Germany": ("german",), "Denmark": ("danish",), "Sweden": ("swedish",), "European Union": ("eu", "european"),
                 "South Korea": ("korea", "korean"), "United Arab Emirates": ("uae",)}


class _Links(HTMLParser):
    """Outside links with their text, the nearest named place above them and the words of the row that holds them."""

    ROWS = ("tr", "li", "p", "h3", "figcaption")

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links, self.anchor, self._url, self._text, self._skip = [], "", None, [], 0
        self._rows: list[dict] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag in ("script", "style"):
            self._skip += 1
        if a.get("id") and tag in ("h2", "h3", "details", "section", "article"):
            self.anchor = a["id"]
        if tag in self.ROWS:
            self._rows.append({"tag": tag, "text": [], "links": []})
        elif tag in ("td", "th", "br", "div"):
            self._add(" ")
        if tag == "a" and (a.get("href") or "").startswith("http"):
            self._url, self._text = a["href"], []

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip -= 1
        if tag == "a" and self._url:
            link = [self._url, " ".join("".join(self._text).split()), self.anchor, ""]
            self.links.append(link)
            if self._rows:
                self._rows[-1]["links"].append(link)
            self._url = None
        if tag in self.ROWS and any(r["tag"] == tag for r in self._rows):
            while self._rows:
                row = self._rows.pop()
                words = " ".join("".join(row["text"]).split())
                for link in row["links"]:
                    link[3] = words
                if row["tag"] == tag:
                    break

    def _add(self, text):
        if self._rows:
            self._rows[-1]["text"].append(text)

    def handle_data(self, data):
        if self._skip:
            return
        if self._url:
            self._text.append(data)
        else:
            self._add(data)  # the words beside a link, without the name of its source


# ---------------------------------------------------------------- the library

def public_documents(lib: Library) -> list[dict]:
    """What the page script needs for citations and downloads. Blank details are left out.

    A document whose original could not be read is given as the report that was read, with its own address. The address of
    the original is a separate detail, so no download can put the report's name beside it.
    """
    out = []
    for d in lib.listed():
        led = consulted(d)
        row = {"id": d["id"], "ty": d["type"], "pb": d["publisher"], "au": "|".join(d["authors"]), "ti": d["title"], "tt": d["title_translation"], "ds": "" if d["title"] or led else d.get("described", ""), "jo": d["container"], "ed": d["edition"], "doi": d["doi"],
               "url": d["url"], "dt": d["published"], "nd": 1 if undated(d) else "", "rv": d["revised"], "pe": d["period"], "lg": d["language"], "ri": d["rights"], "st": d["status"], "ac": d["accessed"], "vf": d["verified"], "re": d["recorded"],
               "co": "; ".join(d["countries"]), "pr": "; ".join(d["projects"]), "se": "; ".join(dict.fromkeys(SECTION.get(x["section"], x["section"]) for x in d["claims"])), "n": len(d["records"]) or "",
               "pl": "; ".join(dict.fromkeys(x["locator"] for x in d["claims"] if x["locator"])), "cr": "; ".join(d["corrections"]), "dv": "; ".join(found_through(x) for x in d["discoveries"]), "al": "; ".join(d["also"]), "ci": reference(d)}
        if led:
            report = lib.docs[led["report_id"]]
            row.update(pb=led["publisher"], ti=led["title"], ed=report["edition"], url=led["url"], dt=report["published"], pe=report["period"], lg=report["language"], ri=report["rights"], ac=report["accessed"],
                       pl="; ".join(x for x in (f'p. {led["page"]}' if led["page"] else "", led["section"]) if x), ou=d["original_url"])
        out.append({k: v for k, v in row.items() if v != ""})
    return out


def place_text(countries: list[str]) -> str:
    """A country as a reader may write it."""
    return " ".join(" ".join((x, ed.REGION.get(x, ""), *COUNTRY_WORDS.get(x, ()))) for x in countries)


def claim_item(lib: Library | None, d: dict, x: dict) -> str:
    """One use of a document: where it is on this page, the page of the source, and what the search needs to know about it."""
    index = d.get("landing") or d["type"] == "Publisher index"
    place = "; ".join(p for p in (x["locator"], f'PDF page {x["viewer_page"]}' if x["viewer_page"] else "") if p)
    # A page number never links to a list of publications, which is not the page.
    source = "" if not place else f" ({esc(place)})" if index else f' (<a href="{esc(x["url"])}" target="_blank" rel="noopener">{esc(place)}</a>)'
    projects, countries = x.get("projects", []), x.get("countries", [])
    known = lib.names.terms if lib else {}
    # Only what the visible words do not already say.
    terms = folded(" ".join(known.get(p, p) for p in projects) + " " + place_text(countries))
    seen = set(folded(x["claim"]).split())
    terms = " ".join(dict.fromkeys(w for w in terms.split() if w not in seen))
    marks = "".join(f' data-{k}="{esc(v)}"' for k, v in (("c", "|".join(countries)), ("t", terms), ("p", projects[0] if len(projects) == 1 else "")) if v)
    return f'<li{marks}><a class="uselink" href="#{esc(x["anchor"])}">{esc(SECTION.get(x["section"], x["section"]))}: {esc(x["claim"])}</a>{source}</li>'


def document_row(d: dict, lib: Library | None = None) -> str:
    """One document as a row of the library. It works without scripts, and lists every use of the document."""
    index = d.get("landing") or d["type"] == "Publisher index"
    order: dict[tuple, list] = {}
    for x in d["claims"]:
        order.setdefault((x["section"], x["anchor"]), []).append(x)
    uses = "".join(claim_item(lib, d, x) for items in order.values() for x in items)
    led = consulted(d)
    if led:
        page = f'p. {led["page"]}' if led["page"] else ""
        title = esc(", ".join(x for x in (led["title"], page, led["section"]) if x))
    elif d["title"]:
        title = esc(d["title"])
    else:
        title = f'<i>Title not recorded.</i> {esc(d.get("described", ""))}'
    facts = [d["type"], d["edition"] if d["edition"] and d["edition"] not in d["title"] else "", f'Covers {d["period"]}' if d["period"] else "", d["language"] if d["language"] not in ("", "English") else "",
             f'Revised {ed.source_date(d["revised"])}' if d["revised"] else "", d["status"]]
    n = len(d["claims"])
    used = f'<details class="uses"><summary>Used in {n} {plural(n, "place", "places")}</summary><ul>{uses}</ul></details>' if uses else ""
    link = f'https://doi.org/{d["doi"]}' if d["doi"] else d["url"]
    fixed = "".join(f' <a href="#rev-{esc(i)}">Subsequent clarification available</a>' for i in d["corrections"])
    lines = []
    if d["title_translation"]:
        lines.append(f'English translation: {esc(d["title_translation"])}')
    if led:
        lines.append(f'Reported by the {esc(led["publisher"])}, citing <a href="{esc(d["original_url"])}" target="_blank" rel="noopener">a page at {esc(evidence_sources.host(d["original_url"]))}</a> that CO2CRC could not read. The entry concerns: {esc(d.get("described", ""))}')
    elif d["discoveries"]:
        lines.append("Found through " + esc("; ".join(found_through(x) for x in d["discoveries"])))
    if d["also"]:
        lines.append("The record also names " + esc(", ".join(d["also"])))
    more_lines = "".join(f'<div class="source-note meta">{x}.</div>' for x in (y.rstrip(".") for y in lines))
    publisher = led["publisher"] if led else d["publisher"]
    # What the document is, and the countries its records concern. The countries and projects of single claims stay with those claims.
    scope = d["countries"] if d["records"] or not d["claims"] else [x for x in d["countries"] if not any(x in y.get("countries", []) for y in d["claims"])]
    own = d["projects"] if d["records"] or not d["claims"] else [x for x in d["projects"] if not any(x in y.get("projects", []) for y in d["claims"])]
    named = folded(" ".join([d["title"], d["title_translation"], d["doi"], *d["aliases"], *own]))
    search = named + " | " + folded(" ".join([d.get("described", ""), publisher, *d["authors"], *d["also"], d["container"], d["edition"], d["published"], place_text(scope), led["title"] if led else ""]))
    more = f' and {len(d["projects"]) - 6} more' if len(d["projects"]) > 6 else ""
    attrs = {"doc": d["id"], "group": GROUP[d["type"]], "publisher": publisher, "project": "|".join(d["projects"]), "scope": "|".join(scope), "year": (d["published"] or (led["title"][-4:] if led else ""))[:4],
             "date": d["published"] if len(d["published"]) == 10 else d["recorded"], "section": "|".join(dict.fromkeys(x["section"] for x in d["claims"])), "s": search}
    opened = "Publisher’s publications index" if index or led else "Open the source"
    places = [ed.REGION.get(x, x) for x in d["countries"]]
    shown = ", ".join(places[:6]) + (f" and {len(places) - 6} more" if len(places) > 6 else "")
    # The archive already lists its own articles, so a document cited only there is read from its archive row.
    return ('<tr class="library-row"' + "".join(f' data-{k}="{esc(v)}"' for k, v in attrs.items() if v) + ">"
            f'<td>{esc(when(d))}</td>'
            f'<td><span class="source-title">{title}</span><div class="source-note">{esc(". ".join(f for f in facts if f))}.{fixed}</div>{more_lines}{used}</td>'
            f'<td>{esc("; ".join(d["projects"][:6]))}{more}</td>'
            f'<td>{esc(shown)}</td>'
            f'<td>{esc("; ".join(d["authors"]) + ", " if d["authors"] else "")}{esc(publisher or "Publisher not recorded")}<br><a href="{esc(led["url"] if led else link)}" target="_blank" rel="noopener">{opened}</a></td></tr>')
