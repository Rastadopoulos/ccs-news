#!/usr/bin/env python3
"""One layout for every chart: finding, subtitle, graphic, interpretation, qualification, source and actions.

A plot is drawn once, as HTML for the page and as plain data for the downloadable image, so both show the same values.
Bars start at zero. A missing value keeps its place, is labelled, and is never drawn or saved as zero.
"""

from __future__ import annotations

import json
import re
from typing import NamedTuple

import dashboard_editorial as ed
from dashboard_design import cite, export, public_json, table
from dashboard_editorial import esc

SPAN = re.compile(r"\b((?:19|20)\d\d)–((?:19|20)\d\d)\b")


class Plot(NamedTuple):
    """`blocks` holds what `html` shows, for the image that a reader downloads."""
    html: str
    blocks: list


def plain(html: str) -> str:
    return re.sub(r"\s+([.,;:])", r"\1", ed.reader_text(html)).strip()


def keys(items: list[tuple[str, str]]) -> str:
    return '<ul class="keys">' + "".join(f'<li><i class="{fill}"></i>{esc(text)}</li>' for fill, text in items) + "</ul>"


def bars(items: list[tuple[str, str, float, str, str]], top: float) -> Plot:
    """(label, note, value, text beside the bar, fill). Every bar starts at zero on one scale."""
    html = "".join(f'<div class="hrow"><div><b>{esc(label)}</b>{f"<small>{esc(note)}</small>" if note else ""}</div>'
                   f'<div class="track"><i class="{fill}" style="width:{100 * value / top:.2f}%"></i><span>{esc(text)}</span></div></div>' for label, note, value, text, fill in items)
    return Plot(html, [{"k": "bars", "items": [{"label": label, "note": note, "v": value, "text": text, "fill": fill} for label, note, value, text, fill in items]}])


def change(items: list[dict], drawn: str) -> Plot:
    """Percentage changes on one scale that includes zero. `drawn` is the page's own drawing of the same items."""
    return Plot(drawn, [{"k": "bars", "items": [{"label": i["name"], "note": i["values"], "v": i["change"], "text": i["text"], "fill": "f-teal" if n else "f-blue"} for n, i in enumerate(items)]}])


def stack(parts: list[tuple[str, float, str, str]]) -> Plot:
    """(label, share of the whole, text, fill). One bar divided into parts that add up to the whole."""
    html = ('<div class="stack">' + "".join(f'<i class="{fill}" style="flex:{share:.6f} 1 0"></i>' for _, share, _, fill in parts) + '</div><ul class="stacklab">'
            + "".join(f'<li><i class="{fill}"></i><span><b>{esc(label)}</b>{esc(text)}</span></li>' for label, _, text, fill in parts) + "</ul>")
    return Plot(html, [{"k": "stack", "parts": [{"label": label, "v": share, "text": text, "fill": fill} for label, share, text, fill in parts]}])


def years_plot(cols: list[dict], top: float, label_years: set, short: bool = False, name: str = "") -> Plot:
    """Columns by year from zero. `parts` are (fill, value) from top to bottom. A part without a value is None and is not drawn."""
    out, ticks = [], []
    for i, col in enumerate(cols):
        shown = col["year"] in label_years
        # Two labels side by side do not fit on a phone, so the second one waits until the period is narrowed.
        close = " close" if shown and i and cols[i - 1]["year"] in label_years and len(cols) > 12 else ""
        # Values for the other years appear once the reader narrows the period.
        text = f'<b>{esc(col["text"])}</b>' if shown else f'<b style="display:none">{esc(col["text"])}</b>'
        segments = "".join(f'<i class="{fill}" style="height:{88 * v / top:.2f}%"></i>' for fill, v in col["parts"] if v)
        gap = " gap" if col["missing"] else ""
        out.append(f'<div class="y{close}{gap}" title="{esc(col["title"])}">{text}{segments}</div>')
        ticks.append(f'<span class="t{close}"><em{"" if shown else chr(32) + "style=" + chr(34) + "display:none" + chr(34)}>{esc(col["year"])}</em></span>')
    html = f'<div class="years{" short" if short else ""}">{"".join(out)}</div>' + ("" if short else f'<div class="ticks">{"".join(ticks)}</div>')
    block = {"k": "columns", "name": name, "short": short, "top": top, "cols": [{"y": c["year"], "text": c["text"], "mark": c["year"] in label_years, "gap": bool(c["missing"]), "parts": [[f, v] for f, v in c["parts"] if v]} for c in cols]}
    return Plot(html, [block])


