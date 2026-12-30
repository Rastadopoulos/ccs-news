"""Acceptance guardrails for the reliability/usability upgrade."""

import csv
import json
import re
from datetime import date
from pathlib import Path

import pytest

import coverage_report
import reliability_dashboard


ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "dashboard" / "data"


def rows(path):
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def test_canonical_ids_aliases_and_cross_source_links_are_stable():
    projects = rows(DATA / "entities" / "projects.csv")
    assert len({row["project_id"] for row in projects}) == len(projects)
    assert all(row["aliases"] and row["primary_country"] for row in projects)
    links = rows(DATA / "entities" / "event-crosswalk.csv")
    by_id = {row["event_id"]: row for row in links}
    assert by_id["2026-05-26#01"]["project_id"] == "ca-pathways"
    assert by_id["2026-07-02#04"]["project_id"] == "ca-pathways"
    assert by_id["2026-07-27#02"]["primary_geography"] == "Indonesia"


def test_capacity_is_basis_specific_and_article_duplicates_cannot_add():
    capacities = rows(DATA / "entities" / "capacities.csv")
    allowed = {"capture_capacity", "transport_capacity", "storage_injection_capacity",
               "utilisation_capacity", "policy_target_capacity"}
    assert {row["capacity_basis"] for row in capacities} <= allowed
    assert len({row["additive_key"] for row in capacities}) == len(capacities)
    for project_id in ("ca-pathways", "uk-morecambe", "us-carbon-terravault-i",
                       "uk-hynet-padeswood"):
        assert sum(row["project_id"] == project_id for row in capacities) == 1
    links = rows(DATA / "entities" / "event-crosswalk.csv")
    assert all(row["capacity_additive"].startswith("no") for row in links
               if row["capacity_reported_mtpa"])


def test_capacity_table_uses_plain_language():
    html = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")
    assert "Selected projects only: design capacity by development stage. This is not a worldwide total." in html
    html_all, html = html, html[html.index("Selected projects only: design capacity"):]
    row = re.search(r"<tr><td>Under construction</td>(.*?)</tr>", html).group(1)
    assert "8.8 Mt/year" in row
    row = re.search(r"<tr><td>Operating</td>(.*?)</tr>", html).group(1)
    assert "6.5 Mt/year" in row
    assert "Nameplate Mtpa" not in html_all


def test_funding_categories_and_cancellations_are_separate():
    commitments = rows(DATA / "model" / "funding-commitments.csv")
    by_id = {row["commitment_id"]: row for row in commitments}
    assert by_id["2026-06-05#02"]["category"] == "withdrawn_or_redirected_public_funding"
    assert by_id["2026-07-03#04"]["category"] == "cancelled_project_capex"
    assert by_id["2026-07-27#02"]["ccs_specific_share_known"].startswith("no")
    assert by_id["2026-07-02#04"]["additive"] == "no"


def test_regional_global_reconciliation_and_eu_bloc():
    model = json.loads((DATA / "model" / "summary.json").read_text())
    regional = rows(DATA / "model" / "regional-reconciliation.csv")
    assert sum(int(row["events"]) for row in regional) == model["reconciliation"]["global_events"]
    assert sum(float(row["reported_value_aud"]) for row in regional) == pytest.approx(
        model["reconciliation"]["global_additive_reported_value_aud"])
    assert any(row["region"] == "EU bloc" for row in regional)
    assert model["funding"]["eu_bloc_included"] is True


