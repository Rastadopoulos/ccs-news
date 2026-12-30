#!/usr/bin/env python3
"""How the published page looks and behaves: colours, type, tables, charts, citations and the page script.

The page, the map, its legend and the printed brief all take their colours from TOKENS. Change a colour there and
nowhere else. The rules are explained in dashboard/EDITORIAL_STYLE_GUIDE.md, section 10.
"""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path

import dashboard_editorial as ed
from dashboard_editorial import as_number, esc

LOGO = Path(__file__).resolve().parent.parent / "dashboard" / "assets" / "co2crc-logo.svg"

BLUE, BURGUNDY, TEAL, CORAL, SLATE, GREY, PALE, INK = "#00629B", "#A81D38", "#0095A5", "#F3776C", "#44546A", "#97989A", "#F2F2F2", "#172632"
# Steps of the corporate blue, light to dark, for amounts on the map.
BLUES = ("#D6E6F0", "#A6CAE0", "#6BA5C9", "#2B7CAE", "#004A75")
STORAGE_COLOUR = {"dedicated": BLUE, "associated": CORAL, "eor": TEAL}
# Countries without a value. Each state also has its own wording in the legend.
ZERO, OUTSIDE = "#FFFFFF", "#DCDDDF"

TOKENS = (f":root{{--blue:{BLUE};--burgundy:{BURGUNDY};--teal:{TEAL};--coral:{CORAL};--slate:{SLATE};--grey:{GREY};--pale:{PALE};--ink:{INK};"
          "--white:#FFFFFF;--rule:#D3D5D8;--tint:#E8F1F6;--sans:\"Arial Nova\",Arial,Helvetica,sans-serif}")

