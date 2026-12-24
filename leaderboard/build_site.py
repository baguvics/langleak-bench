"""The leaderboard as a small set of static pages, from leaderboard.json (eval/leaderboard.py) and the charts
(eval/leaderboard_chart.py). No server, no external JS or CSS: every table is in the HTML source, so search engines
and AI crawlers read it; a small inline script only sorts tables, and every page reads the same with JS off.

  python -X utf8 leaderboard/build_site.py --lb out/leaderboard/leaderboard.json --charts out/leaderboard/charts \
      --pages docs --space out/hf/space

Two outputs from the same pages:
  --pages DIR   GitHub Pages (the docs/ folder of the repository, served at PAGES_URL): the pages, the charts,
                leaderboard.json/.csv, llms.txt, sitemap.xml, .nojekyll. Canonical addresses: PAGES_URL.
  --space DIR   a Hugging Face Space with sdk: static: the same pages (canonical still PAGES_URL), the charts,
                and a README.md card that carries the main table as markdown, since the card is indexed as a page.
Numbers and the answers under the headings are read from the data; a sentence whose rows are missing is left out.

The parts: site_data.py (the rows as text), site_layout.py (the shell, the style, the tables), site_boards.py
(Leaderboard, Models, Fixes, Languages), site_tiers.py (Thinking on, Conversations), site_notes.py (Experiments,
Method, FAQ, llms.txt).
"""
import argparse
import datetime
import json
import os
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from site_data import (COMMAND, DATASET, DOI, DOI_URL, PAGES_URL, REPO, ROOT, SUBMIT, Data, OUTSIDE_FOOTNOTE,  # noqa: E402,F401
                       cell, controls, engine, model_name, slug)
from site_layout import PAGES, shell, url  # noqa: E402
import site_boards as boards  # noqa: E402
import site_notes as notes  # noqa: E402
from site_tiers import conversations_section, thinking_section, thinking_answer, conversations_result  # noqa: E402,F401

# the old single page's sections, and the page that holds each now
MOVED = {"models": "models.html", "modelpick": "models.html#models", "thinking": "thinking.html", "conversations": "conversations.html",
         "qwen4": "experiments.html", "fixes": "fixes.html", "engines": "experiments.html", "sampling": "experiments.html",
         "drafters": "experiments.html", "quants": "experiments.html", "six": "experiments.html",
         "languages": "languages.html", "faq": "method.html", "method": "method.html"}


def package_version():
    """The released version of the package (the VERSION file), not the newest bench version of the rows."""
    with open(os.path.join(ROOT, "VERSION"), encoding="utf8") as f:
        return f.read().strip()


def redirect_script(d, pages):
    """For the front page: an old address /#anchor goes to the page that holds it now. Addresses that are still on the
    front page (#main, #add, the rows of the main board) stay."""
    on_front = {e["id"] for e in d.lb["boards"]["main"]}
    on_fixes = set()
    for name in ("fixes", "fixes_author"):
        on_fixes.update(e["id"] for es in (d.lb["boards"].get(name) or {}).values() for e in es)
    for groups in (d.lb["boards"].get("setups") or {}).values():
        on_fixes.update(e["id"] for g in groups for e in g["rows"])
    other = {}
    for r in d.lb["rows"]:
        i = r["id"]
        if i not in on_front:
            other["row-" + i] = "fixes.html" if i in on_fixes else "experiments.html" if i in pages_rows(d) else "models.html#mrow-" + i
    moved = {k: v for k, v in MOVED.items() if v.split("#")[0] in pages}
    moved.update(other)
    return ("(function(){var m=" + json.dumps(moved, separators=(",", ":")) + ";function go(){var h=location.hash.slice(1),t;"
            "if(!h)return;if(m.hasOwnProperty(h))t=m[h];else if(/^(m-|mrow-)/.test(h))t='models.html';"
            "else if(/^ngram-/.test(h))t='experiments.html';if(t)location.replace(t.indexOf('#')<0?t+'#'+h:t);}"
            "go();window.addEventListener('hashchange',go);})();")


