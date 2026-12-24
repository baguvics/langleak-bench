"""The shell every page shares (head, header, footer, the inline style and script) and the table parts.

The style is inline in every page and not in a site.css: each file then reads the same opened from a disk, on GitHub
Pages and on the Hugging Face static Space, with no second request; it is small."""
import json
import math
import re

from site_data import E, DATASET, DOI, DOI_URL, PAGES_URL, PYPI, REPO, SPACE

# file, menu name; the thinking and conversations pages exist only with thinking.json
PAGES = [("index.html", "Leaderboard"), ("models.html", "Models"), ("fixes.html", "Fixes"), ("languages.html", "Languages"),
         ("thinking.html", "Thinking on"), ("conversations.html", "Conversations"), ("experiments.html", "Experiments"),
         ("method.html", "Method")]

# a quant name is one word: no line break at its hyphen
QUANT = re.compile(r"(?<![\w-])((?:UD-)?(?:IQ|Q)\d(?:[\w.]*\w)?|BF16|F16|NVFP4(?:-F8)?)(?![\w])")


def nb(text):
    """Escaped text with quant names kept unbroken."""
    return QUANT.sub(r'<span class="q">\1</span>', E(str(text)))


CSS = """
:root{--bg:#fff;--ink:#14202e;--soft:#556375;--rule:#dfe5ec;--link:#1b5fc1;--dot:#123f85;--band:#dbe8fb;--edge:#4a7fca;
--mark:#ffe14d;--markink:#14202e;--panel:#f3f6fa;--focus:#1b5fc1;--h0:#f2f5f8;--h1:#fde3cf;--h2:#fbb98a;--h3:#ee7b3d;--h4:#a33a08;
--t1:#14202e;--t2:#14202e;--t3:#14202e;--t4:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#17212d;--ink:#e9eef4;--soft:#a9b7c6;--rule:#2f3d4d;--link:#8fbcff;--dot:#d3e5ff;
--band:#263f62;--edge:#6b98d8;--panel:#1f2c3b;--focus:#ffe14d;--h0:#1f2c3b;--h1:#4a3626;--h2:#7a4522;--h3:#cc6a30;--h4:#f6a86c;
--t1:#f3f6fa;--t2:#fff;--t3:#10161f;--t4:#10161f}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Segoe UI Variable Text","Segoe UI",system-ui,sans-serif;
font-variant-numeric:lining-nums}
.w{max-width:66rem;margin:0 auto;padding:0 1.5rem}
a{color:var(--link);text-underline-offset:.15em}
a:focus-visible,summary:focus-visible,button:focus-visible,.scroll:focus-visible{outline:3px solid var(--focus);outline-offset:2px}
header{border-bottom:1px solid var(--rule)}
header .w{display:flex;gap:.4rem 2.2rem;align-items:baseline;flex-wrap:wrap;padding-top:1rem;padding-bottom:1rem}
.logo{font-weight:700;color:var(--ink);text-decoration:none;font-size:1.06rem}
nav ul{list-style:none;margin:0;padding:0;display:flex;flex-wrap:wrap;gap:.2rem 1.25rem}
nav a{color:var(--soft);text-decoration:none;display:block;padding:.15rem 0;white-space:nowrap}
nav a[aria-current]{color:var(--ink);box-shadow:0 2px var(--ink)}
main.w{padding-top:2.4rem;padding-bottom:3.5rem}
h1{font-size:clamp(1.55rem,3.2vw,2.1rem);line-height:1.25;margin:0 0 .7rem;font-weight:650;letter-spacing:-.01em;max-width:46rem;text-wrap:balance}
h2{font-size:1.3rem;line-height:1.3;margin:3rem 0 .6rem}
h3{font-size:1.08rem;margin:2.2rem 0 .4rem}
h4{font-size:.98rem;margin:1.4rem 0 .3rem}
p,ul,ol{margin:.3rem 0 .9rem}
p,li,figcaption{max-width:46rem}
.lead{font-size:1.14rem;line-height:1.5;margin-bottom:1.4rem}
.soft,.note{color:var(--soft)}.note{font-size:.9rem}
.leak{font-size:clamp(1.35rem,3.1vw,2.15rem);line-height:1.4;margin:0 0 .5rem;font-weight:600;letter-spacing:-.01em;max-width:none;text-wrap:balance}
.gloss{color:var(--soft);font-size:.93rem;margin:0 0 2.2rem}
h1.finding{font-size:clamp(1.2rem,2.2vw,1.4rem);line-height:1.4;font-weight:600}
h1.finding+.lead{font-size:1rem;color:var(--soft)}
mark{background:var(--mark);color:var(--markink);padding:0 .12em;white-space:nowrap}
code{font-family:"Cascadia Mono",Consolas,ui-monospace,monospace;font-size:.9em}
pre{background:var(--panel);padding:.8rem 1rem;white-space:pre-wrap;overflow-wrap:anywhere;margin:.5rem 0 1rem;border-radius:4px}
.q{white-space:nowrap}
sup{line-height:0;font-size:.72rem}sup a{padding:0 .1rem}
table{border-collapse:collapse;width:100%;margin:.4rem 0 .8rem}
caption{text-align:left;color:var(--soft);padding-bottom:.8rem;font-size:.95rem}
th,td{text-align:left;font-weight:inherit;padding:.5rem .8rem .5rem 0;vertical-align:top;border-bottom:1px solid var(--rule)}
thead th{color:var(--soft);font-size:.85rem;vertical-align:bottom;border-bottom:1px solid var(--ink);padding-top:.2rem;padding-bottom:.35rem}
th button{font:inherit;color:inherit;background:none;border:0;padding:0;cursor:pointer;text-align:left}
th button::after{content:" \\2195";opacity:.55}
th[aria-sort=ascending] button::after{content:" \\2191";opacity:1}
th[aria-sort=descending] button::after{content:" \\2193";opacity:1}
tbody th{font-weight:600}
tbody th small,td small{display:block;font-weight:400;color:var(--soft);font-size:.83rem;line-height:1.45}
tr.grp th{font-weight:400;color:var(--soft);padding-top:1.5rem}
tr:target>*{background:var(--panel)}
.num{font-variant-numeric:lining-nums tabular-nums}
.share{width:100%}
.share .nm{overflow-wrap:anywhere}
.beside{display:block;font-weight:400;font-size:.86rem}
.share .rank{width:4.4rem;color:var(--soft);white-space:nowrap}
.share .nm{width:39%}
.share .nm>small{display:inline;margin-left:.45rem}
.share .val{width:10.5rem;white-space:nowrap}
.share .val b{display:inline-block;min-width:3rem;font-size:1.15rem;font-weight:650;line-height:1.3}
.share .val a{font-size:.83rem;white-space:nowrap}
.share .bar{padding-right:1.4rem}
.share .rng{width:6.4rem;color:var(--soft);font-size:.9rem;white-space:nowrap}
.phone{display:none}
.strip,.axis{position:relative;display:block}
.strip{height:1.5rem;background:repeating-linear-gradient(90deg,var(--rule) 0 1px,transparent 1px var(--g,33.333%))}
.strip i,.strip b{position:absolute;display:block}
.strip i{left:var(--l);width:var(--w);min-width:4px;top:.42rem;height:.66rem;background:var(--band);border:1.5px solid var(--edge);border-radius:.33rem}
.strip b{left:var(--v);top:.52rem;width:.46rem;height:.46rem;margin-left:-.23rem;border-radius:50%;background:var(--dot)}
.axis{height:1.2rem}.axis span{position:absolute;transform:translateX(-50%);white-space:nowrap}
.axis span:first-child{transform:none}.axis span:last-child{transform:translateX(-100%)}
details{margin:.2rem 0}
summary{cursor:pointer;color:var(--link);width:max-content;max-width:100%}
.more summary{font-weight:400;font-size:.83rem}
dl{display:grid;grid-template-columns:max-content minmax(0,1fr);gap:.1rem .8rem;margin:.4rem 0 .3rem;font-size:.84rem;font-weight:400}
dt{color:var(--soft)}dd{margin:0;overflow-wrap:anywhere}
.fn{color:var(--soft);font-size:.88rem;padding-left:1.3rem;margin:.6rem 0 1rem}
.plain td{font-size:.94rem}
.scroll{overflow-x:auto}
.tier .bar,.setup .bar{width:12rem;min-width:9rem;padding-right:1.4rem}
@media(min-width:641px){.tier th[scope=row]{width:29%}.tier td[data-l^="Thinking off"]{min-width:9.4rem}}
.map th button{white-space:nowrap}
.map thead th:nth-last-child(2) button{white-space:normal;width:2.7rem;text-align:center}
.map thead th:nth-last-child(2) abbr{white-space:normal}
.two{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:0 3rem}
.toc{list-style:none;padding:0;columns:3;column-gap:2rem;max-width:none}.toc li{break-inside:avoid;margin:.1rem 0}
.answers h3{margin:1.3rem 0 .2rem;font-size:1.02rem}
.mblock{margin:2.6rem 0 0}.mblock h3{margin:0 0 .2rem;font-size:1.15rem}
figure{margin:1.2rem 0 2rem}figure img{width:100%;height:auto;background:#fff;border:1px solid var(--rule);border-radius:4px}
figcaption{color:var(--soft);font-size:.9rem}
.map{border-collapse:separate;border-spacing:2px;width:auto;min-width:100%}
.map th,.map td{border:0;padding:.3rem .2rem;vertical-align:middle}
.map thead th{border-bottom:1px solid var(--ink);text-align:center}
.map thead th.nm{text-align:left}
.map abbr{text-decoration:none;white-space:nowrap}
.map .nm{position:sticky;left:0;background:var(--bg);padding-right:.8rem;min-width:13rem;z-index:1}
.map td.c{text-align:center;width:2.3rem;background:var(--h0);color:var(--soft)}
.map td.c1{background:var(--h1);color:var(--t1)}.map td.c2{background:var(--h2);color:var(--t2)}
.map td.c3{background:var(--h3);color:var(--t3)}.map td.c4{background:var(--h4);color:var(--t4)}
.map caption span{position:sticky;left:0;display:block;max-width:min(52rem,calc(100vw - 2.5rem))}
.map tr.grp span{display:inline-block;max-width:calc(100vw - 2.5rem)}
.map .all{text-align:right;white-space:nowrap;padding-left:.5rem}
.map tr.grp th{text-align:left}.map tr.grp span{position:sticky;left:0}
.key{display:flex;gap:.4rem 1.2rem;flex-wrap:wrap;list-style:none;padding:0;color:var(--soft);font-size:.9rem;max-width:none}
.key i{display:inline-block;width:1rem;height:1rem;vertical-align:-.15rem;margin-right:.35rem;border:1px solid var(--rule)}
footer{border-top:1px solid var(--rule);color:var(--soft);font-size:.86rem}
footer .w{padding-top:1.2rem;padding-bottom:2.4rem}footer p{max-width:none;margin:.2rem 0}
@media(max-width:640px){
.w{padding:0 1rem}header .w{gap:.5rem}nav{overflow-x:auto;width:100%}nav ul{flex-wrap:nowrap;width:max-content;padding-bottom:4px}
main.w{padding-top:1.6rem}.two{grid-template-columns:minmax(0,1fr)}.toc{columns:1}
.phone{display:block}
.share .bar,.share .rng{display:none}
.share .nm>.phone{width:0}.share thead .val,.share thead .val button{white-space:normal}
.share .rank{width:2.9rem;font-size:.82rem}.share .nm{width:auto}.share .val{width:7.4rem;padding-right:0}
.share .nm>small{display:block;margin-left:0}.share .val b{min-width:2.5rem;margin-right:.25rem}
.share th,.share td{padding-right:.4rem}
.share .nm .strip{margin-top:.3rem;width:calc(100vw - 2.2rem)}.share .rank+.nm .strip{width:calc(100vw - 5.1rem)}
.stack,.stack tbody,.stack tr,.stack th,.stack td{display:block;width:auto}
.stack caption{display:block}
.stack thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
.stack tr{border-bottom:1px solid var(--rule);padding:.6rem 0}
.stack th,.stack td{border:0;padding:.12rem 0}
.stack td[data-l]{display:grid;grid-template-columns:7.2rem minmax(0,1fr);gap:.6rem}
.stack td[data-l]::before{content:attr(data-l);color:var(--soft);font-size:.82rem}
.stack td.bar{display:none}
.stack td .v{min-width:0}
.map .nm{min-width:8.5rem;max-width:8.5rem;font-size:.86rem;padding-right:.3rem}.map .nm small{display:none}
}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important;animation:none!important}}
@media print{nav,th button::after{display:none}body{background:#fff}a{color:inherit}.map .nm{position:static}
.strip,.map td{-webkit-print-color-adjust:exact;print-color-adjust:exact}.scroll{overflow:visible}}
"""

