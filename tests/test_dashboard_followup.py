"""The current edition and unattended future editions (see dashboard/EDITORIAL_STYLE_GUIDE.md).

The page as readers receive it is checked against its own embedded evidence, so a new
edition does not break these tests. Simulations use temporary folders and invented records.
"""

import copy
import csv
import json
import re
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

import pytest

import _curation
import _funding
import build_dashboard as bd
import build_reliability_model as model
import dashboard_editorial as ed
import reliability_dashboard as rd
from test_dashboard_editorial import DATA, HOLIDAY, ROOT, day, rows, section

EDITION = json.loads((DATA / "model" / "summary.json").read_text(encoding="utf-8"))["as_of"]
FX, _ = bd.load_fx()


@pytest.fixture(scope="module")
def simulate(tmp_path_factory):
    """Build any edition with invented records, coverage, datasets and a history of editions."""
    def make(when, extra=(), links=(), coverage=None, editions=("2026-10-24", "2026-12-26"), change=None, only=None, stages=()):
        folder = tmp_path_factory.mktemp("edition")
        history = folder / "history"
        history.mkdir()
        for name in editions:
            (history / f"{name}.html").write_text("")
        load, read, read_page = bd.load_records, model.read_csv, rd.read_csv
        compute = model.compute

        def records(fx, upto=None):
            fresh, radar, stats = load(fx, upto)
            if only:
                fresh = [r for r in fresh if only(r)]
            return fresh + [dict(r) for r in extra if r["briefing_date"] <= (upto or when)], radar, stats

        def computed(upto):
            built = compute(upto)
            if change:
                built = copy.deepcopy(built)
                change(built["summary"])
            return built

        with pytest.MonkeyPatch.context() as m:
            m.setattr(bd, "OUT_HTML", str(folder / "index.html"))
            m.setattr(bd, "SNAP_DIR", str(folder / "snapshots"))
            m.setattr(rd, "SNAPSHOTS", history)
            m.setattr(bd, "load_records", records)
            m.setattr(model, "read_csv", lambda path: read(path) + (list(links) if path.name == "event-crosswalk.csv" else []))
            m.setattr(rd, "read_csv", lambda path: read_page(path) + (list(stages) if path.name == "stage-changes.csv" else []))
            m.setattr(model, "compute", computed)
            m.setattr(model, "coverage_for", lambda upto: coverage or {"as_of": upto, "days": [day("2026-12-24")]})
            m.setattr("sys.argv", ["build_dashboard.py"])
            m.setenv("BUILD_DATE", when)
            bd.main()
        return (folder / "index.html").read_text(encoding="utf-8")
    return make


@pytest.fixture(scope="module")
def built():
    return model.compute(EDITION)


@pytest.fixture(scope="module")
def page(tmp_path_factory):
    """The actual current edition, with its real history of editions."""
    folder = tmp_path_factory.mktemp("current")
    with pytest.MonkeyPatch.context() as m:
        m.setattr(bd, "OUT_HTML", str(folder / "index.html"))
        m.setattr(bd, "SNAP_DIR", str(folder / "snapshots"))
        m.setattr("sys.argv", ["build_dashboard.py"])
        m.setenv("BUILD_DATE", EDITION)
        bd.main()
    return (folder / "index.html").read_text(encoding="utf-8")


def embedded(page, name):
    return json.loads(re.search(rf'id="{name}">(.*?)</script>', page, re.S).group(1))


def evidence(page):
    head, *body = embedded(page, "funding-data")
    return [dict(zip(head, r)) for r in body]


def archive(page):
    """Each archive row as {attribute: value, 'title': ...}, read from the page itself."""
    out = []
    for tag, body in re.findall(r'<tr class="evidence-row"([^>]*)>(.*?)</tr>', page, re.S):
        row = {k: v.replace("&amp;", "&").replace("&#x27;", "'").replace("&quot;", '"') for k, v in re.findall(r'data-(\w+)="([^"]*)"', tag)}
        row["title"] = re.search(r'class="source-title">(.*?)</span>', body, re.S).group(1)
        row["html"] = body
        out.append(row)
    return out


def programme(**kw):
    return {"programme_id": "p", "parent_id": None, "country": "Norway", "programme": "P", "scope": "ccs-specific", "currency": "USD", "amount": 100,
            "ccs_amount": 100, "limit_group": "dedicated", "limit_reason": "r", "amount_basis": "published limit", "qualifier": "", "public_note": "", **kw}


# --------------------------------------------------- 1 and 2. funding rules

def test_a_programme_inside_another_is_counted_once():
    child = programme(programme_id="c", parent_id="p", limit_group="within-parent", amount=30, ccs_amount=30)
    found = _funding.reconcile([programme(), child], {"USD": 2})
    assert found["summary"]["dedicated_limit_aud"] == 200
    assert found["summary"]["dedicated_limit_programmes"] == 1
    assert [r["added_aud"] for r in found["rows"]] == [200, None]


@pytest.mark.parametrize("bad,why", [
    ([programme(), programme(programme_id="c", parent_id="p", amount=30, ccs_amount=30)], "within-parent"),         # partial overlap is not added
    ([programme(), programme(programme_id="c", parent_id="p", limit_group="within-parent", amount=130, ccs_amount=130)], "exceed"),
    ([programme(), programme(programme_id="renamed", programme="P, new name")], "renamed"),
    ([programme(), programme()], "twice"),
    ([programme(amount_basis="indicative estimate")], "published limit"),
    ([programme(amount_basis="budget estimate")], "published limit"),
    ([programme(ccs_amount=None)], "published CCS amount"),
    ([programme(ccs_amount=101)], "exceeds"),
    ([programme(limit_group="whole-programme")], "share"),
    ([programme(limit_group="no-limit", amount_basis="no published limit")], "uncapped"),
    ([programme(parent_id="nowhere", limit_group="within-parent")], "unknown parent"),
    ([programme(limit_reason="")], "no reason")])