def windows(n: int, first: str) -> str:
    """Period controls, offered only where the series is long enough for them."""
    choices = [(5, "5 years"), (10, "10 years")] if n > 10 else [(5, "5 years")] if n > 5 else []
    if not choices:
        return ""
    return ('<div class="range" role="group" aria-label="Period shown" hidden>' + "".join(f'<button type="button" data-years="{y}" aria-pressed="false">{t}</button>' for y, t in choices)
            + f'<button type="button" data-years="0" aria-pressed="true">Since {esc(first)}</button></div>')


# What a saved file is called. A reader should know the subject, the period and the edition without opening it.
SUBJECTS = {"growth": "facilities-and-design-capacity", "history": "operating-facilities-and-capacity", "history-pipeline": "capacity-by-development-stage", "history-storage": "annual-storage",
            "pipeline": "capacity-by-stage", "emissions-chart": "capacity-and-global-emissions", "composition": "cumulative-storage-by-type", "gorgon-share": "gorgon-share-injected",
            "programme-limits": "government-programme-limits", "us-payments": "us-award-payments"}


def saved_as(key: str, *texts: str) -> str:
    """The subject and the period of a saved chart, such as `annual-storage-1996-to-2025`."""
    subject = SUBJECTS.get(key) or re.sub(r"^performance-([a-z]{2})-(.+)$", r"\2-\1-annual-quantity", key)
    found = next((y for y in (re.findall(r"\b(?:19|20)\d\d(?:–\d\d(?!\d))?", t) for t in texts) if y), [])
    period = "-to-".join(dict.fromkeys([min(found), max(found)])).replace("–", "-") if found else ""
    return f"{subject}-{period}" if period else subject


def picture(c, key: str, finding: str, subtitle: str, plot: Plot, text: str, limit: str, source: str, legend: list | None = None) -> str:
    """The buttons that save the chart, and everything the saved image must say for itself."""
    spec = {"title": plain(finding), "subtitle": plain(subtitle), "text": plain(text), "limit": plain(limit), "source": plain(source), "legend": legend or [], "blocks": plot.blocks,
            "file": f'co2crc-ccs-{saved_as(key, plain(subtitle), plain(finding))}-edition-{c.build_date}', "by": f"CO2CRC, {ed.PUBLICATION}, edition of {ed.long_date(c.build_date)}"}
    return (f'<p class="dl" role="group" aria-label="Download chart: {esc(plain(finding))}"><span>Download chart</span> <button type="button" class="export" data-chart="{esc(key)}" data-as="png">PNG</button> '
            f'<button type="button" class="export" data-chart="{esc(key)}" data-as="svg">SVG</button></p><script type="application/json" id="{esc(key)}-chart">{public_json(spec)}</script>')


def figure(c, key: str, finding: str, subtitle: str, plot: Plot, text: str, limit: str, source: str, head: list[str], rows: list[list], sources: list, calculation: str = "", described: str = "",
           numeric: tuple = (), named: str = "", foot: list | None = None, raw: list[list] | None = None, raw_head: list[str] | None = None, legend: list | None = None, more: str = "", detail: str = "") -> str:
    """The standard chart. Everything here is text for readers; `subtitle`, `text`, `limit` and `source` may hold links.

    `rows` are the formatted cells of the table. `raw` holds the same rows at full precision for the download, with an
    empty cell and a status where no figure exists. `named` is the descriptive title used in citations.
    """
    named = named or plain(subtitle)
    data = table(head, [[esc(x) for x in r] for r in rows], [esc(x) for x in foot] if foot else None, caption=esc(named), numeric=numeric)
    saved = raw or rows
    return (f'<figure class="fig" id="{esc(key)}"><figcaption><b>{esc(finding)}</b><span class="sub">{subtitle}</span></figcaption>'
            f'<div class="plot" role="img" aria-label="{esc(plain(described or named))}">{plot.html}</div>{keys(legend) if legend else ""}{more}'
            f'<p class="read">{text}</p>' + (f'<p class="limit">{limit}</p>' if limit else "") + f'<p class="source-note">Source: {source}</p>{detail}'
            f'<div class="tools"><details><summary>View data ({len(rows)} rows)</summary>{data}</details>'
            + export(key, "Download CSV", raw_head or head, saved) + picture(c, key, finding, subtitle, plot, text, limit, source, legend)
            + cite(c, named, sources, calculation, f"Cite {named[:1].lower() + named[1:] if named[1:2].islower() else named}") + '<a class="how-link noprint" href="#methodology">Methodology</a></div></figure>')


