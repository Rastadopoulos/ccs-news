#!/usr/bin/env python3
"""What each principal chart shows, worked out once from this edition's data.

A finding holds the sentence a reader sees first, the explanation beside the chart, the qualification that must stay with
it, and what the statement rests on. Charts, the opening assessment, descriptions for screen readers, citations, saved
images and the printed reports all read the same entry. Every direction word follows from unrounded values. When a
comparison is unavailable, the finding says so in neutral words and no stronger wording is kept from an earlier edition.

States: `directly supported`, `calculated`, `CO2CRC assessment`, `reported through another source`.
"""

from __future__ import annotations

from math import fsum

import dashboard_editorial as ed
from dashboard_editorial import as_number, count_word, month_year, percent, plural, rounded
from storage_comparison import leave_one_out

STATES = ("directly supported", "calculated", "CO2CRC assessment", "reported through another source", "metadata only", "conflicting")
FRACTIONS = ((0.75, "Three-quarters", "three-quarters"), (2 / 3, "Two-thirds", "two-thirds"), (0.8, "Four-fifths", "four-fifths"), (0.5, "Half", "half"), (1 / 3, "One-third", "one-third"), (0.25, "One-quarter", "one-quarter"))
SHORT_COUNTRY = {"United States": "US", "United Kingdom": "UK"}


def fraction(share: float, tolerance: float = 0.025) -> str:
    """A plain fraction where the share is close to one, and otherwise the whole percentage."""
    near = min(FRACTIONS, key=lambda f: abs(f[0] - share))
    return near[2] if abs(near[0] - share) <= tolerance else f"{rounded(100 * share, 0)}%"


def upper(text: str) -> str:
    return text[:1].upper() + text[1:]


def add(c, key: str, **f) -> dict:
    """Registers a finding. The keys are fixed so that a check can compare every use with its evidence."""
    needed = ("headline", "subtitle", "text", "limit", "state", "population", "measure", "period", "calculation", "use")
    row = {"id": key, **{k: f.get(k, "") for k in needed}, "assessment": f.get("assessment", ""), "heading": f.get("heading", ""), "section": f.get("section", ""), "label": f.get("label", ""), "inputs": f.get("inputs", {})}
    if row["state"] not in STATES:
        raise ValueError(f"{key}: unknown evidence state {row['state']!r}")
    c.findings[key] = row
    return row


def size(change: float) -> str:
    return f"{rounded(100 * abs(change), 0)}%"


# --------------------------------------------------------------- deployment

def growth(c, pair: list[dict]) -> dict:
    """Two annual reports: facilities and design capacity."""
    sites, amount = pair
    was, now = month_year(c.gccsi["previous_edition"]["data_asof"]), month_year(c.gccsi["data_asof"])
    a, b = sites["change"], amount["change"]
    if a > 0 and b > 0 and a >= 2 * b:
        head = "CCS facility numbers grew much faster than capture capacity."
        heading = "Facility numbers grew faster than capture capacity"
    elif a > b and a > 0:
        head = "CCS facility numbers grew faster than capture capacity." if b > 0 else "CCS facility numbers grew while capture capacity did not." if b == 0 else "CCS facility numbers grew while capture capacity fell."
        heading = head.rstrip(".").replace("CCS facility", "Facility")
    elif a == b == 0:
        head = heading = "Facility numbers and capture capacity did not change."
    else:
        from dashboard_opening import headline
        head = headline(sites, amount)
        heading = "Facility numbers and capture capacity changed at different rates" if a != b else "Facility numbers and capture capacity changed at the same rate"

    def course(i: dict, what: str, unit: str) -> str:
        if i["change"] == 0:
            return f'{what} did not change from {i["new"]:g}{unit}.'
        return f'{what} {"rose" if i["change"] > 0 else "fell"} {size(i["change"])}, from {i["old"]:g} to {i["new"]:g}{unit}.'
    text = course(sites, "The number of operating facilities", "") + " " + course(amount, "Design capture capacity", " million tonnes per year")
    short = f'Between {was} and {now}, the reported number of operating CCS facilities {ed.moved(sites["new"], sites["old"]).replace("increased by", "rose").replace("decreased by", "fell")}, ' \
            f'{"while" if a != b else "and"} annual design capture capacity {ed.moved(amount["new"], amount["old"]).replace("increased by", "rose").replace("decreased by", "fell")}.'
    return add(c, "growth", headline=head, subtitle=f"Operating facilities and annual design capture capacity worldwide, {was} to {now}.", text=text,
               limit="Facilities that transport or store CO₂ can increase the count without adding capture capacity." if a > b else "The count includes facilities that only transport or store CO₂.",
               state="calculated", population="Commercial CCS facilities listed by the Global CCS Institute", measure="Operating facilities and design capture capacity", period=f"{was} to {now}",
               calculation=" ".join(f'{i["name"]}: ({i["new"]:g} − {i["old"]:g}) ÷ {i["old"]:g} = {round(100 * i["change"], 4):g}%.' for i in pair), use="Growth of reported totals. Not a count of openings",
               heading=heading.rstrip("."), assessment=short, section="deployment", label="Section 3", inputs={i["name"]: [i["old"], i["new"]] for i in pair})


