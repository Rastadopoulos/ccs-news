"""Attribution, evidence search and the storage comparison, checked on the finished page and on made-up cases."""

import copy
import csv
import html
import json
import re
from pathlib import Path

import pytest

import _curation
import build_reliability_model as model
import dashboard_charts as charts
import dashboard_editorial as ed
import dashboard_library as library
import reliability_dashboard as rd
import storage_comparison as sc
from test_dashboard_editorial import build  # noqa: F401

DATA = Path(__file__).resolve().parent.parent / "dashboard" / "data"

DAY = "2026-12-30"


def rows(path):
    with (DATA / path).open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


@pytest.fixture(scope="module")
def built():
    return model.compute(DAY)


@pytest.fixture(scope="module")
def c(built):
    return rd.load_context(built["fresh"], DAY, built)


@pytest.fixture(scope="module")
def page(build):  # noqa: F811
    return build(DAY)


@pytest.fixture(scope="module")
def saved(page):
    return {d["id"]: d for d in json.loads(re.search(r'id="library-data">(.*?)</script>', page, re.S).group(1))}


def section(page, start, end):
    return page[page.index(f'id="{start}"'):page.index(f'id="{end}"')]


# ------------------------------------------------------------- attribution

def test_a_quarterly_report_is_the_publisher_only_of_what_could_not_be_read(c):
    """An article found through a quarterly report keeps its own publisher. The report is cited alone when the original was not read."""
    seen = {"secondary": 0, "other": 0}
    for d in c.library.docs.values():
        for found in d["discoveries"]:
            report = found["publisher"]
            led = library.consulted(d)
            seen["secondary" if led else "other"] += 1
            if led:
                assert not d["title"] and not d["accessed"] and led["publisher"] == report and d["original_url"], d["id"]
            else:
                assert d["publisher"] and (d["publisher"] != report or "globalccsinstitute.com" in d["url"]), d["id"]
    assert seen["secondary"] and seen["other"] > seen["secondary"]


def test_the_worked_example_names_its_own_publisher(c, saved):
    d = saved["rec-2026-q2-109"]
    assert "Global CCS Institute" not in d["pb"] and "Global CCS Institute" in d["dv"]
    row = next(r for r in rows("curation/evidence-originals.csv") if r["record_id"] == "2026-Q2#109")
    assert (d["pb"], d["ti"], d["url"]) == (row["publisher"], row["title"], row["url"])


def test_no_export_puts_a_reports_name_beside_an_address_it_did_not_publish(saved):
    for d in saved.values():
        if d.get("ou"):
            assert d["url"] != d["ou"] and "ti" in d and "Global CCS Institute" in d["pb"] + d.get("ti", ""), d["id"]
        elif "Global CCS Institute" in d.get("pb", ""):
            assert "globalccsinstitute.com" in d["url"], d["id"]


def test_a_headline_written_by_co2crc_is_never_given_as_a_title(c):
    headline = {r["id"]: r["headline"] for r in c.fresh}
    level = {r["record_id"]: r for r in rows("curation/evidence-originals.csv")}
    registered = {r["doc_id"]: r["title_source"] for r in rows("curation/evidence-documents.csv")}
    for d in c.library.docs.values():
        if d["title"] and d["level"] in ("recorded", "secondary"):
            pytest.fail(f'{d["id"]} has a title although no page was read')
        if d["title"] and len(d["records"]) == 1 and d["title"] == headline.get(d["records"][0]):
            assert level.get(d["records"][0], {}).get("title") == d["title"] or d["provenance"].get("title") or registered.get(d["id"]), d["id"]


def test_access_dates_come_from_a_reading_and_never_from_the_build(built):
    later = rd.load_context(built["fresh"], "2027-06-05", built)
    reviewed = max(r["reviewed"] for r in rows("curation/evidence-documents.csv") + rows("curation/evidence-originals.csv"))
    assert max(d["accessed"] for d in later.library.docs.values()) <= reviewed < "2027-06-05"


def test_a_date_that_was_not_found_differs_from_a_page_that_has_none(c):
    said = {c.library.gap(d, "published") for d in c.library.docs.values() if not d["published"]}
    assert "Undated: kept up to date, or shows no date" in said and "Read, and no date was found" in said


def test_every_missing_detail_is_listed_with_its_reason(c):
    listed = rows("model/evidence-exceptions.csv")
    report = json.loads((DATA / "model" / "evidence-report.json").read_text(encoding="utf-8"))
    for field, counts in report["missing"].items():
        assert counts["all"] == sum(counts["reasons"].values()) and counts["cited"] == sum(counts["reasons_cited"].values()), field
    assert listed and all(any("reason" in k and v for k, v in r.items()) for r in listed)


def test_the_monitoring_archive_is_unchanged(built):
    """Attribution work corrects how a record is shown. It adds no record, removes none and reassigns no identity."""
    ids = [r["id"] for r in built["fresh"]]
    assert len(ids) == len(set(ids)) == 652
    changed = [r["id"] for r in built["fresh"] if r.get("_fixed")]
    assert sorted(changed) == sorted(r["event_id"] for r in rows("curation/record-source-corrections.csv") if r["reviewed"] <= DAY or r["action"] == "version")


