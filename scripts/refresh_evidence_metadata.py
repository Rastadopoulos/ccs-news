#!/usr/bin/env python3
"""Read the bibliographic details of cited documents from the documents themselves.

    .venv/bin/python scripts/refresh_evidence_metadata.py --dry-run            show what would change, write nothing
    .venv/bin/python scripts/refresh_evidence_metadata.py                      cited documents first, then the rest
    .venv/bin/python scripts/refresh_evidence_metadata.py --cited --limit 20   a small batch
    .venv/bin/python scripts/refresh_evidence_metadata.py --again 90           read pages again after 90 days

The result is dashboard/data/evidence/page-metadata.csv: what each page says about itself, field by field, with the
place on the page it came from and the day it was read. It is a record of observations. It never edits a source
record, a reviewed table or a figure, and reading a page does not mean that anybody checked the claim that rests on it.

Rules. Only public pages are read, one at a time for each site, with a pause. robots.txt is honoured. A refusal, a form,
a bot check, an error page or a redirect to a home page is recorded as such and is never worked around. When a page
cannot be read, the details accepted earlier stay in use. The dashboard build does not call this script.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone
from html import unescape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlsplit
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
INDEX = ROOT / "dashboard" / "data" / "model" / "evidence-documents.csv"
STORE = ROOT / "dashboard" / "data" / "evidence" / "page-metadata.csv"
USER_AGENT = "source-refresh/1.0"
TIMEOUT, PAUSE, MOST = 25, 1.5, 3_000_000  # seconds, seconds between two pages of one site, bytes
COLUMNS = ["url", "final_url", "title", "title_from", "site_name", "site_name_from", "authors", "authors_from", "published", "published_from", "modified", "modified_from", "date_on_page", "language",
           "retrieved", "last_checked", "last_outcome"]
# Records built from a downloaded dataset already carry their own details.
BUILT = ("data-", "us-award-", "eu-if-")
CHALLENGE = re.compile(r"just a moment|attention required|access denied|are you a (robot|human)|verify you are|captcha|request unsuccessful|pardon our interruption|security check|checking your browser", re.I)
MISSING = re.compile(r"\b404\b|page (was )?not (be )?found|not found|page unavailable|no longer available|error \d{3}|seite nicht gefunden|page introuvable", re.I)


class Refused(Exception):
    """The page exists but may not be read automatically."""


class NotTheDocument(Exception):
    """An error page, a home page or a file of another kind."""


# --------------------------------------------------------------- reading a page

class Page(HTMLParser):
    """The details a page gives about itself: meta elements, structured data, the title and the first heading."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.meta, self.blocks, self.heads, self.titles, self.times, self.lang, self._in, self._text = {}, [], [], [], [], "", "", []

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag == "html" and a.get("lang"):
            self.lang = a["lang"]
        elif tag == "time" and a.get("datetime"):
            self.times.append(a["datetime"])
        elif tag == "meta":
            name = (a.get("property") or a.get("name") or a.get("itemprop") or "").strip().lower()
            if name and a.get("content", "").strip():
                self.meta.setdefault(name, []).append(clean(a["content"]))
        elif tag in ("title", "h1") or (tag == "script" and "ld+json" in a.get("type", "").lower()):
            self._in, self._text = tag, []

    def handle_endtag(self, tag):
        if tag != self._in:
            return
        text = "".join(self._text)
        if tag == "script":
            self.blocks.append(text)
        elif clean(text):
            (self.titles if tag == "title" else self.heads).append(clean(text))
        self._in = ""

    def handle_data(self, data):
        if self._in:
            self._text.append(data)


def clean(text: str) -> str:
    return " ".join(unescape(text or "").replace("\u200b", "").split())


def day_of(text: str) -> str:
    """A date as precise as the source gives it. A year stays a year, and an odd format is left out."""
    text = clean(text)
    found = re.match(r"(\d{4})[-/](\d{1,2})[-/](\d{1,2})(?!\d)", text)
    if found:
        y, m, d = (int(x) for x in found.groups())
        try:
            return date(y, m, d).isoformat() if y > 1950 else ""
        except ValueError:
            return ""
    found = re.fullmatch(r"(\d{4})[-/](\d{1,2})", text)
    if found and 1 <= int(found[2]) <= 12:
        return f"{found[1]}-{int(found[2]):02d}"
    return text if re.fullmatch(r"(19|20)\d{2}", text) else ""


