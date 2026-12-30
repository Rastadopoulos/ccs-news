"""Editorial rules for the published dashboard (see dashboard/EDITORIAL_STYLE_GUIDE.md).

Assertions compare the page with its source data wherever they can, so a legitimate
new edition does not break them. Wording is only pinned where it carries meaning.
"""

import csv
import json
import re
import shutil
import subprocess
from datetime import date
from pathlib import Path

import pytest

import build_dashboard as bd
import build_entity_register
import build_reliability_model
import dashboard_editorial as ed
import reliability_dashboard as rd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dashboard" / "data"
# The page tested here is a fixed earlier edition. test_dashboard_followup.py tests the current one.
EDITION = "2026-12-29"
BUILT = build_reliability_model.compute(EDITION)
MODEL = BUILT["summary"]
SECTIONS = ("freshness", "changed", "deployment", "australia", "funding", "map",
            "policy", "technology", "social", "evidence", "methodology")


def rows(path):
    return ed.read_csv(DATA / path)


@pytest.fixture(scope="module")
def build(tmp_path_factory):
    """Render the real data for any date, without touching the repository's page or snapshots."""
    pages = {}

    def make(when):
        if when not in pages:
            folder = tmp_path_factory.mktemp("page")
            with pytest.MonkeyPatch.context() as m:
                m.setattr(bd, "OUT_HTML", str(folder / "index.html"))
                m.setattr(bd, "SNAP_DIR", str(folder / "snapshots"))
                m.setattr("sys.argv", ["build_dashboard.py"])
                m.setenv("BUILD_DATE", when)
                bd.main()
            pages[when] = (folder / "index.html").read_text(encoding="utf-8")
        return pages[when]
    return make


@pytest.fixture(scope="module")
def page(build):
    return build(EDITION)


@pytest.fixture(scope="module")
def text(page):
    return ed.reader_text(page)


def section(page, name):
    start = page.index(f'id="{name}"')
    later = [page.index(f'id="{s}"') for s in SECTIONS if page.index(f'id="{s}"') > start]
    return page[start:min(later)] if later else page[start:page.index('class="footer-note"')]


# ------------------------------------------------------------ A. terminology

def test_no_internal_terms_reach_the_reader(text):
    assert ed.prohibited_terms(text) == []


def test_internal_terms_are_found_when_present():
    shown = ed.reader_text('<p>33 canonical entities</p><p class="x">Latest facts file</p>'
                           '<span class="source-title">A canonical example</span><script>var daily_news</script>')
    assert ed.prohibited_terms(shown) == ["canonical", "latest facts file"]


def test_text_written_by_the_map_script_is_clean(page):
    script = page[page.index("var MODES"):page.index("var defaultCard")]
    words = " ".join(re.findall(r"'([^'\n]*)'", script))
    allowed = {"canonical"}
    assert not set(ed.prohibited_terms(words)) - allowed


def test_filter_values_are_translated_for_readers(page):
    archive = section(page, "evidence")
    for value, shown in re.findall(r'<option value="([^"]+)">([^<]+)</option>', archive):
        assert shown not in ("daily_news", "periodic_report", "unmapped", "pre-FEED", "MMV-MRV"), value
    assert '<option value="daily_news">Regular news monitoring</option>' in archive
    assert '<option value="periodic_report">Periodic industry report</option>' in archive


def test_every_stage_in_the_data_has_a_reader_label():
    used = {r["lifecycle_stage"] for r in rows("entities/projects.csv")}
    assert used <= set(ed.STAGE)


# ------------------------------------------------- B. source identification

def test_each_headline_indicator_states_definition_source_and_date(page):
    block = page[page.index('class="about"'):page.index('id="week"')]
    cards = re.split(r"<li><b>", block)[1:]
    funding = page[page.index('class="fundline"'):page.index('id="freshness"')]
    assert len(cards) == 4
    cards.append(funding)
    for card in cards:
        assert "Source: " in card and "data-cite=" in card
        assert re.search(r"\b20\d\d\b", card.split("Source: ")[1])
    asof = ed.month_year(MODEL["gccsi"]["data_asof"])
    assert sum(asof in ed.reader_text(c) for c in cards) >= 3
    assert "Actual annual capture may be lower" in cards[1]
    assert "enhanced oil recovery" in cards[3]
    assert "not a complete account of government support" in cards[4]


