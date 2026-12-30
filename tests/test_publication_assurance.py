"""Faults found in the December 2026 follow-up review, each with a test that fails if it returns.

The families follow the acceptance table in CCS-PUBLICATION-AND-INTERPRETATION-FOLLOW-UP-PROMPT.md. Values marked as
invented are used only here and never reach the accepted data.
"""

import copy
import html
import json
import re

import pytest

import dashboard_charts as charts
import dashboard_editorial as ed
import dashboard_evidence as ev
import dashboard_figure as fig
import dashboard_findings as find
import publication_checks as checks
import reliability_dashboard as rd
import storage_comparison as sc
from test_dashboard_editorial import build  # noqa: F401
from test_dashboard_followup import simulate  # noqa: F401
from test_publication_readiness import DATA, DAY, _history, brief_of, built, ctx, history_row, newer_gccsi, page, rows, synthetic_2027, visible  # noqa: F401


def register(ctx, annual, partial=None):
    """The storage chart's rows for an invented register."""
    fake = copy.copy(ctx)
    fake.london_annual = [{"year": y, "storage_class": k, "actual_stored_mt": v, "source_project_id": f"x{i}"} for i, (y, k, v) in enumerate(annual)]
    fake.london = copy.deepcopy(ctx.london)
    fake.london["summary"]["incomplete_year"] = {"year": int(partial)} if partial else None
    return fake


def between(page, start, end):
    i = page.index(start)
    return page[i:page.index(end, i)]


# ------------------------------------------------------------- missing values

def test_a_category_without_a_figure_is_empty_and_never_zero(ctx):
    got = {r["year"]: r for r in charts.storage_series(register(ctx, [("1996", "dedicated", "0.07"), ("1996", "eor", ""), ("1997", "dedicated", ""), ("1997", "eor", ""), ("1998", "dedicated", "0"), ("1998", "eor", "2"), ("1999", "dedicated", "0.000004"), ("1999", "eor", "")]))}
    assert got["1996"]["eor"] is None and got["1996"]["total"] == 0.07 and got["1996"]["count"] == 1, "early year with one silent category"
    assert got["1997"]["total"] is None and got["1997"]["count"] == 0 and got["1997"]["coverage"] == "No figure reported", "a year in which nobody reported keeps its place"
    assert got["1998"]["dedicated"] == 0 and got["1998"]["status"]["dedicated"] == "Reported zero" and got["1998"]["counts"]["dedicated"] == 1, "a genuine zero is a figure"
    assert got["1999"]["dedicated"] == 0.000004 and got["1999"]["status"]["dedicated"] == "Reported", "a small amount stays"


def test_the_twenty_eight_empty_cells_are_empty_everywhere(ctx, page):
    rows_ = charts.storage_series(ctx)
    empty = [(r["year"], k) for r in rows_ for k in charts.CLASSES if r[k] is None]
    assert len(empty) == 28 and {y for y, k in empty if k == "eor"} == {"1996", "1997", "1998", "1999"} and ("2025", "associated") in empty
    figure = between(page, 'id="history-storage"', "</figure>")
    assert visible(figure).count(ed.NO_FIGURE) >= 28, "the table says so in every empty cell"
    assert "no figure for 1996–1999" in visible(figure) and "no figure for 1996–2018 and 2025" in visible(figure), "the legend names the gaps"


def test_reported_zeros_and_small_amounts_survive(ctx):
    held = {(r["project_name"].split(" ")[0], str(r["year"])): r["actual_stored_mt"] for r in ctx.london_annual if r["actual_stored_mt"] not in (None, "")}
    snohvit = [v for (n, y), v in held.items() if n.startswith("Sn") and y == "2021"]
    assert snohvit and float(snohvit[0]) == 0
    sleipner = next(float(v) for (n, y), v in held.items() if n.startswith("Sleipner") and y == "2025")
    assert 0 < sleipner < 0.01 and "0.0" not in ev.amount_of({"unit": "CO2", "qualifier": "", "mt": sleipner}) and "5,425 tonnes" in ev.amount_of({"unit": "CO2", "qualifier": "", "mt": sleipner})


def test_a_missing_later_year_is_not_a_closure_or_a_zero(ctx, page):
    qatar = next(r for r in ctx.compared["rows"] if r["source_project_id"] == "london-2026-064")
    assert qatar["earlier_mt"] == 0.61 and qatar["later_mt"] is None and "does not mean that the site closed" in qatar["reason"]
    saved = next(r for r in rows("model/storage-comparison.csv") if r["source_project_id"] == "london-2026-064")
    assert saved["later_mt"] == "" and saved["earlier_mt"] == "0.61"