def test_amounts_that_would_mislead_are_refused(bad, why):
    with pytest.raises(ValueError, match=why):
        _funding.validate_programmes(bad)


def test_a_new_name_does_not_change_a_total():
    before = _funding.reconcile([programme()], FX)["summary"]
    assert _funding.reconcile([programme(programme="Another name")], FX)["summary"] == before


def test_unknown_amounts_and_uncapped_credits_stay_unknown():
    credit = programme(amount=None, ccs_amount=None, limit_group="no-limit", amount_basis="no published limit")
    found = _funding.reconcile([credit], FX)
    assert found["summary"]["dedicated_limit_aud"] is None and found["rows"][0]["amount_aud"] is None
    assert _funding.to_aud(5, "XXX", FX) is None and _funding.to_aud(0, "USD", FX) == 0


def test_a_ceiling_or_a_selection_is_never_a_payment():
    decision = {"decision_id": "d", "programme_id": "p", "included_in": None, "stage": "paid", "amount_type": "ceiling"}
    with pytest.raises(ValueError, match="not a payment"):
        _funding.validate_decisions([decision], [programme()])
    with pytest.raises(ValueError, match="not a payment"):
        _funding.validate_decisions([dict(decision, stage="contracted", amount_type="payment")], [programme()])
    for r in _curation.load_funding_decisions():
        assert (r["stage"] == "paid") == r["payment_status"].startswith("paid"), r["decision_id"]


def test_mixed_money_stays_out_of_the_dedicated_category():
    base = {"_basis": "government-funding", "_funder_type": "government", "commitment_status": "committed"}
    kinds = {scope: _funding.funding_category(dict(base, _ccs_scope=scope)) for scope in ("dedicated", "mixed", "proposed", None)}
    assert len(set(kinds.values())) == 4 and kinds[None] in _funding.NOT_ADDED
    assert kinds["dedicated"] != kinds["mixed"]


def test_uk_planned_spending_is_not_counted_as_withdrawn_support(page, built):
    withdrawn = [r for r in built["commitments"] if r["category"] == "withdrawn_or_redirected_public_funding" and r["additive"] == "yes"]
    assert all(r["reported_value_aud"] < 20e9 for r in withdrawn if r["reported_value_aud"] != "")
    funding = ed.reader_text(section(page, "funding"))
    assert "had not been committed to projects" in funding and "not counted as withdrawn support" in funding


def test_several_articles_on_one_announcement_are_counted_once(built):
    copies = [r for r in built["commitments"] if r["duplicate_of"]]
    assert copies and all(r["additive"] == "no" and r["reported_value_aud"] == "" for r in copies)


# ----------------------------------------------------- 3. totals reconcile

def test_every_funding_total_can_be_rebuilt_from_the_evidence_on_the_page(page, built):
    data = evidence(page)
    limits = [r for r in data if r["record_type"] == "Programme limit"]
    counted = [r for r in limits if r["added_to_dedicated_total"] == "yes"]
    whole = [r for r in limits if r["classification"] == _funding.LIMIT_GROUP["whole-programme"][0]]
    dedicated_aud = sum(round(float(r["ccs_amount_original_currency"]) * float(r["exchange_rate_to_aud"])) for r in counted)
    whole_aud = sum(round(float(r["original_amount"]) * float(r["exchange_rate_to_aud"])) for r in whole)
    text, funding = ed.reader_text(page), ed.reader_text(section(page, "funding"))
    assert f"{ed.money(dedicated_aud)} Published CCS-specific programme limits" in text and f"separate CCS funding limits totalling {ed.money(dedicated_aud)}" in funding and f"Together these limits total {ed.money(dedicated_aud)}" in ed.reader_text(rd.programme_statement(rd.load_context(built["fresh"], EDITION, built)))
    assert f"{_funding.LIMIT_GROUP['dedicated'][0]}: {ed.money(dedicated_aud)} in total" in funding
    assert f"{_funding.LIMIT_GROUP['whole-programme'][0]}: {ed.money(whole_aud)} in total" in funding
    assert all(r["reason"] for r in limits), "a programme left out of a total has no reason"
    # The map uses the same amounts. European Union measures are the one stated difference.
    countries = embedded(page, "ccs-map-data")["countries"]
    assert sum(d["funding"].get("dedicated_aud") or 0 for d in countries.values()) == dedicated_aud
    bloc = sum(round(float(r["amount_aud"])) for r in whole if r["country"] == "European Union")
    assert sum(d["funding"].get("whole_aud") or 0 for d in countries.values()) == whole_aud - bloc
    assert "European Union-wide funding" in ed.reader_text(section(page, "map"))
    # The model file and the citation rest on the same rows.
    assert built["summary"]["funding"]["dedicated_limit_aud"] == dedicated_aud
    card = page[page.index('class="strip"'):page.index('id="freshness"')]
    assert all(ed.esc(r["source_link"]) in card for r in counted)


def test_announcements_reconcile_between_the_table_the_regions_and_the_map(page, built):
    listed = [r for r in evidence(page) if r["record_type"] == "Announcement" and not r["reason"].startswith("Another report")]
    region = section(page, "map")
    for kind, category in (("Dedicated to CCS", "ccs_public_funding_event"), ("Also covers other technologies", "mixed_public_funding")):
        total = sum(float(r["amount_aud"]) for r in listed if r["classification"] == kind)
        assert total == sum(r["reported_value_aud"] for r in built["regional_money"] if r["category"] == category)
        assert ed.money(total) in ed.reader_text(section(page, "funding")) and ed.money(total) in ed.reader_text(region)
    single = sum(float(r["amount_aud"]) for r in listed if r["classification"] == "Dedicated to CCS" and r["country"] in embedded(page, "ccs-map-data")["countries"])
    assert sum(d["news"].get("public_aud") or 0 for d in embedded(page, "ccs-map-data")["countries"].values()) == pytest.approx(single)