def pages_rows(d):
    """The rows that the Experiments page holds with an id row-<id>."""
    out = {e["id"] for name in ("engines", "sampling", "drafters", "quants") for es in d.lb["boards"][name].values() for e in es}
    out.update(r["id"] for r in d.lb["rows"] if r.get("full") and not r["hidden"] and r["comparable"] and r["on_boards"])
    return out


def answers_of(d, thinking):
    """One-line answers on the front page, each with the page that carries the tables."""
    models = boards.models_of(d)
    out = [("Can Qwen4 be fixed?", "fixes.html", boards.E(boards.fixes_answer(d))),
           ("In which languages do models slip?", "languages.html", boards.E(boards.languages_answer(d)))]
    if thinking:
        out.append(("Does thinking change it?", "thinking.html", boards.E(thinking_answer(thinking))))
        if thinking["conversations"]:
            out.append(("Does a conversation make it worse?", "conversations.html",
                        boards.E("A pilot, on no board. " + conversations_result(thinking))))
    out.append(("What moves Qwen4, and what does not?", "experiments.html", boards.E(notes.qwen4_answer(d))))
    out.append(("Which setups were measured?", "models.html",
                f"{len(d.lb['rows'])} setups of {len(models)} models: quants, engines, drafters, fixes and third-party builds."))
    return out


def build(d, today, hero_size=(1920, 1934), pairs=None, thinking=None):
    """{file name: html} of every page."""
    lb = d.lb
    d.reruns = (thinking or {}).get("reruns")
    have = [f for f, _ in PAGES]
    if not thinking:
        have = [f for f in have if f not in ("thinking.html", "conversations.html")]
    elif not thinking["conversations"]:
        have.remove("conversations.html")
    site = {"date": today, "version": package_version(), "generated_by": lb["generated_by"], "pages": have}
    n_main, n_rows = len(lb["boards"]["main"]), len(lb["rows"])
    n_models = len(boards.models_of(d))
    meta = {
        "index.html": ("langleak-bench leaderboard: language mixing (Chinese characters, English words) in LLM answers",
                       "How often does a model put foreign words or characters into answers in 15 languages? Leaderboard of "
                       f"{n_main} models; one command against llama.cpp, Ollama, LM Studio or vLLM; every answer published."),
        "models.html": (f"Language leaks of {n_models} models in {n_rows} setups | langleak-bench",
                        f"Every measured setup of {n_models} models (quant, engine, sampling, drafter, fixes, third-party "
                        "builds): share of answers with foreign words or characters, paired tests, answer files."),
        "fixes.html": ("Fixes for Qwen4 language mixing, measured | langleak-bench",
                       "Public fixes for the Chinese characters and English words of Qwen4-35B-A3B: share of answers still "
                       "flagged, controls, marks and quality."),
        "languages.html": ("Which languages models slip in: models by 15 languages | langleak-bench",
                           "Answers with foreign words or characters by model and language: German, French, Spanish, "
                           "Hungarian, Russian, Ukrainian, Greek, Arabic, Hebrew, Hindi, Thai, Korean, Japanese and Chinese."),
        "thinking.html": ("Does thinking change language mixing in LLM answers? | langleak-bench",
                          "The same prompts with the model's thinking on and off: flagged answers, paired tests, and the "
                          "rows that cannot be decided."),
        "conversations.html": ("Does a conversation make language mixing worse? | langleak-bench",
                               "A pilot: a three-turn conversation with a tool step against the last request asked alone, "
                               "model by model, with the test and its limits."),
        "experiments.html": ("Engine, sampling, drafter or quant: what moves Qwen4 language leaks | langleak-bench",
                             "Qwen4-35B-A3B across engines, sampling settings, speculative drafters, quants, n-gram tables "
                             "and six seeds; Nemotron C3 with its card's sampling and without a stray start token."),
        "method.html": ("How langleak-bench is measured: counts, detector limits, FAQ | langleak-bench",
                        "What is counted, how ranges and ranks are made, the detector's limits, common questions and how to "
                        "add your model."),
    }
    bodies = {"index.html": lambda: boards.index_body(d, answers_of(d, thinking)),
              "models.html": lambda: boards.models_body(d, pairs),
              "fixes.html": lambda: boards.fixes_body(d),
              "languages.html": lambda: boards.languages_body(d),
              "thinking.html": lambda: thinking_section(thinking),
              "conversations.html": lambda: conversations_section(thinking),
              "experiments.html": lambda: notes.experiments_body(d, hero_size),
              "method.html": lambda: notes.method_body(d)}
    def legend(f, body):
        """What the marks in this page's rows mean, on the page itself (Fixes and the front page say it in their text)."""
        parts = []
        if "†" in body and f != "fixes.html":
            parts.append("† marks a fix that was picked on this prompt set, which flatters it.")
        if "(dev)" in body and f != "index.html":
            parts.append("(dev) marks a development row: the detector's rules were tuned on that model, so it is not ranked.")
        if f == "fixes.html":
            parts.append("The detector misses some leaks and counts some names and quotations, so rows under 5% are read answer by "
                         "answer.")
        i = body.find('<p class="lead">')
        if not parts or i < 0:
            return body
        i = body.index("</p>", i) + 4
        return body[:i] + f'\n<p class="note">{" ".join(parts)}</p>' + body[i:]

    out = {}
    for f in have:
        ld = notes.json_ld(d, today, site["version"]) if f == "index.html" else [notes.faq_ld(d)] if f == "method.html" else ()
        script = redirect_script(d, have) if f == "index.html" else ""
        out[f] = shell(f, meta[f][0], meta[f][1], legend(f, bodies[f]()), site, ld=ld, head_script=script)
    return out