def additions(c, steps: list[dict], by: dict, periods: list[str]) -> dict:
    """What was added in each interval between comparable counts."""
    last = steps[-1]
    add_now = last["capacity"][1] - last["capacity"][0]
    year = last["to"]
    built = [float(by[p]["construction"]["capacity_mtpa"]) for p in periods]
    dates = [by[p]["operating"]["observation_date"] for p in periods]
    month = {ed.month_year(d[:7]).split(" ")[0] for d in dates if len(d) >= 7}
    observed = f'{next(iter(month))} observations in {ed.join_list(periods)}' if len(month) == 1 else f"observations in {ed.join_list(periods)}"
    unit = "million tonnes per year"

    def moved(s: dict) -> str:
        d = s["capacity"][1] - s["capacity"][0]
        span = f'between {s["from"]} and {s["to"]}'
        if d == 0:
            return f"did not change {span}"
        return f'{"increased" if d > 0 else "decreased"} by {abs(d):g} {unit} {span}'
    if len(steps) > 1 and last["annual"] and steps[-2]["annual"]:
        prior = steps[-2]["capacity"][1] - steps[-2]["capacity"][0]
        if add_now > 0 and prior > 0:
            head = (f"Annual additions to operating capture capacity slowed in {year}." if add_now < prior else f"Annual additions to operating capture capacity rose in {year}." if add_now > prior
                    else f"Annual additions to operating capture capacity were unchanged in {year}.")
        elif add_now == 0:
            head = f"Operating capture capacity did not change in {year}."
        else:
            head = f"Operating capture capacity {'grew' if add_now > 0 else 'fell'} in {year}."
        text = f"Operating capacity {moved(steps[-2])}, then {moved(last)}."
    else:
        head = f'Operating capture capacity {"did not change" if add_now == 0 else "grew" if add_now > 0 else "fell"} between {last["from"]} and {year}.'
        text = f"Operating capacity {moved(last)}."
    a, b = built[-2], built[-1]
    text += f' Capacity under construction {"did not change from" if a == b else ("rose" if b > a else "fell") + f" from {a:g} to"} {b:g} {unit} in the latest interval.'
    n = len(periods)
    return add(c, "additions", headline=head, subtitle=f"Global CCS facilities and design capture capacity, {observed}.", text=text,
               limit=f"{upper(count_word(n))} observations cannot establish a lasting trend. The changes are net of closures, reclassified facilities and newly recorded sites.", state="calculated",
               population="Commercial CCS facilities listed by the Global CCS Institute", measure="Design capture capacity", period=f"{periods[0]}–{periods[-1]}",
               calculation=" ".join(f'{s["label"]}: {s["capacity"][1]:g} − {s["capacity"][0]:g} = {s["capacity"][1] - s["capacity"][0]:g} Mt/year.' for s in steps), use="Net change between reported counts", section="deployment", label="Section 3",
               inputs={"operating_mtpa": [float(by[p]["operating"]["capacity_mtpa"]) for p in periods], "construction_mtpa": built, "facilities": [float(by[p]["operating"]["facilities"]) for p in periods]})