# ------------------------------------------------- claims that need their qualification

@pytest.mark.parametrize("amount", ["€1.999 billion", "€2.0 billion", "€2 billion", "A$3.27 billion", "A$3.3 billion", "€1,999,000,000"])
def test_the_dutch_amount_needs_its_reporter_in_every_place(ctx, amount):
    bare = f"Netherlands awards {amount} to four CCS projects"
    for markup in (f"<p>{bare}</p>", f"<table><tr><td>{bare}</td></tr></table>", f'<button data-cite="{bare}"></button>', f'<script type="application/json">{json.dumps([{"t": bare}])}</script>'):
        assert checks.claims(ctx, {"funding": markup}), markup
    said = f"<p>The Global CCS Institute reports support of {amount} for four Dutch CCS projects.</p>"
    assert not checks.claims(ctx, {"funding": said})
    linked = f'<p>The Global CCS Institute reports {amount} for four Dutch CCS projects. <a href="https://www.tweedekamer.nl/x">Read original source</a></p>'
    assert checks.claims(ctx, {"funding": linked}), "the letter does not give the amount"


def test_a_caveat_elsewhere_does_not_excuse_a_sentence(ctx):
    assert checks.claims(ctx, {"funding": "<p>The Global CCS Institute compiles subsidy rounds.</p><p>The Netherlands awarded €1.999 billion to four CCS projects.</p>"})


def test_withheld_awards_stay_out_of_totals_and_rankings(page, built):
    assert "1.999" not in brief_of(page) and "€2.0 billion" not in between(page, 'id="funding"', 'id="map"').split("Global CCS Institute")[0]
    dutch = [p for p in built["programmes"] if p.get("jurisdiction", p.get("country", "")) == "Netherlands" and p.get("added_aud")]
    assert not dutch, "no Dutch amount is added to the programme limits"


@pytest.mark.parametrize("wrong", ["Germany commits €5 billion to carbon capture push", "Switzerland awards €41.7 million for the Otelfingen project"])
def test_superseded_headlines_live_only_in_the_corrections(ctx, page, wrong):
    assert checks.claims(ctx, {"archive": f"<p>{wrong}</p>"})
    assert wrong.split(" to ")[0] not in checks.LEDGER.sub("", page).split('id="revisions"')[0]


def test_a_refusal_names_the_claim_its_evidence_and_the_remedy(ctx):
    said = checks.claims(ctx, {"funding": "<p>The Netherlands awarded €1.999 billion to four CCS projects.</p>"})[0]
    for part in ("funding:", "Claim nl-sde-2025", "records 2026-Q3#50", "Evidence: https://", "reported through another source", "Next: "):
        assert part in said


def test_a_checked_page_does_not_verify_an_amount():
    """Reading a page's title and date says nothing about a number in it. Each doubtful amount keeps a state of its own."""
    held = {r["claim_id"]: r for r in rows("curation/claim-reviews.csv")}
    assert held["nl-sde-2025"]["state"] == "reported through another source" and held["de-ccfd-round"]["state"] == held["ch-otelfingen"]["state"] == "conflicting"
    assert {r["state"] for r in held.values()} <= set(find.STATES) and all(r["next_action"] and r["evaluated"] for r in held.values())


# ------------------------------------------------------------------ dates

def test_the_euronews_article_is_one_document_with_two_records(ctx):
    held = [d for d in ctx.library.docs.values() if "euronews.com" in d["url"] and "delay-tactic" in d["url"]]
    assert len(held) == 1
    d = held[0]
    assert d["published"] == "2026-09-09" and set(d["records"]) >= {"2026-09-10#02", "2026-11-26#05"}
    text = json.dumps(d, default=str)
    assert "2026-11-24" in text, "the revision keeps its own date"


def test_a_revised_article_counts_once_in_the_media_sample(page):
    shown = visible(between(page, 'id="social"', 'id="evidence"'))
    assert "Of the 62 media" in shown and "classified 52 as critical, 5 as neutral and 5 as supportive" in shown and "leaves out one record" in shown


# ------------------------------------------------- comparison of measurements

