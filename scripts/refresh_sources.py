#!/usr/bin/env python3
"""Fetch the additional data sources, check them, and accept those that pass.

    .venv/bin/python scripts/refresh_sources.py --list
    .venv/bin/python scripts/refresh_sources.py --dry-run                      check everything, change nothing
    .venv/bin/python scripts/refresh_sources.py --source norway-injection      refresh one source
    .venv/bin/python scripts/refresh_sources.py --source edgar-sectors --file ~/Downloads/EDGAR.xlsx

This is the only step that uses the network. The dashboard build reads the accepted files in
dashboard/data/sources/accepted/ and works with every source offline. One failing source never
stops the others, and its accepted values stay in use. Addresses and terms are recorded in
config/authoritative-sources.yml under "datasets".

A source behind a form, a licence or a bot check is never worked around. Download the file by hand
under your own access, then import it with --file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from http.client import HTTPException
from pathlib import Path

import _sources as src

REGISTRY = src.ROOT / "config" / "authoritative-sources.yml"
USER_AGENT = "source-refresh/1.0"
TIMEOUT, ATTEMPTS, PAUSE = 60, 3, 1.0  # seconds, tries, seconds between requests
LOOKBACK_DAYS = 60  # papers are often indexed weeks after publication, so each search overlaps the last


class Unchanged(Exception):
    """The server says the file is the one already accepted."""


def registry() -> dict[str, dict]:
    return {d["id"]: d for d in json.loads(REGISTRY.read_text(encoding="utf-8"))["datasets"]}


def fetch(url: str, body: dict | None = None, known: dict | None = None, opener=urllib.request.urlopen, wait=time.sleep) -> tuple[bytes, dict]:
    """One download with a time limit, a few tries and a conditional request."""
    headers = {"User-Agent": USER_AGENT}
    if body is not None:
        headers["Content-Type"] = "application/json"
    for ours, theirs in (("etag", "If-None-Match"), ("last_modified", "If-Modified-Since")):
        if known and known.get(ours):
            headers[theirs] = known[ours]
    request = urllib.request.Request(url, data=None if body is None else json.dumps(body).encode("utf-8"), headers=headers)
    for attempt in range(1, ATTEMPTS + 1):
        try:
            with opener(request, timeout=TIMEOUT) as answer:
                content = answer.read()
                wait(PAUSE)
                return content, {"etag": answer.headers.get("ETag") or "", "last_modified": answer.headers.get("Last-Modified") or ""}
        except urllib.error.HTTPError as exc:
            if exc.code == 304:
                raise Unchanged from exc
            if exc.code in (401, 403):
                raise src.AccessRestricted(f"HTTP {exc.code}") from exc
            if exc.code not in (429, 500, 502, 503, 504) or attempt == ATTEMPTS:
                raise
            asked = exc.headers.get("Retry-After", "") if exc.headers else ""
            wait(min(60, int(asked)) if asked.isdigit() else 2 ** attempt)
        except (OSError, HTTPException):
            if attempt == ATTEMPTS:
                raise
            wait(2 ** attempt)
    raise OSError("no attempts left")


# ------------------------------------------------- how each source is collected
# Each collector saves files in `folder` and returns (paths for the parser, response details).

def one_file(source: dict, folder: Path, known: dict) -> tuple[list[Path], dict]:
    content, seen = fetch(source["endpoint"], known=known)
    path = folder / source.get("save_as", "download")
    path.write_bytes(content)
    if source.get("member"):
        with zipfile.ZipFile(path) as archive:
            inside = next((n for n in archive.namelist() if n.endswith(source["member"])), None)
            if inside is None:
                raise src.SchemaError(f"{source['member']} is not in the download")
            path = folder / Path(source["member"]).name
            path.write_bytes(archive.read(inside))
    return [path], seen


def award_search(source: dict, folder: Path, known: dict) -> tuple[list[Path], dict]:
    paths = []
    for keyword in source["keywords"]:
        page = 1
        while page <= 10:
            body = {"filters": {"keywords": [keyword], "award_type_codes": ["02", "03", "04", "05"], "agencies": [{"type": "awarding", "tier": "toptier", "name": "Department of Energy"}]},
                    "fields": ["Award ID", "Recipient Name", "Description", "Award Amount", "Total Outlays", "Start Date", "End Date", "Awarding Sub Agency", "generated_internal_id"],
                    "sort": "Award Amount", "order": "desc", "limit": 100, "page": page}
            content, _ = fetch(source["endpoint"], body)
            path = folder / f"{re.sub(r'[^a-z0-9]+', '-', keyword.lower())}-{page}.json"
            path.write_bytes(content)
            paths.append(path)
            if not json.loads(content)["page_metadata"]["hasNext"]:
                break
            page += 1
    return paths, {}


def paper_search(source: dict, folder: Path, known: dict) -> tuple[list[Path], dict]:
    """The key is read only from the environment and never written to a file or a message."""
    key, since = os.environ.get("OPENALEX_API_KEY", ""), (date.today() - timedelta(days=LOOKBACK_DAYS)).isoformat()
    paths = []
    for theme, terms in src.THEMES.items():
        wanted = "|".join(f'"{t}"' for t in terms)
        query = {"filter": f'from_publication_date:{since},title_and_abstract.search:"CO2 storage",title_and_abstract.search:{wanted}', "sort": "publication_date:desc", "per_page": "100",
                 "select": "id,doi,title,publication_date,type,is_retracted,primary_location"}
        if key:
            query["api_key"] = key
        content, _ = fetch(source["endpoint"] + "?" + urllib.parse.urlencode(query))
        path = folder / f"{theme.split()[0].lower()}.json"
        path.write_bytes(content)
        paths.append(path)
    return paths, {}


def sheet_text(path: Path) -> str:
    """Text of a PDF through pdftotext. Without that program the amounts would be lost, so it is required."""
    if not shutil.which("pdftotext"):
        raise src.SchemaError("pdftotext is not installed; project sheets cannot be read")
    return subprocess.run(["pdftotext", "-layout", str(path), "-"], capture_output=True, text=True, timeout=60).stdout


def fund_projects(source: dict, folder: Path, known: dict) -> tuple[list[Path], dict]:
    content, seen = fetch(source["endpoint"], known=known)
    table = folder / "projects.html"
    table.write_bytes(content)
    wanted = [r for r in src.parse_innovation_fund([table])[0] if r["url"].startswith("https://ec.europa.eu/")]

    def sheet(r: dict) -> None:
        try:
            (folder / f"{r['project_number']}.pdf").write_bytes(fetch(r["url"])[0])
        except urllib.error.HTTPError as exc:
            if exc.code != 404:  # a sheet that is not published yet leaves that project's amount blank
                raise

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(sheet, wanted))
    return [table, *sorted(folder.glob("*.pdf"))], seen


COLLECT = {"us-awards": award_search, "research-queue": paper_search, "eu-innovation-fund": fund_projects}


def parse(name: str, paths: list[Path], today: str) -> tuple[list[dict], dict]:
    if name == "eu-innovation-fund":
        return src.parse_innovation_fund(paths[:1], {p.stem: sheet_text(p) for p in paths[1:]})
    if name == "research-queue":
        seen = {r["doi"] or r["openalex_id"]: r["first_seen"] for r in src.load(name)}
        return src.parse_openalex(paths, seen, today)
    return src.DATASETS[name]["parse"](paths)


def refresh(name: str, source: dict, files: list[Path] | None = None, dry_run: bool = False, today: str = "", collect=None) -> dict:
    """One source, start to finish. Every failure is a result with a name, never an exception."""
    today, known = today or date.today().isoformat(), src.manifest().get(name, {})

    def failed(outcome: str, why: object) -> dict:
        if not dry_run:
            src.note(name, {"last_checked": today, "last_outcome": outcome, "last_problem": str(why)[:300]})
        return {"outcome": outcome, "problems": [str(why)[:300]]}

    if not files and source["access"] == "restricted":
        return failed("access restricted", source["import_steps"])
    with tempfile.TemporaryDirectory(prefix="source-refresh-") as scratch:
        try:
            seen: dict = {}
            if not files:
                files, seen = (collect or COLLECT.get(name, one_file))(source, Path(scratch), known)
            digest = hashlib.sha256(b"".join(hashlib.sha256(p.read_bytes()).digest() for p in files)).hexdigest()
            rows, info = parse(name, files, today)
        except Unchanged:
            if not dry_run:
                src.note(name, {"last_checked": today, "last_successful_check": today, "last_outcome": "no change", "last_problem": ""})
            return {"outcome": "no change", "rows": known.get("rows", 0), "added": 0, "revised": []}
        except src.AccessRestricted as exc:
            return failed("access restricted", exc)
        except (src.SchemaError, KeyError, IndexError, zipfile.BadZipFile, json.JSONDecodeError, UnicodeDecodeError) as exc:
            return failed("invalid schema", f"{type(exc).__name__}: {exc}")
        except (OSError, HTTPException, subprocess.SubprocessError) as exc:
            return failed("access failure", f"{type(exc).__name__}: {exc}")
        result = src.offer(name, rows, info, {"file_sha256": digest, **seen}, today, dry_run=dry_run)
    if result["outcome"] in ("no change", "metadata only") and source.get("delay") and source["delay"]["expected"] <= today:
        result.update(outcome="delayed release", problems=[source["delay"]["note"]])
        if not dry_run:
            src.note(name, {"last_outcome": "delayed release", "last_problem": source["delay"]["note"]})
    return result


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--source", action="append", default=[], metavar="ID", help="refresh only this source; may be repeated")
    ap.add_argument("--file", action="append", type=Path, default=[], help="import from a file downloaded by hand; needs exactly one --source")
    ap.add_argument("--dry-run", action="store_true", help="fetch and check, but write nothing")
    ap.add_argument("--list", action="store_true", help="show each source and its accepted version, without using the network")
    args = ap.parse_args()
    known = registry()
    if args.list:
        held = src.manifest()
        for name, source in known.items():
            has = held.get(name, {})
            print(f"{name:20} {source['access']:11} accepted {has.get('accepted') or 'never':10}  latest {has.get('latest_observation') or '-':10}  last check: {has.get('last_outcome') or 'none'}")
        return 0
    unknown = set(args.source) - set(known)
    if unknown:
        ap.error("unknown source: " + ", ".join(sorted(unknown)))
    if args.file and len(args.source) != 1:
        ap.error("--file needs exactly one --source")
    bad = 0
    for name in args.source or known:
        result = refresh(name, known[name], args.file or None, args.dry_run)
        bad += result["outcome"] in ("access failure", "invalid schema", "rejected")
        detail = "; ".join(result.get("problems", [])) or f"{result.get('rows', 0)} rows, {result.get('added', 0):+d}, {len(result.get('revised', []))} revised figures"
        print(f"{name:20} {result['outcome']:18} {detail}")
        for r in result.get("revised", [])[:20]:
            print(f"    revised: {r['record']} {r['column']}: {r['before'] or 'blank'} -> {r['after'] or 'blank'}")
    if args.dry_run:
        print("Dry run: nothing was written.")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