def test_indicator_values_come_from_the_current_metadata(page):
    g = MODEL["gccsi"]["global"]
    strip = page[page.index('<ul class="four">'):page.index('id="week"')]
    stored = MODEL["london"]["summary"]["cumulative_all_storage_mt"]
    assert re.findall(r"</span> <b>(.+?)</b>", strip) == [f'{g["operating_facilities"]:,}', ed.mt(g["operating_capacity_mtpa"], 0, True), ed.mt(g["construction_capacity_mtpa"], 0, True), ed.mt(stored)]
    for value in (ed.tonnes(g["operating_capacity_mtpa"], True), ed.tonnes(g["construction_capacity_mtpa"], True), ed.tonnes(stored)):
        assert f": {value}.</b>" in strip, "the full unit is one step away"
    funding = ed.reader_text(page[page.index('class="fundline"'):page.index('id="freshness"')])
    assert ed.money(MODEL["funding"]["dedicated_limit_aud"]) in funding
    assert f'Coverage: {MODEL["funding"]["dedicated_limit_programmes"]} of {MODEL["funding"]["ccs_specific_programmes"]} programmes' in funding


# ------------------------------------------------- C. measurement integrity

def test_design_capacity_is_never_stored_as_actual_performance():
    """Moomba's 1.7 Mt/year design capacity was once also recorded as its annual injection."""
    seed = {r["project_id"]: r for r in rows("curation/entity-seed.csv")}
    assert seed["au-moomba-ccs"]["capacity_mtpa"] == "1.7"
    assert all(not r["actual_annual_mt"] for r in seed.values())
    bad = [dict(seed["au-moomba-ccs"], actual_annual_mt="1.7")]
    with pytest.raises(ValueError, match="facility-performance"):
        build_entity_register.validate_seed(bad)
    for r in rows("curation/facility-performance.csv"):
        assert r["period_start"] and r["period_end"] and r["unit"] and r["source_url"]


def test_australian_table_keeps_design_actual_and_units_apart(page):
    au = section(page, "australia")
    moomba = ed.reader_text(re.search(r"<tr><td><b>Moomba CCS</b>.*?</tr>", au, re.S).group(0))
    assert "Up to 1.7 Mt CO₂e/year" in moomba
    latest = MODEL["australia"]["latest"]["au-moomba-ccs"]["annual_injection"]
    assert latest["period_end"] == "2026-06-30"
    assert f'Approximately {float(latest["value"]):g} Mt CO₂e' in moomba and "2025–26" in moomba
    assert "cannot be calculated" in ed.reader_text(au)
    assert "utilisation rate" not in ed.reader_text(au)


def test_london_annual_coverage_counts_populated_records_only(page):
    s = MODEL["london"]["summary"]
    annual = [r for r in rows("baselines/london-register/annual-storage.csv") if r["year"] == str(s["annual_year"])]
    known = [float(r["actual_stored_mt"]) for r in annual if r["actual_stored_mt"] != ""]
    assert len(known) == s["latest_annual_projects_with_value"] < s["project_count"]
    assert sum(known) == pytest.approx(s["latest_annual_all_storage_mt"])
    shown = ed.reader_text(section(page, "deployment"))
    assert f"annual storage figures for {len(known)} entries" in shown
    assert not re.search(rf"{s['project_count']} (projects|entries)[^.]*totalling", shown)


def test_missing_register_values_stay_blank():
    projects = rows("baselines/london-register/projects.csv")
    blank = [r for r in projects if r["latest_annual_stored_mt"] == ""]
    assert len(blank) == MODEL["london"]["summary"]["latest_annual_projects_missing"]