def test_amounts_name_their_rate_and_unconverted_ones_say_so(page):
    for r in evidence(page):
        if r["amount_aud"] != "":
            assert float(r["exchange_rate_to_aud"]) > 0 and r["exchange_rate_date"], r["record_id"]
            assert float(r["amount_aud"]) == pytest.approx(float(r["original_amount"]) * float(r["exchange_rate_to_aud"]), abs=1)
        assert r["source"], r["record_id"]
        if r["original_amount"] != "":
            assert (r["amount_aud"] != "") == (r["currency"] in FX), r["record_id"]
    # A currency without a rate stays unconverted. It is never treated as zero or as Australian dollars.
    assert _funding.to_aud(100, "XXX", FX) is None


# -------------------------------------------------- 4. operator disclosures

def disclosure(**kw):
    return {"project_id": "x", "measure": "annual_injection", "value": "1", "unit": "t CO2e", "period_start": "2025-07-01", "period_end": "2026-06-30",
            "full_period": "yes", "source_date": "2026-11-09", "retrieved": "2026-12-29", "volume_basis": "gross", **kw}


def test_the_newest_reporting_period_wins_not_the_latest_reading():
    new = disclosure()
    old = disclosure(value="2", period_start="2023-07-01", period_end="2024-06-30", source_date="2025-11-05", retrieved="2027-03-01")
    assert model.latest_disclosure([new, old], "x", "annual_injection") is new
    assert model.latest_disclosure([old, new], "x", "cumulative_injection") is None


def test_disclosures_published_after_an_edition_are_not_used():
    for when in ("2026-07-01", "2026-10-01", EDITION):
        for r in model.performance_by(when):
            assert (r["source_date"] or r["retrieved"]) <= when and r["period_end"] <= when
    before = model.latest_disclosure(model.performance_by("2026-11-08"), "au-gorgon-ccs", "annual_injection")
    after = model.latest_disclosure(model.performance_by("2026-11-09"), "au-gorgon-ccs", "annual_injection")
    assert before["period_end"] < after["period_end"]


@pytest.mark.parametrize("other", [{"unit": "t CO2"}, {"period_end": "2026-08-09"}, {"period_start": "2024-07-01"}, None])
def test_a_share_needs_the_same_period_and_unit(other):
    available = disclosure(measure="available_for_injection", value="4")
    assert rd.share_injected(disclosure(), available) == "25.0%"
    assert rd.share_injected(disclosure(), None if other is None else dict(available, **other)) == ""


def test_partial_years_are_marked_and_never_scaled(page):
    partial = [r for r in rows("curation/facility-performance.csv") if r["full_period"] != "yes" and r["measure"] == "annual_injection"]
    assert partial and all("not been scaled up" in rd.partial_year(r) for r in partial)
    assert "not been scaled up" in ed.reader_text(section(page, "australia"))


def test_gorgon_share_is_not_described_as_use_of_capacity(page, built):
    latest = built["summary"]["australia"]["latest"]["au-gorgon-ccs"]
    share = rd.share_injected(latest["annual_injection"], latest["available_for_injection"])
    au = ed.reader_text(section(page, "australia"))
    assert share == "26.3%" and "Gorgon injected about one-quarter of the reservoir CO₂ available for injection in 2025–26." in au
    assert all(x in au for x in (share, "1,456,124", "4,089,162", "5,545,286")) and 1456124 + 4089162 == 5545286
    assert "does not measure compliance with a regulatory condition or use of the design capacity" in au


# ----------------------------------------------- 5. rounding and precision

@pytest.mark.parametrize("value,shown", [
    (1.25, "1.3 Mt"), (1.685, "1.7 Mt"), (16, "16.0 Mt"), (0.07, "0.07 Mt"), (384.5999, "384.6 Mt"), (0, "0.0 Mt")])
def test_quantities_round_half_up_once(value, shown):
    assert ed.mt(value) == shown


def test_a_positive_quantity_is_never_rounded_to_zero():
    for value in (0.0025, 0.004, 0.00001):
        assert not re.match(r"0(\.0+)? ", ed.mt(value)) and not re.match(r"0(\.0+)? ", ed.tonnes(value))


@pytest.mark.parametrize("value,shown", [
    (673_000_000, "A$673 million"), (390_400_000, "A$390 million"), (10_200_000, "A$10.2 million"), (29_522_877_000, "A$29.5 billion")])
def test_money_drops_only_decimals_that_say_nothing(value, shown):
    assert ed.money(value) == shown


def test_exports_keep_the_recorded_precision(page, built):
    records = {r["headline"]: r for r in built["fresh"]}
    checked = 0
    for r in archive(page):
        source = next((v for k, v in records.items() if ed.esc(k) == r["title"]), None)
        if source and source.get("capacity_mtpa") is not None:
            assert float(r["capacity"]) == source["capacity_mtpa"]
            checked += 1
    assert checked > 20


# --------------------------------------------------- 6. archive geography

NAMED_CASES = [("proyek-lng-masela", "Indonesia"), ("uk-awards-5-new-carbon-storage", "United Kingdom"), ("fluor-wins-new-carbon-capture", "Canada"),
               ("abb-awarded-additional-contracts", "Norway"), ("google-backed-illinois-power-plant", "United States")]


@pytest.mark.parametrize("address,country", NAMED_CASES)
def test_named_records_are_filed_under_the_right_country(page, address, country):
    found = [r for r in archive(page) if address in r.get("url", "")]
    assert found and all(r["region"] == country and country in r["countries"].split("|") for r in found)


def test_acorn_ownership_records_are_in_the_united_kingdom(page):
    found = [r for r in archive(page) if r.get("project") == "Acorn CCS"]
    assert len(found) >= 2 and {r["region"] for r in found} == {"United Kingdom"}