def page(d, today, hero_size=(1920, 1934), pairs=None, thinking=None):
    """All pages as one string, for the checks that read the whole site at once."""
    return "\n".join(build(d, today, hero_size, pairs, thinking).values())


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
             f"Full pages with every table: **[{PAGES_URL}]({PAGES_URL})** (this Space shows the same pages).", "",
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
def png_size(path):
    """(width, height) of a PNG, from its header."""
    with open(path, "rb") as f:
        head = f.read(24)
    return struct.unpack(">II", head[16:24])


def sitemap(today, pages):
    urls = [url(f) for f in pages] + [PAGES_URL + "llms.txt", PAGES_URL + "leaderboard.csv"]
    body = "".join(f"  <url>\n    <loc>{u}</loc>\n    <lastmod>{today}</lastmod>\n  </url>\n" for u in urls)
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + body + "</urlset>\n")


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
                    help="the paired tests of the release (eval/tables.py --wave-json); the Models page leaves them out if the file is missing")
    ap.add_argument("--thinking", help="thinking.json (eval/thinking_board.py); without it there are no such pages")
    a = ap.parse_args(argv)
    with open(a.lb, encoding="utf8") as f:
        lb = json.load(f)
    d = Data(lb)
    pairs = None
    if os.path.exists(a.pairs):
        with open(a.pairs, encoding="utf8") as f:
            pairs = json.load(f)
    thinking = None
    if a.thinking:
        with open(a.thinking, encoding="utf8") as f:
            thinking = json.load(f)
    built = build(d, a.date, png_size(os.path.join(a.charts, "hero-debates.png")), pairs, thinking)
    charts = ["hero-debates.png", "hero-debates.svg", "hero-languages.png"]
    lb_dir = os.path.dirname(os.path.abspath(a.lb))

    def site_to(out):
        for name, text in built.items():
            write(os.path.join(out, name), text)
        for c in charts:
            shutil.copy2(os.path.join(a.charts, c), os.path.join(out, c))
        for name in ("leaderboard.json", "leaderboard.csv"):
            shutil.copy2(os.path.join(lb_dir, name), os.path.join(out, name))

    if a.pages:
        site_to(a.pages)
        write(os.path.join(a.pages, "llms.txt"), notes.llms_txt(d, [(f, t) for f, t in PAGES if f in built]))
        write(os.path.join(a.pages, "sitemap.xml"), sitemap(a.date, list(built)))
        write(os.path.join(a.pages, ".nojekyll"), "")
        print("pages:", a.pages)
    if a.space:
        if os.path.isdir(a.space):
            shutil.rmtree(a.space)
        site_to(a.space)
        write(os.path.join(a.space, "README.md"), space_card(d))
        print("space:", a.space)
    return 0


if __name__ == "__main__":
    sys.exit(main())
