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
WEIGHTS = {"official": "official", "lora": "adapter (LoRA)", "merged": "adapter merged", "modified": "modified weights, third party"}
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
    return (f"{t}B" if a in (t, None) else f"{t}B / {a}B {r.get('params_active_label') or 'active'}"), t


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
        "Broken": lambda r: (str(rk(r).get("broken")) if rk(r).get("broken") is not None else "", rk(r).get("broken") or 0),
        "tok/s": lambda r: (str(r.get("tok_s", "")), r.get("tok_s") or 0),
        "Bench": lambda r: (r["bench_version"], r["bench_version"]),
        "Seeds": lambda r: (str(r["seeds_in_file"]), r["seeds_in_file"]),
        "Note": lambda r: (r.get("note", ""), r.get("note", "")),
        "N-gram table": lambda r: (NGRAM_TABLE.get(r["id"], ""), NGRAM_TABLE.get(r["id"], "")),
        "Tuned on prompts": lambda r: (r.get("tuned_on_public_prompts") or "", r.get("tuned_on_public_prompts") or ""),
        "Marks": lambda r: marks_cell(r),
        "Quality": lambda r: quality_cell(r),
        "Against its own base": lambda r: vs_base_cell(r),
    }


def vs_base_cell(r):
    """A row of a setup group: the base itself, the paired test against the base, or "base pending"."""
    vb = r.get("vs_base")
    if vb:
        sign = lambda x: f"{x:+.1f}".replace("-", "−")  # noqa: E731
        return (f"{sign(vb['diff_pts'])} points ({sign(vb['ci'][0])} to {sign(vb['ci'][1])}); "
                f"{vb['prompts_fewer']} prompts fewer, {vb['prompts_more']} more, p {p_short(vb['p'])}", vb["diff_pts"])
    if r.get("setup_group") and r.get("weights") == "official":
        return ("the group's base", 0)
    return ("base pending", 999)