def test_a_source_correction_stops_applying_when_its_record_changes():
    fix = {"event_id": "x", "action": "replace", "recorded_url": "https://a.example/1", "url": "https://b.example/2", "published": "2026-01-02"}
    record = {"id": "x", "url": "https://a.example/1", "pub_date": "2026-05-01"}
    out = _curation.corrected_source(record, fix)
    assert out["url"] == "https://b.example/2" and out["pub_date"] == "2026-01-02" and record["url"] == "https://a.example/1"
    with pytest.raises(ValueError, match="has changed"):
        _curation.corrected_source({**record, "url": "https://c.example/3"}, fix)


def test_an_old_article_is_never_a_recent_event(c):
    old = [r for r in c.fresh if r.get("_older")]
    assert old and not any(ed.in_period(r, c.period) or rd.in_media_sample(r) for r in old)


def test_a_corrected_currency_is_converted_from_the_corrected_amount(built):
    r = next(r for r in built["fresh"] if r["id"] == "2026-Q2#91")
    rate = json.loads((DATA / "fx_rates.json").read_text(encoding="utf-8"))["history"]
    rate = [h for h in rate if h["as_of"] <= DAY][-1]["rates"]["CHF"]
    assert (r["amount"], r["currency"], r["amount_aud"]) == (41_700_000, "CHF", round(41_700_000 * rate))
    assert r["_recorded_money"] == (41_700_000, "EUR")


# ------------------------------------------------------------------ search
# The page script joins a word, a place and a project inside one claim. These helpers apply the same rule to the rows.

def holds(text, word):
    if re.search(r"[./\d]|[\u0e00-\u0eff\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]", word):
        return word in text
    return bool(re.search(rf"(?<![^\W_]){re.escape(word)}", text))


@pytest.fixture(scope="module")
def index(page):
    out = {}
    for attrs, body in re.findall(r'<tr class="library-row"([^>]*)>(.*?)</tr>', page, re.S):
        a = {k: html.unescape(v) for k, v in re.findall(r'data-(\w+)="([^"]*)"', attrs)}
        a["uses"] = []
        for marks, words in re.findall(r"<li([^>]*)>(<a class=\"uselink\".*?)</li>", body, re.S):
            m = {k: html.unescape(v) for k, v in re.findall(r'data-(\w+)="([^"]*)"', marks)}
            said = html.unescape(re.sub(r"<[^>]+>", "", words))
            a["uses"].append({"said": said, "all": library.folded(" ".join((said, m.get("t", ""), m.get("p", "")))), "c": m.get("c", "").split("|")})
        number = re.search(r"<summary>Used in (\d+) place", body)
        a["stated"] = int(number.group(1)) if number else 0
        out[a["doc"]] = a
    return out


def search(index, text, place=""):
    found = set()
    for key, a in index.items():
        rest = [w for w in library.folded(text).split() if not holds(a["s"], w)]
        scope = a.get("scope", "").split("|")
        if not rest and (not place or place in scope):
            found.add(key)
        elif any(all(holds(u["all"], w) for w in rest) and (not place or place in u["c"] or (u["c"] == [""] and place in scope)) for u in a["uses"]):
            found.add(key)
    return found


GORGON = {"chevron-epr-2026", "chevron-epr-2025", "chevron-gorgon-page", "gccsi-gsr-2026", "data-cer-credits", "data-cer-safeguard"}


@pytest.mark.parametrize("text", ["Gorgon", "Gorgon CCS", "gorgon ccs"])
@pytest.mark.parametrize("place", ["", "Australia"])
def test_both_gorgon_searches_find_every_source_with_and_without_australia(index, text, place):
    assert search(index, text, place) == GORGON


def test_a_country_is_never_borrowed_from_an_unrelated_claim(index):
    # The Global CCS Institute report supports claims about Norway and claims about Gorgon, but none about both.
    assert "gccsi-gsr-2026" in search(index, "", "Norway") and not search(index, "Gorgon", "Norway")


def test_moomba_and_northern_lights_keep_the_documents_found_before(index):
    assert {"santos-q3-2026", "beach-annual-2026", "santos-moomba-milestone", "santos-half-2026", "santos-moomba-page", "gccsi-gsr-2026", "data-cer-credits", "data-cer-safeguard"} <= search(index, "Moomba")
    assert {"no-budget-2027", "gassnova-accounts-2025", "abb-northern-lights", "northern-lights-annual-2025", "norway-el001", "norwegian-petroleum-ccs", "data-norway-injection"} <= search(index, "Northern Lights")


def test_every_claim_can_be_found_including_the_thirteenth_and_the_last(index, c):
    listed = 0
    for d in c.library.listed():
        if d["id"] not in index:
            continue
        uses = index[d["id"]]["uses"]
        # The number is counted from the links, and no claim is left out of the row.
        assert index[d["id"]]["stated"] == len(uses) and all(any(x["claim"] in u["said"] for u in uses) for x in d["claims"]), d["id"]
        listed += len(uses)
        for u in {id(u): u for u in (uses[12:13] + uses[-1:])}.values():
            assert d["id"] in search(index, re.sub(r"\(.*", "", u["said"])), (d["id"], u["said"])
    assert max(len(a["uses"]) for a in index.values()) > 50 and listed > 600