def test_each_record_is_counted_in_one_region(page, built):
    shown = Counter(model.region_for(r["region"]) if r["region"] not in (*model.SCOPE_BUCKET.values(), model.UNREVIEWED_PLACE) else r["region"] for r in archive(page))
    assert dict(shown) == {r["region"]: r["events"] for r in built["regional"]}
    assert sum(shown.values()) == len(built["fresh"]) == len(archive(page))


def test_the_map_and_the_archive_filter_find_the_same_records(page):
    countries = embedded(page, "ccs-map-data")["countries"]
    found = Counter(c for r in archive(page) for c in set(r.get("countries", "").split("|")) if c)
    for name, d in countries.items():
        assert (d["news"].get("developments") or 0) == found.get(name, 0), name


def test_original_titles_are_kept_exactly(page, built):
    assert Counter(r["title"] for r in archive(page)) == Counter(ed.esc(r["headline"]) for r in built["fresh"])


def test_uncertain_matches_are_not_claims_of_exclusion(page):
    assert "association unconfirmed" not in page
    labels = {r["register"] for r in archive(page)}
    assert labels <= {"In the selected register", "Outside the selected register", "No register link", "General item"}
    reviewed = {r["event_id"] for r in rows("entities/event-crosswalk.csv") if r["register_status"] == "outside"}
    assert sum(r["register"] == "Outside the selected register" for r in archive(page)) <= len(reviewed)
    for name in ("Abadi (Masela) LNG", "Northern Lights Phase 2", "Broadwing Energy", "Acorn CCS"):
        assert any(r.get("project") == name for r in archive(page)), name
        assert name not in {r["canonical_name"] for r in rows("entities/projects.csv")}


def test_corrected_records_link_to_their_correction(page):
    ids = [i for r in archive(page) for i in (r.get("correction") or "").split("|") if i]
    assert ids and all(f'id="rev-{i}"' in page for i in ids)
    bonaparte = next(r for r in archive(page) if "takes full control" in r["title"])
    assert "Subsequent clarification available" in bonaparte["html"]


def test_display_aliases_change_the_label_and_not_the_source(page):
    for r in rows("curation/display-aliases.csv"):
        assert ed.display_name(r["original"]) == r["display"] and r["basis"], r
        assert r["display"] == " ".join(r["display"].split())
    names = json.dumps(embedded(page, "ccs-map-data"), ensure_ascii=False)
    assert "Snøhvit" in names and "Snohvit" not in names and "Chevron Gorgon" not in names


# --------------------------------------------- 7. text, map and public data

