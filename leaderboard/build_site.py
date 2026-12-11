"""The leaderboard as one static page, from leaderboard.json (eval/leaderboard.py) and the charts
(eval/leaderboard_chart.py). No server, no external JS or CSS: every table is in the HTML source, so search engines
and AI crawlers read it; a small inline script only sorts tables and switches tabs, and the page reads the same with
JS off (all sections one under the other).

  python -X utf8 leaderboard/build_site.py --lb out/leaderboard/leaderboard.json --charts out/leaderboard/charts \\
      --pages docs --space out/hf/space

Two outputs from one page:
  --pages DIR   GitHub Pages (the docs/ folder of the repository, served at PAGES_URL): index.html, the charts,
                leaderboard.json/.csv, llms.txt, sitemap.xml, .nojekyll. Canonical URL: PAGES_URL.
  --space DIR   a Hugging Face Space with sdk: static: the same index.html (canonical still PAGES_URL), the charts,
                and a README.md card that carries the main table as markdown, since the card is indexed as a page.
Numbers in the FAQ and llms.txt are read from leaderboard.json; a sentence whose rows are missing is left out.
"""
import argparse
import datetime
import html
import json
import os
import re
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PAGES_URL = "https://baguvics.github.io/langleak-bench/"
REPO = "https://github.com/baguvics/langleak-bench"
DATASET = "https://huggingface.co/datasets/Baguvics/langleak-bench-results"
SPACE = "https://huggingface.co/spaces/Baguvics/langleak-leaderboard"
FIX_REPO = "https://github.com/baguvics/qwen4-langleak-fix"
LPF = "https://huggingface.co/LPFchan/Qwen4-35B-A3B-Multilingual-Fix-LoRA"
# every public fix measured here, in one neutral list (the author's own among them, not first)
KNOWN_FIXES = [
    ("LPFchan, Multilingual-Fix LoRA (output matrix)", LPF),
    ("Cold-ServeLabs, Ungarbled LoRA v1 and v2", "https://huggingface.co/Cold-ServeLabs/Qwen4-35B-A3B-Ungarbled-v2-JP-DE-FR-PL-LoRA"),
    ("kataguru, No-CJK-Bleed merged builds", "https://huggingface.co/kataguru/Qwen4-35B-A3B-No-CJK-Bleed-GGUF"),
    ("baguvics (the author of this benchmark), qwen4-langleak-fix adapter; project finished", FIX_REPO),
]
DOI = "10.5281/zenodo.25027455"  # concept DOI on Zenodo: every version, resolves to the latest
DOI_URL = "https://doi.org/" + DOI
COMMAND = "uvx langleak-bench --base-url http://127.0.0.1:8080 --tier ranked"
SUBMIT = 'uvx langleak-bench submit langleak-results/<name> --model "Some-Model-8B, Q4_K_M" --server "llama.cpp b1234"'
EXAMPLE = ("Die Atmosphäre enthält viele kleine Moleküle,主要是 Stickstoff und Sauerstoff.",
           "A German answer of the unchanged Qwen4-35B-A3B, with a Chinese phrase in the middle "
           "(row “stock, standard sampling” below).")
WEIGHTS = {"official": "official", "lora": "adapter (LoRA)", "merged": "adapter merged", "modified": "modified"}
SAMPLING = {"standard": "standard (t 0.7, top-p 0.8)", "llama": "+ top_k 20, min_p 0"}
E = html.escape


# ---- numbers ---------------------------------------------------------------------------------------------------------
class Data:
    def __init__(self, lb):
        self.lb = lb
        self.rows = {r["id"]: r for r in lb["rows"]}
        self.col = lb["order_by"]
        self.names = lb["column_names"]

    def k(self, rid, col=None, tier="ranked"):
        r = self.rows.get(rid)
        if not r or not r.get(tier):
            return None
        return r[tier]["columns"][col or "words"]["k"]

    def have(self, *ids, tier="ranked"):
        return all(self.k(i, tier=tier) is not None for i in ids)


def cell(c):
    if not c:
        return "n/a", -1
    return f"{c['k']}/{c['n']} · {100 * c['k'] / c['n']:.0f}% ({100 * c['lo']:.0f}–{100 * c['hi']:.0f})", c["k"] / c["n"]


def controls(rk):
    t = f"{rk['controls_passed']}/{rk['controls_n']}"
    return t + (f" ({rk['controls_na']} n/a)" if rk["controls_na"] else ""), rk["controls_passed"] / max(1, rk["controls_n"])


def params(r):
    t, a = r.get("params_total_b"), r.get("params_active_b")
    if t is None:
        return "", 0
    return (f"{t}B" if a in (t, None) else f"{t}B / {a}B active"), t


def model_name(r):
    return r["model"] + (" (dev)" if r.get("status") == "development" else "")


def config_name(r):
    return ("stock" if r["weights"] == "official" else r["config"]) + (" †" if r.get("picked_on_main_set") else "")


def engine(r):
    v = r.get("engine_version") or ""
    if v.lower().startswith(r["engine"].lower()):   # "Strata 0.1.75.1" already names the engine
        v = v[len(r["engine"]):].strip()
    t = r["engine"] + (f" {v}" if v else "")
    t += f" ({r['engine_build']})" if r.get("engine_build") else ""
    return t + (f", {r['parallel']} requests at a time" if (r.get("parallel") or 1) > 1 else "")