def test_a_cross_border_project_belongs_to_both_countries(index, c):
    shared = {n: h for n, h in c.library.names.home.items() if len(h) > 1}
    assert shared
    checked = 0
    for d in c.library.listed():
        for x, u in zip(d["claims"], index.get(d["id"], {}).get("uses", [])) if len(d["claims"]) == 1 else []:
            for name in set(x["projects"]) & set(shared):
                assert set(shared[name]) <= set(u["c"]), (d["id"], name)
                checked += 1
    assert checked or not any(set(x["projects"]) & set(shared) for x in c.library.claims)


def test_a_doi_an_accent_and_a_subscript_find_their_document(index):
    assert "bayanov-2026" in search(index, "10.1016/j.jgsce.2026.205985")
    assert search(index, "CO2 storage") == search(index, "CO₂ storage") != set()
    assert not search(index, "zzxqv")


def test_the_report_is_said_to_support_only_what_it_gives(index):
    said = [u["said"] for u in index["gccsi-gsr-2026"]["uses"] if "Gorgon" in u["said"]]
    assert said and all("design capture capacity" in x and "injection" not in x for x in said)


def test_maintenance_notes_do_not_reach_the_page(page, c):
    rows_ = rows("curation/evidence-originals.csv")
    for text in {r["next_action"] for r in rows_ if len(r["next_action"]) > 30} | {r["note"] for r in rows_ if len(r["note"]) > 30}:
        assert html.escape(text) not in page and text not in page, text


# ------------------------------------------------------ storage comparison

SUMMARY = {"annual_year": 2024, "incomplete_year": {"year": 2025}}


def entry(key, kind="project", storage="dedicated"):
    return {"source_project_id": key, "project_name": key.upper(), "country": "Norway", "storage_class": storage, "record_type": kind}


def amount(key, year, value, vintage="2026"):
    return {"source_project_id": key, "year": str(year), "actual_stored_mt": value, "source_vintage": vintage}


def seen(key, year, **changes):
    return ((key, str(year)), {"coverage": "full", "measure": "injected mass", "series": "a", "unit": "Mt CO2", "reason": "Read", "source_name": "S", "source_url": "https://s.example", **changes})


def compare(annual, entries, review):
    return sc.compare(annual, entries, SUMMARY, "10.1/x", dict(review))


def test_the_register_reconciles_with_the_reviewed_fixture(c):
    r = c.compared
    got = {k: (r[k]["earlier_count"], round(r[k]["earlier_mt"], 9), r[k]["later_count"], round(r[k]["later_mt"], 9)) for k in ("all", "both", "both_projects")}
    assert got == {"all": (49, 43.58340888, 29, 36.165611531), "both": (23, 24.96130748, 23, 35.716320531), "both_projects": (22, 21.38866688, 22, 28.716320531)}
    assert (r["only_earlier"], r["only_later"]) == (26, 6)
    chosen = [x for x in r["rows"] if x["in_strict_comparison"]]
    assert r["compared"] == len(chosen) == sum(len(g["ids"]) for g in r["by_measure"].values()) and all(x["earlier_coverage"] == x["later_coverage"] == "full" and x["earlier_measure"] == x["later_measure"] for x in chosen)
    assert not next(x for x in r["rows"] if x["project_name"].startswith("Moomba"))["in_strict_comparison"]
    assert "strict" not in r, "projects that report different measures have no common total"


def test_a_partial_first_year_is_left_out_and_never_scaled(c):
    r = compare([amount("a", 2024, "0.34"), amount("a", 2025, "1.3")], [entry("a")], [seen("a", 2024, coverage="partial"), seen("a", 2025)])
    assert r["compared"] == 0 and r["by_measure"] == {} and r["rows"][0]["decision"] == "Excluded: partial year" and r["rows"][0]["earlier_mt"] == 0.34


def test_a_new_edition_of_the_register_starts_with_nothing_compared(c):
    annual, projects = c.london_annual, [r for r in c.compared["rows"]]
    assert sc.reviewed("10.5281/zenodo.99999999") == {}
    r = sc.compare(annual, projects, c.london["summary"], "10.5281/zenodo.99999999", {})
    assert r["compared"] == 0 and r["by_measure"] == {}
    with pytest.raises(ValueError, match="two editions"):
        compare([amount("a", 2024, "1"), amount("a", 2025, "1", "2027")], [entry("a")], [])


def test_blank_is_unknown_and_zero_is_a_value():
    r = compare([amount("a", 2024, "0"), amount("a", 2025, "0.5"), amount("b", 2024, ""), amount("b", 2025, "2")], [entry("a"), entry("b")],
                [seen("a", 2024), seen("a", 2025), seen("b", 2024), seen("b", 2025)])
    assert (r["all"]["earlier_count"], r["all"]["later_count"], r["only_later"]) == (1, 2, 1)
    only = r["by_measure"]["injected mass"]
    assert only["earlier_mt"] == 0 and only["change"] is None and only["difference_mt"] == 0.5


def test_a_company_total_never_joins_the_projects_it_may_contain():
    r = compare([amount(k, y, "1") for k in "ab" for y in (2024, 2025)], [entry("a"), entry("b", "aggregate")], [seen(k, y) for k in "ab" for y in (2024, 2025)])
    assert r["both"]["earlier_count"] == 2 and r["both_projects"]["earlier_count"] == r["compared"] == 1