def test_injected_and_stored_amounts_are_never_added(ctx):
    chosen = [r for r in ctx.compared["rows"] if r["in_strict_comparison"]]
    before, after = (sum(r[k] for r in chosen) for k in ("earlier_mt", "later_mt"))
    assert round(100 * (after - before) / before, 1) == -9.3, "the old mixed result, kept as an example of a wrong total"
    with pytest.raises(ValueError, match="different measures"):
        sc.subtotal(chosen)


def test_the_mixed_percentage_is_nowhere_on_the_page(page):
    text = visible(between(page, 'id="storage-comparison"', 'id="deployment-pipeline"' if 'id="deployment-pipeline"' in page else 'id="australia"'))
    assert "9.3%" not in text and "strictly comparable" not in text and "34%" not in text
    assert "−14.5%" in text and "+7.1%" in text and "marked unverified by the operator" in text


def test_quest_keeps_its_two_sources_apart(ctx):
    quest = next(r for r in ctx.compared["rows"] if r["project_name"].startswith("Quest"))
    used = sc.used(quest)
    assert used["direct"] and (used["earlier_mt"], used["later_mt"]) == (1.036, 0.886) and used["difference_mt"] == pytest.approx(-0.150)
    assert (quest["earlier_mt"], quest["later_mt"]) == (1.04, 0.886) and "unverified" in quest["later_quality"].lower()


def test_quest_is_marked_wherever_its_2025_figure_appears(page):
    saved = [m for m in re.findall(r'<script type="application/json"[^>]*-chart">(.*?)</script>', page, re.S) if "0.886" in m]
    assert saved and all("nverified" in m for m in saved), "the saved image carries the mark"
    words = html.unescape(re.sub(r"<[^>]+>", " ", re.sub(r"<script\b.*?</script>", "", page, flags=re.S)))
    found = [m.start() for m in re.finditer(r"0\.886", words)]
    assert found and all("nverified" in words[max(0, i - 600):i + 600] for i in found)
    copied = [v for v in re.findall(r'data-(?:cite|csv)="([^"]*)"', page) if "0.886" in v]
    assert all("nverified" in v for v in copied)


def test_one_project_can_decide_a_small_total():
    t = sc.leave_one_out([("Large", 0.174, 0.199), ("Small", 0.173, 0.172)])
    assert t["difference"] == pytest.approx(0.024) and t["reversed_by"] == ["Large"]
    assert t["members"][1]["without_change"] == pytest.approx(0.025 / 0.174)
    assert sc.leave_one_out([("Only", 1, 2)]) is None, "one project needs no test"
    assert sc.leave_one_out([("a", 1, 2), ("b", 1, 2)])["reversed_by"] == []


def test_a_dominant_project_is_named_on_the_page(ctx, page):
    group = next(g for g in ctx.compared["by_measure"].values() if len(g["ids"]) > 1)
    assert group["sensitivity"]["reversed_by"] == ["Blue Flint CO2 Storage Project"] or len(group["sensitivity"]["reversed_by"]) == 1
    assert "decides the direction of this small total. Without it, the remaining project fell" in visible(page)


def test_the_overlap_of_reports_reconciles(ctx):
    r = ctx.compared
    assert (r["all"]["earlier_count"], r["all"]["later_count"], r["both"]["earlier_count"], r["only_earlier"], r["only_later"]) == (49, 29, 23, 26, 6)
    gone = find.absent(ctx)
    assert round(gone["mt"], 1) == 10.9 and round(gone["gap"], 1) == 7.4 and gone["where"] == "US" and len(gone["rows"]) == 3
    fake = copy.copy(ctx)
    fake.findings = {}
    assert "cannot establish whether global storage rose or fell" in find.storage_trend(fake, charts.storage_series(ctx))["limit"]


# -------------------------------------------------------------- selection

def test_the_order_of_the_file_does_not_choose_the_projects(ctx):
    fake = copy.copy(ctx)
    fake.projects_measured = list(reversed(ctx.projects_measured))
    assert [p["project_id"] for p, _ in ev.featured(fake)] == [p["project_id"] for p, _ in ev.featured(ctx)]


def test_a_tenth_profile_changes_the_count_and_the_words(ctx):
    fake = copy.copy(ctx)
    spare = next(p for p in ctx.projects_measured if p["featured"] != "yes" and any(o["mt"] is not None for o in ev.series(ctx, p)))
    fake.projects_measured = [{**p, "featured": "yes", "display_order": "99", "purpose": "Invented", "selection_reason": "An invented reason", "observation_key": ""} if p is spare else p for p in ctx.projects_measured]
    n = len(ev.featured(ctx))
    assert len(ev.featured(fake)) == n + 1
    words = visible(ev.performance(fake))
    assert f"{ed.count_word(n + 1)} projects".lower() in words.lower() and "An invented reason" in words


