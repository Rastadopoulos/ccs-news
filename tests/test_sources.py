"""The additional data sources: reading, checking, accepting and refreshing them (see docs/reliability-operations.md).

Every release here is invented and small. Nothing uses the network, and accepted files are written only to temporary folders.
World Bank prices and Clean Air Task Force entries are read by a person, so their reviewed tables are checked in test_evidence.py.
"""

import csv
import io
import json
import urllib.error
import zipfile
from email.message import Message
from xml.sax.saxutils import escape

import pytest

import _sources as src
import refresh_sources as refresh

TODAY = "2026-12-30"


def workbook(path, sheets):
    """A real, minimal XLSX file."""
    def column(i):
        return (chr(64 + i // 26) if i >= 26 else "") + chr(65 + i % 26)

    def cell(r, i, v):
        if v is None:
            return ""
        ref = f'r="{column(i)}{r}"'
        return f"<c {ref}><v>{v}</v></c>" if isinstance(v, (int, float)) else f'<c {ref} t="inlineStr"><is><t>{escape(v)}</t></is></c>'
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("xl/workbook.xml", f'<workbook xmlns="{main}" xmlns:r="{rel}"><sheets>' + "".join(
            f'<sheet name="{escape(n)}" sheetId="{i}" r:id="r{i}"/>' for i, n in enumerate(sheets, 1)) + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels", '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(
            f'<Relationship Id="r{i}" Target="worksheets/sheet{i}.xml"/>' for i in range(1, len(sheets) + 1)) + "</Relationships>")
        for i, rows in enumerate(sheets.values(), 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", f'<worksheet xmlns="{main}"><sheetData>' + "".join(
                f'<row r="{n}">' + "".join(cell(n, k, v) for k, v in enumerate(row)) + "</row>" for n, row in enumerate(rows, 1)) + "</sheetData></worksheet>")
    return path


def sheet(path, rows, encoding="utf-8"):
    text = io.StringIO()
    csv.writer(text).writerows(rows)
    path.write_bytes(text.getvalue().encode(encoding))
    return path


# -------------------------------------------------------------- reading releases

EPA_HEAD = ["Facility Id", "Facility Name", "State", "Latitude", "Longitude"]


def epa(path, rr=(1000, None, "confidential", -5, 0), drop=""):
    years = [str(2019 + i) for i in range(len(rr))]
    received = [EPA_HEAD + [f"{y} Quantity of CO2 Received for Injection" for y in years], [1, "Plant A", "IL", 39.8, -88.9] + [2000] * len(rr)]
    stored = [["Data as of 08/16/2024"], EPA_HEAD + [f"{y} Total Reported Mass of CO2 Sequestered{drop}" for y in years], [1, "Plant A", "IL", 39.8, -88.9, *rr]]
    return workbook(path, {"CO2 Injection": received, "Geologic Sequestration of CO2": stored})


def test_epa_keeps_missing_zero_confidential_and_negative_apart(tmp_path):
    rows, info = src.parse_epa([epa(tmp_path / "a.xlsx")])
    kept = {r["year"]: (r["tonnes"], r["value_status"]) for r in rows if r["subpart"] == "RR"}
    assert kept == {"2019": ("1000", "reported"), "2021": ("", "confidential"), "2022": ("-5", "reported"), "2023": ("0", "reported")}
    assert "2020" not in kept, "a blank cell is not an observation"
    assert {r["measure"] for r in rows} == {"received for injection", "sequestered"}
    assert info["source_date"] == "2024-08-16" and info["latest"] == "2023"


def test_epa_schema_changes_are_refused(tmp_path):
    with pytest.raises(src.SchemaError):
        src.parse_epa([epa(tmp_path / "a.xlsx", drop=" (new)")])
    with pytest.raises(src.SchemaError):
        src.parse_epa([workbook(tmp_path / "b.xlsx", {"CO2 Injection": [EPA_HEAD]})])