@pytest.mark.parametrize("change", [{"measure": "net of recycled CO₂"}, {"series": "b"}, {"unit": "Mt CO2e"}, {"coverage": "unknown"}, {"measure": ""}])
def test_changed_accounting_is_not_compared(change):
    r = compare([amount("a", 2024, "1"), amount("a", 2025, "2")], [entry("a")], [seen("a", 2024), seen("a", 2025, **change)])
    assert r["compared"] == 0 and r["rows"][0]["reason"]


def test_two_amounts_for_one_entry_and_year_are_refused():
    with pytest.raises(ValueError, match="two amounts"):
        compare([amount("a", 2024, "1"), amount("a", 2024, "2")], [entry("a")], [])


def test_growth_uses_the_totals_and_not_an_average_of_rates():
    r = compare([amount("a", 2024, "1"), amount("a", 2025, "2"), amount("b", 2024, "9"), amount("b", 2025, "9")], [entry("a"), entry("b")], [seen(k, y) for k in "ab" for y in (2024, 2025)])
    assert r["by_measure"]["injected mass"]["change"] == pytest.approx(0.1)


def test_the_page_says_so_when_nothing_can_be_compared(c):
    other = copy.copy(c)
    other.compared = sc.compare(c.london_annual, c.compared["rows"], c.london["summary"], c.london["doi"], {})
    said = ed.reader_text(charts.storage_comparison(other))
    assert "No defensible comparison is available." in said and "%" not in said.split("Reporting population")[0]


# ------------------------------------------------------- deployment wording

def test_deployment_is_described_as_a_net_change(page):
    text = ed.reader_text(section(page, "deployment-trend", "deployment-pipeline"))
    assert "Between 2024 and 2026, the reported number of operating CCS facilities more than doubled, rising from 50 to 113." in text and "increased by 33%, from 51 to 68 million tonnes" in text
    for value in ("+27", "+36", "54%", "47%", "+13", "+4", "25.5%", "6.3%"):
        assert value in text, value
    assert "Three annual observations are insufficient to determine whether this represents a sustained trend." in text
    assert "Annual additions to operating capture capacity slowed in 2026." in text and "increased by 13 million tonnes per year between 2024 and 2025, then increased by 4 million tonnes per year" in text
    whole = ed.reader_text(page)
    assert "More facilities are opening" not in whole and "not a fall in activity" not in whole and "grew 2.3 times" not in whole


def test_published_and_restated_totals_stay_apart(c):
    basis = {r["basis"] for r in c.history}
    assert len(basis) >= 2 and all(r["source_url"] and r["locator"] for r in c.history)


# ------------------------------------------------- workstream 4: one definition of each headline measure

def visible(html):
    return ed.reader_text(html)


def test_each_headline_measure_uses_one_wording_everywhere(page):
    from build_reliability_model import compute
    from build_dashboard import load_fx, load_records
    c = rd.load_context(load_records(load_fx()[0], DAY)[0], DAY, compute(DAY))
    m, text = rd.measures(c), visible(page)
    assert list(m) == ["operating", "capacity", "construction", "stored", "funding"]
    assert (m["operating"]["value"], m["capacity"]["value"], m["construction"]["value"], m["stored"]["value"], m["funding"]["value"]) == (
        "113", "68 million tonnes per year", "56 million tonnes per year", "421.7 million tonnes", "A$29.4 billion")
    for k in m.values():
        assert k["period"] and k["sources"] and k["how"] and k["text"] and k["cite"].startswith("Cite ")
        assert text.count(k["label"]) >= 2, k["label"]
    strip = visible(page[page.index('<ul class="four">'):page.index('id="week"')])
    for words in ("Operating CCS facilities 113 July 2026", "Operating design capture capacity 68 Mt/year July 2026",
                  "Design capture capacity under construction 56 Mt/year July 2026", "Recorded cumulatively by the London Register 421.7 Mt 1996–2025. 2025 reporting incomplete"):
        assert words in strip, words
    assert "Mt is one million tonnes" in strip and "Mt/year is a design rate" in strip and "not verified permanent storage" in strip
    assert 'class="rkpi' not in page, "the figures are not repeated at full size further down"


def test_the_opening_runs_from_the_figures_to_the_assessment(page):
    order = ['class="masthead"', '<nav class="sectionnav"', 'aria-label="Global indicators"', '<h2 id="week">', '<h2 id="assessment">', 'id="picture"', 'class="fundline"', 'id="freshness"']
    places = [page.index(x) for x in order]
    assert places == sorted(places)


def test_storage_is_never_called_permanent_or_avoided(page):
    text = visible(page)
    assert "Some reported volumes may include recycled CO₂" in text and "It is not verified permanent storage or avoided emissions" in text
    assert "Recorded geological CO₂ storage worldwide" not in text


def test_the_two_australian_constraints_are_attributed_and_not_overstated(page):
    start = page.index('<div class="why">')
    block = page[start:page.index("</div>", start)]
    text = visible(block)
    assert "two operating commercial CCS projects illustrate different constraints on storage performance." in text and "These constraints do not account for the whole difference" in text
    assert "CO2CRC assessment" in text and "9 November 2026" in text and "6 August 2026" in text and "22 October 2026" in text
    assert text.count("Chevron") == 1 and "Beach Energy" in text and "Santos" in text
    assert "1.30 Mt" not in page


# ------------------------------------------------- workstream 5: what is chosen for the week