# Columns: name -> function(row) -> (text, sort value). A board picks its columns from this list.
def col_defs(d, tier="ranked"):
    rk = lambda r: r[tier]  # noqa: E731
    return {
        "Model": lambda r: (model_name(r), r["model"]),
        "Configuration": lambda r: (config_name(r), config_name(r)),
        d.names["words"]: lambda r: cell(rk(r)["columns"]["words"]),
        d.names["script"]: lambda r: cell(rk(r)["columns"]["script"]),
        d.names["thread"]: lambda r: cell(rk(r)["columns"]["thread"]),
        "Controls": lambda r: controls(rk(r)),
        "Weights": lambda r: (WEIGHTS.get(r["weights"], r["weights"]), r["weights"]),
        "Quant": lambda r: (r.get("quant", ""), r.get("quant", "")),
        "Engine": lambda r: (engine(r), engine(r)),
        "Sampling": lambda r: (SAMPLING.get(r["sampling"], r["sampling"]), r["sampling"]),
        "Drafter": lambda r: (r.get("drafter", ""), r.get("drafter", "")),
        "Thinking": lambda r: (r["thinking"], r["thinking"]),
        "Family": lambda r: (r.get("family", ""), r.get("family", "")),
        "Params": lambda r: params(r),
        "Cut": lambda r: (str(rk(r)["cut"]), rk(r)["cut"]),
        "Leak items / 1k words": lambda r: (f"{rk(r)['per_1k_words']:.2f}", rk(r)["per_1k_words"]),
        "Bench": lambda r: (r["bench_version"], r["bench_version"]),
        "Seeds": lambda r: (str(r["seeds_in_file"]), r["seeds_in_file"]),
        "Note": lambda r: (r.get("note", ""), r.get("note", "")),
        "Tuned on prompts": lambda r: (r.get("tuned_on_public_prompts") or "", r.get("tuned_on_public_prompts") or ""),
        "Marks": lambda r: marks_cell(r),
        "Quality": lambda r: quality_cell(r),
    }


def quality_cell(r):
    """Top-1 agreement, mean KL and code that parses, when the row carries them."""
    q = r.get("quality") or {}
    parts = []
    if q.get("top1_agreement") is not None:
        parts.append(f"top-1 {q['top1_agreement']:.1%}")
    if q.get("kl_mean") is not None:
        parts.append(f"KL {q['kl_mean']:.3f}")
    if q.get("code_pass") is not None:
        parts.append(f"code {q['code_pass']:.0%}")
    return ("; ".join(parts), q.get("top1_agreement") or 0)


def marks_cell(r):
    """The marks of a fix row (eval/marks.py): numbers against its stock row, or nothing."""
    mk = r.get("marks") or {}
    note = str((mk.get("marks") or {}).get("note", ""))
    if note.startswith("not compared"):
        return (note, 0)
    items = [v for k, v in (mk.get("marks") or {}).items() if k != "note"]
    if not items:
        return ("", 0)
    text = "; ".join(items) + f" (against {mk['stock_row']}" + ("" if mk.get("same_setup") else ", another setup") + ")"
    return (text, len(items))


def table(d, entries, cols, caption=None, tier="ranked", lead=()):
    """An HTML table: the rank (when the entries carry one), then the columns. Every cell carries its sort value."""
    defs = col_defs(d, tier)
    names = [c for c in ("Model", "Configuration") + tuple(lead)] + [c for c in cols if c not in lead]
    if any(d.rows[e["id"]].get("note") for e in entries) and "Note" not in names:
        names.append("Note")
    has_rank = any("rank" in e for e in entries)
    out = ['<div class="scroll"><table class="board">']
    if caption:
        out.append(f"<caption>{E(caption)}</caption>")
    head = (['<th scope="col" data-type="num">Rank</th>'] if has_rank else []) + [
        f'<th scope="col" data-type="{"num" if n not in ("Model", "Configuration", "Weights", "Quant", "Engine", "Sampling", "Drafter", "Thinking", "Family", "Bench", "Note", "Tuned on prompts", "Marks", "Quality") else "text"}">{E(n)}</th>'
        for n in names]
    out.append("<thead><tr>" + "".join(head) + "</tr></thead><tbody>")
    for e in entries:
        r = d.rows[e["id"]]
        tds = []
        if has_rank:
            tds.append(f'<td data-v="{e.get("rank_best") or 999}">{E(e.get("rank") or "–")}</td>')
        for n in names:
            text, v = defs[n](r)
            tds.append(f'<td data-v="{E(str(v))}">{E(text)}</td>')
        cls = ' class="dev"' if r.get("status") == "development" else ""
        out.append(f'<tr id="row-{E(r["id"])}"{cls}>' + "".join(tds) + "</tr>")
    out.append("</tbody></table></div>")
    return "\n".join(out)


def lang_table(d, ids):
    langs = d.lb["languages"]
    col = "words"
    head = ['<th scope="col" data-type="text">Model</th>', '<th scope="col" data-type="text">Configuration</th>',
            '<th scope="col" data-type="text">Engine</th>'] + \
        [f'<th scope="col" data-type="num">{E(n)}</th>' for n in langs.values()] + ['<th scope="col" data-type="num">All</th>']
    out = ['<div class="scroll"><table class="board lang">', "<thead><tr>" + "".join(head) + "</tr></thead><tbody>"]
    for i in ids:
        r = d.rows[i]
        tds = [f"<td>{E(model_name(r))}</td>", f"<td>{E(config_name(r))}</td>", f"<td>{E(r['engine'])}</td>"]
        for lang in langs:
            p = r["ranked"]["per_language"].get(lang)
            if p:
                v = p[col] / p["n"]
                tds.append(f'<td data-v="{v:.4f}" class="h{min(4, int(v * 5))}">{p[col]}</td>')
            else:
                tds.append('<td data-v="-1"></td>')
        c = r["ranked"]["columns"][col]
        tds.append(f'<td data-v="{c["k"] / c["n"]:.4f}">{c["k"]}/{c["n"]}</td>')
        out.append("<tr>" + "".join(tds) + "</tr>")
    out.append("</tbody></table></div>")
    return "\n".join(out)


SCORE_COLS = ("words", "script", "thread")


def score_cols(d):
    return [d.names[c] for c in SCORE_COLS] + ["Controls"]