# sorting (inside one tbody, so groups, unranked and not-decidable rows never mix), and opening what an address or
# the printer needs. The pages read the same without it.
JS = """
(function(){
var cur=document.querySelector('nav [aria-current]'),nav=document.querySelector('nav');
if(cur&&nav.scrollWidth>nav.clientWidth){nav.scrollLeft+=cur.getBoundingClientRect().left-nav.getBoundingClientRect().left-nav.clientWidth/3;}
function open_(){var h=decodeURIComponent(location.hash.slice(1)),e=h&&document.getElementById(h);if(!e)return;
for(var p=e.parentElement;p;p=p.parentElement){if(p.tagName==='DETAILS'&&!p.open){p.open=true;e.scrollIntoView();}}}
window.addEventListener('hashchange',open_);open_();
window.addEventListener('beforeprint',function(){[].forEach.call(document.querySelectorAll('details'),function(d){d.open=true;});});
[].forEach.call(document.querySelectorAll('th button'),function(b){
var th=b.parentNode,t=th.closest('table'),i=th.cellIndex;
b.addEventListener('click',function(){
var asc=th.getAttribute('aria-sort')!=='ascending',num=th.getAttribute('data-type')==='num';
[].forEach.call(th.parentNode.cells,function(o){o.removeAttribute('aria-sort');});
th.setAttribute('aria-sort',asc?'ascending':'descending');
[].forEach.call(t.tBodies,function(body){
var rows=[].slice.call(body.rows).filter(function(r){return !r.classList.contains('grp');});
rows.forEach(function(r,n){if(!r.hasAttribute('data-i'))r.setAttribute('data-i',n);});
rows.sort(function(x,y){
var a=x.cells[i].getAttribute('data-v')||'',c=y.cells[i].getAttribute('data-v')||'',r;
if(a===''||c===''){return a===c?0:(a===''?1:-1);}
r=num?a-c:a.localeCompare(c);
return (asc?r:-r)||(x.getAttribute('data-i')-y.getAttribute('data-i'));});
rows.forEach(function(r){body.appendChild(r);});});});});
})();
"""