def test_a_profile_without_a_figure_leaves_the_charts(ctx, monkeypatch):
    real = ev.series
    monkeypatch.setattr(ev, "series", lambda c, p: [{**o, "mt": None} for o in real(c, p)] if p["project_id"] == "ca-quest" else real(c, p))
    assert "ca-quest" not in [p["project_id"] for p, _ in ev.featured(ctx)]


def test_a_selection_without_a_reason_is_refused(ctx):
    fake = copy.copy(ctx)
    fake.projects_measured = [{**p, "selection_reason": ""} for p in ctx.projects_measured]
    with pytest.raises(ValueError, match="needs a purpose and a reason"):
        ev.featured(fake)


# ---------------------------------------------------------------- finance

def test_the_programme_counts_and_the_added_limits(ctx):
    f = find.programmes(copy.copy(ctx))["inputs"]
    assert (f["monitored"], f["specific"], f["added"]) == (15, 9, 3) and round(f["total_aud"] / 1e9, 1) == 29.4


def awards(ctx, held, scope=None):
    fake = copy.copy(ctx)
    fake.findings = {}
    fake.data = dict(ctx.data)
    fake.data["us-awards"] = copy.copy(ctx.data["us-awards"])
    fake.data["us-awards"].rows = held
    fake.awards = scope or ctx.awards
    return fake


def test_the_earlier_import_still_gives_its_own_result(ctx):
    """The import before 30 December had no balance for the Pelican award. It paired 26 awards and gave 8.8%."""
    import csv
    from pathlib import Path
    with (Path(__file__).parent / "fixtures" / "us-awards-before-pelican.csv").open(encoding="utf-8-sig", newline="") as handle:
        old = find.payments(awards(ctx, list(csv.DictReader(handle))))
    assert old["inputs"]["both"] == 26 and "8.8%" in old["headline"] and len(old["inputs"]["unmatched"]) == 1
    now = find.payments(awards(ctx, ctx.data["us-awards"].rows))
    assert now["inputs"]["both"] == 27 and "8.6%" in now["headline"] and now["inputs"]["zero"] == 4 and now["inputs"]["unknown"] == 1


def test_award_faults_are_refused_or_said(ctx):
    held = ctx.data["us-awards"].rows
    with pytest.raises(ValueError, match="two balances"):
        find.payments(awards(ctx, held + [held[0]]))
    none = find.payments(awards(ctx, [{**r, "obligated_usd": ""} for r in held]))
    assert "cannot yet be compared" in none["headline"] and none["calculation"] == "", "no denominator gives no ratio"
    zero = find.payments(awards(ctx, [{**r, "obligated_usd": "0"} for r in held]))
    assert "%" not in zero["headline"]


def test_the_share_paid_says_how_much_it_depends_on_one_award(ctx):
    f = find.payments(awards(ctx, ctx.data["us-awards"].rows))
    assert "Leaving out any one award moves the share to between 6.4% and 13.0%." in f["calculation"] and "two largest awards hold 67%" in f["calculation"]


# --------------------------------------------------------- future editions

def _growth(ctx, sites, capacity):
    fake = copy.copy(ctx)
    fake.findings = {}
    pair = [{"name": "Operating facilities", "old": 113, "new": sites, "change": (sites - 113) / 113}, {"name": "Annual capture capacity", "old": 68, "new": capacity, "change": (capacity - 68) / 68}]
    return find.growth(fake, pair)


@pytest.mark.parametrize("sites, capacity, words, never", [
    (100, 68, "", "grew much faster"), (113, 68, "did not change", "grew"), (120, 65, "while capture capacity fell", "faster"), (114, 80, "", "facility numbers grew faster")])
def test_the_headline_follows_the_numbers(ctx, sites, capacity, words, never):
    f = _growth(ctx, sites, capacity)
    assert words.lower() in f["headline"].lower() and never not in f["headline"]
    assert ("fell" in f["text"]) == (sites < 113 or capacity < 68)