def test_nearby_emitters_use_distance_size_and_position(tmp_path):
    head = [*EPA_HEAD, "Industry Type (sectors)", "CO2 emissions (non-biogenic) "]
    path = workbook(tmp_path / "ghgp_data_2023.xlsx", {"Direct Point Emitters": [
        head, [1, "Near", "IL", 39.87, -88.89, "Power Plants,Other", 500000], [2, "Small", "IL", 39.87, -88.89, "Waste", 99999],
        [3, "Far", "TX", 30.0, -95.0, "Refineries", 900000], [4, "No position", "IL", None, None, "Chemicals", 900000]]})
    rows, info = src.parse_epa_nearby([path])
    assert [r["facility"] for r in rows] == ["Near"] and float(rows[0]["kilometres"]) < 2 and info["latest"] == "2023"


def alberta(path, actl=("1.3", "")):
    def one(caption, amounts):
        return (f"<table><caption>{caption}</caption><tr><th>Year</th><th>2023</th><th>2024</th><th>2025</th></tr>"
                f"<tr><td>Injection amounts (Mt)</td>{''.join(f'<td>{a}</td>' for a in amounts)}</tr></table>")
    path.write_text(one("Shell Quest", ("1.0", "1.036", "&nbsp;")) + one("Enhance Energy", ("0", *actl)), encoding="utf-8")
    return path


def test_alberta_keeps_an_unpublished_year_blank(tmp_path):
    rows, info = src.parse_alberta([alberta(tmp_path / "a.html")])
    got = {(r["project"], r["year"]): (r["injected_mt"], r["value_status"]) for r in rows}
    assert got["Quest", "2025"] == ("", "not published") and got["Alberta Carbon Trunk Line", "2023"] == ("0", "reported")
    assert info["latest"] == "2024", "a blank year is not the latest observation"
    with pytest.raises(src.SchemaError):
        src.parse_alberta([alberta(tmp_path / "b.html", actl=("1.3",))])


SAFEGUARD_HEAD = ["Facility name", "Responsible emitter", "Notes", *src.SAFEGUARD]


def test_clean_energy_regulator_tables(tmp_path):
    values = ["8,543,442", "9,021,856", "-", "478,414", "-", "0", "8,543,442", "0", "8,000,000"]
    path = sheet(tmp_path / "safeguard-2024-25.csv", [SAFEGUARD_HEAD, ["Gorgon Operations", "A", "-", *values], ["Moomba Plant", "B", "x", *values], ["Other", "C", "-", *values]])
    rows, info = src.parse_safeguard([path])
    assert [r["facility"] for r in rows] == ["Gorgon Operations", "Moomba Plant"] and info["latest"] == "2024–25"
    assert rows[0]["covered_emissions"] == "9021856" and rows[0]["accus_issued"] == "" and rows[0]["smcs_issued"] == "0"
    head = ["Project ID", "Project Name", "Project Proponent", "Method Type", "Date Project Registered", "Crediting period start date", "Crediting period end date",
            "KACCUs Total units issued", "KACCUs Units Issued in Financial Year 2025/26", "Project revoked"]
    path = sheet(tmp_path / "accu.csv", [head, ["P1", "Moomba", "S", "Carbon Capture", "1/11/2021", "", "", "1,403,427", "1,403,427", "No"],
                                         ["P2", "Trees", "T", "Vegetation", "1/1/2020", "", "", "5", "5", "No"]], "cp1252")
    rows, info = src.parse_accu([path])
    assert [r["project_id"] for r in rows] == ["P1"] and rows[0]["registered"] == "2021-11-01" and info["latest"] == "2025–26"


def award(number, obligated, paid):
    return {"Award ID": number, "Recipient Name": "R", "Description": "Carbon  capture", "Award Amount": obligated, "Total Outlays": paid, "Start Date": "2024-01-01", "End Date": None,
            "generated_internal_id": f"ASST_{number}"}