# Many sites give their publication time in UTC. For a publisher far from Greenwich that can be the day before or after its own date.
LOCAL = (("spectator.com.au", "Australia/Melbourne"), ("santos.com", "Australia/Adelaide"), ("sg.finance.yahoo.com", "Asia/Singapore"), ("cbc.ca", "America/Toronto"),
         ("theenergymix.com", "America/Toronto"), ("upstreamonline.com", "Europe/London"), (".au", "Australia/Melbourne"), (".nz", "Pacific/Auckland"), (".jp", "Asia/Tokyo"),
         (".sg", "Asia/Singapore"), (".my", "Asia/Kuala_Lumpur"), (".kr", "Asia/Seoul"), (".cn", "Asia/Shanghai"), (".in", "Asia/Kolkata"), (".ca", "America/Toronto"))


def local_day(text: str, host: str) -> str:
    """The publisher's own day for a time given in UTC. Any other value is read as written."""
    found = re.match(r"(\d{4}-\d\d-\d\d)[T ](\d\d:\d\d(?::\d\d)?)(?:\.\d+)?(?:Z|\+00:?00)$", clean(text))
    host = host.lower().split(":")[0]
    zone = next((z for end, z in LOCAL if host == end or host.endswith(end if end.startswith(".") else "." + end)), "")
    if not (found and zone) or found[2].startswith("00:00"):  # midnight stands for a day without a time
        return day_of(text)
    return datetime.fromisoformat(f"{found[1]}T{found[2]}").replace(tzinfo=timezone.utc).astimezone(ZoneInfo(zone)).date().isoformat()


def objects(page: Page) -> list[dict]:
    """Structured data about the article itself. A list, a breadcrumb or a site description is left out."""
    out = []
    def walk(x):
        if isinstance(x, list):
            for i in x:
                walk(i)
        elif isinstance(x, dict):
            kinds = x.get("@type")
            kinds = kinds if isinstance(kinds, list) else [kinds]
            if any(isinstance(k, str) and re.search(r"Article|Report|Posting|Release|GovernmentService|Legislation|Dataset", k) for k in kinds):
                out.append(x)
            walk(x.get("@graph") or [])
    for block in page.blocks:
        try:
            walk(json.loads(block, strict=False))
        except ValueError:
            continue
    return out


def named(value) -> list[str]:
    if isinstance(value, list):
        return [n for v in value for n in named(v)]
    if isinstance(value, dict):
        return named(value.get("name"))
    return [clean(value)] if isinstance(value, str) and clean(value) and not value.startswith("http") else []


def without_site(title: str, site: str) -> str:
    """The heading without the name of the site that some publishers add to it. Nothing else is changed."""
    for mark in (" | ", " - ", " – ", " — ", " :: ", " · "):
        head, found, tail = title.rpartition(mark)
        if found and head and site and (tail.casefold() == site.casefold() or tail.casefold() in site.casefold() and len(tail) > 2 or site.casefold() in tail.casefold()):
            return without_site(head, site)
    return title


def details(html: str, host: str = "") -> dict:
    """What the page says about itself, and where on the page it says so. A missing detail stays blank."""
    page = Page()
    page.feed(html)
    data, out = objects(page), {}

    def first(field: str, *choices) -> None:
        for source, value in choices:
            if value:
                out[field], out[field + "_from"] = value, source
                return
        out[field] = out[field + "_from"] = ""

    def meta(*names):
        return [(n, page.meta[n][0]) for n in names if n in page.meta]
    first("site_name", *meta("og:site_name", "citation_publisher", "dc.publisher", "dcterms.publisher"), ("structured data", next((n for d in data for n in named(d.get("publisher"))), "")), *meta("application-name"))
    trim = lambda pairs: [(s, without_site(v, out["site_name"])) for s, v in pairs]  # noqa: E731
    # A heading shared with the social title is the surest. Many pages use h1 for the logo, so h1 alone comes last.
    social = trim(meta("citation_title", "og:title"))
    agreed = next((h for h in page.heads if any(alike(h, v) for _, v in social)), "")
    first("title", ("page heading", agreed), *social, ("structured data", next((clean(d["headline"]) for d in data if isinstance(d.get("headline"), str)), "")), *trim(meta("dc.title", "dcterms.title", "twitter:title")),
          ("page heading", page.heads[0] if len(page.heads) == 1 else ""), ("title element", without_site(page.titles[0], out["site_name"]) if page.titles else ""))
    dates = lambda key: next((local_day(d[key], host) for d in data if isinstance(d.get(key), str) and local_day(d[key], host)), "")  # noqa: E731
    first("published", *[(s, local_day(v, host)) for s, v in meta("citation_publication_date", "citation_online_date", "article:published_time", "dc.date.issued", "dcterms.issued", "dcterms.date", "dc.date", "date", "publishdate", "publish-date",
                                                          "pubdate", "parsely-pub-date", "sailthru.date", "datepublished")], ("structured data", dates("datePublished")))
    first("modified", *[(s, local_day(v, host)) for s, v in meta("article:modified_time", "dcterms.modified", "og:updated_time", "last-modified")], ("structured data", dates("dateModified")))
    writers = page.meta.get("citation_author") or []
    first("authors", ("citation_author", "|".join(writers)), ("structured data", "|".join(dict.fromkeys(n for d in data for n in named(d.get("author"))))), *meta("author"))
    out["language"] = page.lang.strip()
    # The first marked date can belong to an event or to another article. It is kept for a reviewer and never used by itself.
    out["date_on_page"] = next((day_of(t) for t in page.times if day_of(t)), "")
    return out