def test_a_new_register_year_with_better_coverage(ctx):
    year = lambda y, n, mt: [(y, "eor", str(mt))] * n  # noqa: E731
    fake = register(ctx, year("2025", 40, 1) + year("2026", 45, 1), partial="2026")
    fake.findings, fake.compared = {}, {**ctx.compared, "largest_only_earlier": []}
    f = find.storage_trend(fake, charts.storage_series(fake))
    assert "Fewer" not in f["headline"] and "2026 is incomplete" in f["headline"] and "2025 volumes" not in f["assessment"]


def test_a_quiet_later_week_keeps_every_data_period(simulate):  # noqa: F811
    out = visible(simulate("2027-02-06", editions=("2027-01-30",)))
    assert "Japan publishes guidelines" not in out.split("Developments since")[0][:6000]
    assert "113 July 2026" in out and "113 July 2027" not in out and "July 2026 to July 2027" not in out


def test_reviewed_wording_stops_on_its_own_date(simulate):  # noqa: F811
    until = {r["valid_until"] for r in rows("curation/weekly-developments.csv") if r.get("valid_until")}
    assert until and max(until) < "2027-01-09"
    week = between(simulate("2027-01-16", editions=("2027-01-09",)), 'id="week"', 'id="picture"')
    assert "CO₂ mineralisation" not in visible(week)


def test_a_report_never_makes_an_older_event_this_weeks_news(simulate):  # noqa: F811
    """Japan published its guidelines on 25 December. A report of 28 December does not move them into the next week."""
    week = visible(between(simulate("2027-01-02", editions=("2026-12-26",)), 'id="week"', 'id="picture"'))
    assert "27 December 2026 – 2 January 2027" in week and "China consults on carbon credits" in week and "Japan" not in week
    assert "dated earlier and are not counted as this week’s news" in week


def test_an_unknown_layout_keeps_the_accepted_figures_and_says_so(ctx, tmp_path):
    import refresh_sources as refresh
    odd = tmp_path / "awards.json"
    odd.write_text('{"another": "layout"}', encoding="utf-8")
    before = {p.name: p.read_bytes() for p in (DATA / "sources" / "accepted").iterdir()}
    got = refresh.refresh("us-awards", {"access": "open"}, files=[odd], dry_run=True, today="2027-01-04")
    assert got["outcome"] == "invalid schema" and before == {p.name: p.read_bytes() for p in (DATA / "sources" / "accepted").iterdir()}
    fake = copy.copy(ctx)
    fake.data = {**ctx.data, "us-awards": copy.copy(ctx.data["us-awards"])}
    fake.data["us-awards"].status = "invalid schema"
    note = visible(ev.freshness(fake))
    assert "The format cha" in note and "30 December 2026" in note, "the note keeps the date of the figures that are shown"


# ---------------------------------------------- a refused edition changes nothing

def test_a_refused_edition_leaves_the_last_valid_one(tmp_path):
    checks.report({"errors": [], "warnings": ["w"]}, tmp_path)
    kept = (tmp_path / "publication-checks.json").read_bytes()
    with pytest.raises(checks.PublicationError, match="last valid edition was not changed"):
        checks.report({"errors": ["funding: a claim"], "warnings": []}, tmp_path)
    assert (tmp_path / "publication-checks.json").read_bytes() == kept and "a claim" in (tmp_path / checks.REFUSED).read_text()
    checks.report({"errors": [], "warnings": []}, tmp_path)
    assert not (tmp_path / checks.REFUSED).exists()


def test_a_failing_build_writes_neither_page_nor_index(monkeypatch, tmp_path):
    import build_dashboard as bd
    monkeypatch.setattr(bd, "OUT_HTML", str(tmp_path / "index.html"))
    monkeypatch.setattr("sys.argv", ["build_dashboard.py"])
    monkeypatch.setenv("BUILD_DATE", DAY)
    (tmp_path / "index.html").write_text("last valid edition")
    (tmp_path / "data" / "model").mkdir(parents=True)
    monkeypatch.setattr(checks, "signs", lambda page: ["an invented fault"])
    with pytest.raises(checks.PublicationError):
        bd.main()
    assert (tmp_path / "index.html").read_text() == "last valid edition"
    assert sorted(p.name for p in (tmp_path / "data" / "model").iterdir()) == [checks.REFUSED]


# -------------------------------------------------------- charts and saved files