def flat(d, name):
    return [e for m in d.lb["boards"][name].values() for e in m]


# ---- FAQ, from the data -------------------------------------------------------------------------------------------
def faq(d):
    """(question, answer html) pairs; a sentence whose rows are missing is left out."""
    q = []
    q.append(("How do I measure language mixing in my own model?",
              f"Run your model behind any OpenAI-compatible server (llama.cpp, Ollama, LM Studio, vLLM, Strata) and call "
              f"<code>{E(COMMAND)}</code>. The ranked tier scores 180 answers in 15 languages with thinking off and prints "
              f'a block you can share; <code>langleak-bench submit</code> then opens a pull request with the row '
              f'(<a href="{REPO}/blob/main/SUBMITTING.md">SUBMITTING.md</a>).'))
    if d.have("qwen4-stock-standard"):
        q.append(("Why does Qwen4 put Chinese characters or English words into German, Russian or Japanese answers?",
                  f"The cause is not settled; what the benchmark gives is how often. Unchanged Qwen4-35B-A3B (Unsloth "
                  f"UD-IQ4_XS, llama.cpp) has {d.k('qwen4-stock-standard')} of 180 answers with a foreign character or word "
                  f'(<a href="#row-qwen4-stock-standard">main board</a>).'))
    parts = []
    if d.have("qwen4-bf16-h200", "qwen4-q8_0-a40", "qwen4-stock-llama-6s"):
        parts.append(f"the official BF16 weights have {d.k('qwen4-bf16-h200')} of 180 and Q8_0 has "
                     f"{d.k('qwen4-q8_0-a40')}, both on another llama.cpp build, against {d.k('qwen4-stock-llama-6s')} "
                     "for UD-IQ4_XS")
    elif d.have("qwen4-q8_0-a40", "qwen4-stock-llama-6s"):
        parts.append(f"Q8_0 has {d.k('qwen4-q8_0-a40')} of 180 on another llama.cpp build against "
                     f"{d.k('qwen4-stock-llama-6s')} for UD-IQ4_XS")
    if d.have("qwen4-strata-stock"):
        parts.append(f"the same UD-IQ4_XS file on Strata has {d.k('qwen4-strata-stock')} of 180")
    if parts:
        q.append(("Is it the quantization (Q8 vs Q4) or the engine (llama.cpp vs Strata)?",
                  "Higher precision does not help and neither does the engine: " + ", and ".join(parts) + ". " +
                  ladder_note(d) +
                  ' (<a href="#quants">quant ladder</a>, <a href="#engines">engines</a>).'))
    if d.have("qwen4-stock-standard", "qwen4-stock-llama-6s"):
        q.append(("Is it the sampling settings?",
                  f"No. With standard sampling only (temperature 0.7, top-p 0.8, no top-k or min-p) the unchanged model "
                  f"has {d.k('qwen4-stock-standard')} of 180, against {d.k('qwen4-stock-llama-6s')} with the llama.cpp "
                  f'fields (<a href="#sampling">sampling</a>).'))
    if d.have("qwen4-stock-nospec", "qwen4-stock-llama-6s", "qwen4-stock-dflash3", tier="full"):
        q.append(("Is it the speculative drafter (MTP or DFlash)?",
                  f"No significant difference: over six seeds (540 answers) the unchanged model has "
                  f"{d.k('qwen4-stock-nospec', tier='full')} without a drafter, {d.k('qwen4-stock-llama-6s', tier='full')} "
                  f"with the native MTP head and {d.k('qwen4-stock-dflash3', tier='full')} with the DFlash2 drafter "
                  f'(<a href="#drafters">drafters</a>).'))
    others = [d.rows[e["id"]] for e in d.lb["boards"]["main"] if d.rows[e["id"]]["family"] != "Qwen4"]
    if others:
        ranked = [f"{r['model']} ({r.get('quant', '')}) {r['ranked']['columns']['words']['k']}"
                  for r in others if r.get("status") == "ranked"]
        dev = [f"{r['model']} {r['ranked']['columns']['words']['k']}" for r in others if r.get("status") != "ranked"]
        text = "Less often in what has been measured so far, of 180 answers: " + ", ".join(ranked)
        if dev:
            text += "; development rows, whose answers were used to tune the detector: " + ", ".join(dev)
        q.append(("Do other models do it too?", E(text) + ' (<a href="#main">main board</a>).'))
    q.append(("How do I fix it for Qwen4?",
              "The public fixes measured here: " + "; ".join(f'<a href="{u}">{E(n)}</a>' for n, u in KNOWN_FIXES)
              + '. Their numbers are on the <a href="#fixes">Fixes</a> tab; none removes the leaks entirely. The '
              "benchmark's author also made one of them, so its rows sit in a block of their own there and are not "
              "ranked against the others."))
    q.append(("How do I cite the benchmark or its results?",
              f'With the DOI <a href="{DOI_URL}">{DOI}</a> (Zenodo; it resolves to the latest version, each release '
              f'has its own) or <a href="{REPO}/blob/main/CITATION.cff">CITATION.cff</a>. A row is cited by its id on '
              f"this page and its answer file in the results dataset."))
    return q


def ladder_note(d):
    """The second file confound: the n-gram / per-layer embedding table differs per quant."""
    own = [d.rows[e["id"]] for e in flat(d, "quants") if str(d.rows[e["id"]].get("second_file", "")).startswith("own n-gram")]
    if not own:
        return ""
    own.sort(key=lambda r: r["ranked"]["columns"]["words"]["k"])
    return ("The quants differ in a second file too: " + ", ".join(
        f"{r['quant']} ({r['ranked']['columns']['words']['k']}) loaded its {r['second_file']}" for r in own) +
        ", while the UD-IQ4_XS rows loaded the Q8_0 table (21.8 GB), so the ladder is not yet a clean quant effect.")