CSS = "<style>" + TOKENS + """
*{box-sizing:border-box}
html{-webkit-text-size-adjust:100%;scroll-padding-top:4.5rem}
body{margin:0;background:var(--white);color:var(--ink);font:1.0625rem/1.5 var(--sans);font-variant-numeric:tabular-nums;overflow-wrap:break-word}
.wrap{max-width:75rem;margin:0 auto;padding:1.5rem 1.5rem 4rem}
a{color:var(--blue);text-underline-offset:.15em}
a:hover{text-decoration-thickness:2px}
:focus-visible{outline:3px solid var(--burgundy);outline-offset:2px;border-radius:2px}
[hidden]{display:none!important}
p{margin:0 0 1rem}
.wrap p,.wrap li,.wrap dd{max-width:72ch}
h1,h2,h3,h4{color:var(--ink);line-height:1.2;text-wrap:balance}
h2{font-size:1.75rem;margin:3rem 0 1rem;padding-top:1.5rem;border-top:3px solid var(--blue)}
h3{font-size:1.25rem;margin:2.25rem 0 .75rem}
h4{font-size:1rem;margin:0}
.sectionlead{font-size:1.125rem}
.source-note{font-size:.875rem;color:var(--slate);font-weight:400}
.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
.skip{position:absolute;left:1rem;top:-5rem;z-index:100;background:var(--blue);color:var(--white);padding:.75rem 1rem;font-weight:700}
.skip:focus{top:.5rem}
.wrap button,.wrap select,.wrap input,.wrap textarea{font:inherit;font-size:1rem;color:inherit}
.btn,.export,.cite{min-height:2.75rem;padding:.5rem 1rem;border:1px solid var(--blue);border-radius:3px;background:var(--white);color:var(--blue)!important;font-weight:700!important;cursor:pointer}
.btn:hover,.export:hover,.cite:hover{background:var(--tint)}
.btn:disabled{border-color:var(--grey);color:var(--slate)!important;cursor:default;background:var(--white)}
.primary{background:var(--blue);color:var(--white)!important}
.primary:hover{background:#004A75}

.masthead{display:flex;align-items:center;justify-content:space-between;gap:1rem;margin-bottom:1.25rem}
.logo{display:block;height:3.5rem;width:auto}
.edition{display:flex;align-items:center;gap:1.25rem;text-align:right}
.edition p{margin:0;font-size:.9375rem;color:var(--slate)}
.rheader{padding:0 0 1rem;border-bottom:3px solid var(--blue)}
.rheader h1{font-size:2.5rem;letter-spacing:-.01em;margin:0;max-width:22ch}
.rsub{font-size:1.125rem;color:var(--slate);margin:.5rem 0 0}

.sectionnav{position:sticky;top:0;z-index:60;display:flex;align-items:center;gap:.25rem 1.5rem;margin-bottom:1.5rem;background:var(--white);border-bottom:1px solid var(--rule);font-size:.9375rem}
.sectionnav a,.navall summary{display:flex;align-items:center;min-height:2.75rem;padding:.25rem .125rem;font-weight:700}
.wrap .navnow{flex:1;min-width:0;max-width:none;margin:0;color:var(--slate);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.navall summary{cursor:pointer;color:var(--blue);list-style:none}
.navall summary::-webkit-details-marker{display:none}
.navall summary:after{content:"";width:.5rem;height:.5rem;margin:-.25rem 0 0 .5rem;border:solid var(--blue);border-width:0 2px 2px 0;transform:rotate(45deg)}
.navall[open] summary:after{margin-top:.25rem;transform:rotate(225deg)}
.navpanel{position:absolute;left:0;right:0;top:100%;display:grid;grid-template-columns:repeat(4,1fr);gap:1rem 2rem;padding:1.25rem;background:var(--white);border:1px solid var(--grey);border-top:0;max-height:calc(100vh - 4rem);overflow:auto}
.navpanel h2{font-size:.9375rem;margin:0 0 .25rem;padding:0 0 .25rem;border:0;border-bottom:1px solid var(--rule);color:var(--slate)}
.navpanel ul{list-style:none;margin:0;padding:0}
.navpanel a{font-weight:400}
.navpanel a[aria-current]{font-weight:700;color:var(--ink)}

.lead{display:grid;grid-template-columns:55fr 45fr;gap:2.5rem;align-items:center;padding:.5rem 0 2rem}
.lead h2{font-size:1.875rem;margin:.25rem 0 .75rem;padding:0;border:0;max-width:30ch}
.lead>*,.cards>*,.multiples>*{min-width:0}
.kicker{margin:0!important;font-size:.9375rem;font-weight:700;color:var(--burgundy)}
.lead .more{margin:0}
.chart{margin:0 0 1rem}
.chart figcaption b{display:block;font-size:1rem}
.chart figcaption span{display:block;font-size:.875rem;color:var(--slate);margin-bottom:.75rem;max-width:72ch}
.hbar{margin:0 0 1rem}
.hbar p{display:flex;justify-content:space-between;gap:.25rem 1rem;margin:0 0 .25rem;max-width:none}
.hbar p span{color:var(--slate)}
.hbar b.change{font-size:1.25rem}
.track{position:relative;height:1.5rem;background:var(--pale)}
.bar{position:absolute;top:0;bottom:0;min-width:2px;background:var(--blue)}
.bar.second{background:var(--teal)}
.zero{position:absolute;top:-.25rem;bottom:-.25rem;width:2px;margin-left:-1px;background:var(--ink)}
.multiples{display:grid;grid-template-columns:repeat(3,1fr);gap:1.75rem 2rem;margin:0 0 1.5rem}
.multiple p{margin:0 0 .5rem;font-size:.875rem;color:var(--slate)}
.cols{display:flex;align-items:flex-end;gap:.25rem;height:9.5rem}
.col{flex:1 1 0;max-width:3.25rem;min-width:0;height:100%;display:flex;flex-direction:column;justify-content:flex-end;text-align:center;font-size:.875rem;line-height:1.3;white-space:nowrap}
.col i{display:block;margin:2px auto 0;width:min(1.5rem,72%);background:var(--blue);border-radius:3px 3px 0 0}
.col i.muted{background:repeating-linear-gradient(135deg,#6BA5C9 0 3px,var(--white) 3px 6px);border:1px solid var(--blue);border-bottom:0}
.col .none{color:var(--slate)}
.col small{display:block;font-size:.875rem;color:var(--slate);border-top:1px solid var(--grey);padding-top:.125rem;letter-spacing:-.02em}

.rkpis{display:grid;grid-template-columns:repeat(3,1fr);margin:0;border-top:1px solid var(--grey)}
.rkpi{padding:1.25rem 1.5rem 1rem;border-left:1px solid var(--rule)}
.rkpi:nth-of-type(3n+1){padding-left:0;border-left:0}
.rkv{display:block;font-size:1rem;font-weight:700;color:var(--ink);line-height:1.2}
.rkv b{font-size:2.25rem;color:var(--blue);letter-spacing:-.01em}
.rkl{display:block;font-weight:700;margin:.375rem 0 .25rem}
.rkd{margin:0 0 .5rem!important;font-size:.9375rem}
.rkb{display:block;font-size:.875rem;color:var(--slate)}
.rkpi:nth-of-type(n+4){grid-column:1/-1;display:grid;grid-template-columns:minmax(13rem,1fr) 2fr;column-gap:3rem;padding:1.25rem 0 1rem;border-left:0;border-top:1px solid var(--rule)}
.rkpi:nth-of-type(n+4) .rkv{grid-row:1/span 5}
.rkpi:nth-of-type(n+4)>:not(.rkv){grid-column:2}
.rkpi:nth-of-type(n+4) .rkl{margin-top:0}
.units{padding-top:1rem;margin-bottom:.75rem!important}
.assess{margin:2rem 0 0;padding:1.5rem 0 0;border-top:1px solid var(--grey)}
.assess h2{font-size:1.5rem;margin:0 0 .75rem;padding:0;border:0}
.assess ol,.also{padding-left:1.25rem;margin:0}
.assess li,.also li{margin:0 0 .75rem}

details>summary{cursor:pointer;font-weight:700;color:var(--blue)}
.wrap details:not(.citation-choice,.how,.navall,.rowmore){border-top:1px solid var(--rule);margin:0}
.wrap details:not(.citation-choice,.how,.navall,.rowmore)>summary{padding:.75rem 0;min-height:2.75rem}
.wrap details[open]:not(.citation-choice,.how,.navall,.rowmore){padding-bottom:1rem}
.citation-choice,.how{display:inline-block;vertical-align:top;margin:0 1.25rem .25rem 0;font-size:.9375rem;max-width:100%}
.citation-choice[open],.how[open]{display:block}
.citation-choice>summary,.how>summary{display:inline-flex;align-items:center;min-height:2.75rem;text-decoration:underline;text-underline-offset:.15em}
.citebar{display:flex;flex-wrap:wrap;gap:.5rem;margin:.25rem 0 1rem}
.citebar .citetext{flex:1 0 100%;width:100%;padding:.75rem;border:1px solid var(--grey);border-radius:3px;background:var(--white);font-size:.9375rem!important;resize:vertical}
.citemsg{flex:1 0 100%;font-size:.875rem;color:var(--slate)}
.citation{padding-left:1rem;border-left:3px solid var(--rule);overflow-wrap:anywhere}

.tablewrap{overflow-x:auto;margin:1rem 0;border-top:2px solid var(--ink);border-bottom:1px solid var(--grey)}
.rtbl{width:100%;border-collapse:collapse;font-size:.9375rem;line-height:1.4}
.wide .rtbl{min-width:66rem}
.rtbl caption{caption-side:top;text-align:left;font-weight:700;font-size:1rem;padding:.75rem 0 .5rem}
.rtbl th,.rtbl td{text-align:left;vertical-align:top;padding:.625rem 1rem .625rem 0;border-bottom:1px solid var(--rule)}
.rtbl thead th{color:var(--slate);font-size:.875rem;vertical-align:bottom;border-bottom:1px solid var(--grey)}
.rtbl .num{text-align:right}
.rtbl tr>*:last-child{padding-right:.25rem}
.rtbl tr.sub th{background:var(--pale);padding:.5rem .75rem}
.rtbl tfoot th,.rtbl tfoot td{border-top:2px solid var(--grey);font-weight:700}
.term{color:inherit;text-decoration:underline dotted}
.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:2rem;margin:1rem 0 1.5rem}
.cards.two{grid-template-columns:repeat(2,1fr)}
.devcard{border-top:2px solid var(--ink);padding-top:.75rem}
.devcard h3{margin:0 0 .5rem;font-size:1.125rem}
.devcard p{margin-bottom:.75rem;font-size:1rem}
.devcard .where{margin-bottom:.25rem;font-size:.875rem;color:var(--slate)}
.devcard .lbl{display:block;font-size:.875rem;font-weight:700;color:var(--slate)}
.devcard .src{font-size:.875rem;color:var(--slate)}
.covernote{padding-left:1rem;border-left:3px solid var(--rule);font-size:.9375rem}
.covernote.gap,.callout.bad,.warnnote{border-left:4px solid var(--burgundy);padding-left:1rem}
.chain{list-style:none;padding:0;margin:1rem 0;display:grid;grid-template-columns:repeat(4,1fr);gap:1rem 2rem;counter-reset:step}
.chain li{counter-increment:step;border-top:2px solid var(--blue);padding-top:.5rem;font-size:.9375rem}
.chain b{display:block}
.chain b:before{content:counter(step) ". "}
.defs{margin:0 0 1rem}
.defs dt{font-weight:700;margin-top:.75rem}
.defs dd{margin:0}
.defs dt:target,.defs dt:target+dd,span:target{background:var(--tint)}
.key{display:flex;flex-wrap:wrap;gap:.5rem 2rem;margin:0 0 1rem}
.key div{flex:1 1 20rem}
.three{display:grid;grid-template-columns:repeat(3,1fr)}
.key dt{font-weight:700}
.key dd{margin:0}
.find{display:block;max-width:26rem;font-size:.9375rem;font-weight:700;margin:0 0 1rem}
.find input,.filters input,.filters select,.mapselect select,.mapselect input{display:block;width:100%;min-height:2.75rem;margin-top:.25rem;padding:.5rem .625rem;border:1px solid var(--slate);border-radius:3px;background:var(--white);font-weight:400}

.filters{display:grid;grid-template-columns:repeat(4,1fr);gap:.75rem 1rem;align-items:end;padding:1rem;background:var(--pale)}
.filters label{font-size:.9375rem;font-weight:700;min-width:0}
.filters .search{grid-column:span 2}
.results{position:relative;display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem;padding:.75rem 0}
.archive-status{flex:1 1 16rem;font-size:1rem}
.active-filters{flex-basis:100%;margin:0;font-size:.9375rem;color:var(--slate)}
.pager{display:flex;flex-wrap:wrap;align-items:center;gap:.5rem 1rem;padding:.75rem 0}
.pager p{margin:0}
.pager label{margin-left:auto}
.pager select{min-height:2.75rem;margin-left:.25rem}
.empty{padding:1.5rem;background:var(--pale)}
.rowmore{display:none}

.pillgroups{display:grid;grid-template-columns:repeat(4,1fr);gap:1rem 1.5rem;margin:0 0 1rem}
.pillgrouphd{font-size:.875rem;font-weight:700;color:var(--slate);margin:0 0 .25rem}
.pillbar{display:flex;flex-direction:column;border-top:1px solid var(--rule)}
.pill{min-height:2.75rem;padding:.375rem .625rem;border:0;border-left:4px solid transparent;background:none;text-align:left;font-size:.9375rem!important;color:var(--blue)!important;cursor:pointer}
.pill:hover{background:var(--pale)}
.pill.active{border-left-color:var(--blue);background:var(--tint);color:var(--ink)!important;font-weight:700!important}
.maptools{display:flex;flex-wrap:wrap;align-items:end;gap:.75rem 1rem;margin:0 0 1rem}
.mapselect{flex:0 1 20rem;font-size:.9375rem;font-weight:700}
.maplayout{display:grid;grid-template-columns:minmax(0,1fr) 20rem;gap:2rem;align-items:start}
.mapwrap{min-width:0}
.worldmap{display:block;width:100%;height:auto}
.ocean{fill:var(--white)}
.cshape{stroke:var(--grey);stroke-width:.4}
.cshape.no-data{fill:url(#map-nodata)}
.cshape.has-data{fill:#DCDDDF;cursor:pointer}
.cshape.has-data:hover,.cshape.hot{stroke:var(--burgundy);stroke-width:1.8}
.cshape:focus{outline:0}
.cshape:focus-visible{stroke:var(--burgundy);stroke-width:2.4}
.microdot{fill:var(--white);stroke:var(--ink);stroke-width:1.4}
.pin{stroke:var(--white);stroke-width:1}
.marker{cursor:pointer}
.marker .hit{fill:transparent}
.marker:hover .pin,.marker:hover .microdot{stroke:var(--ink);stroke-width:1.8}
.leader{stroke:var(--slate);stroke-width:.7}
.truept{fill:var(--slate)}
.pin-dedicated{fill:var(--blue)}
.pin-associated{fill:var(--coral);stroke:var(--ink)}
.pin-eor{fill:var(--teal)}
.countrycard{border-top:3px solid var(--blue);padding:.75rem 0;font-size:.9375rem;max-height:40rem;overflow-y:auto}
.cc-name{font-size:1.25rem;font-weight:700}
.cc-region,.cc-none,.cc-proj-m,.cc-hint{color:var(--slate);font-size:.875rem}
.cc-sec{margin-top:.75rem;padding-top:.5rem;border-top:1px solid var(--rule)}
.cc-hd{font-weight:700;margin-bottom:.25rem}
.cc-row{display:flex;justify-content:space-between;gap:1rem;padding:.125rem 0}
.cc-row b{text-align:right}
.cc-proj{margin-top:.5rem;padding-left:.75rem;border-left:2px solid var(--rule)}
.cc-proj-n{font-weight:700}
.cc-hint{margin-top:.75rem}
.maplegend{display:flex;flex-wrap:wrap;gap:0 1.25rem;margin-top:1rem;font-size:.9375rem}
.maplegend>.wide,.maplegend>.leg-title{flex:1 0 100%}
.maplegend>span{display:flex;align-items:flex-start;margin:.375rem 0}
.maplegend .leg-title{font-weight:700;font-size:1rem}
.maplegend .sw{flex:none;width:1.25rem;height:1.25rem;margin:.0625rem .625rem 0 0;border:1px solid var(--grey);display:inline-block}
.mapsource{font-size:.875rem;color:var(--slate)}
.sortable button{border:0;background:none;padding:.5rem 0;min-height:2.75rem;font-weight:700!important;font-size:.875rem!important;color:var(--blue)!important;cursor:pointer;text-align:inherit}
.linkbtn{border:0;background:none;padding:.25rem 0;min-height:2.75rem;color:var(--blue)!important;text-decoration:underline;cursor:pointer;text-align:left}
.footer-note{margin-top:3rem!important;padding-top:1rem;border-top:3px solid var(--blue);font-size:.875rem;color:var(--slate)}
.printbrief{display:none}

@media(max-width:70rem){.pillgroups{grid-template-columns:repeat(2,1fr)}.filters{grid-template-columns:repeat(3,1fr)}.cards,.three{grid-template-columns:repeat(2,1fr)}}
@media(max-width:56rem){.lead,.maplayout{grid-template-columns:1fr;gap:1.5rem}.multiples{grid-template-columns:repeat(2,1fr)}.navpanel{grid-template-columns:repeat(2,1fr)}.chain{grid-template-columns:repeat(2,1fr)}.countrycard{max-height:none}
.rkpis{grid-template-columns:1fr}.rkpi,.rkpi:nth-of-type(n+4){display:grid;grid-template-columns:minmax(8.5rem,1fr) 2fr;column-gap:1.25rem;padding:1rem 0 .5rem;border-left:0;border-top:1px solid var(--rule)}.rkpi:first-of-type{border-top:0}.rkpi .rkv{grid-row:1/span 5}.rkpi>:not(.rkv){grid-column:2}.rkpi .rkl{margin-top:0}}
@media(max-width:40rem){
.wrap{padding:1rem 1rem 3rem}
.masthead{margin-bottom:.75rem}.logo{height:2.5rem}.edition{gap:.75rem}.edition p{font-size:.875rem}.edition .btn{padding:.375rem .625rem;font-size:.9375rem}
.rheader h1{font-size:1.625rem}.rsub{font-size:1rem}.rheader{padding-bottom:.75rem}
.sectionnav{margin-bottom:.75rem}.sectionnav>a{display:none}
.lead{padding:.25rem 0 1.25rem}.lead h2{font-size:1.5rem}
h2{font-size:1.5rem;margin-top:2.5rem}h3{font-size:1.125rem}.sectionlead{font-size:1.0625rem}
.multiples,.cards,.cards.two,.three,.chain,.navpanel{grid-template-columns:1fr}.pillgroups{gap:1rem .75rem}.pill{padding:.375rem .375rem}
.filters{grid-template-columns:1fr 1fr}.filters .search{grid-column:1/-1}
.rkpi,.rkpi:nth-of-type(n+4){grid-template-columns:7.25rem 1fr}.rkv b{font-size:1.875rem}.rkv{font-size:.9375rem}
.pager label{margin-left:0}
.cols{height:7.5rem}.rtbl caption{max-width:calc(100vw - 2rem)}.some .rtbl{min-width:36rem}.many .rtbl{min-width:48rem}.some caption:after,.many caption:after,.wide caption:after{content:" Scroll sideways to see every column.";display:block;font-weight:400;font-size:.875rem;color:var(--slate)}
#evidence-table,#evidence-table tbody{display:block}#evidence-table thead{display:none}
#evidence-table .evidence-row{display:grid;grid-template-columns:1fr;padding:.75rem 0;border-bottom:1px solid var(--grey)}
#evidence-table td{display:block;padding:.125rem 0;border:0}
#evidence-table td:nth-child(2){order:-1;font-weight:700}
.js #evidence-table .evidence-row:not(.open) .meta,.js #evidence-table .evidence-row:not(.open) td:nth-child(3){display:none}
.rowmore{display:block;grid-row:9}
}
@media(max-width:22rem){.filters{grid-template-columns:1fr}.edition p{display:none}}
@media(prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
@media print{
@page{size:A4;margin:14mm}
*{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font-size:10pt}.wrap{max-width:none;padding:0}
.rtbl caption:after{content:none!important}.some .rtbl,.many .rtbl{min-width:0}
.sectionnav,.filters,.results,.pager,.citation-choice,.how,.export,.btn,.skip,.maptools,.pillgroups,.find,.rowmore,.linkbtn{display:none!important}
.tablewrap{overflow:visible}.wide .rtbl{min-width:0}.rtbl{font-size:8pt}thead{display:table-header-group}tr,.rkpi,.devcard,.multiple,.hbar{break-inside:avoid}h2,h3{break-after:avoid}
.brief .wrap>:not(.printbrief){display:none!important}
.brief .printbrief{display:block}
.printbrief{font-size:9.5pt;line-height:1.35}
.printbrief .masthead{margin-bottom:3mm}.printbrief .logo{height:13mm}
.printbrief h1{font-size:17pt;margin:0 0 1mm}.printbrief h2{font-size:12.5pt;margin:4mm 0 1.5mm;padding:1.5mm 0 0;border-top:1pt solid var(--blue)}.printbrief h3{font-size:10pt;margin:0 0 .5mm}
.printbrief p,.printbrief li{max-width:none;margin:0 0 1.5mm}.printbrief .rtbl{font-size:9pt}.printbrief .rtbl th,.printbrief .rtbl td{padding:1mm 2mm 1mm 0}
.printbrief .tablewrap{margin:1mm 0}.printbrief .track{height:4.5mm}.printbrief .hbar{margin-bottom:2mm}.printbrief ol{padding-left:5mm;margin:0}.printbrief a{color:inherit;text-decoration:none}.printbrief sup{line-height:0}
}
</style>"""