def split_periods(value: str) -> list[str]:
    return ["–".join(s) for s in SPAN.findall(value)]


CHART_SCRIPT = """<script>
(function(){
  // A chart is saved from the values on the page, in the period the reader has chosen. Nothing is fetched.
  var FILL={'f-blue':'__BLUE__','f-teal':'url(#teal)','f-coral':'url(#coral)','f-mid':'url(#mid)','f-pale':'#FFFFFF','f-part':'url(#part)'};
  var BLUE='__BLUE__',INK='__INK__',SLATE='__SLATE__',FONT='Arial,Helvetica,sans-serif',W=1200,M=48,ruler=document.createElement('canvas').getContext('2d');
  function safe(v){ return String(v==null?'':v).replace(/[&<>"]/g,function(c){ return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]; }); }
  function wide(text,size,bold){ ruler.font=(bold?'bold ':'')+size+'px Arial,Helvetica,sans-serif'; return ruler.measureText(text).width; }
  function wrap(text,size,bold,max){
    var lines=[],now='';
    String(text).split(/\\s+/).filter(Boolean).forEach(function(w){ var next=now?now+' '+w:w; if(now&&wide(next,size,bold)>max){ lines.push(now); now=w; } else now=next; });
    if(now) lines.push(now); return lines;
  }
  function chosen(fig){ return +(fig&&fig.getAttribute('data-shown')||0); }
  function years(spec){ var b=spec.blocks.filter(function(x){return x.k==='columns';})[0]; return b?b.cols.map(function(x){return x.y;}):[]; }
  function narrowed(text,all,n){ return n&&all.length>n ? String(text).split(all[0]+'–'+all[all.length-1]).join(all[all.length-n]+'–'+all[all.length-1]) : text; }
  function draw(spec,n){
    var out=[],y=M,all=years(spec);
    function text(x,yy,s,size,fill,bold,anchor){ out.push('<text x="'+x.toFixed(1)+'" y="'+yy.toFixed(1)+'" font-size="'+size+'" fill="'+fill+'"'+(bold?' font-weight="bold"':'')+(anchor?' text-anchor="'+anchor+'"':'')+'>'+safe(s)+'</text>'); }
    function para(s,size,fill,bold,gap,x,max){ if(!s) return; wrap(s,size,bold,max||W-2*M).forEach(function(l){ y+=size*1.35; text(x||M,y,l,size,fill,bold); }); y+=gap; }
    function box(x,yy,w,h,fill){ out.push('<rect x="'+x.toFixed(2)+'" y="'+yy.toFixed(2)+'" width="'+Math.max(w,0).toFixed(2)+'" height="'+Math.max(h,0).toFixed(2)+'" fill="'+(FILL[fill]||fill)+'"'+(fill==='f-pale'||fill==='f-part'?' stroke="'+BLUE+'" stroke-width="2"':'')+'/>'); }
    function rule(x1,y1,x2,y2,c,w){ out.push('<line x1="'+x1.toFixed(1)+'" y1="'+y1.toFixed(1)+'" x2="'+x2.toFixed(1)+'" y2="'+y2.toFixed(1)+'" stroke="'+c+'" stroke-width="'+w+'"/>'); }
    function rows(b){
      var low=0,high=0; b.items.forEach(function(i){ low=Math.min(low,i.v); high=Math.max(high,i.v); });
      var x0=M+340,room=W-M-x0-190,span=(high-low)||1,zero=x0+room*-low/span,from=y+8;
      b.items.forEach(function(i){
        var a=wrap(i.label,20,true,320),t=wrap(i.note||'',16,false,320),h=Math.max(a.length*26+t.length*21,44),yy=y+8,mid=y+8+h/2,w=room*Math.abs(i.v)/span,left=i.v<0?zero-w:zero;
        a.forEach(function(l){ yy+=22; text(M,yy,l,20,INK,true); yy+=4; }); t.forEach(function(l){ yy+=18; text(M,yy,l,16,SLATE); yy+=3; });
        box(left,mid-19,Math.max(w,3),38,i.fill); text(Math.max(left+w,zero)+12,mid+7,i.text,20,INK,true); y+=h+16;
      });
      rule(zero,from-4,zero,y-4,INK,2); y+=12;
    }
    function cols(b,x0,room,tall){
      var c=n&&b.cols.length>n?b.cols.slice(-n):b.cols,every=c.length<=12,step=room/c.length,size=c.length<=5?20:16,base=y+tall,top=b.top,last=-1e9;
      if(n&&c.length<b.cols.length) top=Math.max.apply(null,c.map(function(k){ return k.parts.reduce(function(s,p){return s+p[1];},0); }))||b.top;
      var full=tall-size*1.6;
      c.forEach(function(k,i){
        var bar=Math.min(step*(c.length>12?.86:.62),90),x=x0+step*i+(step-bar)/2,yy=base,total=k.parts.reduce(function(s,p){return s+p[1];},0);
        k.parts.slice().reverse().forEach(function(p){ var h=full*p[1]/top; yy-=h; box(x,yy,bar,h,p[0]); });
        var half=wide(k.text,size,true)/2;
        if(every||k.mark){ if(x+bar/2-half>last+6){ text(x+bar/2,yy-7,k.text,k.gap?size-2:size,k.gap?SLATE:INK,!k.gap,'middle'); last=x+bar/2+half; } }
        if(!b.short&&(every||k.mark)) text(x+bar/2,base+size*1.35,k.y,size,SLATE,false,'middle');
      });
      rule(x0,base,x0+room,base,INK,2);
    }
    para(spec.title,30,BLUE,true,8); para(narrowed(spec.subtitle,all,n),19,SLATE,false,18);
    if(spec.legend.length){
      var x=M; y+=22; spec.legend.forEach(function(l){ var w=wide(l[1],18)+64; if(x+w>W-M&&x>M){ x=M; y+=30; } box(x,y-15,24,18,l[0]); text(x+34,y,l[1],18,INK); x+=w; }); y+=16;
    }
    spec.blocks.forEach(function(b){
      if(b.k==='bars') rows(b);
      else if(b.k==='stack'){
        var at=M,room=W-2*M; y+=10; b.parts.forEach(function(p){ box(at,y,room*p.v-3,58,p.fill); at+=room*p.v; }); y+=84;
        b.parts.forEach(function(p){ box(M,y-2,22,22,p.fill); text(M+34,y+15,p.label,19,INK,true); text(M+34+wide(p.label,19,true)+14,y+15,p.text,19,INK); y+=34; }); y+=8;
      }
      else if(b.k==='row'){
        var w=(W-2*M-36*(b.blocks.length-1))/b.blocks.length, start=y;
        b.blocks.forEach(function(k,i){ var x=M+i*(w+36); y=start+24; text(x,y,k.name,19,INK,true); y+=24; text(x,y,k.unit||'',16,SLATE); y+=6; cols(k,x,w,250); }); y=start+24+30+250+40;
      }
      else { if(b.name){ y+=22; text(M,y,b.name,17,INK,true); y+=4; } cols(b,M,W-2*M,b.short?90:360); y+=b.short?110:396; }
    });
    y+=6; para(spec.text,19,INK,false,8);
    if(spec.limit){ var top=y+4; para(spec.limit,17,INK,true,10,M+18,W-2*M-18); box(M,top,5,y-top-8,'#B45F06'); }
    para('Source: '+spec.source,15,SLATE,false,4); para(spec.by,15,SLATE,true,M-16);
    var defs='<defs><pattern id="teal" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="8" height="8" fill="#0095A5"/><rect width="3" height="8" fill="#007380"/></pattern>'+
      '<pattern id="coral" width="6" height="6" patternUnits="userSpaceOnUse"><rect width="6" height="6" fill="#F3776C"/><circle cx="3" cy="3" r="1.2" fill="'+INK+'"/></pattern>'+
      '<pattern id="mid" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#6BA5C9"/><rect width="4" height="8" fill="#2B7CAE"/></pattern>'+
      '<pattern id="part" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="7" height="7" fill="#FFFFFF"/><rect width="3" height="7" fill="'+BLUE+'"/></pattern></defs>';
    return {h:Math.ceil(y),svg:'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 '+W+' '+Math.ceil(y)+'" width="'+W+'" height="'+Math.ceil(y)+'" font-family="'+FONT+'" role="img"><title>'+safe(spec.title)+'</title><desc>'+safe(narrowed(spec.subtitle,all,n)+' '+spec.text+' '+spec.limit)+'</desc>'+defs+'<rect width="100%" height="100%" fill="#FFFFFF"/>'+out.join('')+'</svg>'};
  }
  function keep(blob,name){ var u=URL.createObjectURL(blob),a=document.createElement('a'); a.href=u; a.download=name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(function(){URL.revokeObjectURL(u);},2000); }
  function tell(b,words){ var s=b.parentNode.querySelector('.dlmsg'); if(!s){ s=document.createElement('span'); s.className='dlmsg'; s.setAttribute('role','status'); b.parentNode.appendChild(s); } s.textContent=''; setTimeout(function(){ s.textContent=words; },30); }
  document.addEventListener('click',function(e){
    var b=e.target.closest('[data-chart]'); if(!b) return;
    var key=b.getAttribute('data-chart'),spec=JSON.parse(document.getElementById(key+'-chart').textContent),n=chosen(document.getElementById(key)),made=draw(spec,n),name=narrowed(spec.file.replace('-to-','–'),years(spec),n).replace('–','-to-');
    var svg=new Blob([made.svg],{type:'image/svg+xml;charset=utf-8'});
    if(b.getAttribute('data-as')==='svg'){ keep(svg,name+'.svg'); tell(b,'Chart saved.'); return; }
    var img=new Image();
    // If the browser cannot make a picture, the reader still gets the drawing, which opens in any browser.
    function fallback(){ keep(svg,name+'.svg'); tell(b,'This browser could not make a PNG. The chart was saved as SVG.'); }
    img.onload=function(){
      try { var k=document.createElement('canvas'); k.width=W*2; k.height=made.h*2; k.getContext('2d').drawImage(img,0,0,k.width,k.height); k.toBlob(function(p){ if(p){ keep(p,name+'.png'); tell(b,'Chart saved.'); } else fallback(); },'image/png'); }
      catch(err){ fallback(); }
    };
    img.onerror=fallback; img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(made.svg);
  });
  // A shorter period changes the drawing, its description, the table, the citation and what is saved.
  [].slice.call(document.querySelectorAll('.range')).forEach(function(bar){
    var fig=bar.closest('.fig'); bar.hidden=false;
    var spec=JSON.parse(document.getElementById(fig.id+'-chart').textContent),all=years(spec),plot=fig.querySelector('.plot'),said=plot.getAttribute('aria-label'),sub=fig.querySelector('.sub'),was=sub.innerHTML,open=fig.querySelector('.tools summary'),label=open.textContent;
    var cites=[].slice.call(fig.querySelectorAll('[data-cite]')).map(function(b){ return [b,b.getAttribute('data-cite')]; });
    bar.addEventListener('click',function(e){
      var b=e.target.closest('button'); if(!b) return;
      [].slice.call(bar.querySelectorAll('button')).forEach(function(x){ x.setAttribute('aria-pressed',x===b?'true':'false'); });
      var n=+b.getAttribute('data-years'),short=n&&n<all.length;
      fig.setAttribute('data-shown',short?n:0);
      [].slice.call(fig.querySelectorAll('.years,.ticks')).forEach(function(row){
        var c=[].slice.call(row.children); c.forEach(function(x,i){ x.hidden=!!short&&i<c.length-n; }); row.classList.toggle('zoomed',!!short);
      });
      var rows=[].slice.call(fig.querySelectorAll('.tools tbody tr')); rows.forEach(function(r,i){ r.hidden=!!short&&i<rows.length-n; });
      open.textContent=short?'View data ('+n+' rows)':label;
      sub.innerHTML=narrowed(was,all,short?n:0);
      plot.setAttribute('aria-label',short?'Showing '+all[all.length-n]+' to '+all[all.length-1]+'. '+spec.blocks.filter(function(k){return !k.short;})[0].cols.slice(-n).map(function(k){return k.y+': '+k.text;}).join('; ')+'.':said);
      cites.forEach(function(p){ p[0].setAttribute('data-cite',narrowed(p[1],all,short?n:0)); });
    });
  });
  window.co2crcChart=draw;
})();
</script>"""


def script() -> str:
    from dashboard_design import BLUE, INK, SLATE
    return CHART_SCRIPT.replace("__BLUE__", BLUE).replace("__INK__", INK).replace("__SLATE__", SLATE)