def test_us_awards_are_counted_once_and_payment_can_be_unknown(tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps({"results": [award("DE1", 500_000_000, 0), award("DE2", 100, None)]}))
    b.write_text(json.dumps({"results": [award("DE1", 500_000_000, 0)]}))  # the same award under a second keyword
    rows, _ = src.parse_usaspending([a, b])
    assert [(r["award_id"], r["obligated_usd"], r["outlaid_usd"]) for r in rows] == [("DE1", "500000000", "0"), ("DE2", "100", "")]
    b.write_text(json.dumps({"detail": "error"}))
    with pytest.raises(src.SchemaError):
        src.parse_usaspending([b])


def test_innovation_fund_grants_and_scope(tmp_path):
    def row(name, technology, number):
        link = f'<a href="https://ec.europa.eu/assets/innovation_fund/{number}.pdf">sheet</a>'
        return "<tr>" + "".join(f"<td>{c}</td>" for c in (name + link, "IF24", "Large", "Cement", "Germany", technology, "Signed")) + "</tr>"
    page = tmp_path / "p.html"
    page.write_text("<table><tr>" + "".join(f"<th>{h}</th>" for h in src.EU_COLUMNS) + "</tr>" + row("A", "CO2 capture and storage", 1)
                    + row("B", "CO2 capture for methanol", 2) + row("C", "Battery energy storage", 3) + "</table>", encoding="utf-8")
    rows, info = src.parse_innovation_fund([page], {"1": "AMOUNT OF INNOVATION FUND GRANT\n EUR 1,234,567\nUpdated on 3 November 2026"})
    assert [(r["project"].split()[0], r["scope"], r["grant_eur"]) for r in rows] == [("A", "capture for storage", "1234567"), ("B", "use of CO₂", "")]
    assert info["edition"] == "3 projects listed" and info["source_date"] == "2026-11-03"
    page.write_text(page.read_text(encoding="utf-8").replace("Sector", "Industry"), encoding="utf-8")
    with pytest.raises(src.SchemaError):
        src.parse_innovation_fund([page])


def owid(path, skip="", world=38000):
    head = ["country", "year", "iso_code", "co2", "co2_per_capita", "cumulative_co2", "cement_co2"]
    return sheet(path, [head] + [[c, 2025, "", world if c == "World" else 400, 4.7, 1000, ""] for c in src.EMISSION_COUNTRIES if c != skip] + [["Norway", 2024, "", "", "", "", ""]])


def test_owid_uses_the_providers_world_row(tmp_path):
    rows, info = src.parse_owid([owid(tmp_path / "a.csv")])
    assert next(r["co2_mt"] for r in rows if r["country"] == "World") == "38000", "the world row is never a sum of countries"
    assert not [r for r in rows if r["year"] == "2024"] and info["latest"] == "2025"
    with pytest.raises(src.SchemaError):
        src.parse_owid([owid(tmp_path / "b.csv", skip="World")])


def budget(path, unit="GtC/yr"):
    return workbook(path, {"Global Carbon Budget": [[f"All values in {unit}"], ["Cite as: Friedlingstein et al. 2026"], ["Year", *src.GCB], [2024, 10, 1, 5, 3, 3, 0.2, 0], [2025, 10.5, 1, None, None, None, 0.2, None], [2026, 10.4, 1, 5, 3, 3, 0.2, 0]]})


def test_carbon_is_converted_to_co2_and_partial_years_are_not_the_latest(tmp_path):
    rows, info = src.parse_gcb([budget(tmp_path / "a.xlsx")])
    assert rows[0]["fossil_mt"] == "36640" and rows[1]["ocean_mt"] == ""
    assert info["latest"] == "2024" and info["edition"] == "Global Carbon Budget 2026"
    with pytest.raises(src.SchemaError):
        src.parse_gcb([budget(tmp_path / "b.xlsx", "GtCO2/yr")])
    assert src.tonnes_from(1.5, "kt") == 1500 and src.tonnes_from(None, "Mt") is None
    with pytest.raises(src.SchemaError):
        src.tonnes_from(1, "short tons")