def test_every_chart_says_what_it_shows_on_its_own(page):
    specs = [json.loads(m.replace("<\\/", "</")) for m in re.findall(r'<script type="application/json" id="[^"]+-chart">(.*?)</script>', page, re.S)]
    assert len(specs) >= 15
    names = [s["file"] for s in specs]
    assert len(set(names)) == len(names)
    for s in specs:
        assert s["title"] and s["subtitle"] and s["source"] and s["limit"] and "edition of" in s["by"], s["file"]
        assert re.fullmatch(r"co2crc-ccs-[a-z0-9-]+-edition-\d{4}-\d\d-\d\d", s["file"]), s["file"]
        assert not re.search(r" [.,;:]", s["source"] + s["title"] + s["text"]), s["source"]


@pytest.mark.parametrize("key, text, name", [
    ("history-storage", "London Register, 1996–2025.", "annual-storage-1996-to-2025"), ("performance-au-gorgon-ccs", "financial years 2020–21 to 2025–26.", "gorgon-ccs-au-annual-quantity-2020-21-to-2025-26"), ("pipeline", "Worldwide, July 2026.", "capacity-by-stage-2026"), ("x", "", "x")])
def test_saved_charts_are_named_by_subject_and_period(key, text, name):
    assert fig.saved_as(key, text) == name


def test_principal_findings_are_recorded_with_their_basis():
    held = json.loads((DATA / "model" / "findings.json").read_text(encoding="utf-8"))
    assert {"growth", "unbuilt", "storage", "payments", "programmes", "gorgon"} <= {f["id"] for f in held}
    for f in held:
        assert f["population"] and f["measure"] and f["limit"] and f["use"] and f["state"] in find.STATES, f["id"]


def test_a_time_in_utc_becomes_the_publishers_own_day():
    """Santos published at 23:25 UTC on 19 May 2026, which was the morning of 20 May in Australia."""
    import refresh_evidence_metadata as rm
    assert rm.local_day("2026-05-19T23:25:12+00:00", "www.santos.com") == "2026-05-20"
    assert rm.local_day("2026-06-27T00:05:39.509Z", "www.cbc.ca") == "2026-06-26"
    assert rm.local_day("2026-06-25T08:00:00.000Z", "www.cbc.ca") == "2026-06-25"
    assert rm.local_day("2026-11-24T13:26:53+08:00", "theedgemalaysia.com") == "2026-11-24"  # already local
    assert rm.local_day("2026-11-23T00:00:00.000Z", "example.com.au") == "2026-11-23"  # a day without a time
    assert rm.local_day("2026-12-03T10:57:28+00:00", "carbonherald.com") == "2026-12-03"


def test_two_runs_give_one_page(tmp_path):
    """Python orders sets differently in each run. A list made from an unsorted one would change the page every week."""
    import os
    import shutil
    import subprocess
    import sys
    from concurrent.futures import ThreadPoolExecutor
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def run(seed):
        copy_ = tmp_path / seed
        shutil.copytree(root, copy_, ignore=shutil.ignore_patterns(".git", ".venv", "docs", "node_modules", "*.pdf", "__pycache__"))
        done = subprocess.run([sys.executable, "scripts/build_dashboard.py"], cwd=copy_, capture_output=True, text=True,
                              env={**os.environ, "PYTHONHASHSEED": seed, "BUILD_DATE": DAY, "PYTHONDONTWRITEBYTECODE": "1"})
        assert done.returncode == 0, done.stderr[-600:]
        return (copy_ / "dashboard" / "index.html").read_text(encoding="utf-8")
    with ThreadPoolExecutor(2) as pool:
        first, second = pool.map(run, ("1", "2"))
    assert len(first) > 1_000_000 and first == second


def test_every_main_chart_states_its_unit(page):
    """A chart is often copied without the page around it, so its own scope line or labels must give the unit."""
    for key in re.findall(r'<figure[^>]* id="([\w-]+)"', page):
        text = visible(between(page, f'id="{key}"', "</figure>"))
        assert re.search(r"tonnes|Mt\b|%|\$|facilities|programmes", text), key
    assert "million tonnes of CO" in visible(between(page, 'id="history-storage"', "</figure>"))[:400]


def test_the_award_database_is_cited_by_the_day_of_its_balances(page):
    """The latest date in the award data is the start of an award. It was once printed as the period covered."""
    assert "Period covered: 2026-10-01" not in page
    assert "Balances on 30 December 2026" in page
    assert not re.search(r"Period covered: \d{4}-\d\d", page), "a period is written in words"