def keys_of(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from keys_of(v)
    elif isinstance(value, list):
        for v in value:
            yield from keys_of(v)


def test_public_data_holds_only_fields_the_page_uses(page):
    data = embedded(page, "ccs-map-data")
    raw = json.dumps(data, ensure_ascii=False)
    assert not re.search(r"\b\d{4}-(\d{2}-\d{2}|Q\d)#\d+", raw), "a record number reached the map data"
    assert not {k for k in keys_of(data["countries"]) if re.search("weight|drawdown|quote|corpus|review|_id$", k)}
    for d in data["countries"].values():
        for p in d["funding"].get("programmes", []):
            assert set(p) <= set(bd.PUBLIC_PROGRAMME)
    for text in (raw, json.dumps(embedded(page, "funding-data"), ensure_ascii=False)):
        found = set(ed.prohibited_terms(re.sub(r'"https?://[^"]*"', '""', text)))
        assert not found - {"unmapped"}, found
        assert not re.search(r"\bpot\b|DERIVED FIGURE|previously carried|corpus", text)


def test_no_internal_note_ships_anywhere_in_the_file(page):
    notes = [r[k] for name in ("funding-programmes", "funding-decisions", "funding-enrichment", "periodic-record-links", "media-review", "source-updates")
             for r in rows(f"curation/{name}.csv") for k in ("note", "quote") if len(r.get(k) or "") > 40]
    assert notes and not [n for n in notes if ed.esc(n) in page or json.dumps(n, ensure_ascii=False)[1:-1] in page]


def test_rendered_text_uses_public_wording(page):
    assert ed.prohibited_terms(ed.reader_text(page)) == []


def test_the_map_uses_current_sources_only(page):
    """National strategy status is the one exception: no later report publishes it, so its year is shown."""
    shown = ed.reader_text(section(page, "map"))
    assert "Historical project locations" not in shown and "Hatching means" not in page
    assert "do not cover every storage site" in shown and "indicative" in shown
    assert "National CCS policy status (2025)" in shown
    countries = embedded(page, "ccs-map-data")["countries"]
    planned = [r for r in rows("baselines/iea/projects.csv") if r["source_status"] == "Planned" and r["capacity_basis"] == "capture_capacity"]
    assert countries["Australia"]["iea"]["planned"] == sum(r["country"] == "Australia" for r in planned) > 0
    assert not {"pipeline", "carbon_price"} & {k for c in countries.values() for k in c["gccsi"]}


def test_carbon_prices_are_dated_and_sourced(page):
    listed = rows("curation/carbon-prices.csv")
    countries = embedded(page, "ccs-map-data")["countries"]
    for r in listed:
        assert all(r[k] for k in ("measure", "value", "as_of", "source_name", "source_url", "reviewed")), r
        assert r["as_of"] <= r["reviewed"]
        shown = [c for c in r["applies_in"].split("|") if c in countries]
        assert shown and all(r["value"] in [p["value"] for p in countries[c]["prices"]] for c in shown), r
        assert all(p["source"] and p["type"] and p["jurisdiction"] for c in shown for p in countries[c]["prices"])
    assert set(bd.load_carbon_prices("2020-01-01")) == set()


# ------------------------------------------------ always the latest edition

REGISTER = json.loads((DATA / "baselines/london-register/metadata.json").read_text(encoding="utf-8"))


def test_the_imported_register_matches_the_publishers_totals():
    import ingest_london_register as reg
    workbook, details = reg.newest_local()
    record = json.loads(details.read_text(encoding="utf-8"))
    assert record["doi"] == REGISTER["doi"], "a newer register is on file but not imported"
    projects, annual, summary = reg.parse_workbook(workbook, record)
    assert summary == REGISTER["summary"]
    assert [p["project_name"] for p in projects] == [r["project_name"] for r in rows("baselines/london-register/projects.csv")]
    assert len(annual) == len(projects) * (summary["year_end"] - summary["year_start"] + 1)


def test_an_import_that_does_not_add_up_is_refused(monkeypatch):
    import ingest_london_register as reg
    workbook, details = reg.newest_local()
    published = reg.published_totals(workbook)
    monkeypatch.setattr(reg, "published_totals", lambda path: {**published, "annual": published["annual"] + 1})
    with pytest.raises(ValueError, match="published totals"):
        reg.parse_workbook(workbook, json.loads(details.read_text(encoding="utf-8")))


def test_an_incomplete_year_is_never_shown_as_a_full_year(page):
    s = REGISTER["summary"]
    shown, partial = ed.reader_text(section(page, "deployment")), s["incomplete_year"]
    assert s["annual_year"] < partial["year"] == s["year_end"]
    assert f'Recorded for {s["annual_year"]}' in shown and f'Recorded for {partial["year"]}' not in shown
    assert f'Figures for {partial["year"]} are incomplete' in shown and "not a full-year total" in shown


def zenodo(edition="2026", doi="10.5281/zenodo.1", views=1):
    return json.dumps({"id": 1, "doi": doi, "stats": {"views": views}, "metadata": {"publication_date": f"{edition}-10-15", "license": {"id": "cc-by-4.0"}},
                       "files": [{"key": f"Register {edition}.xlsx", "size": 1, "checksum": "md5:x", "links": {"self": "https://example.org"}}]}).encode()


def test_the_monitor_reports_new_editions_and_not_page_views():
    import monitor_authoritative_sources as mon
    assert mon.canonical_bytes(zenodo(), "zenodo") == mon.canonical_bytes(zenodo(views=999), "zenodo")
    assert mon.canonical_bytes(zenodo(), "zenodo") != mon.canonical_bytes(zenodo("2027", "10.5281/zenodo.2"), "zenodo")
    source = next(s for s in json.loads(mon.REGISTRY.read_text())["sources"] if s["id"] == "london-register-zenodo")
    assert source["mode"] == "zenodo" and source["dataset"] == "london"
    assert source["url"].split("/")[-1] != REGISTER["doi"].split(".")[-1], "watch every version, not one edition"


def test_one_unreachable_source_does_not_stop_the_monitor(monkeypatch):
    import monitor_authoritative_sources as mon

    def slow(*args, **kwargs):
        raise OSError("timed out")
    monkeypatch.setattr(mon.urllib.request, "urlopen", slow)
    assert mon.look({"url": "https://example.org", "mode": "page"})["error"] == "timed out"


def test_a_newer_edition_is_disclosed_until_it_is_imported(tmp_path, monkeypatch, simulate):
    def monitor(edition, published):
        path = tmp_path / "latest.json"
        path.write_text(json.dumps({"results": [{"id": "london-register-zenodo", "title": "London Register", "dataset": "london",
                                                 "newest": {"edition": edition, "published": published, "url": "https://doi.org/10.5281/zenodo.2"}}]}))
        return path
    summary = {"london": REGISTER}
    monkeypatch.setattr(rd, "MONITOR", monitor(REGISTER["edition"], "2026-10-15"))
    assert rd.newer_editions(summary, "2027-10-16") == []
    monkeypatch.setattr(rd, "MONITOR", monitor("2099", "2027-10-12"))
    assert rd.newer_editions(summary, "2027-10-01") == []
    out = ed.reader_text(simulate("2027-10-16", editions=("2027-10-09",)))
    assert "a 2099 edition was published on 12 October 2027. It has not yet been incorporated" in out


def test_the_register_check_never_depends_on_the_local_hour():
    """GitHub starts scheduled runs hours late. The earlier check skipped every such run."""
    text = (ROOT / ".github/workflows/imperial-register-check.yml").read_text()
    assert "ingest_london_register.py --check" in text and "date +%H" not in text


# ------------------------------------------- 8. links, dates and citations

def test_a_directory_is_never_called_the_article(page):
    directories = {r["index_url"] for r in rows("curation/periodic-reports.csv")}
    for url in directories:
        labels = set(re.findall(rf'href="{re.escape(ed.esc(url))}"[^>]*>([^<]*)</a>', section(page, "evidence")))
        assert labels == {"Publisher’s publications index"}


def test_report_entries_show_the_report_and_no_invented_date(page):
    listed = [r for r in archive(page) if r["source"] == "periodic_report"]
    assert listed
    for r in listed:
        assert r["report"] and r["period"] and "recorded" not in r, r["title"]
        if "published" not in r:
            assert "Publication date not recorded" in r["html"]
    known = {r["event_id"] for r in rows("curation/periodic-record-links.csv")}
    assert len(known) >= len(listed)


def test_comparisons_cite_every_dataset(page):
    cites = re.findall(r'data-cite="([^"]*)">Cite the underlying evidence', page)
    assert len(cites) == page.count(">Cite this dashboard</button>") and all("CO2CRC (" not in c for c in cites)
    joined = [c for c in cites if "International Energy Agency" in c and "Global CCS Institute" in c]
    assert joined and "not combined" in joined[0]
    assert sum(len(re.findall(r"https?://", c)) >= 2 for c in cites) >= 4


# ------------------------------------------------- 9. secondary summaries

LOADED = re.compile(r"\b(limbo|betrayal|slams?|scrap(?:s|ped)|boost(?:s|ed)?|game.changing|landmark|massive|hails?|touts?)\b", re.I)


def short_lines(page):
    return [ed.reader_text(x) for block in re.findall(r'<ul class="also">.*?</ul>', page, re.S) for x in re.findall(r"<li>.*?</li>", block, re.S)]


def check_short_lines(lines, titles):
    for line in lines:
        said = line.split(" (")[0].strip()
        assert said not in titles, f"an original title was reused: {said}"
        assert not ed.RELATIVE_TIME.search(said) and not LOADED.search(said), said
        assert not re.search(r"\b(FID|FEED|MoU|Mtpa|BECCS|DACCS|JOGMEC)\b", re.sub(r"\([^)]*\)", "", line.rsplit(" (", 1)[0])), line


def test_short_lists_use_reviewed_public_wording(page, built, simulate):
    """The current edition is checked whatever its length: a quiet week is valid and must not block it.
    A fixed edition with many items proves that the check reads something."""
    titles = {" ".join(r["headline"].split()) for r in built["fresh"]}
    check_short_lines(short_lines(page), titles)
    busy = short_lines(simulate("2026-12-30", editions=("2026-10-24",)))
    assert len(busy) > 10
    check_short_lines(busy, titles)


def test_model_scores_are_explained_and_not_turned_into_accuracy(page):
    technology = ed.reader_text(section(page, "technology"))
    if "R²" in technology:
        assert "represents a perfect fit on that measure" in technology and "does not establish performance at a real storage site" in technology
        assert not re.search(r"9[234]% (accura|correct|efficien)", technology)


def test_media_table_and_rule_match_the_code(page, built):
    chosen = [r for r in built["fresh"] if rd.in_media_sample(r)]
    media = ed.reader_text(section(page, "social"))
    assert f"Of the {len(chosen)} media" in media and ed.reader_text(rd.MEDIA_RULE).strip() in media
    other = dict(chosen[0], section="projects", headline="Opinion: letters: community")
    assert not rd.in_media_sample(other), "the rule given to readers would be wrong"
    table = section(page, "social").split("Subject and tone of the same")[1].split("</table>")[0]
    for row in re.findall(r"<tr><td>(.*?)</tr>", table, re.S):
        *tones, total = [int(x) for x in re.findall(r'class="num">(\d+)<', row)]
        assert sum(tones) == total <= len(chosen)


# ----------------------------------------------- simulated future editions

def common(page, when):
    """What every edition must satisfy, however it was built."""
    text = ed.reader_text(page)
    assert f'<time datetime="{when}">{ed.long_date(when)}</time>' in page
    assert ed.prohibited_terms(text) == []
    assert "None recorded None" not in text.split("Upcoming dates")[0][:2000]
    return text


def item(n, when, **kw):
    return {"id": f"{when}#{n:02d}", "briefing_date": when, "pub_date": when, "item_status": "fresh", "section": "projects", "headline": f"Raw title number {n} today",
            "summary": f"The owners of plant {n} approved the investment.", "source": "Example News", "url": f"https://example.org/{when}/{n}",
            "countries": ["Norway"], "instrument_type": "project-FID", "commitment_status": "committed", "amount": None, "currency": None, "amount_aud": None,
            "capacity_mtpa": None, "value_chain": ["storage"], "sentiment": "neutral", "co2crc_relevance": "high", **kw}


def linked(record, project="", **kw):
    empty = dict.fromkeys(rows("entities/event-crosswalk.csv")[0], "")
    return {**empty, "event_id": record["id"], "primary_geography": "Norway", "geography_scope": "single", "project_name": project,
            "register_status": "outside" if project else "", "source_type": "daily_news", **kw}


def test_first_saturday_of_2027(simulate):
    when = "2027-01-02"
    new = item(1, "2026-12-31")
    out = simulate(when, [new], [linked(new, "Example Hub")], {"as_of": when, "days": [day("2026-12-24"), HOLIDAY, day("2027-01-01", ("production candidates", "shadow sampler"), "missing")]})
    text = common(out, when)
    assert "The last archived board edition is dated 26 December 2026. This section covers the 7 days after it, from 27 December 2026 to 2 January 2027." in text
    assert "25 December 2026" in text and "1 January 2027" in text and "public holiday" in text
    assert "CO2CRC (2027)" in out and "2 January 2027 edition" in out
    assert "Final investment decision reported: Norway" in ed.reader_text(section(out, "changed"))
    assert "Raw title number 1" not in ed.reader_text(section(out, "changed"))


def test_first_edition_after_the_reviewed_wording_expires(simulate):
    last = max(r["valid_until"] for name in ("edition-briefs", "technology-briefs", "assessment-points") for r in rows(f"curation/{name}.csv"))
    when = (date.fromisoformat(last) + timedelta(days=1)).isoformat()
    recorded = (date.fromisoformat(when) - timedelta(days=2)).isoformat()
    new = item(1, recorded)
    out = simulate(when, [new], [linked(new, "Example Hub")], editions=("2026-12-26", (date.fromisoformat(when) - timedelta(days=7)).isoformat()))
    text = common(out, when)
    for name in ("edition-briefs", "technology-briefs"):
        for r in rows(f"curation/{name}.csv"):
            assert ed.esc(r["headline"]) not in out and ed.esc(r["summary"]) not in out
    for r in rows("curation/assessment-points.csv"):
        assert r["heading"] not in text
    changed = ed.reader_text(section(out, "changed"))
    assert "approved the investment" in changed and "Example News" in changed
    assert "Raw title" not in changed
    # Dated evidence that is no longer fresh keeps its own date and is not presented as current.
    assert "is testing" not in text and "are testing" not in ed.reader_text(section(out, "technology"))


def test_an_edition_with_no_investment_decision(simulate):
    out = simulate("2027-03-06", editions=("2027-02-27",))
    changed = ed.reader_text(section(out, "changed"))
    assert "No developments meeting the selection criteria were identified in the sources monitored" in changed
    assert "investment decision" not in changed and "trend" not in changed
    common(out, "2027-03-06")


def test_an_edition_after_interrupted_monitoring(simulate):
    coverage = {"as_of": "2027-01-16", "days": [day("2027-01-12"), day("2027-01-13", ("RSS floor", "production candidates"), "missing")]}
    out = simulate("2027-01-16", coverage=coverage, editions=("2027-01-09",))
    text = common(out, "2027-01-16")
    assert "incomplete on 13 January 2027" in text and "underrepresented" in text
    assert "news feeds" in text.lower() and "quiet" not in text.lower() and "no ccs news" not in text.lower()


def test_a_new_international_edition(simulate):
    def newer(summary):
        g = summary["gccsi"]
        g["previous_edition"] = {**g["global"], "edition": g["edition"], "data_asof": g["data_asof"]}
        g.update(edition="2027", dataset="Global Status of CCS 2027", data_asof="2027-07-31", retrieval_date="2027-10-12", edition_note="")
        g["global"] = {**g["global"], "operating_facilities": 130, "operating_capacity_mtpa": 80}
        london = summary["london"]
        london.update(edition="2027", doi="10.5281/zenodo.99999999", retrieval_date="2027-10-05")
        london["summary"].update(year_end=2026, annual_year=2026, incomplete_year=None)
    out = simulate("2027-10-16", change=newer, editions=("2027-10-09",))
    text = common(out, "2027-10-16")
    assert "Operating CCS facilities worldwide: 130." in text and "July 2027" in text
    assert "Global Status of CCS 2027" in out and "10.5281/zenodo.99999999" in out
    assert "The number of operating facilities rose 15%, from 113 to 130. Design capture capacity rose 18%, from 68 to 80 million tonnes per year." in text and "July 2026 to July 2027" in text
    assert "113 → 130" in text and "68 → 80 Mt/year" in text and "77 → 113" not in text
    assert text.index("Operating CCS facilities 130 July 2027") < text.index("113 → 130") < text.index("1 · About the Monitor and this edition", text.index("113 → 130"))
    # Totals for single projects keep the years their own rows cover, so they are not part of this check.
    shown = section(out, "deployment")
    # The annual chart draws the rows themselves, which end in 2025 in this simulation.
    shown = shown[:shown.index('id="history-storage"')] + shown[shown.index('id="deployment-pipeline"'):]
    shown = ed.reader_text(shown[:shown.index('id="performance"')] + shown[shown.index('id="storage-readiness"'):])
    assert "1996–2026" in text and "1996–2025" not in shown and "are incomplete" not in shown and "so far" not in shown
    assert "zenodo.23400216" not in "".join(re.findall(r'data-cite="([^"]*)"', out))


def test_an_older_international_edition_is_refused(built):
    old = copy.deepcopy(built["summary"])
    old["london"]["edition"] = "2025"
    with pytest.raises(ValueError, match="London"):
        rd.validate_current_baselines(old)


def test_a_quarterly_report_that_arrives_late(simulate):
    """Its entries keep the report's own period and are not presented as this week's news."""
    late = item(99, "2026-09-30", id="2026-Q3#999", pub_date="", url="", source="Global CCS Institute", headline="Late report entry")
    link = linked(late, source_type="periodic_report", report_id="gccsi-quarterly-2026-q3", report_page="7")
    out = simulate("2027-01-16", [late], [link], editions=("2027-01-09",))
    row = next(r for r in archive(out) if r["title"] == "Late report entry")
    assert row["period"] == "1 July 2026 to 30 September 2026" and "recorded" not in row and "published" not in row
    assert "p. 7" in row["report"] and "Report covering" in row["html"] and "Publication date not recorded" in row["html"]
    assert "plant 99" not in ed.reader_text(section(out, "changed"))


def test_a_cancelled_project_that_goes_ahead_again(simulate):
    stopped = item(1, "2026-12-29", instrument_type="project-cancellation", commitment_status="cancelled", summary="The owners withdrew plant 1.")
    back = item(2, "2027-01-14")
    out = simulate("2027-01-16", [stopped, back], [linked(stopped, "Example Hub"), linked(back, "Example Hub")], editions=("2027-01-09",))
    pair = {r["title"]: r["html"] for r in archive(out)}
    assert "earlier report of withdrawal, published 29 December 2026" in pair[back["headline"]]
    assert "going ahead, published 14 January 2027" in pair[stopped["headline"]]
    assert "Project progress: Project or support withdrawn" in pair[stopped["headline"]], "the earlier record must not be rewritten"
    changed = ed.reader_text(section(out, "changed"))
    assert "14 January 2027" in changed and "29 December 2026" in changed


def test_when_every_technology_entry_has_expired(simulate, built):
    last = max(r["valid_until"] for r in rows("curation/technology-briefs.csv"))
    when = (date.fromisoformat(last) + timedelta(days=5)).isoformat()
    recorded = (date.fromisoformat(when) - timedelta(days=1)).isoformat()
    new = item(1, recorded, section="technology", instrument_type="other", commitment_status="na", headline="Shock lab breakthrough boosts CCS today", summary="A laboratory tested a new sorbent for 100 hours.")
    out = simulate(when, [new], [linked(new)], editions=((date.fromisoformat(when) - timedelta(days=7)).isoformat(),))
    technology = ed.reader_text(section(out, "technology"))
    assert "Selected technologies under continuing observation" not in technology and "Shock lab" not in technology
    assert "A laboratory tested a new sorbent for 100 hours" in technology
    check_short_lines(short_lines(out), {r["headline"] for r in built["fresh"]})


def test_the_same_date_gives_the_same_page(simulate):
    editions = ("2026-12-26", "2027-01-02")
    first = simulate("2027-01-02", editions=("2026-12-26",))
    assert first == simulate("2027-01-02", editions=editions), "an edition's own archived copy changed its comparison"


@pytest.mark.parametrize("when", ["2026-08-15", "2026-10-24"])
def test_an_earlier_edition_uses_no_later_evidence(simulate, when):
    out = simulate(when, editions=("2026-07-11", "2026-10-24", "2026-12-26"), coverage={"as_of": when, "days": [day("2026-08-14")]})
    text = common(out, when)
    assert "rebuilt for an earlier date" in text
    assert all(r["date"] <= when for r in archive(out))
    assert all(str(r["source_date"]) <= when[:len(str(r["source_date"]))] or not r["source_date"] for r in evidence(out))
    # Gorgon's report for the year to June 2026 was published on 9 November 2026.
    assert "1,456,124" not in out and "1,330,994" in out
    assert "26 December 2026" not in ed.reader_text(section(out, "changed"))


def test_an_old_edition_cannot_be_archived_with_new_datasets(monkeypatch, tmp_path):
    monkeypatch.setattr(bd, "OUT_HTML", str(tmp_path / "index.html"))
    monkeypatch.setattr(bd, "SNAP_DIR", str(tmp_path / "snapshots"))
    monkeypatch.setattr("sys.argv", ["build_dashboard.py", "--snapshot", "2026-10-24"])
    monkeypatch.setenv("BUILD_DATE", "2026-10-24")
    with pytest.raises(SystemExit, match="No snapshot written"):
        bd.main()
    assert not (tmp_path / "snapshots").exists() and not (tmp_path / "index.html").exists()


def test_the_weekly_job_uses_one_edition_date_for_every_step():
    steps = (ROOT / ".github" / "workflows" / "weekly-audit.yml").read_text(encoding="utf-8")
    assert steps.index('export BUILD_DATE="${SNAP}"') < steps.index("build_entity_register.py")


# ---------------------------------------------------------- exchange rates

def bank_tables(usd="0.6500", day="29-Dec-2026", ecb_day="2026-12-29"):
    import update_fx_rates as f
    history = json.loads(f.OUT.read_text(encoding="utf-8"))["history"][-1:]
    old = history[0]["rates"]
    units = {**{c: f"{1 / old[c]:.4f}" for c in f.RBA}, "USD": usd}
    rba = "Units," + ",".join(units) + f"\n{day}," + ",".join(units.values()) + "\n30-Dec-2026" + "," * len(units) + "\n"
    euro = {"AUD": 1.6, **{c: 1.6 / old[c] for c in f.ECB}}
    return rba, f"<Cube time='{ecb_day}'>" + "".join(f"<Cube currency='{c}' rate='{v:.4f}'/>" for c, v in euro.items()), history


def test_exchange_rates_come_from_the_latest_complete_day():
    import update_fx_rates as f
    rba, ecb, history = bank_tables()
    old, new = history[0]["rates"], f.build(rba, ecb, history)
    assert new["as_of"] == "2026-12-29" and set(new["rates"]) >= set(old)
    assert new["rates"]["USD"] == pytest.approx(1 / 0.65, rel=1e-5)
    assert new["rates"]["NOK"] == pytest.approx(old["NOK"], rel=1e-3)
    assert new["rates"]["SAR"] == pytest.approx(new["rates"]["USD"] / 3.75, rel=1e-5)


@pytest.mark.parametrize("change", [{"usd": "6.5"}, {"ecb_day": "2026-11-01"}])
def test_implausible_exchange_rates_are_refused(change):
    import update_fx_rates as f
    with pytest.raises(ValueError):
        f.build(*bank_tables(**change))


def test_every_amount_uses_the_rates_on_file(page):
    stored = json.loads((DATA / "fx_rates.json").read_text(encoding="utf-8"))
    dates = [h["as_of"] for h in stored["history"]]
    assert dates == sorted(set(dates))
    for h in stored["history"]:
        assert set(h["rates"]) == {"AUD"} | {c for s in stored["sources"].values() for c in s["currencies"]}
    rates, asof = _funding.rates_for(EDITION)
    assert f'official exchange rates of {ed.long_date(asof)}' in ed.reader_text(page)
    for r in evidence(page):
        if r["amount_aud"] != "":
            assert float(r["exchange_rate_to_aud"]) == rates[r["currency"]] and r["exchange_rate_date"] == asof
    used = {r["currency"] for name in ("funding-programmes", "funding-decisions") for r in rows(f"curation/{name}.csv") if r["currency"]}
    assert used <= set(rates)


def test_new_rates_never_change_an_earlier_edition(tmp_path, monkeypatch, simulate):
    """The Friday refresh adds a set. Rebuilding last week's edition must still use last week's rates."""
    import update_fx_rates as f
    stored = json.loads(f.OUT.read_text(encoding="utf-8"))["history"][:1]
    later = {"as_of": "2027-01-08", "ecb_date": "2027-01-07", "rates": {c: r * 1.1 if c != "AUD" else r for c, r in stored[0]["rates"].items()}}
    assert f.add(stored, stored[0]) is stored
    monkeypatch.setattr(f, "OUT", tmp_path / "fx_rates.json")
    monkeypatch.setattr(_funding, "FX_FILE", f.OUT)
    f.save(f.add(stored, later))
    assert _funding.rates_for("2027-01-07") == (stored[0]["rates"], stored[0]["as_of"]) and _funding.rates_for("2027-01-09")[1] == "2027-01-08"
    before = ed.reader_text(simulate("2027-01-02", editions=("2026-12-30",)))
    after = ed.reader_text(simulate("2027-01-09", editions=("2027-01-02",)))
    assert "official exchange rates of 29 December 2026" in before and "The previous edition used the rates" not in before
    assert "official exchange rates of 8 January 2027" in after and "The previous edition used the rates of 29 December 2026" in after
    total = re.search(r"(A\$[\d.]+ billion) Published CCS-specific programme limits", before).group(1)
    assert f"would total {total}, compared with" in after


def test_the_weekly_rate_refresh_is_tested_before_it_is_saved():
    """Bad rates must stop here. Otherwise Saturday's own tests would block the whole edition."""
    text = (ROOT / ".github/workflows/exchange-rates.yml").read_text()
    assert text.index("update_fx_rates.py") < text.index("pytest tests/") < text.index("git commit")
    assert "resend" not in text.lower() and "workflow run" not in text
