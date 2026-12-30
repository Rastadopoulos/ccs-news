#!/usr/bin/env python3
"""Build the CCS Intelligence Dashboard from extracted briefing facts.

Reads structured fact records produced by the extraction layer:
  * dashboard/data/facts-backfill.jsonl   — one-time frozen history (all briefings so far)
  * dashboard/data/raw/*.jsonl            — per-briefing raw extractions (backfill staging)
  * dashboard/data/quarterly/*.jsonl      — periodic external reports (e.g. GCCSI quarterly
                                            updates), extracted on arrival, same schema
  * audit/*-facts.json                    — ongoing per-day emissions from the daily routine

...normalises money to A$ (one day's official rates from dashboard/data/fx_rates.json),
dedups across days (reusing scripts/_canon.py), excludes `radar` items from time-series
counts, and renders a single self-contained HTML file (inline SVG charts, no external deps):

  * dashboard/index.html                  — the live rolling dashboard
  * dashboard/snapshots/YYYY-MM-DD.html   — dated board-ready snapshot (pass --snapshot DATE)

Usage:
  python scripts/build_dashboard.py                 # rebuild dashboard/index.html
  python scripts/build_dashboard.py --snapshot 2026-07-11   # also write a dated snapshot

Design notes:
  * No external dependencies beyond the standard library + scripts/_canon.py.
  * Charts are hand-rendered inline SVG so the file works offline, over email, and as a
    Claude Artifact (strict CSP: no external hosts).
  * Every figure traces to its source item; commitment-status weighting keeps announced
    money from being conflated with committed/spent money.
  * The published page is assembled by scripts/reliability_dashboard.py. From render() it
    keeps the head, the styles, section 6 (world map) and the scripts. The numbered views 1-10
    that render() also builds are working views and are NOT published. Reader-facing words and
    number formats come from scripts/dashboard_editorial.py (see dashboard/EDITORIAL_STYLE_GUIDE.md).
"""

from __future__ import annotations

import csv
import glob
import html
import json
import math
import os
import sys
from collections import Counter, defaultdict
from datetime import date, datetime

# Reuse the repo's canonicalisation + dedup helpers (single source of truth).
sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from _canon import canonical_url, fuzzy_key, jaccard  # noqa: E402
from _countries import (COUNTRY_ISO, NON_COUNTRY_TOKENS, split_compound,  # noqa: E402
                         CONTINENT_GROUPS, GROUP_ORDER)
import _worldmap as W  # noqa: E402  (generated — see scripts/gen_worldmap.py)
import _funding  # noqa: E402  (one set of funding rules — see scripts/_funding.py)
import dashboard_design as design  # noqa: E402
import _curation  # noqa: E402  (curated CSV datasets — see scripts/_curation.py)
import dashboard_editorial as editorial  # noqa: E402
from reliability_dashboard import datasets_added, upgrade_body  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(ROOT, "dashboard", "data")
RAW_DIR = os.path.join(DATA_DIR, "raw")
QUARTERLY_DIR = os.path.join(DATA_DIR, "quarterly")
AUDIT_DIR = os.path.join(ROOT, "audit")
OUT_HTML = os.path.join(ROOT, "dashboard", "index.html")
SNAP_DIR = os.path.join(ROOT, "dashboard", "snapshots")

# Commitment-status weights: how much of a headline figure we treat as "real money"
# for the money-committed trendlines. Announced intentions are discounted; cancelled
# money is tracked separately as a negative signal (never added to positive totals).
STATUS_WEIGHT = {
    "announced": 0.25,
    "allocated": 0.75,
    "committed": 1.00,
    "spent": 1.00,
    "cancelled": 0.0,   # tracked separately, not summed into positive commitment
    "na": 0.0,
}

REGION_ORDER = ["APAC", "China", "India", "North America", "Europe-UK",
                "Middle East", "Latin America", "Africa", "Global"]

# Peer jurisdictions for the Australia benchmark panel.
PEER_COUNTRIES = ["Australia", "United States", "United Kingdom", "European Union",
                  "Canada", "Norway", "Japan", "South Korea", "Malaysia", "China"]

PALETTE = ["#1f6f8b", "#e8a87c", "#41729f", "#c06c84", "#5b8c5a", "#d9a441",
           "#8e6c88", "#3a7ca5", "#c1666b", "#6d9dc5", "#a37b73", "#7fb069"]

# Countries whose landmass is sub-pixel on a world map — drawn as an explicit
# marker dot as well as (where it exists) their outline, so they stay visible
# and hoverable. Qatar and Singapore are both material CCS jurisdictions.
MICRO_ISO = {"SG", "QA", "BH"}

# Plain-English expansions of the storage taxonomy. Used verbatim in the map
# legend and the country card — the terms mean nothing to a non-specialist
# reader on their own, and "EOR" in particular reads as jargon.
STORAGE_CLASS_LABEL = {k: v[0] for k, v in editorial.STORAGE_CLASS.items()}
STORAGE_CLASS_DEF = {k: v[1] for k, v in editorial.STORAGE_CLASS.items()}


# ---------------------------------------------------------------------------
# Load + normalise
# ---------------------------------------------------------------------------

def load_fx(upto=None):
    """Exchange rates and their date, as they stood for an edition (by default the one being built)."""
    return _funding.rates_for(upto or _curation.as_of())