def logo(alt: str = "CO2CRC") -> str:
    """The approved logo, unmodified. It is stored in the page so that the page works offline."""
    if not LOGO.exists():
        return f"<strong>{esc(alt)}</strong>"
    return f'<img class="logo" alt="{esc(alt)}" src="data:image/svg+xml;base64,{base64.b64encode(LOGO.read_bytes()).decode()}">'


def table(head: list[str], rows: list[list[str]], foot: list[str] | None = None,
          caption: str = "", numeric: tuple[int, ...] = (), wide: bool = False) -> str:
    """A labelled table. Cells are HTML; `numeric` columns are right-aligned.

    A row with one cell is a heading for the rows below it.
    """
    def cell(tag: str, i: int, value: str, scope: str = "") -> str:
        align = ' class="num"' if i in numeric else ""
        return f"<{tag}{scope}{align}>{value}</{tag}>"
    out = [f'<div class="tablewrap{" wide" if wide else " many" if len(head) > 4 else " some" if len(head) == 4 else ""}" tabindex="0" role="region" aria-label="{esc(re.sub("<[^>]+>", "", caption) or "Table")}"><table class="rtbl">']
    if caption:
        out.append(f"<caption>{caption}</caption>")
    out.append("<thead><tr>" + "".join(cell("th", i, h, ' scope="col"') for i, h in enumerate(head)) + "</tr></thead><tbody>")
    for row in rows:
        out.append(f'<tr class="sub"><th scope="colgroup" colspan="{len(head)}">{row[0]}</th></tr>' if len(row) == 1 else
                   "<tr>" + "".join(cell("td", i, v) for i, v in enumerate(row)) + "</tr>")
    out.append("</tbody>")
    if foot:
        out.append("<tfoot><tr>" + "".join(cell("th" if i == 0 else "td", i, v) for i, v in enumerate(foot)) + "</tr></tfoot>")
    return "".join(out) + "</table></div>"