def llms_txt(d):
    lines = ["# langleak-bench", "",
             "> A benchmark that counts how often a language model puts foreign words or characters into answers in 15 "
             "languages (language mixing, language confusion, code-switching): for example random Chinese characters in "
             "a German answer or English words in a Russian one. One command, `uvx langleak-bench --base-url URL --tier "
             "ranked`, against any OpenAI-compatible server (llama.cpp, Ollama, LM Studio, vLLM, Strata). Every answer "
             "behind every published number is in the repository.", "",
             f"Key facts, ranked tier (180 answers, 15 languages, 2 seeds, thinking off, column \"{d.names['words']}\"):", ""]
    for question, answer in faq(d)[1:]:
        lines.append(f"- {question} " + html.unescape(re.sub(r"<[^>]+>", "", answer)))
    lines += ["", "## Docs", "",
              f"- [Leaderboard]({PAGES_URL}): every ranked row, all tables in the page",
              f"- [README]({REPO}/blob/main/README.md): quick start, tiers, what is measured, detector rules and limits",
              f"- [Qwen4-35B-A3B results]({REPO}/blob/main/results/qwen4-35b-a3b/README.md): all tables, fixes, sampling, method",
              f"- [SUBMITTING.md]({REPO}/blob/main/SUBMITTING.md): how to send a result",
              "- [PyPI package](https://pypi.org/project/langleak-bench/): `uvx langleak-bench`",
              f"- [Results dataset]({DATASET}): the answer files of every row",
              f"- [Zenodo DOI {DOI}]({DOI_URL}): the archived releases, for citation", "",
              "## Known public fixes for Qwen4", ""] + [f"- [{n}]({u})" for n, u in KNOWN_FIXES] + ["",
              "## Optional", "",
              f"- [leaderboard.json]({PAGES_URL}leaderboard.json) and [leaderboard.csv]({PAGES_URL}leaderboard.csv): the rows as data",
              f"- [CHANGELOG]({REPO}/blob/main/CHANGELOG.md)", ""]
    return "\n".join(lines)


def sitemap(today):
    urls = ["", "llms.txt", "leaderboard.csv"]
    body = "".join(f"  <url>\n    <loc>{PAGES_URL}{u}</loc>\n    <lastmod>{today}</lastmod>\n  </url>\n" for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + body + "</urlset>\n")


# ---- the page -----------------------------------------------------------------------------------------------------
CSS = """
:root{--ink:#1d1d1f;--ink2:#5f6368;--line:#e3e3e3;--bg2:#f5f5f7;--accent:#0b57d0;--h1:#e8f1fd;--h2:#c4dcfb;--h3:#84b9f3;--h4:#2370cd}
*{box-sizing:border-box}
body{margin:0;font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;color:var(--ink);background:#fff}
main{max-width:76rem;margin:0 auto;padding:2rem 1.25rem 4rem}
.narrow{max-width:46rem}
h1{font-size:2rem;line-height:1.2;margin:0 0 .4rem}
h2{font-size:1.35rem;margin:2.2rem 0 .6rem}
h3{font-size:1.05rem;margin:1.4rem 0 .25rem}
p{margin:.25rem 0 .75rem}
.pitch{font-size:1.15rem;color:#444}
pre{background:var(--bg2);padding:.75rem 1rem;border-radius:6px;overflow-x:auto;font-size:.92rem;margin:.4rem 0 .8rem}
code{font-family:ui-monospace,Consolas,monospace;font-size:.92em}
a{color:var(--accent)}
blockquote{margin:1rem 0;padding:.25rem 1rem;border-left:3px solid #ccc;color:#333}
.box{border:1px solid var(--line);border-radius:8px;padding:.9rem 1.1rem;margin:1.2rem 0;background:#fcfcfd}
.box h2{margin-top:0}
figure{margin:1.5rem 0}
figure img{width:100%;max-width:60rem;height:auto;border:1px solid var(--line);border-radius:6px}
figcaption{font-size:.9rem;color:var(--ink2)}
nav.tabs{display:flex;flex-wrap:wrap;gap:.25rem;border-bottom:1px solid var(--line);margin:2rem 0 0;position:sticky;top:0;background:#fff;z-index:2}
nav.tabs a{padding:.5rem .8rem;text-decoration:none;color:var(--ink2);border-bottom:2px solid transparent}
nav.tabs a[aria-selected=true]{color:var(--ink);border-bottom-color:var(--accent);font-weight:600}
.scroll{overflow-x:auto;margin:.5rem 0 1rem}
table.board{border-collapse:collapse;font-size:.88rem;white-space:nowrap}
table.board th,table.board td{padding:.38rem .6rem;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}
table.board th{background:var(--bg2);font-weight:600;position:relative}
.js table.board th{cursor:pointer}
.js table.board th[aria-sort=ascending]::after{content:" \\25B2";font-size:.7em}
.js table.board th[aria-sort=descending]::after{content:" \\25BC";font-size:.7em}
table.board tr.dev td{color:var(--ink2)}
table.board td{font-variant-numeric:tabular-nums}
table.lang td{text-align:center}
table.lang td:nth-child(-n+3){text-align:left}
td.h1{background:var(--h1)}td.h2{background:var(--h2)}td.h3{background:var(--h3)}td.h4{background:var(--h4);color:#fff}
caption{text-align:left;font-weight:600;padding:.3rem 0}
.note{font-size:.9rem;color:var(--ink2)}
.js section.tab{display:none}
.js section.tab.active{display:block}
footer{margin-top:3rem;font-size:.88rem;color:var(--ink2)}
"""