def unbuilt(c, now: dict, total: float) -> dict:
    """Capacity that has not reached construction."""
    v = {k: float(r["capacity_mtpa"]) for k, r in now.items()}
    waiting = v["advanced"] + v["early"]
    share = waiting / total
    asof = month_year(c.gccsi["data_asof"])
    near = fraction(share)
    return add(c, "unbuilt", headline=f"{upper(near)} of identified capture capacity had yet to reach construction.", subtitle=f"Worldwide design capture capacity by development stage, {asof}.",
               text=f"Of {total:g} million tonnes of annual capacity identified by the Global CCS Institute, {waiting:g} million tonnes were still in early or advanced development. Turning these plans into operating capacity depends on approvals, investment decisions, infrastructure and commercial agreements.",
               limit="Proposed capacity can change, be delayed or be cancelled. These shares are not probabilities of completion.", state="calculated", population="All stages listed by the Global CCS Institute", measure="Design capture capacity", period=asof,
               calculation=f'({v["advanced"]:g} + {v["early"]:g}) ÷ {total:g} = {percent(waiting, total)}. Operating share: {v["operating"]:g} ÷ {total:g} = {percent(v["operating"], total)}.', use="Share of stated design capacity",
               heading="Most proposed capacity remains in development" if share > 0.5 else "Part of the identified capacity remains in development",
               assessment=f"About {rounded(100 * share, 0)}% of all identified capture capacity had yet to reach construction in {asof}.", section="deployment", label="Section 3", inputs=v | {"total": total})


def scale(c, rows: list[dict], base: dict) -> dict:
    """Design capacity beside annual emissions. The scopes are nested."""
    of = {r["scope"]: r for r in rows}
    op, both, every = (r for r in rows if r["scope"] != "Under construction")
    total, asof = float(base["fossil_mt"]), month_year(c.gccsi["data_asof"])
    small = as_number(every["share"]) < 0.1
    return add(c, "scale", headline="Operating CCS capacity remains small relative to global CO₂ emissions." if small else "Operating CCS capacity compared with global CO₂ emissions.",
               subtitle=f'{asof} design capacity as a share of {base["year"]} fossil and industrial CO₂ emissions. Each bar includes the stages above it.',
               text=f'Operating capacity of {float(op["mt"]):g} million tonnes per year was equivalent in scale to {percent(op["mt"], total, 2)} of annual emissions. Including construction raises the comparison to {percent(both["mt"], total, 2)}. Including all proposed capacity gives about {percent(every["mt"], total, 2)}.',
               limit="The figures illustrate scale. They do not measure actual capture or emissions avoided.", state="calculated", population="Capture facilities worldwide, and all fossil and industrial CO₂ emissions", measure="Design capture capacity as a share of emissions",
               period=f'{asof}, against {base["year"]}', calculation="; ".join(f'{r["scope"]}: {float(r["mt"]):g} ÷ {total:g} = {percent(r["mt"], total, 2)}' for r in of.values()) + ".", use="Scale only", section="deployment", label="Section 3")


# ------------------------------------------------------------------ storage

def composition(c) -> dict:
    s = c.london["summary"]
    total, eor = s["cumulative_all_storage_mt"], s["by_storage_class"]["eor"]["cumulative_mt"]
    share, partial = eor / total, s["incomplete_year"]
    near = fraction(share)
    years = f'{s["year_start"]}–{s["year_end"]}'
    return add(c, "composition", headline=f"Enhanced oil recovery accounts for about {near} of historical recorded volumes.", subtitle=f"London Register, cumulative reported CO₂ volumes by storage category, {years}.",
               text=f"The register records {rounded(total, 1)} million tonnes of CO₂. About {rounded(100 * share, 0)}% is associated with enhanced oil recovery, where CO₂ is injected to assist oil production. Some volumes may include recycled CO₂. This limits what the total can tell us about permanent storage or climate mitigation.",
               limit=(f'Reporting for {partial["year"]} is incomplete. ' if partial else "") + "The register lists selected projects and is not a census.", state="calculated", population=f'{s["project_count"]} register entries', measure="Reported CO₂ volume", period=years,
               calculation=f"{eor:.6f} ÷ {total:.6f} = {percent(eor, total)}.", use="Share of recorded volumes. Not verified permanent storage", section="deployment", label="Section 3")