def load_reference():
    """Load the external GCCSI baseline (optional — returns None if absent)."""
    path = os.path.join(DATA_DIR, "reference-baseline.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_storage_baseline():
    """Load the cumulative-storage baseline (GCCSI × Imperial reconciliation; optional)."""
    path = os.path.join(DATA_DIR, "storage-baseline.json")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_reference_countries():
    """Per-country GCCSI facility counts, capacity and policy status.

    Source of truth is dashboard/data/curation/gccsi-countries.csv, written by
    scripts/gen_gccsi_countries.py from the Global Status report. Returns None
    when absent so the GCCSI map layers render as "no data" rather than the
    build failing."""
    return _curation.load_reference_countries()


def load_gccsi_baseline():
    """The latest imported Global Status report: its edition plus its named
    operating and in-construction facilities. Written by the ingest_gccsi_*
    importer. Every edition label on the page is read from here, so importing a
    new report moves the figures and their labels together. None if absent."""
    base = os.path.join(DATA_DIR, "baselines", "gccsi")
    try:
        with open(os.path.join(base, "metadata.json"), encoding="utf-8") as f:
            meta = json.load(f)
        facilities = {}
        for stage in ("operating", "construction"):
            with open(os.path.join(base, f"{stage}-projects.csv"),
                      encoding="utf-8-sig", newline="") as f:
                facilities[stage] = list(csv.DictReader(f))
    except FileNotFoundError:
        return None
    return {"edition": str(meta["edition"]), "data_asof": meta["data_asof"], **facilities}


def load_funding_enrichment():
    """Re-extraction overlay for money-carrying records: who funds it, what the
    figure measures, over what period, and whether it duplicates another
    record. Empty overlay means corpus figures are used raw."""
    return _curation.load_funding_enrichment()


def load_funding_programmes():
    """Standing government CCS funding programmes."""
    return _curation.load_funding_programmes()


def _iter_records():
    """Yield raw records from all sources."""
    backfill = os.path.join(DATA_DIR, "facts-backfill.jsonl")
    sources = []
    if os.path.exists(backfill):
        sources.append(backfill)
    sources += sorted(glob.glob(os.path.join(RAW_DIR, "*.jsonl")))
    # Periodic external reports (e.g. GCCSI quarterly updates) — same schema, extracted
    # on arrival rather than daily. Centrally deduped against the daily corpus like everything else.
    quarterly_sources = sorted(glob.glob(os.path.join(QUARTERLY_DIR, "*.jsonl")))
    sources += quarterly_sources
    quarterly_set = set(quarterly_sources)
    for path in sources:
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    rec = json.loads(line)
                except json.JSONDecodeError as e:
                    print(f"  ! skipping bad JSONL line in {os.path.basename(path)}: {e}",
                          file=sys.stderr)
                    continue
                if path in quarterly_set:
                    # All of a quarterly report's items share one ingestion-date
                    # stamp (the date the file landed), not a real per-item news
                    # date — a week-by-week trend chart would show a false spike
                    # in whatever week the report happened to be processed.
                    rec["_periodic_report"] = True
                yield rec
    # Ongoing per-day emissions (JSON arrays).
    for path in sorted(glob.glob(os.path.join(AUDIT_DIR, "*-facts.json"))):
        with open(path, encoding="utf-8") as f:
            try:
                arr = json.load(f)
            except json.JSONDecodeError as e:
                print(f"  ! skipping bad facts file {os.path.basename(path)}: {e}",
                      file=sys.stderr)
                continue
            for rec in arr:
                yield rec


def load_records(fx, day=None):
    """Load, normalise A$, and dedup all records. Returns (fresh, radar, stats).

    With `day`, records made after that edition date are left out."""
    seen_urls = {}          # canonical_url -> record
    kept = []
    dropped_dupes = 0
    for rec in _iter_records():
        if day and not _curation.recorded_by(rec, day):
            continue
        # Normalise money to A$.
        amt = rec.get("amount")
        cur = rec.get("currency")
        if amt is not None and cur in fx:
            rec["amount_aud"] = round(amt * fx[cur])
        elif amt is not None and cur not in fx:
            rec["amount_aud"] = None
            rec["_fx_missing"] = cur
        else:
            rec["amount_aud"] = None
        kept.append(rec)

    # Dedup: keep the earliest fresh occurrence. Fresh records go first, so a radar
    # mention can never push out a fresh record of the same story, even an earlier one.
    def by_date(r):
        return (r.get("briefing_date", ""), 0 if r.get("item_status") == "fresh" else 1)
    kept.sort(key=lambda r: tuple(reversed(by_date(r))))
    deduped = []
    fuzz_index = []  # list of (fuzzy tuple, primary_org)
    for rec in kept:
        url = rec.get("url") or ""
        cu = canonical_url(url) if url else ""
        is_dupe = False
        if cu and cu in seen_urls:
            is_dupe = True
        else:
            fk = fuzzy_key(rec.get("headline", ""), rec.get("source"))
            orgs = rec.get("organisations") or []
            primary = (orgs[0].lower() if orgs else "")
            for (ofk, oorg) in fuzz_index:
                if jaccard(fk, ofk) >= 0.7 and (not primary or not oorg or primary == oorg):
                    is_dupe = True
                    break
            if not is_dupe:
                fuzz_index.append((fk, primary))
        if is_dupe:
            dropped_dupes += 1
            continue
        if cu:
            seen_urls[cu] = rec
        deduped.append(rec)
    deduped.sort(key=by_date)

    # Apply the funding re-extraction overlay. Doing it here means every view
    # downstream — KPIs, map, region tables — sees the same corrected money.
    enrich = load_funding_enrichment()
    dup_dropped = 0
    fixes = _curation.load_source_corrections(day)
    deduped = [_curation.corrected_source(r, fixes.get(r.get("id"))) for r in deduped]
    pages = _curation.load_page_dates()
    for rec in deduped:
        page = pages.get((rec.get("url") or "").split("#")[0].rstrip("/"))
        if page and rec.get("pub_date") and not rec.get("_fixed"):
            day_used, origin, why = _curation.reconciled_date(rec["pub_date"], rec.get("briefing_date"), page["published"])
            if why:
                rec["_date_note"] = {"recorded": rec["pub_date"], "page": page["published"], "used": day_used, "from": origin, "why": why}
                rec["pub_date"] = day_used
    statements = _curation.load_record_statements()
    deduped = [_curation.corrected_statement(r, statements.get(r.get("id"))) for r in deduped]
    for rec in deduped:
        e = enrich.get(rec.get("id"))
        if not e:
            continue
        if e.get("corrected_currency"):
            # The original source gives another amount or currency than the record. The stored record is not changed.
            rec["_recorded_money"] = (rec.get("amount"), rec.get("currency"))
            rec["amount"], rec["currency"] = float(e["corrected_amount"]), e["corrected_currency"]
            rec["amount"] = int(rec["amount"]) if rec["amount"].is_integer() else rec["amount"]
            rec["amount_aud"] = round(rec["amount"] * fx[rec["currency"]]) if rec["currency"] in fx else None
        rec["_funder_type"] = e.get("funder_type")
        rec["_basis"] = e.get("basis")
        rec["_period_years"] = e.get("period_years")
        rec["_funding_note"] = e.get("note")
        for key in ("ccs_scope", "programme_id", "instrument", "decision_stage", "public_note"):
            rec["_" + key] = e.get(key)
        if e.get("force_status"):
            rec["_status_was"] = rec.get("commitment_status")
            rec["commitment_status"] = e["force_status"]
        if e.get("duplicate_of"):
            # The news item is real and stays in the corpus; its money is not
            # new money, so the amount is removed rather than the record.
            # Capacity is excluded the same way and for the same reason — a
            # restated project's Mtpa is not new capacity either, and until
            # 2026-07-28 this side of the same known duplicate (e.g. the
            # Pathways Alliance pair) was still being summed into pipeline_cap.
            rec["_dup_of"] = e["duplicate_of"]
            rec["_amount_aud_excluded"] = rec.get("amount_aud")
            rec["amount_aud"] = None
            rec["_capacity_mtpa_excluded"] = rec.get("capacity_mtpa")
            rec["capacity_mtpa"] = None
            dup_dropped += 1
    if dup_dropped:
        print(f"  · {dup_dropped} duplicate money figures excluded from totals "
              f"(same commitment reported twice)", file=sys.stderr)

    fresh = [r for r in deduped if r.get("item_status") == "fresh"]
    radar = [r for r in deduped if r.get("item_status") == "radar"]

    # The overlay is keyed by record id, so it only ever covers the records that
    # existed when it was last reviewed. New money arriving afterwards is counted
    # in full by default — the safe direction for a total, but it means the audit
    # silently decays. Surface the backlog on every build.
    #
    # Scoped to `fresh` on purpose: radar items carry money but are excluded from
    # every total, so flagging them would be noise that trains people to ignore
    # this warning.
    UNREVIEWED.clear()
    UNREVIEWED.extend(r for r in fresh if r.get("amount_aud") and r.get("id") not in enrich)
    if UNREVIEWED:
        print(f"  ! {len(UNREVIEWED)} money figure(s) not yet classified in "
              f"funding-enrichment.json — counted in full for now:", file=sys.stderr)
        for r in UNREVIEWED[:8]:
            print(f"      {r.get('id')}  {r.get('currency')} {r.get('amount'):,.0f}"
                  f"  {r.get('headline','')[:60]}", file=sys.stderr)
        if len(UNREVIEWED) > 8:
            print(f"      … and {len(UNREVIEWED) - 8} more", file=sys.stderr)
    stats = {"total_loaded": len(kept), "deduped": len(deduped),
             "dropped_dupes": dropped_dupes, "fresh": len(fresh), "radar": len(radar)}
    return fresh, radar, stats


def attach_places(records, crosswalk):
    """Add the reviewed location of each record.

    `_places` lists the countries a record is shown under: one physical site or
    responsible jurisdiction, several for a genuinely multinational item, none for
    a worldwide or unresolved one. `_place` is set only for a single location, so
    money is never counted under two countries."""
    for rec in records:
        link = crosswalk.get(rec.get("id")) or {}
        scope, primary = link.get("geography_scope"), link.get("primary_geography")
        tags = rec.get("countries") or []
        rec["_place"] = primary if scope == "single" else None
        rec["_places"] = [primary] if scope == "single" and primary else [] if scope in ("global", "unresolved") else tags
    return records


def places(rec):
    return rec["_places"] if "_places" in rec else rec.get("countries") or []


def committed_aud(rec):
    """Status-weighted A$ figure for positive commitment totals (0 if none/cancelled).

    Also drops anything the funding re-extraction found is not a CCS funding
    flow — a whole-economy investment total, a lawsuit value, a merger synergy
    target, or a supplier sub-contract already inside a project's capex. Without
    this the same money is counted twice, or money that was never CCS funding is
    counted at all."""
    a = rec.get("amount_aud")
    if a is None:
        return 0.0
    basis = rec.get("_basis")
    if basis and basis not in FUNDING_BASES:
        return 0.0
    w = STATUS_WEIGHT.get(rec.get("commitment_status", "na"), 0.0)
    return a * w


# Bases that represent an actual flow of money into CCS. Market aggregates,
# legal claims, merger synergies and supplier sub-contracts are excluded: the
# first three are not CCS funding, and the last is spend already counted inside
# a project's capex.
FUNDING_BASES = {"government-funding", "private-investment", "project-capex"}


def funding_flow(rec):
    """A$ this record contributes to funding totals, or 0.

    Applies the re-extraction overlay: duplicates have already had their amount
    removed at load time, and anything that is not a genuine CCS funding flow is
    filtered out here."""
    if rec.get("_basis") and rec["_basis"] not in FUNDING_BASES:
        return 0.0
    return rec.get("amount_aud") or 0.0


def is_public_money(rec):
    return rec.get("_funder_type") in ("government", "mixed")


# Money records with no entry in funding-enrichment.json. Populated during load
# and surfaced on the dashboard so the review backlog is visible, not just logged.
UNREVIEWED = []


FIRM_STATUS = {"committed", "spent"}          # capacity in projects that are real
PIPELINE_STATUS = {"announced", "allocated"}  # capacity still speculative


def capacity(rec):
    """CO2 capture/storage capacity in Mtpa for this item (0 if none)."""
    c = rec.get("capacity_mtpa")
    return c if isinstance(c, (int, float)) and c > 0 else 0.0


# Signal-feed buckets. Rule-based over existing fields (no extra data) — priority-ordered,
# first match wins. Transparent heuristic, noted on the dashboard; the goal is to turn a flat
# "high relevance" list into something the CEO can act on Monday. A per-item LLM-assigned bucket
# is the higher-fidelity future option (would need re-extraction).
def signal_bucket(r):
    it = r.get("instrument_type") or ""
    sec = r.get("section") or ""
    vc = set(r.get("value_chain") or [])
    ots = set(r.get("org_types") or [])
    if it in ("policy", "incentive", "tax-credit") or r.get("target_year"):
        return "Policy & advocacy hooks"
    if (vc & {"storage", "transport"}) and it in (
            "offtake", "MoU-JV", "infrastructure", "project-milestone", "project-FID"):
        return "Storage customers & cross-border demand"
    if it == "offtake":
        return "Storage customers & cross-border demand"
    if (ots & {"OG-major", "NOC", "developer"}) and it in (
            "project-FID", "project-milestone", "project-cancellation"):
        return "Competitor & peer project moves"
    if sec == "technology" or (vc & {"DAC", "BECCS", "mineralisation", "utilisation", "marine-CDR"}):
        return "Technology threats & substitutes"
    if it in ("investment", "M&A", "MoU-JV"):
        return "Partnership & investment targets"
    return "Other high-relevance"


SIGNAL_ORDER = [
    "Policy & advocacy hooks",
    "Storage customers & cross-border demand",
    "Competitor & peer project moves",
    "Technology threats & substitutes",
    "Partnership & investment targets",
    "Other high-relevance",
]


# ---------------------------------------------------------------------------
# Formatting + SVG helpers
# ---------------------------------------------------------------------------

def fmt_aud(v):
    if v is None or v == 0:
        return "—"
    av = abs(v)
    if av >= 1e9:
        return f"A${v/1e9:.2f}bn"
    if av >= 1e6:
        return f"A${v/1e6:.1f}m"
    if av >= 1e3:
        return f"A${v/1e3:.0f}k"
    return f"A${v:.0f}"


def esc(s):
    return html.escape(str(s if s is not None else ""))


# Currency symbols for the pre-conversion reference. INR is shown in crore (the unit CCS
# announcements use in India); other currencies in bn/m.
CUR_SYM = {"USD": "US$", "EUR": "€", "GBP": "£", "AUD": "A$", "CAD": "C$", "NOK": "kr",
           "JPY": "¥", "CNY": "RMB", "SGD": "S$", "BRL": "R$", "INR": "₹", "AED": "AED",
           "SAR": "SAR", "DKK": "kr"}
POSITIVE_STATUS = {"announced", "allocated", "committed", "spent"}


def fmt_native(amount, cur):
    """Format a money figure in its original currency (true pre-conversion reference)."""
    sym = CUR_SYM.get(cur, (cur + " ") if cur else "")
    if cur == "INR":
        return f"₹{amount/1e7:,.0f} cr"      # crore = 1e7; ₹200bn → ₹20,000 cr
    if amount >= 1e9:
        return f"{sym}{amount/1e9:.2f}bn"
    if amount >= 1e6:
        return f"{sym}{amount/1e6:.0f}m"
    return f"{sym}{amount:,.0f}"


def native_ref(records, fx, max_cur=3):
    """Original-currency reference for a group: face value (positive-status only) of each
    currency present, largest first, plus the reconciling A$ face total in parentheses."""
    by_cur = defaultdict(float)
    for r in records:
        if r.get("commitment_status") in POSITIVE_STATUS and r.get("amount") and r.get("currency"):
            by_cur[r["currency"]] += r["amount"]
    if not by_cur:
        return "—"
    ordered = sorted(by_cur.items(), key=lambda kv: -(kv[1] * fx.get(kv[0], 0)))
    parts = [fmt_native(a, c) for c, a in ordered[:max_cur]]
    if len(ordered) > max_cur:
        parts.append("…")
    face_aud = sum(a * fx.get(c, 0) for c, a in ordered)
    return " + ".join(parts) + f" ({fmt_aud(round(face_aud))} face)"


def hbar_chart(rows, unit="", max_val=None, height_each=26, width=520, label_w=180):
    """Horizontal bar chart. rows = [(label, value, tooltip)]. Returns SVG string."""
    if not rows:
        return '<p class="muted">No data.</p>'
    if max_val is None:
        max_val = max((v for _, v, *_ in rows), default=0) or 1
    bar_w = width - label_w - 90
    h = height_each * len(rows) + 8
    parts = [f'<svg viewBox="0 0 {width} {h}" width="100%" role="img" class="chart">']
    for i, row in enumerate(rows):
        label, val = row[0], row[1]
        tip = row[2] if len(row) > 2 else f"{label}: {val}"
        y = i * height_each + 4
        w = int((val / max_val) * bar_w) if max_val else 0
        color = PALETTE[i % len(PALETTE)]
        parts.append(f'<title>{esc(tip)}</title>')
        parts.append(
            f'<text x="{label_w-8}" y="{y+height_each/2+4}" text-anchor="end" '
            f'class="bl">{esc(label)}</text>')
        parts.append(
            f'<rect x="{label_w}" y="{y+3}" width="{max(w,1)}" height="{height_each-10}" '
            f'rx="3" fill="{color}"><title>{esc(tip)}</title></rect>')
        vlabel = fmt_aud(val) if unit == "aud" else f"{val:g}{unit}"
        parts.append(
            f'<text x="{label_w+max(w,1)+6}" y="{y+height_each/2+4}" class="vl">{esc(vlabel)}</text>')
    parts.append("</svg>")
    return "".join(parts)


def sparkline_multi(series, width=760, height=180, unit=""):
    """series = [(name, [(x_label, value), ...])]. Line chart over shared ordered x."""
    if not series:
        return '<p class="muted">No data.</p>'
    xs = [x for x, _ in series[0][1]]
    n = len(xs)
    if n == 0:
        return '<p class="muted">No data.</p>'
    all_vals = [v for _, pts in series for _, v in pts]
    vmax = max(all_vals + [1])
    pad_l, pad_b, pad_t, pad_r = 44, 34, 12, 12
    plot_w = width - pad_l - pad_r
    plot_h = height - pad_b - pad_t

    def px(i):
        return pad_l + (plot_w * (i / (n - 1)) if n > 1 else plot_w / 2)

    def py(v):
        return pad_t + plot_h - (plot_h * (v / vmax) if vmax else 0)

    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" class="chart">']
    # y gridlines
    for g in range(0, 5):
        gv = vmax * g / 4
        gy = py(gv)
        parts.append(f'<line x1="{pad_l}" y1="{gy:.0f}" x2="{width-pad_r}" y2="{gy:.0f}" class="grid"/>')
        lab = fmt_aud(gv) if unit == "aud" else f"{gv:g}"
        parts.append(f'<text x="{pad_l-6}" y="{gy+3:.0f}" text-anchor="end" class="ax">{esc(lab)}</text>')
    # x labels (thin them out)
    step = max(1, n // 8)
    for i, xl in enumerate(xs):
        if i % step == 0 or i == n - 1:
            parts.append(f'<text x="{px(i):.0f}" y="{height-pad_b+16}" text-anchor="middle" class="ax">{esc(xl)}</text>')
    # lines
    for si, (name, pts) in enumerate(series):
        color = PALETTE[si % len(PALETTE)]
        d = " ".join(f"{'M' if i==0 else 'L'}{px(i):.1f},{py(v):.1f}" for i, (_, v) in enumerate(pts))
        parts.append(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="2.2"/>')
        for i, (_, v) in enumerate(pts):
            parts.append(f'<circle cx="{px(i):.1f}" cy="{py(v):.1f}" r="2.6" fill="{color}"><title>{esc(name)} {esc(xs[i])}: {esc(fmt_aud(v) if unit=="aud" else v)}</title></circle>')
    parts.append("</svg>")
    # legend
    leg = " ".join(
        f'<span class="lg"><span class="sw" style="background:{PALETTE[si%len(PALETTE)]}"></span>{esc(name)}</span>'
        for si, (name, _) in enumerate(series))
    return "".join(parts) + f'<div class="legend">{leg}</div>'


def _displace_markers(markers, min_gap=11.0):
    """Push overlapping map markers apart so each stays individually hoverable.

    At world scale several real sites land within a few pixels of each other —
    Qatar's Ras Laffan against Bahrain, Sleipner against Northern Lights,
    Boundary Dam against Weyburn. Left alone they cover each other and the top
    one wins every mouse event.

    Markers closer than min_gap are grouped (single-linkage) and fanned evenly
    around their shared centre; each keeps a leader line back to its true
    position, which is the standard cartographic displacement convention — the
    marker moves, the stated location does not. Markers with no neighbour are
    left exactly where they belong.
    """
    n = len(markers)
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i in range(n):
        for j in range(i + 1, n):
            if math.hypot(markers[i]["x"] - markers[j]["x"],
                          markers[i]["y"] - markers[j]["y"]) < min_gap:
                union(i, j)

    clusters = defaultdict(list)
    for i in range(n):
        clusters[find(i)].append(i)

    for members in clusters.values():
        if len(members) < 2:
            continue
        cx = sum(markers[i]["x"] for i in members) / len(members)
        cy = sum(markers[i]["y"] for i in members) / len(members)
        # Radius that guarantees min_gap between neighbours on the ring.
        k = len(members)
        radius = max(min_gap * 0.75, (min_gap / 2) / math.sin(math.pi / k))
        # Order by true bearing so the fan keeps roughly the real relative layout.
        members.sort(key=lambda i: math.atan2(markers[i]["y"] - cy, markers[i]["x"] - cx))
        for slot, i in enumerate(members):
            angle = (2 * math.pi * slot / k) - math.pi / 2
            markers[i]["dx"] = cx + radius * math.cos(angle)
            markers[i]["dy"] = cy + radius * math.sin(angle)
            markers[i]["moved"] = True


# Everything in the published file is public, so the map data is copied field by
# field. A new column in a curated file never reaches a reader unless it is added here.
PUBLIC_COUNTRY = {
    "news": ("developments", "public_aud", "mixed_aud", "private_aud", "capex_aud"),
    "gccsi": ("operating", "construction", "capacity_mtpa", "policy_status"),
    "iea": ("planned",),
    "price": ("measure", "value", "source", "note"),
    "storage": ("dedicated", "associated", "eor"),
    "funding": ("dedicated_aud", "whole_aud", "stage"),
    "register": ("projects", "cumulative_mt", "names"),
}
PUBLIC_PRICE = ("measure", "value", "type", "jurisdiction", "applies_to", "storage", "source", "note")
PUBLIC_PROGRAMME = ("name", "size", "group", "part_of", "note", "decisions")


def public_country(d):
    """The fields the map needs for one country, and nothing else."""
    out = {"name": d["name"], "region": d["region"]}
    for part, fields in PUBLIC_COUNTRY.items():
        out[part] = {k: d[part][k] for k in fields if d[part].get(k) is not None}
    if d.get("prices"):
        out["prices"] = [{k: p[k] for k in PUBLIC_PRICE if p.get(k)} for p in d["prices"]]
    if d["funding"].get("programmes"):
        out["funding"]["programmes"] = [{k: p[k] for k in PUBLIC_PROGRAMME if p.get(k)} for p in d["funding"]["programmes"]]
    return out


def country_contour_map(map_data):
    """Real-geography world map: vendored Natural Earth country outlines
    (scripts/_worldmap.py, Robinson projection) with per-country shading driven
    client-side by the pill controls, plus a pin for every named CO2 storage
    project placed at its real coordinates.

    Returns (svg, payload) where payload is the JSON blob of per-country data
    the pill JS reads. Keeping the data in one JSON island rather than smeared
    across dozens of data-* attributes keeps the SVG readable and lets the
    hover card show rich per-country detail (named projects, both tonnage
    bases, policy status) that attributes could not carry cleanly.

    Countries with no CCS data still render, in a muted "no data" fill — a
    world map that silently omits most of the world would misrepresent how
    concentrated CCS activity actually is."""
    by_iso = {d["iso2"]: d for d in map_data.values()}
    parts = [f'<svg viewBox="0 0 {W.VIEWBOX_W} {W.VIEWBOX_H}" width="100%" '
             f'role="img" aria-label="World map of CCS activity by country" '
             f'class="chart worldmap" id="ccs-map">']
    # Patterns, not just colours, separate "no published figure" from "not applicable".
    parts.append('<defs>'
                 '<pattern id="map-na" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
                 '<rect width="5" height="5" fill="#fff"/><rect width="1.6" height="5" fill="#97989A"/></pattern>'
                 '<pattern id="map-inapplicable" width="5" height="5" patternUnits="userSpaceOnUse">'
                 '<rect width="5" height="5" fill="#F2F2F2"/><circle cx="2.5" cy="2.5" r="1" fill="#44546A"/></pattern>'
                 '<pattern id="map-nodata" width="8" height="8" patternUnits="userSpaceOnUse">'
                 '<rect width="8" height="8" fill="#F2F2F2"/></pattern>'
                 '</defs>')
    parts.append(f'<rect x="0" y="0" width="{W.VIEWBOX_W}" height="{W.VIEWBOX_H}" class="ocean"/>')

    # Country shapes. Tracked countries carry data-country so the JS can find them.
    parts.append('<g class="countries">')
    for iso, d in sorted(W.COUNTRY_PATH.items()):
        rec = by_iso.get(iso)
        if rec:
            parts.append(f'<path d="{d}" class="cshape has-data" data-country="{esc(rec["name"])}">'
                         f'<title>{esc(rec["name"])}</title></path>')
        else:
            parts.append(f'<path d="{d}" class="cshape no-data"/>')
    parts.append('</g>')

    # Markers: one per storage project, plus a ring for any microstate that is
    # too small to see. Collected before drawing because several of them overlap
    # at world scale (Qatar's project sits on top of Qatar and Bahrain; Sleipner
    # nearly on Northern Lights) and have to be pushed apart to stay clickable.
    markers = []
    seen_pins = set()
    for rec in sorted(map_data.values(), key=lambda r: r["name"]):
        for pr in rec["storage"].get("projects", []):
            if pr.get("lat") is None or pr.get("lon") is None:
                continue
            # A cross-border project is one physical site: draw it once.
            if pr["name"] in seen_pins:
                continue
            seen_pins.add(pr["name"])
            x, y = W.project_lonlat(pr["lon"], pr["lat"])
            tip = f'{pr["name"].replace(" -> ", " to ")}: {STORAGE_CLASS_LABEL.get(pr["class"], pr["class"])}'
            if pr.get("place"):
                tip += f' ({pr["place"]})'
            tip += '. Indicative location'
            markers.append({"x": x, "y": y, "kind": "pin", "cls": pr["class"],
                            "country": rec["name"], "project": pr["name"], "tip": tip})

    pinned_countries = {m["country"] for m in markers}
    for iso, rec in sorted(by_iso.items()):
        pt = W.LABEL_POINT.get(iso)
        # Skip the ring where the country already carries project pins — the pins
        # make it visible, and a ring underneath them just adds a collision.
        if not pt or iso not in MICRO_ISO or rec["name"] in pinned_countries:
            continue
        markers.append({"x": pt[0], "y": pt[1], "kind": "dot", "cls": None,
                        "country": rec["name"], "project": None,
                        "tip": f'{rec["name"]}: too small to shade at this scale'})

    _displace_markers(markers)

    # Leader lines first so they sit under the markers they point to.
    parts.append('<g class="leaders">')
    for m in markers:
        if m.get("moved"):
            parts.append(f'<line x1="{m["x"]:.1f}" y1="{m["y"]:.1f}" '
                         f'x2="{m["dx"]:.1f}" y2="{m["dy"]:.1f}" class="leader"/>')
            parts.append(f'<circle cx="{m["x"]:.1f}" cy="{m["y"]:.1f}" r="0.9" class="truept"/>')
    parts.append('</g>')

    parts.append('<g class="pins">')
    for m in markers:
        cx, cy = (m["dx"], m["dy"]) if m.get("moved") else (m["x"], m["y"])
        attrs = f'data-country="{esc(m["country"])}"'
        if m["project"]:
            attrs += f' data-project="{esc(m["project"])}"'
        cls = f'pin pin-{esc(m["cls"])}' if m["kind"] == "pin" else "microdot"
        # An invisible, larger hit target so tightly-spaced markers stay easy to
        # click; the visible circle stays small so the map does not get muddy.
        parts.append(f'<g class="marker" {attrs}><title>{esc(m["tip"])}</title>'
                     f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="7" class="hit"/>'
                     f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3.4" class="{cls}"/></g>')
    parts.append('</g>')
    parts.append('</svg>')

    payload = json.dumps(
        {"countries": {d["name"]: public_country(d) for d in map_data.values()}},
        ensure_ascii=True, separators=(",", ":"),
    ).replace("<", "\\u003c")
    return "".join(parts), payload


# ---------------------------------------------------------------------------
# World map — per-country aggregation across the three source layers.
# Each function draws from exactly ONE source; build_country_map_data() merges
# them keyed by country name but never blends their values into one number
# (see storage-baseline.json's signed-off "two labelled series, never blended"
# convention, which the storage-class layer below extends to the map).
# ---------------------------------------------------------------------------

def map_news_activity(country_cnt, country_val, country_recs):
    """CO2CRC-news-tracking layer, per country.

    NOTE ON WORDING: these are *news developments* — announcements, milestones,
    funding decisions reported in the press — NOT projects and NOT facilities.

    Money uses the same classification as the funding table and is counted only
    under a record's single reviewed location, so the country amounts add up to
    the table less the items for several countries, the EU or no one place."""
    kinds = {"ccs_public_funding_event": "public_aud", "mixed_public_funding": "mixed_aud",
             "private_investment": "private_aud", "project_capex": "capex_aud"}
    out = {}
    for c, recs in country_recs.items():
        money = dict.fromkeys(kinds.values())  # stays None when no amount was recorded: not the same as zero
        for r in recs:
            key = kinds.get(_funding.funding_category(r))
            amt = r.get("amount_aud")
            if key and amt is not None and r.get("_place", c) == c:
                money[key] = (money[key] or 0) + amt
        out[c] = {"developments": country_cnt.get(c, 0), **money}
    return out


def map_funding_programmes(fprog, fx):
    """Government funding programmes, per country, with limits and decisions kept apart.

    `dedicated_aud` and `whole_aud` use the same rows and rules as the worldwide
    figures in section 5. `stage` is the most advanced decision documented for the
    country; amounts at different stages are listed and never added."""
    if not fprog:
        return {}
    stages, out = list(_funding.DECISION_STAGE), {}
    rows = _funding.reconcile(fprog["programmes"], fx)["rows"]
    decisions = defaultdict(list)
    for d in fprog.get("decisions") or []:
        decisions[d["programme_id"]].append(d)
    for p in rows:
        e = out.setdefault(p["country"], {"dedicated_aud": None, "whole_aud": None, "stage": None, "programmes": []})
        key = {"dedicated": "dedicated_aud", "whole-programme": "whole_aud"}.get(p["limit_group"])
        if key and p["added_aud"] is not None:
            e[key] = (e[key] or 0) + p["added_aud"]
        listed = []
        for d in decisions[p["programme_id"]]:
            if e["stage"] is None or stages.index(d["stage"]) > stages.index(e["stage"]):
                e["stage"] = d["stage"]
            listed.append([d["description"], _funding.DECISION_STAGE[d["stage"]],
                           editorial.amount_text(d.get("amount"), d.get("currency"), d.get("qualifier"), fx) or "Amount not published"])
        e["programmes"].append({
            "name": p["programme"], "size": editorial.amount_text(p.get("amount"), p.get("currency"), p.get("qualifier"), fx) or "No overall limit",
            "group": p["limit_label"], "part_of": p["parent_name"], "note": p.get("public_note"), "decisions": listed})
    return out


def map_storage_sites(rows, sites):
    """Storage types per country in the current London Register, with a position for the
    entries CO2CRC has located. An entry without a position still counts for its country."""
    places = {r["register_project"]: r for r in sites or []}
    out = defaultdict(lambda: {"dedicated": 0, "associated": 0, "eor": 0, "projects": []})
    for r in rows or []:
        e, at = out[r["country"]], places.get(r["project_name"], {})
        e[r["storage_class"]] += 1
        e["projects"].append({"name": editorial.display_name(r["project_name"]), "class": r["storage_class"], "place": at.get("place"),
                              "lat": float(at["lat"]) if at else None, "lon": float(at["lon"]) if at else None})
    return dict(out)


def map_london_register(rows):
    """Cumulative storage per country in the current London Register.

    Uses the register's own country column, so it needs no name matching and no
    coordinates. It replaces the older named-site file for national totals; that
    file now supplies only the indicative site markers."""
    out = defaultdict(lambda: {"projects": 0, "cumulative_mt": None, "names": []})
    for r in rows or []:
        e = out[r["country"]]
        e["projects"] += 1
        value = editorial.as_number(r.get("cumulative_stored_mt"))
        if value is not None:
            e["cumulative_mt"] = (e["cumulative_mt"] or 0) + value
        e["names"].append([editorial.display_name(r["project_name"]), value])
    for e in out.values():
        e["names"].sort(key=lambda n: -(n[1] or 0))
    return dict(out)


LONDON_DIR = os.path.join(ROOT, "dashboard", "data", "baselines", "london-register")


def load_london_register():
    path = os.path.join(LONDON_DIR, "projects.csv")
    return editorial.read_csv(editorial.Path(path)) if os.path.exists(path) else []


def london_vintage():
    """Edition and years covered, read from the register's metadata and never typed in."""
    path = os.path.join(LONDON_DIR, "metadata.json")
    if not os.path.exists(path):
        return {"edition": "", "start": "", "end": ""}
    with open(path, encoding="utf-8") as fh:
        meta = json.load(fh)
    return {"edition": meta["edition"], "start": meta["summary"]["year_start"], "end": meta["summary"]["year_end"],
            "partial": (meta["summary"]["incomplete_year"] or {}).get("year")}


def map_gccsi_country(ref_countries, baseline=None):
    """GCCSI Global-Status-of-CCS layer, per country: facility counts by
    lifecycle stage, stated capture capacity, national carbon-management-
    strategy status, and headline carbon price / incentive.

    Operating, construction and operating capacity come from `baseline`, the
    latest report, whose facility lists are complete: a country it does not list
    has none. Policy status comes from the newest report that publishes it.
    Projects in development and carbon prices come from newer sources
    (`map_iea_planned`, `load_carbon_prices`), not from the older table.

    Returns {} if the country-level extraction file is absent, so those map
    layers simply render as "no data" rather than breaking the build."""
    if not ref_countries and not baseline:
        return {}
    out = {}
    for row in (ref_countries or {}).get("countries", []):
        out[row["country"]] = {
            "operating": row.get("operating"),
            "construction": row.get("construction"),
            "capacity_mtpa": row.get("capacity_mtpa"),
            "capacity_note": row.get("capacity_note"),
            "policy_status": row.get("policy_status"),
            "policy_note": row.get("policy_note"),
            "note": row.get("note"),
        }
    if baseline:
        for entry in out.values():
            entry.update(operating=0, construction=0, capacity_mtpa=None)
        for stage in ("operating", "construction"):
            for facility in baseline[stage]:
                entry = out.setdefault(facility["country"], {"operating": 0, "construction": 0,
                                                              "capacity_mtpa": None})
                entry[stage] += 1
                # Transport and storage sites have no capture capacity: blank, not zero.
                if stage == "operating" and facility["capture_capacity_mtpa"]:
                    entry["capacity_mtpa"] = round((entry["capacity_mtpa"] or 0)
                                                   + float(facility["capture_capacity_mtpa"]), 3)
    return out


def gccsi_editions(ref_countries, baseline):
    """Which report edition each part of the GCCSI map layer comes from."""
    rows = (ref_countries or {}).get("countries", [])

    def newest(field):
        return max((str(r[field]) for r in rows if r.get(field)), default="")

    table = newest("edition")
    return {"facilities": baseline["edition"] if baseline else table,
            "policy": newest("policy_edition")}


# The IEA workbook's own spellings.
IEA_COUNTRY = {"People's Republic of China": "China", "Lybia": "Libya", "Chinese Taipei": "Taiwan", "Unknown": ""}


def map_iea_planned(rows):
    """Planned capture entries per country in the current IEA database."""
    out = defaultdict(lambda: {"planned": 0})
    for r in rows or []:
        if r["source_status"] == "Planned" and r["capacity_basis"] == "capture_capacity":
            names = [IEA_COUNTRY.get(r["country"], r["country"])]
            for country in names[0].split("-") if names[0] == "Japan-Malaysia" else names:
                if country:
                    out[country]["planned"] += 1
    return dict(out)


def load_iea():
    folder = os.path.join(DATA_DIR, "baselines", "iea")
    with open(os.path.join(folder, "metadata.json"), encoding="utf-8") as fh:
        return editorial.read_csv(editorial.Path(os.path.join(folder, "projects.csv"))), json.load(fh)


def load_carbon_prices(upto):
    """Every reviewed carbon price and per-tonne credit that applies in a country, each from a dated source.

    One country can have several. They are listed and never averaged or added. A scheme shared by several
    countries appears in each of them under its own jurisdiction.
    """
    out = {}
    rows = [r for r in _curation.read_rows("carbon-prices.csv") if r["as_of"] <= upto and r["reviewed"] <= upto]
    for r in rows:
        price = {"measure": r["measure"], "value": r["value"], "note": r["public_note"], "type": r["instrument_type"], "jurisdiction": r["jurisdiction"],
                 "applies_to": r["applies_to"], "storage": r["storage_treatment"],
                 "source": ", ".join(x for x in (r["source_name"], editorial.source_date(r["source_date"]) if r["source_date"] else "") if x)}
        for country in r["applies_in"].split("|"):
            # The map outlines leave out the smallest countries, such as Malta. The scheme's own scope names them.
            if country not in COUNTRY_ISO:
                continue
            # A national instrument comes before one that is shared.
            out.setdefault(country, []).append((r["country"] != country, price))
    return {country: [p for _, p in sorted(found, key=lambda x: x[0])] for country, found in out.items()}


def build_country_map_data(country_cnt, country_val, country_recs, london_rows,
                            ref_countries, sites, fprog=None, fx=None,
                            gccsi_baseline=None, iea_rows=None, prices=None):
    """Merge the three source layers into one per-country record, keyed by
    country name and resolved to an ISO code for map rendering.

    The layers stay namespaced ("news" / "gccsi" / "storage") rather than being
    flattened, so no figure can be read without knowing which organisation
    produced it — the same discipline the storage-baseline reconciliation
    already applies to tonnage.

    A country present in only one layer still gets a map entry. A country is
    dropped only if it has no ISO code, and that is logged, never silent.
    Returns (merged, eu_aggregate, region_totals)."""
    news = map_news_activity(country_cnt, country_val, country_recs)
    storage = map_storage_sites(london_rows, sites)
    planned, prices = map_iea_planned(iea_rows), prices or {}
    gccsi = map_gccsi_country(ref_countries, gccsi_baseline)
    funding = map_funding_programmes(fprog, fx or {})
    register = map_london_register(london_rows)
    eu_aggregate = news.get("European Union")

    all_countries = (set(news) | set(storage) | set(gccsi) | set(funding) | set(register) | set(planned) | set(prices)) - NON_COUNTRY_TOKENS
    unmapped = sorted(c for c in all_countries if c not in COUNTRY_ISO)
    if unmapped:
        print(f"  ! countries missing from _countries.COUNTRY_ISO (skipped from map): {unmapped}",
              file=sys.stderr)

    merged = {}
    for c in sorted(all_countries):
        if c not in COUNTRY_ISO:
            continue
        merged[c] = {
            "name": c,
            "iso2": COUNTRY_ISO[c],
            "region": CONTINENT_GROUPS.get(c, "Other"),
            "news": news.get(c, {}),
            "gccsi": gccsi.get(c, {}),
            "storage": storage.get(c, {}),
            "funding": funding.get(c, {}),
            "register": register.get(c, {}),
            "iea": planned.get(c, {}),
            "price": (prices.get(c) or [{}])[0],
            "prices": prices.get(c, []),
        }

    # Continent roll-up — "how much is happening per region", the question the
    # per-country view can't answer at a glance.
    #
    region_totals = {}
    for grp in GROUP_ORDER:
        members = [d for d in merged.values() if d["region"] == grp]
        region_totals[grp] = {
            "countries": len(members),
            "developments": sum(d["news"].get("developments", 0) for d in members),
            "storage_projects": sum(d["register"].get("projects", 0) for d in members),
            "measured_mt": known_sum(d["register"].get("cumulative_mt") for d in members),
            "operating": sum(d["gccsi"].get("operating") or 0 for d in members),
        }
    return merged, eu_aggregate, region_totals


# ---------------------------------------------------------------------------
# Aggregations + view rendering
# ---------------------------------------------------------------------------

def known_sum(values, places=2):
    """The total of the figures that exist, or None when there is none. A missing figure never becomes a zero."""
    known = [v for v in values if v is not None]
    return round(sum(known), places) if known else None


def iso_week(d):
    y, w, _ = datetime.strptime(d, "%Y-%m-%d").isocalendar()
    return f"{y}-W{w:02d}"


def render(fresh, radar, stats, fx, fx_asof, build_dt, ref=None, sref=None,
           ref_countries=None, sites=None, fprog=None, gccsi_baseline=None,
           london_rows=None, iea=None, prices=None):
    editions = gccsi_editions(ref_countries, gccsi_baseline)
    dates = sorted({r["briefing_date"] for r in fresh})
    span = f"{dates[0]} → {dates[-1]}" if dates else "no data"

    # --- Headline KPIs ---
    total_committed = sum(committed_aud(r) for r in fresh)
    # Face value = positive commitments only (announced→spent). Excludes `na` (context/
    # market-aggregate/cost-saving figures) and `cancelled` so non-commitments never inflate it.
    POSITIVE = {"announced", "allocated", "committed", "spent"}
    total_announced_face = sum(funding_flow(r) for r in fresh
                               if r.get("commitment_status") in POSITIVE)
    cancelled_val = sum(r.get("amount_aud") or 0 for r in fresh
                        if r.get("commitment_status") == "cancelled")
    n_items = len(fresh)
    high_rel = [r for r in fresh if r.get("co2crc_relevance") == "high"]
    firm_cap = sum(capacity(r) for r in fresh if r.get("commitment_status") in FIRM_STATUS)
    pipeline_cap = sum(capacity(r) for r in fresh if r.get("commitment_status") in PIPELINE_STATUS)

    # --- View 1: geography ---
    region_val = Counter()
    region_cnt = Counter()
    region_recs = defaultdict(list)
    for r in fresh:
        reg = r.get("region") or "Global"
        region_val[reg] += committed_aud(r)
        region_cnt[reg] += 1
        region_recs[reg].append(r)
    geo_rows = [(reg, region_val[reg], f"{reg}: {fmt_aud(region_val[reg])} across {region_cnt[reg]} developments")
                for reg in REGION_ORDER if region_cnt[reg]]
    geo_rows.sort(key=lambda x: -x[1])
    geo_cnt_rows = sorted([(reg, region_cnt[reg]) for reg in region_cnt], key=lambda x: -x[1])
    # Region table with the original-currency reference (before A$ conversion).
    region_tbl = [(reg, region_val[reg], native_ref(region_recs[reg], fx))
                  for reg, _, _ in geo_rows]

    country_val = Counter()
    country_cnt = Counter()
    country_recs = defaultdict(list)
    for r in fresh:
        for c in places(r):
            country_val[c] += committed_aud(r)
            country_cnt[c] += 1
            country_recs[c].append(r)
    top_countries = [c for c, _ in country_val.most_common() if country_val[c] > 0][:10]
    country_tbl = [(c, country_val[c], native_ref(country_recs[c], fx)) for c in top_countries]

    # World map data (all 3 layers, merged but never blended — see the map_* docstrings above).
    map_data, eu_aggregate, region_totals = build_country_map_data(
        country_cnt, country_val, country_recs, london_rows, ref_countries, sites, fprog, fx,
        gccsi_baseline, iea[0] if iea else None, prices)

    # --- View 2: where the money goes ---
    instr_val = Counter()
    instr_cnt = Counter()
    for r in fresh:
        it = r.get("instrument_type") or "other"
        instr_val[it] += committed_aud(r)
        instr_cnt[it] += 1
    instr_rows = sorted(
        [(it, instr_val[it], f"{it}: {fmt_aud(instr_val[it])} · {instr_cnt[it]} developments")
         for it in instr_cnt], key=lambda x: -x[1])
    instr_cnt_rows = sorted([(it, instr_cnt[it]) for it in instr_cnt], key=lambda x: -x[1])

    vc_cnt = Counter()
    for r in fresh:
        for v in (r.get("value_chain") or []):
            if v not in ("not-applicable",):
                vc_cnt[v] += 1
    vc_rows = sorted([(v, c) for v, c in vc_cnt.items()], key=lambda x: -x[1])

    # --- View 3: actors ---
    org_cnt = Counter()
    org_type_of = {}
    for r in fresh:
        for i, o in enumerate(r.get("organisations") or []):
            org_cnt[o] += 1
            ots = r.get("org_types") or []
            if i < len(ots) and o not in org_type_of:
                org_type_of[o] = ots[i]
    top_orgs = org_cnt.most_common(12)
    org_rows = [(o, c, f"{o} ({org_type_of.get(o,'?')}): {c} mentions") for o, c in top_orgs]

    # O&G major posture: advancing vs retreating
    og_advancing, og_retreating = [], []
    for r in fresh:
        ots = r.get("org_types") or []
        if "OG-major" in ots or "NOC" in ots:
            if r.get("commitment_status") == "cancelled" or r.get("instrument_type") == "project-cancellation":
                og_retreating.append(r)
            elif r.get("instrument_type") not in ("litigation", "other"):
                og_advancing.append(r)

    # --- View 4: deployment-mandate tracker ---
    mandates = [r for r in fresh if r.get("target_year")]
    mandates.sort(key=lambda r: (r.get("target_year") or 9999))

    # --- View 5: Australia benchmark ---
    peer_val = Counter()
    peer_cnt = Counter()
    peer_recs = defaultdict(list)
    for r in fresh:
        for c in (r.get("countries") or []):
            if c in PEER_COUNTRIES:
                peer_val[c] += committed_aud(r)
                peer_cnt[c] += 1
                peer_recs[c].append(r)
    peer_rows = [(c, peer_cnt[c], f"{c}: {peer_cnt[c]} developments · {fmt_aud(peer_val[c])}")
                 for c in PEER_COUNTRIES if peer_cnt[c]]
    peer_rows.sort(key=lambda x: -x[1])
    peer_tbl = [(c, peer_val[c], peer_cnt[c], native_ref(peer_recs[c], fx))
                for c in sorted(PEER_COUNTRIES, key=lambda c: -peer_val[c]) if peer_cnt[c]]
    au_items = [r for r in fresh if "Australia" in (r.get("countries") or [])]
    apac_watch = [r for r in fresh if r.get("region") in ("APAC", "China", "India")
                  and "Australia" not in (r.get("countries") or [])]

    # --- View 6: momentum & sentiment ---
    media = [r for r in fresh if r.get("section") == "media" or r.get("sentiment")]
    sent_cnt = Counter(r.get("sentiment") for r in media if r.get("sentiment"))

    # weekly item-count momentum. Periodic reports (e.g. a GCCSI quarterly update)
    # land as one batch under a single ingestion-date stamp, not real day-by-day
    # news — including them would show a false newsflow spike in whatever week
    # they happened to be processed, not a real acceleration in CCS activity.
    trend_fresh = [r for r in fresh if not r.get("_periodic_report")]
    wk_cnt = Counter(iso_week(r["briefing_date"]) for r in trend_fresh)
    weeks = sorted(wk_cnt)
    momentum_series = [("Developments / week", [(w.split("-W")[1], wk_cnt[w]) for w in weeks])]

    # weekly committed A$ by top-3 regions — same periodic-report exclusion, and
    # for the same reason (a batch ingestion date is not a real weekly signal).
    top3 = [reg for reg, _ in Counter(
        {reg: region_val[reg] for reg in region_val}).most_common(3)]
    wk_reg = defaultdict(lambda: defaultdict(float))
    for r in trend_fresh:
        wk_reg[r.get("region") or "Global"][iso_week(r["briefing_date"])] += committed_aud(r)
    money_series = [(reg, [(w.split("-W")[1], wk_reg[reg].get(w, 0)) for w in weeks])
                    for reg in top3]

    # --- View 7: capacity committed (Mtpa) ---
    cap_reg = Counter()
    cap_vc = Counter()
    CAP_STATUS = FIRM_STATUS | PIPELINE_STATUS  # exclude `na` targets/market-aggregates & cancelled
    for r in fresh:
        cval = capacity(r)
        if cval <= 0 or r.get("commitment_status") not in CAP_STATUS:
            continue
        cap_reg[r.get("region") or "Global"] += cval
        segs = [v for v in (r.get("value_chain") or []) if v != "not-applicable"]
        for v in segs:
            cap_vc[v] += cval / len(segs)  # split evenly across an item's segments
    cap_reg_rows = sorted([(k, round(v, 2), f"{k}: {v:.1f} Mtpa") for k, v in cap_reg.items()],
                          key=lambda x: -x[1])
    cap_vc_rows = sorted([(k, round(v, 2)) for k, v in cap_vc.items()], key=lambda x: -x[1])

    # --- View 8: CO2CRC signal feed (segmented, high + medium relevance) ---
    feed_pool = sorted([r for r in fresh if r.get("co2crc_relevance") in ("high", "medium")],
                       key=lambda r: (r.get("co2crc_relevance") != "high", r["briefing_date"]),
                       reverse=False)
    feed_pool.sort(key=lambda r: r["briefing_date"], reverse=True)
    buckets = defaultdict(list)
    for r in feed_pool:
        buckets[signal_bucket(r)].append(r)

    # ============================ HTML ============================
    P = []
    A = P.append

    def kpi(label, value, sub="", src=None):
        # src = (href, short-label) → renders a "source table" link inside the card
        srch = (f'<div class="ksrc"><a href="{esc(src[0])}">{esc(src[1])} →</a></div>'
                if src else "")
        return (f'<div class="kpi"><div class="kv">{esc(value)}</div>'
                f'<div class="kl">{esc(label)}</div>'
                f'{f"<div class=kss>{esc(sub)}</div>" if sub else ""}{srch}</div>')

    # Every section states which organisation's data it rests on. Three sources
    # feed this dashboard and they measure genuinely different things, so a
    # reader who cannot tell them apart will draw wrong conclusions — the
    # provenance chip is therefore mandatory, not decorative.
    SRC_CHIP = {
        "co2crc": ("src-co2crc", "CO2CRC news tracking",
                   "Compiled by CO2CRC from daily monitoring of the CCS trade and financial press."),
        "gccsi": ("src-gccsi", "GCCSI Global Status of CCS",
                  "Global CCS Institute’s annual survey of commercial CCS facilities worldwide."),
        "imperial": ("src-imperial", "Imperial College London",
                     "The London Register of Subsurface CO₂ Storage — measured injection volumes."),
    }

    def sources_line(*keys):
        chips = []
        for k in keys:
            cls, label, tip = SRC_CHIP[k]
            chips.append(f'<span class="srcchip {cls}" title="{esc(tip)}">{esc(label)}</span>')
        return f'<div class="srcline"><span class="srclabel">Data source</span>{"".join(chips)}</div>'

    def section(title, subtitle="", anchor="", sources=()):
        idattr = f' id="{anchor}"' if anchor else ""
        A(f'<h2{idattr}>{esc(title)}</h2>')
        if sources:
            A(sources_line(*sources))
        if subtitle:
            A(f'<p class="sub">{esc(subtitle)}</p>')

    def item_list(recs, limit=12, show_why=False):
        if not recs:
            A('<p class="muted">No developments recorded in this window.</p>')
            return
        A('<ul class="items">')
        for r in recs[:limit]:
            money = fmt_aud(r.get("amount_aud")) if r.get("amount_aud") else ""
            st = r.get("commitment_status", "")
            badge = f'<span class="badge b-{esc(st)}">{esc(st)}</span>' if st and st != "na" else ""
            mbadge = f'<span class="badge b-money">{esc(money)}</span>' if money else ""
            url = r.get("url") or ""
            head = esc(r.get("headline", ""))
            head = f'<a href="{esc(url)}" target="_blank" rel="noopener">{head}</a>' if url else head
            why = (f'<div class="why">↳ {esc(r.get("co2crc_note"))}</div>'
                   if show_why and r.get("co2crc_note") else "")
            regc = " · ".join(filter(None, [r.get("region"), ", ".join(r.get("countries") or [])[:60] if r.get("countries") else ""]))
            A(f'<li><div class="ih">{head} {badge}{mbadge}</div>'
              f'<div class="im">{esc(r.get("briefing_date"))} · {esc(regc)} · '
              f'{esc(r.get("instrument_type"))} · {esc(r.get("source"))}</div>{why}</li>')
        A('</ul>')

    A(f'<title>{esc(editorial.PUBLICATION)} | {editorial.PUBLISHER}</title>')
    A(f'<meta name="description" content="{esc(editorial.SUBTITLE)}. Published weekly by CO2CRC from international project databases, government announcements, company disclosures and scientific research.">')
    A(f'<meta name="author" content="Dr Matthias Raab">')
    A(STYLE)
    A('<div class="wrap">')
    A('<header>')
    A('<div class="eyebrow">CO2CRC · CO2Tech — Strategic Intelligence</div>')
    A('<h1>Global CCS Dashboard by CO2CRC</h1>')
    A(f'<p class="meta">Corpus: <b>{len(dates)}</b> briefings · {esc(span)} · '
      f'{stats["fresh"]} tracked developments ({stats["dropped_dupes"]} duplicate reports merged) · '
      f'built {esc(build_dt)}</p>')
    A('<p class="disclaimer">Corpus figures are extracted from press-summary briefings (not audited '
      'financials); global storage baselines are drawn from two sources that measure different things — '
      'the GCCSI <i>Global Status of CCS</i> report (reported project capacity) and the Imperial College '
      '<i>London Register of Subsurface CO₂ Storage</i> (independently measured actual tonnes). '
      '<b>They are shown side by side but never added together or reconciled into one number</b> — see '
      '<a href="#v2c">View 2c</a> for why, and how much they diverge. '
      'Money normalised to A$ at official rates (as of '
      f'{esc(fx_asof)}); commitment status weights announced vs committed money. '
      'Every headline figure links to the table it comes from; every development links to its source. '
      'For board &amp; senior-stakeholder situational awareness.</p>')
    A('</header>')

    # KPI strip
    A('<div class="kpis">')
    if sref:
        _bw_steps = sref.get("bridge_waterfall", {}).get("steps", [])
        _dedicated_step = next((s for s in _bw_steps if s.get("basis") == "derived actual"), None)
        _eor_step = next((s for s in _bw_steps if "EOR projects" in (s.get("label") or "")), None)
        _idd = sref.get("series", {}).get("imperial_dedicated_derived", {})
        _dedicated_mt = _dedicated_step.get("mt") if _dedicated_step else _idd.get("cumulative_mt_approx", "—")
        _eor_mt = abs(_eor_step["mt"]) if _eor_step and isinstance(_eor_step.get("mt"), (int, float)) else "—"
        A(kpi("CO₂ stored to date — dedicated", f"{_dedicated_mt} Mt",
              "measured actual, delivery-factor-adjusted to ~Jun-2025", ("#v2c", "Reconciliation · View 2c")))
        A(kpi("CO₂ stored to date — via EOR", f"~{_eor_mt} Mt",
              "measured actual, ~2020 vintage — most recent reconciled figure", ("#v2c", "Reconciliation · View 2c")))
    prog_total = sum(d["funding"].get("dedicated_aud") or 0 for d in map_data.values())
    prog_awarded = sum(0 for d in map_data.values())
    prog_countries = sum(1 for d in map_data.values() if d["funding"].get("dedicated_aud"))
    A(kpi("Government funding committed", fmt_aud(prog_total),
          f"whole-of-life totals across {prog_countries} countries, not annual",
          ("#map", "Funding programmes · map")))
    A(kpi("Of that, awarded so far", fmt_aud(prog_awarded),
          "only five programmes publish a drawdown figure", ("#map", "Funding programmes · map")))
    A(kpi("New money reported (window)", fmt_aud(total_committed),
          "status-weighted; this news window only", ("#v1", "By region · View 1")))
    A(kpi("Face value (window)", fmt_aud(total_announced_face),
          "same window, undiscounted", ("#v-all", "All developments · View 10")))
    A(kpi("Money withdrawn", fmt_aud(cancelled_val),
          "cancelled projects and surrendered funding", ("#at-risk", "At-risk detail table")))
    A(kpi("Capture capacity — firm", f"{firm_cap:.1f} Mtpa",
          "million tonnes a year, already operating or committed", ("#v8", "Capacity · View 8")))
    A(kpi("Capture capacity — planned", f"{pipeline_cap:.1f} Mtpa",
          "announced or funded, not yet committed", ("#v8", "Capacity · View 8")))
    A(kpi("Tracked developments", str(n_items),
          "news events in this window, not a project count", ("#v-all", "All developments · View 10")))
    A(kpi("High relevance to CO2CRC", str(len(high_rel)),
          "flagged for strategic attention", ("#v9", "Signal feed · View 9")))
    A('</div>')

    # World map — hero section, before the numbered views. Deliberately broader
    # than View 1 (which is news-corpus geography only): the map layers CO2CRC's
    # own tracking together with the GCCSI and Imperial datasets, so the pills are
    # grouped by WHO produced each number rather than by what it measures.
    news_period = editorial.month_range(r["briefing_date"] for r in fresh)
    A(design.section(6, "map", "CCS activity around the world", "Where is CCS happening, and what is known about each country?",
                     "Choose an indicator and a country. The map, the ranking and the country profile all use the same data."))
    A('<div class="card mapcard">')

    def pills(heading, *buttons):
        return (f'<div class="pillgroup"><div class="pillgrouphd">{esc(heading)}</div><div class="pillbar">'
                + "".join(f'<button type="button" class="pill" aria-pressed="false" data-mode="{m}">{esc(t)}</button>'
                          for m, t in buttons) + '</div></div>')

    A('<div class="pillgroups">')
    A(pills(f'Global CCS Institute, {editions["facilities"]} report',
            ("operating", "Operating CCS facilities"), ("capacity", "Annual operating capture capacity"),
            ("policy", f'National CCS policy status ({editions["policy"]})')))
    A(pills(f'CO₂ storage, London Register {london_vintage()["edition"]}', ("register", "Recorded CO₂ storage by country"),
            ("storageclass", "Main storage type")))
    A(pills('Government funding programmes', ("limits", "Separate published limits for CCS"),
            ("eligible", "Limits that also cover other technologies"),
            ("decisions", "Selections, awards and contracts")))
    A(pills(f'CO2CRC monitoring, {news_period}',
            ("developments", "Source records"),
            ("publicnew", "Government announcements for CCS"),
            ("privatenew", "Private investment and loans"),
            ("projectcosts", "Estimated project costs")))
    A('</div>')
    A('<div class="maptools"><label class="mapselect measureselect">Indicator <select id="ccs-measure"></select></label>'
      '<label class="mapselect">Find a country<input type="search" id="ccs-country-search" list="ccs-country-names" autocomplete="off"></label>'
      '<datalist id="ccs-country-names"></datalist>'
      '<label class="mapselect">Country <select id="ccs-country-select">'
      '<option value="">Worldwide summary</option></select></label>'
      '<button type="button" class="btn" id="ccs-map-reset">Reset the map</button>'
      '<span class="source-note" id="ccs-map-message" role="status"></span></div>')
    A('<div class="viewbar" id="ccs-views" role="tablist" aria-label="Country explorer" hidden>'
      + "".join(f'<button type="button" class="viewbtn" role="tab" id="ccs-tab-{k}" data-view="{k}" aria-controls="ccs-view-{k}" aria-selected="{"true" if k == "map" else "false"}">{v}</button>'
                for k, v in (("map", "Map"), ("ranking", "Ranking"), ("profile", "Country profile"))) + '</div>')
    A('<p id="ccs-active" class="ccsactive" ></p><p id="ccs-answer" class="ccsanswer" aria-live="polite"></p>')
    A('<div id="ccs-view-map" role="tabpanel" aria-labelledby="ccs-tab-map"><div class="maplayout">')
    svg, payload = country_contour_map(map_data)
    # The legend and the source stay directly under the map, beside the country summary.
    A(f'<div class="mapwrap">{svg}<div class="maplegend"></div><p class="mapsource" aria-live="polite"></p></div>')
    placed = {pr["name"] for d in map_data.values() for pr in d["storage"].get("projects", []) if pr["lat"] is not None}
    # The published summary is written by reliability_dashboard from the current baselines.
    A('<aside class="countrycard" id="ccs-country-card" aria-live="polite"><!--WORLD-CARD--></aside>')
    A('</div></div>')
    A(f'<script type="application/json" id="ccs-map-data">{payload}</script>')
    A('<div id="ccs-view-ranking" role="tabpanel" aria-labelledby="ccs-tab-ranking" hidden><div id="ccs-ranking"></div>'
      '<details id="ccs-country-list"><summary>Every country in a table that can be sorted</summary>'
      '<div class="tablewrap" tabindex="0" role="region" aria-label="Countries and the selected measure"><table class="rtbl sortable"><caption></caption><thead><tr>'
      '<th scope="col" aria-sort="none"><button type="button" data-sort="name">Country</button></th>'
      '<th scope="col" class="num" aria-sort="none"><button type="button" data-sort="value">Value</button></th></tr></thead><tbody></tbody></table></div>'
      '<p><button type="button" class="export" id="ccs-list-export">Download this measure (CSV)</button></p></details></div>')
    A('<div id="ccs-view-profile" role="tabpanel" aria-labelledby="ccs-tab-profile" hidden><p class="profileback"><button type="button" class="btn" id="ccs-profile-back">Back to the map</button></p>'
      '<p id="ccs-profile-empty">Choose a country above to see its facilities, storage, funding, policy and recent developments.</p><div id="ccs-profile"></div></div>')
    A(f'<details id="country-profiles"><summary>Profiles of {len(map_data)} countries</summary><!--PROFILES--></details>')
    A('<noscript><p class="covernote">The interactive map needs scripts. The country profiles above, the tables in sections 3 to 5 and the regional table below contain the figures.</p></noscript>')
    A('</div>')
    if UNREVIEWED:
        A(f'<p class="fnote warnnote">{len(UNREVIEWED)} recently recorded financial '
          f'{editorial.plural(len(UNREVIEWED), "amount has", "amounts have")} not yet been reviewed. The government '
          'funding and private investment indicators on this map may therefore be overstated.</p>')
    A('<details class="mapnotes"><summary>How to read this map</summary>'
      '<p>A source record that covers several countries may appear under each of them. The regional totals below count each source record once.</p>'
      '<p>Shading compares the countries in the selected dataset with each other. The legend below the map explains every colour and pattern for the '
      'selected measure. A recorded zero, an amount that has not been published, a country outside the dataset and a measure that does not apply are drawn differently.</p>'
      '<p>Funding limits cover the full life of each programme and are not annual budgets. Limits for CCS alone and limits that also cover other technologies are separate measures. '
      'They use the same amounts and exchange rates as the funding section. Funding announcements cover only amounts reported during the stated period, so the same support can appear '
      'in both. They should not be added. Payments are not mapped, because almost no government publishes them.</p>'
      f'<p><b>Site markers.</b> The dots mark {len(placed)} of the {len(london_rows or [])} entries in the current London Register, those whose '
      'position CO2CRC has recorded. Positions are indicative. The dots do not cover every storage site or CCS facility.</p>'
      '<p>Country amounts can add up to less than the worldwide figures. European Union-wide funding, and announcements that cover several countries or no single place, are not shown on the map.</p>'
      '<p>European Union-wide measures are not assigned to individual member states. They appear in the regional table below.</p>'
      '</details>')

    # Key terms — placed immediately after the map, which is where a reader first
    # meets "Mtpa", "dedicated storage" and the commitment stages.
    A('<h2 id="terms">Key terms used on this dashboard</h2>')
    A('<p class="sub">CCS reporting mixes several vocabularies that look interchangeable but are not. '
      'These are the distinctions that most often cause figures to be misread.</p>')
    A('<div class="card"><dl class="glossary">')
    TERMS = [
        ("CCS / CCUS",
         "Carbon capture and storage: separating CO\u2082 at an industrial site and injecting it into deep rock "
         "for permanent containment. The U in CCUS adds <i>utilisation</i> — using the CO\u2082 for something "
         "before or instead of storing it."),
        ("Tracked development",
         "One CCS news event picked up by CO2CRC's daily monitoring — a funding announcement, a permit, a "
         "final investment decision, a cancellation. <b>It is not a project.</b> A single project generates "
         "many developments over its life, and some developments concern no project at all."),
        ("Facility vs project",
         "GCCSI counts <i>facilities</i> — physical installations that capture or store CO\u2082. The storage "
         "register counts <i>storage projects</i>, a narrower set. The two totals differ legitimately and "
         "should never be added together."),
        ("Mtpa",
         "Millions of tonnes per year — the standard unit for how much CO\u2082 a plant can capture or a site "
         "can take annually. <span class=\'eg\'>For scale: 1 Mtpa is roughly the annual emissions of a "
         "small coal power unit.</span>"),
        ("Capture capacity vs CO\u2082 stored",
         "Capacity is the nameplate design rate — what a facility <i>could</i> handle. Stored is what actually "
         "went underground. Measured storage has consistently run 19–30% below reported capacity, so the two "
         "must never be used interchangeably."),
        ("Funding — what it means here",
         "Unless a figure is explicitly labelled private, <b>funding on this dashboard means public money</b>: "
         "a government, region, agency or public bank committing funds. Company capital, venture rounds and "
         "bank facilities are tracked too, but shown separately \u2014 a government pledging \u00a321bn and a "
         "developer raising $12m are not the same kind of event and are never added together."),
        ("Programme total vs annual spend",
         "A funding programme total covers its whole life. The UK\u2019s \u00a321.7bn runs <b>over 25 years</b>, so it "
         "is around \u00a3870m a year on average \u2014 and the profile is not even, with construction-heavy early "
         "years. Reading a multi-decade total as this year\u2019s budget overstates it by an order of magnitude, "
         "which is why every programme on this dashboard carries its period."),
        ("Committed vs awarded to date",
         "<b>Committed</b> is what a government has promised. <b>Awarded</b> is what has actually gone out the "
         "door. The gap is often large: of the United States\u2019 US$12.5bn infrastructure-law carbon pot, "
         "<b>about 18% had been awarded or was in negotiation</b> nearly three years after the law passed. "
         "Only five programmes here publish a drawdown figure at all \u2014 a blank means unpublished, not zero."),
        ("CCS-specific vs CCS-eligible",
         "Some pots exist for CCS (the UK clusters). Others are broader decarbonisation funds where CCS is "
         "merely one eligible use \u2014 Canada\u2019s Growth Fund, the EU Innovation Fund, Australia\u2019s subsurface "
         "mapping. Counting an eligible pot\u2019s full value as CCS money overstates it, so the two are labelled "
         "separately."),
        ("Announced → allocated → committed → spent",
         "The four stages money passes through. <b>Announced</b> is an intention; <b>allocated</b> is set aside "
         "in a budget; <b>committed</b> is contractually locked in; <b>spent</b> has actually been paid out. "
         "Treating an announcement as real money is the single most common error in CCS investment reporting."),
        ("Weighted vs face value",
         "Because those stages are not equivalent, headline totals here discount early-stage money: "
         "announcements count at 25%, allocations at 75%, firm commitments and spending at 100%. "
         "\u2018Face value\u2019 totals count every figure in full, with no discount."),
        ("Dedicated storage",
         "CO\u2082 injected into rock formations for the sole purpose of keeping it underground permanently. "
         "<span class=\'eg\'>Sleipner, Quest, Northern Lights.</span>"),
        ("Associated reinjection",
         "CO\u2082 separated during gas production and pumped straight back into the reservoir it came from. "
         "It stays underground, but the driver is gas processing, not climate. "
         "<span class=\'eg\'>Santos Basin pre-salt, Ras Laffan.</span>"),
        ("Enhanced oil recovery (EOR)",
         "CO\u2082 pumped into ageing oilfields to push out more oil. Most CO\u2082 injected worldwide to date has "
         "gone this way. It is genuine geological storage, but producing more oil is the commercial reason "
         "for it — which is why it is counted separately. <span class=\'eg\'>Weyburn-Midale, Shute Creek.</span>"),
        ("A$ and conversion",
         "All money is converted to Australian dollars at one day's official rates. "
         "Every table also shows the original currency, because the conversion is a "
         "convenience, not the source figure."),
        ("Storage resource vs storage used",
         "A country's storage <i>resource</i> is the geological space thought to be available, often measured "
         "in gigatonnes. What has been <i>used</i> is a tiny fraction of it. Large resource figures describe "
         "potential, not achievement."),
        ("MMV / MRV",
         "Monitoring, measurement and verification (also called monitoring, reporting and verification) — "
         "confirming that injected CO₂ stays underground where it was put, over decades. This is CO2CRC's "
         "own core specialty via the Otway International Test Centre, so items tagged with it are flagged as "
         "directly relevant to CO2CRC's commercial offer."),
        ("DAC",
         "Direct air capture — pulling CO₂ straight out of the ambient atmosphere, rather than from a "
         "power plant or factory's flue gas. Far more expensive per tonne than capturing a concentrated "
         "industrial stream, but usable anywhere, independent of a nearby emission source."),
        ("BECCS",
         "Bioenergy with carbon capture and storage — burning biomass (wood, crop waste) for energy and "
         "capturing the resulting CO₂. Because the biomass absorbed that carbon while growing, a working "
         "BECCS plant can be net carbon-negative, not just low-emission."),
        ("NZIA",
         "The EU's Net Zero Industry Act — the regulation setting the bloc's CO₂ injection-capacity target "
         "(50 Mtpa by 2030) and deadlines for major emitters to secure storage access (Article 23)."),
        ("Class VI",
         "The US EPA well classification for a CO₂ injection well built for permanent geological storage — "
         "distinct from the Class II wells used for enhanced oil recovery. A Class VI permit is the regulatory "
         "gate a dedicated (non-EOR) US storage project must clear before it can inject."),
    ]
    for term, definition in TERMS:
        A(f'<div class="gterm"><dt>{term}</dt><dd>{definition}</dd></div>')
    A('</dl></div>')

    # View 1
    section("1 · Geography of commitment",
            "Where CCS money is being committed and where activity is concentrating, based on the news "
            "developments CO2CRC tracked in this window. Each figure is also shown in the currency it was "
            "originally announced in, before conversion to Australian dollars.",
            anchor="v1", sources=("co2crc",))

    def geo_table(rows, first_col):
        h = [f'<table class="tbl geo"><thead><tr><th>{esc(first_col)}</th>'
             '<th>Committed A$</th><th>Original-currency commitments (face)</th></tr></thead><tbody>']
        for name, val, nat in rows:
            h.append(f'<tr><td>{esc(name)}</td><td class="num">{esc(fmt_aud(val))}</td>'
                     f'<td class="nat">{esc(nat)}</td></tr>')
        h.append('</tbody></table>')
        return "".join(h)

    A('<div class="grid2">')
    A(f'<div class="card"><h3>Committed A$ by region</h3>{hbar_chart([(a,b) for a,b,_ in geo_rows] and geo_rows, unit="aud")}</div>')
    A(f'<div class="card"><h3>Developments by region (count)</h3>{hbar_chart(geo_cnt_rows)}</div>')
    A('</div>')
    A(f'<div class="card"><h3>By region — with original-currency reference</h3>{geo_table(region_tbl, "Region")}</div>')
    A(f'<div class="card"><h3>Top countries — committed A$ &amp; original currency</h3>{geo_table(country_tbl, "Country")}</div>')
    A('<p class="fnote">“Committed A$” is status-weighted (announced 0.25 / allocated 0.75 / committed·spent 1.0). '
      'The original-currency column is the <b>face value</b> of positive-status commitments (announced→spent) '
      'in each native currency, with its unweighted A$ equivalent in parentheses — your reference before conversion. '
      f'Rates as of {esc(fx_asof)}; INR shown in crore.</p>')

    # How much of the window's money is actually real vs merely announced —
    # the status-weighting fnote above states the discount scheme; this table
    # is where a reader sees the actual split it produces.
    STATUS_ORDER = ["announced", "allocated", "committed", "spent"]
    STATUS_LABEL = {"announced": "Announced", "allocated": "Allocated",
                     "committed": "Committed", "spent": "Spent"}
    status_cnt = Counter()
    status_face = defaultdict(float)
    for r in fresh:
        st = r.get("commitment_status")
        if st in STATUS_ORDER:
            status_cnt[st] += 1
            status_face[st] += funding_flow(r)
    total_face_positive = sum(status_face.values())
    A('<div class="card"><h3>New money reported — by commitment status (face value, this window)</h3>')
    A('<table class="tbl"><thead><tr><th>Status</th><th>Weight applied</th><th class="num">Items</th>'
      '<th class="num">Face-value A$</th><th class="num">Share of face value</th></tr></thead><tbody>')
    for st in STATUS_ORDER:
        face = status_face.get(st, 0)
        share = f"{face / total_face_positive * 100:.0f}%" if total_face_positive else "—"
        A(f'<tr><td>{esc(STATUS_LABEL[st])}</td><td class="num">{STATUS_WEIGHT[st]:.0%}</td>'
          f'<td class="num">{status_cnt.get(st, 0)}</td><td class="num">{esc(fmt_aud(face))}</td>'
          f'<td class="num">{share}</td></tr>')
    A('</tbody></table>')
    announced_face = status_face.get("announced", 0)
    announced_share = f"{announced_face / total_face_positive * 100:.0f}%" if total_face_positive else "0%"
    A(f'<p class="fnote">Of the {esc(fmt_aud(total_face_positive))} in this window’s face-value money, '
      f'<b>{announced_share} is still only announced</b> (25% weight in the headline KPIs above, since an '
      f'announcement is an intention, not money that has moved). This is a snapshot of the <i>news window</i> '
      f'only — it says nothing about how much of the standing government funding programmes (map above) has '
      f'been awarded, which is tracked separately per programme.</p></div>')

    # View 2 — GCCSI external baseline
    if ref:
        g = ref.get("global", {})
        section("2 · The global baseline — GCCSI",
                "The standing global picture of real facilities, from the Global CCS Institute's annual survey. "
                "This is the starting point the rest of the dashboard builds on: the news views above add what has "
                "moved since the survey was compiled — new money, new projects, changes of status — that an annual "
                "snapshot cannot yet show. Read the news as additions to this picture; coverage in any one window "
                "is partial, so it extends the baseline rather than replacing it.",
                sources=("gccsi",))
        A('<div class="kpis">')
        A(kpi("Global pipeline (GSR 2025)", f"{g.get('pipeline_facilities','—')} facilities",
              f"{g.get('pipeline_capacity_mtpa','—')} Mtpa total capacity"))
        A(kpi("Operating now", f"{g.get('operating_facilities','—')} facilities",
              f"{g.get('operating_capacity_mtpa','—')} Mtpa"))
        A(kpi("In construction", f"{g.get('in_construction_facilities','—')} facilities",
              f"{g.get('in_construction_capacity_mtpa','—')} Mtpa"))
        A(kpi("Projected 2030 operating", f"~{g.get('projected_2030_operating_capacity_mtpa','—')} Mtpa",
              f">5× today; ~{g.get('planned_capacity_cagr_since_2017_pct','—')}% CAGR since 2017"))
        A('</div>')
        # Edition growth series
        eds = ref.get("editions", [])
        if eds:
            maxf = max(e["facilities"] for e in eds)
            fac_rows = [(e["edition"], e["facilities"]) for e in eds]
            cap_rows = [(e["edition"], e["capacity_mtpa"]) for e in eds]
            A('<div class="grid2">')
            A(f'<div class="card"><h3>Pipeline growth — facilities</h3>{hbar_chart(fac_rows)}</div>')
            A(f'<div class="card"><h3>Pipeline growth — capture capacity (Mtpa)</h3>{hbar_chart(cap_rows)}</div>')
            A('</div>')
        # Region-by-region: GCCSI baseline plus what the news added on top
        A('<div class="card"><h3>Regional baseline (GSR 2024) + what the news added (this window)</h3>')
        A('<table class="tbl"><thead><tr><th>Region</th><th>Operating</th><th>In constr.</th>'
          '<th>Pipeline</th><th>Notable target</th><th>Added this window</th></tr></thead><tbody>')
        for rg in ref.get("regions", []):
            cr = rg.get("corpus_region")
            cnt = region_cnt.get(cr, 0)
            val = region_val.get(cr, 0)
            corpus = (f"{cnt} development{'s' if cnt != 1 else ''} · {fmt_aud(val)}"
                      if cnt else "— none")
            fmtn = lambda x: "—" if x is None else str(x)
            A(f'<tr><td class="rgn">{esc(rg.get("region"))}</td>'
              f'<td class="num">{esc(fmtn(rg.get("operating")))}</td>'
              f'<td class="num">{esc(fmtn(rg.get("construction")))}</td>'
              f'<td class="num">{esc(fmtn(rg.get("pipeline")))}</td>'
              f'<td class="gccsi">{esc(rg.get("target") or "—")}</td>'
              f'<td class="corpus">{esc(corpus)}</td></tr>')
        A('</tbody></table>')
        A('<p class="fnote">Regional counts = number of commercial CCS facilities (GSR 2024, data as of '
          '24 Jul 2024, §4). GCCSI reports facility counts &amp; Mtpa targets by region, not a per-region '
          'operating-capacity table. Hover/see reference-baseline.json for per-region detail &amp; page cites.</p>')
        # US + Middle East call-out — what the news added on top of a large baseline (GSR 2024 edition-consistent)
        us_items = [r for r in fresh if "United States" in (r.get("countries") or [])]
        us_comm = sum(committed_aud(r) for r in us_items)
        us_canc = sum(r.get("amount_aud") or 0 for r in us_items if r.get("commitment_status") == "cancelled")
        A('<p class="fnote">⚑ <b>Reading the US &amp; Middle East rows:</b> both start from a large baseline — the US is '
          'the world’s largest operating fleet (19 of 27 Americas facilities, GSR 2024), and the Middle East &amp; Africa '
          f'has 3 operating + 6 in construction, with Saudi targeting 44 Mtpa by 2035 and ADNOC 10 Mtpa by 2030. '
          f'<b>What the news added this window for the US was net negative:</b> {fmt_aud(us_canc)} cancelled or '
          f'surrendered against {fmt_aud(us_comm)} of new committed capital, across {len(us_items)} developments. '
          'Nothing new for the Middle East &amp; Africa, which leaves that baseline standing as-is until the next signal.</p>')
        # sector projection
        sec_proj = ref.get("sector_projection_2030_mtpa") or {}
        if sec_proj:
            rows = sorted(([k, v] for k, v in sec_proj.items()), key=lambda x: -x[1])
            A(f'<div class="card"><h3>Where capture capacity is heading — GCCSI projected by sector (Mtpa, 2030+)</h3>'
              f'{hbar_chart(rows)}</div>')
        A(f'<p class="fnote">Sources: <a href="{esc(ref.get("url"))}" target="_blank" rel="noopener">GCCSI Global Status of CCS</a> — '
          f'global headline &amp; growth: {esc(ref.get("source_global"))}; regional: {esc(ref.get("source_regional"))}. '
          f'Retrieved {esc(ref.get("retrieved"))}. {esc(ref.get("caveat"))}</p>')

    # View 2c — Cumulative storage delivered: GCCSI (capacity) vs Imperial (actual), with a bridge
    if sref:
        gd = sref.get("series", {}).get("gccsi_dedicated", {})
        ia = sref.get("series", {}).get("imperial_all_storage", {})
        idd = sref.get("series", {}).get("imperial_dedicated_derived", {})
        asum = sref.get("assumptions", {})
        section("2c · CO₂ actually stored — reported figures vs measured tonnes",
                "Two authoritative sources that answer different questions. GCCSI counts dedicated storage "
                "projects and reports their stated volumes. Imperial College London independently measures how "
                "many tonnes actually went underground, across all storage types including enhanced oil "
                "recovery. The two are reconciled step by step below and never merged into a single number.",
                anchor="v2c", sources=("gccsi", "imperial"))
        A('<div class="kpis">')
        A(kpi("GCCSI dedicated (non-EOR)", f"{gd.get('cumulative_qualifier','—')} Mt",
              f"{gd.get('projects_operational','—')} projects · capacity basis · {gd.get('as_of','')}"))
        A(kpi("Imperial — all storage", f"{ia.get('cumulative_mt_to_2024','—')} Mt",
              "incl. EOR · measured actual · to 2024"))
        A(kpi("Imperial — dedicated only", f"~{idd.get('cumulative_mt_approx','—')} Mt",
              f"measured actual · to {idd.get('as_of','')}"))
        df = asum.get("delivery_factor_range", [])
        A(kpi("Capacity→actual factor", f"{df[0]}–{df[1]}" if len(df) == 2 else "—",
              "reported capacity overstates actual (Imperial)"))
        A('</div>')

        # Annual storage rate by class — nameplate capacity vs measured-actual
        # (lifetime average). No source publishes a per-class ACTUAL annual
        # rate directly, so the measured column is derived: each project's
        # measured_actual_cumulative_mt ÷ (measured_asof − start_year), summed
        # per class, over only the projects with both data points. This is a
        # lifetime average, not necessarily this year's rate — labelled as such.
        def _class_rates(cls):
            rows = [p for p in sref.get("projects", []) if p.get("class") == cls]
            cap_vals = [p["capacity_mtpa"] for p in rows if isinstance(p.get("capacity_mtpa"), (int, float))]
            rate_vals = []
            for p in rows:
                m, sy, asof = (p.get("measured_actual_cumulative_mt"), p.get("start_year"),
                               p.get("measured_asof"))
                if (isinstance(m, (int, float)) and isinstance(sy, int)
                        and isinstance(asof, int) and asof > sy):
                    rate_vals.append(m / (asof - sy))
            return (sum(cap_vals), len(cap_vals), sum(rate_vals), len(rate_vals), len(rows))

        A('<div class="card"><h3>Current annual storage rate — nameplate vs measured actual</h3>')
        A('<table class="tbl"><thead><tr><th>Class</th><th class="num">Nameplate capacity (Mtpa)</th>'
          '<th class="num">Measured actual — lifetime avg (Mtpa)</th></tr></thead><tbody>')
        for cls, label in (("dedicated", "Dedicated (non-EOR)"), ("eor", "EOR")):
            cap_sum, cap_n, rate_sum, rate_n, total_n = _class_rates(cls)
            A(f'<tr><td class="rgn">{esc(label)}</td>'
              f'<td class="num">{cap_sum:.1f} <span class="muted">({cap_n}/{total_n} projects)</span></td>'
              f'<td class="num">{rate_sum:.1f} <span class="muted">({rate_n}/{total_n} projects)</span></td></tr>')
        A('</tbody></table>')
        A('<p class="fnote">Nameplate capacity is each project’s stated design rate, summed by class — a '
          'ceiling, not what was actually injected. The measured-actual column is a <b>lifetime average</b> '
          '(each project’s measured cumulative tonnage ÷ years since it started), not a snapshot of the most '
          'recent year specifically — no source publishes a per-class annual actual rate directly, so this is '
          'derived from the same per-project data as the reconciliation bridge below. The project-coverage '
          'fraction shown is a floor, not the full population: projects missing a data point are excluded, '
          'not counted as zero.</p></div>')

        # Reconciliation bridge (waterfall as a table — steps mix +/- and qualitative growth)
        bw = sref.get("bridge_waterfall", {})
        steps = bw.get("steps", [])
        if steps:
            A('<div class="card"><h3>Reconciliation bridge — Imperial actual (2020) → GCCSI pipeline (2025)</h3>')
            A('<table class="tbl"><thead><tr><th>Step</th><th>Mt</th><th>Basis</th></tr></thead><tbody>')
            for s in steps:
                mt = s.get("mt")
                mt_s = s.get("mt_qualifier") or ("—" if mt is None else str(mt))
                A(f'<tr><td>{esc(s.get("label"))}</td><td class="num">{esc(mt_s)}</td>'
                  f'<td class="gccsi">{esc(s.get("basis") or "")}</td></tr>')
            A('</tbody></table>')
            A(f'<p class="fnote">{esc(bw.get("note", ""))}</p></div>')
        # Per-project bridge table, grouped by storage class
        projs = sref.get("projects", [])
        CLASS_LABEL = {"dedicated": "Dedicated (non-EOR)",
                       "associated": "Associated reinjection",
                       "eor": "EOR"}
        A('<div class="card"><h3>Project bridge — capacity vs measured-actual, by storage class</h3>')
        A('<table class="tbl"><thead><tr><th>Project</th><th>Country</th><th>Start</th>'
          '<th>Capacity Mtpa</th><th>Reported cum. Mt (as of)</th><th>Actual cum. Mt</th></tr></thead><tbody>')
        fmtn = lambda x: "—" if x is None else str(x)
        for cls in ("dedicated", "associated", "eor"):
            rows = [p for p in projs if p.get("class") == cls]
            if not rows:
                continue
            A(f'<tr><td colspan="6" style="background:#f4f6f8;font-weight:600">'
              f'{esc(CLASS_LABEL[cls])} — {len(rows)} project{"s" if len(rows) != 1 else ""}</td></tr>')
            for p in rows:
                rep = p.get("reported_cumulative_mt")
                asof = p.get("reported_asof")
                rep_s = "—" if rep is None else (f"{rep} (as of {asof})" if asof else str(rep))
                A(f'<tr><td class="rgn">{esc(p.get("name"))}</td>'
                  f'<td>{esc(p.get("country"))}</td>'
                  f'<td class="num">{esc(fmtn(p.get("start_year")))}</td>'
                  f'<td class="num">{esc(fmtn(p.get("capacity_mtpa")))}</td>'
                  f'<td class="num">{esc(rep_s)}</td>'
                  f'<td class="num">{esc(fmtn(p.get("measured_actual_cumulative_mt")))}</td></tr>')
        A('</tbody></table>')
        A('<p class="fnote">A project’s reported cumulative figure is a snapshot as of the year shown, not '
          'today — a more recent news mention elsewhere on this dashboard reporting a higher tonnage for the '
          'same project is showing real growth since that snapshot, not a contradiction.</p>')
        A(f'<p class="fnote">{esc(sref.get("caveat", ""))}</p></div>')

        # Staleness check — dedicated-class projects feed the headline "CO2
        # stored to date" KPIs and are actively injecting today, so their
        # reported figures are worth periodically re-verifying against the
        # operator's current public reporting. This is the mechanism that
        # would have caught Gorgon/Moomba's figures being a year stale before
        # a human happened to notice by hand (2026-07-28).
        build_year_s = str(build_dt)[:4]
        build_year = int(build_year_s) if build_year_s.isdigit() else None
        stale_projects = [
            (p["name"], p["reported_asof"]) for p in projs
            if p.get("class") == "dedicated" and isinstance(p.get("reported_asof"), int)
            and build_year is not None and build_year - p["reported_asof"] >= 1
        ]
        if stale_projects:
            A('<div class="card warn"><h3>Figures due for a refresh check</h3>')
            A('<p class="fnote">These dedicated-project reported figures are a year or more old — worth '
              'checking against the operator’s current public reporting before relying on them for a board '
              'decision:</p>')
            A('<ul>')
            for name, asof in sorted(stale_projects, key=lambda x: x[1]):
                A(f'<li>{esc(name)} — reported figure as of {asof}</li>')
            A('</ul></div>')
        # Sources + taxonomy + known gaps
        src = sref.get("sources", {})
        gccsi_url = src.get("gccsi_dedicated", {}).get("url", "")
        imp_url = src.get("imperial_register", {}).get("register_url", "")
        gaps = sref.get("known_gaps", [])
        tax_note = sref.get("taxonomy", {}).get("classes", {})
        A(f'<p class="fnote">Sources: '
          f'<a href="{esc(gccsi_url)}" target="_blank" rel="noopener">GCCSI — Safety &amp; Permanence of CO₂ Geological Storage (2025)</a>; '
          f'<a href="{esc(imp_url)}" target="_blank" rel="noopener">Imperial College — London Register of Subsurface CO₂ Storage</a> '
          f'(Zhang, Krevor &amp; Jackson 2022, <i>Env. Sci. Tech. Letters</i>). Retrieved {esc(sref.get("retrieved", ""))}. '
          f'<b>Taxonomy:</b> destination-based 3-way — dedicated (into a non-producing formation) / '
          f'associated (reinjection into a producing reservoir) / EOR. '
          f'The widely-cited “383 Mt since 1996” is Imperial’s <b>all-storage</b> actual total (EOR-dominated), '
          f'not a GCCSI or dedicated-only figure. '
          f'<b>Known gaps:</b> {esc("; ".join(gaps[:3]))}. See <code>storage-baseline.json</code> for the full record.</p>')

    # View 3
    section("3 · Where the money goes",
            "How the tracked commitments split across funding instruments (grants, tax credits, offtake "
            "contracts and so on) and across the stages of the CCS chain — capture, transport, storage and use.",
            sources=("co2crc",))
    A('<div class="grid2">')
    A(f'<div class="card"><h3>Committed A$ by instrument</h3>{hbar_chart([r for r in instr_rows if r[1]>0][:10], unit="aud")}</div>')
    A(f'<div class="card"><h3>Activity by instrument (count)</h3>{hbar_chart(instr_cnt_rows[:10])}</div>')
    A('</div>')
    A('<p class="fnote">The two charts above list different instrument types because they answer different '
      'questions: the left chart only ever shows instruments that carry a committed dollar figure, so types '
      'like policy or R&amp;D — real activity, but with no A$ attached in the source reporting — appear on the '
      'right (by count) and not on the left (by A$). Neither chart is missing data.</p>')
    A(f'<div class="card"><h3>Developments by value-chain segment (count)</h3>{hbar_chart(vc_rows)}</div>')

    # View 4
    section("4 · Actors",
            "Which organisations appear most often, and whether the oil and gas majors and national oil "
            "companies are advancing CCS projects or pulling back from them.",
            sources=("co2crc",))
    A(f'<div class="card"><h3>Most-mentioned organisations</h3>{hbar_chart(org_rows)}</div>')
    A('<div class="grid2">')
    A('<div class="card ok"><h3>O&G majors / NOCs — advancing</h3>')
    item_list(og_advancing, limit=8)
    A('</div>')
    A('<div class="card warn"><h3>O&G majors / NOCs — retreating / at risk</h3>')
    item_list(og_retreating, limit=8)
    A('</div>')
    A('</div>')
    # Capital withdrawn / at-risk detail — substantiates the headline KPI (source table)
    cancelled_recs = sorted([r for r in fresh if r.get("commitment_status") == "cancelled"],
                            key=lambda r: -(r.get("amount_aud") or 0))
    A('<div class="card" id="at-risk"><h3>Capital withdrawn / at risk — all cancellations &amp; surrenders</h3>')
    if cancelled_recs:
        A('<table class="tbl"><thead><tr><th>Date</th><th>Development</th><th>Region</th>'
          '<th>Instrument</th><th class="num">A$</th></tr></thead><tbody>')
        for r in cancelled_recs:
            url = r.get("url") or ""
            head = esc(r.get("headline", ""))
            head = f'<a href="{esc(url)}" target="_blank" rel="noopener">{head}</a>' if url else head
            amt = fmt_aud(r.get("amount_aud")) if r.get("amount_aud") else "—"
            reg = esc(" · ".join(filter(None, [r.get("region"), ", ".join(r.get("countries") or [])])) or "—")
            A(f'<tr><td class="muted">{esc(r.get("briefing_date"))}</td><td>{head}</td>'
              f'<td>{reg}</td><td>{esc(r.get("instrument_type"))}</td>'
              f'<td class="num">{esc(amt)}</td></tr>')
        A('</tbody></table>')
        A(f'<p class="fnote">All {len(cancelled_recs)} items with commitment status = cancelled. These are '
          'excluded from the committed &amp; face-value totals and summed here as a negative signal — the '
          f'source of the “{fmt_aud(cancelled_val)}” headline stat.</p>')
    else:
        A('<p class="muted">No cancellations or surrenders in the current corpus.</p>')
    A('</div>')

    # View 5
    section("5 · Deployment-mandate tracker",
            "Targets and deadlines with a stated year attached — legislated mandates, national goals and "
            "corporate commitments picked up from policy developments in the tracked news.",
            sources=("co2crc",))
    if mandates:
        A('<table class="tbl"><thead><tr><th>Target year</th><th>Jurisdiction</th>'
          '<th>Mandate / deadline</th><th>Instrument</th><th>Seen</th></tr></thead><tbody>')
        for r in mandates:
            cc = ", ".join(r.get("countries") or []) or r.get("region", "")
            A(f'<tr><td class="ty">{esc(r.get("target_year"))}</td><td>{esc(cc)}</td>'
              f'<td>{esc(r.get("headline"))}</td><td>{esc(r.get("instrument_type"))}</td>'
              f'<td class="muted">{esc(r.get("briefing_date"))}</td></tr>')
        A('</tbody></table>')
    else:
        A('<p class="muted">No dated deployment mandates in the current corpus.</p>')

    # View 6
    section("6 · Australia benchmark",
            "How Australia's tracked activity compares with peer jurisdictions, plus the Asia-Pacific "
            "neighbours who are simultaneously competitors for investment and potential customers for "
            "Australian storage.",
            sources=("co2crc",))
    A(f'<div class="card"><h3>Peer jurisdictions — developments (count)</h3>{hbar_chart(peer_rows)}</div>')
    peer_h = ['<div class="card"><h3>Peer jurisdictions — committed A$ &amp; original currency</h3>'
              '<table class="tbl geo"><thead><tr><th>Jurisdiction</th><th>Committed A$</th>'
              '<th>Items</th><th>Original-currency commitments (face)</th></tr></thead><tbody>']
    for c, val, cnt, nat in peer_tbl:
        peer_h.append(f'<tr><td>{esc(c)}</td><td class="num">{esc(fmt_aud(val))}</td>'
                      f'<td class="num">{cnt}</td><td class="nat">{esc(nat)}</td></tr>')
    peer_h.append('</tbody></table></div>')
    A("".join(peer_h))
    A('<div class="card"><h3>Australia — tracked developments</h3>')
    item_list(au_items, limit=8, show_why=True)
    A('</div>')
    A('<div class="card"><h3>APAC cross-border watch (neighbours as competitors & storage customers)</h3>')
    item_list(apac_watch, limit=8, show_why=True)
    A('</div>')

    # View 7
    section("7 · Momentum & social licence",
            "Whether news activity is speeding up or slowing down, how committed money is trending in the "
            "leading regions, and how the press is framing CCS — the early indicator of public acceptance.",
            sources=("co2crc",))
    A('<div class="grid2">')
    A(f'<div class="card"><h3>Newsflow momentum (items / ISO week)</h3>{sparkline_multi(momentum_series)}</div>')
    A(f'<div class="card"><h3>Committed A$ / week — top regions</h3>{sparkline_multi(money_series, unit="aud")}</div>')
    A('</div>')
    A('<p class="fnote">Both trend lines exclude periodic external reports (e.g. a GCCSI quarterly update). '
      'Those land as one batch under a single ingestion-date stamp rather than real day-by-day news, so counting '
      'them here would show a false spike in whatever week the report happened to be processed — not a real '
      'change in CCS newsflow. They are included in every other view on this dashboard.</p>')
    sent_rows = [(s.title(), sent_cnt[s]) for s in ("positive", "neutral", "negative") if sent_cnt.get(s)]
    A('<div class="grid2">')
    A(f'<div class="card"><h3>Media sentiment mix</h3>{hbar_chart(sent_rows) if sent_rows else "<p class=muted>No sentiment-tagged items.</p>"}'
      f'{"<p class=fnote>Based on " + str(len(media)) + " sentiment-tagged items out of " + str(len(fresh)) + " tracked developments — a media-monitoring subsample, not a verdict on all CCS coverage.</p>" if media else ""}</div>')
    A('<div class="card"><h3>Recent social-licence signals</h3>')
    item_list([r for r in media if r.get("sentiment") == "negative"], limit=6)
    A('</div>')
    A('</div>')

    # View 8 — capacity
    section("8 · Capture capacity committed",
            "For CCS, tonnes matter as much as dollars. Capacity is measured in Mtpa — millions of tonnes of "
            "CO₂ per year. \u2018Firm\u2019 means already operating or formally committed; \u2018planned\u2019 means announced "
            "or funded but not yet committed. Figures are as stated in the source reports; cancelled projects "
            "are excluded.",
            anchor="v8", sources=("co2crc",))
    A('<div class="grid2">')
    A(f'<div class="card"><h3>Capacity by region (Mtpa)</h3>{hbar_chart(cap_reg_rows)}</div>')
    A(f'<div class="card"><h3>Capacity by value chain (Mtpa)</h3>{hbar_chart(cap_vc_rows)}</div>')
    A('</div>')

    # View 9 — segmented signal feed
    section("9 · CO2CRC / CO2Tech signal feed",
            f"The developments most relevant to CO2CRC, sorted into themes and annotated with why each one "
            f"matters. Themes are assigned by a transparent rule based on each development's type, sector and "
            f"value-chain segment — not by editorial judgement. Highest priority first. Covers both high "
            f"({len(high_rel)}) and medium relevance ({len(feed_pool) - len(high_rel)}) items — {len(feed_pool)} "
            f"in total, which is why this runs larger than the ‘High relevance’ KPI above, which counts "
            f"high-relevance only.",
            anchor="v9", sources=("co2crc",))
    for b in SIGNAL_ORDER:
        recs = buckets.get(b)
        if not recs:
            continue
        A(f'<div class="card"><h3>{esc(b)} <span class="cnt">{len(recs)}</span></h3>')
        item_list(recs, limit=8, show_why=True)
        A('</div>')

    # View 10 — full corpus table (substantiates the "tracked developments" & face-value headline stats)
    section("10 · All tracked developments",
            f"All {n_items} developments behind every figure above — each with its source link, region, "
            "funding instrument, commitment stage and dollar value where one was stated. This is the "
            "evidence base for the whole dashboard; cancelled entries are listed separately in the "
            "withdrawn-money table in View 4.",
            anchor="v-all", sources=("co2crc",))
    A('<div class="card"><table class="tbl"><thead><tr><th>Date</th><th>Development</th>'
      '<th>Region</th><th>Instrument</th><th>Status</th><th class="num">A$</th></tr></thead><tbody>')
    for r in sorted(fresh, key=lambda r: (r.get("briefing_date", ""), r.get("id", ""))):
        url = r.get("url") or ""
        head = esc(r.get("headline", ""))
        head = f'<a href="{esc(url)}" target="_blank" rel="noopener">{head}</a>' if url else head
        amt = fmt_aud(r.get("amount_aud")) if r.get("amount_aud") else "—"
        reg = esc(" · ".join(filter(None, [r.get("region"), ", ".join(r.get("countries") or [])])) or "—")
        st = r.get("commitment_status", "") or ""
        A(f'<tr><td class="muted">{esc(r.get("briefing_date"))}</td><td>{head}</td>'
          f'<td>{reg}</td><td>{esc(r.get("instrument_type"))}</td>'
          f'<td>{esc(st)}</td><td class="num">{esc(amt)}</td></tr>')
    A('</tbody></table></div>')

    # footer
    A('<footer>')
    miss = sorted({r.get("_fx_missing") for r in fresh if r.get("_fx_missing")})
    if miss:
        A(f'<p class="muted">⚠ Currencies without an FX rate (excluded from A$ totals): {esc(", ".join(miss))}. '
          'Add them to dashboard/data/fx_rates.json.</p>')
    A('<p class="muted">Sources: automated CCS daily briefing corpus. '
      'Extraction spec: dashboard/data/EXTRACTION_SPEC.md · FX: dashboard/data/fx_rates.json · '
      'Rebuilt weekly (Saturday) from the accumulating briefing archive.</p>')
    A('</footer>')
    # Floating section navigation: to-top, previous section, next section.
    A('<nav class="floatnav" aria-label="Section navigation">'
      '<button type="button" data-nav="top" title="Back to top" aria-label="Back to top">⤒</button>'
      '<button type="button" data-nav="prev" title="Previous section" aria-label="Previous section">↑</button>'
      '<button type="button" data-nav="next" title="Next section" aria-label="Next section">↓</button>'
      '<button type="button" data-nav="bottom" title="Go to bottom" aria-label="Go to bottom">⤓</button>'
      '</nav>')
    A("""<script>
(function(){
  var heads = [].slice.call(document.querySelectorAll('.wrap h2'));
  var nav = document.querySelector('.floatnav');
  if(!nav || !heads.length) return;
  var topBtn = nav.querySelector('[data-nav="top"]');
  var prevBtn = nav.querySelector('[data-nav="prev"]');
  var nextBtn = nav.querySelector('[data-nav="next"]');
  var bottomBtn = nav.querySelector('[data-nav="bottom"]');
  var PAD = 12, TOL = 4;
  function goto(y){ window.scrollTo({top: Math.max(0, y), behavior: 'smooth'}); }
  function tops(){ return heads.map(function(h){ return h.getBoundingClientRect().top + window.pageYOffset - PAD; }); }
  function refresh(){
    var cur = window.pageYOffset, ys = tops();
    var atTop = cur <= (ys[0] || 0) - TOL;
    var atEnd = cur >= (document.documentElement.scrollHeight - window.innerHeight - 2);
    topBtn.disabled = atTop;
    prevBtn.disabled = atTop;
    nextBtn.disabled = atEnd && cur > ys[ys.length-1] - TOL;
    bottomBtn.disabled = atEnd;
  }
  nav.addEventListener('click', function(e){
    var b = e.target.closest('button'); if(!b) return;
    var kind = b.getAttribute('data-nav'), cur = window.pageYOffset, ys = tops(), i;
    if(kind === 'top'){ goto(0); return; }
    if(kind === 'bottom'){ goto(document.documentElement.scrollHeight); return; }
    if(kind === 'next'){
      for(i=0;i<ys.length;i++){ if(ys[i] > cur + TOL){ goto(ys[i]); return; } }
      goto(document.documentElement.scrollHeight); return;
    }
    for(i=ys.length-1;i>=0;i--){ if(ys[i] < cur - TOL){ goto(ys[i]); return; } }
    goto(0);
  });
  window.addEventListener('scroll', refresh, {passive:true});
  window.addEventListener('resize', refresh, {passive:true});
  refresh();
})();
</script>""")
    class_colours = design.STORAGE_COLOUR
    class_labels = {k: {"color": class_colours[k], "label": STORAGE_CLASS_LABEL[k], "def": STORAGE_CLASS_DEF[k]}
                    for k in class_colours}
    # World-map controller: recolours the single embedded SVG and fills the
    # country card, all client-side off one inline JSON island. No fetch, no CDN.
    A("""<script>
(function(){
  var ED = """ + json.dumps(editions) + """;
  var map = document.getElementById('ccs-map');
  var host = document.querySelector('.pillgroups');
  var dataEl = document.getElementById('ccs-map-data');
  if(!map || !host || !dataEl) return;
  var DATA = JSON.parse(dataEl.textContent).countries;
  var shapes = [].slice.call(map.querySelectorAll('[data-country]'));
  var card = document.getElementById('ccs-country-card');
  var PERIOD = """ + json.dumps(news_period) + """;
  var IEA = """ + json.dumps(editorial.long_date(iea[1]["update_date"]) if iea else "") + """;
  var N_REGISTER = """ + json.dumps(len(london_rows or [])) + """;
  var LONDON = """ + json.dumps(london_vintage()) + """;
  var ASOF = """ + json.dumps(editorial.month_year(gccsi_baseline["data_asof"]) if gccsi_baseline and gccsi_baseline.get("data_asof") else "") + """;
  var RATES = """ + json.dumps(editorial.long_date(fx_asof) if fx_asof else "") + """;
  var select = document.getElementById('ccs-country-select');
  var SCALE = """ + json.dumps(design.BLUES) + """;
  var STAGES = """ + json.dumps({k: {"color": color, "label": label, "def": ""} for (k, label), color in
                              zip(_funding.DECISION_STAGE.items(), design.BLUES)}, ensure_ascii=False) + """;
  var CLS = """ + json.dumps(class_labels, ensure_ascii=False) + """;
  var POL = {
    'published':      {color:'""" + design.BLUE + """', label:'Strategy published',
                       def:'A national carbon management strategy or CCS roadmap has been adopted.'},
    'in-preparation': {color:'""" + design.CORAL + """', label:'Strategy in preparation',
                       def:'A strategy has been announced or drafted but not adopted.'},
    'none':           {color:'""" + design.GREY + """', label:'No strategy',
                       def:'The Global CCS Institute review identified no national CCS strategy.'}
  };
  // How a country without a value is drawn. Each state has its own look and wording.
  var STATES = {
    zero:    {fill:'""" + design.ZERO + """', css:'""" + design.ZERO + """'},
    unpublished: {fill:'url(#map-na)', css:'repeating-linear-gradient(135deg,#fff 0 3px,#97989A 3px 4.5px)'},
    outside: {fill:'""" + design.OUTSIDE + """', css:'""" + design.OUTSIDE + """'},
    inapplicable: {fill:'url(#map-inapplicable)', css:'radial-gradient(#44546A 1.2px,#F2F2F2 1.4px) 0 0/5px 5px'}
  };

  function get(d, path){
    var parts = path.split('.'), v = d;
    for(var i=0;i<parts.length;i++){ if(v==null) return null; v = v[parts[i]]; }
    return v;
  }
  function known(v){ return typeof v === 'number' && isFinite(v); }
  function programmes(d){ return get(d, 'funding.programmes') || []; }

  // `missing` says why a country has no value: a recorded zero, nothing published,
  // outside the dataset, or a measure that does not apply. It is never drawn as zero by default.
  var MODES = {
    operating: {ask:'Where has commercial CCS infrastructure entered operation?', read:'The number counts facilities, whatever their size. It does not show how much CO₂ they capture.', kind:'quant', when:ED.facilities + ' report, ' + ASOF, path:'gccsi.operating', unit:'count', one:'facility', many:'facilities',
      title:'Operating CCS facilities', shade:'a larger number of operating facilities',
      missing:function(){ return 'zero'; },
      text:{zero:['None recorded', 'The report lists every facility it counts as operating, and none is in this country.']},
      source:'Global CCS Institute, Global Status of CCS ' + ED.facilities + '. Facilities include capture, transport and storage sites.'},
    capacity: {ask:'Where is the largest installed capacity to capture CO₂?', read:'This is what plants were built to capture. Actual capture may be lower.', kind:'quant', when:ED.facilities + ' report, ' + ASOF, path:'gccsi.capacity_mtpa', unit:'mtpa',
      title:'Annual operating capture capacity', shade:'higher annual capture capacity',
      missing:function(d){ return get(d,'gccsi.operating') > 0 ? 'unpublished' : 'zero'; },
      text:{zero:['None recorded', 'The report lists no operating facility in this country.'],
            unpublished:['No capture capacity published', 'Facilities operate here, but the report gives no capture capacity for them. Some only transport or store CO₂.']},
      source:'Global CCS Institute, Global Status of CCS ' + ED.facilities + '. Design capacity of operating facilities. Actual annual capture may be lower.'},
    policy: {ask:'Which countries have a national CCS policy in place?', read:'The status describes policy and not project delivery.', kind:'category', when:ED.policy + ' report', partial:'The review covers European countries only.', path:'gccsi.policy_status', map:POL,
      title:'National CCS policy status', 
      missing:function(d){ return d && d.region === 'Europe' ? 'unpublished' : 'outside'; },
      text:{unpublished:['No status published', 'The review gives no status for this European country.'],
            outside:['Outside the review', 'The review covers European countries only.']},
      source:'Global CCS Institute, Global Status of CCS ' + ED.policy + '.' + (ED.policy === ED.facilities ? '' : ' This is the latest edition containing that review.')},
    register: {ask:'Where are measured injection or storage volumes publicly available?', read:'Most recorded volumes come from enhanced oil recovery. The register does not cover every project.', kind:'quant', when:LONDON.start + '–' + LONDON.end + ', ' + LONDON.edition + ' edition', partial:'The register does not cover every storage project.', path:'register.cumulative_mt', unit:'mt',
      title:'Recorded CO₂ storage by country', shade:'more recorded storage since ' + LONDON.start,
      missing:function(){ return 'outside'; },
      text:{outside:['No project in the register', 'The register contains no storage project in this country. This does not establish that no CO₂ has been stored.']},
      source:'London Register of Subsurface CO₂ Storage, ' + LONDON.edition + ' edition. Cumulative storage from ' + LONDON.start + ' to ' + LONDON.end + ' across ' + N_REGISTER + ' entries, including storage associated with enhanced oil recovery.' + (LONDON.partial ? ' Figures for ' + LONDON.partial + ' are incomplete.' : '')},
    storageclass: {ask:'Which type of storage project is most common in each country?', read:'The colour counts register entries and not tonnes.', kind:'main', when:LONDON.start + '–' + LONDON.end + ', ' + LONDON.edition + ' edition', partial:'The register does not cover every storage project.', fields:['storage.dedicated','storage.associated','storage.eor'],
      keys:['dedicated','associated','eor'], map:CLS,
      title:'Main storage type by number of register entries',
      missing:function(){ return 'outside'; },
      text:{outside:['No project in the register', 'The register contains no storage project in this country. This does not establish that no CO₂ has been stored.']},
      source:'London Register of Subsurface CO₂ Storage, ' + LONDON.edition + ' edition. The colour shows the type with the most entries and not the most CO₂. CO2CRC derived the dedicated and associated categories.'},
    limits: {ask:'Where have governments published identifiable CCS commitments or limits?', read:'Limits run for the life of a programme. They are not annual budgets or payments.', kind:'quant', when:'Lifetime limits, exchange rates of ' + RATES, partial:'Only countries with a programme that CO2CRC tracks can have a value.', path:'funding.dedicated_aud', unit:'aud',
      title:'Separate published limits for CCS', shade:'larger published limits',
      missing:function(d){ return programmes(d).length ? 'unpublished' : 'outside'; },
      text:{unpublished:['No separate limit for CCS', 'A programme is tracked, but no limit for CCS alone can be added. Select the country to see why.'],
            outside:['No programme tracked', 'CO2CRC does not track a funding programme in this country. This does not mean that none exists.']},
      source:'Published government sources compiled by CO2CRC. The amounts are the most that can be paid over the life of each programme, and match the first row of the funding table.'},
    eligible: {ask:'Where is CCS support part of a wider programme?', read:'The CCS share is not published, so these are not CCS amounts.', kind:'quant', when:'Lifetime limits, exchange rates of ' + RATES, partial:'Only countries with a programme that CO2CRC tracks can have a value.', path:'funding.whole_aud', unit:'aud',
      title:'Limits that also cover other technologies', shade:'larger published limits',
      missing:function(d){ return programmes(d).length ? 'inapplicable' : 'outside'; },
      text:{inapplicable:['Not applicable', 'Programmes are tracked here, but none has a published limit shared with other technologies.'],
            outside:['No programme tracked', 'CO2CRC does not track a funding programme in this country. This does not mean that none exists.']},
      source:'Published government sources and Global CCS Institute reports, compiled by CO2CRC. The CCS share is not published, so these are not CCS amounts. European Union-wide programmes are not mapped.'},
    decisions: {ask:'How far have public funding decisions progressed?', read:'A selection or award is not a payment.', kind:'category', when:'Latest decision found for each country', partial:'Only countries with a programme that CO2CRC tracks can have a value.', path:'funding.stage', map:STAGES,
      title:'Most advanced funding decision found',
      missing:function(d){ return programmes(d).length ? 'unpublished' : 'inapplicable'; },
      text:{unpublished:['No decision found', 'A programme is tracked, but no selection, award or contract was found.'],
            inapplicable:['Not applicable', 'CO2CRC does not track a funding programme in this country.']},
      source:'Published government sources compiled by CO2CRC. The colour shows a stage and not an amount. Amounts at different stages are listed for each country and are not added.'},
    developments: {ask:'Where has CO2CRC identified significant recent activity?', read:'The count reflects what CO2CRC monitors. Few records do not show that little is happening.', kind:'quant', when:PERIOD, partial:'Values reflect what CO2CRC monitors and records. They are not a measure of all activity in a country.', path:'news.developments', unit:'count', one:'source record', many:'source records',
      title:'Source records', shade:'more source records',
      missing:function(){ return 'zero'; },
      text:{zero:['None recorded', 'No relevant development was identified in the sources monitored. This does not establish that there was no activity.']},
      source:'CO2CRC monitoring, ' + PERIOD + '. Several records can describe one event or project. A record covering several countries appears under each of them.'},
    publicnew: {ask:'Where have governments announced support for CCS?', read:'Announcements can overlap with programme limits and are not payments.', kind:'quant', when:PERIOD, partial:'Values reflect what CO2CRC monitors and records. They are not a measure of all activity in a country.', path:'news.public_aud', unit:'aud',
      title:'Government announcements for CCS', shade:'larger announced amounts',
      missing:function(){ return 'unpublished'; },
      text:{unpublished:['No amount recorded', 'No amount was recorded for this country in the period.']},
      source:'CO2CRC monitoring, ' + PERIOD + '. Amounts for CCS only, from announcements in a single country. They can be ceilings and may also form part of a programme limit.'},
    privatenew: {ask:'Where has private investment been reported?', read:'Only reported amounts are included. Many companies publish none.', kind:'quant', when:PERIOD, partial:'Values reflect what CO2CRC monitors and records. They are not a measure of all activity in a country.', path:'news.private_aud', unit:'aud',
      title:'Private investment and loans', shade:'larger reported amounts',
      missing:function(){ return 'unpublished'; },
      text:{unpublished:['No amount recorded', 'No amount was recorded for this country in the period.']},
      source:'CO2CRC monitoring, ' + PERIOD + '. Company investment, venture funding and lending reported for CCS in a single country.'},
    projectcosts: {ask:'Where have large project costs been reported?', read:'Costs cover whole projects, and some include plant that is not CCS.', kind:'quant', when:PERIOD, partial:'Values reflect what CO2CRC monitors and records. They are not a measure of all activity in a country.', path:'news.capex_aud', unit:'aud',
      title:'Estimated project costs', shade:'larger reported costs',
      missing:function(){ return 'unpublished'; },
      text:{unpublished:['No amount recorded', 'No amount was recorded for this country in the period.']},
      source:'CO2CRC monitoring, ' + PERIOD + '. Costs are for whole projects. Some include plant that is not CCS.'}
  };

  function trim(v, places){ return v.toLocaleString('en-AU', {maximumFractionDigits: places}); }
  function fmtAud(v){
    if(!known(v)) return 'No published figure';
    var a = Math.abs(v);
    if(a >= 999.5e6) return 'A$' + trim(v/1e9, 1) + ' billion';
    if(a >= 999.5e3) return 'A$' + trim(v/1e6, a >= 99.95e6 ? 0 : 1) + ' million';
    return 'A$' + Math.round(v).toLocaleString('en-AU');
  }
  // Small quantities keep their size instead of rounding to 0.0 Mt.
  function fmtTonnes(v, rate){
    if(!known(v)) return 'No published figure';
    if(v !== 0 && Math.abs(v) < 0.01) return trim(v*1e6, 0) + ' tonnes' + (rate ? '/year' : '');
    var places = v !== 0 && Math.abs(v) < 1 ? 2 : 1;
    return v.toLocaleString('en-AU', {minimumFractionDigits: places, maximumFractionDigits: places}) + ' Mt' + (rate ? '/year' : '');
  }
  function fmtVal(v, mode){
    if(mode.unit === 'aud') return fmtAud(v);
    if(mode.unit === 'mtpa') return fmtTonnes(v, true);
    if(mode.unit === 'mt')   return fmtTonnes(v, false);
    return Math.floor(v).toLocaleString('en-AU');
  }
  function bucket(v, max){
    return Math.min(SCALE.length-1, Math.max(0, Math.ceil((v/max)*SCALE.length)-1));
  }
  function esc(s){
    return String(s==null?'':s).replace(/[&<>"]/g, function(c){
      return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c];
    });
  }

  // What one country shows for a measure: a value to shade, or a stated reason for none.
  function reading(mode, d){
    if(mode.kind === 'main'){
      var counts = mode.fields.map(function(f){ var n = get(d, f); return known(n) ? n : 0; });
      var top = Math.max.apply(null, counts);
      if(top > 0){ var key = mode.keys[counts.indexOf(top)]; return {color:mode.map[key].color, text:mode.map[key].label}; }
    } else {
      var v = get(d, mode.path);
      if(mode.kind === 'category' && v && mode.map[v]) return {color:mode.map[v].color, text:mode.map[v].label};
      if(mode.kind === 'quant' && known(v) && v !== 0){
        return {value:v, text:fmtVal(v, mode) + (mode.one ? ' ' + (v === 1 ? mode.one : mode.many) : '')};
      }
      if(mode.kind === 'quant' && v === 0 && mode.text.zero) return {state:'zero', text:mode.text.zero[0]};
    }
    var state = mode.missing(d);
    return {state:state, text:mode.text[state][0]};
  }

  function paint(modeKey){
    var mode = MODES[modeKey];
    if(!mode) return;
    var all = [].slice.call(map.querySelectorAll('.cshape')), used = {}, max = 0;
    var readings = all.map(function(el){
      var r = reading(mode, DATA[el.getAttribute('data-country')] || null);
      if(r.value > max) max = r.value;
      if(r.state) used[r.state] = true;
      return r;
    });
    all.forEach(function(el, i){
      var r = readings[i], name = el.getAttribute('data-country');
      el.style.fill = r.state ? STATES[r.state].fill : (r.color || SCALE[bucket(r.value, max)]);
      var t = el.querySelector('title');
      if(t && name) t.textContent = name + ': ' + r.text;
    });

    var legend = [], note = '';
    if(mode.kind === 'quant'){
      note = 'Darker shading indicates ' + mode.shade + ' among the countries included in this dataset.';
      var before = null;
      for(var i=0;i<SCALE.length;i++){
        var label = 'Up to ' + fmtVal(max*(i+1)/SCALE.length, mode);
        if(label !== before && label !== 'Up to 0') legend.push([SCALE[i], label, '']);
        before = label;
      }
    } else {
      Object.keys(mode.map).forEach(function(k){ legend.push([mode.map[k].color, mode.map[k].label, mode.map[k].def]); });
    }
    ['zero','unpublished','outside','inapplicable'].forEach(function(k){
      if(used[k]) legend.push([STATES[k].css].concat(mode.text[k]));
    });
    var leg = document.querySelector('.maplegend');
    if(leg){
      leg.innerHTML = '<span class="leg-title">'+esc(mode.title)+'</span>' + (note ? '<span class="wide">'+esc(note)+'</span>' : '') +
        legend.map(function(r){
        return '<span' + (r[2] ? ' class="wide"' : '') + '><span class="sw" style="background:'+r[0]+'"></span><span><b>'+esc(r[1])+'</b>'+
               (r[2] ? '. ' + esc(r[2]) : '') + '</span></span>';
      }).join('');
    }
    var src = document.querySelector('.mapsource');
    if(src) src.textContent = 'Source: ' + mode.source;
    active = modeKey;
    if(measure) measure.value = modeKey;
    var now = document.getElementById('ccs-active');
    if(now) now.innerHTML = '<b>' + esc(mode.title) + '</b> · ' + esc(mode.when);
    list(mode); rank(mode); answer();
  }

  // The question an indicator answers, and what the data in view say. Every word follows from the values on the map.
  function answer(){
    var host = document.getElementById('ccs-answer'), mode = MODES[active]; if(!host || !mode) return;
    var rows = Object.keys(DATA).map(function(name){ var r = reading(mode, DATA[name]); r.name = name; return r; });
    var have = rows.filter(function(r){ return !r.state; }), said = '', one = pinnedCountry && DATA[pinnedCountry] ? reading(mode, DATA[pinnedCountry]) : null;
    if(one){
      said = pinnedCountry + ': ' + one.text + '.' + (one.state ? ' ' + mode.text[one.state][1] : '');
      if(mode.kind === 'quant' && known(one.value)){
        var place = 1 + have.filter(function(r){ return r.value > one.value; }).length, tied = have.filter(function(r){ return r.value === one.value; }).length > 1;
        said += ' It ranks ' + (tied ? 'equal ' : '') + place + ' of ' + have.length + ' countries with a value.';
      }
    } else if(!have.length){ said = 'No country has a value for this indicator.'; }
    else if(mode.kind === 'quant'){
      have.sort(function(a, b){ return b.value - a.value || a.name.localeCompare(b.name); });
      said = have.length + (have.length === 1 ? ' country has' : ' countries have') + ' a value. ' + (have.length === 1 ? have[0].name + ' has ' + have[0].text + '.' : 'The highest ' + 'are ' + have.slice(0, 3).map(function(r){ return r.name + ' (' + r.text + ')'; }).join(', ').replace(/, ([^,]*)$/, ' and $1') + '.');
    } else {
      said = Object.keys(mode.map).map(function(k){ var n = have.filter(function(r){ return r.text === mode.map[k].label; }).length; return n ? mode.map[k].label + ': ' + n : ''; }).filter(Boolean).join('. ') + '.';
    }
    host.innerHTML = '<b>' + esc(mode.ask) + '</b> ' + esc(said) + ' <span class="source-note">' + esc(mode.read) + (mode.partial ? ' ' + esc(mode.partial) : '') + '</span>';
  }

  // The same readings, in order. Only quantities are ranked. Equal values share a rank, and a missing value has none.
  function rank(mode){
    var host = document.getElementById('ccs-ranking'); if(!host) return;
    var rows = Object.keys(DATA).sort().map(function(name){ var r = reading(mode, DATA[name]); r.name = name; return r; });
    function pick(r){ return '<button type="button" class="linkbtn" data-name="' + esc(r.name) + '"' + (r.name === pinnedCountry ? ' aria-current="true"' : '') + '>' + esc(r.name) + '</button>'; }
    var have = rows.filter(function(r){ return !r.state; }), without = rows.filter(function(r){ return r.state; }), h = '';
    if(mode.kind === 'quant'){
      have.sort(function(a, b){ return b.value - a.value || a.name.localeCompare(b.name); });
      var max = have.length ? have[0].value : 1;
      var line = function(r){
        var place = 1 + have.filter(function(x){ return x.value > r.value; }).length, tied = have.filter(function(x){ return x.value === r.value; }).length > 1;
        return '<li' + (r.name === pinnedCountry ? ' class="on"' : '') + '><span class="place"' + (tied ? ' title="Equal rank"' : '') + '>' + (tied ? '=' : '') + place + '</span>' + pick(r) + '<div class="track"><i style="width:' + (100 * r.value / max).toFixed(2) + '%"></i><span>' + esc(r.text) + '</span></div></li>';
      };
      h += '<ol class="rank">' + have.slice(0, 15).map(line).join('') + '</ol>';
      if(have.length > 15) h += '<details' + (have.slice(15).some(function(r){ return r.name === pinnedCountry; }) ? ' open' : '') + '><summary>' + (have.length - 15) + ' more countries with a value</summary><ol class="rank">' + have.slice(15).map(line).join('') + '</ol></details>';
      h += '<p class="source-note">Bars start at zero. Equal values share a rank, marked “=”.</p>';
    } else {
      h += '<p>This indicator is a category and not a quantity, so countries are grouped and not ranked.</p>';
      Object.keys(mode.map).forEach(function(k){
        var group = have.filter(function(r){ return r.text === mode.map[k].label; });
        if(group.length) h += '<div class="group"><h4><span class="sw" style="background:' + mode.map[k].color + '"></span>' + esc(mode.map[k].label) + ' (' + group.length + ')</h4><p>' + group.map(pick).join(' ') + '</p></div>';
      });
    }
    if(without.length){
      h += '<details><summary>' + without.length + ' countries without a value</summary>';
      ['zero','unpublished','outside','inapplicable'].forEach(function(k){
        var group = without.filter(function(r){ return r.state === k; });
        if(group.length) h += '<p><b>' + esc(mode.text[k][0]) + '</b> (' + group.length + '). ' + esc(mode.text[k][1]) + '</p><p>' + group.map(pick).join(' ') + '</p>';
      });
      h += '</details>';
    }
    h += '<p class="source-note">' + (mode.partial ? esc(mode.partial) + ' ' : '') + 'Source: ' + esc(mode.source) + '</p>';
    host.innerHTML = h;
  }

  // The same values as the map, for every country in the data, in a table that can be sorted.
  var box = document.getElementById('ccs-country-list'), order = {key:'value', down:true}, shownMode = null;
  function list(mode){
    shownMode = mode;
    var rows = Object.keys(DATA).map(function(name){ var r = reading(mode, DATA[name]); return {name:name, text:r.text, value:known(r.value) ? r.value : null, state:r.state}; });
    var have = rows.filter(function(r){ return !r.state; }).length;
    var leg = document.querySelector('.maplegend');
    if(leg) leg.insertAdjacentHTML('beforeend', '<span class="wide">' + have + ' of the ' + rows.length + ' countries in these datasets have a value for this measure.</span>');
    if(!box) return;
    rows.sort(function(a, b){
      if(order.key === 'value'){
        // Countries without a value always follow those with one.
        if(!a.state !== !b.state) return a.state ? 1 : -1;
        var d = a.value !== null && b.value !== null ? a.value - b.value : a.text.localeCompare(b.text);
        if(d) return order.down ? -d : d;
        return a.name.localeCompare(b.name);
      }
      return order.down ? b.name.localeCompare(a.name) : a.name.localeCompare(b.name);
    });
    box.querySelector('caption').textContent = mode.title;
    box.querySelector('tbody').innerHTML = rows.map(function(r){
      return '<tr><td><button type="button" class="linkbtn" data-name="' + esc(r.name) + '">' + esc(r.name) + '</button></td><td class="num">' + esc(r.text) + '</td></tr>';
    }).join('');
    [].slice.call(box.querySelectorAll('[data-sort]')).forEach(function(b){
      b.parentNode.setAttribute('aria-sort', b.getAttribute('data-sort') === order.key ? (order.down ? 'descending' : 'ascending') : 'none');
    });
  }
  if(box) box.addEventListener('click', function(e){
    var s = e.target.closest('[data-sort]'), pick = e.target.closest('[data-name]');
    if(s){
      var key = s.getAttribute('data-sort');
      order = {key:key, down: order.key === key ? !order.down : key === 'value'};
      list(shownMode); 
    }
    if(pick) openProfile(pick.getAttribute('data-name'));
  });
  var ranking = document.getElementById('ccs-ranking');
  if(ranking) ranking.addEventListener('click', function(e){ var pick = e.target.closest('[data-name]'); if(pick) openProfile(pick.getAttribute('data-name')); });

  // Marks a figure the latest report does not give, so an older one is shown.
  function older(edition){
    return edition && edition !== ED.facilities ? ' (' + edition + ' report)' : '';
  }

  function row(label, value){
    return '<div class="cc-row"><span>'+esc(label)+'</span><b>'+esc(value)+'</b></div>';
  }
  function none(text){ return '<div class="cc-none">'+esc(text)+'</div>'; }
  function part(title, body){ return '<div class="cc-sec"><div class="cc-hd">'+esc(title)+'</div>'+body+'</div>'; }

  function showCountry(name, isPinned){
    var d = DATA[name];
    if(!d || !card) return;
    var h = isPinned
      ? '<button type="button" class="cc-unpin linkbtn">Return to the worldwide summary</button>'
      : '';
    if(isPinned) h += '<button type="button" class="btn cc-profile" data-name="' + esc(d.name) + '">Open the full profile</button>';
    h += '<div class="cc-name">'+esc(d.name)+'</div><div class="cc-region">'+esc(d.region)+'</div>';
    var n = d.news || {}, g = d.gccsi || {}, f = d.funding || {}, r = d.register || {};

    var b = '';
    if(known(g.operating))      b += row('Operating CCS facilities', g.operating);
    if(known(g.construction))   b += row('Facilities under construction', g.construction);
    if(known(g.capacity_mtpa))  b += row('Annual operating capture capacity', fmtTonnes(g.capacity_mtpa, true));
    else if(g.operating > 0)    b += row('Annual operating capture capacity', 'Not published');
    if(g.policy_status && POL[g.policy_status]) b += row('National CCS policy status' + older(ED.policy), POL[g.policy_status].label);
    h += part('Global CCS Institute, ' + ED.facilities, b || none('No operating or construction-stage facility listed.'));
    if(get(d, 'iea.planned')) h += part('International Energy Agency, ' + IEA, row('Planned capture entries', d.iea.planned));
    if((d.prices || []).length) h += part('Carbon prices and incentives', d.prices.map(function(p){
      return '<div class="cc-proj"><div class="cc-proj-n">' + esc(p.measure) + '</div>' + row(p.type, p.value) + '<div class="cc-proj-m">Applies to: ' + esc(p.applies_to) + ', ' + esc(p.jurisdiction) +
        (p.storage ? '<br>Treatment of stored CO₂: ' + esc(p.storage) : '') + (p.note ? '<br>' + esc(p.note) : '') + '<br>Source: ' + esc(p.source) + '</div></div>';
    }).join('') + none((d.prices.length > 1 ? 'These instruments can overlap and are not added. ' : '') + 'A carbon price is not the income of a CCS project.'));

    b = '';
    if(r.projects){
      b += row('Recorded storage, ' + LONDON.start + '–' + LONDON.end, fmtTonnes(r.cumulative_mt));
      b += row('Entries in the register', r.projects);
      r.names.slice(0, 5).forEach(function(x){
        b += '<div class="cc-proj"><div class="cc-proj-n">'+esc(x[0])+'</div><div class="cc-proj-m">'+esc(fmtTonnes(x[1]))+'</div></div>';
      });
      if(r.names.length > 5) b += '<div class="cc-proj-m">and ' + (r.names.length - 5) + ' more</div>';
    }
    h += part('CO₂ storage, London Register ' + LONDON.edition, b || none('The register contains no project in this country.'));

    b = '';
    if(programmes(d).length){
      b += row('Separate limits for CCS', known(f.dedicated_aud) ? 'Up to ' + fmtAud(f.dedicated_aud) : 'None that can be added');
      b += row('Limits covering other technologies too', known(f.whole_aud) ? 'Up to ' + fmtAud(f.whole_aud) : 'None');
      programmes(d).forEach(function(p){
        b += '<div class="cc-proj"><div class="cc-proj-n">'+esc(p.name)+'</div><div class="cc-proj-m">'+esc(p.size)+'<br>'
          + esc(p.part_of ? 'Included in ' + p.part_of : p.group) + (p.note ? '<br>' + esc(p.note) : '');
        (p.decisions || []).forEach(function(x){ b += '<br>' + esc(x[1] + ': ' + x[0] + '. ' + x[2]); });
        b += '</div></div>';
      });
      b += none('Payments are not published for most programmes. The funding section gives sources.');
    }
    h += part('Government funding programmes', b || none('CO2CRC does not track a programme in this country.'));

    b = '';
    if(known(n.developments) && n.developments > 0){
      b += row('Source records', n.developments);
      b += row('Government announcements for CCS', known(n.public_aud) ? fmtAud(n.public_aud) : 'No amount recorded');
      if(known(n.mixed_aud)) b += row('Announcements covering several technologies', fmtAud(n.mixed_aud));
      b += row('Private investment and loans', known(n.private_aud) ? fmtAud(n.private_aud) : 'No amount recorded');
      b += row('Estimated project costs', known(n.capex_aud) ? fmtAud(n.capex_aud) : 'No amount recorded');
    }
    h += part('CO2CRC monitoring, ' + PERIOD, b || none('No relevant development was identified in the sources monitored.'));

    if(!isPinned){
      h += '<div class="cc-hint">Select the country to keep this summary open.</div>';
    }
    card.innerHTML = h;
    card.classList.toggle('pinned', !!isPinned);
    if(isPinned) card.scrollTop = 0;
  }

  var defaultCard = card ? card.innerHTML : '';
  var take = document.getElementById('ccs-list-export');
  if(take) take.addEventListener('click', function(){
    var mode = shownMode, head = [['Country', mode.title, 'Unit', 'Note', 'Period or edition', 'Source']];
    var unit = {aud:'Australian dollars', mtpa:'Million tonnes a year', mt:'Million tonnes', count:mode.many || ''}[mode.unit] || 'Category';
    Object.keys(DATA).sort().forEach(function(n){ var x = reading(mode, DATA[n]); head.push([n, x.state ? '' : (known(x.value) ? x.value : x.text), unit, x.state ? x.text : '', mode.when, mode.source]); });
    window.co2crcDownload('co2crc-countries-' + active + '.csv', head);
  });
  var pinnedCountry = null;

  function unpin(){
    if(view === 'profile') show('map', false);
    pinnedCountry = null;
    if(card){ card.innerHTML = defaultCard; card.classList.remove('pinned'); }
    if(select) select.value = '';
    if(search) search.value = '';
    map.querySelectorAll('.hot').forEach(function(e){ e.classList.remove('hot'); });
    showProfile(null); if(shownMode) rank(shownMode); remember(false);
  }

  // Three views of one selection. The address holds the country, the view and the indicator, so it can be shared or saved.
  var active = 'operating', view = 'map', quiet = false, tabs = document.getElementById('ccs-views'), measure = document.getElementById('ccs-measure');
  var shelf = document.getElementById('country-profiles'), stage = document.getElementById('ccs-profile'), empty = document.getElementById('ccs-profile-empty');
  function slug(n){ return n.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  function address(){ return '#map/' + (pinnedCountry ? slug(pinnedCountry) : 'world') + '/' + view + '/' + active; }
  function remember(push){
    if(quiet || location.hash === address()) return;
    try { history[push ? 'pushState' : 'replaceState'](history.state, '', address()); } catch(err) {}
  }
  function showProfile(name){
    if(!stage) return;
    while(stage.firstChild) shelf.appendChild(stage.firstChild);
    var article = name && document.getElementById('country-' + slug(name));
    if(article) stage.appendChild(article);
    empty.hidden = !!article;
  }
  function show(name, push){
    view = name;
    if(tabs) [].slice.call(tabs.children).forEach(function(b){ var on = b.getAttribute('data-view') === name; b.setAttribute('aria-selected', on ? 'true' : 'false'); b.tabIndex = on ? 0 : -1; });
    ['map','ranking','profile'].forEach(function(v){ var el = document.getElementById('ccs-view-' + v); if(el) el.hidden = v !== name; });
    document.getElementById('ccs-active').hidden = name === 'profile';
    remember(push);
  }
  function openProfile(name){
    pin(name); show('profile', true);
    var h = stage.querySelector('h3'); if(h){ h.focus({preventScroll:true}); document.getElementById('ccs-view-profile').scrollIntoView({block:'start'}); }
  }
  // An address such as #map/australia/ranking/capacity sets all three. Unknown parts are ignored.
  function follow(){
    var parts = []; try { parts = decodeURIComponent(location.hash).split('/'); } catch(err) {}
    if(parts[0] !== '#map' || parts.length < 2) return;
    quiet = true;
    var name = Object.keys(DATA).filter(function(n){ return slug(n) === parts[1]; })[0];
    var b = MODES[parts[3]] && host.querySelector('[data-mode="' + parts[3] + '"]'); if(b) choose(b);
    if(name) pin(name); else if(pinnedCountry) unpin();
    show(['map','ranking','profile'].indexOf(parts[2]) >= 0 ? parts[2] : name ? 'profile' : 'map', false);
    quiet = false;
    document.getElementById(view === 'profile' ? 'ccs-view-profile' : 'map').scrollIntoView({behavior:'instant', block:'start'});
  }

  // Where the reader was before choosing a country, so that closing it returns there.
  var origin = null;
  function leave(){ var back = origin; origin = null; unpin(); if(back && document.contains(back)) back.focus(); }

  function pin(name, from){
    if(!DATA[name]) return;
    pinnedCountry = name;
    if(from) origin = from;
    if(select) select.value = name;
    showCountry(name, true); showProfile(name); if(shownMode) rank(shownMode); remember(false);
    map.querySelectorAll('.hot').forEach(function(e){ e.classList.remove('hot'); });
    map.querySelectorAll('[data-country]').forEach(function(e){
      if(e.getAttribute('data-country') === name) e.classList.add('hot');
    });
  }

  shapes.forEach(function(el){
    el.addEventListener('mouseenter', function(){
      // A pinned card stays put — otherwise it is impossible to reach its
      // scrollbar without the pointer leaving the country and wiping it.
      if(!pinnedCountry) showCountry(el.getAttribute('data-country'));
    });
    el.addEventListener('click', function(e){
      e.stopPropagation();
      var name = el.getAttribute('data-country');
      if(pinnedCountry === name){ unpin(); } else { pin(name); }
    });
  });

  map.addEventListener('mouseleave', function(){
    if(!pinnedCountry && card) card.innerHTML = defaultCard;
  });
  // Clicking empty ocean, or Escape, releases the pin.
  map.addEventListener('click', function(){ if(pinnedCountry) unpin(); });
  document.addEventListener('keydown', function(e){
    if(e.key === 'Escape' && pinnedCountry && !document.querySelector('.navall[open]')) leave();
  });
  if(card){
    card.addEventListener('click', function(e){
      var full = e.target.closest('.cc-profile'); if(full){ openProfile(full.getAttribute('data-name')); return; }
      if(e.target.closest('.cc-unpin')){ if(!origin) origin = select; leave(); }
    });
  }

  // The map is one stop for the Tab key. Arrow keys move between countries in alphabetical order.
  var stops = [].slice.call(map.querySelectorAll('.cshape.has-data')).sort(function(a, b){
    return a.getAttribute('data-country').localeCompare(b.getAttribute('data-country')); });
  stops.forEach(function(el, i){
    el.setAttribute('role', 'button'); el.setAttribute('tabindex', i ? '-1' : '0');
    el.addEventListener('keydown', function(e){
      var step = {ArrowRight:1, ArrowDown:1, ArrowLeft:-1, ArrowUp:-1}[e.key];
      if(step){
        e.preventDefault();
        var to = stops[(i + step + stops.length) % stops.length];
        el.setAttribute('tabindex', '-1'); to.setAttribute('tabindex', '0'); to.focus();
        if(!pinnedCountry) showCountry(to.getAttribute('data-country'));
      } else if(e.key === 'Enter' || e.key === ' '){ e.preventDefault(); pin(el.getAttribute('data-country'), el); }
    });
  });

  var search = document.getElementById('ccs-country-search'), message = document.getElementById('ccs-map-message');
  if(search){
    var names = document.getElementById('ccs-country-names');
    Object.keys(DATA).sort().forEach(function(name){ var o = document.createElement('option'); o.value = name; names.appendChild(o); });
    var look = function(final){
      var q = search.value.trim().toLowerCase(), all = Object.keys(DATA).sort();
      if(!q){ message.textContent = ''; return; }
      var hits = all.filter(function(n){ return n.toLowerCase() === q; });
      if(!hits.length && final) hits = all.filter(function(n){ return n.toLowerCase().indexOf(q) >= 0; });
      if(hits.length){ var typed = search.value; pin(hits[0], search); search.value = final ? hits[0] : typed; message.textContent = hits[0] + ' is selected.'; }
      else message.textContent = final ? 'No country in these datasets matches “' + search.value + '”.' : '';
    };
    search.addEventListener('input', function(){ look(false); });
    // Leaving the box after a choice must not make the same choice again.
    search.addEventListener('change', function(){ if(search.value !== pinnedCountry) look(true); });
    search.addEventListener('keydown', function(e){ if(e.key === 'Enter'){ e.preventDefault(); look(true); } });
  }
  var reset = document.getElementById('ccs-map-reset');
  if(reset) reset.addEventListener('click', function(){ origin = null; unpin(); message.textContent = 'The map shows the worldwide summary.'; choose(first); });

  // The list gives keyboard and screen-reader users the same country details as the map.
  if(select){
    Object.keys(DATA).sort().forEach(function(name){ select.add(new Option(name, name)); });
    select.addEventListener('change', function(){ if(select.value) pin(select.value, select); else unpin(); });
  }

  function choose(b){
    [].slice.call(host.querySelectorAll('.pill')).forEach(function(p){
      p.classList.toggle('active', p === b);
      p.setAttribute('aria-pressed', p === b ? 'true' : 'false');
    });
    paint(b.getAttribute('data-mode'));
  }
  host.addEventListener('click', function(e){
    var b = e.target.closest('.pill'); if(b) choose(b);
  });

  var first = host.querySelector('[data-mode="operating"]') || host.querySelector('.pill');
  if(measure){
    [].slice.call(host.querySelectorAll('.pillgroup')).forEach(function(g){
      var set = document.createElement('optgroup'); set.label = g.querySelector('.pillgrouphd').textContent;
      [].slice.call(g.querySelectorAll('.pill')).forEach(function(b){ set.appendChild(new Option(b.textContent, b.getAttribute('data-mode'))); });
      measure.appendChild(set);
    });
    measure.addEventListener('change', function(){ choose(host.querySelector('[data-mode="' + measure.value + '"]')); remember(false); });
  }
  host.addEventListener('click', function(e){ if(e.target.closest('.pill')) remember(false); });
  if(tabs){
    tabs.hidden = false; shelf.hidden = true;
    tabs.addEventListener('click', function(e){ var b = e.target.closest('[data-view]'); if(b) show(b.getAttribute('data-view'), true); });
    tabs.addEventListener('keydown', function(e){
      var all = [].slice.call(tabs.children), at = all.indexOf(document.activeElement), to = {ArrowRight:at + 1, ArrowLeft:at - 1, Home:0, End:all.length - 1}[e.key];
      if(at < 0 || to === undefined) return;
      e.preventDefault(); to = all[(to + all.length) % all.length]; to.focus(); show(to.getAttribute('data-view'), true);
    });
  }
  var back = document.getElementById('ccs-profile-back');
  if(back) back.addEventListener('click', function(){ show('map', true); document.getElementById('ccs-tab-map').focus({preventScroll:true}); document.getElementById('ccs-views').scrollIntoView({block:'start'}); });
  quiet = true; show('map', false);
  if(first) choose(first);
  quiet = false;
  window.addEventListener('hashchange', follow); window.addEventListener('popstate', follow); follow();
})();
</script>""")
    A('</div>')
    return "".join(P)


# The published styles, colours and map legend all come from scripts/dashboard_design.py.
STYLE = ""


def main():
    snapshot = None
    if "--snapshot" in sys.argv:
        i = sys.argv.index("--snapshot")
        if i + 1 < len(sys.argv):
            snapshot = sys.argv[i + 1]

    build_dt = _curation.as_of()
    fx, fx_asof = load_fx(build_dt)
    # Worked out for this edition date, from evidence that existed on it.
    from build_reliability_model import compute
    built = compute(build_dt)
    if snapshot and build_dt < datasets_added(built["summary"]):
        raise SystemExit(f"No snapshot written: the edition of {build_dt} is older than the international datasets now in use, "
                         "so it would not be a true copy of that edition. Build without --snapshot to look at it.")
    fresh, radar, stats = built["fresh"], built["radar"], built["summary"]["legacy_load_stats"]
    ref = load_reference()
    sref = load_storage_baseline()
    ref_countries = load_reference_countries()
    gccsi_baseline = load_gccsi_baseline()
    sites = _curation.read_rows("register-sites.csv")
    fprog = {"programmes": built["programmes"], "decisions": built["decisions"]}
    body = render(fresh, radar, stats, fx, fx_asof, build_dt, ref, sref,
                  ref_countries, sites, fprog, gccsi_baseline, load_london_register(), load_iea(), load_carbon_prices(build_dt))
    # The evidence index is written beside the page it describes, so a trial build elsewhere never changes the project.
    body = upgrade_body(body, fresh, build_dt, built, os.path.join(os.path.dirname(OUT_HTML), "data", "model"))
    # `body` is: <title>…<style>…</style> + <div class="wrap">…</div>. Split the head
    # material from the body content at the wrap div to assemble a valid document.
    page = ("<!doctype html><html lang=en><head><meta charset=utf-8>"
            "<meta name=viewport content=\"width=device-width,initial-scale=1\">"
            + body + "</body></html>").replace(
                '<div class="wrap">', '</head><body><div class="wrap">', 1)

    os.makedirs(os.path.dirname(OUT_HTML), exist_ok=True)
    with open(OUT_HTML + ".new", "w", encoding="utf-8") as f:
        f.write(page)
    os.replace(OUT_HTML + ".new", OUT_HTML)  # a build that stops half-way leaves the last page whole
    print(f"Wrote {OUT_HTML}")
    print(f"  {stats['fresh']} fresh items · {stats['radar']} radar · "
          f"{stats['dropped_dupes']} dupes merged")

    if snapshot:
        os.makedirs(SNAP_DIR, exist_ok=True)
        snap_path = os.path.join(SNAP_DIR, f"{snapshot}.html")
        with open(snap_path, "w", encoding="utf-8") as f:
            f.write(page)
        print(f"Wrote snapshot {snap_path}")


if __name__ == "__main__":
    main()