def alike(a: str, b: str) -> bool:
    fold = lambda t: re.sub(r"\W+", "", t).casefold()  # noqa: E731
    return bool(fold(a)) and fold(a) == fold(b)


def check(found: dict, asked: str, final: str, text: str) -> None:
    """Stops when what came back is not the document that was asked for."""
    title, a, b = found.get("title", ""), urlsplit(asked), urlsplit(final)
    if CHALLENGE.search(title) or (len(text) < 9000 and CHALLENGE.search(text)):
        raise Refused("bot check")
    if not title:
        raise NotTheDocument("no title on the page")
    if MISSING.search(title):
        raise NotTheDocument("error page")
    if a.path.strip("/") and not b.path.strip("/"):
        raise NotTheDocument("redirected to the home page")
    if re.search(r"(^|/)(login|signin|sso|subscribe|error)(/|$|\.)", b.path, re.I) and not re.search(r"(login|signin|sso|subscribe|error)", a.path, re.I):
        raise NotTheDocument("redirected to a sign-in or error page")


class Reader:
    """Reads pages of one site, politely. One reader is never shared between two threads."""

    def __init__(self, opener=urllib.request.urlopen, wait=time.sleep) -> None:
        self.opener, self.wait, self.rules = opener, wait, {}

    def get(self, url: str) -> tuple[bytes, str, str]:
        p = urlsplit(url)
        safe = p._replace(path=quote(p.path, safe="/%:@!$&'()*+,;=~-._"), query=quote(p.query, safe="=&%:/?@!$'()*+,;~-._")).geturl()
        request = urllib.request.Request(safe.split("#")[0], headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})
        with self.opener(request, timeout=TIMEOUT) as answer:
            return answer.read(MOST), answer.geturl(), answer.headers.get("Content-Type") or ""

    def allowed(self, url: str) -> bool:
        p = urlsplit(url)
        if p.netloc not in self.rules:
            rules = urllib.robotparser.RobotFileParser()
            try:
                body, _, kind = self.get(f"{p.scheme}://{p.netloc}/robots.txt")
                rules.parse([] if "html" in kind else body.decode("utf-8", "replace").splitlines())
            except (OSError, ValueError):  # no rules published, or none that can be read
                rules.parse([])
            self.rules[p.netloc] = rules
            self.wait(PAUSE)
        return self.rules[p.netloc].can_fetch(USER_AGENT, url)

    def read(self, url: str) -> dict:
        """One page. Every failure is an outcome with a name, never an exception."""
        try:
            if not self.allowed(url):
                return {"last_outcome": "not permitted by robots.txt"}
            for attempt in (1, 2):
                try:
                    body, final, kind = self.get(url)
                    break
                except urllib.error.HTTPError as exc:
                    if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                        raise
                    asked = (exc.headers or {}).get("Retry-After", "")
                    self.wait(min(30, int(asked)) if asked.isdigit() else 5)
            if "html" not in kind.lower():
                return {"last_outcome": "not a web page: " + (kind.split(";")[0] or "unknown type")}
            coded = re.search(r"charset=[\"']?([\w-]+)", kind) or re.search(r"charset=[\"']?([\w-]+)", body[:3000].decode("ascii", "replace"))
            text = body.decode(coded[1] if coded else "utf-8", "replace")
            found = details(text, urlsplit(final).netloc)
            check(found, url, final, text)
            return {**found, "final_url": "" if final.split("#")[0].rstrip("/") == url.split("#")[0].rstrip("/") else final, "last_outcome": "read"}
        except Refused as exc:
            return {"last_outcome": f"refused: {exc}"}
        except NotTheDocument as exc:
            return {"last_outcome": f"not the document: {exc}"}
        except urllib.error.HTTPError as exc:
            return {"last_outcome": ("refused: " if exc.code in (401, 402, 403, 451) else "not the document: " if exc.code in (404, 410) else "failed: ") + f"HTTP {exc.code}"}
        except (OSError, ValueError, LookupError, AssertionError) as exc:
            return {"last_outcome": f"failed: {type(exc).__name__}"}
        finally:
            self.wait(PAUSE)