def test_policy_targets_never_enter_project_capacity(page):
    assert all(r["capacity_basis"] != "policy_target_capacity" for r in MODEL["capacity_by_basis_and_stage"])
    assert MODEL["policy_targets"]
    table = page[page.index("Selected projects only"):page.index("How much geological CO₂ storage has been recorded?")]
    assert "NZIA" not in table and "50 Mt" not in table


def test_selected_register_is_labelled_partial_beside_the_world_figure(text):
    assert "This is not a worldwide total" in text
    assert "not a statistically representative sample" in text
    assert "The two figures describe different project populations" in text


def test_capture_and_injection_capacity_are_separate_columns(page):
    table = page[page.index("Selected projects only"):page.index("</table>", page.index("Selected projects only"))]
    assert "Annual capture capacity" in table and "Annual injection capacity" in table
    assert "<tfoot>" not in table


def test_storage_shares_add_up(page):
    s = MODEL["london"]["summary"]
    parts = s["by_storage_class"]
    assert sum(p["cumulative_mt"] for p in parts.values()) == pytest.approx(s["cumulative_all_storage_mt"])
    for p in parts.values():
        assert ed.percent(p["cumulative_mt"], s["cumulative_all_storage_mt"]) in page


@pytest.mark.parametrize("value,shown", [
    (0.422, "422,000 tonnes per year"), (68, "68 million tonnes per year"),
    (0.0025, "2,500 tonnes per year"), (0, "0 million tonnes per year"), ("", "Data unavailable")])
def test_quantities_keep_small_values_and_missing_values(value, shown):
    assert ed.tonnes(value, True) == shown


def test_growth_needs_a_usable_base():
    assert ed.growth(113, 77) == "47%" and ed.growth(68, 64) == "6%"
    assert ed.growth(5, 0) is None and ed.growth(5, None) is None and ed.growth(None, 5) is None


# --------------------------------------------------- D. financial integrity

@pytest.mark.parametrize("value,shown", [
    (127686053600, "A$127.7 billion"), (999_960_000, "A$1 billion"), (47_400_000, "A$47.4 million"),
    (999_700, "A$1 million"), (0, "A$0"), (None, "No published figure"), ("", "No published figure")])
def test_money_format_never_turns_missing_into_zero(value, shown):
    assert ed.money(value) == shown


def test_weighted_scenario_is_internal_only(page, text):
    """It adds unlike amounts and predicts nothing, so no part of it may reach the page or a data file."""
    value, weights = build_reliability_model.internal_scenario(BUILT["commitments"])
    assert value > 0 and weights
    assert ed.money(value) not in page and str(value) not in page
    # Only the corrections table may still name it, to say that it was withdrawn.
    corrections = page.index("Revisions and corrections</summary>")
    assert "weighted" not in ed.reader_text(page[:corrections]).lower()
    assert not [k for k in json.dumps(MODEL).split('"') if "status_weight" in k]
    for path in (DATA / "model").iterdir():
        assert str(value) not in path.read_text(encoding="utf-8"), path.name


def test_programmes_awards_and_payments_are_separate(page):
    funding = ed.reader_text(section(page, "funding"))
    assert ed.money(MODEL["funding"]["dedicated_limit_aud"]) in funding
    assert "How much has been awarded or contracted? No consistent total" in funding
    assert "How much has actually been paid? Incomplete data" in funding
    assert not re.search(r"\d%[^.]*(awarded|of programme)", funding)


def test_unpublished_programme_total_is_blank_not_zero():
    blank = {r["programme_id"] for r in rows("model/funding-programmes.csv") if r["reported_total_aud"] == ""}
    assert blank == {r["programme_id"] for r in rows("curation/funding-programmes.csv") if r["amount"] == ""}
    assert build_reliability_model.sum_known([None, None]) is None


def test_mixed_projects_and_contracts_are_explained(page):
    funding = ed.reader_text(section(page, "funding"))
    assert "does not identify the cost of CCS alone" in funding
    assert "already part of a project's cost" in funding
    labels = [v[0] for v in ed.FUNDING_CATEGORY.values()]
    assert "Cancelled project expenditure" in labels and "Withdrawn or redirected public funding" in labels
    assert all(label in funding for label in labels)