def test_patents_edgar_and_plant_tracker(tmp_path):
    rows, _ = src.parse_patents([sheet(tmp_path / "p.csv", [["Entity", "Year", "Carbon capture and storage"], ["World", 2022, 900], ["Norway", 2022, 3]])])
    assert rows == [{"year": "2022", "patents": "900"}]
    book = workbook(tmp_path / "e.xlsx", {"fossil_CO2_by_sector_country_su": [["Sector", "Country", 2024, 2025], ["Processes", "Norway", 1, 0.9], ["Processes", "Chad", 1, 1]]})
    rows, _ = src.parse_edgar([book])
    assert rows == [{"country": "Norway", "sector": "Processes", "year": "2025", "co2_mt": "0.9"}]
    with pytest.raises(src.SchemaError):
        src.parse_edgar([workbook(tmp_path / "f.xlsx", {"GHG_by_sector": [["Sector", "Country", 2025]]})])  # CO2e is not CO2
    head = ["GEM Plant ID", "Plant name", "Country", "Latitude", "Longitude", "Coordinate accuracy", "Status"]
    plants, _ = src.parse_gem([sheet(tmp_path / "g.csv", [head, ["1", "Exact", "X", "0", "0.4", "exact", "operating"], ["2", "Rough", "X", "0", "0", "approximate", "operating"], ["3", "Distant", "X", "40", "40", "exact", "operating"]])])
    assert [(p["plant"], band) for p, _, band in src.near(plants, (0.0, 0.0))] == [("Exact", 50)]


def work(number, doi="", title="CO2 storage in a saline aquifer", retracted=False):
    return {"id": f"https://openalex.org/{number}", "doi": doi, "title": title, "publication_date": "2026-12-01", "type": "article", "is_retracted": retracted, "primary_location": None}


def test_papers_are_counted_once_and_retractions_are_kept(tmp_path):
    a, b = tmp_path / "geological.json", tmp_path / "monitoring.json"
    a.write_text(json.dumps({"results": [work("W1", "https://doi.org/10.1000/ABC"), work("W3", "10.1000/x", title="Batteries")]}))
    b.write_text(json.dumps({"results": [work("W1", "10.1000/abc", retracted=True)]}))
    rows, _ = src.parse_openalex([a, b], {"10.1000/abc": "2026-11-01"}, TODAY)
    assert len(rows) == 1 and rows[0]["retracted"] == "yes" and rows[0]["first_seen"] == "2026-11-01"
    assert rows[0]["themes"] == "Geological storage; Monitoring"
    b.write_text(json.dumps({"results": []}))
    assert src.parse_openalex([b])[0] == []


def test_ieaghg_index_and_norwegian_tables(tmp_path):
    path = tmp_path / "i.json"
    entry = {"id": 1, "date": "2026-07-22T10:00:00", "link": "https://ieaghg.org/p/1", "title": {"rendered": "Pressure &amp; storage"}, "publication_type": [15],
             "content": {"rendered": '<a href="https://publications.ieaghg.org/technicalreports/2026-08 Pressure.pdf">x</a>'}}
    path.write_text(json.dumps([entry, {**entry, "id": 2, "publication_type": [99]}]))
    rows, _ = src.parse_ieaghg([path])
    assert [(r["report_number"], r["title"]) for r in rows] == [("2026-08", "Pressure & storage")]
    head = ["cslLicenceName", "wlbWellboreName", "csdYear", "csdMonth", "csdVolumeInjectedMonth", "csdVolumeInjectedRunningTotal", "csdModifiedDate"]
    rows, info = src.parse_sodir_injection([sheet(tmp_path / "s.csv", [head, ["EL001", "W", 2026, 2, 0, 100, "02.12.2026"], ["EL001", "W", 2026, 1, 100, 100, "02.12.2026"]])])
    assert [r["tonnes"] for r in rows] == ["100", "0"] and info["latest"] == "2026-02" and info["source_date"] == "2026-12-02"
    head = ["baaName", "baaKind", "baaActive", "baaDateValidFrom", "baaDateValidTo", "baaFactPageUrl"]
    rows, _ = src.parse_sodir_licences([sheet(tmp_path / "l.csv", [head, ["EL001", "EXPLOITATION", "Y", "11.01.2019", "31.12.2060", "https://x"]])])
    assert rows[0]["kind"] == "Exploitation" and rows[0]["valid_from"] == "2019-01-11"