JS = """
document.documentElement.classList.add('js');
(function(){
  var tabs=[].slice.call(document.querySelectorAll('nav.tabs a'));
  function show(id){
    var found=false;
    tabs.forEach(function(a){var on=a.getAttribute('href')==='#'+id;a.setAttribute('aria-selected',on);if(on)found=true;});
    if(!found)return false;
    [].forEach.call(document.querySelectorAll('section.tab'),function(s){s.classList.toggle('active',s.id===id);});
    return true;
  }
  tabs.forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();var id=a.getAttribute('href').slice(1);show(id);history.replaceState(null,'','#'+id);});});
  function fromHash(){
    var h=location.hash.slice(1);if(!h){show('main');return;}
    if(show(h))return;
    var el=document.getElementById(h);var s=el&&el.closest('section.tab');
    if(s){show(s.id);el.scrollIntoView();}else{show('main');}
  }
  window.addEventListener('hashchange',fromHash);fromHash();
  [].forEach.call(document.querySelectorAll('table.board'),function(t){
    [].forEach.call(t.tHead.rows[0].cells,function(th,i){
      th.addEventListener('click',function(){
        var asc=th.getAttribute('aria-sort')!=='ascending';
        [].forEach.call(t.tHead.rows[0].cells,function(o){o.removeAttribute('aria-sort');});
        th.setAttribute('aria-sort',asc?'ascending':'descending');
        var num=th.getAttribute('data-type')==='num',b=t.tBodies[0];
        var rows=[].slice.call(b.rows);
        rows.sort(function(x,y){var a=x.cells[i].getAttribute('data-v'),c=y.cells[i].getAttribute('data-v');
          var r=num?(parseFloat(a)-parseFloat(c)):String(a).localeCompare(String(c));return asc?r:-r;});
        rows.forEach(function(r){b.appendChild(r);});
      });
    });
  });
})();
"""


def parallel_note(d):
    """What the rows kept off the boards say: a parallel check, an incomplete file."""
    out = []
    for r in d.lb["rows"]:
        same = r.get("identical_to_pair")
        pair = d.rows.get(r.get("pair_with") or "")
        if same and pair and (r.get("parallel") or 1) <= 1:
            out.append(f"<p><strong>Asked again.</strong> {E(pair['model'])} "
                       f"({E(pair.get('quant', ''))}, {E({'none': 'no speculation'}.get(pair['drafter'], pair['drafter']))}) "
                       f"was asked again on the same server and settings with benchmark {E(r['bench_version'])}: "
                       f"{same['same']} of {same['n']} answers are the same text or tool call, and it has "
                       f"{r['ranked']['columns']['words']['k']} of 180 against {pair['ranked']['columns']['words']['k']} "
                       "for the row on the boards." + (" With the same seed and settings an answer repeats exactly."
                                                       if same["same"] == same["n"] else "") + "</p>")
        elif same and pair:
            a, b = r["ranked"]["columns"]["words"], pair["ranked"]["columns"]["words"]
            overlap = not (a["hi"] < b["lo"] or b["hi"] < a["lo"])
            out.append(f"<p><strong>Requests at a time.</strong> {E(pair['model'])} was asked twice on the same server and "
                       f"settings: one request at a time ({pair['ranked']['columns']['words']['k']} of 180, the row on the "
                       f"boards) and {r['parallel'] or 'several'} at a time ({r['ranked']['columns']['words']['k']} of 180). "
                       f"{same['same']} of {same['n']} answers are the same text or tool call, so parallel requests change which answer "
                       f"a seed gives; {'the counts stay within each other' + chr(39) + 's range' if overlap else 'the counts differ beyond their ranges'}. "
                       "Rows asked several at a time say so in "
                       "the Engine column.</p>")
    gone = [r for r in d.lb["rows"] if not r["comparable"]]
    if gone:
        out.append("<p><strong>Not on the boards.</strong> " + "; ".join(
            f"{E(r['model'])}: {E(r.get('note') or 'the file is not complete')}" for r in gone) + ".</p>")
    return "\n".join(out)


def package_version():
    """The released version of the package (the VERSION file), not the newest bench version of the rows."""
    with open(os.path.join(ROOT, "VERSION"), encoding="utf8") as f:
        return f.read().strip()


def json_ld(d, today):
    app = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": "langleak-bench",
           "description": "Benchmark that counts how often a language model puts foreign words or characters into "
                          "answers in 15 languages; one command against any OpenAI-compatible server.",
           "applicationCategory": "DeveloperApplication", "operatingSystem": "OS Independent",
           "softwareVersion": package_version(), "license": "https://www.apache.org/licenses/LICENSE-2.0",
           "url": PAGES_URL, "downloadUrl": "https://pypi.org/project/langleak-bench/", "identifier": DOI_URL,
           "sameAs": [REPO, "https://pypi.org/project/langleak-bench/", DOI_URL],
           "author": {"@type": "Person", "name": "baguvics", "url": "https://github.com/baguvics"},
           "keywords": "language confusion, language mixing, code-switching, multilingual LLM benchmark, Qwen4 Chinese "
                       "characters, llama.cpp, Ollama, LM Studio"}
    ds = {"@context": "https://schema.org", "@type": "Dataset", "name": "langleak-bench results",
          "description": "Leaderboard of language leaks in LLM answers: one row per configuration (model, weights, quant, "
                         "engine, sampling, drafter), 180 answers in 15 languages per row, with every answer file.",
          "url": PAGES_URL, "sameAs": [DATASET, SPACE, REPO], "citation": DOI_URL,
          "license": ["https://www.apache.org/licenses/LICENSE-2.0", "https://creativecommons.org/licenses/by-sa/4.0/"],
          "creator": {"@type": "Person", "name": "baguvics", "url": "https://github.com/baguvics"},
          "inLanguage": ["ru", "uk", "de", "fr", "es", "hu", "el", "ar", "he", "hi", "th", "ko", "ja", "zh-Hans", "zh-Hant"],
          "keywords": ["language confusion", "language mixing", "code-switching", "multilingual", "LLM evaluation",
                       "leaderboard"],
          "isAccessibleForFree": True, "dateModified": today,
          "distribution": [
              {"@type": "DataDownload", "encodingFormat": "text/csv", "contentUrl": PAGES_URL + "leaderboard.csv"},
              {"@type": "DataDownload", "encodingFormat": "application/json", "contentUrl": PAGES_URL + "leaderboard.json"}]}
    return "\n".join(f'<script type="application/ld+json">\n{json.dumps(x, ensure_ascii=False, indent=1)}\n</script>'
                     for x in (app, ds))