def p_short(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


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


def slug(model):
    return re.sub(r"[^a-z0-9.]+", "-", model.lower()).strip("-")


def table(d, entries, cols, caption=None, tier="ranked", lead=(), link_models=False, row_prefix="row-"):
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
        f'<th scope="col" data-type="{"num" if n not in ("Model", "Configuration", "Weights", "Quant", "Engine", "Sampling", "Drafter", "Thinking", "Family", "Bench", "Note", "Tuned on prompts", "Marks", "Quality", "Against its own base") else "text"}">{E(n)}</th>'
        for n in names]
    out.append("<thead><tr>" + "".join(head) + "</tr></thead><tbody>")
    for e in entries:
        r = d.rows[e["id"]]
        tds = []
        if has_rank:
            tds.append(f'<td data-v="{e.get("rank_best") or 999}">{E(e.get("rank") or "–")}</td>')
        for n in names:
            text, v = defs[n](r)
            body = E(text)
            if link_models and n == "Model":
                body = f'<a href="#m-{slug(r["model"])}">{body}</a>'
            tds.append(f'<td data-v="{E(str(v))}">{body}</td>')
        cls = ' class="dev"' if r.get("status") == "development" else ""
        out.append(f'<tr id="{row_prefix}{E(r["id"])}"{cls}>' + "".join(tds) + "</tr>")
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
        entry = {e["id"]: e for e in d.lb["boards"]["main"]}
        span = lambda i: (entry[i].get("rank_best") or 1, entry[i].get("rank_worst"))   # noqa: E731
        q4 = [e["id"] for e in d.lb["boards"]["main"] if d.rows[e["id"]]["family"] == "Qwen4"]
        q4k = d.rows[q4[0]]["ranked"]["columns"]["words"]["k"] if q4 else None
        lab = lambda r: f"{r['model']} ({r.get('quant', '')}) {r['ranked']['columns']['words']['k']}"   # noqa: E731

        def overlaps(r):
            # the board's own test: a row whose rank range overlaps Qwen4's is not told apart from it
            if not q4 or span(r["id"])[1] is None or span(q4[0])[1] is None:
                return False
            (a, b), (c, e) = span(r["id"]), span(q4[0])
            return a <= e and c <= b
        rk = [r for r in others if r.get("status") == "ranked"]
        near = [r for r in rk if overlaps(r)]
        ranked = [lab(r) for r in rk if r not in near]
        dev = [f"{r['model']} {r['ranked']['columns']['words']['k']}" for r in others if r.get("status") != "ranked"]
        text = "Yes, most of them less often in what has been measured so far, of 180 answers: " + ", ".join(ranked)
        if near:
            text += (f"; not told apart from Qwen4-35B-A3B ({q4k}) on this board: " + ", ".join(lab(r) for r in near))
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
.js table.board thead th::after{content:" \\21C5";opacity:.3;font-size:.8em}
.js table.board th:focus{outline:2px solid var(--accent);outline-offset:-2px}
.js table.board th[aria-sort=ascending]::after{content:" \\25B2";font-size:.7em}
.js table.board th[aria-sort=descending]::after{content:" \\25BC";font-size:.7em}
table.board tr.dev td{color:var(--ink2)}
table.board td{font-variant-numeric:tabular-nums}
table.lang td{text-align:center}
table.lang td:nth-child(-n+3){text-align:left}
td.h1{background:var(--h1)}td.h2{background:var(--h2)}td.h3{background:var(--h3)}td.h4{background:var(--h4);color:#fff}
caption{text-align:left;font-weight:600;padding:.3rem 0}
.note{font-size:.9rem;color:var(--ink2)}
table.board.wrap{white-space:normal}
table.board.grouped{table-layout:fixed;max-width:none}
table.grouped td.nw{white-space:nowrap;overflow:hidden}
table.grouped td.rowlab{overflow-wrap:anywhere}
table.grouped td.note{font-size:.82rem;color:var(--ink2)}
tr.grp th{background:#eef3fb;text-align:left;font-weight:600;position:static;cursor:default}
.js table.board.sorted tr.grp{display:none}
.reset{display:none;margin:.3rem 0}.js .reset{display:block}table.board.wrap td,table.board.wrap th{min-width:4.5rem}
.pick{display:none}.js .pick{display:block}
.mblock{margin:1.5rem 0}.js .mblock{display:none}.js .mblock.active{display:block}
h4{font-size:.98rem;margin:1.1rem 0 .2rem}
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
    if(id==='models'&&!document.querySelector('.mblock.active')){pick(location.hash.slice(1).indexOf('m-')===0?location.hash.slice(1):null);}
    return true;
  }
  var sel=document.getElementById('modelpick');
  function pick(m){
    var blocks=[].slice.call(document.querySelectorAll('.mblock'));
    if(!blocks.length)return false;
    var b=m&&document.getElementById(m);if(!b||!b.classList.contains('mblock'))b=blocks[0];
    blocks.forEach(function(x){x.classList.toggle('active',x===b);});
    if(sel)sel.value=b.id;
    return true;
  }
  if(sel)sel.addEventListener('change',function(){pick(sel.value);history.replaceState(null,'','#'+sel.value);});
  tabs.forEach(function(a){a.addEventListener('click',function(e){e.preventDefault();var id=a.getAttribute('href').slice(1);show(id);history.replaceState(null,'','#'+id);});});
  function fromHash(){
    var h=location.hash.slice(1);if(!h){show('main');return;}
    if(h.indexOf('m-')===0&&document.getElementById(h)){show('models');pick(h);document.getElementById(h).scrollIntoView();return;}
    if(show(h))return;
    var el=document.getElementById(h);var s=el&&el.closest('section.tab');
    if(s){show(s.id);el.scrollIntoView();}else{show('main');}
  }
  window.addEventListener('hashchange',fromHash);fromHash();
  function reset(t){
    var b=t.tBodies[0],rows=[].slice.call(b.rows);
    rows.sort(function(x,y){return (+x.getAttribute('data-i')||0)-(+y.getAttribute('data-i')||0);});
    rows.forEach(function(r){b.appendChild(r);});
    [].forEach.call(t.tHead.rows[0].cells,function(o){o.removeAttribute('aria-sort');});
    t.classList.remove('sorted');
  }
  [].forEach.call(document.querySelectorAll('table.board'),function(t){
    var grouped=t.classList.contains('grouped');
    if(grouped){[].forEach.call(t.tBodies[0].rows,function(r,n){if(!r.hasAttribute('data-i'))r.setAttribute('data-i',n);});}
    else{[].forEach.call(t.tBodies[0].rows,function(r,n){r.setAttribute('data-i',n);});}
    function val(r,i){var c=r.cells[i],a=c.getAttribute('data-v');return a===null?c.textContent:a;}
    [].forEach.call(t.tHead.rows[0].cells,function(th,i){
      th.setAttribute('tabindex','0');th.setAttribute('role','button');
      function sort(){
        var asc=th.getAttribute('aria-sort')!=='ascending';
        [].forEach.call(t.tHead.rows[0].cells,function(o){o.removeAttribute('aria-sort');});
        th.setAttribute('aria-sort',asc?'ascending':'descending');
        var num=th.getAttribute('data-type')==='num',b=t.tBodies[0];
        var rows=[].slice.call(b.rows).filter(function(r){return !r.classList.contains('grp');});
        var byType=grouped&&th.hasAttribute('data-group')&&asc;
        if(byType){reset(t);th.setAttribute('aria-sort','ascending');return;}
        rows.sort(function(x,y){
          var a=val(x,i),c=val(y,i),ea=(a===''),ec=(c===''),r;
          if(num){var A=parseFloat(a),C=parseFloat(c);ea=isNaN(A);ec=isNaN(C);r=(ea||ec)?0:A-C;}
          else{r=String(a).localeCompare(String(c));}
          if(ea||ec){return ea&&ec?0:(ea?1:-1);}   // empty cells last, whatever the direction
          return (asc?r:-r)||((+x.getAttribute('data-i'))-(+y.getAttribute('data-i')));
        });
        rows.forEach(function(r){b.appendChild(r);});
        if(grouped)t.classList.add('sorted');
      }
      th.addEventListener('click',sort);
      th.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();sort();}});
    });
  });
  [].forEach.call(document.querySelectorAll('.resetbtn'),function(btn){
    btn.addEventListener('click',function(){var t=btn.parentElement.nextElementSibling.querySelector('table');reset(t);});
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


# The n-gram experiment of 2026-12-16 (results/ngram-2026-12-16): weights and the n-gram table changed one at a time.
NGRAM_TABLE = {
    "qwen4-35b-a3b-ngram-iq4xs-iq4nl": "IQ4_NL (as shipped)", "qwen4-35b-a3b-ngram-iq4xs-q51": "Q5_1",
    "qwen4-35b-a3b-ngram-iq4xs-q80": "Q8_0", "qwen4-35b-a3b-ngram-iq4xs-bf16": "BF16",
    "qwen4-35b-a3b-ud-iq3s-ref": "IQ4_NL (as shipped)", "qwen4-35b-a3b-ngram-iq3s-q80": "Q8_0",
    "qwen4-35b-a3b-ista-gsq-rco-iq3s": "Q8_0 (as shipped)", "qwen4-35b-a3b-ngram-iq2m-q80": "Q8_0",
}
NGRAM_ROWS = list(NGRAM_TABLE)
OUTSIDE_FOOTNOTE = "Outside the selection rule: added because its authors say it fixes wrong-language replies, so not a neutral pick."
PAIRS_ABOUT = ("The exact sign test on prompts (the board's test): the answers given in both rows of a pair, an answer that is "
               "broken in either row left out with its partner (the number left out is printed); a difference is named only where "
               "p is under 0.05 / {k} = {alpha:.4f} ({k} pairs in the release of 2026-12-14); otherwise the result reads "
               "\"no difference found\". Two seeds: only large differences can be seen. The 95% range is per pair and is not "
               "corrected for the {k} pairs.")
# the sentences the record allows, by model: they say what the printed tests say, by build, on these 180 requests
MODEL_NOTES = {
    "Gemma 4 E2B it": ["The UD-Q2_K_XL file had more flagged answers than the IQ4_XS file: 46 against 14 of 178. The other 4-bit "
                       "against 2-bit pairs of the release show no difference, so this is not read as a statement about 2-bit files."],
    "Qwen3.5-9B": ["The Q2_0 file of Ternary-Bonsai-2-9B had more flagged answers than the UD-IQ3_XXS file of the unchanged model: "
                   "42 against 16 of 171; 7 of its answers were broken. The two are at different bit levels and the build is a "
                   "retrained ternary model, so the pair shows the two files, not a method.",
                   "The UD-Q2_K_XL file has 15 of 180 answers broken (empty or looping): the 2-bit finding is that count."],
    "Ornith-1.5-9B": ["The IQ2_M file has 48 of 180 answers broken (empty or looping): the 2-bit finding is the broken count."],
    "Qwen4-35B-A3B": ["ISTA-DASLab's GSQ-RCO IQ3_S build had more flagged answers than unsloth's UD-IQ3_S: 97 against 69 of 179 (two "
                      "seeds, detector counts). The two files ship different n-gram tables (the GSQ-RCO build a Q8_0 table, as its "
                      "card says), so the cause is not separated: this compares the builds as shipped. Both tests of the pair are "
                      "printed; the reference row was asked again because the first one had another set-up.",
                      "Each pair of the GGUF rows compares the files as shipped; the builds do not all ship the same second file."],
    "Qwen3.8-Flash-Next 125B": [
        "Large-model track (results/large-models/rule.md, hashed before any answer). The UD-Q4_K_XL row ran on one rented "
        "RTX PRO 6000 96 GB, because the 4-bit file does not fit the reference desktop; it is the model's board row. "
        "UD-Q2_0 is the largest file that runs on the reference desktop (16 GB VRAM, 32 GB RAM, weights paged from NVMe), "
        "and UD-IQ1_M (about 1.5 bits per weight) is a second, descriptive quant. Neither is the model at 4-bit or higher.",
        "In this benchmark, of seven models measured at both 4-bit and 2-bit, one had about three times the flagged answers "
        "at 2-bit (Gemma 4 E2B, 46 against 14 of 178) and six showed no difference at this size. For this model the "
        "UD-Q4_K_XL and UD-Q2_0 rows had 22 and 20 flagged or broken answers of 180 (8 prompts fewer and 8 more; "
        "difference -6.1 to +3.9 points), and UD-IQ1_M had 22: descriptive, measured on two machines, outside any test of a "
        "release. Rows at other quants are welcome through langleak-bench submit.",
        "The speed column is measured at the start of a run; on the desktop the 28.8 GB n-gram table is read lazily from "
        "NVMe and is cold at the start (12.7 and 11.5 tok/s). The median over answers of 100+ tokens was 26.8 (UD-Q2_0) "
        "and 28.9 (UD-IQ1_M) tok/s, and 111.9 tok/s on the rented GPU."],
    "Nemotron-Labs-Cascade-3-30B-A3B": [
        "A requested row (2026-12-19), added outside a listing walk; the model card names no languages. No 4-bit GGUF "
        "came from the maker, unsloth, bartowski, lmstudio-community or ggml-org within 72 hours, so the reference row "
        "uses mradermacher's static IQ4_XS (no importance matrix), by a note written before that row was run "
        "(results/nemotron-labs-cascade-3/selection-note-2026-12-21.md). If a file from one of those five repos appears, "
        "it is run once and becomes the reference row at the next release.",
        "The Q4_K_M row was run on release day on the only GGUF then available (Jpluethe); it is provisional and kept for "
        "the record. It comes from another converter and is another quant type, so the pair is descriptive: 88 and 88 "
        "flagged or broken answers of 180, 17 prompts each way.",
        "With thinking off, which is the card's documented mode but not its default, the model passed 0 and 1 of 12 tool "
        "controls: most answers announced a call and made none; in the provisional row 3 wrote the call as text the server did not parse."],
}


def qwen4_experiments(d):
    """The two Qwen4 experiments of 0.4.2: the n-gram rows (on no board) and the effort run (a pilot, asked another way)."""
    rows = [{"id": i} for i in NGRAM_ROWS if i in d.rows]
    if not rows:
        return ""
    return f"""<h3>Quant or n-gram table?</h3>
<p>Every Qwen4 GGUF quant ships a second file, a per-layer n-gram table. These rows change the weights and the table one
at a time (unsloth files of one revision, one llama.cpp build), with ten pairs fixed in advance (k = 10, line 0.005).
One pair passes: unsloth UD-IQ3_S against ISTA GSQ-RCO IQ3_S, both with the Q8_0 table, 67 against 96 leaks on 178
answers. No step of the table passes. The 0.4.1 gap between the two IQ3_S builds as shipped goes with the weights file,
not the table. The rows are on no board. Rule, files and all ten tests:
<a href="{REPO}/blob/main/results/ngram-2026-12-16/README.md">results/ngram-2026-12-16</a>.</p>
{table(d, rows, score_cols(d) + ["Broken", "Quant", "N-gram table"], row_prefix="ngram-")}
<h3>Reasoning effort</h3>
<p>A pilot with its own rule, asked another way (full tier, six seeds, reasoning effort set per arm), so its numbers
are compared only with each other and not with the rows above: on the benchmark's 90 leak prompts Qwen4-35B-A3B leaked
less at its default effort <code>high</code> than with reasoning <code>off</code>, 197 against 263 of 539 pairs (by
prompt 43 fewer, 21 more, p = 0.008). The thinking pilot, on other prompts, found it leaking about as often in both;
why the two differ is not known. <a href="{REPO}/tree/main/pilot/effort">pilot/effort</a>.</p>"""


def models_section(d, pairs):
    """The Models tab: one block per model with every row of the model, without ranks, and the paired tests of the release."""
    lb = d.lb
    models = sorted({r["model"] for r in lb["rows"]})
    by_model = {}
    for r in lb["rows"]:
        by_model.setdefault(r["model"], []).append({"id": r["id"]})
    sets = {}
    for s in (pairs or {}).values():
        sets[s.get("title")] = s
    out = ['<section class="tab" id="models">', "<h2>Models</h2>",
           "<p>Every row of one model, in the order of the rule where there is one, without ranks. Third-party builds are named "
           "by build and labelled modified weights. Cells are <em>answers flagged / answers · share (95% range)</em>; "
           "<em>Broken</em> counts empty or looping answers, which the first three columns count as flagged. "
           "<em>tok/s</em> is the generation speed measured at the start of each run on one 16 GB GPU: a rough note, not a "
           "speed benchmark and not a comparison of engines. Sorting a table is a reading aid, not a rank; the "
           "<em>Type</em> column shows what each row is (official weights, the author's fixes, other people's fixes, "
           "third-party builds, rows outside the rule).</p>",
           '<p class="pick"><label>Model <select id="modelpick">'
           + "".join(f'<option value="m-{slug(m)}">{E(m)}</option>' for m in models) + "</select></label></p>"]
    for m in models:
        entries = by_model[m]
        rs = [d.rows[e["id"]] for e in entries]
        folder = rs[0]["file"].split("/")[0]
        readme = os.path.join(ROOT, "results", folder, "README.md")
        link = (f' <a href="{REPO}/blob/main/results/{folder}/README.md">Full tables and tests on GitHub</a>'
                if os.path.exists(readme) else "")
        out.append(f'<div class="mblock" id="m-{slug(m)}">\n<h3>{E(m)}</h3>\n<p class="note">{len(rs)} rows.{link}</p>')
        out.append(model_table(d, rs))
        if any("outside the rule" in (r.get("config") or "") for r in rs):
            out.append(f'<p class="note">{E(OUTSIDE_FOOTNOTE)}</p>')
        ps = sets.get(m)
        if ps:
            out.append("<h4>Paired tests</h4>")
            out.append(f'<p class="note">{E(PAIRS_ABOUT.format(k=ps["k"], alpha=ps["alpha"]))}</p>')
            out.append(pairs_table(ps, rule=True))
            if ps.get("descriptive"):
                out.append("<h4>Outside the rule, descriptive</h4>")
                out.append('<p class="note">Not among the pairs of the rule, not counted in k, no verdict: the same test, counts and p only.</p>')
                out.append(pairs_table(ps, rule=False))
        for t in MODEL_NOTES.get(m, []):
            out.append(f"<p>{E(t)}</p>")
        out.append("</div>")
    out.append("</section>")
    return "\n".join(out)


def short_engine(r):
    v = (r.get("engine_version") or "")
    if v.lower().startswith(r["engine"].lower()):
        v = v[len(r["engine"]):].strip()
    return (r["engine"] + " " + v.split("-")[0]).strip()


SAMPLING_SHORT = {"standard": "standard sampling", "llama": "+ top_k, min_p"}
TYPES = [("official", "Official weights: quants"),
         ("setup", "Engines, drafters, sampling"),
         ("fix", "Fixes (adapters and merged)"),
         ("author's fix", "Fixes by the author of this benchmark"),
         ("third party", "Third-party builds (modified weights)"),
         ("Basalt", "Other engines (Basalt)"),
         ("outside rule", "Outside the selection rule")]


def block_reference(rs):
    """The settings the rows of a model share most: the main-board row's drafter and engine, the most common sampling."""
    off = [r for r in rs if r["weights"] == "official" and r["engine"] == "llama.cpp"] or rs
    samp = {}
    for r in off:
        samp[r.get("sampling")] = samp.get(r.get("sampling"), 0) + 1
    ref = next((r for r in off if r.get("drafter_default")), off[0])
    return {"drafter": ref.get("drafter"), "engine": ref["engine"], "engine_build": ref.get("engine_build"),
            "sampling": max(samp, key=samp.get)}


def row_type(r, ref):
    if r["weights"] == "modified":
        return 6 if "outside the rule" in (r.get("config") or "") else 4
    if r["weights"] in ("lora", "merged"):
        return 3 if r.get("author_row") else 2
    if r["engine"] == "Basalt":
        return 5
    if r["engine"] != "llama.cpp" or r.get("sampling") != ref["sampling"] or (
            r.get("drafter") not in (None, "", "not recorded", ref["drafter"])):
        return 1
    return 0


def row_label(r, ref):
    """What the row is, in a few words: quant and source, then what differs from the usual rows of the model."""
    q = r.get("quant") or ""
    src = r.get("weights_source") or ""
    owner = src.split("/")[0] if src else ""
    if r["weights"] == "modified":
        base = src.split("/")[-1] if "/" in src else r["config"]
        name = (owner + " " if owner else "") + re.sub(r"[-_.]?(GGUF|gguf|Basalt)(-MTP)?$", "", base)
        ver = re.search(r" (v1\.\d)", r.get("config") or "")
        head = name + (" " + ver.group(1) if ver else "") + (f", {q}" if q else "")
    elif r["weights"] in ("lora", "merged"):
        head = config_name(r) + (f", {q}" if q else "")
    else:
        head = q + (f" ({owner})" if owner and r["engine"] == "llama.cpp" else "")
    parts = [head]
    if r["engine"] != ref["engine"]:
        parts.append(short_engine(r))
    elif r.get("engine_build") and r.get("engine_build") != ref.get("engine_build"):
        parts.append(r["engine_build"])
    dr = r.get("drafter")
    if r["engine"] == "llama.cpp" and dr not in (None, "", "not recorded") and dr != ref["drafter"]:
        parts.append("no speculation" if dr == "none" else dr)
    if r.get("sampling") != ref["sampling"]:
        parts.append(SAMPLING_SHORT.get(r.get("sampling"), str(r.get("sampling"))))
    if (r.get("parallel") or 1) > 1:
        parts.append(f"{r['parallel']} requests at a time")
    if (r.get("seeds_in_file") or 2) >= 6:
        parts.append("six seeds")
    if r.get("source") == "outside":
        parts.append("outside submission")
    if r["id"].startswith("qwen4-35b-a3b-ngram-"):
        parts.append(NGRAM_TABLE[r["id"]] + " table (n-gram experiment)")
    suffix = ""
    if r["weights"] == "modified":
        suffix = " (third party, outside the rule)" if "outside the rule" in (r.get("config") or "") else " (third party)"
    return " \u00b7 ".join(parts) + suffix


def model_table(d, rs):
    """One table per model: Row, Type, the three columns, broken, controls, engine, speed, note. No rank. In the built
    order the rows stand in groups under header rows; the script hides the headers while another order is shown."""
    ref = block_reference(rs)
    names = [d.names["words"], d.names["script"], d.names["thread"]]
    defs = col_defs(d)
    th = lambda n, t: f'<th scope="col" data-type="{t}">{E(n)}</th>'   # noqa: E731
    head = [th("Row", "text"), '<th scope="col" data-type="num" data-group="1">Type</th>'] + [th(n, "num") for n in names] + [
        th("Broken", "num"), th("Controls", "num"), th("Engine", "text"), th("tok/s", "num"), th("Note", "text")]
    ncols = len(head)
    labels, seen, items = {}, {}, []
    for r in rs:
        lab = row_label(r, ref)
        seen[lab] = seen.get(lab, 0) + 1
        items.append((row_type(r, ref), lab, r))
    widths = [16, 6.5, 11, 11, 11, 4.5, 5.5, 12, 4.5, 22]   # rem, in the order of the columns
    cg = "<colgroup>" + "".join(f'<col style="width:{w}rem">' for w in widths) + "</colgroup>"
    out = ['<p class="reset"><button type="button" class="resetbtn">Reset order</button></p>',
           f'<div class="scroll"><table class="board grouped wrap" style="width:{sum(widths)}rem">{cg}<thead><tr>' + "".join(head) + "</tr></thead><tbody>"]
    n = 0
    for ti, (tname, ttitle) in enumerate(TYPES):
        grp = [(lab, r) for t, lab, r in items if t == ti]
        if not grp:
            continue
        out.append(f'<tr class="grp" data-i="{n}"><th colspan="{ncols}" scope="colgroup">{E(ttitle)}</th></tr>')
        n += 1
        for lab, r in grp:
            if seen[lab] > 1:   # still the same as another row: the file name tells them apart
                lab += f" [{os.path.splitext(os.path.basename(r['file']))[0]}]"
            tds = [f'<td class="rowlab" data-v="{E(lab)}" title="{E((r.get("weights_source") or "") + " | " + r["id"])}">{E(lab)}</td>',
                   f'<td class="nw" data-v="{ti}">{E(tname)}</td>']
            for c in names + ["Broken", "Controls"]:
                text, v = defs[c](r)
                tds.append(f'<td class="nw" data-v="{E(str(v)) if text != "" else ""}">{E(text)}</td>')
            tds.append(f'<td class="nw" data-v="{E(short_engine(r))}">{E(short_engine(r))}</td>')
            tok = r.get("tok_s")
            tds.append(f'<td class="nw" data-v="{tok if tok else ""}">{E(str(tok) if tok else "")}</td>')
            note = (r.get("note") or "")
            tds.append(f'<td class="note" data-v="{E(note)}">{E(note)}</td>')
            out.append(f'<tr id="mrow-{E(r["id"])}" data-i="{n}"' + (' class="dev"' if r.get("status") == "development" else "") + ">"
                       + "".join(tds) + "</tr>")
            n += 1
    out.append("</tbody></table></div>")
    return "\n".join(out)


def short_label(label):
    """a pair side in a few words: 'a: IQ4_XS (unsloth)' -> 'a IQ4_XS'"""
    if ": " in label:
        role, rest = label.split(": ", 1)
        role = role.replace(", fresh reference", " fresh ref")
        return f"{role} " + re.sub(r" \(.*$|, .*$", "", rest)
    outside = " (outside the rule)" if "outside the rule" in label else ""
    return label.split(", modified")[0] + outside


def p_text(p):
    return "1" if p >= 0.995 else f"{p:.2g}" if p >= 0.001 else f"{p:.1e}".replace("e-0", "e-")


def pairs_table(ps, rule):
    items = ps["rule"] if rule else ps["descriptive"]
    cols = [("Pair", "text"), ("Flagged", "num"), ("Prompts fewer / more", "num"), ("p", "num")] + ([("Result", "text")] if rule else []) + [
        ("Left out, broken", "num"), ("Change, points (95% range)", "num"), ("Rows as named in the table", "text")]
    out = ['<div class="scroll"><table class="board wrap"><thead><tr>'
           + "".join(f'<th scope="col" data-type="{t}">{E(h)}</th>' for h, t in cols) + "</tr></thead><tbody>"]
    for r in items:
        verdict = ""
        if rule:
            if r.get("counted", True):
                verdict = ("difference: " + ("more" if r["prompts_more"] > r["prompts_fewer"] else "fewer") + " flagged answers"
                           if r["difference"] else "no difference found")
            else:
                verdict = ("under the line" if r["difference"] else "not under the line") + "; first test of this pair, not counted again in k"
        cells = [(f"{short_label(r['base'])} \u2192 {short_label(r['row'])}", None),
                 (f"{r['base_leaks']} \u2192 {r['row_leaks']} of {r['n']}", r["row_leaks"]),
                 (f"{r['prompts_fewer']} / {r['prompts_more']}", r["prompts_more"] - r["prompts_fewer"]),
                 (p_text(r["p"]), r["p"])] + ([(verdict, None)] if rule else []) + [
                 (str(r["left_out_broken"]), r["left_out_broken"]),
                 (f"{r['diff_pts']:+.1f} ({r['ci'][0]:+.1f} to {r['ci'][1]:+.1f})", r["diff_pts"]),
                 (f"{r['base']} \u2192 {r['row']}" + (f" ({r['note']})" if r.get("note") else ""), None)]
        out.append("<tr>" + "".join(f'<td data-v="{E(str(v if v is not None else t))}">{E(t)}</td>' for t, v in cells) + "</tr>")
    out.append("</tbody></table></div>")
    return "\n".join(out)


def page(d, today, hero_size=(1920, 1934), pairs=None):
    lb = d.lb
    main_board = lb["boards"]["main"]
    n_ranked = sum(1 for e in main_board if e.get("rank"))
    title = "langleak-bench leaderboard: language mixing (Chinese characters, English words) in LLM answers"
    desc = ("How often does a model put foreign words or characters into answers in 15 languages? Leaderboard of "
            f"{len(main_board)} models and {len(lb['rows'])} configurations (quant, engine, sampling, drafter, fixes); "
            "one command against llama.cpp, Ollama, LM Studio or vLLM; every answer published.")
    tabs = [("main", "Leaderboard"), ("models", "Models"), ("qwen4", "Qwen4: what moves it"), ("fixes", "Fixes"), ("engines", "Engines"), ("sampling", "Sampling"),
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
15 languages, one command, every answer published. <a href="#add">Add your model</a>.</p>
</div>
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
{table(d, main_board, score_cols(d) + cfg_cols, link_models=True)}
</section>""")

    s.append(models_section(d, pairs))

    s.append(f"""<section class="tab" id="qwen4">
<h2>Qwen4: what moves it</h2>
<blockquote lang="de">{E(EXAMPLE[0])}</blockquote>
<p class="note">{E(EXAMPLE[1])}</p>
<figure>
<a href="hero-debates.svg"><img src="hero-debates.png" width="{hero_size[0]}" height="{hero_size[1]}" alt="Chart: share of Qwen4-35B-A3B answers with a leak, 180 answers per row, compared across engine, sampling settings, speculative drafter, quantization and public fixes, and against other models."></a>
<figcaption>Is it the engine, the sampling, the drafter, the quant? Dots: measured share of answers with a leak; lines:
95% range. <a href="hero-debates.svg">SVG</a> · <a href="hero-languages.png">by language</a></figcaption>
</figure>
{qwen4_experiments(d)}
</section>""")

    fix_cols = score_cols(d) + ["Weights", "Quant", "Sampling", "Drafter", "Seeds", "Tuned on prompts", "Marks", "Quality"]
    fixes = "".join(f"<h3>{E(m)}</h3>\n" + table(d, entries, fix_cols, lead=("Engine",))
                    for m, entries in lb["boards"]["fixes"].items())
    for m, entries in (lb["boards"].get("fixes_author") or {}).items():
        fixes += (f"<details><summary>Fixes by the author of this benchmark, {E(m)} ({len(entries)} rows, not ranked)"
                  f"</summary>\n<p>The author of the benchmark also made a fix for this model "
                  f'(<a href="{FIX_REPO}">qwen4-langleak-fix</a>, finished). Its rows, alone and stacked with other '
                  "fixes, are kept apart: they are not ranked against other people's fixes, because the author of the "
                  "benchmark also chose its prompts, detector and board. Rows run by someone else are marked in the "
                  "Note column.</p>\n" + table(d, entries, fix_cols, lead=("Engine",)) + "</details>\n")
    for m, groups in (lb["boards"].get("setups") or {}).items():
        n = sum(len(g["rows"]) for g in groups)
        fixes += (f"<h3>{E(m)}: sent by others, other setups, not ranked</h3>\n"
                  "<p>Rows that other people ran on their own setup (engine, quant, hardware) and sent with "
                  "<code>langleak-bench submit</code>. The answers were scored again here; the runs were not repeated "
                  "here. A different setup changes the numbers of the unchanged model too, so these rows are not "
                  "ranked against the rows above: each fix is compared with the unchanged model on its own setup "
                  "(\"Against its own base\": the paired test of the thread rule by prompt, answers broken in either "
                  "file left out; minus is fewer leaks). A fix whose base has not been sent yet is \"base pending\". "
                  "This display rule was written after these rows were seen. When a group can get a ranking of its own: "
                  f'<a href="{REPO}/blob/main/SUBMITTING.md#fixes-on-another-setup">SUBMITTING.md</a>.</p>\n')
        for g in groups:
            label = d.rows[g["rows"][0]["id"]].get("setup_label") or g["group"]
            fixes += (f"<h4>{E(label)}</h4>\n" + table(d, g["rows"], ["Against its own base"] + fix_cols,
                                                         lead=("Engine",)))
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

    s.append(f"""<div class="box narrow" id="add">
<h2>Add your model</h2>
<p>Start any OpenAI-compatible server (llama.cpp, vLLM, LM Studio, Ollama, Strata) with thinking off, then:</p>
<pre><code>{E(COMMAND)}
{E(SUBMIT)}</code></pre>
<p>About 240 requests: 15 languages × 6 prompts × 2 seeds, plus 62 controls. <code>submit</code> checks the file,
shows what goes out, asks, and opens a pull request on the <a href="{DATASET}">results dataset</a> (a Hugging Face
token with write access; without one it prints the browser route). Every row is scored again from its answers. Details:
<a href="{REPO}/blob/main/SUBMITTING.md">SUBMITTING.md</a>.</p>
</div>""")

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
    ap.add_argument("--pairs", default=os.path.join(ROOT, "results", "wave-2026-12-14", "pairs-result.json"),
                    help="the paired tests of the release (eval/tables.py --wave-json); the Models tab leaves them out if the file is missing")
    a = ap.parse_args(argv)
    with open(a.lb, encoding="utf8") as f:
        lb = json.load(f)
    d = Data(lb)
    pairs = None
    if os.path.exists(a.pairs):
        with open(a.pairs, encoding="utf8") as f:
            pairs = json.load(f)
    html_text = page(d, a.date, png_size(os.path.join(a.charts, "hero-debates.png")), pairs)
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