# ------------------------------------------------------------ checking and accepting

INFO = {"edition": "E", "latest": "2024", "source_date": ""}


def injection(**changed):
    rows = [{"project": p, "year": str(y), "injected_mt": "1", "value_status": "reported"} for p in ("Quest", "Alberta Carbon Trunk Line") for y in range(2017, 2025)]
    for key, value in changed.items():
        rows[int(key[1:])]["injected_mt"] = value
    return rows


def offer(rows, folder, digest="a", **more):
    return src.offer("alberta-injection", rows, INFO, {"file_sha256": digest}, more.pop("today", TODAY), folder, **more)


def test_acceptance_separates_new_values_from_a_new_file(tmp_path):
    assert offer(injection(), tmp_path)["outcome"] == "updated"
    assert offer(injection(), tmp_path)["outcome"] == "no change"
    assert offer(injection(), tmp_path, "b", today="2027-01-10")["outcome"] == "metadata only"
    entry = src.manifest(tmp_path)["alberta-injection"]
    assert entry["accepted"] == TODAY and entry["last_successful_check"] == "2027-01-10", "a file without new values is not new information"
    result = offer(injection(r3="1.1"), tmp_path, "c")
    assert result["outcome"] == "updated" and result["revised"] == [{"record": "Quest / 2020", "column": "injected_mt", "before": "1", "after": "1.1"}]


@pytest.mark.parametrize("rows, reason", [
    (injection() + injection()[:1], "twice"), (injection(r0="1,036,000 t"), "not a number"), (injection(r0="-1"), "negative"),
    (injection(r0="1036000"), "too large"), ([], "expected at least"), (injection()[:15], "missing"),
    (injection(**{f"r{i}": "" for i in range(5)}), "figures where")])
def test_a_faulty_release_never_replaces_the_accepted_one(tmp_path, rows, reason):
    offer(injection() + [{"project": "Quest", "year": "2015", "injected_mt": "1", "value_status": "reported"}, {"project": "Quest", "year": "2016", "injected_mt": "1", "value_status": "reported"}], tmp_path)
    before = (tmp_path / "alberta-injection.csv").read_bytes()
    result = offer(rows, tmp_path)
    assert result["outcome"] == "rejected" and reason in " ".join(result["problems"])
    assert (tmp_path / "alberta-injection.csv").read_bytes() == before and src.manifest(tmp_path)["alberta-injection"]["last_outcome"] == "rejected"


def test_an_interrupted_write_and_a_dry_run_change_nothing(tmp_path, monkeypatch):
    offer(injection(), tmp_path)
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    assert offer(injection(r0="1.2"), tmp_path, dry_run=True)["outcome"] == "updated"
    monkeypatch.setattr(src.os, "replace", lambda *a: (_ for _ in ()).throw(OSError("disk full")))
    with pytest.raises(OSError):
        offer(injection(r0="1.2"), tmp_path)
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before


# --------------------------------------------------------------------- refreshing

@pytest.fixture()
def store(tmp_path, monkeypatch):
    folder = tmp_path / "accepted"
    for name in ("offer", "note", "manifest", "load"):
        function = getattr(src, name)
        monkeypatch.setattr(function, "__defaults__", tuple(folder if d == src.ACCEPTED else d for d in function.__defaults__))
    return folder


ALBERTA = {"access": "open", "endpoint": "https://example.org/a"}


def fail(error):
    def collect(source, folder, known):
        raise error
    return collect


@pytest.mark.parametrize("error, outcome", [
    (urllib.error.URLError("no route"), "access failure"), (src.AccessRestricted("HTTP 403"), "access restricted"),
    (src.SchemaError("missing: Year"), "invalid schema"), (refresh.Unchanged(), "no change")])
def test_each_kind_of_failure_has_its_own_name(store, error, outcome):
    assert refresh.refresh("alberta-injection", ALBERTA, today=TODAY, collect=fail(error))["outcome"] == outcome
    assert not (store / "alberta-injection.csv").exists()
    if outcome != "no change":
        assert "last_successful_check" not in src.manifest()["alberta-injection"]