def _week(c, records=(), rows=(), excluded=()):
    import copy
    fake = copy.copy(c)
    fake.fresh, fake.week_rows, fake.week_excluded = list(records), list(rows), list(excluded)
    return fake


@pytest.fixture(scope="module")
def ctx():
    from build_reliability_model import compute
    from build_dashboard import load_fx, load_records
    return rd.load_context(load_records(load_fx()[0], DAY)[0], DAY, compute(DAY))


def _event(n, headline, day="2026-12-28", kind="project-FID", status="committed", **more):
    return {"id": f"2026-12-29#9{n}", "briefing_date": "2026-12-29", "pub_date": day, "headline": headline, "instrument_type": kind, "commitment_status": status, "section": "news",
            "co2crc_relevance": "high", "summary": f"{headline}. The owners approved the investment.", "url": f"https://example.org/{n}", "source": "Example", "amount_aud": None, **more}


NAMES = ("Alpha terminal approved in Rotterdam", "Bravo hub financed in Alberta", "Charlie pipeline sanctioned in Louisiana", "Delta plant approved in Malaysia")


def _chosen(c, *a, **k):
    from dashboard_opening import week_items
    return [i["event_ids"] for i in week_items(_week(c, *a, **k))]


def test_a_week_with_many_events_shows_three_and_a_week_with_two_shows_two(ctx):
    events = [_event(n, name) for n, name in enumerate(NAMES)]
    assert len(_chosen(ctx, events)) == 3
    assert len(_chosen(ctx, events[:2])) == 2, "nothing is added to fill the third place"


def test_two_articles_about_one_event_take_one_place(ctx):
    events = [_event(0, NAMES[0]), _event(1, "Rotterdam: Alpha terminal approved by owners"), _event(2, NAMES[2])]
    assert len(_chosen(ctx, events)) == 2


def test_a_partial_list_does_not_hide_an_important_event(ctx):
    row = ctx.week_rows[0]
    events = [r for r in ctx.fresh if r["id"] in ed._ids(row["event_ids"])] + [_event(2, NAMES[2])]
    assert _chosen(ctx, events, [row]) == [row["event_ids"], "2026-12-29#92"]


def test_an_editors_exclusion_is_kept(ctx):
    events = [_event(0, NAMES[0]), _event(1, NAMES[1])]
    out = {**ctx.week_rows[0], "event_ids": "2026-12-29#90", "decision": "exclude"}
    assert _chosen(ctx, events, (), [out]) == ["2026-12-29#91"]
    # Another article about the excluded event does not bring it back.
    assert _chosen(ctx, [events[0], _event(3, "Alpha terminal approved: Rotterdam owners decide")], (), [out]) == []


def test_late_reports_are_counted_and_labelled_and_never_this_weeks_news(ctx):
    from dashboard_opening import this_week
    late = _event(0, NAMES[0], day="2026-12-20")
    assert _chosen(ctx, [late]) == []
    assert "One report recorded this week is dated earlier and is not counted as this week’s news." in visible(this_week(_week(ctx, [late])))


def test_a_quiet_week_and_an_interrupted_one_read_differently(ctx):
    from dashboard_opening import this_week
    quiet = _week(ctx)
    reached = [{"source": "facts", "technical_status": "reachable"}]
    quiet.coverage = {"days": [{"date": d, "feeds": reached} for d in ("2026-12-24", "2026-12-29", "2026-12-30")]}
    broken = _week(ctx)
    broken.coverage = {"days": [{"date": "2026-12-29", "feeds": [{"source": "facts", "technical_status": "unreachable"}]}, {"date": "2026-12-30", "feeds": reached}]}
    a, b = visible(this_week(quiet)), visible(this_week(broken))
    assert "No significant development dated within these seven days was verified." in a and "No significant development" in b
    assert "This was a quiet week, not a gap in monitoring." in a, a
    assert "Monitoring was incomplete" in b and "quiet week" not in b, b


def test_a_week_without_reviewed_rows_says_so_and_gives_no_opinion(ctx):
    from dashboard_opening import this_week
    html = this_week(_week(ctx, [_event(0, NAMES[0])]))
    assert "They have not had a separate editorial review." in html and "Why it matters" not in html


def test_the_reviewed_entries_say_what_is_not_automatic_or_adopted(page):
    week = visible(page[page.index('<h2 id="week">'):page.index('<h2 id="assessment">')])
    assert "The monitoring period affects how long operators must fund surveillance and retain responsibility following injection." in week
    assert "before it can apply for permission" in week and "Permission is not automatic" in week and "Australia" not in week
    assert "China consults on carbon credits for CO₂ mineralisation in industrial waste" in week and "different from conventional geological storage" in week
    assert "If adopted" in week and "Comments close on 8 January 2027" in week


def test_page_length_follows_the_screen_until_the_reader_chooses(page):
    script = page[page.rindex("<script>"):]
    assert "narrow.addEventListener('change'" in script and "if(!chosen&&size.value!==usual())" in script
    assert "chosen=!!kept.chosen" in script and "first:page*size.value" in script


def test_the_innovation_fund_tables_are_labelled_on_a_phone(page):
    block = page[page.index('id="eu-projects"'):]
    block = block[:block.index('id="nearby"')] if 'id="nearby"' in block else block[:20000]
    assert block.count("stackrows") >= 2 and 'data-h="Maximum grants"' in block and 'data-h="Planned start"' in block


# ------------------------------------------------- workstream 6: three printed forms