# --------------------------------------------------------------- the store

def stored(path: Path = STORE) -> dict[str, dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as handle:
        return {r["url"]: r for r in csv.DictReader(handle)}


def merge(old: dict | None, url: str, new: dict, today: str) -> dict:
    """The new observation, or the accepted one with the failed attempt noted beside it."""
    if new["last_outcome"] == "read":
        return {**{k: "" for k in COLUMNS}, **{k: v for k, v in new.items() if k in COLUMNS}, "url": url, "retrieved": today, "last_checked": today}
    return {**{k: "" for k in COLUMNS}, **(old or {}), "url": url, "last_checked": today, "last_outcome": new["last_outcome"]}


def write(rows: dict[str, dict], path: Path = STORE) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8", newline="") as handle:
        out = csv.DictWriter(handle, COLUMNS, lineterminator="\n")
        out.writeheader()
        out.writerows(rows[k] for k in sorted(rows))
    temporary.replace(path)


GROUP_ORDER = ("Government and regulator sources", "Operator and company sources", "Research papers", "Reports and technical papers", "Datasets and registers", "News and industry sources")


def wanted(index: Path = INDEX) -> list[dict]:
    """Documents to read, in order of priority: cited first, then official, operator, research and other items."""
    with index.open(encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.DictReader(handle) if r["url"].startswith("http") and not r["doc_id"].startswith(BUILT)]
    return sorted(rows, key=lambda r: (r["claims"] == "0", GROUP_ORDER.index(r["group"]) if r["group"] in GROUP_ORDER else 9, r["doc_id"]))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="read pages and show the differences, but write nothing")
    ap.add_argument("--cited", action="store_true", help="only documents that support something on the page")
    ap.add_argument("--limit", type=int, default=0, help="stop after this many pages")
    ap.add_argument("--again", type=int, default=0, metavar="DAYS", help="also read pages last checked at least this many days ago")
    ap.add_argument("--match", default="", help="only addresses that contain this text")
    args = ap.parse_args()
    today, held = date.today().isoformat(), stored()
    before = (date.today() - timedelta(days=args.again)).isoformat() if args.again else ""
    queue = [r["url"].split("#")[0] for r in wanted() if (r["claims"] != "0" or not args.cited) and args.match in r["url"]]
    # A page already checked is skipped, so an interrupted run continues where it stopped.
    queue = [u for u in dict.fromkeys(queue) if u not in held or (before and held[u]["last_checked"] <= before)]
    queue = queue[:args.limit] if args.limit else queue
    sites: dict[str, list[str]] = {}
    for url in queue:
        sites.setdefault(urlsplit(url).netloc.lower().replace("www.", "", 1), []).append(url)

    def site(urls: list[str]) -> list[tuple[str, dict]]:
        reader = Reader()
        return [(u, reader.read(u)) for u in urls]

    done = 0
    with ThreadPoolExecutor(max_workers=12) as pool:
        for batch in pool.map(site, sites.values()):
            for url, new in batch:
                old, row = held.get(url), merge(held.get(url), url, new, today)
                if args.dry_run:
                    for k in ("title", "site_name", "published", "language"):
                        if row[k] != (old or {}).get(k, ""):
                            print(f"{url}\n    {k}: {(old or {}).get(k) or 'blank'} -> {row[k] or 'blank'}")
                held[url] = row
                done += 1
            if not args.dry_run:
                write(held)
    outcomes: dict[str, int] = {}
    for url in queue:
        kind = held[url]["last_outcome"].split(":")[0]
        outcomes[kind] = outcomes.get(kind, 0) + 1
    print(f"{done} pages checked. " + ", ".join(f"{k} {v}" for k, v in sorted(outcomes.items())) + (". Dry run: nothing was written." if args.dry_run else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
