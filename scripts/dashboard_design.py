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
.wrap{max-width:75rem;margin:0 auto;padding:1rem 1.5rem 4rem}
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

.masthead{display:grid;grid-template-columns:auto 1fr auto;align-items:center;gap:.5rem 1.75rem}
.logo{display:block;height:3.25rem;width:auto}
.rheader{padding:0 0 .75rem;border-bottom:3px solid var(--blue)}
.rheader h1{font-size:1.875rem;letter-spacing:-.01em;margin:0}
.rheader h1 .short{display:none}
.wrap .rsub{font-size:1rem;color:var(--slate);margin:.25rem 0 0;max-width:none}

.sectionnav{position:sticky;top:0;z-index:60;display:flex;align-items:center;gap:.25rem 1.5rem;margin-bottom:1.25rem;background:var(--white);border-bottom:1px solid var(--rule);font-size:.9375rem}
.sectionnav a,.navall summary{display:flex;align-items:center;min-height:2.75rem;padding:.25rem .125rem;font-weight:700}
.wrap .navnow{flex:1;min-width:0;max-width:none;margin:0;color:var(--slate);overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.navall summary{cursor:pointer;color:var(--blue);list-style:none}
.navall summary::-webkit-details-marker{display:none}
.navall summary:after{content:"";width:.5rem;height:.5rem;margin:-.25rem 0 0 .5rem;border:solid var(--blue);border-width:0 2px 2px 0;transform:rotate(45deg)}
.navall[open] summary:after{margin-top:.25rem;transform:rotate(225deg)}
.navpanel{position:absolute;left:0;right:0;top:100%;display:grid;grid-template-columns:repeat(4,1fr);gap:1rem 2rem;padding:1.25rem;background:var(--white);border:1px solid var(--grey);border-top:0;max-height:calc(100vh - 4rem);max-height:calc(100dvh - 4rem);overflow:auto;overscroll-behavior:contain}
.navpanel h2{font-size:.9375rem;margin:0 0 .25rem;padding:0 0 .25rem;border:0;border-bottom:1px solid var(--rule);color:var(--slate)}
.navpanel ul{list-style:none;margin:0;padding:0}
.navpanel a{font-weight:400}
.navpanel a[aria-current]{font-weight:700;color:var(--ink)}
.band{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:.5rem 1.5rem;margin:3.5rem 0 0;padding:.75rem 1rem;background:var(--blue);color:var(--white)}
.wrap .band p{margin:0;font-size:1.25rem;font-weight:700}
.band+h2{margin-top:1rem;border-top:0}
.question{font-weight:700;margin-bottom:.25rem}
.jump{display:flex;flex-wrap:wrap;gap:0 1.25rem;margin:0 0 1rem;padding:0;list-style:none}
.jump a{display:inline-flex;align-items:center;min-height:2.75rem}
.strip{margin:0 0 1.25rem}
.strip .four{list-style:none;display:grid;grid-template-columns:repeat(4,1fr);margin:0;padding:0;border-bottom:1px solid var(--rule)}
.strip .four li{display:flex;border-left:1px solid var(--rule)}.strip .four li:first-child{border-left:0}
.strip .four a{flex:1;display:flex;flex-direction:column;padding:.25rem 1rem .625rem;color:var(--ink);text-decoration:none}.strip .four li:first-child a{padding-left:0}
.strip .four a:hover .lb{text-decoration:underline}
.strip .four .lb{min-height:2.6em;font-size:.875rem;line-height:1.3;color:var(--blue)}.strip .four b{font-size:1.75rem;line-height:1.25;color:var(--blue)}.strip .four .pd{font-size:.875rem;color:var(--slate)}
.wrap .strip>.source-note{margin:.5rem 0 0;max-width:none}
.wrap .strip .about:not(.citation-choice){border:0}.wrap .strip .about>summary{padding:.25rem 0;min-height:2.625rem;font-size:.875rem}.strip .about>ul{margin:0;padding-left:1.25rem}.strip .about li{margin:0 0 .5rem}
.fundline{display:grid;grid-template-columns:minmax(13rem,1fr) 2fr;gap:.5rem 3rem;margin:1.5rem 0 0;padding:1rem 0 0;border-top:1px solid var(--rule)}.fundline p{margin-top:0}
.why{margin:1.5rem 0;padding:.25rem 0 .25rem 1rem;border-left:3px solid var(--green)}.why h3{margin-top:0}.why p{max-width:52rem}
.rsub time{white-space:nowrap}
.week h2,.picture h2{font-size:1.5rem;margin:0 0 .25rem;padding:0;border:0}
.week .when{color:var(--slate);margin-bottom:.75rem}
.week .cards{margin:.5rem 0 .75rem}
.picture{margin-top:1.75rem;padding-top:1.25rem;border-top:1px solid var(--grey)}
.picture .lead{padding:0;align-items:start}
.picture .lead h3{margin-top:0}
.uses{margin-top:.25rem}
@media(pointer:fine) and (min-width:56.0625rem){.wrap .library-row .uses>summary,.wrap .evidence-row .uses>summary{padding:.25rem 0;min-height:1.75rem}.wrap #evidence-table .uses{border:0;margin:0;padding:0}#evidence-table .citation-choice>summary{min-height:1.75rem}}
.uses ul{margin:.25rem 0;padding-left:1.25rem}
.uses li{margin:0 0 .25rem}
.asis{font-weight:inherit}
.relevant{margin:.5rem 0 .25rem;padding:.25rem 0 .25rem .75rem;border-left:3px solid var(--green)}.relevant ul{margin:.25rem 0;padding-left:1.25rem}.relevant li{margin:0 0 .25rem}
.sought{outline:3px solid var(--green);outline-offset:2px}

.lead{display:grid;grid-template-columns:50fr 50fr;gap:2.5rem;align-items:center;padding:.5rem 0 2rem}
.lead h2{margin:.25rem 0 .75rem;padding:0;border:0;max-width:34ch}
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
.multiple{margin:0}.multiple p{margin:0 0 .5rem;font-size:.875rem;color:var(--slate)}
.cols{display:flex;align-items:flex-end;gap:.25rem;height:9.5rem}
.col{flex:1 1 0;max-width:3.25rem;min-width:0;height:100%;display:flex;flex-direction:column;justify-content:flex-end;text-align:center;font-size:.875rem;line-height:1.3;white-space:nowrap}
.col i{display:block;margin:2px auto 0;width:min(1.5rem,72%);background:var(--blue);border-radius:3px 3px 0 0}
.col i.muted{background:repeating-linear-gradient(135deg,#6BA5C9 0 3px,var(--white) 3px 6px);border:1px solid var(--blue);border-bottom:0}
.col .none{color:var(--slate)}
.fig{margin:1rem 0 1.5rem;padding-top:.75rem;border-top:2px solid var(--ink)}
.fig figcaption>b{display:block;font-size:1.1875rem;line-height:1.35;color:var(--blue);max-width:62ch}
.fig .read{margin:.75rem 0 .5rem;max-width:72ch}
.fig .limit{margin:0 0 .5rem;padding-left:.75rem;border-left:4px solid #B45F06;font-size:.9375rem;max-width:72ch}
.fig .dl{display:flex;flex-wrap:wrap;gap:.25rem .5rem;align-items:center;margin:0;font-size:.9375rem}.fig .how-link{display:inline-flex;align-items:center;min-height:2.75rem;font-size:.9375rem}
.fig .tools>p{margin:0}.fig .tools .export{min-height:2.75rem}
.fig figcaption span{display:block;font-size:.875rem;color:var(--slate);max-width:72ch}
.fig .plot{margin:1rem 0 .5rem}
.fig>.source-note{margin-bottom:.25rem}
.fig .tools{display:flex;flex-wrap:wrap;gap:0 1.25rem;align-items:flex-start}
.fig .tools>details{flex:0 1 auto}
.fig .tools>details[open]{flex:1 0 100%}
.wrap .fig .tools>details:not(.citation-choice){border:0}
.fig .tools>details{min-width:0;max-width:100%}
.fig .tools>details[open]{flex:1 0 100%}
.keys{display:flex;flex-wrap:wrap;gap:.25rem 1.25rem;margin:.5rem 0;padding:0;list-style:none;font-size:.9375rem}
.keys li{display:flex;align-items:center;gap:.5rem;margin:0}
.keys i{flex:none;width:1.25rem;height:1rem}
.f-blue{background-color:var(--blue)}
.f-teal{background:repeating-linear-gradient(135deg,var(--teal) 0 5px,#007380 5px 8px)}
.f-coral{background:radial-gradient(circle at 3px 3px,var(--ink) 1.2px,transparent 1.4px) 0 0/6px 6px var(--coral)}
.f-mid{background:repeating-linear-gradient(90deg,#2B7CAE 0 4px,#6BA5C9 4px 8px)}
.f-pale{background:var(--white);box-shadow:inset 0 0 0 2px var(--blue)}
.f-part{background:repeating-linear-gradient(135deg,var(--blue) 0 3px,var(--white) 3px 7px);box-shadow:inset 0 0 0 1px var(--blue)}
.hrow{display:grid;grid-template-columns:13rem 1fr;gap:.25rem 1rem;align-items:center;margin:0 0 .75rem}
.hrow .track{height:1.75rem;padding-right:8.5rem;background:none;border-left:2px solid var(--ink);display:flex;align-items:center;gap:.5rem}
.hrow .track i{display:block;flex:none;height:100%;min-width:3px;border-radius:0 3px 3px 0}
.hrow .track span{white-space:nowrap;font-weight:700}
.hrow small{display:block;font-size:.875rem;color:var(--slate)}
.strip .four .sc{font-size:.875rem;line-height:1.3;color:var(--slate)}
.rheader .intro{flex-basis:100%;margin:.75rem 0 0;max-width:60rem;font-size:1rem}
.ccsanswer{margin:.25rem 0 .75rem;max-width:60rem}
.aboutm{columns:2;column-gap:2.5rem}.aboutm h4{margin:0 0 .125rem;break-after:avoid}.aboutm p{margin:0 0 .75rem;max-width:44rem}.aboutm>div{break-inside:avoid}@media(max-width:56rem){.aboutm{columns:1}}
.stack{display:flex;height:3rem;gap:2px}
.stack i{display:block;min-width:4px}
.stacklab{display:flex;flex-wrap:wrap;gap:.75rem 2rem;margin:.75rem 0 0;padding:0;list-style:none}
.stacklab li{display:flex;gap:.625rem;margin:0}
.stacklab i{flex:none;width:1.25rem;height:1.25rem;margin-top:.125rem}
.stacklab b{display:block}
.years{display:flex;align-items:flex-end;gap:2px;height:15rem;border-bottom:2px solid var(--ink);padding-top:1.5rem}
.years .y{position:relative;flex:1 1 0;min-width:0;height:100%;display:flex;flex-direction:column;justify-content:flex-end}
.years .y i{display:block}
.years .y i:first-of-type{border-radius:3px 3px 0 0}
.zoomed .y b,.zoomed .ticks em{display:block!important}
.years .y b{font-size:.875rem;line-height:1.2;text-align:center;white-space:nowrap;margin:0 -1rem .125rem}
.years .gap b{font-weight:400;color:var(--slate)}
.years.short{height:5rem;padding-top:1.25rem;border-bottom-width:1px}
.years.short .y b{font-weight:400}
.ticks{display:flex;gap:2px;font-size:.875rem;color:var(--slate)}
.ticks span{flex:1 1 0;min-width:0;text-align:center;white-space:nowrap;overflow:visible}
.ticks span em{display:block;margin:0 -1.5rem;font-style:normal}
.ticks span:first-child em{margin-left:-.75rem}
.ticks span:last-child em{margin-right:-.75rem}
.trio .ticks span em{margin:0}
.range{display:flex;flex-wrap:wrap;gap:.5rem;margin:.5rem 0 0}
.range button,.viewbtn{min-height:2.75rem;padding:.375rem .875rem;border:1px solid var(--slate);border-radius:3px;background:var(--white);color:var(--ink);cursor:pointer}
.range button[aria-pressed=true],.viewbtn[aria-pressed=true],.viewbtn[aria-selected=true]{background:var(--blue);border-color:var(--blue);color:var(--white)}
.trio{display:grid;grid-template-columns:repeat(3,1fr);gap:1.5rem 2rem}
.trio>*{min-width:0}
.trio h4{margin-bottom:.25rem}
.panels{display:grid;grid-template-columns:repeat(4,1fr);gap:1rem 2rem;margin:1rem 0}
.panels>div{border-top:2px solid var(--blue);padding-top:.5rem;min-width:0}
.panels h3,.panels h4{font-size:1rem;margin:0 0 .25rem}
.panels .big{font-size:1.5rem;font-weight:700;color:var(--blue);margin:0 0 .25rem}
.panels p{font-size:.9375rem;margin-bottom:.25rem}
.bigfact{font-size:1.125rem}
.bigfact b{display:block;font-size:2.25rem;line-height:1.2;color:var(--blue)}
.sites{display:grid;grid-template-columns:repeat(2,1fr);gap:1.5rem 3rem;margin:1rem 0}
.site{min-width:0;border-top:3px solid var(--blue);padding-top:.75rem;scroll-margin-top:4rem}
.site h3{margin:0 0 .25rem}
.site dl,.facts{margin:0 0 .75rem}
.site dl div,.facts div{display:grid;grid-template-columns:11rem 1fr;gap:.125rem 1rem;padding:.5rem 0;border-bottom:1px solid var(--rule)}
.site dt,.facts dt{font-weight:700;font-size:.9375rem}
.site dd,.facts dd{margin:0}
.site .share{height:1.25rem;display:flex;background:var(--pale);box-shadow:inset 0 0 0 1px var(--grey);margin:.25rem 0}
.col small{display:block;font-size:.875rem;color:var(--slate);border-top:1px solid var(--grey);padding-top:.125rem;letter-spacing:-.02em}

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
#evidence-table .citation-choice{display:block;margin:0}
.citation-choice>summary,.how>summary{display:inline-flex;align-items:center;min-height:2.75rem;text-decoration:underline;text-underline-offset:.15em}
.citebar{display:flex;flex-wrap:wrap;gap:.5rem;margin:.25rem 0 1rem}
.citebar .cite{max-width:100%}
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
.sticky td:first-child,.sticky thead th:first-child,.sticky tfoot th:first-child{position:sticky;left:0;z-index:1;background:var(--white);box-shadow:1px 0 0 var(--rule);padding-right:.75rem}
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
.viewbar{display:flex;flex-wrap:wrap;gap:.5rem;margin:0 0 .75rem}
.viewbtn{font-weight:700!important}
.viewbtn span{font-weight:400}
.viewbtn.gone{display:none}
.wrap .morefilters,.wrap .downloads{border:0!important}
.morefilters{grid-column:1/-1}
.morefilters .filters{padding:.5rem 0 0}
.downloads[open]{flex:1 0 100%}
.wrap .library-row details,.wrap .evidence-row details{border:0}
.libreturn{font-weight:700}
.profile h3{margin:0 0 .25rem;font-size:1.5rem;outline-offset:.25rem;overflow-wrap:anywhere}
.profile+.profile{margin-top:2rem;padding-top:1rem;border-top:3px solid var(--blue)}
.profilegrid{display:grid;grid-template-columns:1fr 1fr;gap:0 2.5rem}
.profilegrid section{min-width:0;border-top:1px solid var(--rule);padding:.75rem 0 1rem}
.profilegrid h4{margin:0;font-size:1.0625rem}
.profilegrid p{margin:.25rem 0 .5rem}
.profilegrid ul{margin:.25rem 0 .5rem;padding-left:1.125rem}
.profilegrid li{overflow-wrap:anywhere}
.ccsactive{margin:0 0 .75rem}
.measureselect{display:none}
.rank{list-style:none;margin:0;padding:0}
.rank li{display:grid;grid-template-columns:2.5rem 12rem 1fr;gap:0 1rem;align-items:center;margin:0;padding:0;max-width:none}
.rank li.on{background:var(--tint)}
.rank .place{text-align:right;font-variant-numeric:tabular-nums}
.linkbtn[aria-current]{font-weight:700!important}
.group h4{display:flex;align-items:center;gap:.625rem;margin:1rem 0 0}
.group .sw{width:1.25rem;height:1.25rem;border:1px solid var(--grey)}
.group .linkbtn,#ccs-ranking details .linkbtn{margin-right:1rem}
.rank .track{height:1.25rem;padding-right:9rem;background:none;border-left:2px solid var(--ink);display:flex;align-items:center;gap:.5rem}
.rank .track i{display:block;flex:none;height:100%;min-width:3px;background:var(--blue)}
.rank .track span{white-space:nowrap}
.howto{max-width:72ch}
.rowmore{display:none}

html:not(.js) :is(button,.maptools,.pillgroups,.ccsactive){display:none}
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
.countrycard{border-top:3px solid var(--blue);padding:.75rem 0;font-size:.9375rem;max-height:32rem;overflow-y:auto}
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
.printbrief,.printonly{display:none}
.printmenu{display:flex;align-items:flex-start;gap:.5rem;position:relative}.printmenu[hidden]{display:none}.wrap .printmenu details,.wrap .printmenu details[open]{border:0;margin:0;padding:0}.wrap .printmenu details[open]>summary{margin:0}.wrap .printmenu details>summary.btn{display:inline-flex;min-height:2.75rem;align-items:center;list-style:none;font-size:1rem;padding:.25rem .875rem;white-space:nowrap}.printmenu .btn{white-space:nowrap}.printmenu summary::-webkit-details-marker{display:none}
.printmenu ul{position:absolute;right:0;top:calc(100% + .25rem);z-index:80;width:min(24rem,calc(100vw - 2rem));margin:0;padding:.25rem;list-style:none;background:var(--white);border:1px solid var(--grey)}
.printmenu li{margin:0}.printmenu li button{display:block;width:100%;padding:.75rem;border:0;border-bottom:1px solid var(--rule);background:none;text-align:left;cursor:pointer;font:inherit;color:var(--ink)}.printmenu li:last-child button{border-bottom:0}.printmenu li b{display:block;color:var(--blue)}.printmenu li span{font-size:.875rem;color:var(--slate)}.printmenu li button:hover{background:var(--pale,#f1f5f9)}

@media(max-width:70rem){.pillgroups{grid-template-columns:repeat(2,1fr)}.filters{grid-template-columns:repeat(3,1fr)}.cards,.three{grid-template-columns:repeat(2,1fr)}}
@media(max-width:56rem){.lead,.maplayout,.sites{grid-template-columns:1fr;gap:1.5rem}.panels{grid-template-columns:repeat(2,1fr)}.rheader h1{font-size:1.625rem}.multiples{grid-template-columns:repeat(2,1fr)}.navpanel{grid-template-columns:repeat(2,1fr)}.chain{grid-template-columns:repeat(2,1fr)}.countrycard{max-height:none}
}
@media(max-width:22rem){.wrap .masthead .logo{height:1.8rem!important}.masthead{column-gap:.5rem!important}.wrap .printmenu .btn,.wrap .printmenu details>summary.btn{padding:.25rem .375rem!important;font-size:.875rem!important}}
@media(max-width:40rem){
.wrap{padding:1rem 1rem 3rem}
.masthead{grid-template-columns:auto 1fr;gap:.25rem 1rem}.logo{height:2.25rem}.printmenu{justify-self:end}.printmenu{gap:.375rem}.wrap .printmenu .btn,.wrap .printmenu details>summary.btn{padding:.25rem .625rem;font-size:.875rem!important}.masthead>div:not(.printmenu){grid-row:2;grid-column:1/-1}
.rheader h1{font-size:1.5rem}.rheader h1 .short{display:inline}.rheader h1 .full{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}.wrap .rsub{font-size:.9375rem;margin:0}.rheader{padding-bottom:.5rem}
.sectionnav{margin-bottom:.75rem}.sectionnav>a:not(.libreturn){display:none}.week h2,.picture h2{font-size:1.375rem}.band{margin-top:2.5rem}.trio,.panels{grid-template-columns:1fr}.hrow{grid-template-columns:1fr;gap:0}.hrow .track{height:1.5rem}.site dl div,.facts div{grid-template-columns:1fr}.years{height:12rem}.rank li{grid-template-columns:2rem 1fr}.rank .track{grid-column:2}
.lead{padding:.25rem 0 1.25rem}
.strip{margin-bottom:.75rem}.strip .four{grid-template-columns:1fr 1fr}.strip .four a{padding:.25rem .5rem .375rem .75rem}.strip .four li:nth-child(odd){border-left:0}.strip .four li:nth-child(odd) a{padding-left:0}.strip .four li:nth-child(n+3){border-top:1px solid var(--rule)}.strip .four b{font-size:1.375rem}.strip .four .lb,.strip .four .pd,.wrap .strip>.source-note{font-size:.875rem}.fundline{grid-template-columns:1fr}
h2{font-size:1.5rem;margin-top:2.5rem}h3{font-size:1.125rem}.sectionlead{font-size:1.0625rem}
.multiples,.cards,.cards.two,.three,.chain,.navpanel{grid-template-columns:1fr}.years:not(.zoomed) .close b,.ticks:not(.zoomed) .close em{display:none}.pillgroups{display:none}.measureselect{display:block}.mapselect{flex-basis:100%}.profilegrid{grid-template-columns:1fr}.rank li{grid-template-columns:2.25rem 1fr;gap:0 .5rem}.rank .track{grid-column:2;height:1rem;margin-bottom:.375rem}
.filters{grid-template-columns:1fr 1fr}.filters .search{grid-column:1/-1}
.pager label{margin-left:0}
.cols{height:7.5rem}.rtbl caption{max-width:calc(100vw - 2rem)}.some .rtbl{min-width:36rem}.many .rtbl{min-width:48rem}.some caption:after,.many caption:after,.wide caption:after{content:" Scroll sideways to see every column.";display:block;font-weight:400;font-size:.875rem;color:var(--slate)}
#evidence-table,#evidence-table tbody{display:block}#evidence-table thead{display:none}
#evidence-table .evidence-row{display:grid;grid-template-columns:1fr;padding:.75rem 0;border-bottom:1px solid var(--grey)}
#evidence-table td{display:block;padding:.125rem 0;border:0}
#evidence-table td:nth-child(2){order:-1;font-weight:700}
#evidence-table .library-row{display:grid;grid-template-columns:1fr;padding:.75rem 0;border-bottom:1px solid var(--grey)}
.js #evidence-table .evidence-row:not(.open) .meta,.js #evidence-table tr:not(.open) td:nth-child(3),.js #evidence-table tr:not(.open) td:nth-child(4),.js #evidence-table tr:not(.open) .citation-choice{display:none}
.stackrows thead{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}.stackrows .rtbl,.stackrows tbody,.stackrows tr{display:block;min-width:0!important}.stackrows tr{padding:.5rem 0;border-bottom:1px solid var(--grey)}.stackrows td{display:block;border:0;padding:.125rem 0;text-align:left!important}.stackrows td[data-h]:not(:first-child):before{content:attr(data-h) ": ";font-weight:700;color:var(--slate);font-size:.875rem}.stackrows caption{display:block}.stackrows caption:after{content:none!important}
.rowmore{display:block;grid-row:9}
}
@media(max-width:22rem){.filters{grid-template-columns:1fr}}
@media(prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
/* Three printed forms. With no choice made, a browser prints the analytical report. */
@media print{
@page{size:A4;margin:12mm 14mm 14mm;@bottom-left{content:"CO2CRC Global Carbon Capture and Storage Monitor · __EDITION__";font:8pt Arial,sans-serif;color:#475569}@bottom-right{content:"Page " counter(page) " of " counter(pages);font:8pt Arial,sans-serif;color:#475569}}
*{-webkit-print-color-adjust:exact;print-color-adjust:exact}
html{font-size:10pt}body{font-size:9.5pt;line-height:1.4}.wrap{max-width:none;padding:0}
.rtbl caption:after{content:none!important}.some .rtbl,.many .rtbl{min-width:0}
.sectionnav,.filters,.results,.pager,.viewbar,.range,.band button,.jump,#evidence-other,.citation-choice,.how,.export,.btn,.skip,.maptools,.pillgroups,.find,.rowmore,.linkbtn,.dl,.printmenu,.relevant,.noprint,#evidence-empty,#map+.question+.sectionlead{display:none!important}
.tablewrap{overflow:visible;margin:.75rem 0}.wide .rtbl{min-width:0}.rtbl,.rtbl .source-note{font-size:8pt;line-height:1.35}.rtbl th,.rtbl td{padding:.3rem .5rem .3rem 0}thead{display:table-header-group}tfoot{display:table-row-group}tr,.strip li,.devcard,.multiple,.hbar,.hrow,.fig .plot,.stacklab,.rank li,figure,.panels>div,.cols,.site h4,.site .share,.keep>summary,.printbrief li,.refs li{break-inside:avoid}h2,h3,h4,caption,figcaption,.question,.sectionlead,.picture .when,summary{break-after:avoid}p,li{orphans:3;widows:3}
.sticky td:first-child,.sticky thead th:first-child,.sticky tfoot th:first-child{position:static;box-shadow:none}
.wrap p,.wrap li,.wrap .source-note{max-width:none}.wrap .source-note{font-size:8pt}
.wrap h2{font-size:15pt;margin:7mm 0 2mm;padding-top:2.5mm}.wrap h3{font-size:11pt;margin:4mm 0 1.5mm}.wrap h2,.wrap h3,.wrap h4,.fig figcaption{break-inside:avoid}.wrap h2:after,.wrap h3:after,.wrap h4:after,.fig figcaption:after{content:"";display:block;height:22mm;margin-bottom:-22mm;visibility:hidden}.sectionlead{font-size:10.5pt}.band{display:block;break-after:avoid;break-inside:avoid;margin:6mm 0 0;padding:2mm 3mm}.wrap .band p{font-size:12pt}.band+h2{margin-top:3mm}
.masthead{grid-template-columns:auto 1fr}.rheader h1{font-size:17pt}.rheader h1 .full{position:static;width:auto;height:auto;clip-path:none;white-space:normal}.rheader h1 .short{display:none}.logo{height:13mm}.strip .four{grid-template-columns:repeat(4,1fr)}.strip .four b{font-size:15pt}.bigfact b{font-size:19pt}
.lead,.sites,.fundline{grid-template-columns:1fr 1fr;gap:3mm 8mm}.panels{grid-template-columns:repeat(4,1fr)}.cards.two{grid-template-columns:1fr 1fr}.cards{grid-template-columns:repeat(3,1fr);gap:4mm 6mm}.wrap .devcard p{font-size:9pt}.wrap .devcard h3{font-size:10pt;margin-top:2mm}
.site dl div{grid-template-columns:30mm 1fr}.years{height:42mm}.years>[hidden],.ticks>[hidden]{display:flex!important}.ticks .close em{display:none}.keep>summary{list-style:none;font-size:10pt;color:var(--ink);padding:2mm 0 0}.keep>summary::-webkit-details-marker{display:none}.wrap details.keep{border-bottom:0}.site h4{break-after:avoid}
a[data-n]:after{content:" [" attr(data-n) "]";font-size:7.5pt;font-weight:400;color:var(--slate)}
html:not(.as-brief) .printonly{display:block}.printhead{margin:0 0 3mm}.refs ol{padding-left:8mm;font-size:8pt;line-height:1.35}.refs li{margin:0 0 1mm;overflow-wrap:anywhere}
html:not(.as-appendix) .in-appendix,.as-appendix .in-report{display:none}
html:not(.as-appendix):not(.as-brief) :is(details:not(.keep),.norep,.maplayout,#ccs-active,.mapnotes,#main~.nav,#social,#evidence){display:none!important}
.multiples{grid-template-columns:repeat(3,1fr);gap:3mm 6mm;margin:0}.wrap .multiple p,.wrap .multiple .source-note{font-size:7.5pt;margin:0 0 1mm}.multiple .years{height:24mm}.fig{margin:3mm 0 4mm;padding-top:1.5mm}.fig .plot{margin:2mm 0 1mm}.fig figcaption b{font-size:11pt}.wrap .fig :is(.read,.limit,figcaption span,figcaption>b){max-width:none}.wrap .fig .read,.wrap .fig .limit{font-size:9pt;margin-bottom:1mm}.wrap h3:has(+.fig):after{height:90mm;margin-bottom:-90mm}.wrap h3:has(+.aboutm):after{height:55mm;margin-bottom:-55mm}.wrap h2:after{height:60mm;margin-bottom:-60mm}.wrap .picture h2:after{height:80mm;margin-bottom:-80mm}.keep>summary{break-inside:avoid}.keep>summary:after{content:"";display:block;height:35mm;margin-bottom:-35mm}.aboutm{columns:2;column-gap:8mm}
html:not(.as-appendix):not(.as-brief) .years{height:25mm}html:not(.as-appendix):not(.as-brief) body{font-size:9.25pt;line-height:1.35}html:not(.as-appendix):not(.as-brief) .wrap .tablewrap{margin:.5rem 0}html:not(.as-appendix):not(.as-brief) .rtbl :is(td,th){padding-top:.15rem;padding-bottom:.15rem}html:not(.as-appendix):not(.as-brief) .wrap h2{margin-top:5mm}html:not(.as-appendix):not(.as-brief) .cards:not(.two){grid-template-columns:1fr;gap:2mm}#storage-comparison:after{height:105mm!important;margin-bottom:-105mm!important}html:not(.as-appendix):not(.as-brief) .multiple .years{height:20mm}html:not(.as-appendix):not(.as-brief) .refs ol{columns:2;column-gap:8mm;font-size:7pt}html:not(.as-appendix):not(.as-brief) .hrow .track{height:4.5mm}
html:not(.as-appendix):not(.as-brief) :is(#social,#evidence)~:not(#evidence-level):not(.band):not(.method):not(.method~*){display:none!important}
.as-appendix .maplayout{display:none!important}.as-appendix #evidence-table tr[hidden]{display:table-row!important}.as-appendix #evidence-list[hidden]{display:block!important}.as-appendix #evidence-table a[href^="http"]:after{content:" " attr(href);font-size:7pt;overflow-wrap:anywhere;color:var(--slate)}.as-appendix #evidence-table,.as-appendix #evidence-table .source-note{font-size:7pt;line-height:1.3}.as-appendix #evidence-table{table-layout:fixed}.as-appendix #evidence-table th:nth-child(1){width:13%}.as-appendix #evidence-table th:nth-child(2){width:42%}.as-appendix #evidence-table th:nth-child(3){width:12%}.as-appendix #evidence-table th:nth-child(4){width:10%}.as-appendix #evidence-table td{overflow-wrap:anywhere}.as-appendix #evidence-table .uses{display:none}
.as-brief .wrap>:not(.printbrief){display:none!important}
.as-brief .printbrief{display:block}
.printbrief{font-size:9pt;line-height:1.33}
.printbrief .masthead{margin-bottom:2mm}.printbrief .logo{height:12mm}
.printbrief h1{font-size:16pt;margin:0 0 1mm}.wrap .printbrief h2{font-size:12pt;margin:3mm 0 1.25mm;padding:1.25mm 0 0;border-top:1pt solid var(--blue)}.wrap .printbrief h3{font-size:9.5pt;margin:0 0 .5mm}
.wrap .printbrief h2:after{height:14mm;margin-bottom:-14mm}.printbrief p,.printbrief li{max-width:none;margin:0 0 1.25mm}.printbrief .rtbl{font-size:8.5pt}.printbrief .keys th:nth-child(1){width:27%}.printbrief .keys th:nth-child(2){width:19%}.printbrief .rtbl th,.printbrief .rtbl td{padding:.75mm 2mm .75mm 0}
.printbrief .tablewrap{margin:1mm 0}.printbrief .track{height:4mm}.printbrief .hbar{margin-bottom:1.5mm}.printbrief ol{padding-left:5mm;margin:0;font-size:8pt}.printbrief a{color:inherit;text-decoration:none}.printbrief sup{line-height:0}
}
</style>"""


def logo(alt: str = "CO2CRC") -> str:
    """The approved logo, unmodified. It is stored in the page so that the page works offline."""
    if not LOGO.exists():
        return f"<strong>{esc(alt)}</strong>"
    return f'<img class="logo" alt="{esc(alt)}" src="data:image/svg+xml;base64,{base64.b64encode(LOGO.read_bytes()).decode()}">'


def table(head: list[str], rows: list[list[str]], foot: list[str] | None = None,
          caption: str = "", numeric: tuple[int, ...] = (), wide: bool = False, stack: bool = False) -> str:
    """A labelled table. Cells are HTML; `numeric` columns are right-aligned.

    A row with one cell is a heading for the rows below it. With `stack`, each row becomes a labelled summary on a phone.
    Otherwise a table that needs sideways scrolling keeps its first column in view.
    """
    def cell(tag: str, i: int, value: str, scope: str = "") -> str:
        align = ' class="num"' if i in numeric else ""
        name = f' data-h="{esc(re.sub("<[^>]+>", "", head[i]))}"' if stack and tag == "td" else ""
        return f"<{tag}{scope}{align}{name}>{value}</{tag}>"
    out = [f'<div class="tablewrap{" wide" if wide else " many" if len(head) > 4 else " some" if len(head) == 4 else ""}{" stackrows" if stack else " sticky" if wide or len(head) > 3 else ""}" tabindex="0" role="region" aria-label="{esc(re.sub("<[^>]+>", "", caption) or "Table")}"><table class="rtbl">']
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
    if getattr(c, "library", None):
        c.library.cited(c.at, item, sources, note)
        sources = [(c.library.reference(name, url), "") for name, url in sources]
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
    ("Executive overview", (("freshness", "About this edition"), ("changed", "Key developments"))),
    ("Explore the data", (("deployment", "Deployment and storage"), ("australia", "Australia"), ("funding", "Funding and investment"), ("map", "Country explorer"))),
    ("Policy and research", (("policy", "Policy"), ("technology", "Technology"), ("social", "Media and community"))),
    ("Evidence and methodology", (("evidence", "Source library"), ("methodology", "Methods"))),
)
NAMES = tuple(item for _, items in SECTIONS for item in items)


def navigation() -> str:
    n, groups = 0, []
    for title, items in SECTIONS:
        links = []
        for anchor, label in items:
            n += 1
            links.append(f'<li><a href="#{anchor}">{n} · {esc(label)}</a></li>')
        groups.append(f"<div><h2>{esc(title)}</h2><ul>{''.join(links)}</ul></div>")
    return ('<nav class="sectionnav" aria-label="Sections"><p class="navnow"><span class="sr-only">Current section: </span><span id="nav-now">Overview</span></p>'
            '<a class="libreturn" id="library-return" href="#evidence" hidden>Back to library search</a>'
            '<a href="#data">Explore the data</a><a href="#australia">Australia</a><a href="#evidence">Source library</a>'
            f'<details class="navall"><summary>All sections</summary><div class="navpanel">{"".join(groups)}</div></details></nav>')


def band(title: str, anchor: str) -> str:
    """The start of a deeper reading level."""
    return (f'<div class="band" id="{esc(anchor)}"><p>{esc(title)}</p><button type="button" class="btn expandall" aria-pressed="false" hidden>Expand all details</button></div>')


def section(number: int, anchor: str, title: str, question: str, answer: str = "") -> str:
    """A numbered section opens with its key question and a short answer. `answer` is HTML."""
    return (f'<h2 id="{esc(anchor)}">{number} · {esc(title)}</h2><p class="question">{esc(question)}</p>' + (f'<p class="sectionlead">{answer}</p>' if answer else ""))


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

  // Every disclosure that holds data. Menus, citations and filters are left alone.
  var PANELS = '.wrap details:not(.citation-choice):not(.how):not(.navall):not(.printmenu details):not(.morefilters):not(.downloads):not(.uses)';
  var expanders = [].slice.call(document.querySelectorAll('.expandall'));
  function setAll(open){ [].slice.call(document.querySelectorAll(PANELS)).forEach(function(d){ d.open = open; }); }
  expanders.forEach(function(b){
    b.hidden = false;
    b.addEventListener('click', function(){
      var open = b.getAttribute('aria-pressed') !== 'true', before = b.getBoundingClientRect().top;
      setAll(open);
      expanders.forEach(function(x){ x.setAttribute('aria-pressed', open ? 'true' : 'false'); x.textContent = open ? 'Collapse details' : 'Expand all details'; });
      // The reader stays where they are, with focus on the same button.
      window.scrollBy({top:b.getBoundingClientRect().top - before, behavior:'instant'});
    });
  });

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
    var bar = b.parentNode, text = b.getAttribute('data-cite'), msg = bar.querySelector('.citemsg'), view = bar.querySelector('.viewcite');
    if(!msg){
      msg = document.createElement('span'); msg.className = 'citemsg'; msg.setAttribute('role', 'status'); bar.appendChild(msg);
      view = document.createElement('button'); view.type = 'button'; view.className = 'linkbtn viewcite'; view.textContent = 'View citation'; bar.appendChild(view);
      view.addEventListener('click', function(){ var box = field(); box.hidden = !box.hidden; view.textContent = box.hidden ? 'View citation' : 'Hide citation'; });
    }
    function field(){
      var box = bar.querySelector('.citetext');
      if(!box){
        box = document.createElement('textarea'); box.className = 'citetext'; box.readOnly = true; box.hidden = true;
        box.setAttribute('aria-label', 'Citation text'); bar.appendChild(box);
      }
      return box;
    }
    var box = field();
    box.value = text; box.rows = Math.min(12, 2 + text.split('\\n').length * 2);
    // When the browser allows no copying, the text is shown and selected in place, without moving the page.
    function manual(){
      var ok = false, was = box.hidden;
      box.hidden = false; box.focus({preventScroll:true}); box.select();
      try { ok = document.execCommand('copy'); } catch(err) {}
      if(ok){ box.hidden = was; b.focus({preventScroll:true}); done(); return; }
      view.textContent = 'Hide citation';
      msg.textContent = 'This browser did not allow copying. The citation is selected below. Press Ctrl+C, or Command+C on a Mac.';
    }
    function done(){ msg.textContent = ''; setTimeout(function(){ msg.textContent = 'Citation copied'; }, 30); }
    if(navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, manual);
    else manual();
  });

  // Three printed forms. The browser's own print command gives the analytical report. The page returns to its earlier state when printing ends or is cancelled.
  var choices = document.querySelector('.printmenu'), root = document.documentElement, form = '', before = null;
  var FORMS = {brief: 'Executive brief', report: 'Analytical report', appendix: 'Full report and technical appendix'};
  function prepare(){
    if(before) return;
    var kind = form || 'report';
    before = {kind: kind, y: window.scrollY, opened: kind === 'brief' ? [] : [].slice.call(document.querySelectorAll(PANELS)).filter(function(d){ return !d.open && (kind === 'appendix' || d.classList.contains('keep')); })};
    root.classList.add('as-' + kind);
    // A browser suggests the document's title as the file name, so each printed form names itself.
    before.title = document.title;
    var stamp = document.querySelector('time[datetime]');
    document.title = 'CO2CRC Global CCS Monitor' + (stamp ? ' ' + stamp.getAttribute('datetime') : '') + ' ' + FORMS[kind];
    before.opened.forEach(function(d){ d.open = true; });
  }
  function restore(){
    if(!before) return;
    var was = before; before = null; form = '';
    was.opened.forEach(function(d){ d.open = false; });
    root.classList.remove('as-' + was.kind);
    document.title = was.title;
    window.scrollTo({top: was.y, behavior: 'instant'});
  }
  window.addEventListener('beforeprint', prepare);
  window.addEventListener('afterprint', restore);
  if(choices){
    choices.hidden = false;
    var more = choices.querySelector('details');
    choices.addEventListener('click', function(e){
      var b = e.target.closest('[data-print]'); if(!b) return;
      if(more.open){ more.open = false; more.querySelector('summary').focus({preventScroll: true}); }
      restore(); form = b.getAttribute('data-print'); window.print();
      // A browser that refuses to print must not carry this choice into the next ordinary print.
      setTimeout(function(){ if(!before) form = ''; }, 3000);
    });
    choices.addEventListener('keydown', function(e){ if(e.key === 'Escape' && more.open){ e.stopPropagation(); more.open = false; more.querySelector('summary').focus(); } });
    document.addEventListener('click', function(e){ if(more.open && !choices.contains(e.target)) more.open = false; });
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
  function save(lines,name){ file('\\ufeff'+lines.join('\\r\\n'),name,'text/csv;charset=utf-8'); }
  function file(text,name,type){
    var url=URL.createObjectURL(new Blob([text],{type:type}));
    var a=document.createElement('a'); a.href=url; a.download=name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function(){URL.revokeObjectURL(url);},1000);
  }
  function line(values){ return values.map(cell).join(','); }
  // The map uses the same download, so its values get the same protection and attribution.
  window.co2crcDownload=function(name,rows){ save(rows.map(function(r,i){ return line(r.concat(i?'CO2CRC, __EDITION__ edition':'Compiled by')); }),name); };
  [].slice.call(document.querySelectorAll('[data-export]')).forEach(function(b){
    b.addEventListener('click',function(){
      var name=b.getAttribute('data-export'), data=JSON.parse(document.getElementById(name+'-data').textContent);
      // A chart that shows a shorter period saves only the years on the screen.
      var fig=b.closest('.fig'), last=fig?+(fig.getAttribute('data-shown')||0):0, scope='';
      if(last){ data=[data[0]].concat(data.slice(-last)); scope='-'+data[1][0]+'-'+data[data.length-1][0]; }
      save(data.map(function(r,i){ return line(r.concat(i?'CO2CRC, __EDITION__ edition':'Compiled by')); }),'co2crc-ccs-'+name+scope+'-__DATE__.csv');
    });
  });

  /*citations*/
  // Reference formats. Corporate authors stay whole, blank details are left out and nothing is invented.
  var BIB={'Journal article':'article','Report':'techreport','Technical report':'techreport','Government report':'techreport','Operator report':'techreport','Quarterly industry report':'techreport','Periodic industry report':'techreport','Conference paper':'inproceedings'};
  var RIS={'Journal article':'JOUR','Report':'RPRT','Technical report':'RPRT','Government report':'RPRT','Operator report':'RPRT','Quarterly industry report':'RPRT','Periodic industry report':'RPRT','Conference paper':'CPAPER','Dataset':'DATA','Official register':'DATA','Award record':'DATA','News article':'NEWS','News or industry report':'NEWS','Media report or commentary':'NEWS','Legislation':'STAT'};
  function people(d){
    if(d.au) return d.au.split('|');
    if(d.ty!=='Journal article') return d.pb?[d.pb]:[];
    return d.pb.split(/,\\s*|\\s+and\\s+/).filter(Boolean);
  }
  // The title in its own language. A translation is always labelled.
  function titleOf(d){ return d.ti ? d.ti+(d.tt?' [English translation: '+d.tt+']':'') : '[Title not recorded] '+(d.ds||d.id); }
  function noteOf(d){
    return [d.ou&&('Reported by the '+d.pb+(d.pl?', '+d.pl:'')+', citing '+d.ou+', which CO2CRC could not read'),d.nd&&'No publication date (n.d.)',d.rv&&('Revised '+d.rv),!d.ou&&d.dv&&('Found through '+d.dv),
      d.pe&&('Period covered: '+d.pe),d.st,d.ac?('Accessed '+d.ac):d.re?('Recorded by CO2CRC on '+d.re):''].filter(Boolean).join('. ');
  }
  function tex(v){
    return String(v).replace(/\\s+/g,' ').trim().replace(/[\\\\{}&%$#_~^]/g,function(c){
      return {'\\\\':'\\\\textbackslash{}','~':'\\\\textasciitilde{}','^':'\\\\textasciicircum{}'}[c]||'\\\\'+c; });
  }
  function bibtex(d){
    var type=BIB[d.ty]||'misc', month=/^\\d{4}-(\\d\\d)/.exec(d.dt||'');
    var who=people(d).map(function(p){ return d.ty==='Journal article'||d.au?(p==='others'?p:p.indexOf(' ')>0&&p.indexOf(',')<0?'{'+tex(p)+'}':tex(p)):'{'+tex(p)+'}'; }).join(' and ');
    var f=[['author',who],['title','{'+tex(titleOf(d))+'}']];
    if(type==='article') f.push(['journal',tex((d.jo||'').split(', volume')[0])]);
    if(type==='techreport') f.push(['institution','{'+tex(d.pb||'')+'}'],['type',tex(d.ty)]);
    if(type==='misc') f.push(['howpublished',tex(d.ty)],['organization',d.au&&'{'+tex(d.pb||'')+'}']);
    f.push(['edition',d.ed&&tex(d.ed)],['year',(d.dt||'').slice(0,4)],['month',month&&String(+month[1])],['doi',d.doi],['url',d.doi?'https://doi.org/'+d.doi:d.url&&d.url.replace(/[{}\\\\]/g,encodeURIComponent)],['note',tex(noteOf(d))]);
    return '@'+type+'{'+d.id+',\\n'+f.filter(function(x){return x[1]&&x[1]!=='{}';}).map(function(x){return '  '+x[0]+' = {'+x[1]+'}';}).join(',\\n')+'\\n}\\n';
  }
  function ris(d){
    var out=[['TY',RIS[d.ty]||'ELEC'],['ID',d.id]];
    people(d).forEach(function(p){ out.push(['AU',p]); });
    out.push(['TI',titleOf(d)]);
    if(d.jo) out.push(['T2',d.jo.split(', volume')[0]]);
    if(d.ty!=='Journal article') out.push(['PB',d.pb]);
    if(d.ou) out.push(['SP',(/p\\. (\\d+)/.exec(d.pl||'')||[])[1]]);
    out.push(['ET',d.ed],['PY',(d.dt||'').slice(0,4)],['DA',(d.dt||'').replace(/-/g,'/')],['DO',d.doi],['UR',d.doi?'https://doi.org/'+d.doi:d.url],['LA',d.lg],['Y2',(d.ac||'').replace(/-/g,'/')],['N1',noteOf(d)]);
    return out.filter(function(x){return x[1];}).map(function(x){return x[0]+'  - '+String(x[1]).replace(/\\s+/g,' ').trim();}).join('\\r\\n')+'\\r\\nER  - \\r\\n';
  }
  /*end citations*/

  var filters=document.getElementById('evidence-filters'); if(!filters) return;
  var DOCS={}; JSON.parse(document.getElementById('library-data').textContent).forEach(function(d){ DOCS[d.id]=d; });
  var archive=[].slice.call(document.querySelectorAll('.evidence-row'));
  var documents=[].slice.call(document.querySelectorAll('.library-row')).concat(archive.filter(function(r){return r.dataset.first;}));
  var every=[].slice.call(document.querySelectorAll('.library-row')).concat(archive), body=document.getElementById('library-documents');
  var said=document.querySelector('.archive-status'), empty=document.getElementById('evidence-empty'), tableBox=document.getElementById('evidence-list');
  var pager=document.getElementById('evidence-pager'), size=document.getElementById('page-size'), where=document.getElementById('page-now'), other=document.getElementById('evidence-other');
  var previous=document.getElementById('page-previous'), next=document.getElementById('page-next'), active=document.getElementById('active-filters'), back=document.getElementById('library-return');
  var downloads=['evidence-export','evidence-bibtex','evidence-ris'].map(function(id){return document.getElementById(id);}), saved=document.getElementById('evidence-saved');
  size.insertBefore(new Option('10'),size.firstChild);
  // Ten records on a narrow screen and 25 on a wide one, until the reader chooses a number.
  var narrow=window.matchMedia('(max-width:48rem)'), chosen=false; function usual(){ return narrow.matches?'10':'25'; } size.value=usual();
  var fields=[].slice.call(filters.querySelectorAll('select,input')), views=[].slice.call(document.querySelectorAll('.viewbtn[data-library]')), KEY='co2crc-library-__DATE__';
  var found=[], page=0, view='all', left=null, shownSize=25;
  var latest=archive.reduce(function(m,r){var d=r.dataset.date||'';return d>m?d:m;},'');
  function fmt(n){ return n.toLocaleString('en-AU'); }
  function noun(n){ return view==='all' ? (n===1?'document':'documents') : (n===1?'archive record':'archive records'); }
  function daysBetween(a,b){return Math.round((new Date(a+'T00:00:00Z')-new Date(b+'T00:00:00Z'))/86400000);}
  function isDefault(f){ return f.tagName==='SELECT' ? f.value==='all' : !f.value; }
  function inView(f,v){ var l=f.closest('label').getAttribute('data-view'); return !l||l===(v||view); }
  // The same steps as the index: subscripts, accents, case and punctuation make no difference.
  function fold(v){ return String(v||'').normalize('NFKD').replace(/[\\u0300-\\u036f]/g,'').toLowerCase().replace(/[^\\p{L}\\p{N}_./]+/gu,' ').trim(); }
  function remember(){
    var state={first:page*size.value,size:size.value,chosen:chosen,view:view}; fields.forEach(function(f){state[f.name]=f.value;});
    try { sessionStorage.setItem(KEY,JSON.stringify(state)); } catch(err) {}
  }
  function tools(r){
    if(r._tools) return; r._tools=true;
    var b=document.createElement('button'); b.type='button'; b.className='rowmore linkbtn'; b.textContent='More about this source';
    b.setAttribute('aria-expanded','false'); b.setAttribute('aria-label','More about this source: '+r.querySelector('.source-title').textContent);
    var holder=document.createElement('td'); holder.className='rowmore'; holder.appendChild(b); r.appendChild(holder);
    var d=DOCS[r.dataset.doc]; if(!d) return;
    var box=document.createElement('details'); box.className='citation-choice';
    box.innerHTML='<summary>Cite</summary><div class="citebar"><button type="button" class="cite">Copy citation</button><button type="button" class="export" data-one="bibtex">BibTeX</button><button type="button" class="export" data-one="ris">RIS</button></div>';
    box.querySelector('summary').setAttribute('aria-label','Cite '+titleOf(d)); box.querySelector('.cite').setAttribute('data-cite',d.ci);
    r.children[4].appendChild(box);
  }
  function show(){
    var per=shownSize=+size.value, pages=Math.max(1,Math.ceil(found.length/per));
    page=Math.min(Math.max(page,0),pages-1);
    var from=page*per, visible=found.slice(from,from+per);
    every.forEach(function(r){r.hidden=true;});
    var ask=asked(view);
    visible.forEach(function(r){ r.hidden=false; tools(r); relevant(r,ask); body.appendChild(r); });
    where.textContent=found.length ? 'Page '+(page+1)+' of '+pages : '';
    said.innerHTML=found.length ? 'Showing '+fmt(from+1)+'–'+fmt(from+visible.length)+' of <b>'+fmt(found.length)+'</b> '+noun(found.length)+'.' : 'Showing <b>0</b> '+noun(0)+'.';
    previous.disabled=page===0; next.disabled=page>=pages-1;
    pager.hidden=!found.length; tableBox.hidden=!found.length; empty.hidden=!!found.length;
    downloads.forEach(function(b){b.disabled=!found.length;}); saved.textContent='';
    remember();
  }
  // What a row says: its name, everything about the document itself, and each use of it on this page with its own places and projects.
  function text(r){
    if(r._text) return r._text;
    var d=DOCS[r.dataset.doc]||{}, i=(r.dataset.s||'').indexOf(' | '), t;
    if(i>=0) t={name:r.dataset.s.slice(0,i),own:r.dataset.s,scope:r.dataset.scope||''};
    else t={name:fold(r.querySelector('.source-title').textContent+' '+(r.dataset.project||'')),own:fold([].slice.call(r.children,0,5).map(function(c){return c.textContent;}).join(' ')+' '+(r.dataset.publisher||'')+' '+(d.doi||'')),scope:(r.dataset.region||'')+'|'+(r.dataset.countries||'')};
    t.uses=[].slice.call(r.querySelectorAll('.uses li')).map(function(li){
      return {li:li,said:fold(li.textContent),all:fold(li.textContent+' '+(li.dataset.t||'')+' '+(li.dataset.p||'')),places:li.dataset.c||'',project:li.dataset.p||''};
    });
    return r._text=t;
  }
  function has(list,v){ return (list||'').split('|').indexOf(v)>=0; }
  // A word matches the start of a word. Addresses, numbers and scripts without spaces match anywhere.
  function holds(t,w){
    if(/[./\\d]|[\\u0e00-\\u0eff\\u3040-\\u30ff\\u3400-\\u9fff\\uac00-\\ud7af]/.test(w)) return t.indexOf(w)>=0;
    for(var i=t.indexOf(w);i>=0;i=t.indexOf(w,i+1)) if(!i||!/[\\p{L}\\p{N}]/u.test(t[i-1])) return true;
    return false;
  }
  function wordsOf(q){ return fold((q||'').replace(/https?:\\/\\/(dx\\.)?doi\\.org\\//i,'')).split(' ').map(function(w){return w.replace(/^[./]+|[./]+$/g,'');}).filter(Boolean); }
  // The words, the country and the project must meet in one use of the document, or in the document itself. Words and places from unrelated uses are never combined.
  function meets(r,words,place,project){
    var t=text(r), rest=words.filter(function(w){return !holds(t.own,w);});
    if(!rest.length&&(!place||has(t.scope,place))&&(!project||(!t.uses.length&&has(r.dataset.project,project)))) return true;
    return t.uses.some(function(u){
      return rest.every(function(w){return holds(u.all,w);})&&(!place||has(u.places,place)||(!u.places&&has(t.scope,place)))&&(!project||holds(u.all,fold(project))||(!u.project&&has(r.dataset.project,project)&&holds(t.own,fold(project))));
    });
  }
  // The uses that answer the search, those that say it in their own words first.
  function answers(r,words,place,project){
    var t=text(r); if(!words.length&&!place&&!project) return [];
    var fits=t.uses.filter(function(u){return (!place||has(u.places,place))&&(!project||holds(u.all,fold(project)));});
    if(!words.length) return fits.length<t.uses.length?fits:[];
    var full=fits.filter(function(u){return words.every(function(w){return holds(u.all,w);});});
    if(!full.length){
      var rest=words.filter(function(w){return !holds(t.own,w);});
      if(rest.length) full=fits.filter(function(u){return rest.every(function(w){return holds(u.all,w);});});
    }
    var direct=function(u){return words.every(function(w){return holds(u.said,w);})?0:1;};
    return full.map(function(u,i){return [direct(u),i,u];}).sort(function(a,b){return a[0]-b[0]||a[1]-b[1];}).map(function(x){return x[2];});
  }
  function asked(v){
    var values={}; fields.forEach(function(s){values[s.name]=inView(s,v)?s.value:(s.tagName==='SELECT'?'all':'');});
    values.words=wordsOf(values.q); values.place=values.region==='all'?'':values.region; values.about=values.project==='all'?'':values.project;
    return values;
  }
  // Matching uses come first, above the full list. The number is counted from the links themselves.
  function relevant(r,ask){
    var box=r.querySelector('.uses'); if(!box) return;
    var old=r.querySelector('.relevant'); if(old) old.remove();
    var hits=answers(r,ask.words,ask.place,ask.about), n=text(r).uses.length, label=box.firstChild;
    label.textContent=hits.length?(n===1?'View the 1 reference':'View all '+fmt(n)+' references'):'Used in '+fmt(n)+(n===1?' place':' places');
    if(!hits.length) return;
    var part=document.createElement('div'); part.className='relevant';
    part.innerHTML='<b>Relevant to your search</b><ul></ul>';
    var list=part.lastChild;
    hits.forEach(function(u,i){ var li=u.li.cloneNode(true); li.hidden=i>=5; list.appendChild(li); });
    if(hits.length>5){
      var b=document.createElement('button'); b.type='button'; b.className='linkbtn'; b.setAttribute('data-more-uses',''); b.textContent='Show '+fmt(hits.length-5)+' more that match'; part.appendChild(b);
    }
    box.parentNode.insertBefore(part,box);
  }
  function matching(v){
    var ask=asked(v), words=ask.words;
    var out=(v==='all'?documents:archive).filter(function(r){
      var d=r.dataset;
      if(ask.time!=='all'&&daysBetween(latest,d.date)>=parseInt(ask.time,10)) return false;
      if(['lifecycle','sector','source','group','publisher'].some(function(k){return ask[k]!=='all'&&d[k]!==ask[k];})) return false;
      if(['component','section'].some(function(k){return ask[k]!=='all'&&!has(d[k],ask[k]);})) return false;
      if(ask.year!=='all'&&(d.year||(d.published||'').slice(0,4))!==ask.year) return false;
      return (!words.length&&!ask.place&&!ask.about)||meets(r,words,ask.place,ask.about);
    });
    if(v==='all'&&words.length){
      // Documents named by the words come before documents that only mention them.
      var score=function(r){ var t=text(r).name; return words.every(function(w){return holds(t,w);})?0:1; };
      out=out.map(function(r,i){return [score(r),i,r];}).sort(function(a,b){return a[0]-b[0]||a[1]-b[1];}).map(function(x){return x[2];});
    }
    return out;
  }
  // The row, profile or list item on this page that a use refers to.
  function place(link){
    var li=link.closest('li'), anchor=document.getElementById(link.getAttribute('href').slice(1)); if(!anchor) return null;
    var d=DOCS[link.closest('tr').dataset.doc]||{}, address=[d.url,d.ou].concat([].slice.call(li.querySelectorAll('a[target]')).map(function(a){return a.href;})).filter(Boolean).map(function(u){return u.split('#')[0];});
    var heading=/^H[23]$/.test(anchor.tagName), box=heading?anchor.parentNode:anchor;
    var said=fold(link.textContent.replace(/^[^:]*: /,'')).split(' ').filter(function(w){return w.length>2;}), project=fold(li.dataset.p||''), best=null, top=0;
    said=said.filter(function(w){return !/^(the|and|that|for|with|from|of)$/.test(w)&&(' '+project+' ').indexOf(' '+w+' ')<0;});
    // Under a heading, the search stays between that heading and the next one of the same or a higher rank.
    var after=heading?anchor:null, until=null;
    if(after) until=[].slice.call(document.querySelectorAll(anchor.tagName==='H2'?'h2':'h2,h3')).filter(function(h){return (after.compareDocumentPosition(h)&4)&&!h.closest('article,.library-row');})[0]||null;
    [].slice.call(box.querySelectorAll('tr,li,article,p,figure,dl>div,details:not(.citation-choice)')).forEach(function(x){
      if(x.closest('.library-row,.sectionnav,.citation-choice')||x.closest('thead')) return;
      if(after&&(!(after.compareDocumentPosition(x)&4)||until&&(until.compareDocumentPosition(x)&4))) return;
      var panel=x.tagName==='DETAILS', t=x._said||(x._said=fold((panel?x.firstChild:x).textContent)), words=said.filter(function(w){return holds(t,w);}).length/(said.length||1);
      var around=x.closest('article'), named=project&&(t.indexOf(project)>=0||!!around&&fold((around.querySelector('h3')||around).textContent).indexOf(project)>=0), cites=[].slice.call(x.querySelectorAll('a[target]')).some(function(a){return address.indexOf(a.href.split('#')[0])>=0;});
      if(project&&!named&&!panel) return;
      var score=words+(named?1:0)+(cites?1:0)-Math.min(t.length,2000)/2000;
      if(words+(named?1:0)+(cites?1:0)>=(panel?.5:1)&&score>top){ top=score; best=x; }
    });
    return best||anchor;
  }
  function visit(link,again){
    var marked=document.querySelector('.sought'), profile=document.getElementById(link.getAttribute('href').slice(1));
    // A country profile is shown by the country explorer.
    if(profile&&profile.classList.contains('profile')&&!profile.getClientRects().length&&!again){
      location.replace('#map/'+profile.id.slice(8)+'/profile/operating'); setTimeout(function(){visit(link,true);},60); return;
    }
    var to=place(link); if(!to) return;
    if(marked) marked.classList.remove('sought');
    for(var box=to.closest('details');box;box=box.parentElement&&box.parentElement.closest('details')) box.open=true;
    to.classList.add('sought'); if(!to.hasAttribute('tabindex')) to.setAttribute('tabindex','-1');
    to.scrollIntoView({block:'center',behavior:'instant'}); to.focus({preventScroll:true});
  }
  function apply(keep){
    fields.forEach(function(f){ f.closest('label').hidden=!inView(f); });
    views.forEach(function(b){ b.setAttribute('aria-pressed',b.getAttribute('data-library')===view?'true':'false'); });
    found=matching(view); if(!keep) page=0;
    var used=fields.filter(function(f){return inView(f)&&!isDefault(f);}).map(function(f){
      return f.closest('label').firstChild.textContent.trim().replace(/^Search.*/,'Search')+': '+(f.tagName==='SELECT'?f.options[f.selectedIndex].text:f.value);
    });
    active.textContent=used.length ? 'Active filters. '+used.join('; ') : 'No filters are active.';
    show();
    var rest=view==='all'?'archive':'all', n=used.length?matching(rest).length:0;
    other.hidden=!n;
    other.firstChild.textContent=rest==='archive' ? fmt(n)+(n===1?' archive record also matches':' archive records also match')+'. Show the developments archive' : fmt(n)+(n===1?' document also matches':' documents also match')+'. Show all evidence';
  }
  function look(v){ view=v; apply(); }
  function clear(){ fields.forEach(function(f){ f.value=f.tagName==='SELECT'?'all':''; }); apply(); }
  // A country profile opens the library with that country selected.
  document.addEventListener('click',function(e){
    var a=e.target.closest('[data-library-country]'); if(!a) return;
    fields.forEach(function(f){ f.value=f.tagName==='SELECT'?'all':''; if(f.name==='region'){ f.value=a.getAttribute('data-library-country'); if(f.selectedIndex<0) f.value='all'; } });
    look('all');
  });
  function turn(step){ page+=step; show(); document.getElementById('evidence-results').scrollIntoView({block:'start'}); }
  views.forEach(function(b){ b.addEventListener('click',function(){look(b.getAttribute('data-library'));}); });
  other.firstChild.addEventListener('click',function(){ look(view==='all'?'archive':'all'); views[view==='all'?0:1].focus(); });
  // Typing is handled as it happens. Handling it again when the box loses focus would redraw the list under the reader's click.
  filters.addEventListener('change',function(e){ if(e.target.tagName==='SELECT') apply(); }); filters.addEventListener('input',function(e){ if(e.target.tagName!=='SELECT') apply(); });
  // A new page length keeps the first record in view on its page, and the reader's place and focus.
  function resize(value){
    var first=found[page*shownSize], on=document.activeElement, table=document.getElementById('evidence-table');
    var row=on&&table.contains(on)?on.closest('tr'):null, mark=row||[].slice.call(body.children).filter(function(r){return !r.hidden&&r.getBoundingClientRect().bottom>0;})[0];
    var box=table.getBoundingClientRect(), reading=box.top<window.innerHeight&&box.bottom>0, before=mark&&mark.getBoundingClientRect().top;
    size.value=value; page=Math.max(0,Math.floor(found.indexOf(row&&!row.hidden?row:first)/+value)); show();
    if(row&&!row.hidden) on.focus({preventScroll:true});
    if(reading&&mark&&!mark.hidden) window.scrollBy({top:mark.getBoundingClientRect().top-before,behavior:'instant'});
  }
  size.addEventListener('change',function(){chosen=true;resize(size.value);});
  narrow.addEventListener('change',function(){ if(!chosen&&size.value!==usual()) resize(usual()); });
  previous.addEventListener('click',function(){turn(-1);}); next.addEventListener('click',function(){turn(1);});
  document.getElementById('evidence-clear').addEventListener('click',clear);
  document.getElementById('evidence-clear-empty').addEventListener('click',function(){clear();fields[0].focus();});
  document.getElementById('evidence-table').addEventListener('click',function(e){
    var one=e.target.closest('[data-one]');
    if(one){ var d=DOCS[one.closest('tr').dataset.doc]; if(one.getAttribute('data-one')==='ris') file(ris(d),d.id+'.ris','application/x-research-info-systems;charset=utf-8'); else file(bibtex(d),d.id+'.bib','application/x-bibtex;charset=utf-8'); return; }
    var inside=e.target.closest('a[href^="#"]');
    if(inside){
      left={doc:inside.closest('tr').dataset.doc,text:inside.textContent}; back.hidden=false; remember();
      if(inside.classList.contains('uselink')) setTimeout(function(){visit(inside);},60);
      return;
    }
    var more=e.target.closest('[data-more-uses]');
    if(more){ var hid=[].slice.call(more.parentNode.querySelectorAll('li[hidden]')); hid.forEach(function(x){x.hidden=false;}); more.remove(); if(hid[0]) hid[0].querySelector('a').focus(); return; }
    var b=e.target.closest('button.rowmore'); if(!b) return;
    var open=b.closest('tr').classList.toggle('open');
    b.textContent=open?'Show less':'More about this source'; b.setAttribute('aria-expanded',open?'true':'false');
  });
  back.addEventListener('click',function(e){
    e.preventDefault(); back.hidden=true;
    // The row may have been drawn again, so the link is found by its document and its words.
    var row=left&&found.filter(function(r){return r.dataset.doc===left.doc&&!r.hidden;})[0];
    var to=row&&[].slice.call(row.querySelectorAll('a[href^="#"]')).filter(function(a){return a.textContent===left.text&&a.getClientRects().length;})[0]||row&&row.querySelector('.uses summary')||document.getElementById('evidence-results');
    history.pushState(null,'','#evidence');
    to.scrollIntoView({block:'center',behavior:'instant'}); if(to.focus) to.focus({preventScroll:true});
  });
  try {
    var kept=JSON.parse(sessionStorage.getItem(KEY)||'null');
    if(kept){ fields.forEach(function(f){ if(kept[f.name]!=null) f.value=kept[f.name]; if(f.tagName==='SELECT'&&f.selectedIndex<0) f.value='all'; });
      // Only a number that the reader chose is kept. Otherwise this screen decides.
      chosen=!!kept.chosen; if(chosen){ size.value=kept.size; if(size.selectedIndex<0){ size.value=usual(); chosen=false; } } page=Math.floor((+kept.first||0)/+size.value); view=kept.view==='archive'?'archive':'all'; }
  } catch(err) {}
  document.getElementById('evidence-controls').hidden=false;
  apply(true);

  var LABELS=__LABELS__;
  function label(kind,v){ return (LABELS[kind]&&LABELS[kind][v])||v; }
  // Each document once, in the order shown, for every page of results.
  function cited(){ var seen={}; return found.map(function(r){return DOCS[r.dataset.doc];}).filter(function(d){ if(!d||seen[d.id]) return false; seen[d.id]=1; return true; }); }
  function references(make,name,type){
    var list=cited(); if(!list.length) return;
    file(list.map(make).join('\\r\\n'),name,type);
    var without=view==='archive'?found.filter(function(r){return !DOCS[r.dataset.doc];}).length:0;
    saved.textContent=fmt(list.length)+(list.length===1?' document':' documents')+' saved'+(view==='archive'?' from '+fmt(found.length)+' records'+(without?'. '+fmt(without)+' records have no document to cite':''):'')+'.';
  }
  document.getElementById('evidence-bibtex').addEventListener('click',function(){ references(bibtex,'co2crc-ccs-evidence-__DATE__.bib','application/x-bibtex;charset=utf-8'); });
  document.getElementById('evidence-ris').addEventListener('click',function(){ references(ris,'co2crc-ccs-evidence-__DATE__.ris','application/x-research-info-systems;charset=utf-8'); });
  document.getElementById('evidence-export').addEventListener('click',function(){
    if(!found.length) return;
    var lines;
    if(view==='all'){
      lines=[line(['Document reference','Evidence type','Publisher','Authors','Title','English translation of the title','Published in','Edition','Publication date','Period covered','DOI','Link','Language','Conditions of use','Checking status','Address of an original that was not read','Found through','Other sources the record names','Date revised','Date accessed','Date checked','Date recorded by CO2CRC','Related projects','Countries','Used in','Pages and tables used','Archive records','Correction reference','Attribution'])];
      cited().forEach(function(d){
        lines.push(line([d.id,d.ty,d.pb,(d.au||'').split('|').join('; '),d.ti||(d.ds?'Title not recorded. Described as: '+d.ds:'Title not recorded'),d.tt,d.jo,d.ed,d.dt||(d.nd?'n.d.':''),d.pe,d.doi,d.url,d.lg,d.ri,d.st,d.ou,d.dv,d.al,d.rv,d.ac,d.vf,d.re,d.pr,d.co,d.se,d.pl,d.n,d.cr,'CO2CRC source library, __EDITION__ edition']));
      });
      save(lines,'co2crc-ccs-evidence-__DATE__.csv');
    } else {
      lines=[line(['Recorded by CO2CRC','Period covered by the periodic report','Original publication date','Headline as recorded','Original title of the document','Country or region','All countries covered','Related project or initiative','Register link','Development stage','Project progress','Part of the CCS chain',
        'Publisher','Source type','Source link','Found through','Reported amount (original currency)','Currency','Funding status','Reported capacity (million tonnes per year)','Correction reference','Document reference','Attribution'])];
      // Every record that matches the filters, not only the page on screen.
      found.forEach(function(r){
        var d=r.dataset;
        lines.push(line([d.recorded,d.period,d.published,r.querySelector('.source-title').textContent,(DOCS[d.doc]||{}).ou?'':(DOCS[d.doc]||{}).ti,label('region',d.region),(d.countries||'').split('|').join('; '),d.project,d.register,label('lifecycle',d.lifecycle),d.progress,
          d.component.split('|').map(function(v){return label('component',v);}).join('; '),d.publisher,d.kind,d.url,d.found,d.amount,d.currency,d.status,d.capacity,d.correction,d.doc,'CO2CRC source library, __EDITION__ edition']));
      });
      save(lines,'co2crc-ccs-developments-__DATE__.csv');
    }
    saved.textContent=fmt(lines.length-1)+' '+noun(lines.length-1)+' saved.';
  });
})();
</script>"""