def cite(c, item: str, sources: list[tuple[str, str]], note: str = "", label: str = "") -> str:
    """One control with two citations: this publication, and every source behind the figure."""
    named = label or f"Cite {item[:1].lower() + item[1:] if item[1:2].islower() else item}"
    return (f'<details class="citation-choice"><summary aria-label="{esc(named)}">Cite</summary><div class="citebar">'
            f'<button type="button" class="cite" data-cite="{esc(ed.citation(c.build_date, item))}">Cite this dashboard</button>'
            f'<button type="button" class="cite" data-cite="{esc(ed.evidence_citation(sources, note))}">Cite the underlying evidence</button></div></details>')


def how(text: str) -> str:
    return f'<details class="how"><summary>How this is measured</summary><p>{text}</p></details>'


def public_json(value: object) -> str:
    """JSON that cannot close the script element it is placed in."""
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def export(name: str, label: str, head: list[str], rows: list[list]) -> str:
    """A download button and its data. The page script adds the attribution and protects against formulas."""
    return (f'<p><button type="button" class="export" data-export="{esc(name)}">{esc(label)}</button></p>'
            f'<script type="application/json" id="{esc(name)}-data">{public_json([head, *rows])}</script>')


def change_bars(items: list[dict]) -> str:
    """Horizontal percentage changes on one scale that always includes zero. `change` is the unrounded ratio."""
    low, high = min(0.0, *(i["change"] for i in items)), max(0.0, *(i["change"] for i in items))
    span = (high - low) or 1.0
    zero = -100 * low / span
    out = []
    for n, i in enumerate(items):
        size = 100 * abs(i["change"]) / span
        left = zero if i["change"] >= 0 else zero - size
        out.append(f'<div class="hbar"><p><b>{esc(i["name"])}</b> <span>{esc(i["values"])}</span> <b class="change">{esc(signed(i["change"]))}</b></p>'
                   f'<div class="track" aria-hidden="true"><div class="bar{" second" if n else ""}" style="left:{left:.2f}%;width:{size:.2f}%"></div><div class="zero" style="left:{zero:.2f}%"></div></div></div>')
    return "".join(out)