def test_regional_money_is_split_by_type_without_a_mixed_total(page):
    region = page[page.index("Geographical distribution"):page.index('id="policy"')]
    assert ed.money(MODEL["reconciliation"]["global_additive_reported_value_aud"]) not in page
    assert "should not be added together" in region
    assert f'{MODEL["reconciliation"]["global_events"]:,}' in region


# -------------------------------------------------------- E. coverage status

def day(iso, failed=(), facts="reachable"):
    feeds = [{"source": s, "technical_status": "missing" if s in failed else "reachable"}
             for s in ("production candidates", "RSS floor", "Google Alerts", "shadow sampler")]
    return {"date": iso, "feeds": feeds, "facts_file_status": facts}


HOLIDAY = day("2026-12-25", ("production candidates", "shadow sampler"), "missing")


@pytest.mark.parametrize("days,state", [
    ([day("2026-12-23"), day("2026-12-24")], "complete"),
    ([day("2026-12-24"), HOLIDAY], "scheduled interruption"),
    ([day("2026-12-23", ("RSS floor",)), day("2026-12-24")], "partial"),
    ([day("2026-12-23", ("RSS floor",)), HOLIDAY], "partial with interruption")])
def test_coverage_states(days, state):
    coverage = {"days": days}
    note = ed.coverage_note(coverage)
    assert ed.assess_coverage(coverage)["state"] == state
    assert ("public holiday" in note) == ("interruption" in state)
    assert ("incomplete on 23 December 2026" in note and "underrepresented" in note) == state.startswith("partial")
    assert "no news" not in note.lower() and "no ccs news" not in note.lower()


def test_dates_in_two_months_read_correctly():
    assert ed.day_list(["2026-12-28", "2026-12-25"]) == "25 and 28 December 2026"
    assert ed.day_list(["2026-12-25", "2026-12-28", "2027-01-01"]) == "25 and 28 December 2026, and 1 January 2027"


def test_failure_of_a_feed_that_runs_on_holidays_is_still_reported():
    found = ed.assess_coverage({"days": [day("2026-12-25", ("RSS floor", "production candidates"), "missing")]})
    assert found["gaps"] == {"2026-12-25": ["news feeds"]}
    assert found["holidays"] == ["2026-12-25"]


# --------------------------------------------------------- F. reporting dates

EDITIONS = ["2026-10-24", "2026-12-26", "2027-01-02", "2027-01-09"]


@pytest.mark.parametrize("when,start,extended,first", [
    ("2027-01-02", "2026-12-26", False, False),   # normal week, and a repeated build on the same day
    ("2026-12-26", "2026-10-24", True, False),    # rebuild of an old edition ignores later ones
    ("2027-01-30", "2027-01-09", True, False),    # missed editions
    ("2026-10-01", "2026-05-25", False, True)])   # nothing published yet
def test_comparison_period(when, start, extended, first):
    p = ed.comparison_period(EDITIONS, when, "2026-05-25")
    assert (p["start"], p["extended"], p["first_edition"]) == (start, extended, first)
    said = ed.period_sentence(p)
    assert ed.long_date(start) in said and ed.long_date(when) in said
    assert ("The last archived board edition is dated" in said) == (not first)
    assert first or f"This section covers the {(date.fromisoformat(when) - date.fromisoformat(start)).days} days after it" in said


def test_records_are_placed_by_the_date_they_were_recorded():
    p = ed.comparison_period(EDITIONS, "2027-01-02", "2026-05-25")
    assert ed.in_period({"briefing_date": "2026-12-29", "pub_date": "2026-12-01"}, p)
    assert not ed.in_period({"briefing_date": "2026-12-26"}, p)
    assert not ed.in_period({"briefing_date": "2027-01-04"}, p)