ICON = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Ccircle cx='8' cy='8' r='6' "
        "fill='%231b5fc1'/%3E%3C/svg%3E")


def url(name):
    return PAGES_URL + ("" if name == "index.html" else name)


def shell(name, title, desc, body, site, ld=(), head_script=""):
    """One page. site: what every page needs: date, version, generated_by, pages (the files that exist)."""
    menu = "".join(f'<li><a href="{f}"' + (' aria-current="page"' if f == name else "") + f">{t}</a></li>"
                   for f, t in PAGES if f in site["pages"])
    data = "".join(f'\n<script type="application/ld+json">{json.dumps(x, ensure_ascii=False)}</script>' for x in ld)
    first = f"\n<script>{head_script}</script>" if head_script else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>{first}
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{url(name)}">
<link rel="icon" href="{ICON}">
<meta property="og:type" content="website">
<meta property="og:title" content="{E(title)}">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{url(name)}">
<meta property="og:image" content="{PAGES_URL}hero-debates.png">
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>{data}
</head>
<body>
<header><div class="w"><a class="logo" href="index.html">langleak-bench</a><nav aria-label="Pages"><ul>{menu}</ul></nav></div></header>
<main class="w">
{body}
</main>
<footer><div class="w">
<p>langleak-bench {E(site['version'])} · built {E(site['date'])} · <a href="{REPO}">repository</a> ·
<a href="{DATASET}">results dataset</a> · <a href="{PYPI}">PyPI</a> · <a href="{DOI_URL}">DOI {DOI}</a> ·
<a href="leaderboard.csv">CSV</a> · <a href="leaderboard.json">JSON</a> · <a href="{SPACE}">mirror on Hugging Face</a></p>
<p>Built by <code>leaderboard/build_site.py</code> from <code>leaderboard.json</code> ({E(site['generated_by'])}).
Apache-2.0 · baguvics</p>
</div></footer>
<script>{JS}</script>
</body>
</html>
"""


# ---- tables -------------------------------------------------------------------------------------------------------
class Notes:
    """Footnotes of one table: a mark in the row, the text under the table."""

    def __init__(self, tid):
        self.tid, self.texts = tid, []

    def marks(self, texts):
        out = []
        for t in texts:
            if t not in self.texts:
                self.texts.append(t)
            n = self.texts.index(t) + 1
            out.append(f'<sup><a href="#fn-{self.tid}-{n}" aria-label="note {n}">{n}</a></sup>')
        return "".join(out)

    def html(self):
        if not self.texts:
            return ""
        return '<ol class="fn">' + "".join(f'<li id="fn-{self.tid}-{i + 1}">{nb(t[:1].upper() + t[1:])}</li>' for i, t in enumerate(self.texts)) + "</ol>"


def facts(pairs):
    """A short list of what else a row carries."""
    return "<dl>" + "".join(f"<dt>{E(k)}</dt><dd>{nb(v)}</dd>" for k, v in pairs if v not in (None, "")) + "</dl>"


def more(pairs, label="More"):
    return f'<details class="more"><summary>{E(label)}</summary>{facts(pairs)}</details>'


def head_row(head, sortable):
    """head: (label html, "text" or "num", css class, sortable column or not)."""
    out = []
    for label, kind, cls, can in head:
        c = f' class="{cls}"' if cls else ""
        inner = f'<button type="button">{label}</button>' if sortable and can else label
        out.append(f'<th scope="col" data-type="{kind}"{c}>{inner}</th>')
    return "<thead><tr>" + "".join(out) + "</tr></thead>"


def table(cls, caption, head, bodies, attrs=""):
    """bodies: (group title or None, [row html]); one tbody each, so that sorting never mixes them. The sort buttons
    appear only on a table with more than 6 rows."""
    sortable = sum(len(rows) for _, rows in bodies) > 6
    out = [f'<table class="board {cls}"{attrs}>']
    if caption:
        out.append(f"<caption>{caption}</caption>")
    out.append(head_row(head, sortable))
    for title, rows in bodies:
        out.append("<tbody>")
        if title:
            out.append(f'<tr class="grp"><th colspan="{len(head)}" scope="colgroup">{title}</th></tr>')
        out.extend(rows)
        out.append("</tbody>")
    out.append("</table>")
    return "\n".join(out)


def scroll(inner, label="Table"):
    return f'<div class="scroll" tabindex="0" role="region" aria-label="{E(label)}">{inner}</div>'


def scale_of(counts):
    """One scale for the strips of a table: the next 20% above the widest range."""
    top = max((c["hi"] for c in counts if c), default=0.2)
    return max(20, 20 * math.ceil(top * 100 / 20 - 1e-9))


def share_of(c):
    return c["share"] if "share" in c else c["k"] / c["n"]


def strip(c, scale, cls=""):
    """The dot (share) and its 95% range; decoration only, the numbers stand beside it as text."""
    if not c:
        return ""
    f = 100 / scale * 100
    step = 100 / (scale / 20) if scale > 20 else 50
    return (f'<span class="strip{" " + cls if cls else ""}" aria-hidden="true" style="--g:{step:.3f}%;--l:{c["lo"] * f:.2f}%;'
            f'--w:{(c["hi"] - c["lo"]) * f:.2f}%;--v:{share_of(c) * f:.2f}%"><i></i><b></b></span>')


def axis(scale):
    step = 20 if scale > 20 else 10
    ticks = range(0, scale + 1, step)
    return '<span class="axis" aria-hidden="true">' + "".join(
        f'<span style="left:{100 * t / scale:.1f}%">{t}{"%" if t == scale else ""}</span>' for t in ticks) + "</span>"


def range_text(c):
    return f"{100 * c['lo']:.0f}–{100 * c['hi']:.0f}%"


def share_table(caption, bodies, tid, rank=False, name_head="Model", scale=None):
    """The table most pages use: (rank), name, share with its answer file, strip, range.
    bodies: (title or None, rows); a row is a dict: name (html), count, link, and optionally id, cls, sub (html),
    notes (texts), more (pairs), rank (text), rank_v, sort, beside (a further line, shown under the name).
    Returns the table and its footnotes."""
    notes = Notes(tid)
    every = [r for _, rows in bodies for r in rows]
    scale = scale or scale_of([r["count"] for r in every])
    head = [("Rank", "num", "rank", True)] if rank else []
    head += [(name_head, "text", "nm", True), ("Foreign words or characters", "num", "val", True),
             (axis(scale), "num", "bar", False), ("95% range", "num", "rng", True)]
    out = []
    for title, rows in bodies:
        trs = []
        for r in rows:
            c = r["count"]
            v = share_of(c)
            tds = []
            if rank:
                tds.append(f'<td class="rank num" data-v="{r.get("rank_v") or ""}">{E((r.get("rank") or "–").replace("-", "–"))}</td>')
            sub = f"<small>{r['sub']}</small>" if r.get("sub") else ""
            det = more(r["more"]) if r.get("more") else ""
            beside = f'<span class="beside">{r["beside"]}</span>' if r.get("beside") else ""
            tds.append(f'<th scope="row" class="nm" data-v="{E(r["sort"])}">{r["name"]}'
                       f'{notes.marks(r.get("notes") or [])}{sub}{beside}<span class="phone">{strip(c, scale)}</span>{det}</th>')
            tds.append(f'<td class="val num" data-v="{v:.5f}"><b>{100 * v:.0f}%</b><a href="{E(r["link"])}">{c["k"]} of {c["n"]}</a>'
                       f'<small class="phone">{range_text(c)}</small></td>')
            tds.append(f'<td class="bar">{strip(c, scale)}</td>')
            tds.append(f'<td class="rng num" data-v="{c["lo"]:.5f}">{range_text(c)}</td>')
            ident = f' id="{E(r["id"])}"' if r.get("id") else ""
            cls = f' class="{r["cls"]}"' if r.get("cls") else ""
            trs.append(f"<tr{ident}{cls}>" + "".join(tds) + "</tr>")
        out.append((title, trs))
    return table("share", caption, head, out) + notes.html()


def text_table(caption, head, bodies, cls="stack plain"):
    """A table of texts that becomes a list of labelled lines on a phone. head: (label, "text" or "num"); a row is a
    list of cells, the first one its row header; a cell is html or (html, sort value); a row may be (attrs, cells)."""
    labels = [h for h, _ in head]
    out = []
    for title, rows in bodies:
        trs = []
        for row in rows:
            attrs, cells = row if isinstance(row, tuple) else ("", row)
            tds = []
            for i, c in enumerate(cells):
                c, v = c if isinstance(c, tuple) else (c, None)
                sort = f' data-v="{E(str(v))}"' if v is not None else ""
                if i == 0:
                    tds.append(f'<th scope="row"{sort if v is not None else f" data-v={chr(34)}{E(plain(c))}{chr(34)}"}>{c}</th>')
                else:
                    if v is None:
                        sort = f' data-v="{E(plain(c))}"'
                    tds.append(f'<td data-l="{E(labels[i])}"{sort}><span class="v num">{c}</span></td>')
            trs.append(f"<tr{attrs}>" + "".join(tds) + "</tr>")
        out.append((title, trs))
    return table(cls, caption, [(E(h), t, "", True) for h, t in head], out)


def plain(fragment):
    return re.sub(r"<[^>]+>", " ", fragment).strip()