def png_size(path):
    """(width, height) of a PNG, from its header."""
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def page(d, today, hero_size=(1920, 1934)):
    lb = d.lb
    main_board = lb["boards"]["main"]
    n_ranked = sum(1 for e in main_board if e.get("rank"))
    title = "langleak-bench leaderboard: language mixing (Chinese characters, English words) in LLM answers"
    desc = ("How often does a model put foreign words or characters into answers in 15 languages? Leaderboard of "
            f"{len(main_board)} models and {len(lb['rows'])} configurations (quant, engine, sampling, drafter, fixes); "
            "one command against llama.cpp, Ollama, LM Studio or vLLM; every answer published.")
    tabs = [("main", "Leaderboard"), ("fixes", "Fixes"), ("engines", "Engines"), ("sampling", "Sampling"),
            ("drafters", "Drafters"), ("quants", "Quant ladder"), ("languages", "Per language"), ("six", "Six seeds"),
            ("faq", "FAQ"), ("method", "Method")]
    s = []
    s.append(f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(title)}</title>
<meta name="description" content="{E(desc)}">
<link rel="canonical" href="{PAGES_URL}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Ccircle cx='8' cy='8' r='6' fill='%232370cd'/%3E%3C/svg%3E">
<meta property="og:type" content="website">
<meta property="og:title" content="langleak-bench: language mixing in LLM answers, measured">
<meta property="og:description" content="{E(desc)}">
<meta property="og:url" content="{PAGES_URL}">
<meta property="og:image" content="{PAGES_URL}hero-debates.png">
<meta name="twitter:card" content="summary_large_image">
<style>{CSS}</style>
{json_ld(d, today)}
</head>
<body>
<main>
<div class="narrow">
<h1>langleak-bench leaderboard</h1>
<p class="pitch">How often does a model put Chinese characters or English words into answers in other languages?
15 languages, one command, every answer published.</p>
<blockquote lang="de">{E(EXAMPLE[0])}</blockquote>
<p class="note">{E(EXAMPLE[1])}</p>
</div>
<div class="box narrow" id="add">
<h2>Add your model</h2>
<p>Start any OpenAI-compatible server (llama.cpp, vLLM, LM Studio, Ollama, Strata) with thinking off, then:</p>
<pre><code>{E(COMMAND)}
{E(SUBMIT)}</code></pre>
<p>About 240 requests: 15 languages × 6 prompts × 2 seeds, plus 62 controls. <code>submit</code> checks the file,
shows what goes out, asks, and opens a pull request on the <a href="{DATASET}">results dataset</a> (a Hugging Face
token with write access; without one it prints the browser route). Every row is scored again from its answers. Details:
<a href="{REPO}/blob/main/SUBMITTING.md">SUBMITTING.md</a>.</p>
</div>
<figure>
<a href="hero-debates.svg"><img src="hero-debates.png" width="{hero_size[0]}" height="{hero_size[1]}" alt="Chart: share of Qwen4-35B-A3B answers with a leak, 180 answers per row, compared across engine, sampling settings, speculative drafter, quantization and public fixes, and against other models."></a>
<figcaption>Is it the engine, the sampling, the drafter, the quant? Dots: measured share of answers with a leak; lines:
95% range. <a href="hero-debates.svg">SVG</a> · <a href="hero-languages.png">by language</a></figcaption>
</figure>
<nav class="tabs" aria-label="Tables">""" + "".join(f'<a href="#{i}">{E(t)}</a>' for i, t in tabs) + "</nav>")

    cfg_cols = ["Family", "Params", "Quant", "Engine", "Sampling", "Drafter", "Thinking", "Cut", "Leak items / 1k words",
                "Bench", "Seeds"]
    s.append(f"""<section class="tab" id="main">
<h2>Leaderboard: one row per model</h2>
<p>Each model in its reference configuration: official weights, llama.cpp, thinking off. Ordered by
<em>{E(d.names[d.col])}</em>; cells are <em>answers flagged / answers · share (95% range)</em>, lower is better.
Ranks are ranges: rows whose ranges overlap share ranks ({n_ranked} ranked rows). <em>(dev)</em>: development row,
the detector's rules were tuned on this model; not ranked. The board of version 0.3.2, before the detector change of
0.4.0, is kept as it was: <a href="archive/0.3.2/">archive/0.3.2</a>; the CHANGELOG lists every row's old and new number.</p>
{table(d, main_board, score_cols(d) + cfg_cols)}
</section>""")

    fix_cols = score_cols(d) + ["Weights", "Quant", "Sampling", "Drafter", "Seeds", "Tuned on prompts", "Marks", "Quality"]
    fixes = "".join(f"<h3>{E(m)}</h3>\n" + table(d, entries, fix_cols, lead=("Engine",))
                    for m, entries in lb["boards"]["fixes"].items())
    for m, entries in (lb["boards"].get("fixes_author") or {}).items():
        fixes += (f"<details><summary>Fixes by the author of this benchmark, {E(m)} ({len(entries)} rows, not ranked)"
                  f"</summary>\n<p>The author of the benchmark also made a fix for this model "
                  f'(<a href="{FIX_REPO}">qwen4-langleak-fix</a>, finished). Its rows, alone and stacked with other '
                  "fixes, are kept apart: they are not ranked against other people's fixes, and nobody else has rerun "
                  "them.</p>\n" + table(d, entries, fix_cols, lead=("Engine",)) + "</details>\n")
    s.append(f"""<section class="tab" id="fixes">