def test_no_hard_coded_comparison_dates():
    source = (ROOT / "scripts" / "reliability_dashboard.py").read_text(encoding="utf-8")
    assert "CHANGES_SINCE" not in source and "CHANGES_AS_OF" not in source
    # The one date in this file is the floor that rejects a stale IEA edition.
    assert set(re.findall(r"20\d\d-\d\d-\d\d", source)) == {MODEL["iea"]["update_date"]}


def record(**kw):
    return {"id": "2027-01-01#01", "briefing_date": "2027-01-01", "headline": "Plant X reaches approval stage", "summary": "It was approved.",
            "section": "projects", "instrument_type": "project-FID", "commitment_status": "committed", "source": "S", "url": "https://e.org",
            "pub_date": "2026-12-31", **kw}


BRIEF = {"placement": "key", "priority": "1", "event_ids": "2027-01-01#01", "related_event_ids": "", "valid_from": "2027-01-01",
         "valid_until": "2027-01-31", "headline": "Reviewed headline", "summary": "Reviewed.", "why_it_matters": "", "source_name": "S",
         "source_type": "", "source_date": "2026-12-31", "source_url": "https://e.org", "current_status": ""}


def test_dated_brief_is_used_once_and_expires():
    period = ed.comparison_period(["2026-12-26"], "2027-01-02", "2026-05-25")
    cards, others = ed.select_developments([record()], period, [BRIEF], [])
    assert [c["headline"] for c in cards] == ["Reviewed headline"] and others == []
    expired = dict(BRIEF, valid_until="2027-01-01")
    cards, _ = ed.select_developments([record()], period, [expired], [])
    assert [c["origin"] for c in cards] == ["record"]
    # A valid brief whose event belongs to an earlier edition is not shown again.
    later = ed.comparison_period(["2027-01-02"], "2027-01-09", "2026-05-25")
    assert ed.select_developments([record()], later, [BRIEF], []) == ([], [])


def test_automatic_cards_skip_repeats_and_ambiguous_dates():
    period = ed.comparison_period(["2026-12-26"], "2027-01-02", "2026-05-25")
    twin = record(id="2027-01-01#02", headline="Approval stage reached at Plant X", summary="Again.")
    vague = record(id="2027-01-01#03", headline="Different scheme finally sanctioned today", summary="It opened today.")
    cards, others = ed.select_developments([record(), twin, vague], period, [], [])
    assert len(cards) == 1
    # A date that depends on the day it was read never reaches a heading, a line or a card.
    assert "today" not in json.dumps([cards, others]).lower()
    assert ed.clean_sentences("It opened today. The plant is in Ohio.") == "The plant is in Ohio."


@pytest.mark.parametrize("when", ["2026-07-28", "2027-06-05"])
def test_other_build_dates_do_not_show_current_briefs(build, when):
    out = build(when)
    assert f"Weekly intelligence from CO2CRC · <time datetime=\"{when}\">{ed.long_date(when)}</time>" in out
    for brief in rows("curation/edition-briefs.csv"):
        assert ed.esc(brief["headline"]) not in out
    assert ed.prohibited_terms(ed.reader_text(out)) == []


def test_curated_text_has_no_relative_dates_or_unsourced_rows():
    for name in ("edition-briefs", "technology-briefs", "policy-milestones", "australia-policy"):
        for r in rows(f"curation/{name}.csv"):
            for key, value in r.items():
                if key not in ("source_name", "source_url"):
                    assert not ed.RELATIVE_TIME.search(value or ""), (name, key, value)
            assert r["source_url"].startswith("https://") and r["reviewed"], (name, r)
    known = {r["event_id"] for r in rows("entities/event-crosswalk.csv")}
    for r in rows("curation/edition-briefs.csv"):
        assert ed._ids(r["event_ids"]) | ed._ids(r["related_event_ids"]) <= known, r["brief_id"]


# ------------------------------------------------------------ G. world map

def test_map_summary_uses_current_sources_only(page):
    card = page[page.index('id="ccs-country-card"'):page.index('id="ccs-map-data"')]
    shown = ed.reader_text("<p " + card)
    assert ed.mt(MODEL["london"]["summary"]["cumulative_all_storage_mt"]) in shown
    assert "111.6" not in shown