def test_stock_flow_provenance_and_report_level_urls():
    model = json.loads((DATA / "model" / "summary.json").read_text())
    links = rows(DATA / "entities" / "event-crosswalk.csv")
    periodic = [row for row in links if row["source_type"] == "periodic_report"]

    # daily_news is a flow: it grows with every briefing, so pin a floor, not a
    # snapshot. It was pinned at ==153 and went red the moment the dashboard was
    # rebuilt after three blocked Saturdays (2026-08-08/-15/-22) — the count had
    # moved to 181 while the data sat frozen. A stock/flow test must not itself
    # assume the flow stopped.
    DAILY_NEWS_FLOOR = 153
    assert model["source_counts"]["daily_news"] >= DAILY_NEWS_FLOOR, (
        "daily_news went backwards — the corpus only grows; a drop means records "
        "were lost, not that the floor is stale")

    # periodic_report is a stock: it moves only when a new GCCSI quarterly is
    # ingested. The invariant that matters is that the model and the crosswalk
    # agree, so assert them against each other rather than against a literal.
    assert model["source_counts"]["periodic_report"] == len(periodic)
    assert all(row["report_url"] for row in periodic if not row["item_url"])
    assert all(row["verification_status"] == "report-level provenance"
               for row in periodic if not row["item_url"])


def test_mandate_class_and_event_direction_are_not_media_tone():
    links = rows(DATA / "entities" / "event-crosswalk.csv")
    assert {row["mandate_class"] for row in links if row["mandate_class"] != "not-dated"} <= {
        "legislated/regulatory mandate", "government target",
        "corporate/project milestone", "commercial deadline",
    }
    cancellation = next(row for row in links if row["event_id"] == "2026-07-03#04")
    assert cancellation["event_direction"] == "negative"
    assert cancellation["media_tone"] == ""


def test_coverage_status_never_calls_impaired_day_quiet(tmp_path):
    report = coverage_report.build(date(2026, 8, 3), 3, tmp_path)
    assert report["status"] == "collection impaired"
    assert all(day["status"] != "no verified news" for day in report["days"])
    assert "healthy" in report["quiet_day_rule"]


def test_coverage_can_report_healthy_no_verified_news(tmp_path):
    day = "2026-08-03"
    for suffix in coverage_report.SAMPLERS.values():
        (tmp_path / f"{day}-{suffix}").write_text("[]")
    (tmp_path / f"{day}-facts.json").write_text("[]")
    report = coverage_report.build(date(2026, 8, 3), 1, tmp_path)
    assert report["status"] == "no verified news"


def test_iea_schema_licence_and_comparison_are_explicit():
    meta = json.loads((DATA / "baselines" / "iea" / "metadata.json").read_text())
    comparison = json.loads((DATA / "baselines" / "comparison" / "metadata.json").read_text())
    assert meta["edition"] == "2026" and meta["licence"] == "CC BY 4.0"
    assert meta["ingestion"]["source_form"] == "official_workbook"
    assert meta["source_sha256"] == "9afde5c0ba8f8b3f314ebc44eed7bdaa0a54d479be70c242369e696857272bd8"
    assert meta["summary"]["project_rows"] == 1110
    assert meta["summary"]["named_project_rows"] == 1110
    assert meta["ingestion"]["reference_urls_preserved"] == 1058
    assert meta["coverage_thresholds"] == {
        "general_tco2_per_year": 100000, "direct_air_capture_tco2_per_year": 1000}
    assert comparison["never_blended"] is True
    # NG3 was the one exact match; GSR 2026 lists it as operating, so it left the construction list.
    assert comparison["matched_projects"] == 0
    assert comparison["likely_naming_candidates_for_review"] == 36
    assert comparison["iea_unnamed_rows"] == 0


def test_iea_workbook_output_preserves_identity_component_and_reference_fields():
    iea_rows = rows(DATA / "baselines" / "iea" / "projects.csv")
    required = {"source_project_id", "project_name", "country", "project_partners",
                "project_type", "source_status", "project_phase", "sector", "subsector",
                "capacity_basis", "capacity_mtpa", "announced_capacity_mtpa",
                "cdr_capacity_mtpa", "announcement_year", "fid_year",
                "announced_start_year", "suspension_or_cancellation_year",
                "co2_destination", "parent_hub", "reference_urls",
                "canonical_project_id", "mapping_status"}
    assert required <= set(iea_rows[0])
    assert len(iea_rows) == 1110
    assert sum(bool(row["reference_urls"]) for row in iea_rows) == 1058
    assert sum(row["mapping_status"] == "matched-exact" for row in iea_rows) == 29
    assert sum(row["mapping_status"] == "candidate-review" for row in iea_rows) == 1