def signed(change: float) -> str:
    text = f"{ed.rounded(100 * change, 0)}%"
    return text.replace("-", "−") if text.startswith("-") else "+" + text


def columns(marks: list[dict], top: float, name: str) -> str:
    """Columns from zero. A period without a figure keeps its place and is labelled, and is never drawn as zero."""
    out = []
    for m in marks:
        value = as_number(m["value"])
        # The tallest column leaves room for its value and its period.
        bar = "" if value is None else f'<i{" class=" + chr(34) + "muted" + chr(34) if m["muted"] else ""} style="height:{70 * max(value, 0) / top:.2f}%"></i>'
        out.append(f'<div class="col" title="{esc(m["title"])}"><span{" class=" + chr(34) + "none" + chr(34) if value is None else ""}>{esc(m["text"])}</span>{bar}<small>{esc(m["label"])}</small></div>')
    said = "; ".join(m["title"] for m in marks)
    return f'<div class="cols" role="img" aria-label="{esc(name)}. {esc(said)}">{"".join(out)}</div>'


SECTIONS = (
    ("Overview", (("freshness", "About this edition"), ("changed", "Key developments"))),
    ("Deployment", (("deployment", "Deployment and storage"), ("australia", "Australia"), ("funding", "Funding and investment"), ("map", "World map"))),
    ("Policy and research", (("policy", "Policy"), ("technology", "Technology"), ("social", "Media and community"))),
    ("Evidence", (("evidence", "Source library"), ("methodology", "Methods"))),
)