def test_map_country_storage_matches_the_register(page):
    payload = json.loads(re.search(r'id="ccs-map-data">(.*?)</script>', page, re.S).group(1))["countries"]
    total = sum(d["register"].get("cumulative_mt") or 0 for d in payload.values())
    assert total == pytest.approx(MODEL["london"]["summary"]["cumulative_all_storage_mt"])


PROGRAMME = {"programme_id": "x", "parent_id": None, "programme": "X", "scope": "ccs-specific", "amount": None, "ccs_amount": None,
             "limit_group": "no-limit", "limit_reason": "No limit", "amount_basis": "no published limit", "qualifier": "", "public_note": ""}


def test_map_values_that_are_unknown_stay_unknown():
    merged, _, _ = bd.build_country_map_data({"Norway": 1}, {}, {"Norway": [{}]}, None, None, None)
    assert merged["Norway"]["news"]["public_aud"] is None
    funding = bd.map_funding_programmes({"programmes": [PROGRAMME | {"country": "Norway", "currency": "USD"}]}, {"USD": 1.5})
    assert funding["Norway"]["dedicated_aud"] is None and funding["Norway"]["whole_aud"] is None


def test_map_script_has_no_zero_fallback_for_money(page):
    script = page[page.index("var MODES"):page.index("var defaultCard")]
    assert not re.search(r"_aud\s*\|\|\s*0", script)
    assert "function unpin()" in page and "card.innerHTML = defaultCard" in page


def test_every_map_measure_states_a_source(page):
    modes = page[page.index("var MODES"):page.index("function trim(")]
    names = set(re.findall(r'data-mode="(\w+)"', page))
    assert names == set(re.findall(r"^    (\w+): \{ask:", modes, re.M))
    assert modes.count("source:") == modes.count("title:") == len(names)


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_map_distinguishes_zero_missing_and_not_applicable(page):
    """Runs the page's own classification code on four kinds of country."""
    start, end = page.index("  var PERIOD = "), page.index("  function paint(modeKey){")
    script = ("var document={getElementById:function(){return null}},map={},card=null,DATA={};"
              "var ED={facilities:'2026',policy:'2025',development:'2024',price:'2024'};" + page[start:end] + """
      var none={gccsi:{operating:0},funding:{},news:{},storage:{},register:{},region:'Asia-Pacific'};
      var storeOnly={gccsi:{operating:2,capacity_mtpa:null}};
      var undisclosed={funding:{programmes:[{}],dedicated_aud:null,whole_aud:null,stage:null}};
      function s(m,d){var r=reading(MODES[m],d);return r.state||'value';}
      console.log(JSON.stringify([s('operating',none),s('capacity',storeOnly),s('limits',undisclosed),
        s('decisions',undisclosed),s('decisions',none),s('policy',none),s('operating',{gccsi:{operating:3}}),
        s('publicnew',{news:{public_aud:null}}),
        s('eligible',undisclosed),s('limits',none),s('register',none),s('developments',none),fmtAud(null),fmtAud(127686053600),fmtTonnes(0.0025),bucket(10,10)]));""")
    done = subprocess.run(["node", "-e", script], capture_output=True, text=True, timeout=30)
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == [
        "zero", "unpublished", "unpublished", "unpublished", "inapplicable", "outside", "value", "unpublished",
        "inapplicable", "outside", "outside", "zero", "No published figure", "A$127.7 billion", "2,500 tonnes", 4]


# --------------------------------------------- H. media and classifications

def test_media_table_shows_its_population(page):
    media = ed.reader_text(section(page, "social"))
    n = int(re.search(r"Of the (\d+) media", media).group(1))
    counts = [int(x) for x in re.findall(r"(?:Critical|Neutral|Supportive|Not classified) (\d+) \d+\.\d%", media)]
    assert sum(counts) == n
    assert "cannot be used to estimate public opinion" in media


