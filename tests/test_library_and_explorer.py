"""The evidence index, citations, charts, the week's developments and the country explorer."""

import copy
import csv
import io
import json
import re
import shutil
import subprocess
from collections import Counter

import pytest

import build_dashboard as bd
import dashboard_charts as charts
import dashboard_design as design
import dashboard_editorial as ed
import dashboard_explorer as explorer
import dashboard_library as library
import dashboard_opening as opening
import reliability_dashboard as rd
from test_dashboard_editorial import ROOT, build, rows, section  # noqa: F401
from test_dashboard_followup import EDITION, HOLIDAY, archive, day, embedded, item, linked, simulate  # noqa: F401

NODE = pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")


@pytest.fixture(scope="module")
def page():
    return (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def december(build):
    """The edition of 30 December 2026, whose reviewed wording and week are fixed."""
    return build("2026-12-30")


@pytest.fixture(scope="module")
def c():
    from build_reliability_model import compute
    fresh, _, _ = bd.load_records(bd.load_fx()[0], EDITION)
    return rd.load_context(fresh, EDITION, compute(EDITION))


@pytest.fixture(scope="module")
def listed(page):
    return {d["id"]: d for d in embedded(page, "library-data")}


def figure(page, key):
    start = page.index(f'<figure class="fig" id="{key}">')
    return page[start:page.index("</figure>", start)]


def exported(page, key):
    return json.loads(re.search(rf'id="{key}-data">(.*?)</script>', page, re.S).group(1))


# ------------------------------------------------------- the evidence index

def test_every_document_has_one_identity_and_every_link_has_a_document(page, listed):
    report = json.loads((ROOT / "dashboard/data/model/evidence-report.json").read_text(encoding="utf-8"))
    assert report["edition"] == EDITION and report["unresolved_links"] == [] and report["cited_without_reviewed_entry"] == []
    documents = list(csv.DictReader((ROOT / "dashboard/data/model/evidence-documents.csv").open(encoding="utf-8")))
    links = list(csv.DictReader((ROOT / "dashboard/data/model/evidence-links.csv").open(encoding="utf-8")))
    ids = [d["doc_id"] for d in documents]
    assert len(ids) == len(set(ids)) == report["documents"] == len(listed) and set(ids) == set(listed)
    assert {x["doc_id"] for x in links} <= set(ids) and len(links) == report["claims"]
    anchors = set(re.findall(r'\bid="([^"]+)"', page))
    assert {x["anchor"] for x in links} <= anchors, "a claim points to a place that is not on the page"
    dois = [d["doi"].lower() for d in documents if d["doi"]]
    assert len(dois) == len(set(dois)), "one DOI is one document"


def test_the_index_adds_nothing_to_the_archive_or_the_totals(page, c):
    assert page.count('class="evidence-row"') == len(c.fresh) == c.model["reconciliation"]["global_events"]
    before = copy.deepcopy((c.model, c.programmes, [dict(r) for r in c.fresh]))
    again = library.Library(c)
    again.add("https://example.org/report.pdf#page=3", "funding", "funding-programmes", "Invented A$900 billion", "p. 3", "Example")
    assert (c.model, c.programmes, [dict(r) for r in c.fresh]) == before


def test_pages_of_one_report_are_places_and_editions_stay_apart(c, listed):
    lib = c.library
    chevron = lib.find("https://australia.chevron.com/-/media/australia/our-businesses/documents/gorgon-and-jansz-feed-gas-pipeline-environmental-performance-report-2026.pdf#page=10")
    assert chevron["id"] == "chevron-epr-2026" and chevron["published"] == "2026-11-09"
    assert {x["viewer_page"] for x in chevron["claims"]} >= {"10", "89"}
    five_year = next(d for d in lib.docs.values() if d["title"].startswith("Five-year Environmental Performance Report"))
    assert five_year["id"] != chevron["id"]
    names = [d["title"] for d in lib.docs.values() if d["title"].startswith("Global Status of CCS")]
    assert any("2025" in n for n in names) and any("2026" in n for n in names)


@pytest.mark.parametrize("url, same", [
    ("https://doi.org/10.1016/j.jgsce.2026.205985", "https://dx.doi.org/10.1016/J.JGSCE.2026.205985"), ("https://example.org/a.pdf#page=3", "https://example.org/a.pdf#page=9"),
    ("http://www.example.org/a/?utm_source=x", "https://example.org/a")])
def test_one_document_has_one_address(url, same):
    assert library.identity(url) == library.identity(same)


def test_a_shared_agency_address_never_merges_documents():
    assert library.identity("https://example.org/reports/2025") != library.identity("https://example.org/reports/2026")
    assert library.identity("https://example.org/r?id=1") != library.identity("https://example.org/r?id=2")


@pytest.mark.parametrize("url", ["javascript:alert(1)", "data:text/html,x", "file:///etc/passwd", "", "/reports/1"])
def test_only_web_addresses_become_links(url):
    assert not library.safe_link(url)


def test_document_text_is_escaped(c):
    lib = library.Library(c)
    doc = lib._new("test-doc", type="Report", publisher='A "B" <b>', title="<script>alert(1)</script>", url="https://example.org/x", published="2026")
    doc["claims"].append({"section": "funding", "anchor": "funding", "claim": "<img src=x>", "locator": "", "viewer_page": "", "url": "https://example.org/x", "calculation": "", "doc_id": "test-doc"})
    row = library.document_row(doc)
    assert "<script>" not in row and "<img" not in row and "&lt;script&gt;" in row


def words_in(page, text):
    """Documents whose searchable text holds every word, folded as the page folds it."""
    found = {}
    for attrs in re.findall(r'<tr class="library-row"([^>]*)>', page):
        words = re.search(r'data-s="([^"]*)"', attrs).group(1)
        if all(w in words for w in library.folded(text).split()):
            found[re.search(r'data-doc="([^"]*)"', attrs).group(1)] = attrs
    return found


@pytest.mark.parametrize("search, publisher, title", [
    ("Gorgon", "Chevron Australia", "Environmental Performance Report 2026"), ("chevron GORGON", "Chevron Australia", "Environmental Performance Report 2026"),
    ("Moomba", "Santos", "Third Quarter Report 2026"), ("Moomba", "Beach Energy", "Annual Report 2026"), ("Northern Lights", "Gassnova", ""),
    ("London Register", "Imperial College London", "London Register"), ("10.5281/zenodo.23400216", "Imperial College London", "London Register"),
    ("Bayanov", "Bayanov", ""), ("10.1016/j.jgsce.2026.205985", "Bayanov", "")])
def test_the_library_finds_the_documents_behind_the_page(page, listed, search, publisher, title):
    hits = [listed[i] for i in words_in(page, search)]
    assert [d for d in hits if publisher in d["pb"] and title in d.get("ti", "")], [d.get("ti") for d in hits]


def test_gorgon_leads_to_the_figure_and_the_printed_page(page):
    row = re.search(r'<tr class="library-row" data-doc="chevron-epr-2026".*?</tr>', page, re.S).group(0)
    assert 'href="#site-au-gorgon-ccs"' in row and "p. 83" in row and "PDF page 89" in row and "#page=89" in row
    profile = page[page.index('id="site-au-gorgon-ccs"'):page.index('id="site-au-moomba-ccs"')]
    assert "1.46 Mt CO₂e" in profile and "#page=89" in profile
    moomba = page[page.index('id="site-au-moomba-ccs"'):page.index("Complete source table for 2 facilities")]
    assert "#page=14" in moomba and "Approximately 1.3 Mt CO₂e" in moomba and "1.30 Mt" not in page and "Beach Energy, Annual Report 2026, p. 23" in moomba


def test_search_folds_subscripts_accents_case_and_punctuation():
    assert library.folded("CO₂-Storage") == library.folded("co2 storage") and library.folded("Snøhvit, Årsregnskap") == library.folded("snøhvit arsregnskap")


def test_missing_titles_are_said_and_never_invented(page, listed):
    blank = [d for d in listed.values() if not d.get("ti")]
    assert blank and all("[Title not recorded]" in d["ci"] for d in blank)
    assert "Title not recorded." in section(page, "evidence")


def test_counts_are_explained_and_views_are_separate(page, listed):
    text = section(page, "evidence")
    report = json.loads((ROOT / "dashboard/data/model/evidence-report.json").read_text(encoding="utf-8"))
    assert f"{report['documents_cited_in_sections']:,}" in text.split('class="evidence-row"')[0]
    assert f"All evidence lists {len(listed):,} separate documents" in text and 'data-library="all" aria-pressed="true"' in text and 'data-library="archive" aria-pressed="false"' in text
    script = page[page.index("var filters=document.getElementById('evidence-filters')"):]
    assert "downloads.forEach(function(b){b.disabled=!found.length;})" in script and "if(!found.length) return;" in script, "no result must never save the whole library"
    for name in ("group", "publisher", "project", "region", "year", "section", "time", "lifecycle", "sector", "component", "source"):
        assert f'<select name="{name}">' in text, name


def test_a_trial_build_does_not_change_the_project(simulate):
    model = ROOT / "dashboard" / "data" / "model"
    before = {p.name: p.read_bytes() for p in model.glob("evidence-*")}
    simulate("2027-02-06")
    assert before and {p.name: p.read_bytes() for p in model.glob("evidence-*")} == before


# ------------------------------------------------------------------ citations

def test_citations_name_the_title_the_place_and_the_day_it_was_read(page):
    cites = re.findall(r'data-cite="([^"]*)">Cite the underlying evidence', page)
    gorgon = next(x for x in cites if "1456124 ÷ 5545286 = 26.3%" in x)
    assert "Chevron Australia (2026). Gorgon and Jansz Feed Gas Pipeline: Environmental Performance Report 2026" in gorgon and "p. 83" in gorgon and "Accessed 30 December 2026" in gorgon
    assert not [x for x in cites if ".. " in x or "None" in x]
    growth = next(x for x in cites if "(113 − 77) ÷ 77" in x)
    assert "46.7532%" in growth and "6.25%" in growth and "Global Status of CCS 2025" in growth and "Global Status of CCS 2026" in growth
    own = re.findall(r'data-cite="([^"]*)">Cite this dashboard', page)
    assert own and all(x.startswith(f"CO2CRC ({EDITION[:4]}). Global Carbon Capture and Storage Monitor. {ed.long_date(EDITION)} edition.") and not x.endswith("..") for x in own)


def references(page, documents, kind):
    script = page[page.index("/*citations*/"):page.index("/*end citations*/")]
    run = subprocess.run(["node", "-e", script + f"\nconst d={json.dumps(documents)};process.stdout.write(JSON.stringify(d.map({kind})));"], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr
    return json.loads(run.stdout)


@NODE
def test_every_document_makes_one_balanced_bibtex_entry(page, listed):
    entries = references(page, list(listed.values()), "bibtex")
    names = [re.match(r"@(article|techreport|inproceedings|misc)\{([^,\s]+),\n", e).group(2) for e in entries]
    assert names == list(listed) and len(names) == len(set(names))
    for e in entries:
        plain = re.sub(r"\\.", "", e)
        assert plain.count("{") == plain.count("}") and "  title = {" in e, e
        assert not re.search(r"(?<!\\)[&%$#_]", re.sub(r"  (url|doi) = .*", "", e.split(",\n", 1)[1])), e
    paper = next(e for e in entries if "10.1016/j.jgsce.2026.205985" in e)
    assert paper.startswith("@article{") and "author = {Bayanov and " in paper


@NODE
def test_every_document_makes_one_complete_ris_entry(page, listed):
    entries = references(page, list(listed.values()), "ris")
    assert len(entries) == len(listed)
    for e, d in zip(entries, listed.values()):
        lines = [x for x in e.splitlines() if x]
        assert re.match(r"TY  - [A-Z]+$", lines[0]) and lines[-1].startswith("ER  -") and sum(x.startswith("TY  - ") for x in lines) == 1
        assert all(re.match(r"[A-Z][A-Z0-9]  - ", x) or x.startswith("ER  -") for x in lines), e
        assert f"ID  - {d['id']}" in lines
        # A date that is not recorded is left out.
        assert any(x.startswith("PY  - ") for x in lines) == bool(d.get("dt"))


# --------------------------------------------------------------------- charts

@pytest.mark.parametrize("key", ["history", "history-pipeline", "history-storage", "pipeline", "emissions-chart", "composition"])
def test_a_chart_its_table_and_its_download_hold_the_same_rows(page, key):
    part, data = figure(page, key), exported(page, key)
    drawn = [[ed.reader_text(x).strip() for x in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)] for r in re.findall(r"<tr[^>]*>(.*?)</tr>", re.search(r"<tbody>(.*?)</tbody>", part, re.S).group(1), re.S)]
    assert len(drawn) == len(data) - 1 and f"View data ({len(drawn)} rows)" in part
    for shown, saved in zip(drawn, data[1:]):
        assert shown[0] == str(saved[0])
        if key == "history-storage":  # the download adds a count and a status for each category
            named = dict(zip(data[0], saved))
            saved = [named[k] if named[k] != "" else named[k.replace("(Mt)", "").strip() + ": status"] for k in ("Year", "Enhanced oil recovery (Mt)", "Dedicated storage (Mt)", "Associated storage (Mt)", "Reported total (Mt)", "Entries with a figure", "Status")]
            assert all((a == "No figure reported") == (b == "No figure reported") for a, b in zip(shown, saved)), (shown, saved)
        for a, b in zip(shown[1:], saved[1:]):
            x, y = ed.as_number(a.rstrip("%")), ed.as_number(b)
            if x is not None and y is not None:
                assert x == pytest.approx(y, abs=0.0051 if key != "composition" else 0.051), (key, shown, saved)
    assert re.search(r'role="img"[^>]* aria-label="|aria-label="[^>]* role="img"', part) and "Source:" in part and ">Cite</summary>" in part and "Download CSV" in part


def test_the_history_joins_only_like_with_like(c, page):
    for period in ("2024", "2025", "2026"):
        now = charts.stages(c, period)
        total = next(r for r in c.history if r["series"] == "all-stages" and r["period"] == period)
        assert sum(float(r["capacity_mtpa"]) for r in now.values()) == float(total["capacity_mtpa"]), period
    assert not charts.stages(c, "2020") and "2020" not in figure(page, "history")
    said = ed.reader_text(figure(page, "history"))
    assert "The 2023 report counted 41 operating facilities with 49 Mt/year" in said and "so 2023 is not joined to this series" in said
    # The reading of three points compares growth as well as totals, and says nothing about acceleration that they cannot show.
    whole = ed.reader_text(page)
    assert "deployment is accelerating" not in whole.replace("establish that deployment is accelerating", "").replace("that deployment is accelerating or slowing", "")


def test_a_year_without_a_value_is_not_zero_and_a_partial_year_is_marked(c, page):
    fake = copy.copy(c)
    fake.london_annual = [{**r, "actual_stored_mt": ""} if r["year"] == "2010" else r for r in c.london_annual]
    blank = next(r for r in charts.storage_series(fake) if r["year"] == "2010")
    assert blank["count"] == 0 and next(r for r in charts.storage_series(c) if r["year"] == "2010")["count"] == 10
    last, partial = charts.storage_series(c)[-2:]
    assert (last["year"], last["count"], str(ed.rounded(last["total"], 1)), last["provisional"]) == ("2024", 49, "43.6", False)
    assert (partial["year"], partial["count"], str(ed.rounded(partial["total"], 1)), partial["provisional"]) == ("2025", 29, "36.2", True)
    part = figure(page, "history-storage")
    said = ed.reader_text(part)
    assert "36.2 million tonnes from 29 entries for 2025, compared with 43.6 million tonnes from 49 entries for 2024." in said
    assert "We cannot establish whether global storage rose or fell. Reporting for 2025 is incomplete." in said and "Fewer entries reported storage for 2025, obscuring the global trend." in said
    assert not re.search(r"\d%", said.split("View data")[0]), "no percentage suggests a trend"
    assert part.count('class="f-part"') >= 2 and '["2025"' in part and '"Reporting incomplete"' in part
    assert all(b in part for b in ('data-years="5"', 'data-years="10"', 'data-years="0"')) and "data-years" not in figure(page, "history")


def test_the_pipeline_share_and_its_limits(page, c):
    said = ed.reader_text(figure(page, "pipeline"))
    assert "Three-quarters of identified capture capacity had yet to reach construction." in said and "Operating facilities account for about 13%." in said
    assert "398 million tonnes were still in early or advanced development" in said and "not probabilities of completion" in said and "522 million tonnes per year" in said and "(253 + 145) ÷ 522 = 76.2%" in figure(page, "pipeline")
    other = copy.copy(c)
    other.history = [{**r, "capacity_mtpa": "999"} if r["series"] == "early" and r["period"] == "2026" else r for r in c.history]
    assert charts.pipeline(other) == "", "stages that do not add up to the published total are not drawn"


def test_a_projection_never_becomes_an_observation_at_new_year(c):
    later = copy.copy(c)
    later.build_date = "2027-03-06"
    from dashboard_evidence import scale_rows
    assert c.data["carbon-budget"].entry["latest_observation"] == scale_rows(later)[1]["year"], "the last row of a budget is a projection"


def test_emission_shares_use_the_unrounded_total_and_one_scale(page):
    part = figure(page, "emissions-chart")
    said, data = ed.reader_text(part), exported(page, "emissions-chart")
    assert all(x in said for x in ("0.17%", "0.32%", "1.34%", "never added", "39.0 billion tonnes is", "biomass or from the air"))
    assert "Operating capacity of 68 million tonnes per year was equivalent in scale to 0.17% of annual emissions." in said and "do not measure actual capture or emissions avoided" in said
    shares = {r[0]: float(r[2]) for r in data[1:]}
    assert len(shares) == 3 and part.count('class="hrow"') == 3
    widths = [float(x) for x in re.findall(r'style="width:([\d.]+)%', part)]
    assert max(widths) == 100 and widths[0] / 100 == pytest.approx(shares["Operating"] / max(shares.values()), abs=0.001)


def test_recorded_storage_is_split_without_claiming_permanence(page):
    said = ed.reader_text(figure(page, "composition"))
    assert "London Register, cumulative reported CO₂ volumes by storage category, 1996–2025." in said and "Enhanced oil recovery accounts for about four-fifths of historical recorded volumes." in said
    for words in ("347.2 Mt (82.3%)", "70.9 Mt (16.8%)", "3.7 Mt (0.9%)", "421.7 million tonnes", "70 entries include one company total", "recycled CO₂", "reported net and others gross", "2025 is incomplete",
                  "CO2CRC divided the register’s geological storage into two", "not independently verified permanent storage"):
        assert words in said, words


def test_finance_separates_limits_awards_payments_and_company_costs(page):
    text = ed.reader_text(section(page, "funding"))
    assert "Three programmes disclose separate CCS funding limits totalling A$29.4 billion." in text and "These are multi-year ceilings. The total cannot establish how much funding remains available or how much has reached projects." in text
    panels = page[page.index('<div class="panels">'):page.index("How the four measures differ")]
    assert [ed.reader_text(h).strip() for h in re.findall(r"<h3>(.*?)</h3>", panels)] == ["Programme limits", "Awarded or contracted", "Paid", "Commercial project costs"]
    assert "unknown, not zero" in panels


# ------------------------------------------------------- the week and the period

def test_the_week_is_seven_days_and_independent_of_the_other_periods(december):
    assert ed.news_week("2026-12-30") == {**ed.news_week("2026-12-30"), "start": "2026-12-24", "end": "2026-12-30"}
    assert opening.day_range("2026-12-24", "2026-12-30") == "24–30 December 2026"
    assert opening.day_range("2026-12-28", "2027-01-03") == "28 December 2026 – 3 January 2027" and opening.day_range("2026-11-28", "2026-12-04") == "28 November – 4 December 2026"
    assert "The last archived board edition is dated 24 October 2026. This section covers the 67 days after it, from 25 October 2026 to 30 December 2026." in december
    week = ed.reader_text(december[december.index('<section class="week"'):december.index('<section class="picture')])
    assert "24–30 December 2026" in week and "Published 25 December · Recorded by CO2CRC 29 December" in week.replace(" and ", " · ") and "1 report recorded this week is dated earlier" not in week
    assert "public holidays" in week and "not counted as this week’s news" in week


@pytest.mark.parametrize("published, inside", [("2027-02-07", True), ("2027-02-13", True), ("2027-02-06", False)])
def test_the_first_and_last_day_count_and_the_day_before_does_not(simulate, published, inside):
    when = "2027-02-13"
    new = item(1, "2027-02-12", pub_date=published)
    out = simulate(when, [new], [linked(new, "Example Hub")], editions=("2027-02-06",))
    week = ed.reader_text(out[out.index('<section class="week"'):out.index('<section class="picture')])
    assert "7–13 February 2027" in week and ("approved the investment" in week) == inside
    assert ("dated earlier" in week) == (not inside)
    assert not inside or "have not had a separate editorial review" in week


def test_one_event_from_two_articles_is_shown_once(simulate):
    when = "2027-02-13"
    a = item(1, "2027-02-11", headline="Example Hub approves storage investment", summary="The owners of Example Hub approved the storage investment in Norway.")
    b = item(2, "2027-02-12", headline="Example Hub approves storage investment in Norway", summary="The owners of Example Hub approved the storage investment in Norway.", url="https://example.com/other")
    out = simulate(when, [a, b], [linked(a, "Example Hub"), linked(b, "Example Hub")], editions=("2027-02-06",))
    assert out[out.index('<section class="week"'):out.index('<section class="picture')].count("<article") == 1


def test_a_quiet_week_and_an_unmonitored_week_are_different(simulate):
    when = "2027-02-13"
    ok = [day(f"2027-02-{d:02d}") for d in range(8, 13)]
    quiet = simulate(when, coverage={"as_of": when, "days": ok}, editions=("2027-02-06",))
    gap = simulate(when, coverage={"as_of": when, "days": ok[:-1] + [day("2027-02-12", ("production candidates", "shadow sampler"), "missing")]}, editions=("2027-02-06",))
    one, two = (ed.reader_text(x[x.index('<section class="week"'):x.index('<section class="picture')]) for x in (quiet, gap))
    assert "No significant development dated within these seven days was verified." in one and "quiet week, not a gap in monitoring" in one
    assert "Monitoring was incomplete on one of the five weekdays" in two and "quiet week" not in two


def test_events_articles_and_records_have_separate_dates(december):
    text = ed.reader_text(section(december, "changed"))
    assert "Announced 14 December · Recorded by CO2CRC 17 December" in text and "Announced 9 December · Recorded by CO2CRC 11 December" in text
    assert "Key developments since 24 October 2026" in text and "The last archived board edition is dated 24 October 2026. This section covers the 67 days after it, from 25 October 2026 to 30 December 2026." in text


# ----------------------------------------------------------- the country explorer

@pytest.mark.parametrize("raw, countries", [
    ("Japan-Malaysia", ["Japan", "Malaysia"]), ("France-Belgium-Norway", ["France", "Belgium", "Norway"]), ("Poland, Latvia, Lithuania", ["Poland", "Latvia", "Lithuania"]),
    ("Australia-Timor Leste", ["Australia", "Timor-Leste"]), ("People's Republic of China", ["China"]), ("Unknown", []), ("Island", ["Iceland"])])
def test_shared_projects_name_every_country(raw, countries):
    assert explorer.iea_countries(raw) == countries


def profile(page, name):
    start = page.index(f'id="country-{explorer.slug(name)}"')
    return ed.reader_text(page[start:page.index("</article>", start)])


def test_every_country_on_the_map_has_a_profile_with_the_same_totals(page):
    countries = embedded(page, "ccs-map-data")["countries"]
    assert re.findall(r'<article class="profile" id="country-[^"]+" data-name="([^"]+)"', page) == sorted(countries)
    for name, d in countries.items():
        text = profile(page, name)
        for part in ("Operating facilities", "Capture capacity", "Reported injection and storage", "Pipeline", "Government funding", "Policy and carbon prices", "Recent developments", "Main sources"):
            assert part in text, (name, part)
        n = d["gccsi"].get("operating") or 0
        assert (f"{n} operating {ed.plural(n, 'facility', 'facilities')} in July 2026" in text) if n else "None listed in July 2026" in text, name
        if d["gccsi"].get("capacity_mtpa"):
            assert f'{ed.mt(d["gccsi"]["capacity_mtpa"], 1, True)} of design capture capacity' in text, name
        if d["funding"].get("dedicated_aud"):
            assert ed.money(d["funding"]["dedicated_aud"]) in text, name
        if d["register"].get("projects"):
            assert f'in {d["register"]["projects"]} {ed.plural(d["register"]["projects"], "entry", "entries")}' in text, name


def test_a_shared_project_is_in_each_profile_and_in_no_total(page):
    for name in ("Australia", "Timor-Leste"):
        text = profile(page, name)
        assert "Bayu-Undan" in text and "Shared with other countries" in text and "not divided between countries" in text
    assert "Moringa Phase 1 , Oman and United Arab Emirates" in profile(page, "United Arab Emirates")


def test_a_country_without_figures_says_why(page):
    text = profile(page, "Papua New Guinea")
    assert text.count("No comparable figure available.") >= 3 and "This does not mean that none exists." in text and "None None" not in text


def test_views_share_one_selection(page):
    script = page[page.index("var MODES"):page.index("window.addEventListener('popstate', follow)")]
    assert "'#map/' + (pinnedCountry ? slug(pinnedCountry) : 'world') + '/' + view + '/' + active" in script
    for part in ('id="ccs-tab-map"', 'id="ccs-tab-ranking"', 'id="ccs-tab-profile"', 'role="tablist"', 'id="ccs-measure"', 'id="ccs-active"', "Back to the map"):
        assert part in page
    assert "This indicator is a category and not a quantity, so countries are grouped and not ranked." in script and "Equal values share a rank" in script


@NODE
def test_the_ranking_gives_equal_values_one_rank_and_missing_values_none(page):
    start, end = page.index("  var PERIOD = "), page.index("  // The same values as the map, for every country")
    code = ("var out={innerHTML:''};var document={getElementById:function(i){return i==='ccs-ranking'?out:null},querySelector:function(){return null}},map={},card=null,pinnedCountry=null;"
            "var ED={facilities:'2026',policy:'2025'};"
            "var DATA={A:{gccsi:{operating:5}},B:{gccsi:{operating:2}},C:{gccsi:{operating:2}},D:{gccsi:{operating:1}},E:{gccsi:{}}};" + page[start:end]
            + "\nrank(MODES.operating);var q=out.innerHTML;rank(MODES.policy);console.log(JSON.stringify([q,out.innerHTML]));")
    run = subprocess.run(["node", "-e", code], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0, run.stderr[-800:]
    quantity, category = json.loads(run.stdout)
    assert re.findall(r'class="place"[^>]*>([^<]+)</span><button[^>]*data-name="(\w)"', quantity) == [("1", "A"), ("=2", "B"), ("=2", "C"), ("4", "D")]
    assert "1 countries without a value" in quantity and 'class="rank"' not in category


# ------------------------------------------------------------- structure and wording

def test_every_section_opens_with_a_question(page):
    for name in ("freshness", "changed", "deployment", "australia", "funding", "map", "policy", "technology", "social", "evidence", "methodology"):
        start = page.index(f'id="{name}"')
        assert re.search(r'</h2><p class="question">[^<]+\?</p>', page[start:start + 600]), name


def test_disclosures_are_labelled_and_details_can_be_opened_together(page):
    labels = [ed.reader_text(s).strip() for s in re.findall(r"<summary[^>]*>(.*?)</summary>", page, re.S)]
    assert labels and not [x for x in labels if x.lower() in ("", "more", "details", "show more", "read more")]
    assert page.count('class="btn expandall"') == 2 and "Collapse details" in page and "preventScroll:true" in page


def test_the_full_title_stays_with_the_short_one(page):
    head = page[page.index("<header"):page.index("</header>")]
    assert '<span class="full">Global Carbon Capture and Storage Monitor</span>' in head and '<span class="short" aria-hidden="true">Global CCS Monitor</span>' in head
    assert "<title>Global Carbon Capture and Storage Monitor" in page and "Global CCS Monitor (2026)" not in page


def test_the_reviewed_wording_is_used(december):
    text = ed.reader_text(december)
    assert "The number of operating facilities rose 47%, from 77 to 113. Design capture capacity rose 6%, from 64 to 68 million tonnes per year." in text
    assert "CO2CRC last checked its principal data sources on 30 December 2026." in text and "Dashboard generated on 30 December 2026." in text
    assert "These longer-term findings are separate from this week’s news." in text and "reporting period of" not in text
    assert not [w for w in ("this reporting period", "extended reporting period", "It does not show that the page was distributed", "CSIRO builds", "The latest complete year is 2024") if w in text]


def test_a_source_that_was_not_reached_is_stated(c):
    late = copy.copy(c)
    late.data = {k: copy.copy(d) for k, d in c.data.items()}
    key = next(k for k, d in late.data.items() if d.entry and k != "research-queue")
    late.data[key].entry = {**late.data[key].entry, "last_successful_check": "2026-12-01"}
    assert "last read earlier" in rd.checked_sentence(late) and "last read earlier" not in rd.checked_sentence(c)


def test_curated_rows_for_the_library_are_complete():
    documents = rows("curation/evidence-documents.csv")
    assert len({r["doc_id"] for r in documents}) == len(documents)
    for r in documents:
        assert r["type"] in library.GROUP and r["publisher"] and r["reviewed"] and (r["title"] or "could not be read" in r["note"]), r["doc_id"]
        assert not r["published"] or re.fullmatch(r"\d{4}(-\d{2}){0,2}", r["published"]), r["doc_id"]
    for r in rows("curation/gccsi-history.csv"):
        assert r["source_url"].startswith("https://") and r["unit"] and r["definition"] and r["locator"] and r["reviewed"], r
    for r in rows("curation/weekly-developments.csv"):
        assert r["event_date"] <= r["edition_date"] and r["source_url"].startswith("https://") and r["why_it_matters"] and r["reviewed"]