def brief_of(page):
    return page[page.index('<section class="printbrief"'):page.index("</section>", page.index('<section class="printbrief"'))]


def test_the_masthead_offers_three_printed_forms(page):
    head = page[page.index("<header"):page.index("</header>")]
    assert re.findall(r'data-print="(\w+)"', head) == ["brief", "brief", "report", "appendix"]
    assert "2 pages" in head and "About 15 pages" in head and "own print command also gives this report" in head


def test_the_brief_separates_the_two_periods_and_numbers_every_statement(page):
    brief = brief_of(page)
    text = visible(brief)
    assert "This week in CCS · 24–30 December 2026" in text and "Since the previous board edition · 25 October – 30 December 2026" in text
    listed = brief[brief.index("<h2>Sources</h2>"):]
    entries = [visible(x) for x in re.findall(r"<li>(.*?)</li>", listed, re.S)]
    gorgon = brief[brief.index("At Gorgon"):]
    marks = [int(n) for n in re.search(r"<sup>([\d, ]+)</sup>", gorgon).group(1).split(", ")]
    assert "Chevron" in entries[marks[0] - 1] and "p. 83; PDF page 89" in entries[marks[0] - 1]
    assert "Santos" in entries[marks[1] - 1] and "p. 14" in entries[marks[1] - 1]
    funding = brief[brief.index("Published CCS-specific programme limits"):]
    marks = [int(n) for n in re.search(r"<sup>([\d, ]+)</sup>", funding).group(1).split(", ")]
    assert len(marks) == 3 and all("https://" in entries[n - 1] for n in marks) and "official exchange rates of 29 December 2026" in text
    assert "Section 5 of the dashboard lists" not in text, "a paper copy must stand alone"


def test_every_printed_reference_number_has_one_entry(page):
    main = page[:page.index('<section class="printonly refs">')]
    refs = page[page.index('<section class="printonly refs">'):page.index('<section class="printbrief"')]
    numbers = {int(n) for n in re.findall(r' data-n="(\d+)"', main)}
    entries = re.findall(r"<li>(.*?)</li>", refs, re.S)
    assert numbers == set(range(1, len(entries) + 1)) and len(entries) == len(set(entries)) and len(entries) >= 20
    assert "reference list" in main and all("http" in e for e in entries)


def test_the_report_leaves_out_headings_whose_table_it_leaves_out(page):
    import dashboard_print as printed
    for name in printed.REPORT_OMITS:
        tag = re.search(rf'<h3[^>]*id="{name}"[^>]*>', page)
        assert tag and "norep" in tag.group(0), name
    kept = page.count('class="keep"')
    assert kept >= 5 and "The three limits that are added" in page, "the report keeps the tables that its figures rest on"


def test_paper_has_a_table_in_place_of_the_map(page):
    at = page.index("Countries with facilities in operation or under construction, July 2026</caption>")
    block = visible(page[at:at + 9000])
    assert "This table replaces the interactive map on paper." in block and "Australia 2 0 5.7 Mt/year 12.8 Mt" in block
    assert "Not published" in block and "No entry" in block, "an unknown value is not printed as zero"


def test_the_appendix_ignores_the_search_and_ordinary_printing_gives_the_report(page):
    css, script = page[page.index("@media print{"):page.index("</style>", page.index("@media print{"))], page[page.rindex("<script>"):]
    assert ".as-appendix #evidence-table tr[hidden]{display:table-row!important}" in css and "form || 'report'" in script
    assert "beforeprint" in script and "afterprint" in script and "scrollTo({top: was.y" in script


def test_the_swedish_limit_names_the_body_that_published_it(page):
    row = next(r for r in rows("curation/funding-programmes.csv") if r["programme_id"] == "se-beccs")
    assert row["source_url"].startswith("https://ec.europa.eu/") and row["source"].startswith("European Commission") and row["source_date"] == "2024-07-02"
    assert "SEK 36 billion" in row["public_note"]


def test_the_print_buttons_keep_their_place_on_a_phone(page):
    assert ".masthead>div:not(.printmenu){grid-row:2" in page, "the title moves to a second row and the buttons stay beside the logo"


# ------------------------------------------------- workstream 7: later editions, built in isolation

import dashboard_design as design  # noqa: E402
import dashboard_opening as opening  # noqa: E402
import publication_checks as checks  # noqa: E402
from test_dashboard_followup import simulate  # noqa: E402,F401

LATER = "https://www.globalccsinstitute.com/synthetic-2027.pdf"


def history_row(series, period, edition, facilities, capacity, basis="As originally published", when=None):
    return {"series": series, "period": period, "observation_date": when or f"{period}-07-31", "report_edition": edition, "facilities": str(facilities), "capacity_mtpa": str(capacity), "unit": "Mt CO₂/year",
            "definition": "Synthetic row for a test", "scope": "Worldwide", "coverage": "Complete for the report", "basis": basis, "revision": "", "source_name": f"Global CCS Institute, Global Status of CCS {edition}",
            "locator": "p. 1", "source_url": LATER, "reviewed": "2026-12-30"}


SYNTHETIC = [history_row("operating", "2027", "2027", 120, 65), history_row("construction", "2027", "2027", 55, 50), history_row("advanced", "2027", "2027", 310, 255),
             history_row("early", "2027", "2027", 350, 150), history_row("all-stages", "2027", "2027", 835, 520)]