def country(name: str) -> str:
    return SHORT_COUNTRY.get(name, name)


def absent(c) -> dict | None:
    """The largest entries that reported in the earlier year and not yet in the later one."""
    r = c.compared
    top = r["largest_only_earlier"]
    if not top or r["all"]["earlier_mt"] is None or r["all"]["later_mt"] is None:
        return None
    places = {t["country"] for t in top}
    return {"rows": top, "mt": fsum(t["earlier_mt"] for t in top), "gap": r["all"]["earlier_mt"] - r["all"]["later_mt"], "where": country(next(iter(places))) if len(places) == 1 else ""}


def storage_trend(c, rows: list[dict]) -> dict:
    """Two totals beside each other, without reading a change of storage into a change of reporting."""
    complete, partial = [r for r in rows if not r["provisional"]], next((r for r in rows if r["provisional"]), None)
    last, years = complete[-1], f'{rows[0]["year"]}–{rows[-1]["year"]}'
    subtitle = f"Annual volumes by storage category, in million tonnes of CO₂, and number of entries with a figure, London Register, {years}."
    unit = "million tonnes"
    if not partial or partial["total"] is None or last["total"] is None:
        before = complete[-2] if len(complete) > 1 else None
        text = f'The register records {rounded(last["total"], 1)} {unit} from {last["count"]} entries for {last["year"]}' + (f', compared with {rounded(before["total"], 1)} {unit} from {before["count"]} entries for {before["year"]}.' if before and before["total"] is not None else ".")
        return add(c, "storage", headline=f'The register records {rounded(last["total"], 1)} {unit} of CO₂ for {last["year"]}.', subtitle=subtitle, text=text,
                   limit="Different entries report in each year, so a change in the total can reflect reporting as well as activity.", state="calculated", population="All register entries with a figure", measure="Reported CO₂ volume", period=years, calculation="", use="Reported totals",
                   heading="Reported storage depends on who reports", assessment=text, section="deployment", label="Section 3")
    fewer = partial["count"] < last["count"]
    text = (f'The register records {rounded(partial["total"], 1)} {unit} from {partial["count"]} {plural(partial["count"], "entry", "entries")} for {partial["year"]}, compared with {rounded(last["total"], 1)} {unit} from {last["count"]} entries for {last["year"]}.')
    gone = absent(c)
    if gone and len(gone["rows"]) == 3 and gone["gap"] > 0 and gone["mt"] > gone["gap"]:
        text += (f' Three {gone["where"] + " " if gone["where"] else ""}entries with no {partial["year"]} figure alone accounted for {rounded(gone["mt"], 1)} {unit} in {last["year"]}. '
                 f'This exceeds the {rounded(gone["gap"], 1)} million tonne gap between the reported totals.')
    said = (f'Fewer entries reported {partial["year"]} volumes, preventing a reliable conclusion about whether worldwide storage rose or fell.' if fewer else
            f'Reporting for {partial["year"]} is still incomplete, so the register cannot yet show whether worldwide storage rose or fell.')
    return add(c, "storage", headline=f'Fewer entries reported storage for {partial["year"]}, obscuring the global trend.' if fewer else f'Reporting for {partial["year"]} is incomplete, so the global trend is not yet clear.', subtitle=subtitle, text=text,
               limit=f'We cannot establish whether global storage rose or fell. Reporting for {partial["year"]} is incomplete.', state="calculated", population="All register entries with a figure", measure="Reported CO₂ volume", period=years,
               calculation=f'CO2CRC added the entries for each year: {last["total"]:.8g} Mt from {last["count"]} entries and {partial["total"]:.8g} Mt from {partial["count"]}.', use="Reported totals only. No trend may be inferred",
               heading="The global storage trend remains uncertain", assessment=said, section="deployment", label="Section 3")