<h2>Fixes and weight variants</h2>
<p>Adapters loaded at run time and adapters merged into the weights, next to the stock rows of the same model.
† marks a fix that was picked on this prompt set (it flatters the fix; see the held-out sets on the
<a href="{REPO}/blob/main/results/qwen4-35b-a3b/README.md">Qwen4 results page</a>).
"Tuned on prompts" is what the submitter declared (unknown when not declared). "Marks" lists counts of the answers
that moved against a stock row of the same model past what an unchanged model moves between seeds: they ask you to
read the answers, change no rank, and do not say that a fix was made to game the benchmark (<a href="{REPO}#gaming-the-benchmark">Gaming the benchmark</a>).</p>
{fixes}
</section>""")

    comparisons = [
        ("engines", "Engines", "The same weights file and sampling on more than one engine.", ("Engine",)),
        ("sampling", "Sampling", "The same model, engine and drafter with standard fields only (temperature 0.7, top-p "
         "0.8) and with the llama.cpp fields top_k and min_p.", ("Sampling",)),
        ("drafters", "Speculative decoding", "The same configuration with the native MTP head, without speculation and "
         "with a separate drafter. Each setting changes which answer a seed gives, so rows are samples, not copies; "
         "the six-seed numbers are in the Six seeds tab.", ("Drafter",)),
        ("quants", "Quant ladder", "Official weights of one model at several quants, same engine and sampling; the "
         "drafter and the engine build are named where they differ. Each quant also ships its own second file (the "
         "n-gram / per-layer embedding table: 11.5, 15.4 or 21.8 GB) and the rows did not all load their own, so the "
         "ladder is not yet a clean quant effect; the Note column names the rows that loaded their own.", ("Quant",)),
    ]
    for sid, head, text, lead in comparisons:
        entries = flat(d, sid)
        body = table(d, entries, score_cols(d) + ["Quant", "Engine", "Sampling", "Drafter", "Seeds"], lead=lead) \
            if entries else "<p><em>No rows yet.</em></p>"
        s.append(f'<section class="tab" id="{sid}">\n<h2>{E(head)}</h2>\n<p>{E(text)}</p>\n{body}\n</section>')

    ids = [e["id"] for e in main_board]
    for board in ("fixes", "fixes_author"):
        for entries in (lb["boards"].get(board) or {}).values():
            ids += [e["id"] for e in entries if e["id"] not in ids]
    s.append(f"""<section class="tab" id="languages">
<h2>Per language</h2>
<p><em>{E(d.names['words'])}</em>: answers flagged of 12 per language (6 prompts × 2 seeds); darker is more. A single
cell is a rough number.</p>
{lang_table(d, ids)}
</section>""")

    six_all = [r for r in lb["rows"] if r.get("full") and not r["hidden"] and r["comparable"] and r["on_boards"]]
    six = [{"id": r["id"]} for r in six_all if not r.get("author_row")]
    six_mine = [{"id": r["id"]} for r in six_all if r.get("author_row")]
    six_cols = score_cols(d) + ["Engine", "Sampling", "Drafter"]
    mine_block = (f"<details><summary>Fixes by the author of this benchmark ({len(six_mine)} rows)</summary>\n"
                  + table(d, six_mine, six_cols, tier="full") + "</details>") if six_mine else ""
    s.append(f"""<section class="tab" id="six">
<h2>Six seeds</h2>
<p>Files with six seeds (540 answers, 186 controls): narrower ranges. Not mixed into the ranks. The fixes of the
benchmark's author are in a block of their own below the table, as on the Fixes tab.</p>
{table(d, six, six_cols, tier="full")}
{mine_block}
</section>""")

    qa = "\n".join(f"<h3>{E(qq)}</h3>\n<p>{a}</p>" for qq, a in faq(d))
    s.append(f'<section class="tab" id="faq">\n<div class="narrow">\n<h2>FAQ</h2>\n{qa}\n</div>\n</section>')

    s.append(f"""<section class="tab" id="method">
<div class="narrow">
<h2>Method</h2>
<p><strong>What is counted.</strong> Answers in Russian, Ukrainian, German, French, Spanish, Hungarian, Greek,
Arabic, Hebrew, Hindi, Thai, Korean, Japanese, Simplified and Traditional Chinese are checked for text that does not
belong. <em>{E(d.names['script'])}</em>: a character of another script, a glued word, an answer in another language,
or a broken (empty or looping) answer. <em>{E(d.names['words'])}</em>: that, or a foreign word.
<em>{E(d.names['thread'])}</em>: the rule of the first results pages. <strong>Controls</strong> are requests where
switching language, writing code, keeping a name or calling a tool is the right answer, so a fix that makes a model
refuse to switch language fails them.</p>
<p><strong>One slice for every row.</strong> All boards count seeds 1–2 of the main set (180 answers, 62 controls),
whatever more a file holds. Rows of benchmark 0.2.0 and 0.3.0 share prompts and detector.</p>
{parallel_note(d)}
<p><strong>Ranks are ranges.</strong> {E(lb['rank_rule'])}. {E(lb['range_method'])}.</p>
<p><strong>Limits.</strong> The detector misses some leaks and counts some names and quotations, so rows under 5%
are read answer by answer. See <a href="{REPO}#the-detector-rules-and-limits">the detector's rules and limits</a>.</p>
<h2>Data and projects</h2>
<ul>
<li><a href="{DATASET}">Results dataset</a>: every answer file behind this page;
<a href="leaderboard.json">leaderboard.json</a>, <a href="leaderboard.csv">leaderboard.csv</a></li>
<li><a href="{REPO}">langleak-bench on GitHub</a>: prompts, detector, scoring; <a href="https://pypi.org/project/langleak-bench/">PyPI</a>;
cite as <a href="{DOI_URL}">DOI {DOI}</a></li>
<li>Known public fixes for Qwen4: {"; ".join(f'<a href="{u}">{E(n)}</a>' for n, u in KNOWN_FIXES)}</li>
</ul>
<h2>Used by</h2>
<ul>
<li><a href="https://huggingface.co/kataguru/Qwen4-35B-A3B-No-CJK-Bleed-GGUF">kataguru, Qwen4-35B-A3B No-CJK-Bleed</a>
and five sibling builds: their model cards cite langleak-bench for the scope of the build (no Han characters in 12
non-CJK languages, Chinese output broken at the damping it uses); the row is on the <a href="#fixes">Fixes</a> tab.</li>
</ul>
<p>Used the benchmark in a model card, a paper or a fix? Open an issue or a pull request on
<a href="{REPO}">GitHub</a> and it goes here.</p>
</div>
</section>""")

    s.append(f"""<footer>Built {today} by <code>leaderboard/build_site.py</code> from <code>leaderboard.json</code>