def test_progress_is_never_inferred_from_tone():
    base = record(instrument_type="other", commitment_status="na")
    assert ed.progress_label(dict(base, sentiment="negative"), {}) == ""
    assert ed.progress_label(dict(base, commitment_status="cancelled", sentiment="positive"), {}) == "Project or support withdrawn"


def test_a_passed_date_is_not_a_completed_milestone():
    m = {"relevant_date": "2027-01-31", "status": "Pending", "status_after_date": ""}
    assert ed.milestone_status(m, "2027-01-30") == "Pending"
    assert ed.milestone_status(m, "2027-02-01") == "Date passed; outcome unconfirmed"


def test_archive_separates_recording_and_publication_dates(page):
    archive = section(page, "evidence")
    assert "Recorded by CO2CRC" in archive and "Published " in archive
    n, documents = archive.count('class="evidence-row"'), len(set(re.findall(r'data-doc="([^"]+)"', archive)))
    assert n == int(re.search(r'data-library="archive"[^>]*>Developments archive <span>([\d,]+) records', archive).group(1).replace(",", ""))
    assert f'<b id="visible-count">{documents:,}</b> documents' in archive
    for name in ("time", "region", "lifecycle", "sector", "component", "source"):
        assert f'<select name="{name}">' in archive


def test_internal_notes_are_not_in_the_page(page):
    fresh, _, _ = bd.load_records(bd.load_fx()[0])
    notes = [r["co2crc_note"] for r in fresh if len(r.get("co2crc_note") or "") > 40]
    assert notes and not [n for n in notes if ed.esc(n) in page]
    assert "/Users/" not in page


# --------------------------------------------- I. structure, accessibility

def test_sections_links_and_definitions(page):
    assert all(f'id="{s}"' in page for s in SECTIONS)
    ids = re.findall(r'\bid="([^"]+)"', page)
    assert len(ids) == len(set(ids)), "an anchor is used twice"
    assert set(re.findall(r'href="#([^"]+)"', page)) <= set(ids)
    assert all(f'id="def-{key}"' in page for key, _, _ in ed.GLOSSARY)


def test_tables_have_column_headings(page):
    body = page[:page.index("var MODES")]
    for t in re.findall(r"<table.*?</table>", body, re.S):
        head = re.search(r"<thead>(.*?)</thead>", t, re.S)
        assert head and all(ed.reader_text(h).strip() for h in re.findall(r"<th[^>]*>.*?</th>", head.group(1), re.S))


def test_page_is_self_contained_and_links_are_web_addresses(page):
    # The logo is stored in the page. Nothing may be loaded from a file or an address.
    assert re.findall(r"""<img[^>]+src=["']([^"',]*)""", page) == ["data:image/svg+xml;base64"] * 2
    assert not re.search(r"<(script|iframe)[^>]+src=|<link[^>]+stylesheet|@import|url\(\s*['\"]?http", page)
    links = re.findall(r'href="([^"]*)"', page)
    assert all(x.startswith(("#", "https://", "http://")) for x in links)


def test_citation_is_readable_without_the_clipboard(page):
    assert ed.citation("2026-12-29") == ("CO2CRC (2026). Global Carbon Capture and Storage Monitor. "
                                         "29 December 2026 edition. Melbourne, Australia.")
    assert f'<p class="citation">{ed.esc(ed.citation("2026-12-29"))}</p>' in page
    assert "This browser did not allow copying. The citation is selected below. Press Ctrl+C, or Command+C on a Mac." in page and "Citation copied" in page
    assert "View citation" in page and "readOnly = true" in page


def test_export_neutralises_spreadsheet_formulas(page):
    assert "if(/^[=+\\-@]/.test(v)) v=\"'\"+v;" in page
    assert "Reported capacity (million tonnes per year)" in page


def test_revisions_file_is_complete():
    with (DATA / "curation" / "revisions.csv").open(encoding="utf-8") as handle:
        entries = list(csv.DictReader(handle))
    assert entries and all(r["edition_date"] and r["previous"] and r["revised"] and r["reason"] for r in entries)
