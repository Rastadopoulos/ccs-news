"""Checks on the finished page, run by every build and so by the weekly rebuild.

An error is a claim that the page must not publish, and it stops the build before anything is written. A warning is work
for an editor: something legitimate that the page already states openly, such as a document without a date. Every message
names the place and says what to do. Nothing here uses the network.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import dashboard_editorial as ed
import evidence_sources

DATA = Path(__file__).resolve().parent.parent / "dashboard" / "data"
REFUSED = "publication-refused.json"
REPORT_HOSTS = ("globalccsinstitute.com",)
GONE = re.compile(r"\b(404|410|not found|gone)\b", re.I)
SPAN = re.compile(r"\b((?:19|20)\d\d)–((?:19|20)\d\d)\b")
DIRECTION = re.compile(r"\b(fell|falls|declined|declines|decreased|dropped|shrank|rose|grew|increased)\b", re.I)
CAUTION = re.compile(r"incomplete|apparent|cannot|not measure|does not show|so far", re.I)
WRONG_SIGN = re.compile(r"\b(?:grew|rose|increased?|increases|grows|fell|falls?|decreased?|declined)\b(?:[^.<]{0,20}? by)? (?:about )?[-−]\d", re.I)


class PublicationError(ValueError):
    """The page holds a claim that must be corrected before it is published."""


def attribution(c) -> list[str]:
    """A report that mentions a document is not its publisher. A record that names two bodies jointly keeps both names."""
    out = []
    for d in c.library.docs.values():
        host = evidence_sources.host(d["url"])
        names = [n.strip() for n in re.split(r"[/;|]", d["publisher"] or "") if n.strip()]
        if names and all("Global CCS Institute" in n for n in names) and not host.endswith(REPORT_HOSTS) and "imperial" not in host:
            out.append(f'{d["id"]}: the Global CCS Institute is named as publisher of a page at {host}. Name the publisher of that page in curation/evidence-originals.csv or evidence-documents.csv')
    return out


def anchors(page: str) -> list[str]:
    ids = re.findall(r'\sid="([^"]+)"', re.sub(r"<script\b.*?</script>", "", page, flags=re.S))
    missing = sorted({h for h in re.findall(r'href="#([^"]+)"', page)} - set(ids))
    twice = sorted({i for i in ids if ids.count(i) > 1}) if len(ids) != len(set(ids)) else []
    return ([f"links lead to parts of the page that do not exist: {', '.join(missing[:8])}"] if missing else []) + ([f"these anchors are used twice: {', '.join(twice[:8])}"] if twice else [])


def periods(page: str) -> list[str]:
    """The years in the title of a chart are the years in its citation, and the table under it covers them."""
    out = []
    for key, body in re.findall(r'<figure class="fig" id="([^"]+)">(.*?)</figure>', page, re.S):
        title = ed.reader_text(re.search(r"<figcaption>(.*?)</figcaption>", body, re.S).group(1))  # the finding and the subtitle
        cited = re.search(r'data-cite="([^"]*)"', body)
        spans = set(SPAN.findall(title))
        if cited and spans and spans != set(SPAN.findall(cited.group(1))):
            out.append(f'chart "{key}": its title covers {spans} and its citation covers {set(SPAN.findall(cited.group(1)))}')
        label = re.search(r'<summary aria-label="(Cite [^"]*)"', body)
        named = set(SPAN.findall(label.group(1))) if label else set()
        if spans and named and spans != named:
            out.append(f'chart "{key}": its citation button names {named} and its title covers {spans}')
    return out


def incomplete(c, parts: dict[str, str]) -> list[str]:
    """No sentence may read a trend into a year that is still being reported."""
    partial = c.london["summary"].get("incomplete_year")
    if not partial:
        return []
    out = []
    for name, html in parts.items():
        for block in re.findall(r"<(?:p|li|h3|figcaption)\b[^>]*>(.*?)</(?:p|li|h3|figcaption)>", html, re.S):
            words = ed.reader_text(block)
            for sentence in re.split(r"(?<=[.])\s+", words):
                if str(partial["year"]) in sentence and re.search(r"register|recorded (?:total|volume|storage)|stored", sentence, re.I) and DIRECTION.search(sentence) and not CAUTION.search(words):
                    out.append(f'{name}: "{sentence.strip()[:160]}" reads a change into {partial["year"]}, which is still being reported')
    return out


def displays(c, page: str, brief: str) -> list[str]:
    """One value for each headline measure, wherever it appears."""
    from reliability_dashboard import measures
    out = []
    strip = ed.reader_text(page[page.index('<ul class="four">'):page.index("</ul>", page.index('<ul class="four">'))])
    whole, short = ed.reader_text(page), ed.reader_text(brief)
    for key, k in measures(c).items():
        value = k.get("tight", k["value"])
        if key != "funding" and f'{k["short"]} {value} {k["period"]}' not in strip:
            out.append(f'{key}: the strip does not show {value} for {k["period"]}')
        if k["value"] not in short:
            out.append(f'{key}: the printed brief does not show {k["value"]}')
        if whole.count(k["value"]) < 2:
            out.append(f'{key}: {k["value"]} is not repeated in its detailed section')
    card = re.search(r'id="ccs-country-card".*?</aside>', page, re.S)
    if card:
        text, m = ed.reader_text(card.group(0)), measures(c)
        for key in ("operating", "capacity", "stored", "funding"):
            if m[key].get("tight", m[key]["value"]) not in text:
                out.append(f"{key}: the map summary shows a different value from the overview")
    return out


BLOCK = re.compile(r"<(?:p|li|h[1-6]|figcaption|dd|caption|summary|tr)\b[^>]*>(.*?)</(?:p|li|h[1-6]|figcaption|dd|caption|summary|tr)>", re.S)
ELSEWHERE = re.compile(r'(?:aria-label|data-cite|data-csv|title)="([^"]*)"')


def blocks(html: str) -> list[tuple[str, str]]:
    """(words, markup) of every place where a claim can stand: text, table rows, descriptions, copied references and data for scripts."""
    data = re.findall(r'<script type="application/json"[^>]*>(.*?)</script>', html, re.S)
    bare = re.sub(r"<script\b.*?</script>", "", html, flags=re.S)
    out = [(ed.reader_text(m.group(1)), m.group(0)) for m in BLOCK.finditer(bare)]
    out += [(ed.reader_text(v), v) for v in ELSEWHERE.findall(bare)]

    def walk(x) -> None:
        if isinstance(x, dict):
            if any(isinstance(v, (str, int, float)) for v in x.values()):  # one record is one place
                text = " ".join(str(v) for v in x.values() if isinstance(v, (str, int, float)))
                out.append((ed.reader_text(text), text))
            for v in x.values():
                if isinstance(v, (dict, list)):
                    walk(v)
        elif isinstance(x, list):
            if x and all(isinstance(v, (str, int, float)) or v is None for v in x):
                text = " ".join(str(v) for v in x)
                out.append((ed.reader_text(text), text))
            else:
                for v in x:
                    walk(v)
    for text in data:
        walk(json.loads(text.replace("<\\/", "</")))
    return out


LEDGER = re.compile(r'<tr>(?:(?!</tr>).)*?id="rev-.*?</tr>', re.S)


def remedy(r: dict) -> str:
    """The reviewed claim, what it rests on and what an editor must do."""
    return f'Claim {r["claim_id"]}, records {r["event_ids"] or "none"}. Evidence: {r["sources"] or "none"} ({r["state"]}). Permitted use: {r["permitted_use"]}. Next: {r["next_action"]}'


def claims(c, parts: dict[str, str]) -> list[str]:
    """Statements that were reviewed one by one. Each may stand only with the qualification it needs, wherever it is written.

    The list of corrections quotes the wording that was replaced, so its rows are left out.
    """
    rules = ed.read_csv(DATA / "curation" / "claim-reviews.csv")
    out = []
    for name, html in parts.items():
        found = None
        html = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), html)  # data for scripts may be escaped
        for r in rules:
            pattern = re.compile(r["pattern"], re.I)
            if not pattern.search(ed.reader_text(html)) and not pattern.search(html):
                continue
            found = found or blocks(LEDGER.sub("", html))
            for words, markup in found:
                m = pattern.search(words)
                if not m or (r["about"] and not re.search(r["about"], words, re.I)):
                    continue
                if r["needs"] and not re.search(r["needs"], words, re.I):
                    out.append(f'{name}: "{words[max(0, m.start() - 60):m.end() + 60].strip()}" needs "{r["needs"]}" beside it. {remedy(r)}')
                elif r["never"] and re.search(r["never"], markup, re.I | re.S):
                    out.append(f'{name}: "{words[max(0, m.start() - 60):m.end() + 60].strip()}" is not allowed here. {remedy(r)}')
    return out


def compatible(c) -> list[str]:
    """A subtotal of projects holds one measurement only, and each project in it passed its own check."""
    out = []
    for r in c.compared["rows"]:
        if r["in_strict_comparison"] and (r["record_type"] != "project" or r["earlier_measure"] != r["later_measure"] or not r["later_measure"]):
            out.append(f'storage comparison: {r["project_name"]} is compared with different measurements in the two years')
    counted = [i for group in c.compared["by_measure"].values() for i in group["ids"]]
    if len(counted) != len(set(counted)) or len(counted) != c.compared["compared"]:
        out.append("storage comparison: a project is in more than one subtotal, or in none")
    return out


def signs(page: str) -> list[str]:
    text = ed.reader_text(re.sub(r"<script\b.*?</script>", "", page, flags=re.S))
    return [f'"{m.group(0)}" gives a direction and a contrary sign' for m in WRONG_SIGN.finditer(text)]


def run(c, parts: dict[str, str], brief: str, page: str) -> dict[str, list[str]]:
    import dashboard_opening as opening
    errors = attribution(c) + anchors(page) + periods(page) + incomplete(c, parts) + displays(c, page, brief) + signs(page) + claims(c, {**parts, 'printed brief': brief}) + compatible(c)
    warnings = [f'section {u["section"]}: {u["url"] or "a source"} has {u["problem"]}. Add it to curation/evidence-documents.csv' for u in c.library.unresolved]
    seen = {r["url"]: r["last_outcome"] for r in ed.read_csv(DATA / "evidence" / "page-metadata.csv")} if (DATA / "evidence" / "page-metadata.csv").exists() else {}
    cited = [d for d in c.library.docs.values() if d["claims"]]
    gone = [d["id"] for d in cited if GONE.search(seen.get(d["url"], ""))]
    if gone:
        warnings.append(f"{len(gone)} cited document(s) were not found when last read: {', '.join(gone[:6])}. Look for a new address or an archived copy")
    worldwide = {d["id"] for d in c.library.docs.values() if any(c.crosswalk.get(r, {}).get("geography_scope") == "global" for r in d["records"])}
    local = [x for x in c.library.claims if x["section"] in ("australia", "policy", "map") and not x["countries"] and x["doc_id"] not in worldwide]
    if local:
        warnings.append(f"{len(local)} claim(s) about a place have no country: {'; '.join(x['claim'][:60] for x in local[:3])}. Add the country to the curated row")
    undated = [d["id"] for d in cited if not d["published"]]
    if undated:
        warnings.append(f"{len(undated)} cited document(s) have no publication date, and the page says so. The reasons are in model/evidence-exceptions.csv")
    rough = [i["event_ids"] for i in opening.week_items(c) if not i["reviewed_row"]]
    if rough:
        warnings.append(f"the opening uses unreviewed summaries for {', '.join(rough)}. To add reviewed wording, or to leave an event out, write rows in curation/weekly-developments.csv")
    return {"errors": errors, "warnings": warnings}


def report(found: dict[str, list[str]], folder: Path | None = None) -> None:
    """Prints every message, saves them and stops the build on an error.

    A refused edition must not disturb the last valid one. Its messages go to a file of their own, which the next build
    that passes removes, and the record of the valid edition stays as it was.
    """
    for w in found["warnings"]:
        print(f"  ! publication check: {w}", file=sys.stderr)
    for e in found["errors"]:
        print(f"  ! PUBLICATION ERROR: {e}", file=sys.stderr)
    if folder:
        folder.mkdir(parents=True, exist_ok=True)
        refused = folder / REFUSED
        (refused if found["errors"] else folder / "publication-checks.json").write_text(json.dumps(found, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        if not found["errors"]:
            refused.unlink(missing_ok=True)
    if found["errors"]:
        raise PublicationError(f"{len(found['errors'])} publication error(s). The last valid edition was not changed. " + "; ".join(found["errors"][:3]))