def newer_gccsi(facilities=120, capacity=65):
    def change(summary):
        g = summary["gccsi"]
        g["previous_edition"] = {**g["global"], "edition": g["edition"], "data_asof": g["data_asof"], "source_url": g["source_url"]}
        g.update(edition="2027", dataset="Global Status of CCS 2027", data_asof="2027-07-31", retrieval_date="2027-10-12", edition_note="", source_url=LATER)
        g["global"] = {**g["global"], "operating_facilities": facilities, "operating_capacity_mtpa": capacity, "construction_facilities": 55, "construction_capacity_mtpa": 50, "pipeline_capacity_mtpa": 520, "pipeline_facilities": 835}
    return change


@pytest.fixture(scope="module")
def synthetic_2027(simulate):  # noqa: F811
    original = rd.read_csv
    with pytest.MonkeyPatch.context() as m:
        m.setattr(rd, "read_csv", lambda path: original(path) + (SYNTHETIC if path.name == "gccsi-history.csv" else []))
        return simulate("2027-10-16", change=newer_gccsi(), editions=("2027-10-09",))


def test_a_fall_in_capacity_beside_a_rise_in_the_count(synthetic_2027):
    out, text = synthetic_2027, visible(synthetic_2027)
    assert "The number of operating facilities rose 6%, from 113 to 120. Design capture capacity fell 4%, from 68 to 65 million tonnes per year." in text and "July 2026 to July 2027" in text
    assert "(120 − 113) ÷ 113 = 6.1947%" in text or "(120 − 113) ÷ 113 = 6.1947%" in html.unescape(out)
    assert "(65 − 68) ÷ 68 = -4.4118%" in html.unescape(out) or "(65 − 68) ÷ 68 = −4.4118%" in html.unescape(out)
    assert not re.search(r"(grew|increased|rose) by (about )?[-−]", text) and "annual design capture capacity increased by 27%, from 51 to 65 million tonnes" in text
    table = visible(out[out.index("Change between the reported counts"):out.index('id="history"')])
    assert "+7" in table and "−3 Mt/year" in table and "47% 6%" in table and "−4.4%" in table
    # The falling bar is drawn to the left of zero.
    bars = re.findall(r'left:([\d.]+)%;width:([\d.]+)%', design.change_bars([{"name": "a", "values": "", "change": 7 / 113}, {"name": "b", "values": "", "change": -3 / 68}]))
    assert bars[1][0] == "0.00" and float(bars[0][0]) == pytest.approx(float(bars[1][1]), abs=0.02)


def test_every_label_and_source_moves_to_the_new_edition(synthetic_2027):
    out, text = synthetic_2027, visible(synthetic_2027)
    assert "July observations in 2024, 2025, 2026 and 2027" in text and "Operating CCS facilities 120 July 2027" in text
    figure = out[out.index('id="history"'):]
    figure = figure[:figure.index("</figure>")]
    assert "Global Status of CCS 2027" in figure and "2024–2027" in figure and "120" in figure
    brief = visible(brief_of(out))
    assert "77 → 113" not in brief and "113 → 120" in brief and "68 → 65 Mt/year" in brief
    # Three years with one basis became four. The caution about a trend counts them.
    assert "Four annual observations are insufficient" in text


def test_synthetic_values_stay_out_of_the_accepted_data():
    for path in (DATA / "curation" / "gccsi-history.csv", DATA / "model" / "summary.json"):
        assert "synthetic" not in path.read_text(encoding="utf-8-sig").lower() and "2027-07-31" not in path.read_text(encoding="utf-8-sig")


def test_a_new_calendar_year_changes_no_observation(simulate):  # noqa: F811
    text = visible(simulate("2027-01-09", editions=("2026-12-30",)))
    assert "Operating CCS facilities 113 July 2026" in text and "1996–2025. 2025 reporting incomplete" in text and "Reporting for 2025 is incomplete" in text
    assert "113 July 2027" not in text and "July 2026 to July 2027" not in text and "77 → 113" in text and "projection for 2026" not in text


def _history(ctx, *rows_):
    fake = copy.copy(ctx)
    fake.history = list(rows_)
    return fake


def test_one_observation_gives_no_comparison_and_equal_ones_give_no_direction(ctx):
    one = _history(ctx, history_row("operating", "2026", "2026", 113, 68), history_row("construction", "2026", "2026", 59, 56))
    assert charts.deployment_trend(one) == "" and charts.deployment_history(one) == ""
    level = {"operating": (113, 68), "construction": (59, 56), "advanced": (308, 253), "early": (352, 145), "all-stages": (832, 522)}
    same = _history(ctx, *(history_row(s, y, y, *v) for s, v in level.items() for y in ("2025", "2026")))
    text = visible(charts.deployment_trend(same))
    assert "did not change" in text and "0%" in text and "grew" not in text and "Two observations are insufficient" in text


def test_a_revised_earlier_year_uses_the_newer_value_and_keeps_the_first(ctx):
    rows_ = [r for r in ctx.history] + [{**history_row("operating", "2025", "2026", 79, 64, "Restated on a consistent basis", "2025-07-28"), "revision": "First published as 77", "report_edition": "2026"}]
    revised = _history(ctx, *[r for r in rows_ if not (r["series"] == "operating" and r["period"] == "2025" and r["report_edition"] == "2026" and r["facilities"] != "79")])
    assert "79" in visible(charts.deployment_history(revised)) and "First published as 77" in visible(charts.published_and_restated(revised))