def test_a_restricted_source_is_never_requested(store):
    asked = []
    result = refresh.refresh("gem-plants", {"access": "restricted", "import_steps": "Export the tracker"}, today=TODAY, collect=lambda *a: asked.append(a))
    assert result["outcome"] == "access restricted" and not asked


def test_a_late_release_is_reported_once_it_is_due(store, tmp_path):
    source = {**ALBERTA, "delay": {"expected": "2026-10-30", "note": "late"}}
    collect = lambda s, folder, known: ([epa(tmp_path / "x.xlsx")], {})  # noqa: E731
    rows, info = src.parse_epa([epa(tmp_path / "x.xlsx")])
    many = [{**r, "facility_id": f"{i}"} for i in range(20) for r in rows]
    src.offer("epa-storage", many, info, {}, TODAY)
    real, src.DATASETS["epa-storage"]["parse"] = src.DATASETS["epa-storage"]["parse"], lambda paths: (many, info)
    try:
        assert refresh.refresh("epa-storage", source, today=TODAY, collect=collect)["outcome"] == "delayed release"
        assert refresh.refresh("epa-storage", source, today="2026-10-01", collect=collect)["outcome"] in ("no change", "metadata only")
    finally:
        src.DATASETS["epa-storage"]["parse"] = real


def test_requests_retry_only_when_it_can_help(monkeypatch):
    calls, waits = [], []

    def opener(code, headers=None):
        def ask(request, timeout):
            calls.append(request)
            message = Message()
            for k, v in (headers or {}).items():
                message[k] = v
            raise urllib.error.HTTPError(request.full_url, code, "x", message, None)
        return ask
    for code, error, times in ((304, refresh.Unchanged, 1), (403, src.AccessRestricted, 1), (404, urllib.error.HTTPError, 1), (503, urllib.error.HTTPError, refresh.ATTEMPTS)):
        calls.clear()
        with pytest.raises(error):
            refresh.fetch("https://example.org", known={"etag": '"v1"'}, opener=opener(code, {"Retry-After": "7"}), wait=waits.append)
        assert len(calls) == times
    assert waits == [7] * (refresh.ATTEMPTS - 1) and calls[0].get_header("If-none-match") == '"v1"'
    assert "@" not in refresh.USER_AGENT and "co2crc" not in refresh.USER_AGENT.lower()


def test_the_paper_search_works_without_a_key_and_never_stores_one(tmp_path, monkeypatch, capsys):
    asked = []
    monkeypatch.setattr(refresh, "fetch", lambda url, *a, **k: (asked.append(url) or b'{"results": []}', {}))
    monkeypatch.delenv("OPENALEX_API_KEY", raising=False)
    paths, _ = refresh.paper_search({"endpoint": "https://api.example.org/works"}, tmp_path, {})
    assert len(paths) == len(src.THEMES) and not any("api_key" in u for u in asked)
    monkeypatch.setenv("OPENALEX_API_KEY", "test-value")
    _, seen = refresh.paper_search({"endpoint": "https://api.example.org/works"}, tmp_path, {})
    assert "test-value" not in capsys.readouterr().out + json.dumps(seen) + "".join(p.read_text() for p in paths)


# --------------------------------------------------------------- what is accepted now

def test_every_registered_dataset_is_documented_and_every_accepted_file_passes():
    known, held = refresh.registry(), src.manifest()
    assert set(known) == set(src.DATASETS)
    for name, row in known.items():
        assert all(row.get(k) for k in ("owner", "landing_page", "licence", "permitted_reuse", "provider_schedule", "units", "coverage", "review_owner")), name
        rows = src.load(name)
        if row["access"] == "restricted":
            assert not rows and held[name]["last_outcome"] == "access restricted", name
            continue
        assert src.validate(name, rows) == [], name
        assert held[name]["values_sha256"] == src.checksum(src.as_csv(rows)) and held[name]["rows"] == len(rows), name