# ---------------------------------------------------- Australia and funding

def gorgon(c) -> dict | None:
    """Injected CO₂ as a share of the reservoir CO₂ available for injection, from one report and one period."""
    rows = [r for r in c.operator if r["project_id"] == "au-gorgon-ccs" and r["measure"] in ("available_for_injection", "annual_injection")]
    by: dict = {}
    for r in rows:
        by.setdefault(r["period_label"], {})[r["measure"]] = r
    pairs = {k: v for k, v in by.items() if len(v) == 2 and len({(r["unit"], r["volume_basis"], r["period_start"], r["period_end"], r["source_name"]) for r in v.values()}) == 1}
    if not pairs:
        return None
    period = max(pairs, key=lambda k: pairs[k]["annual_injection"]["period_end"])
    into, available = (float(pairs[period][k]["value"]) for k in ("annual_injection", "available_for_injection"))
    if not available or not 0 <= into <= available:
        return None
    label = period.split(" financial")[0]
    row = pairs[period]["annual_injection"]
    return add(c, "gorgon", headline=f"Gorgon injected about {fraction(into / available)} of the reservoir CO₂ available for injection in {label}.", subtitle=f"Gorgon, Western Australia, whole facility, {period}, tonnes of CO₂ equivalent (CO₂e).",
               text=f"Chevron reported that {rounded(available / 1e6, 2)} million tonnes CO₂e were removed from produced gas and available for injection. Of this amount, {rounded(into / 1e6, 2)} million tonnes were injected underground. Chevron identifies reservoir pressure management as the constraint on injection.",
               limit="This is a share of the CO₂ available. It does not measure compliance with a regulatory condition or use of the design capacity.", state="calculated", population="Gorgon, whole facility", measure="Injected ÷ available for injection, CO₂e", period=period,
               calculation=f"{into:,.0f} ÷ {available:,.0f} = {percent(into, available)}.", use="Share of available reservoir CO₂", section="australia", label="Section 4", inputs={"injected_t": into, "available_t": available, "source": row["source_name"], "locator": row["locator"], "url": row["source_url"], "note": row.get("public_note", "")})


def programmes(c) -> dict:
    """How many programmes are followed, how many are specific to CCS and how many limits can be added."""
    every, specific, added = c.programmes, [p for p in c.programmes if p["scope"] == "ccs-specific"], [p for p in c.programmes if p["limit_group"] == "dedicated"]
    n, m, k = len(every), len(specific), len(added)
    total = fsum(p["added_aud"] for p in added)
    head = f"{upper(count_word(k))} {plural(k, 'programme discloses a separate CCS funding limit of', 'programmes disclose separate CCS funding limits totalling')} {ed.money(total)}." if k else "No programme discloses a separate CCS funding limit that can be added."
    return add(c, "programmes", headline=head, subtitle=f"Government programmes monitored by CO2CRC, by the kind of limit they publish, at exchange rates of {ed.long_date(c.model['fx_asof'])}.",
               text=f"CO2CRC monitors {n} programmes and funding measures. {upper(count_word(m))} are classified as CCS-specific. " + (f"{upper(count_word(k))} {plural(k, 'has a', 'have')} published, separately identifiable {plural(k, 'limit', 'limits')} that can be added without overlap. " if k else "")
                    + "Other measures include broader industrial programmes, tax incentives, estimates and funding already counted within a larger programme.",
               limit="These are multi-year ceilings. The total cannot establish how much funding remains available or how much has reached projects.", state="calculated", population=f"{n} programmes and funding measures", measure="Published programme limits", period="Programme lifetimes",
               calculation=" + ".join(f'{p["programme"]}, {ed.money(p["added_aud"])}' for p in added) + (f" = {ed.money(total)}." if added else ""), use="Ceilings. Never described as spent, remaining or available", section="funding", label="Section 5",
               inputs={"monitored": n, "specific": m, "added": k, "total_aud": total})