def test_a_missing_older_report_and_a_zero_base(ctx):
    kept = _history(ctx, *[r for r in ctx.history if r["period"] != "2025"])
    text = visible(charts.deployment_trend(kept))
    assert "2025" not in text and "annual observations" not in text
    zero = {"operating": (0, 0), "construction": (59, 56), "advanced": (308, 253), "early": (352, 145), "all-stages": (719, 454)}
    now = {"operating": (5, 2), "construction": (59, 56), "advanced": (308, 253), "early": (352, 145), "all-stages": (724, 456)}
    said = visible(charts.deployment_trend(_history(ctx, *(history_row(s, "2025", "2025", *v) for s, v in zero.items()), *(history_row(s, "2026", "2026", *v) for s, v in now.items()))))
    assert "+5" in said and "Not calculated" in said and "inf" not in said
    assert ed.growth_at(5, 0, 1) == "Not calculated" and ed.moved(5, 0) == "increased from zero" and ed.growth_at(None, 5, 1) == "Not calculated"


def test_a_fully_reported_year_loses_its_warning(simulate):  # noqa: F811
    def full(summary):
        summary["london"]["summary"].update(incomplete_year=None)
    out = simulate("2027-10-16", change=full, editions=("2027-10-09",))
    strip = visible(out[out.index('<ul class="four">'):out.index('id="week"')])
    assert "1996–2025" in strip and "incomplete" not in strip


# ------------------------------------------------- the checks that every weekly build runs

@pytest.fixture(scope="module")
def finished(ctx, page):
    parts = {"deployment": page[page.index('id="deployment"'):page.index('id="australia"')]}
    return ctx, parts, brief_of(page), page


def test_this_edition_has_no_publication_error(finished):
    found = checks.run(*finished)
    assert found["errors"] == [] and any("no publication date" in w for w in found["warnings"]), "an undated document is a warning"


@pytest.mark.parametrize("old, new, words", [
    ('href="#composition"', 'href="#nowhere"', "do not exist"),
    ("<b>68 Mt/year</b>", "<b>69 Mt/year</b>", "the strip does not show 68 Mt/year"),
    ("rose 47%", "rose −47%", "contrary sign")])
def test_a_fault_on_the_page_is_an_error(finished, old, new, words):
    c, parts, brief, page = finished
    assert old in page
    assert any(words in e for e in checks.run(c, parts, brief, page.replace(old, new, 1))["errors"])


def test_a_chart_and_its_citation_must_cover_the_same_years(finished):
    c, parts, brief, page = finished
    i = page.index('data-cite="', page.index('id="history-storage"'))
    broken = page[:i] + page[i:].replace("1996–2025", "1996–2024", 1)
    assert any('chart "history-storage"' in e for e in checks.run(c, parts, brief, broken)["errors"])


def test_a_trend_in_an_unfinished_year_is_an_error(ctx):
    claim = {"deployment": "<p>The London Register shows that recorded storage fell in 2025.</p>"}
    assert checks.incomplete(ctx, claim) and not checks.incomplete(ctx, {"deployment": "<p>The register is lower for 2025. Reporting is incomplete, so recorded storage fell only in appearance.</p>"})


def test_a_report_named_as_publisher_of_another_site_is_an_error(ctx):
    fake = copy.copy(ctx)
    fake.library = copy.copy(ctx.library)
    fake.library.docs = {"x": {**next(iter(ctx.library.docs.values())), "id": "x", "url": "https://example.org/a", "publisher": "Global CCS Institute"}}
    assert "example.org" in checks.attribution(fake)[0]
    with pytest.raises(checks.PublicationError):
        checks.report({"errors": checks.attribution(fake), "warnings": []})
    checks.report({"errors": [], "warnings": ["an undated document"]})


def test_two_bodies_named_jointly_keep_both_names(ctx):
    fake = copy.copy(ctx)
    fake.library = copy.copy(ctx.library)
    fake.library.docs = {"x": {**next(iter(ctx.library.docs.values())), "id": "x", "url": "https://www.ogci.com/a", "publisher": "OGCI / Global CCS Institute"}}
    assert checks.attribution(fake) == []


def test_the_survey_is_not_tied_to_a_client_its_source_does_not_name(page):
    text = visible(page)
    assert "seismic survey in the Bonaparte Basin, offshore northern Australia" in text and "It does not name the client." in text
    assert "seismic survey over the proposed Bonaparte CCS site" not in text


def test_every_use_of_a_document_leads_to_a_part_that_exists(page):
    ids = set(re.findall(r'\sid="([^"]+)"', page))
    assert set(re.findall(r'class="uselink" href="#([^"]+)"', page)) <= ids


def test_a_total_rounds_the_same_whatever_added_it():
    # Python 3.12 adds decimals more exactly than earlier versions. The page must not depend on that.
    assert ed.rounded(20.349999999999998, 1) == ed.rounded(20.35, 1) == ed.rounded(20.350000000000001, 1)
    assert str(ed.rounded(1.1499999999999999, 1)) == "1.2" and str(ed.rounded(1.1499, 1)) == "1.1" and str(ed.rounded(-1.15, 1)) == "-1.2"