def test_current_baseline_validation_rejects_stale_metadata():
    model = json.loads((DATA / "model" / "summary.json").read_text())
    reliability_dashboard.validate_current_baselines(model)
    model["iea"]["edition"] = "2025"
    with pytest.raises(ValueError, match="IEA baseline"):
        reliability_dashboard.validate_current_baselines(model)


def test_storage_labels_distinguish_scope_measure_and_vintage():
    page = (ROOT / "dashboard" / "index.html").read_text()
    s = json.loads((ROOT / "dashboard/data/baselines/london-register/metadata.json").read_text())["summary"]
    for marker in (f'{s["cumulative_all_storage_mt"]:.1f} million tonnes', f'Cumulative storage, {s["year_start"]}–{s["year_end"]}',
                   f'{s["project_count"]} entries', f'annual storage figures for {s["latest_annual_projects_with_value"]} entries',
                   "averages derived from cumulative disclosures",
                   "Dedicated geological storage", "Associated storage", "Enhanced oil recovery"):
        assert marker in page
    revisions = page[page.index('id="revisions"'):]
    assert "111.6 million tonnes" in revisions and "from an incomplete dataset" in revisions
    assert "About 123 million tonnes" in revisions and "used data to about 2020" in revisions


def test_dashboard_links_resolve_and_file_is_self_contained():
    page = (ROOT / "dashboard" / "index.html").read_text()
    ids = set(re.findall(r'\bid="([^"]+)"', page))
    anchors = set(re.findall(r'href="#([^"]+)"', page))
    assert anchors <= ids
    for marker in ('<script src=', '<link rel="stylesheet"', 'src="http', "src='http"):
        assert marker not in page
    assert "data-mode=\"operating\"" in page
    assert "host.querySelector('[data-mode=\"operating\"]')" in page


def test_authoritative_registry_covers_required_regulators_and_broader_operators():
    registry = json.loads((ROOT / "config" / "authoritative-sources.yml").read_text())
    ids = {row["id"] for row in registry["sources"]}
    assert {"iea-ccus-product", "gccsi-publications", "london-register-zenodo",
            "us-epa-class-vi", "uk-nsta-carbon-storage", "uk-ofgem-ccus",
            "au-nopta-ghg", "au-neats", "au-nopsema-environment-plans",
            "au-sea-dumping", "eu-nzia"} <= ids
    assert {"aramco-ccs", "adnoc-ccs", "petronas-ccs", "petrobras-news",
            "sinopec-news", "mhi-carbon-capture"} <= ids


def test_period_labels_follow_the_data():
    """Two labels read "May–July 2026" until December because they were typed in."""
    import reliability_dashboard as rd
    assert rd.month_range(["2026-05-25", "2026-12-29", "", None]) == "May–Dec 2026"
    assert rd.month_range(["2026-12-29", "2027-01-04"]) == "Dec 2026–Jan 2027"
    assert rd.month_range(["2026-12-01", "2026-12-29"]) == "Dec 2026"


def test_coverage_note_separates_holidays_from_real_gaps():
    """A holiday must not hide a genuine collection failure, or be reported as one."""
    import reliability_dashboard as rd
    down = [{"source": "RSS floor", "technical_status": "missing"}]
    note = rd.coverage_note({"days": [
        {"date": "2026-12-24", "status": "normal coverage", "feeds": []},
        {"date": "2026-12-25", "status": "collection impaired", "feeds": down, "facts_file_status": "missing"},
        {"date": "2026-12-29", "status": "partial coverage", "feeds": down, "facts_file_status": "reachable"},
    ]})
    assert "No briefing was scheduled for 25 December 2026" in note and "Christmas Day" in note
    # News feeds run on holidays, so their failure that day is a real gap as well.
    assert "Monitoring was incomplete on 25 and 29 December 2026, affecting the news feeds." in note
    assert "24 December" not in note