def usd(value: float) -> str:
    """Totals of awards, with enough digits to repeat the division."""
    return f"US${rounded(value / 1e9, 2)} billion" if value >= 999.5e6 else f"US${rounded(value / 1e6, 1)} million"


def payments(c) -> dict | None:
    """Recorded payments against commitments, for the reviewed awards that have both."""
    from dashboard_evidence import award_rows
    rows, unmatched = award_rows(c)
    if not rows:
        return None
    both = [r for r in rows if r["obligated"] is not None and r["obligated"] > 0 and r["paid"] is not None]
    promised, paid = fsum(r["obligated"] for r in both), fsum(r["paid"] for r in both)
    counts = {"curated": len(rows) + len(unmatched), "matched": len(rows), "both": len(both), "positive": sum(r["paid"] > 0 for r in both), "zero": sum(r["paid"] == 0 for r in both), "negative": sum(r["paid"] < 0 for r in both),
              "unknown": sum(r["paid"] is None for r in rows), "obligated_usd": promised, "paid_usd": paid, "unmatched": [u["award_id"] for u in unmatched]}
    if not both or not promised:
        return add(c, "payments", headline="Payments cannot yet be compared with commitments for the selected US awards.", subtitle="Selected US federal awards for carbon management.", text="No selected award has both a committed amount and a recorded payment in the data CO2CRC holds.",
                   limit="A missing payment is unknown and is not zero.", state="directly supported", population="Selected US federal awards", measure="Outlays and obligations", period="", calculation="", use="No ratio", inputs=counts)
    counts["sensitivity"] = test = leave_one_out([(r["award_id"], r["obligated"], r["paid"]) for r in both])
    day = ed.long_date(c.data["us-awards"].entry["last_successful_check"])
    share = percent(paid, promised)
    n = len(both)
    depends = ""
    if test:
        without = sorted(m["without_ratio"] for m in test["members"] if m["without_ratio"] is not None)
        large = sorted((r["obligated"] for r in both), reverse=True)[:2]
        depends = f" Leaving out any one award moves the share to between {percent(without[0], 1)} and {percent(without[-1], 1)}." if without else ""
        depends += f" The two largest awards hold {percent(fsum(large), promised, 0)} of the commitments." if n > 2 and fsum(large) > promised / 2 else ""
    return add(c, "payments", headline=f"US federal records show payments equal to {share} of commitments across {n} selected CCS awards.", subtitle=f"Balances to date for selected carbon management awards with both figures, USAspending, read on {day}.",
               text=f"For awards with both figures, the government had committed {usd(promised)} and recorded payments of {usd(paid)}. Payments can occur over several years and reporting can lag.",
               limit=f"The percentage covers only these {n} awards. The balance is not described as unspent or available.", state="calculated", population=f"{n} of {counts['curated']} selected awards", measure="Total outlays ÷ total obligations", period=f"Balances read on {day}",
               calculation=f"US${paid:,.2f} ÷ US${promised:,.2f} = {share}." + depends, use="Ratio of totals for the selected awards", heading="US commitments exceed recorded payments" if paid < promised else "US payments and commitments",
               assessment=f"For {n} selected federal awards with both figures, payments to date equalled {share} of commitments. Award timing and reporting delays affect this comparison.", section="funding", label="Section 5", inputs=counts)


def tells(c) -> list[dict]:
    """The findings that lead the page. A finding that this edition's data do not support is left out."""
    return [c.findings[k] for k in ("growth", "unbuilt", "storage", "payments") if k in c.findings and c.findings[k]["assessment"]]


def ledger(c) -> list[dict]:
    """One row for each finding, saved with the model so that a reviewer can trace it."""
    keep = ("id", "headline", "state", "population", "measure", "period", "calculation", "limit", "use")
    return [{k: f[k] for k in keep} | {"evaluated": c.build_date} for f in c.findings.values()]
