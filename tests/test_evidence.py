"""The evidence added from the data sources, and the design rules (dashboard/EDITORIAL_STYLE_GUIDE.md, sections 9 and 10)."""

import copy
import json
import re
from types import SimpleNamespace

import pytest

import _sources
import dashboard_design as design
import dashboard_editorial as ed
import dashboard_opening as opening
import dashboard_evidence as ev
import reliability_dashboard as rd
from test_dashboard_editorial import ROOT, rows, section
from test_dashboard_followup import EDITION, embedded, simulate  # noqa: F401


@pytest.fixture(scope="module")
def page():
    return (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def c():
    from build_reliability_model import compute
    from build_dashboard import load_fx, load_records
    return rd.load_context(load_records(load_fx()[0], EDITION)[0], EDITION, compute(EDITION))


def seen(value, unit="CO2", measure="injected", full=True, qualifier=""):
    return ev.observation("2025", value, unit, measure, ("Operator", "https://example.org"), full, qualifier)


RATE = {"mt": 2.0, "unit": "CO2", "basis": "design", "source": ("x", "y")}


# ---------------------------------------------------------- phase 1: performance

@pytest.mark.parametrize("observed, rate, words", [
    (None, RATE, "no annual figure"), (seen(None), RATE, "no annual figure"), (seen(1), None, "no design rate"), (seen(1, full=False), RATE, "not a full year"),
    (seen(1, "CO2e"), RATE, "CO₂e"), (seen(1), {**RATE, "basis": "highest reached"}, "highest amount"), (seen(1), {**RATE, "basis": "conditional"}, "depends"),
    (seen(1, qualifier="about"), RATE, "approximate")])
def test_a_share_of_design_needs_a_full_match(observed, rate, words):
    ratio, reason = ev.utilisation(observed, rate)
    assert ratio is None and words in reason


def test_a_share_of_design_is_never_capped_and_zero_is_a_result():
    assert ev.utilisation(seen(2.5), RATE) == (1.25, "") and ev.utilisation(seen(0), RATE) == (0.0, "")


def test_the_same_project_and_year_is_reconciled_and_counted_once(c):
    found = ev.reconciliation(c)
    assert {r["project"] for r in found} >= {"Quest", "Gorgon CCS"}
    quest = next(r for r in found if r["project"] == "Quest" and r["year"] == "2024")
    assert quest["agrees"] and quest["direct"] == 1.036 and quest["register"] == 1.04
    assert any(not r["agrees"] and r["gap"] for r in found), "differences are shown and not hidden"
    for p in c.projects_measured:
        labels = [o["label"] for o in ev.series(c, p)]
        assert len(labels) == len(set(labels)), p["name"]


def test_a_missing_observation_is_labelled(c, page):
    quest = next(p for p in c.projects_measured if p["project_id"] == "ca-quest")
    latest = next(o for o in ev.direct(c, quest) if o["label"] == "2025")
    assert latest["mt"] == 0.886 and "unverified" in latest["quality"].lower(), "the operator's own mark travels with the figure"
    text = section(page, "deployment")
    assert "Projects without a verified annual figure" in text and "Data unavailable" in text
    marks = [{"label": "’25", "value": None, "muted": False, "text": "n/a", "title": "2025: no figure published"}, {"label": "’24", "value": 0, "muted": False, "text": "0", "title": "2024: 0 Mt"}]
    drawn = design.columns(marks, 2, "Quest")
    assert drawn.count("<i") == 1 and "height:0.00%" in drawn and "n/a" in drawn and "2025: no figure published" in drawn


def test_gorgon_share_is_not_called_utilisation(page):
    text = ed.reader_text(section(page, "australia"))
    assert "utilisation rate" not in text and "cannot be calculated" in text


def test_us_obligations_payments_and_the_hierarchy(c, page):
    text = section(page, "funding")
    assert "legally committed" in text and "selected federal awards" in text.lower().replace("selected ccs awards", "selected federal awards") and "How the US figures relate" in text
    head, *awards = embedded(page, "us-awards-data")
    assert len({a[2] for a in awards}) == len(awards) and any(a[5] == "" for a in awards) and any(a[5] == "0" for a in awards)
    listed = {r["award_id"] for r in c.data["us-awards"].rows}
    assert {r["award_id"] for r in c.awards if r["group"]} & listed


def test_a_country_can_have_several_prices(page):
    countries = embedded(page, "ccs-map-data")["countries"]
    norway = countries["Norway"]["prices"]
    assert len(norway) >= 2 and len({p["measure"] for p in norway}) == len(norway)
    assert "A carbon price is not the income of a CCS project." in page
    assert all(r["storage_treatment"] for r in rows("curation/carbon-prices.csv")), "an unknown treatment is written out"


# ------------------------------------------------------- phase 2: emissions and demand

def test_the_scale_of_capacity(c):
    fake = SimpleNamespace(build_date="2026-12-30", gccsi=copy.deepcopy(c.gccsi), data={"carbon-budget": SimpleNamespace(rows=[
        {"year": "2025", "fossil_mt": "38000"}, {"year": "2026", "fossil_mt": "39000"}])})
    fake.gccsi["global"].update(operating_capacity_mtpa=68, construction_capacity_mtpa=56, pipeline_capacity_mtpa=522)
    lines, base = ev.scale_rows(fake)
    assert base["year"] == "2025", "a projection for the current year is not an observation"
    assert [ed.percent(r["mt"], 38000, 2) for r in lines] == ["0.18%", "0.15%", "0.33%", "1.37%"]
    fake.data["carbon-budget"].rows = []
    assert ev.scale_rows(fake) is None
    assert "38000" not in (ROOT / "scripts" / "dashboard_evidence.py").read_text(encoding="utf-8")


def test_sector_shares_need_a_reviewed_match(c, page):
    match = next(r for r in c.sectors if r["treatment"] == "match")
    args = (match["edgar_sector"], match["gccsi_industry"], 1, 100)
    assert ev.sector_share(c.sectors, *args) == (0.01, "")
    assert ev.sector_share(c.sectors, *args, same_country=False)[0] is None and ev.sector_share(c.sectors, *args, complete=False)[0] is None
    assert ev.sector_share(c.sectors, "Processes", "Cement", 0.4, 0.5)[0] is None
    assert ev.sector_share(c.sectors, "Processes", "Unknown", 0.4, 0.5) == (None, "No reviewed match exists between this sector and this type of facility")
    text = ed.reader_text(section(page, "deployment"))
    assert "Comparisons that were rejected" in text and "Gas processing and cement are different industries" in text


def test_readiness_never_becomes_a_shortfall(page):
    text = ed.reader_text(section(page, "deployment"))
    assert "CO2CRC does not calculate a shortfall" in text and not re.search(r"(?<![\d.])61 Mt", text)
    assert "emissions eliminated" not in page and "Industrial facilities near identified CO₂ infrastructure" in ed.reader_text(section(page, "map"))


# --------------------------------------------------------- phase 3: research and storage

def test_papers_link_to_coverage_and_reports_to_a_place(page):
    text = section(page, "technology")
    assert "News coverage" in text and "“Key Findings” in the public overview" in text
    assert "It is not a percentage accuracy" in text and "field observation" in text and "simulation" in text
    for r in rows("curation/technical-reports.csv") + rows("curation/research-evidence.csv"):
        assert r["reviewed"] and r["published"], r


def test_storage_projects_keep_announced_permitted_and_measured_apart(page):
    text = ed.reader_text(section(page, "deployment"))
    for word in ("Announced rate", "Permission", "Measured", "No permitted yearly rate was found", "Not found"):
        assert word in text, word


def test_a_renamed_or_expanded_project_is_one_project():
    def row(key, name, aliases="", parent=""):
        return {"storage_id": key, "parent_id": parent, "name": name, "aliases": aliases}
    listed = [row("a", "North Hub", "Old Hub"), row("b", "Old Hub"), row("c", "North Hub, phase 2", parent="a"), row("d", "South Hub")]
    assert set(ev.one_per_project(listed)) == {"a", "d"}


# ------------------------------------------------- editions, dates and failed sources

def test_an_older_edition_does_not_use_later_data(simulate):
    out = simulate("2026-12-29", editions=("2026-10-24",))
    assert "US EPA, Greenhouse Gas Reporting Program, subpart RR" not in out and 'id="us-awards"' not in out
    assert '<h2 id="deployment">' in out and "equivalent in scale to" not in out


def test_a_check_without_new_values_is_not_news(simulate, monkeypatch):
    before = simulate("2026-12-31", editions=("2026-12-30",))
    held = {k: {**v, "last_checked": "2026-12-31", "last_successful_check": "2026-12-31", "last_outcome": "metadata only"} for k, v in _sources.manifest().items()}
    monkeypatch.setattr(_sources, "manifest", lambda *a: held)
    after = simulate("2026-12-31", editions=("2026-12-30",))
    assert section(before, "changed") == section(after, "changed")


def test_a_future_edition_drops_a_date_that_has_passed(simulate):
    assert "Reports for 2025 are due by 10 March 2027" in simulate("2027-01-08", editions=("2026-12-30",))
    assert "Reports for 2025 are due by 10 March 2027" not in simulate("2027-03-12", editions=("2027-03-05",))


# ------------------------------------------------------------------ the lead story

def edition_with(c, now, old):
    fake = copy.copy(c)
    fake.gccsi = copy.deepcopy(c.gccsi)
    keys = ("operating_facilities", "operating_capacity_mtpa")
    fake.gccsi["global"].update(zip(keys, now))
    fake.gccsi["previous_edition"].update(zip(keys, old))
    fake.points = []
    return fake


@pytest.mark.parametrize("now, old, words", [
    ((113, 68), (77, 64), "The number of operating CCS facilities grew by 47%, while capture capacity increased by 6%."),
    ((80, 90), (77, 64), "The number of operating CCS facilities grew by 4%, while capture capacity increased by 41%."),
    ((80, 60), (77, 64), "The number of operating CCS facilities grew by 4%, while capture capacity decreased by 6%."),
    ((70, 40), (77, 64), "The number of operating CCS facilities fell by 9%, while capture capacity decreased by 38%."),
    ((70, 66), (77, 64), "The number of operating CCS facilities fell by 9%, while capture capacity increased by 3%."),
    ((70, 64), (77, 64), "The number of operating CCS facilities fell by 9%, while capture capacity did not change."),
    ((77, 64), (77, 64), "The number of operating CCS facilities did not change, and capture capacity did not change.")])
def test_the_lead_describes_what_the_numbers_do(c, now, old, words):
    pair = rd.annual_change(edition_with(c, now, old))
    assert opening.headline(*pair) == words


def test_the_lead_uses_unrounded_values_and_needs_a_base(c, page):
    sites, amount = rd.annual_change(edition_with(c, (113, 68), (77, 64)))
    assert sites["change"] == 36 / 77 and amount["change"] == 4 / 64 and design.signed(sites["change"]) == "+47%" and design.signed(amount["change"]) == "+6%"
    for old in ((0, 64), (77, None), (None, None)):
        assert rd.annual_change(edition_with(c, (113, 68), old)) is None
    lead = page[page.index('<section class="picture'):page.index('class="fundline"')]
    assert "July 2025 to July 2026" in lead and "77 → 113" in lead and "64 → 68 Mt/year" in lead and "<table" in lead
    assert "transport or store CO₂" in lead and 'href="#deployment"' in lead and "CCS facility numbers grew much faster than capture capacity." in lead
    assert "start at zero" in lead and "Change in operating facilities and capture capacity, July 2025 to July 2026" in lead
    # The calculation in the citation can be repeated by hand.
    assert "(113 − 77) ÷ 77 = 46.7532%" in lead and "(68 − 64) ÷ 64 = 6.25%" in lead


def test_bars_share_a_scale_that_includes_zero():
    drawn = design.change_bars([{"name": "A", "values": "4 → 3", "change": -0.25}, {"name": "B", "values": "4 → 7", "change": 0.75}])
    assert re.findall(r'left:([\d.]+)%;width:([\d.]+)%', drawn) == [("0.00", "25.00"), ("25.00", "75.00")]
    assert drawn.count('class="zero" style="left:25.00%"') == 2 and "−25%" in drawn and "+75%" in drawn


# ------------------------------------------------------------------- the page itself

def test_no_repeated_ids_and_every_link_has_a_target(page):
    ids = re.findall(r'\sid="([^"]+)"', re.sub(r"<script>.*?</script>", "", page, flags=re.S))
    assert len(ids) == len(set(ids)), {i for i in ids if ids.count(i) > 1}
    assert not {h for h in re.findall(r'href="#([^"]+)"', page) if h not in ids}


def test_navigation_lists_every_section_once(page):
    nav = page[page.index('<nav class="sectionnav"'):page.index("</nav>")]
    listed = re.findall(r'<li><a href="#(\w+)">(\d+) ·', nav)
    assert [int(n) for _, n in listed] == list(range(1, 12))
    for anchor, n in listed:
        assert re.search(rf'id="{anchor}"[^>]*>(<[^>]+>)*{n} · ', page), anchor
    assert page.index('class="skip"') < page.index('class="rheader"') and nav.count("<h2>") == 4


def test_each_citation_control_is_named(page):
    names = re.findall(r'<details class="citation-choice"><summary aria-label="([^"]+)">Cite</summary>', page)
    assert "Cite operating capture capacity" in names and all(n.startswith("Cite ") for n in names)
    assert len(names) == page.count(">Cite this dashboard</button>") and page.count("'role', 'status'") == 1


def test_colours_come_from_one_place(page):
    allowed = {x.upper() for x in re.findall(r"#[0-9a-fA-F]{6}\b", (ROOT / "scripts" / "dashboard_design.py").read_text(encoding="utf-8"))}
    logo = "data:image/svg+xml;base64"
    used = {x.upper() for x in re.findall(r"#[0-9a-fA-F]{6}\b", page) if logo not in x}
    assert used <= allowed, used - allowed
    assert "gradient" not in re.sub(r"(repeating-linear|radial)-gradient\([^;]*", "", page), "patterns are used for missing data only"
    assert "@font-face" not in page and "fonts.g" not in page


def test_the_printed_brief_repeats_the_page(page):
    brief = page[page.index('<section class="printbrief"'):]
    values = re.findall(r"<li><b>[^<]+?: ([\d,.]+[^<]*)\.</b>", page[page.index('class="about"'):page.index('id="week"')]) + re.findall(r'class="bigfact"><b>(.+?)</b>', page)[:1]
    assert len(values) == 5 and all(f"<b>{v}</b>" in brief for v in values), values
    marks = {int(n) for group in re.findall(r"<sup>([\d, ]+)</sup>", brief) for n in group.split(", ")}
    listed = len(re.findall("<li>", brief[brief.index("<h2>Sources</h2>"):]))
    assert marks == set(range(1, listed + 1)) and "Design capacity is not actual capture" in brief


def test_the_library_filters_pages_and_exports_from_one_list(page):
    script = page[page.rindex("<script>"):]
    assert "found.forEach(function(r){" in script and "found.slice(from,from+per)" in script and "sessionStorage" in script
    text = section(page, "evidence")
    for part in ('id="evidence-clear"', 'id="active-filters"', 'id="evidence-empty"', "<option>25</option><option>50</option>", "Latest 90 days", "<noscript>"):
        assert part in text, part
    assert not re.search(r'<tr class="evidence-row"[^>]* hidden', page), "every record is readable without scripts"