def test_every_holiday_list_agrees():
    """Five copies exist; a date missing from one means a false alarm or a stray briefing."""
    import reliability_dashboard as rd
    copies = {}
    for name in ("deadman-check", "late-file-check"):
        text = (ROOT / ".github" / "workflows" / f"{name}.yml").read_text(encoding="utf-8")
        copies[name] = set(re.search(r'HOLIDAYS="([^"]+)"', text).group(1).split())
    for name in ("production", "shadow-sampler"):
        text = (ROOT / "docs" / "routine-prompts" / f"{name}.md").read_text(encoding="utf-8")
        copies[name] = set(re.findall(r"\d{4}-\d{2}-\d{2}", re.search(r"Holidays: ([^\n]+)", text).group(1)))
    assert len({frozenset(c) for c in copies.values()}) == 1, copies
    listed = {d for d in copies["deadman-check"] if d >= "2026-06-01"}
    assert listed == set(rd.NO_BRIEFING_DAYS)


def test_blocked_stage_signals_do_not_reach_the_headline():
    import build_entity_register as reg
    signals = {(r["project_id"], r["lifecycle_stage"])
               for r in rows(DATA / "entities" / "status-history.csv")
               if r["event_id"] != "canonical-snapshot"}
    assert not signals & set(reg.BLOCKED_STAGE_SIGNALS)


def test_unreviewed_stage_counts_stay_off_the_page():
    page = (ROOT / "dashboard" / "index.html").read_text(encoding="utf-8")
    assert "Advancing / slipping" not in page


def test_draft_stage_changes_are_well_formed():
    import build_entity_register as reg
    projects = {r["project_id"] for r in rows(DATA / "entities" / "projects.csv")}
    for row in rows(DATA / "curation" / "stage-changes.csv"):
        assert row["project_id"] in projects
        assert row["proposal"] in {"include", "check", "exclude"}
        assert (row["new_stage"] in reg.STAGES) == (row["proposal"] != "exclude"), row


def test_bkv_operating_sites_are_separate_from_east_texas():
    stage = {r["project_id"]: r["lifecycle_stage"] for r in rows(DATA / "entities" / "projects.csv")}
    assert stage["us-bkv-eagle-ford-cotton-cove"] == "operating"
    assert stage["us-bkv-east-texas"] != "operating"


def test_edmonton_and_l10_events_map_to_their_own_projects():
    mapped = {r["event_id"]: r["project_id"] for r in rows(DATA / "entities" / "event-crosswalk.csv")}
    assert mapped["2026-08-24#06"] == "ca-heidelberg-edmonton"
    assert mapped["2026-12-21#01"] == "nl-l10-ccs"
    assert mapped["2026-05-26#04"] == mapped["2026-05-27#03"] == ""  # portfolio financing
    capacity_ids = {r["project_id"] for r in rows(DATA / "entities" / "capacities.csv")}
    assert "nl-l10-ccs" not in capacity_ids  # already counted within Aramis


def test_gccsi_2026_lists_match_the_published_totals():
    meta = json.loads((DATA / "baselines" / "gccsi" / "metadata.json").read_text(encoding="utf-8"))
    for stage in ("operating", "construction"):
        listed = rows(DATA / "baselines" / "gccsi" / f"{stage}-projects.csv")
        assert len(listed) == meta["global"][f"{stage}_facilities"]
        total = sum(float(r["capture_capacity_mtpa"] or 0) for r in listed)
        assert abs(total - meta["global"][f"{stage}_capacity_mtpa"]) < 1


def test_administration_is_not_recorded_as_a_cancellation():
    signals = {(r["event_id"], r["lifecycle_stage"]) for r in rows(DATA / "entities" / "status-history.csv")}
    assert ("2026-Q3#10", "cancelled") not in signals