def navigation() -> str:
    n, groups = 0, []
    for title, items in SECTIONS:
        links = []
        for anchor, label in items:
            n += 1
            links.append(f'<li><a href="#{anchor}">{n} · {esc(label)}</a></li>')
        groups.append(f"<div><h2>{esc(title)}</h2><ul>{''.join(links)}</ul></div>")
    return ('<nav class="sectionnav" aria-label="Sections"><p class="navnow"><span class="sr-only">Current section: </span><span id="nav-now">Overview</span></p>'
            '<a href="#australia">Australia</a><a href="#evidence">Source library</a><a href="#methodology">Methods</a>'
            f'<details class="navall"><summary>All sections</summary><div class="navpanel">{"".join(groups)}</div></details></nav>')


PAGE_SCRIPT = """<script>
document.documentElement.classList.add('js');
(function(){
  // A link to a definition or a note opens every panel that contains it.
  function reveal(){
    var id = '';
    try { id = decodeURIComponent((location.hash || '').slice(1)); } catch(err) {}
    var el = id && document.getElementById(id), opened = false;
    for(var box = el && el.closest('details'); box; box = box.parentElement && box.parentElement.closest('details')){
      if(!box.open){ box.open = true; opened = true; }
    }
    if(opened) el.scrollIntoView();
  }
  window.addEventListener('hashchange', reveal); reveal();

  var menu = document.querySelector('.navall'), summary = menu && menu.querySelector('summary');
  function closeMenu(refocus){ if(menu && menu.open){ menu.open = false; if(refocus) summary.focus(); } }
  document.addEventListener('keydown', function(e){ if(e.key === 'Escape') closeMenu(true); });
  var now = document.getElementById('nav-now');
  var links = menu ? [].slice.call(menu.querySelectorAll('.navpanel a')) : [];
  var heads = links.map(function(a){ return document.getElementById(a.getAttribute('href').slice(1)); });
  function locate(){
    var at = -1;
    heads.forEach(function(h, i){ if(h && h.getBoundingClientRect().top <= 120) at = i; });
    if(now) now.textContent = at < 0 ? 'Overview' : links[at].textContent;
    links.forEach(function(a, i){ if(i === at) a.setAttribute('aria-current', 'true'); else a.removeAttribute('aria-current'); });
  }
  window.addEventListener('scroll', locate, {passive:true}); locate();

  document.addEventListener('click', function(e){
    var link = e.target.closest('a[href^="#"]');
    if(link){
      if(menu && menu.contains(link)) closeMenu(false);
      if(link.getAttribute('href') === location.hash) reveal();
    } else if(menu && menu.open && !menu.contains(e.target)) closeMenu(false);
    var b = e.target.closest('.cite'); if(!b) return;
    // The text is always shown and selected, so it can be copied by hand
    // when the browser gives an offline file no clipboard access.
    var bar = b.parentNode, box = bar.querySelector('.citetext');
    if(!box){
      box = document.createElement('textarea');
      box.className = 'citetext'; box.readOnly = true;
      box.setAttribute('aria-label', 'Citation text');
      bar.appendChild(box);
      var note = document.createElement('span');
      note.className = 'citemsg'; note.setAttribute('role', 'status');
      box.insertAdjacentElement('afterend', note);
    }
    box.value = b.getAttribute('data-cite');
    box.rows = Math.min(12, 2 + box.value.split('\\n').length * 2);
    var msg = box.nextElementSibling;
    box.focus(); box.select();
    function manual(){
      var ok = false;
      try { ok = document.execCommand('copy'); } catch(err) {}
      msg.textContent = ok ? 'Citation copied.' : 'Select the text above and copy it.';
    }
    if(navigator.clipboard && navigator.clipboard.writeText){
      navigator.clipboard.writeText(box.value).then(function(){ msg.textContent = 'Citation copied.'; }, manual);
    } else manual();
  });

  // The short brief is a separate layout. The page returns to normal when printing ends or is cancelled.
  var print = document.getElementById('print-brief');
  if(print){
    print.hidden = false;
    print.addEventListener('click', function(){ document.documentElement.classList.add('brief'); window.print(); });
    window.addEventListener('afterprint', function(){
      if(document.documentElement.classList.contains('brief')){ document.documentElement.classList.remove('brief'); print.focus(); }
    });
  }

  var find = document.getElementById('revision-search');
  if(find) find.addEventListener('input', function(){
    var words = find.value.toLowerCase().split(/\\s+/).filter(Boolean), shown = 0;
    [].slice.call(document.querySelectorAll('#revisions tbody tr')).forEach(function(r){
      var text = r.textContent.toLowerCase();
      r.hidden = !words.every(function(w){ return text.indexOf(w) >= 0; }); if(!r.hidden) shown++;
    });
    document.getElementById('revision-count').textContent = shown + (shown === 1 ? ' correction shown.' : ' corrections shown.');
  });
})();
(function(){
  // Text that a spreadsheet could run as a formula is stored as plain text.
  function cell(v){
    v=String(v==null?'':v).replace(/\\s+/g,' ').trim();
    if(/^[=+\\-@]/.test(v)) v="'"+v;
    return '"'+v.replace(/"/g,'""')+'"';
  }
  function save(lines,name){
    var url=URL.createObjectURL(new Blob(['\\ufeff'+lines.join('\\r\\n')],{type:'text/csv;charset=utf-8'}));
    var a=document.createElement('a'); a.href=url; a.download=name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function(){URL.revokeObjectURL(url);},1000);
  }
  function line(values){ return values.map(cell).join(','); }
  [].slice.call(document.querySelectorAll('[data-export]')).forEach(function(b){
    b.addEventListener('click',function(){
      var name=b.getAttribute('data-export'), data=JSON.parse(document.getElementById(name+'-data').textContent);
      save(data.map(function(r,i){ return line(r.concat(i?'CO2CRC, __EDITION__ edition':'Compiled by')); }),'co2crc-ccs-'+name+'-__DATE__.csv');
    });
  });

  var filters=document.getElementById('evidence-filters'); if(!filters) return;
  var rows=[].slice.call(document.querySelectorAll('.evidence-row'));
  var count=document.getElementById('visible-count'), empty=document.getElementById('evidence-empty'), tableBox=document.getElementById('evidence-list');
  var pager=document.getElementById('evidence-pager'), size=document.getElementById('page-size'), where=document.getElementById('page-now');
  var previous=document.getElementById('page-previous'), next=document.getElementById('page-next'), active=document.getElementById('active-filters');
  var fields=[].slice.call(filters.querySelectorAll('select,input')), KEY='co2crc-library-__DATE__';
  var found=rows, page=0;
  var latest=rows.reduce(function(m,r){var d=r.dataset.date||'';return d>m?d:m;},'');
  function daysBetween(a,b){return Math.round((new Date(a+'T00:00:00Z')-new Date(b+'T00:00:00Z'))/86400000);}
  function isDefault(f){ return f.tagName==='SELECT' ? f.value==='all' : !f.value; }
  function remember(){
    var state={page:page,size:size.value}; fields.forEach(function(f){state[f.name]=f.value;});
    try { sessionStorage.setItem(KEY,JSON.stringify(state)); } catch(err) {}
  }
  function show(){
    var per=+size.value, pages=Math.max(1,Math.ceil(found.length/per));
    page=Math.min(Math.max(page,0),pages-1);
    var from=page*per, visible=found.slice(from,from+per);
    rows.forEach(function(r){r.hidden=true;});
    visible.forEach(function(r){
      r.hidden=false;
      if(!r.querySelector('.rowmore')){
        var b=document.createElement('button'); b.type='button'; b.className='rowmore linkbtn'; b.textContent='More about this record';
        b.setAttribute('aria-expanded','false');
        b.setAttribute('aria-label','More about this record: '+r.querySelector('.source-title').textContent);
        var holder=document.createElement('td'); holder.className='rowmore'; holder.appendChild(b); r.appendChild(holder);
      }
    });
    where.textContent=found.length ? 'Records '+(from+1).toLocaleString('en-AU')+' to '+(from+visible.length).toLocaleString('en-AU')+'. Page '+(page+1)+' of '+pages : '';
    previous.disabled=page===0; next.disabled=page>=pages-1;
    pager.hidden=!found.length; tableBox.hidden=!found.length; empty.hidden=!!found.length;
    remember();
  }
  function matching(){
    var values={}; fields.forEach(function(s){values[s.name]=s.value;});
    var words=(values.q||'').toLowerCase().split(/\\s+/).filter(Boolean);
    return rows.filter(function(r){
      if(values.time==='7 days'&&daysBetween(latest,r.dataset.date)>6) return false;
      if(values.time==='30 days'&&daysBetween(latest,r.dataset.date)>29) return false;
      if(values.time==='90 days'&&daysBetween(latest,r.dataset.date)>89) return false;
      if(values.region!=='all'&&r.dataset.region!==values.region&&(r.dataset.countries||'').split('|').indexOf(values.region)<0) return false;
      if(['lifecycle','sector','source'].some(function(k){return values[k]!=='all'&&r.dataset[k]!==values[k];})) return false;
      if(values.component!=='all'&&(r.dataset.component||'').split('|').indexOf(values.component)<0) return false;
      if(!words.length) return true;
      var text=r._text||(r._text=r.textContent.toLowerCase());
      return words.every(function(w){return text.indexOf(w)>=0;});
    });
  }
  function apply(keep){
    found=matching(); if(!keep) page=0;
    count.textContent=found.length.toLocaleString('en-AU');
    var used=fields.filter(function(f){return !isDefault(f);}).map(function(f){
      return f.closest('label').firstChild.textContent.trim()+': '+(f.tagName==='SELECT'?f.options[f.selectedIndex].text:f.value);
    });
    active.textContent=used.length ? 'Active filters. '+used.join('; ') : 'No filters are active.';
    show();
  }
  function clear(){ fields.forEach(function(f){ f.value=f.tagName==='SELECT'?'all':''; }); apply(); }
  function turn(step){ page+=step; show(); var top=document.getElementById('evidence-results'); top.scrollIntoView({block:'start'}); }
  filters.addEventListener('change',function(){apply();}); filters.addEventListener('input',function(){apply();});
  size.addEventListener('change',function(){page=0;show();});
  previous.addEventListener('click',function(){turn(-1);}); next.addEventListener('click',function(){turn(1);});
  document.getElementById('evidence-clear').addEventListener('click',clear);
  document.getElementById('evidence-clear-empty').addEventListener('click',function(){clear();fields[0].focus();});
  document.getElementById('evidence-table').addEventListener('click',function(e){
    var b=e.target.closest('button.rowmore'); if(!b) return;
    var open=b.closest('tr').classList.toggle('open');
    b.textContent=open?'Show less':'More about this record'; b.setAttribute('aria-expanded',open?'true':'false');
  });
  try {
    var saved=JSON.parse(sessionStorage.getItem(KEY)||'null');
    if(saved){ fields.forEach(function(f){ if(saved[f.name]!=null) f.value=saved[f.name]; if(f.tagName==='SELECT'&&f.selectedIndex<0) f.value='all'; });
      size.value=saved.size||'25'; if(size.selectedIndex<0) size.value='25'; page=+saved.page||0; }
  } catch(err) {}
  document.getElementById('evidence-controls').hidden=false;
  apply(true);

  var LABELS=__LABELS__;
  function label(kind,v){ return (LABELS[kind]&&LABELS[kind][v])||v; }
  document.getElementById('evidence-export').addEventListener('click',function(){
    var lines=[line(['Recorded by CO2CRC','Period covered by the periodic report','Original publication date','Original title','Country or region','All countries covered','Related project or initiative','Register link','Development stage','Project progress','Part of the CCS chain',
      'Publisher','Source type','Source link','Periodic report and page','Reported amount (original currency)','Currency','Funding status','Reported capacity (million tonnes per year)','Correction reference','Attribution'])];
    // Every record that matches the filters, not only the page on screen.
    found.forEach(function(r){
      var d=r.dataset;
      lines.push(line([d.recorded,d.period,d.published,r.querySelector('.source-title').textContent,label('region',d.region),(d.countries||'').split('|').join('; '),d.project,d.register,label('lifecycle',d.lifecycle),d.progress,
        d.component.split('|').map(function(v){return label('component',v);}).join('; '),d.publisher,d.kind,d.url,d.report,d.amount,d.currency,d.status,d.capacity,d.correction,'CO2CRC source library, __EDITION__ edition']));
    });
    save(lines,'co2crc-ccs-developments-__DATE__.csv');
  });
})();
</script>"""