({E(lb['generated_by'])}). Apache-2.0 · baguvics ·
<a href="{SPACE}">mirror on Hugging Face</a> · <a href="{DOI_URL}">DOI {DOI}</a></footer>
</main>
<script>{JS}</script>
</body>
</html>
""")
    return "\n".join(s)


# ---- the Space card ---------------------------------------------------------------------------------------------------
def space_card(d):
    lb = d.lb
    head = ["Rank", "Model", d.names["words"], d.names["script"], "Controls", "Quant", "Engine"]
    lines = ["---", "title: langleak-bench leaderboard", "emoji: 🌐", "colorFrom: blue", "colorTo: gray",
             "sdk: static", "app_file: index.html", "pinned: false", "license: apache-2.0",
             "short_description: How often models leak foreign words into answers", "datasets:",
             "  - Baguvics/langleak-bench-results", "---", "",
             "# langleak-bench leaderboard", "",
             "How often does a language model put foreign words or characters into answers in 15 languages? Each row is "
             "one configuration (model, weights, quant, engine, sampling, drafter, thinking), measured with "
             f"[langleak-bench]({REPO}) on the same prompts and seeds: 180 answers per row, lower is better.", "",
             f"Full page with every table: **[{PAGES_URL}]({PAGES_URL})** (this Space shows the same page).", "",
             f"## Main board, ordered by {d.names[d.col]}", "",
             "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for e in lb["boards"]["main"]:
        r = d.rows[e["id"]]
        rk = r["ranked"]
        cells = [e.get("rank") or "–", model_name(r), cell(rk["columns"]["words"])[0], cell(rk["columns"]["script"])[0],
                 controls(rk)[0], r.get("quant", ""), engine(r)]
        lines.append("| " + " | ".join(c.replace("|", "/") for c in cells) + " |")
    lines += ["", "(dev): development row, the detector's rules were tuned on this model; not ranked. Cells: answers "
              "flagged / answers · share (95% range).", "",
              "## Add your model", "", "```", COMMAND, SUBMIT, "```", "",
              f"`submit` checks the file, shows what goes out, asks, and opens a pull request on the "
              f"[results dataset]({DATASET}) ([SUBMITTING.md]({REPO}/blob/main/SUBMITTING.md)).", "",
              "## Cite", "",
              f"DOI [{DOI}]({DOI_URL}) (Zenodo, resolves to the latest version) or "
              f"[CITATION.cff]({REPO}/blob/main/CITATION.cff).", ""]
    return "\n".join(lines)


# ---- main ---------------------------------------------------------------------------------------------------------------
def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf8", newline="\n") as f:
        f.write(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--lb", default=os.path.join(ROOT, "out", "leaderboard", "leaderboard.json"))
    ap.add_argument("--charts", default=os.path.join(ROOT, "out", "leaderboard", "charts"))
    ap.add_argument("--pages", help="the GitHub Pages folder, e.g. docs")
    ap.add_argument("--space", help="the Hugging Face Space folder")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    a = ap.parse_args(argv)
    with open(a.lb, encoding="utf8") as f:
        lb = json.load(f)
    d = Data(lb)
    html_text = page(d, a.date, png_size(os.path.join(a.charts, "hero-debates.png")))
    charts = ["hero-debates.png", "hero-debates.svg", "hero-languages.png"]
    if a.pages:
        write(os.path.join(a.pages, "index.html"), html_text)
        write(os.path.join(a.pages, "llms.txt"), llms_txt(d))
        write(os.path.join(a.pages, "sitemap.xml"), sitemap(a.date))
        write(os.path.join(a.pages, ".nojekyll"), "")
        for c in charts:
            shutil.copy2(os.path.join(a.charts, c), os.path.join(a.pages, c))
        lb_dir = os.path.dirname(os.path.abspath(a.lb))
        for name in ("leaderboard.json", "leaderboard.csv"):
            shutil.copy2(os.path.join(lb_dir, name), os.path.join(a.pages, name))
        print("pages:", a.pages)
    if a.space:
        if os.path.isdir(a.space):
            shutil.rmtree(a.space)
        write(os.path.join(a.space, "index.html"), html_text)
        write(os.path.join(a.space, "README.md"), space_card(d))
        for c in charts:
            shutil.copy2(os.path.join(a.charts, c), os.path.join(a.space, c))
        lb_dir = os.path.dirname(os.path.abspath(a.lb))
        for name in ("leaderboard.json", "leaderboard.csv"):
            shutil.copy2(os.path.join(lb_dir, name), os.path.join(a.space, name))
        print("space:", a.space)
    return 0


if __name__ == "__main__":
    sys.exit(main())
